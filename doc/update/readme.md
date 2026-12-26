# update

`ap update` 查询 PyPI 上的 `aythsr-ap-cli`，默认安装兼容当前 Python 的最新正式版。
仅在运行该命令时检查更新，不修改个人配置文件。

```bash
ap update --check             # 仅查看当前版本和目标版本
ap update                     # 更新至最新正式版
ap update --pre               # 也考虑预发布版
ap update --force             # 版本相同时也重新安装
ap update --version 0.1.2     # 指定版本，允许降级或选择预发布版本
```

按 Python 版本规范比较版本号，跳过已撤回的发行文件。`--check` 优先于安装选项。
未指定版本时不会自动降级。降级到 0.1.2 之前的版本后，需要用原包管理器重新升级。

## 安装方式

- uv tool 安装使用 `uv tool install` 重新安装目标版本。从本地目录安装的工具会切换到包索引版本。
- pipx 安装通过 `pipx runpip` 在工具自己的环境内安装目标版本。
- pip 安装使用当前 Python 的 `-m pip`。无法识别的安装环境只支持检查更新。

版本检查访问 pypi.org，下载使用包管理器的索引配置。若镜像尚未同步，请稍后重试。
安装时保留包管理器的输出，完成后重新读取已安装版本。检查或安装失败返回 1，版本号格式错误返回 2。

## 从旧版首次升级

旧版本没有此命令。使用 uv 的用户可先运行一次：

```bash
uv tool install aythsr-ap-cli --force --refresh-package aythsr-ap-cli
ap update --check
```
