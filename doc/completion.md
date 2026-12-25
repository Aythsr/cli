# Shell Tab 补全

CLI 内置 shell 补全（由 Typer 提供），支持子命令、选项和本地文件路径：

```text
ap <Tab>              → info  s3
ap s3 <Tab>           → upload
ap s3 upload --<Tab>  → --force  --help
ap s3 upload REA<Tab> → README.md
```

## zsh 手动安装

```bash
mkdir -p ~/.zfunc
ap --show-completion > ~/.zfunc/_ap    # 自动识别当前 shell（zsh）
```

然后在 `~/.zshrc` 中、`source $ZSH/oh-my-zsh.sh`（或 `compinit`）之前加一行：

```zsh
fpath=(~/.zfunc $fpath)
```

重新打开终端即可生效。也可以直接运行 `ap --install-completion`，让 Typer 自动写入
`~/.zfunc` 并修改 `~/.zshrc`（需要交互终端能识别当前 shell）。

> Typer 0.29 生成的 zsh 脚本把函数命名为 `_ap_completion` 且末尾带 `compdef`，
> 首次按 Tab 可能没有响应。把函数名改成与文件名一致的 `_ap()` 并删掉末尾的
> `compdef` 行即可，最终内容为：
>
> ```zsh
> #compdef ap
>
> _ap() {
>   eval $(env _TYPER_COMPLETE_ARGS="${words[1,$CURRENT]}" _AP_COMPLETE=complete_zsh ap)
> }
> ```
