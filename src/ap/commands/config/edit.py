"""Open the active configuration file for editing."""

from __future__ import annotations

import subprocess
from shutil import which

import typer

from ap.core.config import resolve_config_path
from ap.core.context import fail, get_context


def edit(ctx: typer.Context) -> None:
    """依次尝试 vim、vi 和系统默认应用，打开配置文件。"""
    target = resolve_config_path(get_context(ctx).config_path).absolute()
    if not target.exists():
        fail(f"配置文件不存在，请先运行 ap config init 生成模板：{target}", code=2)
    if not target.is_file():
        fail(f"配置路径不是普通文件：{target}", code=2)

    for name in ("vim", "vi", "open", "xdg-open"):
        executable = which(name)
        if executable:
            try:
                subprocess.run([executable, str(target)], check=True)
            except OSError as exc:
                fail(f"无法启动 {name}：{exc}")
            except subprocess.CalledProcessError as exc:
                fail(f"{name} 退出异常（退出码 {exc.returncode}）")
            return
    fail("找不到可用的编辑器，请安装 vim、vi 或系统打开工具（open、xdg-open）")
