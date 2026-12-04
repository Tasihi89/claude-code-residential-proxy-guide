# 4 · 安装 Claude Code，走完一次真实登录

本章面向使用 Anthropic 账号和原生安装器的 macOS 命令行用户。需要一个有 Claude Code 使用权限的账号。密码、验证码、OAuth 链接和授权码由本人在本机处理。

## 4.1 从哪个窗口开始

1. 完成 [住宅线路](01-network.md)、[专用 Chrome](02-browsers.md) 和 [受保护终端](03-terminal.md) 的验收。若 AI 会调用 Ego，也先完成 Ego 网页、脚本和更新器的测试。
2. 新开一个受保护的终端窗口。看到出口核对通过后，在专用 Chrome 新标签页打开 `https://api.ipify.org`。与订单中的固定 IPv4 逐字相同才继续。如果终端提示离线、浏览器显示旧缓存、数字不同，均停在这里。
3. 在 Clash Verge 的「连接」面板准备观察新连接。对照发起时间、域名、入站端口或名称和代理链。用普通浏览器打开同一网址所得的结果只归普通浏览器。

Claude Code 支持通过 `HTTP_PROXY` / `HTTPS_PROXY` 使用 HTTP 代理。本指南用 `http://127.0.0.1:17897` 接住 CLI 请求，由 Mihomo 连接后面的 SOCKS5。若旧启动文件还设置了小写代理变量，要一起核对。对本机回调仅保留回环地址的例外。[官方网络配置](https://code.claude.com/docs/en/network-config)

## 4.2 预演登录回调

在下载的仓库根目录，从**受保护终端**运行下面一行。需要 Python 3。程序只在这台 Mac 的回环地址监听，三分钟后退出。

```sh
python3 checks/callback.py
```

把程序打印的两个地址分别在专用 Chrome 打开。一个写作 `127.0.0.1`，另一个写作 `localhost`。两个网页都应显示 `Local callback OK`，终端应出现两行 `PASS`。只有一个通过时，检查 Chrome 启动器的代理绕过列表、对 `localhost` 的解析规则以及终端的本地监听权限。只为回环地址开例外，保留公网限制。这一步证明浏览器能把结果送回本机进程，真实授权还要完成 4.4。

## 4.3 安装并确认版本

在同一个受保护窗口执行。下面使用官方脚本地址，先保存到临时目录，下载成功才执行。临时子 Shell 出错会自动退出，外层窗口仍可用于看报错。已安装的用户可直接核对版本与路径。

```sh
(
  set -eu
  umask 077
  install_dir="$(mktemp -d)"
  trap 'rm -f "$install_dir/install.sh"; rmdir "$install_dir"' EXIT
  /usr/bin/curl -q --fail --show-error --silent --location \
    --proto '=https' --proto-redir '=https' \
    --proxy 'http://127.0.0.1:17897' --noproxy '' \
    https://claude.ai/install.sh -o "$install_dir/install.sh"
  /bin/bash "$install_dir/install.sh"
)
```

示例中的 `17897` 要与本机实际端口一致。安装器下载其他文件时依赖当前受保护终端的代理环境和系统限制。若安装器要求放开这些限制，停止在该入口安装并复查。遇到超时或权限错误，在原窗口检查报错及代理链，不要切去普通窗口重跑。官方目前列出 `downloads.claude.ai` 用于原生安装和更新，旧版还可能访问 `storage.googleapis.com`。[官方安装与签名说明](https://code.claude.com/docs/en/setup) · [官方网络目的地址](https://code.claude.com/docs/en/network-config#network-access-requirements)

```sh
command -v claude
claude --version
claude doctor
```

**通过条件**：命令路径来自预期安装，版本可读，安装期间新建的外部连接有住宅线路证据。若 `claude` 找不到，先新开受保护窗口检查 PATH，以及 `$HOME/.local/bin/claude --version`。若命中旧的同名程序，先辨明来源。仅有版本号能证明程序可执行。

## 4.4 授权并发出一条真实请求

1. 在没有私人代码的空目录运行 `claude`。按界面进入登录。已经登入的账号可用 `/status` 查看当前状态，无需为了测试退出已有账号。验收表单独记录「已有会话有效；本次 OAuth 往返待测」。
2. 登录窗口弹出时，在**同一窗口**开新标签输入 `chrome://version`，核对「个人资料路径」属于专用目录；再查一次出口。确认后回到原标签，由本人输入账号资料。如果弹到日常浏览器，该窗口可能已发起首次连接。把这次自动分派记为失败，关闭该标签，修正分派后重试。也可按当前 CLI 提示复制一个新发起的登录链接（常见为 `c`），粘贴到专用 Chrome，在发起这次授权的终端等候回调。
3. 授权成功后回到原终端。如果浏览器显示一次性授权码，由本人粘入该终端的提示框。遇回调失败先重做 4.2，过期则从原终端重新发起。不要把整个 URL、授权码、截图或凭据发送给 AI。[官方认证流程](https://code.claude.com/docs/en/authentication)
4. 在交互界面输入「只回答 OK，不使用任何工具」。看到回复后，同时核对 Clash 中此次 API 请求的路由。分别记录“登录成功”和“模型回复成功”。HTTP 401 可出现在未带凭据的 API 探测中；403 或验证页面也可能说明请求抵达服务。它们都不能替代这两格。

## 4.5 更新、工具和断线

- **手动更新**。在受保护终端运行 `claude update`，对照新连接，记录是已为最新还是确实升级。若需验收自动更新，另等一次真实后台更新检查，确认发起进程、路由和结果。手动成功后，后台那格仍应独立记录。[官方更新说明](https://code.claude.com/docs/en/setup#update-claude-code)
- **工具调用**。如果实际工作会启动 Ego、MCP、IDE、其他浏览器或后台服务，按该工具的真实启动方式验收。通过系统打开浏览器可能交给已有 GUI 进程；独立服务也可能不继承终端环境。远端托管工具的网络请求从其运行环境发出。
- **真实进程断线**。保存工作，使用空目录和无敏感内容的会话。按 [验收表](05-acceptance.md) 分别测试住宅上游不可用和专用端口停止。每次都在已经打开的 Claude 会话发一条新请求，再用新开窗口测一次。成功标准是请求失败、看不到替代出口，恢复后要重新核对固定 IP，再用一条新请求确认。
- **隐私范围**。代理改变服务看到的网络出口。正常使用中，服务仍会处理账号信息、提示词及会话使用的项目数据。[Anthropic 数据说明](https://code.claude.com/docs/en/data-usage)

如果要撤销，从专用会话按需登出，恢复各章开工前保存的入口和配置。卸载原生 CLI 请对照当前安装方式的官方卸载段落；保留自己的项目文件、浏览器资料和已有凭据，分别决定是否清理。[官方卸载说明](https://code.claude.com/docs/en/setup#uninstall-claude-code)
