"""Configuration loading for aythsrcli.

The config file defaults to ``~/.aythsr.config.yaml`` and can be overridden
with ``--config`` or the ``AYTHSR_CONFIG`` environment variable.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import yaml
from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)

DEFAULT_CONFIG_PATH = Path("~/.aythsr.config.yaml")
CONFIG_PATH_ENV = "AYTHSR_CONFIG"


class ConfigError(Exception):
    """Raised when the configuration file is missing or invalid."""


class S3Config(BaseModel):
    """S3 settings from the ``s3:`` section of the config file."""

    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    endpoint: str = Field(validation_alias=AliasChoices("endpoint", "endpoint_url"))
    ak: str = Field(validation_alias=AliasChoices("ak", "access_key", "access_key_id"))
    sk: str = Field(validation_alias=AliasChoices("sk", "secret_key", "secret_access_key"))
    bucket: str = Field(validation_alias=AliasChoices("bucket", "bucket_name"))
    region: str = "us-east-1"
    force_path_style: bool = Field(
        default=True,
        validation_alias=AliasChoices(
            "force_path_style",
            "forcePathStyle",
            "ForcePathStyle",
            "path_style",
        ),
    )
    base_path: str = Field(default="", validation_alias=AliasChoices("base_path", "basePath"))
    public_path: str = Field(validation_alias=AliasChoices("public_path", "publicPath"))

    @field_validator("endpoint")
    @classmethod
    def _check_endpoint(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("endpoint 必须是 http(s):// 开头的完整 URL")
        return value

    @field_validator("ak", "sk", "bucket", "region")
    @classmethod
    def _check_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("不能为空")
        return value

    @field_validator("base_path")
    @classmethod
    def _check_base_path(cls, value: str) -> str:
        return value.strip().strip("/")

    @field_validator("public_path")
    @classmethod
    def _check_public_path(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        if not value:
            raise ValueError("不能为空")
        return value

    def object_key(self, content_hash: str, file_name: str) -> str:
        """Object key in the bucket, without a leading slash."""
        parts = [self.base_path] if self.base_path else []
        parts += [content_hash, file_name]
        return "/".join(parts)

    def public_url(self, content_hash: str, file_name: str) -> str:
        """Public URL of an uploaded object (file name is percent-encoded)."""
        return f"{self.public_path}/{content_hash}/{quote(file_name)}"


class AppConfig(BaseModel):
    """Top-level config. Unknown top-level keys are ignored for forward compatibility."""

    model_config = ConfigDict(extra="ignore")

    s3: S3Config | None = None


def resolve_config_path(path: str | os.PathLike[str] | None = None) -> Path:
    """Return the config path: explicit argument > env var > default."""
    if path is not None:
        return Path(path).expanduser()
    env_path = os.environ.get(CONFIG_PATH_ENV)
    if env_path:
        return Path(env_path).expanduser()
    return DEFAULT_CONFIG_PATH.expanduser()


def load_config(path: str | os.PathLike[str] | None = None) -> AppConfig:
    """Load and validate the YAML config file."""
    config_path = resolve_config_path(path)
    if not config_path.is_file():
        raise ConfigError(f"配置文件不存在: {config_path}")

    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"无法读取配置文件 {config_path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"配置文件不是合法的 YAML ({config_path}): {exc}") from exc

    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ConfigError(f"配置文件顶层必须是键值映射: {config_path}")

    try:
        return AppConfig.model_validate(raw)
    except ValidationError as exc:
        details = "; ".join(_format_validation_error(error) for error in exc.errors())
        raise ConfigError(f"配置文件校验失败 ({config_path}): {details}") from exc


def _format_validation_error(error: dict[str, Any]) -> str:
    location = ".".join(str(part) for part in error.get("loc", ())) or "(root)"
    message = str(error.get("msg", "invalid value")).removeprefix("Value error, ")
    return f"{location}: {message}"
