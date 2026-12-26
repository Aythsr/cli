"""Inspect POSIX PATH without running any of its executables."""

from __future__ import annotations

import os
import stat
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Entry:
    index: int
    raw: str
    directory: Path
    issue: str = ""


def entries() -> list[Entry]:
    value = os.environ.get("PATH")
    if value is None:
        return []
    seen = {}
    result = []
    for index, raw in enumerate(value.split(os.pathsep), 1):
        directory = Path(raw).absolute()
        issue = ""
        try:
            info = directory.stat()
        except FileNotFoundError:
            issue = "不存在"
        except NotADirectoryError:
            issue = "不是目录"
        except OSError:
            issue = "无法访问"
        else:
            key = (info.st_dev, info.st_ino)
            if not stat.S_ISDIR(info.st_mode):
                issue = "不是目录"
            elif not os.access(directory, os.X_OK):
                issue = "无搜索权限"
            elif key in seen:
                issue = f"重复（同第 {seen[key]} 项）"
            else:
                seen[key] = index
        result.append(Entry(index, raw, directory, issue))
    return result


def executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def find_command(paths: list[Entry], name: str) -> list[Path]:
    return [
        entry.directory / name
        for entry in paths
        if not entry.issue and executable(entry.directory / name)
    ]


def conflicts(paths: list[Entry]) -> tuple[dict[str, list[Path]], list[Path]]:
    commands = defaultdict(list)
    unreadable = []
    for entry in paths:
        if entry.issue:
            continue
        try:
            for path in entry.directory.iterdir():
                if executable(path):
                    commands[path.name].append(path)
        except OSError:
            unreadable.append(entry.directory)
    return {name: hits for name, hits in commands.items() if len(hits) > 1}, unreadable
