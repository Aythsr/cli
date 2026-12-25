"""Command-line entry point for aythsrcli."""

from __future__ import annotations

import platform
import sys
from typing import Annotated

import typer
from rich.console import Console

from aythsrcli import __version__

app = typer.Typer(
    name="aythsrcli",
    help="Aythsr's personal CLI toolbox.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"aythsrcli {__version__}")
        raise typer.Exit()


@app.callback()
def main(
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
) -> None:
    """Aythsr's personal CLI toolbox."""


@app.command()
def info() -> None:
    """Show runtime environment information."""
    console.print(f"aythsrcli: [bold]{__version__}[/bold]")
    console.print(f"python:    {platform.python_version()} ({sys.executable})")
    console.print(f"platform:  {platform.system()} {platform.release()} ({platform.machine()})")


if __name__ == "__main__":
    app()
