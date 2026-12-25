from pathlib import Path
from urllib.parse import quote

import pytest

from aythsrcli.config import ConfigError, load_config, resolve_config_path

FULL_CONFIG = """
s3:
  endpoint: https://s3.example.com/
  ak: test-ak
  sk: test-sk
  bucket: my-bucket
  region: auto
  force_path_style: true
  base_path: /uploads/
  public_path: https://cdn.example.com/uploads/
"""


def write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_full_s3_config(tmp_path: Path) -> None:
    config = load_config(write_config(tmp_path, FULL_CONFIG))

    assert config.s3 is not None
    s3 = config.s3
    assert s3.endpoint == "https://s3.example.com"
    assert s3.ak == "test-ak"
    assert s3.sk == "test-sk"
    assert s3.bucket == "my-bucket"
    assert s3.region == "auto"
    assert s3.force_path_style is True
    assert s3.base_path == "uploads"
    assert s3.public_path == "https://cdn.example.com/uploads"
    assert s3.object_key("abc123", "a.txt") == "uploads/abc123/a.txt"
    assert s3.public_url("abc123", "a.txt") == "https://cdn.example.com/uploads/abc123/a.txt"


def test_alias_keys_and_defaults(tmp_path: Path) -> None:
    text = """
    s3:
      endpoint_url: http://127.0.0.1:9000
      access_key_id: ak
      secret_access_key: sk
      bucket_name: bucket
      ForcePathStyle: false
      publicPath: https://files.example.com
    """
    s3 = load_config(write_config(tmp_path, text)).s3

    assert s3 is not None
    assert s3.endpoint == "http://127.0.0.1:9000"
    assert s3.region == "us-east-1"
    assert s3.force_path_style is False
    assert s3.base_path == ""
    assert s3.object_key("hash", "file.bin") == "hash/file.bin"
    assert s3.public_url("hash", "file.bin") == "https://files.example.com/hash/file.bin"


def test_public_url_percent_encodes_file_name(tmp_path: Path) -> None:
    s3 = load_config(write_config(tmp_path, FULL_CONFIG)).s3

    assert s3 is not None
    name = "我的 文件.txt"
    assert s3.object_key("h", name) == f"uploads/h/{name}"
    assert s3.public_url("h", name) == f"https://cdn.example.com/uploads/h/{quote(name)}"


def test_missing_config_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="配置文件不存在"):
        load_config(tmp_path / "missing.yaml")


def test_missing_s3_section_is_allowed(tmp_path: Path) -> None:
    config = load_config(write_config(tmp_path, "other: 1\n"))

    assert config.s3 is None


def test_invalid_endpoint(tmp_path: Path) -> None:
    text = FULL_CONFIG.replace("https://s3.example.com/", "s3.example.com")
    with pytest.raises(ConfigError, match="endpoint"):
        load_config(write_config(tmp_path, text))


def test_empty_public_path(tmp_path: Path) -> None:
    text = FULL_CONFIG.replace("https://cdn.example.com/uploads/", "''")
    with pytest.raises(ConfigError, match="public_path"):
        load_config(write_config(tmp_path, text))


def test_unknown_s3_key_is_rejected(tmp_path: Path) -> None:
    text = FULL_CONFIG + "  bucketname: typo\n"
    with pytest.raises(ConfigError, match="bucketname"):
        load_config(write_config(tmp_path, text))


def test_non_mapping_yaml(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="必须是键值映射"):
        load_config(write_config(tmp_path, "- a\n- b\n"))


def test_invalid_yaml_syntax(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="不是合法的 YAML"):
        load_config(write_config(tmp_path, "s3: [unclosed\n"))


def test_resolve_config_path_prefers_argument(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AYTHSR_CONFIG", str(tmp_path / "from-env.yaml"))

    assert resolve_config_path("~/custom.yaml") == Path("~/custom.yaml").expanduser()
    assert resolve_config_path() == tmp_path / "from-env.yaml"


def test_resolve_config_path_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AYTHSR_CONFIG", raising=False)

    assert resolve_config_path() == Path("~/.aythsr.config.yaml").expanduser()


QUERY_CONFIG = (
    FULL_CONFIG
    + """  query_params:
    token: "a b"
    download: 1
    preview: true
    x-oss-process: image/resize,w_200
"""
)


def test_query_params_appended_to_public_url(tmp_path: Path) -> None:
    s3 = load_config(write_config(tmp_path, QUERY_CONFIG)).s3

    assert s3 is not None
    assert s3.public_url("abc123", "a.txt") == (
        "https://cdn.example.com/uploads/abc123/a.txt"
        "?token=a%20b&download=1&preview=true&x-oss-process=image/resize,w_200"
    )


def test_query_params_alias(tmp_path: Path) -> None:
    text = FULL_CONFIG + "  get_params:\n    foo: bar\n"
    s3 = load_config(write_config(tmp_path, text)).s3

    assert s3 is not None
    assert s3.query_params == {"foo": "bar"}
    assert s3.public_url("h", "a.txt") == (
        "https://cdn.example.com/uploads/h/a.txt?foo=bar"
    )


def test_no_query_params_means_plain_url(tmp_path: Path) -> None:
    s3 = load_config(write_config(tmp_path, FULL_CONFIG)).s3

    assert s3 is not None
    assert s3.query_params == {}
    assert s3.public_url("h", "a.txt") == "https://cdn.example.com/uploads/h/a.txt"


def test_query_params_must_be_mapping(tmp_path: Path) -> None:
    text = FULL_CONFIG + "  query_params: token=abc\n"
    with pytest.raises(ConfigError, match="query_params"):
        load_config(write_config(tmp_path, text))


def test_query_params_rejects_nested_value(tmp_path: Path) -> None:
    text = FULL_CONFIG + "  query_params:\n    tags: [1, 2]\n"
    with pytest.raises(ConfigError, match="query_params.tags"):
        load_config(write_config(tmp_path, text))


def test_query_params_rejects_empty_key(tmp_path: Path) -> None:
    text = FULL_CONFIG + '  query_params:\n    "": bar\n'
    with pytest.raises(ConfigError, match="query_params"):
        load_config(write_config(tmp_path, text))
