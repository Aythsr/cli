from __future__ import annotations

from typing import Annotated

import typer

from ap import __version__
from ap.core.context import fail


def update(
    check: Annotated[bool, typer.Option("--check", help="仅检查版本，不安装。")] = False,
    pre: Annotated[bool, typer.Option("--pre", help="允许选择预发布版本。")] = False,
    force: Annotated[bool, typer.Option("--force", help="即使版本相同也重新安装。")] = False,
    version: Annotated[str | None, typer.Option("--version", help="指定目标版本，可降级。")] = None,
) -> None:
    """从 PyPI 检查并更新 ap，默认选择最新正式版。"""
    from packaging.version import InvalidVersion, Version

    from ap.services import update as service

    try:
        requested = Version(version) if version is not None else None
    except InvalidVersion:
        fail("版本号格式无效", code=2)
    current = Version(__version__)
    typer.echo(f"当前版本 {current}，正在查询 PyPI…")
    try:
        target = service.resolve_version(requested, pre)
        typer.echo(f"目标版本 {target}")
        if requested is None and target < current:
            typer.echo("当前版本高于可用版本，不自动降级。")
            return
        if current == target and (check or not force):
            typer.echo("当前已是目标版本，无需更新。")
            return
        if check:
            typer.echo("可安装该版本。")
            return
        typer.echo(f"正在安装 {target}…")
        service.install(target, force)
    except service.UpdateError as exc:
        fail(str(exc))
    typer.echo(f"更新成功：{current} → {target}")
