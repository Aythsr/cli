import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ap.cli import app
from ap.core.config import CONFIG_TEMPLATE, load_config

runner = CliRunner()
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def invoke(*args: str):
    # 固定较宽的终端，避免 CI 强制上色/窄终端换行影响输出断言
    return runner.invoke(app, list(args), env={"COLUMNS": "200"})


def plain(output: str) -> str:
    """去掉 ANSI 转义与所有空白，便于在换行/上色环境下做稳定断言。"""
    return "".join(ANSI_RE.sub("", output).split())


def test_config_init_writes_template_to_config_option_path(tmp_path: Path) -> None:
    target = tmp_path / "config.yaml"

    result = invoke("--config", str(target), "config", "init")

    assert result.exit_code == 0
    assert target.read_text(encoding="utf-8") == CONFIG_TEMPLATE
    output = plain(result.output)
    assert "已生成配置模板" in output
    assert str(target) in output
    config = load_config(target)
    assert config.s3 is not None
    assert config.s3.endpoint == "https://s3.example.com"
    assert config.s3.bucket == "my-bucket"


def test_config_init_path_option_overrides_config_option(tmp_path: Path) -> None:
    config_target = tmp_path / "unused.yaml"
    path_target = tmp_path / "nested" / "dir" / "custom.yaml"

    result = invoke("--config", str(config_target), "config", "init", "--path", str(path_target))

    assert result.exit_code == 0
    assert path_target.read_text(encoding="utf-8") == CONFIG_TEMPLATE
    assert not config_target.exists()


def test_config_init_uses_env_config_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "env.yaml"
    monkeypatch.setenv("AYTHSR_CONFIG", str(target))

    result = invoke("config", "init")

    assert result.exit_code == 0
    assert target.read_text(encoding="utf-8") == CONFIG_TEMPLATE


def test_config_init_refuses_to_overwrite(tmp_path: Path) -> None:
    target = tmp_path / "config.yaml"
    target.write_text("original: true\n", encoding="utf-8")

    result = invoke("--config", str(target), "config", "init")

    assert result.exit_code == 1
    output = plain(result.output)
    assert "配置文件已存在" in output
    assert "--force" in output
    assert target.read_text(encoding="utf-8") == "original: true\n"


def test_config_init_force_overwrites(tmp_path: Path) -> None:
    target = tmp_path / "config.yaml"
    target.write_text("original: true\n", encoding="utf-8")

    result = invoke("config", "init", "--path", str(target), "--force")

    assert result.exit_code == 0
    assert target.read_text(encoding="utf-8") == CONFIG_TEMPLATE


def test_config_init_rejects_directory_target(tmp_path: Path) -> None:
    target = tmp_path / "dir"
    target.mkdir()

    result = invoke("config", "init", "--path", str(target))

    assert result.exit_code == 1
    assert "目标是一个目录" in plain(result.output)


def test_config_init_reports_write_error(tmp_path: Path) -> None:
    parent_file = tmp_path / "not-a-dir"
    parent_file.write_text("x", encoding="utf-8")

    result = invoke("config", "init", "--path", str(parent_file / "config.yaml"))

    assert result.exit_code == 1
    assert "无法写入配置文件" in plain(result.output)


def test_config_help_lists_init() -> None:
    result = invoke("config", "--help")

    assert result.exit_code == 0
    assert "init" in plain(result.output)
