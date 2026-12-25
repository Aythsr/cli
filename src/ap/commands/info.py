"""``ap info`` command."""

from __future__ import annotations

import platform
import sys

from ap import __version__
from ap.core.console import console


def info() -> None:
    """Show runtime environment information."""
    console.print(f"ap: [bold]{__version__}[/bold]")
    console.print(f"python:    {platform.python_version()} ({sys.executable})")
    console.print(f"platform:  {platform.system()} {platform.release()} ({platform.machine()})")
