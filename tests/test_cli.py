import hashlib
from pathlib import Path

import pytest
from botocore.exceptions import ClientError
from typer.testing import CliRunner

from aythsrcli import __version__
from aythsrcli import s3 as s3_service
from aythsrcli.cli import app

runner = CliRunner()

S3_CONFIG = """
s3:
  endpoint: https://s3.example.com
  ak: test-ak
  sk: test-sk
  bucket: my-bucket
  region: auto
  force_path_style: true
  base_path: uploads
  public_path: https://cdn.example.com/uploads
"""


class FakeClient:
    def __init__(
        self,
        error: Exception | None = None,
        fail_names: set[str] | None = None,
        existing: set[str] | None = None,
    ) -> None:
        self.calls: list[dict[str, str]] = []
        self.error = error
        self.fail_names = fail_names or set()
        self.existing = existing or set()

    def head_object(
        self,
        Bucket: str,  # noqa: N803 - mirrors boto3 signature
        Key: str,  # noqa: N803
    ) -> dict[str, object]:
        if Key in self.existing:
            return {"ContentLength": 1}
        raise ClientError(
            {
                "Error": {"Code": "404", "Message": "Not Found"},
                "ResponseMetadata": {"HTTPStatusCode": 404},
            },
            "HeadObject",
        )

    def upload_file(
        self,
        Filename: str,  # noqa: N803 - mirrors boto3 signature
        Bucket: str,  # noqa: N803
        Key: str,  # noqa: N803
        ExtraArgs: dict[str, str] | None = None,  # noqa: N803
    ) -> None:
        if self.error is not None:
            raise self.error
        if Path(Filename).name in self.fail_names:
            raise ClientError({"Error": {"Code": "AccessDenied", "Message": "denied"}}, "PutObject")
        self.calls.append({"filename": Filename, "bucket": Bucket, "key": Key})


@pytest.fixture
def config_file(tmp_path: Path) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(S3_CONFIG, encoding="utf-8")
    return path


def public_url(data: bytes, name: str) -> str:
    digest = hashlib.sha256(data).hexdigest()[:16]
    return f"https://cdn.example.com/uploads/{digest}/{name}"


def invoke_upload(config_file: Path, *args: str):
    return runner.invoke(app, ["--config", str(config_file), "s3", "upload", *args])


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_help_lists_completion_options() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "--install-completion" in result.output
    assert "--show-completion" in result.output


def test_info() -> None:
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0
    assert "aythsrcli" in result.output
    assert "python:" in result.output


