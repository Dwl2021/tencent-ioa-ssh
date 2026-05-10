# tencent-ioa-ssh

通过 Tencent iOA 的 Browser proxy 模式使用 SSH。

Tencent iOA 常见有两种网络模式：

- Global proxy: Local virtual network interface (VNI) will be activated, and all traffic will be forwarded to the proxy server through virtual network interface (VNI).
- Browser proxy: Proxy Web-type Backend Resources. Local will start a proxy service and set PAC in the system, if the system supports PAC, the traffic will be proxied through the local service.

如果同时开着 Clash、Surge 或其他本地代理，Global proxy 容易让流量多绕一层，网速会明显变慢。Browser proxy 对日常访问内网 Web 资源更轻，但普通 `ssh` 不会自动读取 PAC，也不会自己走 iOA 的本地 HTTP 代理。

这个仓库提供一个很小的 `ProxyCommand` 脚本，让 `ssh` 主动走 iOA Browser proxy。

## 安装

复制脚本到 `~/.ssh`：

```bash
mkdir -p ~/.ssh
cp ioa_http_connect.py ~/.ssh/ioa_http_connect.py
chmod +x ~/.ssh/ioa_http_connect.py
```

## 修改 SSH 配置

编辑 `~/.ssh/config`，保留一份普通直连配置，再新增一份走 iOA Browser proxy 的配置：

```sshconfig
Host server
  HostName 10.0.0.10
  User your_user

Host server-ioa
  HostName 10.0.0.10
  User your_user
  ProxyCommand ~/.ssh/ioa_http_connect.py %h %p
```

这里的 `10.0.0.10` 和 `your_user` 只是示例，请换成你自己有权限访问的内网 SSH 服务器和用户名。

以后直连用：

```bash
ssh server
```

通过 iOA Browser proxy 连接用：

```bash
ssh server-ioa
```

## 如果端口不是 12639

这个脚本默认连接 `127.0.0.1:12639`，这是一些 iOA Browser proxy 环境里常见的本地 HTTP 代理入口。

如果你的环境不一样，可以让 Codex 或自己查看系统代理和 PAC，重点找这几项：

```bash
scutil --proxy
```

需要关注的字段是：

```text
HTTPProxy
HTTPPort
HTTPSProxy
HTTPSPort
ProxyAutoConfigURLString
```

如果看到类似 `http://127.0.0.1:12639/proxy_ngn.pac`，说明本地代理端口就是 `12639`。如果端口不同，把 `ioa_http_connect.py` 里的默认端口改成你的实际端口即可。

## 简单原理

OpenSSH 的 `ProxyCommand` 会把目标主机和端口传给脚本。脚本连接 iOA 在本机启动的 HTTP 代理，然后发送 `CONNECT target-host:22`。隧道建立后，它只负责在 `ssh` 和 iOA 本地代理之间转发字节；SSH 认证、加密和会话仍然全部由 OpenSSH 完成。
