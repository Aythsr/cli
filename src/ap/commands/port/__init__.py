from __future__ import annotations

import typer

from ap.commands.port.kill import kill
from ap.commands.port.query import list_ports, show

port_app = typer.Typer(help="查询和管理 TCP 和 UDP 端口。", no_args_is_help=True)
port_app.command("list")(list_ports)
port_app.command("show")(show)
port_app.command("kill")(kill)