def test_upload_prints_summary_and_link(
    tmp_path: Path, config_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local = tmp_path / "report.pdf"
    data = b"pdf-bytes"
    local.write_bytes(data)
    client = FakeClient()
    monkeypatch.setattr(s3_service, "build_client", lambda config: client)

    result = invoke_upload(config_file, str(local))

    assert result.exit_code == 0
    assert result.stdout.strip().splitlines() == [
        "上传完成 1 项",
        f"1. report.pdf 上传成功，访问链接为：{public_url(data, 'report.pdf')}",
    ]
    assert client.calls == [
        {
            "filename": str(local),
            "bucket": "my-bucket",
            "key": f"uploads/{hashlib.sha256(data).hexdigest()[:16]}/report.pdf",
        }
    ]


def test_upload_multiple_files_lists_each_result(
    tmp_path: Path, config_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = tmp_path / "a.txt"
    second = tmp_path / "b.txt"
    first.write_bytes(b"aaa")
    second.write_bytes(b"bbb")
    client = FakeClient()
    monkeypatch.setattr(s3_service, "build_client", lambda config: client)

    result = invoke_upload(config_file, str(first), str(second))

    assert result.exit_code == 0
    assert result.stdout.strip().splitlines() == [
        "上传完成 2 项",
        f"1. a.txt 上传成功，访问链接为：{public_url(b'aaa', 'a.txt')}",
        f"2. b.txt 上传成功，访问链接为：{public_url(b'bbb', 'b.txt')}",
    ]
    assert len(client.calls) == 2


def test_upload_continues_after_partial_failure(
    tmp_path: Path, config_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = tmp_path / "a.txt"
    second = tmp_path / "b.txt"
    third = tmp_path / "c.txt"
    first.write_bytes(b"aaa")
    second.write_bytes(b"bbb")
    third.write_bytes(b"ccc")
    client = FakeClient(fail_names={"b.txt"})
    monkeypatch.setattr(s3_service, "build_client", lambda config: client)

    result = invoke_upload(config_file, str(first), str(second), str(third))

    assert result.exit_code == 1
    assert result.stdout.strip().splitlines() == [
        "上传完成 2 项",
        f"1. a.txt 上传成功，访问链接为：{public_url(b'aaa', 'a.txt')}",
        f"2. c.txt 上传成功，访问链接为：{public_url(b'ccc', 'c.txt')}",
    ]
    assert "上传失败" in result.output
    assert "b.txt" in result.output


def test_upload_link_includes_query_params(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        S3_CONFIG + "  query_params:\n    token: abc\n    v: 1\n", encoding="utf-8"
    )
    local = tmp_path / "report.pdf"
    data = b"pdf-bytes"
    local.write_bytes(data)
    client = FakeClient()
    monkeypatch.setattr(s3_service, "build_client", lambda config: client)

    result = invoke_upload(config_file, str(local))

    assert result.exit_code == 0
    assert result.stdout.strip().splitlines() == [
        "上传完成 1 项",
        f"1. report.pdf 上传成功，访问链接为：{public_url(data, 'report.pdf')}?token=abc&v=1",
    ]


def test_upload_skips_existing_object(
    tmp_path: Path, config_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local = tmp_path / "report.pdf"
    data = b"pdf-bytes"
    local.write_bytes(data)
    key = f"uploads/{hashlib.sha256(data).hexdigest()[:16]}/report.pdf"
    client = FakeClient(existing={key})
    monkeypatch.setattr(s3_service, "build_client", lambda config: client)

    result = invoke_upload(config_file, str(local))

    assert result.exit_code == 0
    assert result.stdout.strip().splitlines() == [
        "上传完成 1 项",
        f"1. report.pdf 已存在，跳过上传，访问链接为：{public_url(data, 'report.pdf')}",
    ]
    assert client.calls == []


def test_upload_force_reuploads_existing_object(
    tmp_path: Path, config_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local = tmp_path / "report.pdf"
    data = b"pdf-bytes"
    local.write_bytes(data)
    key = f"uploads/{hashlib.sha256(data).hexdigest()[:16]}/report.pdf"
    client = FakeClient(existing={key})
    monkeypatch.setattr(s3_service, "build_client", lambda config: client)

    result = invoke_upload(config_file, "--force", str(local))

    assert result.exit_code == 0
    assert result.stdout.strip().splitlines() == [
        "上传完成 1 项",
        f"1. report.pdf 上传成功，访问链接为：{public_url(data, 'report.pdf')}",
    ]
    assert len(client.calls) == 1


def test_upload_missing_local_file(tmp_path: Path, config_file: Path) -> None:
    result = invoke_upload(config_file, str(tmp_path / "nope.txt"))

    assert result.exit_code == 1
    assert "文件不存在" in result.output


def test_upload_rejects_directory(tmp_path: Path, config_file: Path) -> None:
    result = invoke_upload(config_file, str(tmp_path))

    assert result.exit_code == 1
    assert "不是普通文件" in result.output


def test_upload_missing_config_file(tmp_path: Path) -> None:
    local = tmp_path / "a.txt"
    local.write_bytes(b"a")

    result = invoke_upload(tmp_path / "missing.yaml", str(local))

    assert result.exit_code == 2
    assert "配置文件不存在" in result.output


def test_upload_config_without_s3_section(tmp_path: Path) -> None:
    config_file = tmp_path / "config.yaml"
    config_file.write_text("other: 1\n", encoding="utf-8")
    local = tmp_path / "a.txt"
    local.write_bytes(b"a")

    result = invoke_upload(config_file, str(local))

    assert result.exit_code == 2
    assert "缺少 s3 配置段" in result.output


def test_upload_reports_upload_error(
    tmp_path: Path, config_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local = tmp_path / "a.txt"
    local.write_bytes(b"a")
    error = ClientError({"Error": {"Code": "AccessDenied", "Message": "denied"}}, "PutObject")
    monkeypatch.setattr(s3_service, "build_client", lambda config: FakeClient(error=error))

    result = invoke_upload(config_file, str(local))

    assert result.exit_code == 1
    assert "上传失败" in result.output
    assert result.stdout == ""
