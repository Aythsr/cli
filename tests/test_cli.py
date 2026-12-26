import re

from typer.testing import CliRunner

from ap import __version__
from ap.cli import app

runner = CliRunner()
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in strip_ansi(result.output)


def test_help_lists_completion_options() -> None:
    # 固定终端宽度；CI 会强制上色，Rich 可能在连字符处插入 ANSI 转义，需先剥离
    result = runner.invoke(app, ["--help"], env={"COLUMNS": "160"})
    assert result.exit_code == 0
    output = strip_ansi(result.output)
    assert "--install-completion" in output
    assert "--show-completion" in output


def test_help_lists_first_level_commands() -> None:
    result = runner.invoke(app, ["--help"], env={"COLUMNS": "160"})
    assert result.exit_code == 0
    output = strip_ansi(result.output)
    assert "info" in output
    assert "s3" in output
    assert "config" in output
    assert "path" in output


def test_info() -> None:
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0
    output = strip_ansi(result.output)
    assert "ap" in output
    assert "python:" in output
