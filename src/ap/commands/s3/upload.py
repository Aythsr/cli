"""``ap s3 upload`` command."""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from threading import Lock
from typing import Annotated

import typer
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    TaskProgressColumn,
    TextColumn,
    TransferSpeedColumn,
)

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
    jobs: Annotated[
        int, typer.Option("--jobs", "-j", min=1, help="同时上传的文件数，设为 1 串行上传。")
    ] = 4,
    no_progress: Annotated[
        bool, typer.Option("--no-progress", help="关闭上传进度条。")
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

    from boto3.exceptions import S3UploadFailedError
    from botocore.exceptions import BotoCoreError, ClientError

    try:
        client = s3_service.build_client(config)
    except Exception as exc:
        fail(f"无法创建 S3 客户端: {exc}")

    results: list[s3_service.UploadResult] = []
    failures: list[tuple[Path, Exception]] = []
    show_progress = not no_progress and sys.stderr.isatty()
    with Progress(
        TextColumn("{task.description}", markup=False),
        BarColumn(),
        TaskProgressColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        console=err_console,
        transient=True,
        disable=not show_progress,
    ) as progress:
        key_locks: dict[str, Lock] = {}

        def upload_one(index: int, file: Path) -> s3_service.UploadResult:
            task = None
            try:
                if show_progress:
                    size = file.stat().st_size
                    task = progress.add_task(f"{index}/{len(files)} {file.name}", total=size)
                result = s3_service.upload_file(
                    config,
                    file,
                    client=client,
                    skip_existing=not force,
                    on_progress=partial(progress.advance, task) if task is not None else None,
                    key_locks=key_locks,
                )
                if task is not None and not result.skipped:
                    progress.update(task, completed=size, refresh=True)
                return result
            finally:
                if task is not None:
                    progress.remove_task(task)

        with ThreadPoolExecutor(max_workers=min(jobs, len(files))) as pool:
            futures = [pool.submit(upload_one, i, file) for i, file in enumerate(files, 1)]
            for file, future in zip(files, futures, strict=True):
                try:
                    results.append(future.result())
                except (BotoCoreError, ClientError, S3UploadFailedError, OSError) as exc:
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
