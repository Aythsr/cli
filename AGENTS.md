# AGENTS.md

本文件面向在本仓库工作的 AI 编程助手，说明项目结构、常用命令与开发约定。

## 项目简介

`ap` 是 Aythsr 的个人 CLI 工具箱：Python 3.15+，用 `uv` 管理依赖与打包，Typer + Rich 构建命令行，
boto3 提供 S3 兼容存储上传。当前一级命令：`info`、`s3`（子命令 `upload`）。

- PyPI 发行包名：`aythsr-ap-cli`；安装后的命令与导入包名仍是 `ap`
  （`pyproject.toml` 里 `[tool.uv.build-backend] module-name = "ap"` 保持源码目录为 `src/ap/`）。

## 常用命令

```bash
uv sync                              # 同步依赖（含 dev 组）
uv run ap --help                     # 开发模式运行
uv run ap s3 upload ./somefile       # 上传文件（需要 ~/.aythsr.config.yaml）
uv run pytest                        # 运行测试
uv run ruff check .                  # 静态检查（可加 ruff format 前先确认团队风格）
uv build                             # 构建 dist/ 下的 sdist 与 wheel
uv tool install . --force            # 修改代码后刷新全局安装的 ap
```

- 测试若因临时目录报 `FileExistsError`，可用 `uv run pytest --basetemp="$(mktemp -d)"` 绕过。
- 在受限环境（`ps` 不可用）里 `--show-completion` 自动探测 shell 会失败，可改用
  `_TYPER_COMPLETE_TEST_DISABLE_SHELL_DETECTION=1 ap --show-completion zsh`。

## 发布（PyPI）

发布由 GitHub Actions 自动完成：`.github/workflows/publish.yml` 在推送 `vX.Y.Z`（含 `rc`/`a`/`b`）
tag 时触发，先跑 lint + 测试 + 构建，再通过 PyPI Trusted Publishing（OIDC，无 token）发布到
`https://pypi.org/project/aythsr-ap-cli/`。发布 job 要求 tag 与 `pyproject.toml` 的 `version` 一致。
`astral-sh/setup-uv` 没有浮动主版本 tag，必须写完整版本（当前 `@v10.4.2`）。

发布新版本步骤：

```bash
uv version --bump patch              # 或 minor/major；同步更新 pyproject.toml 与 uv.lock
git add pyproject.toml uv.lock && git commit -m "chore: release vX.Y.Z"
git tag -a vX.Y.Z -m vX.Y.Z
git push origin main --follow-tags   # 或 git push origin vX.Y.Z
```

- PyPI 端需先配置 Trusted Publisher：Owner `Aythsr`、Repository `cli`、Workflow name `publish.yml`、
  Environment name `pypi`（GitHub 仓库 Settings → Environments 中同名环境可自动创建）。
- 不要手动 `uv publish` 或提交 `dist/`；版本号一旦发布不可复用，已存在的版本需 bump 后再打 tag。

## 项目结构

```text
src/ap/
├── __init__.py            # 版本号 __version__
├── __main__.py            # python -m ap 入口
├── cli.py                 # 根 Typer 应用、全局选项（--version/--config）、注册一级命令
├── core/
│   ├── config.py          # 配置模型与加载校验（~/.aythsr.config.yaml，pydantic）
│   ├── console.py         # console / err_console
│   └── context.py         # CliContext、fail()、require_s3_config()
├── commands/
│   ├── __init__.py        # register_commands()：注册一级命令
│   ├── info.py            # ap info
│   ├── config/
│   │   ├── __init__.py    # config_app 命令组，注册 init
│   │   └── init.py        # ap config init（写入 CONFIG_TEMPLATE）
│   └── s3/
│       ├── __init__.py    # s3_app 命令组，注册 upload
│       └── upload.py      # ap s3 upload
└── services/
    ├── __init__.py
    └── s3.py              # boto3 客户端、file_hash、object_exists、upload_file
tests/
├── test_cli.py            # 根应用：版本、help、补全选项、info
├── core/test_config.py
├── commands/config/test_init.py
├── commands/s3/test_upload.py
└── services/test_s3.py
doc/                       # 命令文档（doc/s3/readme.md、doc/config/readme.md、doc/completion.md）
```

分层职责：`cli.py` 只负责组装根应用与全局选项；`commands/` 放 Typer 命令层（参数、输出、退出码）；
`services/` 放外部服务与业务逻辑（不依赖 Typer）；`core/` 放配置、控制台与上下文等共享基础设施。

## 开发约定

- **新增命令**：一级命令放 `commands/<name>.py` 并在 `commands/__init__.py` 的 `register_commands`
  中注册；带子命令的一级命令用 `commands/<name>/` 包（`__init__.py` 里创建子 `Typer` 并注册各子命令模块）。
  不要在 `cli.py` 里直接写命令实现，也不要在命令层直接创建 boto3 客户端（走 `services/`）。
- **配置**：默认 `~/.aythsr.config.yaml`，可用 `--config/-c` 或 `AYTHSR_CONFIG` 覆盖。
  `s3` 段用 pydantic 严格校验（`extra="forbid"`），字段支持别名（见 `doc/s3/readme.md`）。
  新增配置项时要同步更新 `core/config.py`、`CONFIG_TEMPLATE`（`ap config init` 的模板必须仍能通过校验）、README/doc、测试。
- **内容寻址**：`<hash>` 取文件内容 SHA-256 十六进制前 16 位（`services/s3.py` 的 `HASH_LENGTH`）；
  对象键 `<base_path>/<hash>/<file_name>`，公共链接 `<public_path>/<hash>/<file_name>`
  （文件名 URL 编码）+ `query_params`。
- **重复上传**：上传前 `head_object` 检查，已存在默认跳过（`UploadResult.skipped=True`），
  `--force/-f` 强制重传；404/403 视为不存在。
- **输出契约**：成功汇总到 stdout：
  `上传完成 N 项`，随后 `i. <文件名> <上传成功|已存在，跳过上传>，访问链接为：<url>`；
  失败信息走 stderr；配置/参数错误退出码 2，上传失败退出码 1。
- **文案**：面向用户的 CLI 提示、帮助、错误信息、文档用中文；代码标识符用英文。
- **代码风格**：ruff `line-length = 100`、`target-version = "py315"`，规则 `E,F,I,UP,B`；
  类型标注使用 `from __future__ import annotations` 与现代写法（`X | None`、`list[...]`）。
- **文档**：根 `README.md` 只保留安装方式和一级命令简介；具体命令的配置与子命令说明放到
  `doc/<命令>/readme.md`（如 `doc/s3/readme.md`）。改动 CLI 行为时同步更新对应文档。
- **测试**：新增或修改行为需在 `tests/` 对应分层目录（`core/`、`services/`、`commands/...`）
  补测试；S3 相关通过 `monkeypatch.setattr(s3_service, "build_client", ...)` 或
  `upload_file(..., client=FakeClient())` 注入假客户端，禁止真实网络请求。
- **Git**：提交信息使用 Conventional Commits（如 `feat(s3): ...`、`fix: ...`、`docs: ...`）；
  `.workbuddy/` 为本地助手数据，已在 `.gitignore` 中忽略，不要提交。
- **远端**：`origin` 为 `git@github.com:Aythsr/cli.git`，主分支 `main`。
