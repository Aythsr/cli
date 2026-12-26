from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from ap.cli import app

runner = CliRunner()


def test_list_and_check(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", "first:second:first:missing:")
    for name in ("first", "second"):
        Path(name).mkdir()
        Path(name, "demo").touch(mode=0o755)
    result = runner.invoke(app, ["path", "list"])
    assert result.exit_code == 0
    assert "重复" in result.output and "不存在" in result.output
    result = runner.invoke(app, ["path", "check"])
    assert result.exit_code == 0
    assert "demo" in result.output and "相对路径" in result.output
    result = runner.invoke(app, ["path", "which", "demo"])
    assert result.exit_code == 0
    output = result.output
    paths = "".join(line.split("│")[1].strip() for line in output.splitlines() if "│" in line)
    assert paths.index("first/demo") < paths.index("second/demo")
    assert output.index("优先使用") < output.index("被覆盖")


@pytest.mark.parametrize(("name", "code"), [("missing", 1), ("./cmd", 2), ("", 2)])
def test_which_error(tmp_path, name, code):
    result = runner.invoke(app, ["path", "which", name], env={"PATH": str(tmp_path)})
    assert result.exit_code == code
    assert result.stderr


def test_unset(monkeypatch):
    monkeypatch.delenv("PATH", raising=False)
    result = runner.invoke(app, ["path", "check"])
    assert result.exit_code == 1
    assert "未设置" in result.stderr
