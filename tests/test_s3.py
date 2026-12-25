import hashlib
from pathlib import Path

import boto3
import pytest

from aythsrcli.config import S3Config
from aythsrcli.s3 import build_client, file_hash, upload_file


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
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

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
    monkeypatch.setattr("aythsrcli.s3.build_client", lambda config: client)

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
