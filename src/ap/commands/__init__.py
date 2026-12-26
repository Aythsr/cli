"""Typer command implementations and registration."""

from __future__ import annotations

import typer

from ap.commands.config import config_app
from ap.commands.info import info
from ap.commands.path import path_app
from ap.commands.port import port_app
from ap.commands.s3 import s3_app
from ap.commands.update import update


def register_commands(app: typer.Typer) -> None:
    """Attach all first-level commands to the root app."""
    app.command()(info)
    app.command()(update)
    app.add_typer(path_app, name="path")
    app.add_typer(port_app, name="port")
    app.add_typer(s3_app, name="s3")
    app.add_typer(config_app, name="config")


__all__ = ["register_commands"]
