"""``ap s3 upload`` command."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ap.core.console import err_console
from ap.core.context import fail, require_s3_config
from ap.services import s3 as s3_service


def upload(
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
    config = require_s3_config(ctx)

    for file in files:
        if not file.exists():
            fail(f"文件不存在: {file}")
        if not file.is_file():
            fail(f"不是普通文件: {file}")

    from botocore.exceptions import BotoCoreError, ClientError

    try:
        client = s3_service.build_client(config)
    except Exception as exc:
        fail(f"无法创建 S3 客户端: {exc}")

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
