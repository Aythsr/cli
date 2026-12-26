"""Resolve compatible PyPI releases and update the active installation."""

from __future__ import annotations

import json
import subprocess
import sys
from http.client import HTTPException
from importlib.metadata import distribution
from pathlib import Path
from urllib.request import urlopen

from packaging.specifiers import SpecifierSet
from packaging.version import Version

PACKAGE = "aythsr-ap-cli"
PYPI = f"https://pypi.org/pypi/{PACKAGE}/json"


class UpdateError(Exception):
    pass


def resolve_version(requested: Version | None, pre: bool) -> Version:
    python = ".".join(map(str, sys.version_info[:3]))
    try:
        with urlopen(PYPI, timeout=10) as response:
            releases = json.load(response)["releases"]
        candidates = []
        for name, files in releases.items():
            version = Version(name)
            if requested is not None:
                if version != requested:
                    continue
            elif version.is_prerelease and not pre:
                continue
            if any(
                not file["yanked"] and python in SpecifierSet(file.get("requires_python") or "")
                for file in files
            ):
                candidates.append(version)
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise UpdateError(f"无法获取 PyPI 版本信息：{exc}") from exc
    if not candidates:
        raise UpdateError(f"PyPI 上找不到兼容 Python {python} 的可用版本")
    return max(candidates)


def install_command(target: Version, force: bool) -> list[str]:
    prefix = Path(sys.prefix)
    spec = f"{PACKAGE}=={target}"
    if (prefix / "uv-receipt.toml").is_file():
        # 重新安装也能将从本地目录安装的工具切换到包索引。
        return ["uv", "tool", "install", spec, "--force", "--refresh-package", PACKAGE]
    if (prefix / "pipx_metadata.json").is_file():
        command = ["pipx", "runpip", PACKAGE]
    elif (distribution(PACKAGE).read_text("INSTALLER") or "").strip() == "pip":
        command = [sys.executable, "-m", "pip"]
    else:
        raise UpdateError("无法识别安装方式，请使用原包管理器更新")
    command.extend(["install", "--upgrade"])
    if force:
        command.append("--force-reinstall")
    return [*command, spec]


def install(target: Version, force: bool) -> None:
    command = install_command(target, force)
    try:
        subprocess.run(command, check=True)
        # 用新进程读取安装结果，避免旧模块和元数据缓存。
        installed = subprocess.check_output(
            [
                sys.executable,
                "-c",
                f"from importlib.metadata import version; print(version('{PACKAGE}'))",
            ],
            text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise UpdateError("更新或版本验证失败，请检查包管理器、网络及镜像同步状态") from exc
    if installed != str(target):
        raise UpdateError(f"当前环境检测到版本 {installed}，与目标版本 {target} 不一致")
