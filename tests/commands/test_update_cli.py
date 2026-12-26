from __future__ import annotations

from unittest.mock import Mock

import pytest
from packaging.version import Version
from typer.testing import CliRunner

from ap import __version__
from ap.cli import app
from ap.services import update

runner = CliRunner()


@pytest.mark.parametrize(
    ("args", "target", "install"),
    [
        ([], "9.0", True),
        (["--check"], "9.0", False),
        (["--pre"], "9.0rc1", True),
        ([], __version__, False),
        (["--force"], __version__, True),
        (["--check", "--force"], __version__, False),
        (["--force"], "0.0.1", False),
        (["--version", "0.0.1"], "0.0.1", True),
    ],
)
def test_update(monkeypatch, args, target, install):
    resolve = Mock(return_value=Version(target))
    run = Mock()
    monkeypatch.setattr(update, "resolve_version", resolve)
    monkeypatch.setattr(update, "install", run)
    result = runner.invoke(app, ["update", *args])
    assert result.exit_code == 0, result.exception
    resolve.assert_called_once_with(
        Version(target) if "--version" in args else None, "--pre" in args
    )
    if install:
        run.assert_called_once_with(Version(target), "--force" in args)
    else:
        run.assert_not_called()


def test_invalid_and_offline(monkeypatch):
    resolve = Mock(side_effect=update.UpdateError("网络不可用"))
    monkeypatch.setattr(update, "resolve_version", resolve)
    assert runner.invoke(app, ["update", "--version", "bad"]).exit_code == 2
    resolve.assert_not_called()
    result = runner.invoke(app, ["update"])
    assert result.exit_code == 1 and "网络不可用" in result.stderr
