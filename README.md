# ap

Aythsr's personal CLI toolbox.

## 安装

```bash
# 同步依赖（含 dev 组）
uv sync

# 全局安装（安装后可在任意目录直接运行 ap）
uv tool install .

# 修改代码后重新安装
uv tool install . --force
```

## 命令

- `ap info`：输出版本、Python 与平台信息。
- `ap s3`：S3 对象存储相关功能（配置、上传等），详见 [doc/s3/readme.md](doc/s3/readme.md)。

其他文档：[Shell Tab 补全](doc/completion.md)。
