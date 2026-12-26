"""Config command group (``ap config ...``)."""

from __future__ import annotations

import typer

from ap.commands.config.edit import edit
from ap.commands.config.init import init

config_app = typer.Typer(
    name="config",
    help="配置文件管理命令。",
    no_args_is_help=True,
)
config_app.command("init")(init)
config_app.command("edit")(edit)

__all__ = ["config_app"]
