"""TCP and UDP socket discovery and narrowly scoped sudo retries."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import psutil


class PortError(Exception):
    pass


class Listener(NamedTuple):
    port: int
    pid: int
    name: str
    user: str
    address: str
    created: float
    protocol: str = "TCP"
    connected: bool = False


def _protocol(conn, port: int | None, include_connected: bool) -> str | None:
    if not conn.laddr or not conn.laddr.port or (port and conn.laddr.port != port):
        return None
    if conn.type == socket.SOCK_STREAM and conn.status == psutil.CONN_LISTEN:
        return "TCP"
    if conn.type == socket.SOCK_DGRAM and (include_connected or not conn.raddr):
        return "UDP"
    return None


def _query(port: int | None, kind: str, include_connected: bool) -> list[Listener]:
    rows = set()
    for conn in psutil.net_connections(kind=kind):
        protocol = _protocol(conn, port, include_connected)
        if not protocol:
            continue
        if conn.pid is None:
            raise psutil.AccessDenied()
        try:
            proc = psutil.Process(conn.pid)
            with proc.oneshot():
                rows.add(
                    Listener(
                        conn.laddr.port,
                        proc.pid,
                        proc.name(),
                        proc.username(),
                        conn.laddr.ip,
                        proc.create_time(),
                        protocol,
                        bool(conn.raddr),
                    )
                )
        except psutil.NoSuchProcess:
            continue
    return sorted(rows)


def _signal(row: Listener, force: bool) -> None:
    if row.pid <= 1:
        raise PortError("拒绝结束系统保留进程")
    proc = psutil.Process(row.pid)
    if proc.create_time() != row.created or not any(
        _protocol(c, row.port, row.connected) == row.protocol
        and bool(c.raddr) == row.connected
        and c.laddr.ip == row.address
        for c in proc.net_connections(kind=row.protocol.lower())
    ):
        raise PortError(f"进程或绑定端口已变化，取消操作（PID {row.pid}）")
    if force:
        proc.kill()
    else:
        proc.terminate()


def _sudo(*args: object) -> str:
    command = ["/usr/bin/sudo"]
    if not sys.stdin.isatty():
        command.append("-n")
    else:
        print("需要管理员权限，正在通过 sudo 执行端口操作。", file=sys.stderr)
    command.extend([sys.executable, "-I", str(Path(__file__).resolve()), json.dumps(args)])
    try:
        return subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise PortError("管理员操作失败，请检查 sudo 权限或在交互式终端重试") from exc


def listeners(
    port: int | None = None, sudo: bool = False, kind: str = "inet", include_connected: bool = False
) -> list[Listener]:
    if not sudo or os.geteuid() == 0:
        try:
            return _query(port, kind, include_connected)
        except (psutil.AccessDenied, PermissionError) as exc:
            if os.geteuid() == 0:
                raise PortError("管理员权限下仍无法读取端口信息") from exc
    data = _sudo("query", port, kind, include_connected)
    return [Listener(*row) for row in json.loads(data)]


def stop(row: Listener, force: bool) -> None:
    try:
        _signal(row, force)
    except (psutil.AccessDenied, PermissionError) as exc:
        if os.geteuid() == 0:
            raise PortError(f"无权结束进程 {row.pid}") from exc
        _sudo("signal", row, force)


if __name__ == "__main__":
    try:
        action, *params = json.loads(sys.argv[1])
        if action == "query":
            print(json.dumps(_query(*params)))
        elif action == "signal":
            _signal(Listener(*params[0]), params[1])
        else:
            sys.exit("未知端口操作")
    except (psutil.Error, OSError, PortError) as error:
        sys.exit(f"端口操作失败：{error}")
