from __future__ import annotations

from typing import Annotated

import psutil
import typer
from rich.table import Table
from rich.text import Text

from ap.core.console import console
from ap.core.context import fail
from ap.services import port as service

Port = Annotated[int, typer.Argument(min=1, max=65535, help="端口号")]
Tcp = Annotated[bool, typer.Option("--tcp", help="仅匹配 TCP 监听端口。")]
Udp = Annotated[bool, typer.Option("--udp", help="仅匹配 UDP 端口。")]
IncludeConnected = Annotated[bool, typer.Option("--all", help="同时包含已连接的 UDP 套接字。")]
Sudo = Annotated[bool, typer.Option("--sudo", help="直接使用管理员权限查询。")]


def display(
    port: int | None, sudo: bool, tcp: bool, udp: bool, include_connected: bool
) -> list[service.Listener]:
    if tcp and udp:
        fail("--tcp 和 --udp 不能同时使用，省略两者即可查询所有协议", code=2)
    kind = "tcp" if tcp else "udp" if udp else "inet"
    try:
        rows = service.listeners(port, sudo, kind, include_connected)
    except (service.PortError, psutil.Error, OSError) as exc:
        fail(f"查询失败：{exc}")
    if not rows:
        console.print("未发现符合条件的端口占用进程")
        return []
    table = Table("协议", "端口", "PID", "进程", "用户", "本地地址")
    for row in rows:
        table.add_row(
            row.protocol, str(row.port), str(row.pid), Text(row.name), Text(row.user), row.address
        )
    console.print(table)
    return rows


def list_ports(
    sudo: Sudo = False,
    tcp: Tcp = False,
    udp: Udp = False,
    include_connected: IncludeConnected = False,
) -> None:
    """列出 TCP 监听端口和 UDP 绑定端口。"""
    display(None, sudo, tcp, udp, include_connected)


def show(
    port: Port,
    sudo: Sudo = False,
    tcp: Tcp = False,
    udp: Udp = False,
    include_connected: IncludeConnected = False,
) -> None:
    """查询指定端口的占用进程。"""
    display(port, sudo, tcp, udp, include_connected)
