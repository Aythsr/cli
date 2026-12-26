from __future__ import annotations

from typing import Annotated

import typer
from rich.table import Table
from rich.text import Text

from ap.commands.path.inspect import read_entries
from ap.core.console import console
from ap.core.context import fail
from ap.services.path import find_command


def which(name: Annotated[str, typer.Argument(help="外部命令名，例如 python3")]) -> None:
    """按 PATH 顺序显示所有匹配的可执行文件。"""
    if not name or "/" in name:
        fail("请输入命令名，不要包含目录路径", code=2)
    hits = find_command(read_entries(), name)
    if not hits:
        fail(f"PATH 中找不到可执行命令：{name}")
    table = Table()
    table.add_column("路径", overflow="fold")
    table.add_column("状态", no_wrap=True)
    for index, path in enumerate(hits):
        table.add_row(Text(str(path)), "被覆盖" if index else "优先使用")
    console.print(table)
