"""``ap config init`` command."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ap.core.config import CONFIG_TEMPLATE, resolve_config_path
from ap.core.console import console
from ap.core.context import fail, get_context


def init(
    ctx: typer.Context,
    path: Annotated[
        Path | None,
        typer.Option(
            "--path",
            "-p",
            help="输出文件路径（默认取 --config/AYTHSR_CONFIG，否则 ~/.aythsr.config.yaml）。",
        ),
    ] = None,
    force: Annotated[
        bool,
        typer.Option("--force", "-f", help="文件已存在时覆盖。"),
    ] = False,
) -> None:
    """生成配置文件模板（包含带注释的 s3 配置项）。"""
    cli_context = get_context(ctx)
    target = resolve_config_path(path if path is not None else cli_context.config_path)

    if target.is_dir():
        fail(f"无法写入配置文件 {target}: 目标是一个目录")
    if target.exists() and not force:
        fail(f"配置文件已存在: {target}（使用 --force 覆盖）")

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(CONFIG_TEMPLATE, encoding="utf-8")
    except OSError as exc:
        fail(f"无法写入配置文件 {target}: {exc}")

    console.print(f"已生成配置模板: {target}")
    console.print("请编辑其中的 s3 配置后运行：ap s3 upload <FILE>")
