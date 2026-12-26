from __future__ import annotations

import json
import socket
import subprocess
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import psutil
import pytest

from ap.services import port

row = port.Listener(8080, 42, "demo", "user", "::", 123.0)


def connection(number=8080, pid=42, status=psutil.CONN_LISTEN):
    return SimpleNamespace(
        type=socket.SOCK_STREAM,
        raddr=(),
        pid=pid,
        status=status,
        laddr=SimpleNamespace(ip="::", port=number),
    )


@pytest.fixture
def backend(monkeypatch):
    proc = MagicMock(pid=42)
    proc.name.return_value = "demo"
    proc.username.return_value = "user"
    proc.create_time.return_value = 123.0
    proc.net_connections.return_value = [connection()]
    query = Mock(return_value=[connection(), connection(80), connection(status="ESTABLISHED")])
    run = Mock(return_value=SimpleNamespace(stdout=json.dumps([row])))
    monkeypatch.setattr(port.os, "geteuid", lambda: 501)
    monkeypatch.setattr(psutil, "Process", Mock(return_value=proc))
    monkeypatch.setattr(psutil, "net_connections", query)
    monkeypatch.setattr(port.subprocess, "run", run)
    return proc, query, run


def test_local(backend):
    proc, _, run = backend
    assert port.listeners(8080) == [row]
    port.stop(row, False)
    proc.terminate.assert_called_once()
    port.stop(row, True)
    proc.kill.assert_called_once()
    run.assert_not_called()


@pytest.mark.parametrize("reason", ["denied", "permission", "missing", "explicit"])
def test_sudo(backend, reason, monkeypatch):
    monkeypatch.setattr(port.sys.stdin, "isatty", lambda: False)
    _, query, run = backend
    if reason == "denied":
        query.side_effect = psutil.AccessDenied()
    elif reason == "permission":
        query.side_effect = PermissionError()
    elif reason == "missing":
        query.return_value = [connection(pid=None)]
    assert port.listeners(8080, reason == "explicit") == [row]
    cmd = run.call_args.args[0]
    assert cmd[:2] == ["/usr/bin/sudo", "-n"]
    assert json.loads(cmd[-1]) == ["query", 8080, "inet", False]
    if reason == "explicit":
        query.assert_not_called()


def test_root_no_retry(backend, monkeypatch):
    _, query, run = backend
    monkeypatch.setattr(port.os, "geteuid", lambda: 0)
    query.side_effect = psutil.AccessDenied()
    with pytest.raises(port.PortError):
        port.listeners(sudo=True)
    run.assert_not_called()


def test_signal_retry(backend, monkeypatch):
    proc, _, run = backend
    monkeypatch.setattr(port.sys.stdin, "isatty", lambda: True)
    proc.kill.side_effect = psutil.AccessDenied()
    port.stop(row, True)
    cmd = run.call_args.args[0]
    assert "-n" not in cmd
    assert json.loads(cmd[-1]) == ["signal", list(row), True]
    run.side_effect = subprocess.CalledProcessError(1, cmd)
    with pytest.raises(port.PortError):
        port.stop(row, True)


def test_stale(backend):
    proc, _, run = backend
    with pytest.raises(port.PortError):
        port.stop(row._replace(created=124), True)
    proc.net_connections.return_value = []
    with pytest.raises(port.PortError):
        port.stop(row, True)
    proc.kill.assert_not_called()
    run.assert_not_called()


def test_udp_bindings(backend):
    proc, query, _ = backend
    bound, connected, unbound = connection(), connection(8081), connection(0)
    for conn in (bound, connected, unbound):
        conn.type = socket.SOCK_DGRAM
        conn.status = psutil.CONN_NONE
    connected.raddr = ("::1", 53)
    query.return_value = [bound, connected, unbound]
    udp = row._replace(protocol="UDP")
    assert port.listeners(kind="udp") == [udp]
    query.assert_called_with(kind="udp")
    assert port.listeners(include_connected=True) == [udp, udp._replace(port=8081, connected=True)]
    proc.net_connections.return_value = [bound]
    port.stop(udp, False)
    proc.terminate.assert_called_once()
    proc.net_connections.assert_called_with(kind="udp")
    bound.raddr = connected.raddr
    with pytest.raises(port.PortError):
        port.stop(udp, True)
    proc.kill.assert_not_called()


def test_udp_sudo(backend):
    _, _, run = backend
    port.listeners(8080, True, "udp", True)
    assert json.loads(run.call_args.args[0][-1]) == ["query", 8080, "udp", True]
