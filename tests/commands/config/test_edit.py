from __future__ import annotations

import subprocess
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from ap.cli import app

runner = CliRunner()


@pytest.mark.parametrize("editor", ["vim", "vi", "open", "xdg-open"])
def test_edit_priority(tmp_path, editor):
    target = tmp_path / "broken config.yaml"
    target.write_text("s3: [")
    order = ["vim", "vi", "open", "xdg-open"]
    available = order[order.index(editor):]
    with (
        patch("ap.commands.config.edit.which", side_effect=lambda x: x if x in available else None),
        patch("ap.commands.config.edit.subprocess.run") as run,
    ):
        result = runner.invoke(app, ["config", "edit"], env={"AYTHSR_CONFIG": str(target)})
    assert result.exit_code == 0
    run.assert_called_once_with([editor, str(target)], check=True)


def test_edit_invalid_path(tmp_path):
    for target in (tmp_path, tmp_path / "missing.yaml"):
        result = runner.invoke(app, ["-c", str(target), "config", "edit"])
        assert result.exit_code == 2
        assert result.stderr


def test_edit_no_editor(tmp_path):
    target = tmp_path / "config.yaml"
    target.touch()
    with patch("ap.commands.config.edit.which", return_value=None):
        result = runner.invoke(app, ["-c", str(target), "config", "edit"])
    assert result.exit_code == 1
    assert "找不到可用的编辑器" in result.stderr


@pytest.mark.parametrize("error", [OSError(), subprocess.CalledProcessError(3, "vim")])
def test_edit_failure(tmp_path, error):
    target = tmp_path / "config.yaml"
    target.touch()
    with (
        patch("ap.commands.config.edit.which", return_value="vim"),
        patch("ap.commands.config.edit.subprocess.run", side_effect=error) as run,
    ):
        result = runner.invoke(app, ["-c", str(target), "config", "edit"])
    assert result.exit_code == 1
    assert "vim" in result.stderr
    run.assert_called_once()
