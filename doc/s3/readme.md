# s3

S3 对象存储相关命令，用于把文件上传到 S3 兼容存储并输出公共访问链接。

## 配置

默认读取 `~/.aythsr.config.yaml` 中的 `s3:` 段，也可以用 `--config <path>` 或环境变量
`AYTHSR_CONFIG` 指定其他配置文件路径。可用 `ap config init` 生成带注释的配置模板，
详见 [config 命令文档](../config/readme.md)。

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

## 子命令

### `ap s3 upload <FILE>...`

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

### 上传进度

在交互式终端中，上传时自动显示当前文件序号、文件名、进度条、百分比、已传字节数、
总大小和传输速度。进度按实际传输的字节更新，计算哈希和检查远端对象时可能暂时停在 0%。
已存在并跳过的文件不会传输数据。上传结束后清除进度条，保留结果汇总。

进度条写入标准错误流（stderr），不影响标准输出中的链接。stderr 不是终端时自动关闭，
也可以手动关闭：

```bash
ap s3 upload --no-progress ./video.mp4
```

### 多文件并行上传

一次传入多个文件时，默认最多同时上传 4 个文件。用 `--jobs/-j` 指定并发文件数，最小值为 1。

```bash
ap s3 upload a.png b.png c.png
ap s3 upload -j 2 ./images/*.png
ap s3 upload --jobs 1 a.zip b.zip
```

每个正在处理的文件有独立进度条，序号对应输入顺序。完成顺序不影响最终汇总顺序。
同一批次中，指向相同对象键的文件依次检查和上传，默认跳过已存在的对象。
单个文件上传失败不影响其他文件，最终退出码为 1。
