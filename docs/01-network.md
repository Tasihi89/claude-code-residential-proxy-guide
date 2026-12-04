# 1 · 建住宅链，保留日常线路

**过关标准：日常入口仍走原线路。专用入口只返回订单上的固定出口 IP，前置、住宅代理或专用入口停掉时，新请求失败。** 验完这一章，只能给代理入口打勾。浏览器、终端和登录要在各自章节另测。

```text
日常应用 → 原 Clash 入口 → 原有规则和策略组 → 原出口
专用 Chrome / 受保护终端 → 127.0.0.1:17897 ─┐
Ego（选配）             → 127.0.0.1:17898 ─┴→ RR-GATE → RR-HOME 经 RR-FRONT 拨号
实际经过的网络顺序                              Mac → 前置 → 住宅 SOCKS5 → 网站
```

### 1.1 准备材料，记下原状

1. 在 Mac「关于本机」确认 Apple 芯片或 Intel，按架构安装 Clash Verge Rev。打开「订阅」，导入自己有权使用的订阅，选中它，切到「规则」模式。已有可用配置就沿用。此章使用 Verge Rev 的订阅级扩展，菜单示例取自 v2.5.10。[官方安装](https://www.clashverge.dev/install.html) · [导入订阅](https://www.clashverge.dev/guide/profile.html)
2. 准备两份私人资料。**前置**需要能连到住宅服务器的节点，本例用已有 VLESS/TCP + REALITY/Vision 客户端参数。如果还没有前置，可先按 [前置节点准备方法](00-front.md) 获取或创建。**住宅落地**需要协议、服务器、端口、用户名/密码或白名单，以及订单约定的**固定公网出口 IPv4**。住宅服务器地址与出口地址可能不同。出口轮换、订单未给固定地址或仅提供 HTTP 时，先让服务商确认，暂停套用本例。
3. 用设置中的配置目录入口，找到活动订阅及其关联的编辑节点、组、规则、覆写和脚本，在**仓库外的私有目录**备份。记下当前日常组、选中节点、普通代理端口、TUN、系统代理及 DNS 监听设置。分享给 AI 的日志只保留状态和节点别名。用以下只读命令查看两个示例端口是否已占用；发现其他服务占用就换空闲端口，并同步后续的浏览器、脚本和沙箱。

```sh
/usr/sbin/lsof -nP -iTCP:17897 -sTCP:LISTEN
/usr/sbin/lsof -nP -iTCP:17898 -sTCP:LISTEN
```

记录一次日常基线：把下方的 `7890` 替换成设置中真实的日常 HTTP/Mixed 端口。**地址只在本机看**，比较同一测试站点。Ping0 如果已单独分流到住宅，就不能用于区分两个入口。

```sh
/usr/bin/curl -q -fsS --noproxy '' --proxy http://127.0.0.1:7890 --max-time 15 https://api.ipify.org
```

### 1.2 把两跳装进同一份订阅

在「订阅」右击**当前活动的那张卡**。下面每项都合入已有内容，保留其他节点、组、规则、监听器和脚本。在编辑器里填真实资料，Git 下载目录保持公共示例。没有现成日常订阅时，可按官方的「本地配置」入口先导入一份自己可用的 Mihomo 配置，再执行这些步骤。

| 顺序 | 打开的位置 | 加入的内容和应该看到的结果 |
|---|---|---|
| 1 | 编辑节点 → 高级 | 把节点示例的两项加入已有 `append`，按实际服务填写端口等全部占位符。保存后搜 `RR-FRONT` 和 `RR-HOME`，各有一条。也可导入自己的前置分享链接后改为同名，勿再重复追加。住宅节点同级字段须有 `dialer-proxy: RR-FRONT`。[节点示例](../examples/nodes.example.yaml) |
| 2 | 编辑代理组 → 高级 | 追加 `RR-GATE`，唯一成员初始为 `REJECT`。脚本没加载时，这个组拒绝请求。[策略组示例](../examples/groups.yaml) |
| 3 | 扩展覆写配置 | 合入 `listeners` 列表，已有同名键时合并列表项，核对继承来的其他监听器仍在。每项的 `listen` 是 `127.0.0.1`，`proxy` 是 `RR-GATE`。[监听器示例](../examples/listeners.yaml) |
| 4 | 扩展脚本 | 装入保护脚本。已有 `main` 时保留它，复制 `guardResidential` 函数，并在现有转换的最后把**即将返回的配置对象**传入该函数并返回结果。整个文件只留一个 `main`。[保护脚本](../examples/profile-guard.js) |

入口地址、出口别名和订阅名含义不同。节点编辑器的「添加后置代理节点」只表示**追加到列表末尾**。点一次后用右侧筛选查名称。真正建立链的是住宅节点上的 `dialer-proxy`。如果把原先其他客户端保存的 VLESS 节点导入 Verge，之后由 Mihomo 自己拨号，原客户端可以退出。[Mihomo 的拨号代理](https://wiki.metacubex.one/config/proxies/dialer-proxy/) · [固定入站的出站目标](https://wiki.metacubex.one/config/inbound/listeners/#proxy)

**验收。** 保存后重新激活该订阅，打开「订阅 → 查看运行时订阅」或同版本的运行配置预览。确认两个别名唯一、`RR-HOME` 引用 `RR-FRONT`、`RR-GATE` 只有 `RR-HOME`、入口仍只监听本机、日常组仍选原节点。若组显示 `REJECT` 就停下，先修静态组、前置类型、REALITY 参数和节点引用。查看运行配置只在本机进行。订阅更新会重建运行配置，直接编辑生成的文件会丢失。[扩展的合并与优先级](https://www.clashverge.dev/guide/extend.html) · [脚本入口](https://www.clashverge.dev/guide/script.html)

### 1.3 按需要给普通入口加域名规则

专用端口已把流量交给 `RR-GATE`。以下功能只影响**从普通入口进入**的请求，按你的用途选用。

- **只补已知 Claude 域名**。右击活动订阅 → 编辑规则 → 高级，在已有普通 AI 规则和最终 `MATCH` 前合入相应 `DOMAIN-SUFFIX`。保留已有强制阻断的优先级。示例列出历史案例使用过的 19 个后缀，使用前核对当下依赖。公共 CDN、第三方登录、扩展、MCP 和未来域名都可能超出清单。[案例规则文件](../examples/known-rules.yaml) · [Mihomo 规则顺序](https://wiki.metacubex.one/config/rules/) · [Claude Code 官方网络要求](https://code.claude.com/docs/en/network-config)
- **让整组海外 AI 走住宅**。先看哪些规则共用该组，这项会一起改变其他 AI 产品的出口。读者明确选择后，在「编辑代理组 → 高级」的 `delete` 中加入原组精确名称，再在 `prepend` 中加入同名的 `type: select`、`proxies: [RR-GATE]` 新组。保留其他条目，去掉新组的 `use` 和各种 `include-all*`。重新激活后确认只有 `RR-GATE` 一项。关闭该组仍在复用的旧连接，再新发请求，在「连接」中看实际链路。
- **只把 Ping0 用作演示**。在普通规则前加 `DOMAIN-SUFFIX,ping0.cc,RR-GATE` 即可。首页显示的是下拉框选中的某一个日常组。验证网站时在「连接 → 活跃 / 已关闭」按域名找该次请求，看命中规则和链路。

### 1.4 从真实入口核对固定出口

在本机把订单上的公网 IPv4 单独一行存入 `~/Library/Application Support/ResidentialRoute/expected-ip`。下面示范在 macOS 的 zsh 中私下输入。**不要用刚查到的 IP 自动生成预期值**。第一次创建时运行，已有文件就先核对。

```zsh
route_dir="$HOME/Library/Application Support/ResidentialRoute"
(umask 077; mkdir -p "$route_dir" && read -rs 'order_ip?输入订单约定的固定出口 IPv4，回车：' && printf '%s\n' "$order_ip" > "$route_dir/expected-ip")
```

用两个没有住宅域名专属规则的 IPv4 查询服务交叉验证。可选 Ego 未启用时从下面列表删去 `17898`。任一 `FAIL` 都要停止接入应用，查看该次连接的链路。两个服务同时故障时结论是“无法验证”。此命令分别走指定 HTTP 代理，`--noproxy ''` 避免本机已有的排除项使测试失真。

```sh
(
  expected=$(cat "$HOME/Library/Application Support/ResidentialRoute/expected-ip") || exit 1
  [ -n "$expected" ] || exit 1
  for port in 17897 17898; do
    for url in https://api.ipify.org https://ipv4.icanhazip.com; do
      if observed=$(/usr/bin/curl -q -fsS --noproxy '' --proxy "http://127.0.0.1:$port" --max-time 15 "$url") && [ "$observed" = "$expected" ]; then
        printf 'PASS %s %s\n' "$port" "$url"
      else
        printf 'FAIL %s %s\n' "$port" "$url"
        exit 1
      fi
    done
  done
)
```

再测日常基线；保持原规则时应得到同一日常出口（原线路会轮换时，在连接面板核对所选节点）。重载订阅、刷新订阅一次后，重复以上检查。正常时这两个住宅端口使用同一住宅出口，拆成两个端口方便对 Ego 独立断线演练。它们都依赖同一个前置和同一住宅账户。

### 1.5 断线演练与恢复

先关闭真实登录、更新、下载任务，只发不带账号的新请求。在独立测试订阅或隔离内核操作，复制时保留扩展，使用空闲测试端口；测试核关闭 TUN、系统代理、局域网共享，控制端口或 Unix socket 不得与主内核共用。首次确认测试入口正常后，每次只改一项。若在维护窗口对活动订阅操作，先保存恢复值，使用者应能在断网后本地恢复。

| 制造的故障 | 验收 | 恢复 |
|---|---|---|
| 在自管测试落地暂停 SOCKS5 服务，或保留 `RR-HOME` 的服务器和 `dialer-proxy`，只换成同一服务器上已确认关闭的端口。如果无法确认，可用前置侧出站防火墙临时拒绝原落地端点（需对该前置有管理权） | 内核和专用监听仍在；限时发新请求应报连接错误或超时 | 恢复订单端点，重载并重跑正向测试 |
| 在测试订阅将 `RR-FRONT` 改为本机确认无监听的回环端口 | 同样应连接失败 | 恢复原前置，重新核对出口 |
| 单独删除测试副本中的 `dialer-proxy`、删除前置或禁用本例脚本，每种分别重载 | 组唯一成员应变成 `REJECT`，新请求失败。若重载报错，可能仍在用上一份配置，此次不算通过 | 恢复字段、节点或脚本，重载成功再测 |
| 停止测试端口对应的**内核或监听器**，使用相同端口重发 | 本机端口停止接受连接，新请求应报代理连接失败 | 恢复监听，重跑正向测试 |

无法控制商业住宅服务或确认关闭端口时，使用表中第二行切断前置，记录“前置中断已测、住宅端点单独停服待测”。避免对陌生服务器发送住宅账号。每次切断住宅线路时，都从日常入口发一次新请求当作对照。若连日常入口也失败，就不能把故障归因给住宅线路。

失败时只要返回了**任何成功的公网 IP**，即使是预期 IP，这一轮都没有证明断线。需要检查自己究竟切断了哪一段。测试时关闭「系统代理」或「TUN」仍可能保留本机监听；点击应用红叉也可能只关闭界面。读者原来的日常模式可以照用。

**模板验证记录。** 用 Mihomo 1.19.33 和临时的本机 VLESS/REALITY、带密码 SOCKS5 实测：两个专用入口均能访问回环测试网站；单停住宅服务或前置服务，两入口的新请求均失败，日常对照仍成功。另用 13 种配置错误以及缺少保护脚本的配置验证了拒绝分支。这些测试使用临时身份；读者自己的公网出口仍须按 1.4 核对。

### 故障速查

| 现象 | 排查与停止条件 |
|---|---|
| 能连普通网站，住宅连接立即断 | 先核对前置能到住宅端口、实际 SOCKS 协议、IP 白名单（来源通常是前置出口）。在认证前断开，不能据此判密码错。换另一条获准的前置做对照；改端口要有住宅服务商确认。 |
| VLESS 在原客户端能用，导入后 REALITY 握手失败 | 比较地址、端口、UUID、SNI、公钥、short-id、flow 和指纹。历史案例在服务端兼容的前提下，于 `reality-opts` 下加 `support-x25519mlkem768: true` 后通过。确认本机内核支持，逐项改、逐项验。[Mihomo TLS 字段](https://wiki.metacubex.one/config/proxies/tls/) |
| 本机端口已连接，网站 IP 错 | 查谁监听该端口、运行配置的 `proxy`、唯一组成员、住宅订单出口，以及有没有复用旧连接。换网、换订阅、服务商改出口后重测。域名、地区标签和延时都不能代替精确 IP。 |
| 关注 DNS、IPv6 或局域网暴露 | 用 `lsof -nP` 检查专用 TCP 监听和实际 DNS 端口（TCP、UDP）。DNS 只供本机时，保留原端口，把 DNS 监听绑定到 `127.0.0.1` 并重测 TUN / 日常解析。外部 DNS 解析器实际看到什么需要单独测试。IPv6 专用服务应返回订单允许的 IPv6 或请求失败，IPv4 成功不能算 IPv6 已验收。[Mihomo DNS 设置](https://wiki.metacubex.one/config/dns/) |
| 想确认谁能看到什么 | 前置通常可见来自 Mac 一侧的来源地址。普通 SOCKS5 用户名密码认证在前置→住宅段明文传送，HTTPS 只保护网站会话。住宅商若支持 SOCKS over TLS，按其给出的主机名、端口与证书验证要求配置；只有明文服务时，由读者决定是否信任该段网络。[SOCKS5 认证 RFC](https://www.rfc-editor.org/rfc/rfc1929.html#section-3) |

**回滚。** 先关闭依赖专用端口的应用，再恢复备份中的脚本、组、节点、规则和监听，重新激活原订阅，恢复原系统代理 / TUN 和日常组。用日常端口重测基线。重新启用专用应用前须完成整章验收。
