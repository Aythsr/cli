from __future__ import annotations

import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from packaging.version import Version

from ap.services import update


def test_resolve(monkeypatch):
    valid = [{"yanked": False}]
    releases = {
        "1.9": valid,
        "1.10": valid,
        "2.0rc1": valid,
        "3.0": [{"yanked": True}],
        "4.0": [{"yanked": False, "requires_python": ">=99"}],
    }
    data = json.dumps({"releases": releases}).encode()
    monkeypatch.setattr(update, "urlopen", lambda url, timeout: BytesIO(data))
    assert update.resolve_version(None, False) == Version("1.10")
    assert update.resolve_version(None, True) == Version("2.0rc1")
    assert update.resolve_version(Version("1.9"), False) == Version("1.9")
    with pytest.raises(update.UpdateError):
        update.resolve_version(Version("3.0"), False)


def test_timeout(monkeypatch):
    monkeypatch.setattr(update, "urlopen", Mock(side_effect=TimeoutError))
    with pytest.raises(update.UpdateError):
        update.resolve_version(None, False)


@pytest.mark.parametrize("manager", ["uv", "pipx", "pip"])
def test_install(tmp_path, monkeypatch, manager):
    monkeypatch.setattr(update, "sys", SimpleNamespace(prefix=str(tmp_path), executable="python"))
    if manager == "uv":
        (tmp_path / "uv-receipt.toml").touch()
    elif manager == "pipx":
        (tmp_path / "pipx_metadata.json").touch()
    else:
        dist = Mock()
        dist.read_text.return_value = "pip\n"
        monkeypatch.setattr(update, "distribution", lambda name: dist)
    run = Mock()
    verify = Mock(return_value="1.2.3\n")
    monkeypatch.setattr(update.subprocess, "run", run)
    monkeypatch.setattr(update.subprocess, "check_output", verify)
    update.install(Version("1.2.3"), True)
    cmd = run.call_args.args[0]
    assert cmd[0] == ("python" if manager == "pip" else manager)
    assert "aythsr-ap-cli==1.2.3" in cmd
    assert ("--force" if manager == "uv" else "--force-reinstall") in cmd
    verify.return_value = "1.0"
    with pytest.raises(update.UpdateError):
        update.install(Version("1.2.3"), False)
