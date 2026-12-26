from __future__ import annotations

from pathlib import Path

from ap.services import path


def test_order_and_duplicates(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("alias").symlink_to(tmp_path)
    Path("file").touch()
    monkeypatch.setenv("PATH", ":alias:missing:file:.")
    entries = path.entries()
    assert entries[0].directory == tmp_path
    assert [entry.issue for entry in entries] == [
        "",
        "重复（同第 1 项）",
        "不存在",
        "不是目录",
        "重复（同第 1 项）",
    ]


def test_lookup_and_conflicts(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", "b:a:b")
    for directory in (Path("a"), Path("b")):
        directory.mkdir()
        (directory / "tool").touch(mode=0o755)
        (directory / "plain").touch(mode=0o644)
        (directory / "folder").mkdir()
        (directory / "broken").symlink_to("missing")
    hits = [tmp_path / "b/tool", tmp_path / "a/tool"]
    entries = path.entries()
    assert path.find_command(entries, "tool") == hits
    assert path.find_command(entries, "plain") == []
    assert path.conflicts(entries) == ({"tool": hits}, [])


def test_unreadable(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))

    def denied(self):
        raise PermissionError

    monkeypatch.setattr(Path, "iterdir", denied)
    assert path.conflicts(path.entries()) == ({}, [tmp_path])
