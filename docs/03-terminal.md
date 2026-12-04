# 03 · 让终端只从住宅入口联网

**开新窗口时，只有查到约定的固定 IPv4 才放行。** 校验成功后，zsh 和它直接启动的进程只能向本机住宅代理端口建立 TCP 出站连接。校验失败，交互窗口仍可编辑文件，联网脚本和 Finder 传入的命令则停止执行。

本章使用 macOS 自带 zsh、curl 和 `/usr/bin/sandbox-exec`。后者是 Apple 已弃用的接口，每个 macOS 版本都要重做第 4 步。若缺少该程序或系统拒绝加载策略，停在这里。代理变量只负责告诉程序怎么连接。即使子进程忽略变量，仍需要系统实际拒绝它的其他连接。

## 1 · 准备本机参数，先试一次启动器

1. 完成 [住宅代理入口](01-network.md)。沿用专用 mixed 端口 `127.0.0.1:17897`。Claude Code 的代理变量要填 `http://127.0.0.1:17897`，由本机入口转发到 SOCKS5 落地。若自行换端口，同时更新启动器里的 `proxy_port` 和下文验收命令的 `--port`。[Anthropic 代理配置](https://code.claude.com/docs/en/network-config)
2. 与专用浏览器共用一份本机文件 `~/Library/Application Support/ResidentialRoute/expected-ip`。文件只写一行由供应商确认的固定出口 IPv4，末尾可以换行。若已有，核对并保留。若未建，先运行下面的命令，再在编辑器中输入。不要把某次偶然查到的 IP 自动写进去。

   ```sh
   route_dir="$HOME/Library/Application Support/ResidentialRoute"
   install -d -m 700 "$route_dir"
   (umask 077; touch "$route_dir/expected-ip")
   chmod 600 "$route_dir/expected-ip"
   open -e "$route_dir/expected-ip"
   ```

3. 从下载包根目录执行下面的命令。需要本机可用的 Python 3 来运行验收器。先确认 `python3 --version` 成功。目标文件若已存在，请先比较并把旧版备份到仓库外的私有目录，再更新。

   ```sh
   mkdir -p "$HOME/.local/bin"
   install -m 700 terminal-examples/residential-zsh "$HOME/.local/bin/residential-zsh"
   install -m 600 terminal-examples/verify-terminal.py "$route_dir/verify-terminal.py"
   /bin/sh -n "$HOME/.local/bin/residential-zsh"
   "$HOME/.local/bin/residential-zsh" -fc 'python3 "$HOME/Library/Application Support/ResidentialRoute/verify-terminal.py" online'
   ```

   **通过条件**是先看到「固定出口匹配」，随后验收器打印「通过」。端口未响应、IP 不匹配或校验服务不可用都会停止这条测试。此时先修复第 1 章的入口，再接管终端。可在普通设置窗口改善配置，保留一个未修改的管理窗口供恢复使用。

## 2 · 把启动器接到实际使用的终端

### Ghostty

1. 在 Ghostty 菜单打开当前正在使用的配置文件（Open Configuration / 编辑配置），备份原文件。先检查是否已经设置 `command` 或 `initial-command`，记录旧值。
2. 运行 `printf '%s\n' "$HOME/.local/bin/residential-zsh"` 取得真实绝对路径。让当前生效的 `command` 指向它，例如 `command = /Users/YOUR_USER/.local/bin/residential-zsh`。不要把示例用户名粘进去。已有 `initial-command` 若会覆盖首窗命令，需同时调整或移除该项。
3. 重载配置，打开新窗口和新标签，分别做第 4 步；保存正在运行的任务后，再测试彻底退出重开的第一个窗口。使用分屏也要测一个新分屏。菜单中定制的启动命令、`ghostty -e ...` 会改走另一条入口。[Ghostty 的 command 与 initial-command](https://ghostty.org/docs/config/reference#command)

### macOS 自带「终端」

1. 确认账户登录 shell。运行 `dscl . -read "/Users/$(id -un)" UserShell`。本模板要求登录 shell 为 `/bin/zsh`。打开「终端 → 设置 → 通用」，确认「Shell 打开方式」使用默认登录 shell。「启动时」「新窗口」「新标签」可以选择不同的描述文件，逐个检查「描述文件 → Shell → 运行命令」有没有另行指定程序。若当前使用别的 shell 或必须保留自定义命令，先走已验证的 Ghostty，或单独适配该入口。[Apple 终端通用设置](https://support.apple.com/guide/terminal/change-general-settings-trmlstrtup/mac) · [描述文件的 Shell 设置](https://support.apple.com/guide/terminal/trmlshll/mac)
2. 保持 Terminal 的原生登录 shell。原案例直接把自定义脚本填进「Shell 打开方式」，遇到有效 shell 校验；只向描述文件追加一条启动命令，又可能漏掉新标签和 Finder。这里让原生 zsh 在最早的用户启动文件 `.zshenv` 中转交给启动器。
3. 在从该终端打开的普通 zsh 中运行 `print -r -- "${ZDOTDIR:-$HOME}/.zshenv"` 确认位置。备份原文件并保留权限、符号链接目标等信息；若原本不存在，记录「新建」。将 [terminal.zshenv](../terminal-examples/terminal.zshenv) 的完整标记块合入文件**最前面**，位于用户的环境初始化、联网插件等语句之前。保留原有内容。已存在同名标记块时替换该块一次。不要把 `RESIDENTIAL_ZSH_STARTED` 放进全局环境。运行 `/bin/zsh -fn "${ZDOTDIR:-$HOME}/.zshenv"`，成功后才开启新窗口。
4. 用 **⌘N、⌘T 各开一次**并做第 4 步。旧窗口不会自动加上保护。在两种新入口都看到自检通过前，不用它们安装或登录。

钩子仅匹配 Apple Terminal 的登录 zsh。它先查看是否收到 `-c` 命令串，再判断交互模式，原样传递命令、`$0` 和参数。Finder 可能使用交互式 `-ilc`，只按「是否交互」判断会吞掉命令。启动器通过系统策略创建了子 shell 之后，标记变量避免同一次启动无限套娃。

## 3 · 单独检查 Finder 双击 .command

从下载包根目录执行，生成一份无账号操作的验收文件。若同名文件已存在，先移走或改名。

```sh
route_dir="$HOME/Library/Application Support/ResidentialRoute"
(umask 077; set -C; cat > "$route_dir/Verify Terminal.command" <<'SH'
#!/bin/sh
[ "${TERM_PROGRAM-}" = Apple_Terminal ] || { echo '请使用 macOS 自带终端打开'; exit 1; }
python3 "$HOME/Library/Application Support/ResidentialRoute/verify-terminal.py" online
result=$?
printf '验收退出码 %s，按回车关闭。\n' "$result"
read -r answer
exit "$result"
SH
) && chmod 700 "$route_dir/Verify Terminal.command" && open -R "$route_dir/Verify Terminal.command"
```

在 Finder 中右键「打开方式 → 终端」，或在确认默认应用就是终端后双击。要看到**本次**执行的「通过」和退出码 0。接着在第 4 步的断线状态下再双击，必须看到「命令未执行」或终端中清晰的启动失败提示，不能执行测试脚本。恢复线路后再双击，应重新通过。若编辑器打开了文件、没有回执、只有旧屏幕数字或脚本根本没执行，把 Finder 记为「未验收」。原案例里修正过一次命令串处理，这一步须在部署机器上复验。

## 4 · 正常、断线和恢复都要过

先在管理窗口用 `lsof -nP -iTCP -sTCP:LISTEN` 或「活动监视器」确认正在服务的日常代理端口，核对所属进程，再在待验收窗口里运行。下面以 `7897` 举例，务必改成自己的日常端口；住宅端口若也改过，在最后加 `--port 自己的住宅端口`。没有启用独立日常端口时省略 `--daily-port` 一项，并在记录中注明「不适用」。

```sh
python3 "$HOME/Library/Application Support/ResidentialRoute/verify-terminal.py" online --daily-port 7897
```

验收器先在本机开一个临时 TCP 监听，再尝试连接它，并向回环地址做 IPv6 UDP 探测。这两项都必须返回系统的权限拒绝。两项均通过后，它才尝试向文档保留地址 `192.0.2.1:443` 建立 TCP 连接（不发送应用数据），并尝试指定的日常代理端口。权限拒绝才算通过；超时、无路由或端口未监听都不作数。最后检查代理变量、连接专用端口、经当前环境向 IP 回显服务查固定 IPv4。即使误在普通终端运行，也会先在本机对照测试中停止。

| 操作 | 必须看到的结果 |
| --- | --- |
| 正常时开新窗口、新标签 | 每个实际入口 `online` 都通过 |
| 保留一个已通过的窗口；在独立测试配置中切断住宅上游 | 从原窗口重新运行 `online`，IP 查询失败。临时测试域名的新请求失败，查看连接记录无其他出口 |
| 仍在故障时，开新交互窗口 | 提示仅供离线操作。在里面运行同一验收器时将 `online` 换成 `offline`，其他参数保留，应通过 |
| 线路恢复，保留刚才的离线窗口 | 该窗口仍通过 `offline` 验收。新开窗口才会重新核对并通过 `online` |
| 单独关闭专用监听，再打开 | 重复前三项并恢复。只关系统代理或 TUN，专用端口可能仍在服务 |
| 检查「同国家、错误 IP」分支 | 用启动器和 expected-ip 的**私有测试副本**，副本指向独立文件并填文档保留值 `192.0.2.1`。实际出口不同，交互应离线，批处理应非零退出。随后丢弃测试副本 |

若使用隔离配置和临时端口，测试启动器与验收器必须同时指向该端口。全程保留日常代理正常。若现有设置与远程协作共用核心且无法隔离，先记录影响，由在场用户在可恢复的时段做实际故障测试。此项应标「待测」，不能用终端打印的就绪字样替代。

## 5 · 登录回调与日常边界

- **回到终端。** CLI 发起登录时，系统打开的浏览器是独立进程，按 [浏览器章节](02-browsers.md) 验证它的实际配置。若登录流程使用本机 HTTP 回调，应让浏览器直连 `localhost`、`127.0.0.1` 或 `[::1]`，与 CLI 实际绑定的地址一致。这个终端模板限制出站，保留 CLI 在回环地址监听、接收回调的能力。可以在已通过的终端里运行下方临时服务器，在专用浏览器打开交互窗口显示的端口对应的回环地址。看到空目录列表且终端记录 GET，证明浏览器能回到本机监听。然后按 Control-C 关闭服务器，真实授权后还要看到 CLI 已登录并完成一个最小请求。若客户端改用复制授权码流程，按当前界面操作。不要记录完整授权链接、授权码或 cookie。[Claude Code 身份验证](https://code.claude.com/docs/en/authentication)

  ```sh
  callback_dir="$(mktemp -d)"
  python3 -m http.server 0 --bind 127.0.0.1 --directory "$callback_dir"
  # 例如输出 port 54321，就在专用浏览器打开 http://127.0.0.1:54321/
  # 按 Control-C 停止后清理空测试目录。
  rmdir "$callback_dir"
  ```

- **出口什么时候复查。** 启动器在每次启动时查一次。供应商在线换 IP 后，原窗口仍能访问同一个代理端口。换网、唤醒、更新或供应商调整后，重新开窗，并在登录前运行一次 `online`。轮换 IP 的服务无法采用这份精确匹配方案。
- **保护范围。** 已验证的路径是该 zsh 及其直接子进程的网络套接字。GUI 应用、通过系统服务代发的请求、终端 App 自己的更新、IDE 集成终端、SSH 远程会话、容器和之前打开的窗口各自验收。沙箱只配置本章所述的网络限制，保留文件访问等日常能力。本机 DNS 系统服务的最终上游也需要独立观测。原有 shell 初始化可能重写代理变量，以实际新窗口的测试为准。
- **本章验收记录。** 随包启动器在 macOS 的隔离回环代理上使用 HTTPS CONNECT 验过正确和错误 IP、关端口、非交互命令阻断、带空格的命令参数、交互离线模式、TCP/UDP 权限拒绝，以及独立进程向受保护子进程发起本机 HTTP 回调。测试时使用临时端口、测试证书和文档示例 IP。下载者仍需完成自己的 Terminal、Ghostty、Finder、真实线路和实际登录验收。

## 撤回

先保存工作并退出受保护窗口。Ghostty 恢复原 `command` 和 `initial-command`。从 `.zshenv` 移除本章标记块：若它是本次唯一新增内容，可恢复安装前状态；若后来又有其他编辑，只移除本块。重新开窗，确认普通终端正常后，再移除本次新增的启动器、验收脚本及 Finder 测试文件。与浏览器共用的 expected-ip 随最后一个使用者一起处理。不要删除整个 `.zshenv` 或整个配置目录。
