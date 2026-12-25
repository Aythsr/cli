# aythsrcli

Aythsr's personal CLI toolbox.

## 安装

```bash
# 安装依赖（含 dev 组）
uv sync

# 安装为全局命令（之后可在任意目录直接运行 aythsrcli）
uv tool install .
```

## 配置文件

默认读取 `~/.aythsr.config.yaml`，也可以用 `--config <path>` 或环境变量 `AYTHSR_CONFIG` 指定其他路径。

```yaml
s3:
  endpoint: https://s3.example.com            # 必填，S3 兼容服务地址
  ak: your-access-key                         # 必填
  sk: your-secret-key                         # 必填
  bucket: my-bucket                           # 必填，桶名
  region: us-east-1                           # 可选，默认 us-east-1（Cloudflare R2 用 auto）
  force_path_style: true                      # 可选，默认 true（MinIO 等自建服务通常需要）
  base_path: uploads                          # 可选，对象在桶内的前缀，可为空
  public_path: https://cdn.example.com/uploads  # 必填，公共访问前缀
```

兼容的别名写法：`endpoint_url`、`access_key`/`access_key_id`、`secret_key`/`secret_access_key`、
`bucket_name`、`ForcePathStyle`/`forcePathStyle`/`path_style`、`basePath`、`publicPath`。
`s3` 段内出现未知配置项时会直接报错，避免拼写错误被忽略。

## 命令

### `aythsrcli s3 upload <FILE>...`

上传一个或多个文件。对象按内容寻址，桶内路径为：

```text
<base_path>/<sha256>/<file_name>      # base_path 为空时省略前导斜杠
```

上传完成后，每个文件输出一行公共访问地址（文件名会做 URL 百分号编码）：

```text
<public_path>/<sha256>/<file_name>
```

```bash
uv run aythsrcli s3 upload ./report.pdf
# https://cdn.example.com/uploads/<sha256>/report.pdf
```

`<sha256>` 为文件内容的完整 SHA-256 十六进制摘要，因此同一内容重复上传会命中同一个对象路径。

### 其他

```bash
uv run aythsrcli --help
uv run aythsrcli --version
uv run aythsrcli info            # 输出版本、Python 与平台信息
```

## 开发

```bash
uv run aythsrcli --help
uv run pytest
uv run ruff check .
```

## 项目结构

```text
src/aythsrcli/
├── __init__.py   # 包元信息与版本号
├── __main__.py   # 支持 python -m aythsrcli
├── cli.py        # Typer 应用与子命令入口
├── config.py     # 读取并校验 ~/.aythsr.config.yaml
└── s3.py         # S3 客户端创建与内容寻址上传
tests/
├── test_cli.py
├── test_config.py
└── test_s3.py
```
