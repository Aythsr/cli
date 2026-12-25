"""Command-line entry point for aythsrcli."""

from __future__ import annotations

import platform
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, NoReturn

import typer
from rich.console import Console

from aythsrcli import __version__
from aythsrcli import s3 as s3_service
from aythsrcli.config import (
    CONFIG_PATH_ENV,
    ConfigError,
    S3Config,
    load_config,
    resolve_config_path,
)

app = typer.Typer(
    name="aythsrcli",
    help="Aythsr's personal CLI toolbox.",
    no_args_is_help=True,
    add_completion=False,
)
s3_app = typer.Typer(
    name="s3",
    help="S3 object storage commands.",
    no_args_is_help=True,
)
app.add_typer(s3_app, name="s3")

console = Console()
err_console = Console(stderr=True)


@dataclass
class CliContext:
    config_path: Path | None = None


def _fail(message: str, code: int = 1) -> NoReturn:
    err_console.print(f"[red]错误:[/red] {message}")
    raise typer.Exit(code)


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"aythsrcli {__version__}")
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


@app.command()
def info() -> None:
    """Show runtime environment information."""
    console.print(f"aythsrcli: [bold]{__version__}[/bold]")
    console.print(f"python:    {platform.python_version()} ({sys.executable})")
    console.print(f"platform:  {platform.system()} {platform.release()} ({platform.machine()})")


def _require_s3_config(ctx: typer.Context) -> S3Config:
    config_path = ctx.obj.config_path if isinstance(ctx.obj, CliContext) else None
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        _fail(str(exc), code=2)
    if config.s3 is None:
        path = resolve_config_path(config_path)
        _fail(f"配置文件中缺少 s3 配置段: {path}", code=2)
    return config.s3


@s3_app.command("upload")
def s3_upload(
    ctx: typer.Context,
    files: Annotated[
        list[Path],
        typer.Argument(
            metavar="FILE",
            help="要上传的文件，可同时传多个。",
        ),
    ],
    force: Annotated[
        bool,
        typer.Option("--force", "-f", help="忽略远端已存在的对象，强制重新上传。"),
    ] = False,
) -> None:
    """上传文件到 S3（对象路径 <base_path>/<hash>/<文件名>），并输出公共访问链接。

    内容相同的文件会映射到同一路径；远端已存在时默认跳过上传，用 --force 可强制重传。
    """
    config = _require_s3_config(ctx)

    for file in files:
        if not file.exists():
            _fail(f"文件不存在: {file}")
        if not file.is_file():
            _fail(f"不是普通文件: {file}")

    from botocore.exceptions import BotoCoreError, ClientError

    try:
        client = s3_service.build_client(config)
    except Exception as exc:
        _fail(f"无法创建 S3 客户端: {exc}")

    results: list[s3_service.UploadResult] = []
    failures: list[tuple[Path, Exception]] = []
    for file in files:
        try:
            results.append(
                s3_service.upload_file(
                    config, file, client=client, skip_existing=not force
                )
            )
        except (BotoCoreError, ClientError, OSError) as exc:
            failures.append((file, exc))

    if results:
        typer.echo(f"上传完成 {len(results)} 项")
        for index, result in enumerate(results, start=1):
            status = "已存在，跳过上传" if result.skipped else "上传成功"
            typer.echo(f"{index}. {result.path.name} {status}，访问链接为：{result.url}")

    for file, exc in failures:
        err_console.print(f"[red]错误:[/red] 上传失败 {file}: {exc}")

    if failures:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
