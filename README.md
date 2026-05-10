# tencent-ioa-ssh

通过 Tencent iOA 的 Browser proxy 模式使用 SSH。

这个仓库提供一个很小的 `ProxyCommand` 脚本，让 OpenSSH 显式连接 iOA Browser proxy 在本机启动的 HTTP CONNECT 代理。它适合已经通过 iOA 获得内网访问权限，但不想开启 Global proxy 接管整机流量的场景。

## 背景

Tencent iOA 常见有两种网络模式：

- Global proxy: Local virtual network interface (VNI) will be activated, and all traffic will be forwarded to the proxy server through virtual network interface (VNI).
- Browser proxy: Proxy Web-type Backend Resources. Local will start a proxy service and set PAC in the system, if the system supports PAC, the traffic will be proxied through the local service.

Global proxy 会启用本地虚拟网卡，并把整机流量送进 iOA 通道。如果本机同时运行 Clash、Surge、其他 VPN 或代理工具，流量可能变成：

```text
application -> local proxy -> iOA Global proxy -> remote network
```

这会带来额外转发、策略匹配和链路绕行，实际体验可能明显变慢。

Browser proxy 的影响范围更小。它通常会在本机启动一个 HTTP 代理服务，并通过 PAC 让浏览器或支持系统代理的应用走这个本地服务。问题是，OpenSSH 默认不会读取 PAC，也不会自动把 SSH TCP 连接送进这个 HTTP 代理。

这个工具解决的就是这一点：让 `ssh` 使用 `ProxyCommand`，主动通过 iOA Browser proxy 的本地 HTTP CONNECT 入口连接内网 SSH 服务。

## 原理

默认情况下，脚本连接：

```text
127.0.0.1:12639
```

然后发送：

```http
CONNECT target-host:22 HTTP/1.1
```

如果 iOA 返回 `200 Connection Established`，脚本就开始做透明字节转发：

```text
ssh <-> ioa_http_connect.py <-> 127.0.0.1:12639 <-> Tencent iOA <-> target-host:22
```

脚本本身不实现 SSH，不加密、不解密、不压缩，也不做复杂协议解析。真正的认证和加密仍然由 OpenSSH 完成。

## 安装

复制脚本到 `~/.ssh`：

```bash
mkdir -p ~/.ssh
cp ioa_http_connect.py ~/.ssh/ioa_http_connect.py
chmod +x ~/.ssh/ioa_http_connect.py
```

如果你的 iOA Browser proxy 不是默认端口，可以用环境变量覆盖：

```bash
export IOA_PROXY_HOST=127.0.0.1
export IOA_PROXY_PORT=12639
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

说明：

- `server` 是普通直连配置，适合不开 iOA 或网络本来可直连时使用。
- `server-ioa` 是通过 iOA Browser proxy 的配置。
- `10.0.0.10` 是示例地址，请替换成你有权限访问的内网 SSH 服务器。
- `your_user` 是示例用户名，请替换成目标机器上的用户名。

连接时使用：

```bash
ssh server-ioa
```

如果需要调试连接过程：

```bash
ssh -vv server-ioa
```

## 检查 iOA Browser proxy

macOS 上可以先确认系统代理：

```bash
scutil --proxy
```

如果 iOA Browser proxy 正常开启，通常能看到类似配置：

```text
HTTPProxy : 127.0.0.1
HTTPPort : 12639
HTTPSProxy : 127.0.0.1
HTTPSPort : 12639
ProxyAutoConfigURLString : http://127.0.0.1:12639/proxy_ngn.pac
```

也可以查看 PAC 内容：

```bash
curl http://127.0.0.1:12639/proxy_ngn.pac
```

不同 iOA 版本、企业策略和平台环境可能不完全一样。关键是确认本机存在一个可用的 HTTP CONNECT 代理入口。

## 排查

如果 `ssh server-ioa` 失败，可以按顺序检查：

- iOA 是否已经登录，并且 Browser proxy 模式是否开启。
- `scutil --proxy` 是否能看到 `127.0.0.1:12639` 或你的实际本地代理端口。
- `~/.ssh/ioa_http_connect.py` 是否存在且可执行。
- `ssh -G server-ioa | grep proxycommand` 是否能看到正确的 `ProxyCommand`。
- `ssh -vv server-ioa` 中是否出现 `Executing proxy command`。
- 目标主机和端口是否在你的 iOA 访问策略范围内。

如果你的环境使用了不同端口：

```bash
IOA_PROXY_PORT=12345 ssh server-ioa
```

## 安全说明

这个工具不绕过 iOA 权限控制。它只是在你已经登录 iOA、且目标资源被授权访问的前提下，让 OpenSSH 显式使用 Browser proxy 的本地 HTTP CONNECT 服务。

请不要把私钥、真实内网地址、iOA ticket、企业日志或其他敏感信息提交到公开仓库。

## License

MIT
