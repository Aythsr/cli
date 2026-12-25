from typer.testing import CliRunner

from ap import __version__
from ap.cli import app

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_help_lists_completion_options() -> None:
    # 固定终端宽度，避免 Rich 在窄终端下把选项名换行导致断言不稳定
    result = runner.invoke(app, ["--help"], env={"COLUMNS": "160"})
    assert result.exit_code == 0
    assert "--install-completion" in result.output
    assert "--show-completion" in result.output


def test_help_lists_first_level_commands() -> None:
    result = runner.invoke(app, ["--help"], env={"COLUMNS": "160"})
    assert result.exit_code == 0
    assert "info" in result.output
    assert "s3" in result.output


def test_info() -> None:
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0
    assert "ap" in result.output
    assert "python:" in result.output
