from typer.testing import CliRunner

from aythsrcli import __version__
from aythsrcli.cli import app

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_info() -> None:
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0
    assert "aythsrcli" in result.output
    assert "python:" in result.output
