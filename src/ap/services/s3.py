"""S3 upload support."""

from __future__ import annotations

import hashlib
import mimetypes
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

from ap.core.config import S3Config

_CHUNK_SIZE = 1024 * 1024
HASH_LENGTH = 16


@dataclass(frozen=True)
class UploadResult:
    path: Path
    content_hash: str
    key: str
    url: str
    skipped: bool = False


def file_hash(path: Path) -> str:
    """Return the content hash used in object paths (first 16 hex chars of SHA-256)."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()[:HASH_LENGTH]


def build_client(config: S3Config) -> Any:
    """Create a boto3 S3 client from the config."""
    import boto3
    from botocore.config import Config

    addressing_style = "path" if config.force_path_style else "virtual"
    return boto3.client(
        "s3",
        endpoint_url=config.endpoint,
        aws_access_key_id=config.ak,
        aws_secret_access_key=config.sk,
        region_name=config.region,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": addressing_style},
            retries={"max_attempts": 3, "mode": "standard"},
        ),
    )


def object_exists(client: Any, bucket: str, key: str) -> bool:
    """Return True if ``bucket/key`` already exists (via HeadObject)."""
    from botocore.exceptions import ClientError

    try:
        client.head_object(Bucket=bucket, Key=key)
    except ClientError as exc:
        response = exc.response or {}
        code = str(response.get("Error", {}).get("Code", ""))
        status = response.get("ResponseMetadata", {}).get("HTTPStatusCode")
        if code in {"404", "NoSuchKey", "NotFound"} or status == 404:
            return False
        if status == 403:
            # 部分 S3 兼容服务对不存在的对象返回 403；当作不存在，让后续上传暴露真实错误。
            return False
        raise
    return True


def upload_file(
    config: S3Config,
    path: Path,
    client: Any | None = None,
    *,
    skip_existing: bool = True,
    on_progress: Callable[[int], None] | None = None,
    key_locks: dict[str, Lock] | None = None,
) -> UploadResult:
    """Upload one file to ``<base_path>/<hash>/<file_name>``.

    The object is content-addressed: the same file content always maps to the
    same key. When ``skip_existing`` is true and the object is already in the
    bucket, the upload is skipped and the result is marked ``skipped``.
    Returns the object key and its public URL.
    """
    content_hash = file_hash(path)
    key = config.object_key(content_hash, path.name)
    url = config.public_url(content_hash, path.name)

    if client is None:
        client = build_client(config)

    # 同一批次中相同对象的检查与上传需要串行，避免同时判定为不存在。
    with key_locks.setdefault(key, Lock()) if key_locks is not None else nullcontext():
        if skip_existing and object_exists(client, config.bucket, key):
            return UploadResult(
                path=path, content_hash=content_hash, key=key, url=url, skipped=True
            )

        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        options: dict[str, Any] = {"ExtraArgs": {"ContentType": content_type}}
        if on_progress is not None:
            options["Callback"] = on_progress
        client.upload_file(str(path), config.bucket, key, **options)
        return UploadResult(path=path, content_hash=content_hash, key=key, url=url)
