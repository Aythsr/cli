from __future__ import annotations

import typer

from ap.commands.path.inspect import check, list_paths
from ap.commands.path.which import which

path_app = typer.Typer(help="检查 PATH 目录和命令查找顺序。", no_args_is_help=True)
path_app.command("list")(list_paths)
path_app.command("check")(check)
path_app.command("which")(which)
