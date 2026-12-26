# port

在 Linux 和 macOS 上通过 psutil 查询 IPv4 和 IPv6 的 TCP 监听端口和 UDP 绑定端口。端口范围为 1–65535。

```bash
ap port list                 # 列出协议、端口、PID、进程名、用户和监听地址
ap port show 8080            # 查询指定端口
ap port list --sudo          # 直接以管理员权限查询
ap port show 8080 --sudo
ap port kill 8080            # 显示目标，确认后发送 SIGTERM
ap port kill 8080 -f         # 发送 SIGKILL，仍需确认
ap port kill 8080 -y         # 跳过确认
```

## 结束进程

同一端口可能由多个进程监听。确认后会向所有列出的进程发送信号，每个 PID 只处理一次。
进程启动时间改变或已释放对应协议和地址的端口时会取消对它的操作。发送成功不保证端口已释放，可再次用
`show` 检查。`--force/-f` 会强制终止进程，可能丢失未保存的数据。

## 权限

默认以当前用户查询。遇到权限拒绝或匹配的端口记录缺少 PID 时，自动通过 sudo 重试。
macOS 全局查询通常需要管理员权限。Linux 可能静默省略部分记录，查不到时可在
`list`、`show` 或 `kill` 后加 `--sudo` 主动提权查询。发送信号时按需单独提权。

sudo 使用当前安装环境中的 Python 和 psutil 运行端口服务脚本，请只在可信安装环境中授权。
密码由 sudo 在终端读取，已有授权缓存时可能无需输入。`--yes/-y` 仅跳过结束确认。
非交互式调用使用 `sudo -n`，需要密码时直接失败。

查询无匹配时返回 0；结束操作无匹配、部分失败或提权失败返回 1。端口参数错误返回 2。

## 协议筛选

三个子命令默认匹配 TCP 监听套接字和未连接的 UDP 套接字（已绑定非零本地端口且没有固定远端）。
`--tcp` 和 `--udp` 互斥。`--all` 额外包含已连接的 UDP 套接字，可能列出客户端临时端口，
不会包含已建立的 TCP 连接。

```bash
ap port list --udp --all
ap port show 5353 --udp
ap port show 8080 --tcp
ap port kill 8080 --tcp
ap port kill 5353 --udp
```

**注意**：不指定协议时，`kill` 会同时匹配 TCP 和 UDP。跨协议重复的 PID 只处理一次。
协议选项仅用于选择进程，结束进程会关闭该进程的所有套接字。
