"""S3 upload support."""

from __future__ import annotations

import hashlib
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aythsrcli.config import S3Config

_CHUNK_SIZE = 1024 * 1024
HASH_LENGTH = 16


@dataclass(frozen=True)
class UploadResult:
    path: Path
    content_hash: str
    key: str
    url: str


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


def upload_file(config: S3Config, path: Path, client: Any | None = None) -> UploadResult:
    """Upload one file to ``<base_path>/<hash>/<file_name>``.

    The object is content-addressed: the same file content always maps to the
    same key. Returns the object key and its public URL.
    """
    content_hash = file_hash(path)
    key = config.object_key(content_hash, path.name)
    url = config.public_url(content_hash, path.name)

    if client is None:
        client = build_client(config)

    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    client.upload_file(str(path), config.bucket, key, ExtraArgs={"ContentType": content_type})
    return UploadResult(path=path, content_hash=content_hash, key=key, url=url)
