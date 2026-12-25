"""CLI context and helpers shared by commands."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

import typer

from ap.core.config import ConfigError, S3Config, load_config, resolve_config_path
from ap.core.console import err_console


@dataclass
class CliContext:
    """Values passed from the root callback to subcommands."""

    config_path: Path | None = None


def fail(message: str, code: int = 1) -> NoReturn:
    """Print an error to stderr and exit with the given code."""
    err_console.print(f"[red]错误:[/red] {message}")
    raise typer.Exit(code)


def get_context(ctx: typer.Context) -> CliContext:
    """Return the typed CLI context (or an empty one when invoked directly)."""
    return ctx.obj if isinstance(ctx.obj, CliContext) else CliContext()


def require_s3_config(ctx: typer.Context) -> S3Config:
    """Load the config file and return its validated ``s3`` section."""
    cli_context = get_context(ctx)
    try:
        config = load_config(cli_context.config_path)
    except ConfigError as exc:
        fail(str(exc), code=2)
    if config.s3 is None:
        path = resolve_config_path(cli_context.config_path)
        fail(f"配置文件中缺少 s3 配置段: {path}", code=2)
    return config.s3
