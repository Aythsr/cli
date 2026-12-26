# config

配置文件管理命令。

## 配置文件位置

默认读取 `~/.aythsr.config.yaml`，也可以用全局选项 `--config/-c` 或环境变量 `AYTHSR_CONFIG`
指定其他路径。各配置字段的说明见 [S3 配置文档](../s3/readme.md)。

## 子命令

### `ap config init`

生成带注释的初始配置文件模板（内容是合法的 `s3:` 配置，替换成真实值即可使用）。

```bash
ap config init                              # 写入 ~/.aythsr.config.yaml
ap config init --path ./my.yaml             # 写入指定路径（自动创建父目录）
ap config init --path ./my.yaml --force     # 覆盖已存在的文件
ap --config ./my.yaml config init           # 跟随全局 --config 指定的路径
```

- 输出路径优先级：`--path/-p` > 全局 `--config/-c` / `AYTHSR_CONFIG` > `~/.aythsr.config.yaml`。
- 目标文件已存在时默认拒绝写入（退出码 1），需要 `--force/-f` 覆盖；目标是目录或写入失败时报错退出。
- 生成后会提示编辑其中的 `s3` 配置，然后运行 `ap s3 upload <FILE>` 上传文件。

### `ap config edit`

直接打开当前配置文件，即使 YAML 格式有误也能编辑。按顺序使用第一个可用的命令：
`vim`、`vi`、`open`、`xdg-open`。后两者使用系统默认应用，可能在保存前就返回终端。

```bash
ap config edit
ap -c ./my.yaml config edit
```

文件不存在时退出码为 2。先用相同的全局选项运行 `config init` 生成模板。
编辑器启动失败或异常退出时返回 1，不再打开其他应用。
