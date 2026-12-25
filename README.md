# aythsrcli

Aythsr's personal CLI toolbox.

## 开发

```bash
# 安装依赖（含 dev 组）
uv sync

# 以开发模式运行
uv run aythsrcli --help
uv run aythsrcli --version
uv run aythsrcli info

# 运行测试与代码检查
uv run pytest
uv run ruff check .
```

## 安装为全局命令

```bash
uv tool install .
```

安装后即可在任意目录直接运行 `aythsrcli`。

## 项目结构

```text
src/aythsrcli/
├── __init__.py   # 包元信息与版本号
├── __main__.py   # 支持 python -m aythsrcli
└── cli.py        # Typer 应用，所有子命令入口
tests/
└── test_cli.py   # CLI 测试
```
