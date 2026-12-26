import hashlib
from pathlib import Path

import boto3
import pytest
from botocore.exceptions import ClientError

from ap.core.config import S3Config
from ap.services.s3 import build_client, file_hash, upload_file


def client_error(code: str, status: int, operation: str = "HeadObject") -> ClientError:
    return ClientError(
        {
            "Error": {"Code": code, "Message": "error"},
            "ResponseMetadata": {"HTTPStatusCode": status},
        },
        operation,
    )


def make_config(**overrides: object) -> S3Config:
    values: dict[str, object] = {
        "endpoint": "https://s3.example.com",
        "ak": "test-ak",
        "sk": "test-sk",
        "bucket": "my-bucket",
        "region": "auto",
        "force_path_style": True,
        "base_path": "uploads",
        "public_path": "https://cdn.example.com/uploads",
    }
    values.update(overrides)
    return S3Config.model_validate(values)


class FakeClient:
    def __init__(
        self,
        existing: set[str] | None = None,
        head_error: Exception | None = None,
    ) -> None:
        self.calls: list[dict[str, object]] = []
        self.head_calls: list[dict[str, str]] = []
        self.existing = existing or set()
        self.head_error = head_error

    def head_object(
        self,
        Bucket: str,  # noqa: N803 - mirrors boto3 signature
        Key: str,  # noqa: N803
    ) -> dict[str, object]:
        self.head_calls.append({"bucket": Bucket, "key": Key})
        if self.head_error is not None:
            raise self.head_error
        if Key in self.existing:
            return {"ContentLength": 1}
        raise client_error("404", 404)

    def upload_file(
        self,
        Filename: str,  # noqa: N803 - mirrors boto3 signature
        Bucket: str,  # noqa: N803
        Key: str,  # noqa: N803
        ExtraArgs: dict[str, str] | None = None,  # noqa: N803
    ) -> None:
        self.calls.append(
            {"filename": Filename, "bucket": Bucket, "key": Key, "extra_args": ExtraArgs}
        )


def test_file_hash_is_16_hex_chars(tmp_path: Path) -> None:
    path = tmp_path / "hello.txt"
    path.write_bytes(b"hello world")

    digest = file_hash(path)

    assert len(digest) == 16
    assert digest == hashlib.sha256(b"hello world").hexdigest()[:16]


def test_upload_file_uses_hash_path(tmp_path: Path) -> None:
    path = tmp_path / "photo.png"
    path.write_bytes(b"png-bytes")
    digest = hashlib.sha256(b"png-bytes").hexdigest()[:16]
    client = FakeClient()

    result = upload_file(make_config(base_path="assets"), path, client=client)

    assert result.content_hash == digest
    assert result.skipped is False
    assert result.key == f"assets/{digest}/photo.png"
    assert result.url == f"https://cdn.example.com/uploads/{digest}/photo.png"
    assert client.calls == [
        {
            "filename": str(path),
            "bucket": "my-bucket",
            "key": f"assets/{digest}/photo.png",
            "extra_args": {"ContentType": "image/png"},
        }
    ]


def test_upload_file_with_empty_base_path(tmp_path: Path) -> None:
    path = tmp_path / "data.bin"
    path.write_bytes(b"\x00\x01")
    digest = hashlib.sha256(b"\x00\x01").hexdigest()[:16]
    client = FakeClient()

    result = upload_file(make_config(base_path=""), path, client=client)

    assert result.key == f"{digest}/data.bin"
    assert result.url == f"https://cdn.example.com/uploads/{digest}/data.bin"
    assert client.calls[0]["extra_args"] == {"ContentType": "application/octet-stream"}


def test_upload_file_builds_own_client_when_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "a.txt"
    path.write_text("a", encoding="utf-8")
    client = FakeClient()
    monkeypatch.setattr("ap.services.s3.build_client", lambda config: client)

    upload_file(make_config(), path)

    assert len(client.calls) == 1


def test_build_client_path_style(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_client(service: str, **kwargs: object) -> object:
        captured["service"] = service
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(boto3, "client", fake_client)

    build_client(make_config(force_path_style=True))

    assert captured["service"] == "s3"
    assert captured["endpoint_url"] == "https://s3.example.com"
    assert captured["aws_access_key_id"] == "test-ak"
    assert captured["aws_secret_access_key"] == "test-sk"
    assert captured["region_name"] == "auto"
    botocore_config = captured["config"]
    assert botocore_config.signature_version == "s3v4"
    assert botocore_config.s3 == {"addressing_style": "path"}


def test_build_client_virtual_style(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_client(service: str, **kwargs: object) -> object:
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(boto3, "client", fake_client)

    build_client(make_config(force_path_style=False))

    assert captured["config"].s3 == {"addressing_style": "virtual"}


def test_upload_file_skips_existing_object(tmp_path: Path) -> None:
    path = tmp_path / "photo.png"
    path.write_bytes(b"png-bytes")
    digest = hashlib.sha256(b"png-bytes").hexdigest()[:16]
    key = f"uploads/{digest}/photo.png"
    client = FakeClient(existing={key})

    result = upload_file(make_config(), path, client=client)

    assert result.skipped is True
    assert result.key == key
    assert result.url == f"https://cdn.example.com/uploads/{digest}/photo.png"
    assert client.head_calls == [{"bucket": "my-bucket", "key": key}]
    assert client.calls == []


def test_upload_file_force_ignores_existing_object(tmp_path: Path) -> None:
    path = tmp_path / "photo.png"
    path.write_bytes(b"png-bytes")
    digest = hashlib.sha256(b"png-bytes").hexdigest()[:16]
    client = FakeClient(existing={f"uploads/{digest}/photo.png"})

    result = upload_file(make_config(), path, client=client, skip_existing=False)

    assert result.skipped is False
    assert client.head_calls == []
    assert len(client.calls) == 1


def test_upload_file_treats_403_on_head_as_missing(tmp_path: Path) -> None:
    path = tmp_path / "photo.png"
    path.write_bytes(b"png-bytes")
    client = FakeClient(head_error=client_error("403", 403))

    result = upload_file(make_config(), path, client=client)

    assert result.skipped is False
    assert len(client.calls) == 1


def test_upload_file_propagates_unexpected_head_error(tmp_path: Path) -> None:
    path = tmp_path / "photo.png"
    path.write_bytes(b"png-bytes")
    client = FakeClient(head_error=client_error("500", 500))

    with pytest.raises(ClientError):
        upload_file(make_config(), path, client=client)

    assert client.calls == []


def test_progress_callback_only_for_transfers(tmp_path, monkeypatch):
    path = tmp_path / "file.bin"
    path.write_bytes(b"abcd")
    client = FakeClient(existing={f"uploads/{file_hash(path)}/file.bin"})
    chunks = []

    def transfer(*args, **kwargs):
        kwargs["Callback"](1)
        kwargs["Callback"](3)

    monkeypatch.setattr(client, "upload_file", transfer)
    upload_file(make_config(), path, client=client, on_progress=chunks.append)
    assert chunks == []
    upload_file(make_config(), path, client=client, skip_existing=False, on_progress=chunks.append)
    assert chunks == [1, 3]
