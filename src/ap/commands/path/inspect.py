from __future__ import annotations

import typer
from rich.table import Table
from rich.text import Text

from ap.core.console import console, err_console
from ap.core.context import fail
from ap.services import path as service


def read_entries() -> list[service.Entry]:
    paths = service.entries()
    if not paths:
        fail("未设置 PATH 环境变量")
    return paths


def list_paths() -> None:
    """按查找顺序列出 PATH 目录及状态。"""
    table = Table("顺序", "目录", "状态")
    for entry in read_entries():
        table.add_row(
            str(entry.index), Text(entry.raw or "（空项，当前目录）"), entry.issue or "正常"
        )
    console.print(table)


def check() -> None:
    """检查无效目录、重复项、相对路径及同名可执行文件。"""
    paths = read_entries()
    problems = Table("顺序", "目录", "问题")
    for entry in paths:
        reasons = [entry.issue] if entry.issue else []
        if not entry.raw:
            reasons.append("空项指向当前目录")
        elif not entry.raw.startswith("/"):
            reasons.append("相对路径")
        if reasons:
            problems.add_row(str(entry.index), Text(entry.raw or "（空项）"), "，".join(reasons))
    if problems.row_count:
        console.print(problems)
    duplicates, unreadable = service.conflicts(paths)
    if duplicates:
        table = Table("同名命令", "优先路径", "被覆盖路径")
        for name, hits in sorted(duplicates.items()):
            table.add_row(Text(name), Text(str(hits[0])), Text("\n".join(map(str, hits[1:]))))
        console.print(table)
    for path in unreadable:
        err_console.print(Text(f"无法列出目录：{path}"))
    console.print(f"目录问题 {problems.row_count} 项，同名命令 {len(duplicates)} 个")
    if unreadable:
        raise typer.Exit(1)
