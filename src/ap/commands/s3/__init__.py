"""S3 command group (``ap s3 ...``)."""

from __future__ import annotations

import typer

from ap.commands.s3.upload import upload

s3_app = typer.Typer(
    name="s3",
    help="S3 object storage commands.",
    no_args_is_help=True,
)
s3_app.command("upload")(upload)

__all__ = ["s3_app"]
