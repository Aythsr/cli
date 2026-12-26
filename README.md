# ap

Aythsr's personal CLI toolbox.

## 安装

安装后命令为 `ap`（PyPI 发行包名为 `aythsr-ap-cli`）。

```bash
# 从 PyPI 安装
uv tool install aythsr-ap-cli

# 或直接从 GitHub 安装
uv tool install "git+https://github.com/Aythsr/cli.git"

# 本地开发：同步依赖 / 全局安装本地版本
uv sync
uv tool install . --force
```

## 命令

- `ap info`：输出版本、Python 与平台信息。
- `ap update`：从 PyPI 检查并更新 ap，详见 [更新文档](doc/update/readme.md)。
- `ap path`：检查 PATH 目录和命令查找顺序，详见 [doc/path/readme.md](doc/path/readme.md)。
- `ap port`：查询 TCP 和 UDP 端口和结束占用进程，详见 [doc/port/readme.md](doc/port/readme.md)。
- `ap s3`：S3 对象存储相关功能（配置、上传等），详见 [doc/s3/readme.md](doc/s3/readme.md)。
- `ap config`：配置文件管理，支持生成模板和编辑配置，详见 [doc/config/readme.md](doc/config/readme.md)。

其他文档：[Shell Tab 补全](doc/completion.md)。
