from __future__ import annotations

from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from ap.cli import app
from ap.services import port

runner = CliRunner()
row = port.Listener(8080, 42, "demo", "user", "::", 123.0)


@pytest.fixture
def actions(monkeypatch):
    query = Mock(return_value=[row, row._replace(protocol="UDP")])
    stop = Mock()
    monkeypatch.setattr(port, "listeners", query)
    monkeypatch.setattr(port, "stop", stop)
    return query, stop


def test_query(actions):
    query, _ = actions
    result = runner.invoke(app, ["port", "list", "--sudo"])
    assert result.exit_code == 0 and "demo" in result.output
    query.assert_called_once_with(None, True, "inet", False)
    result = runner.invoke(app, ["port", "show", "8080"])
    assert result.exit_code == 0 and "8080" in result.output
    query.assert_called_with(8080, False, "inet", False)


@pytest.mark.parametrize("number", ["0", "65536", "abc"])
def test_invalid_port(actions, number):
    assert runner.invoke(app, ["port", "kill", number]).exit_code == 2
    actions[0].assert_not_called()


def test_kill(actions):
    _, stop = actions
    args = ["port", "kill", "8080"]
    assert runner.invoke(app, args + ["-f"], input="n\n").exit_code == 0
    stop.assert_not_called()
    assert runner.invoke(app, args, input="y\n").exit_code == 0
    stop.assert_called_once_with(row, False)
    stop.reset_mock()
    assert runner.invoke(app, args + ["-f", "-y"]).exit_code == 0
    stop.assert_called_once_with(row, True)


def test_missing_and_failure(actions):
    query, stop = actions
    stop.side_effect = port.PortError("拒绝")
    args = ["port", "kill", "8080", "-y"]
    result = runner.invoke(app, args)
    assert result.exit_code == 1 and "拒绝" in result.stderr
    query.return_value = []
    assert runner.invoke(app, args).exit_code == 1
    assert runner.invoke(app, ["port", "list"]).exit_code == 0


@pytest.mark.parametrize("command", [["list"], ["show", "8080"], ["kill", "8080", "-y"]])
def test_filters(actions, command):
    query, _ = actions
    args = ["port", *command]
    number = None if command == ["list"] else 8080
    result = runner.invoke(app, args + ["--udp", "--all"])
    assert result.exit_code == 0 and "UDP" in result.output
    query.assert_called_with(number, False, "udp", True)
    assert runner.invoke(app, args + ["--tcp"]).exit_code == 0
    query.assert_called_with(number, False, "tcp", False)
    assert runner.invoke(app, args + ["--udp", "--tcp"]).exit_code == 2
