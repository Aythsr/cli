from __future__ import annotations

from typing import Annotated

import psutil
import typer

from ap.commands.port.query import IncludeConnected, Port, Sudo, Tcp, Udp, display
from ap.core.console import console, err_console
from ap.services import port as service


def kill(
    port: Port,
    force: Annotated[bool, typer.Option("--force", "-f", help="发送 SIGKILL 强制结束。")] = False,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="跳过结束确认。")] = False,
    sudo: Sudo = False,
    tcp: Tcp = False,
    udp: Udp = False,
    include_connected: IncludeConnected = False,
) -> None:
    """结束指定端口的所有匹配进程。"""
    targets = {}
    for row in display(port, sudo, tcp, udp, include_connected):
        targets.setdefault(row.pid, row)
    if not targets:
        raise typer.Exit(1)
    signal = "SIGKILL" if force else "SIGTERM"
    if not yes and not typer.confirm(f"向以上 {len(targets)} 个进程发送 {signal}？"):
        console.print("已取消")
        return
    failed = False
    for row in targets.values():
        try:
            service.stop(row, force)
        except (service.PortError, psutil.Error, OSError) as exc:
            err_console.print(f"结束进程 {row.pid} 失败：{exc}")
            failed = True
        else:
            console.print(f"已向进程 {row.pid} 发送 {signal}")
    if failed:
        raise typer.Exit(1)
