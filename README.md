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
  query_params:                               # 可选，附加到导出链接上的自定义 GET 参数
    token: abc
    v: 1
    x-oss-process: image/resize,w_200
```

兼容的别名写法：`endpoint_url`、`access_key`/`access_key_id`、`secret_key`/`secret_access_key`、
`bucket_name`、`ForcePathStyle`/`forcePathStyle`/`path_style`、`basePath`、`publicPath`，
`query_params` 也支持 `queryParams`/`public_query`/`get_params`/`params`。
`s3` 段内出现未知配置项时会直接报错，避免拼写错误被忽略。

`query_params` 的值可以是字符串、数字或布尔值（布尔值输出为 `true`/`false`），会按配置顺序以
URL 编码后追加到每个导出的访问链接末尾，例如 `https://cdn.example.com/uploads/<hash>/report.pdf?token=abc&v=1&x-oss-process=image/resize,w_200`。

## 命令

### `aythsrcli s3 upload <FILE>...`

上传一个或多个文件。对象按内容寻址，桶内路径为：

```text
<base_path>/<hash>/<file_name>      # base_path 为空时省略前导斜杠
```

其中 `<hash>` 为文件内容 SHA-256 摘要的前 16 位十六进制字符，同一内容重复上传会命中同一个对象路径。

上传前会先对远端对象做 `HeadObject` 检查：若桶内已存在相同路径（即相同内容）的对象，默认跳过上传并直接给出链接，避免重复传输；加 `--force` / `-f` 可强制重新上传。

上传完成后输出汇总，公共访问地址为 `<public_path>/<hash>/<file_name>`（文件名做 URL 百分号编码），若配置了 `query_params` 会一并追加到链接末尾：

```text
上传完成 2 项
1. report.pdf 已存在，跳过上传，访问链接为：https://cdn.example.com/uploads/<hash>/report.pdf
2. logo.png 上传成功，访问链接为：https://cdn.example.com/uploads/<hash>/logo.png
```

多个文件中有失败项时会继续上传其余文件：成功项照常汇总输出，失败原因打印到 stderr，最终退出码为 1。

### 其他

```bash
uv run aythsrcli --help
uv run aythsrcli --version
uv run aythsrcli info            # 输出版本、Python 与平台信息
```

## Tab 补全

CLI 内置 shell 补全（由 Typer 提供），支持子命令、选项和本地文件路径：

```text
aythsrcli <Tab>              → info  s3
aythsrcli s3 <Tab>           → upload
aythsrcli s3 upload --<Tab>  → --force  --help
aythsrcli s3 upload REA<Tab> → README.md
```

zsh 手动安装：

```bash
mkdir -p ~/.zfunc
aythsrcli --show-completion > ~/.zfunc/_aythsrcli    # 自动识别当前 shell（zsh）
```

然后在 `~/.zshrc` 中、`source $ZSH/oh-my-zsh.sh`（或 `compinit`）之前加一行：

```zsh
fpath=(~/.zfunc $fpath)
```

重新打开终端即可生效。也可以直接运行 `aythsrcli --install-completion`，让 Typer 自动写入
`~/.zfunc` 并修改 `~/.zshrc`（需要交互终端能识别当前 shell）。

> Typer 0.29 生成的 zsh 脚本把函数命名为 `_aythsrcli_completion` 且末尾带 `compdef`，
> 首次按 Tab 可能没有响应。把函数名改成与文件名一致的 `_aythsrcli()` 并删掉末尾的
> `compdef` 行即可，最终内容为：
>
> ```zsh
> #compdef aythsrcli
>
> _aythsrcli() {
>   eval $(env _TYPER_COMPLETE_ARGS="${words[1,$CURRENT]}" _AYTHSRCLI_COMPLETE=complete_zsh aythsrcli)
> }
> ```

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
