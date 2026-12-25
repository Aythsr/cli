"""Command-line entry point for ap."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ap import __version__
from ap.commands import register_commands
from ap.core.config import CONFIG_PATH_ENV
from ap.core.console import console
from ap.core.context import CliContext

app = typer.Typer(
    name="ap",
    help="Aythsr's personal CLI toolbox.",
    no_args_is_help=True,
    add_completion=True,
)


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"ap {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-V",
            callback=_version_callback,
            is_eager=True,
            help="Show version and exit.",
        ),
    ] = False,
    config: Annotated[
        Path | None,
        typer.Option(
            "--config",
            "-c",
            envvar=CONFIG_PATH_ENV,
            help="配置文件路径（默认 ~/.aythsr.config.yaml）。",
        ),
    ] = None,
) -> None:
    """Aythsr's personal CLI toolbox."""
    ctx.obj = CliContext(config_path=config)


register_commands(app)


if __name__ == "__main__":
    app()
