# 2　让登录页打开在专用 Chrome

**读者只用 Chrome 的话，做完 A、B、C 即可。** 会让 AI 调用 Ego 的读者还要做 D。终端、浏览器窗口、后台脚本和更新器各自建立网络连接，必须从实际入口发起请求验收。

运行下面的命令前，在解压后的仓库根目录打开终端。这里用 `17897` 作为 Chrome 的本机专口，`17898` 作为 Ego 专口。先完成[住宅链路配置](01-network.md)。如果改过示例端口，在**本地工作副本**搜索并同步修改对应数字，再生成配置。确认日常浏览器保留自己的资料目录。

## A　创建专用 Chrome 入口

1. 准备好 Google Chrome、Python 3 和 Apple Command Line Tools。确认 `/Applications/Google Chrome.app` 存在，`xcrun --find clang` 能返回编译器路径。缺少时，使用 Apple 的 `xcode-select --install` 完成安装。
2. 建立私有目录，写入从供应商或设备管理员独立确认的固定住宅 **IPv4**。在本机文本编辑器中只填一行数字并保存。文件已有值时先核对，不要用一次查 IP 的结果自动替换它。

   ```sh
   route_dir="$HOME/Library/Application Support/ResidentialRoute"
   mkdir -p "$route_dir"
   chmod 700 "$route_dir"
   touch "$route_dir/expected-ip"
   chmod 600 "$route_dir/expected-ip"
   open -e "$route_dir/expected-ip"
   ```

3. 在本机构建启动器。生成器只写入一个新的暂存目录，已有配置会触发停止。下面的安装命令只在目标不存在时复制。若是更新，退出专用窗口，把原入口移到本地备份后再复制。

   ```sh
   build_dir="$(mktemp -d)"
   python3 browser-examples/prepare.py chrome "$build_dir/chrome"
   test ! -e "$route_dir/Residential Chrome.app" && \
     ditto "$build_dir/chrome/Residential Chrome.app" "$route_dir/Residential Chrome.app"
   open -n "$route_dir/Residential Chrome.app"
   ```

4. 启动器经专口访问 ipify，返回值与文件中的地址完全一致才打开网页。第一次会新建 `ResidentialRoute/ChromeProfile`。同时有一个日常 Chrome 开着也要试一次。**通过条件**是在弹出的窗口打开 `chrome://version`，其中“个人资料路径”含 `ResidentialRoute/ChromeProfile`，命令行含 `--proxy-server=socks5://127.0.0.1:17897`，再开一个全新的查 IP 标签页，结果等于期望值。把这个启动器拖入 Dock，或在 Finder 为它制作桌面替身。

**打不开时。** IP 不符、核对站不可用、专用目录正在用旧参数运行，都会停止打开网页。先检查专口，再保存并完全退出专用 Chrome 后重试。不要删 Chrome 的锁文件或日常资料。专用启动参数限制 QUIC、WebRTC 非代理 UDP 和浏览器域名预解析，浏览器仍然保留 localhost 登录回调。这里测试的是此 Chrome 窗口的请求；后台系统服务、Chrome 自身更新和整机 DNS 各需独立证据。[Chromium 的代理与本机例外](https://chromium.googlesource.com/chromium/src/+/HEAD/net/docs/proxy.md)

## B　让终端弹出的外链进入专用 Chrome

**手动登录也可以。** 在专用 Chrome 新标签页中粘贴 CLI 提供的官方登录网址，完成授权后返回同一个终端。涉及授权的整条网址、验证码或回调参数只保留在本机。希望 `open https://…` 自动选中专用窗口，再设置 Finicky。

1. 记录原默认浏览器，用 Finicky 菜单打开当前使用的配置文件并在本地复制备份。在首次安装的 Mac，按 Finicky 官方说明安装并将其设为默认浏览器。本例对应 Finicky 4 的 `export default` 语法。[Finicky 官方使用说明](https://github.com/johnste/finicky)
2. 新配置可采用刚生成的 `$build_dir/chrome/finicky.js`。已有配置的机器，读者选择是否把生成的规则放到现有 `handlers` 的最前面。**示例会把所有经 macOS 默认处理的 HTTP(S) 外链都交给专用 Chrome。** 日常外链有其他要求时，可保留手动登录，或在明确的日常来源及目标组合上添加例外。对无法识别的来源保留专用规则；终端用系统 `open` 时，来源可能是空值。重新载入后在 Finicky 菜单确认无配置错误。
3. 在**实际用于启动 Claude Code 的终端**执行 `open 'https://api.ipify.org/?check=terminal'`。在接收链接的同一个窗口核对步骤 A 的资料路径与 IP。再从读者平常的邮件或聊天软件点一个无账号测试链接，确认外链行为符合其选择。指定其他应用的 `open -a …`、手动粘贴到日常 Chrome、浏览器内原本的标签页及手机授权都各自绕开系统默认分配。

**希望日常外链分开。** 生成器另附 `finicky-daily.js`，可替代上面的 `finicky.js`。已识别的邮件、备忘录、信息和微信来源打开普通链接时进日常 Chrome；终端及来源不明的链接、保护清单里的域名、查 IP 网站，以及指回已知域名的 Google 授权链接进专用 Chrome。检查生成文件里的 `knownSenders` 与 `dailyDirectory` 是否对应读者实际的 bundle ID 和日常 Chrome 用户数据根目录。只保留自己能验证的来源。用邮件点 `https://example.org/`、由终端 `open 'https://example.org/'`、由邮件点查 IP 链接，预期依次为日常、专用、专用。两种配置都不会拦住读者在日常地址栏手输网址。

### 在日常 Chrome 里拦住误开的账号页面（可选）

1. 生成器还会创建一个 Chrome 145+ 的本地扩展 `daily-block`。将它复制到**长期保留的固定目录**，例如 `$route_dir/daily-block`，不要直接从下载、临时生成目录或正在同步的文件夹加载。若已有同名扩展，先在扩展详情记录其路径与无痕开关。域名取自[本仓库的历史清单](../examples/known-rules.yaml)，另有仅用于离线测试的 `claude-block-check.localhost`。
2. 在**日常 Chrome** 打开 `chrome://version` 验证资料路径。进入 `chrome://extensions`，开启开发者模式，点「加载已解压的扩展程序」并选择上述固定目录。进入扩展「详细信息」，手动开启「允许在无痕模式下运行」。若设备管理策略禁止加载本地扩展，记录该项未启用；不要绕过管理策略。[Chrome 本地扩展加载方法](https://developer.chrome.com/docs/extensions/get-started/tutorial/hello-world) · [声明式请求规则](https://developer.chrome.com/docs/extensions/reference/api/declarativeNetRequest)
3. 从扩展详情打开「扩展程序选项」，内置测试会离线模拟域名、API、子域、Google 回调和不应拦截的普通站。然后在本机终端启动一个空目录服务器 `python3 -m http.server 18082 --bind 127.0.0.1 --directory "$(mktemp -d)"`。在日常普通窗口和日常无痕窗口各打开一次 `http://127.0.0.1:18082/` 和 `http://claude-block-check.localhost:18082/`。两种窗口都应能打开前者，后者显示被扩展阻止（`ERR_BLOCKED_BY_CLIENT`），本机服务没有收到后者的新请求。端口冲突时换一个空闲端口。按 Ctrl+C 结束本地服务器。
4. 在专用窗口确认没有安装此扩展；访客窗口、新建的其他个人资料、其他浏览器都要单列。扩展拦截的是清单内域名及符合规则的请求。服务增加域名、扩展被停用或版本不支持时，不能据此推断请求仍会被拦；补齐清单、重新生成并加载后复测。回滚时仅在对应日常资料中移除本扩展，确认无误后再归档固定目录。

**常见误判。** 两个窗口图标相同、看到熟悉头像或“Chrome 已经打开”都无法识别资料目录。必须在接收链接的窗口里查看 `chrome://version`。身份提供商的域名可能不同，登录途中也要留在同一个专用窗口。

## C　检查现有窗口和下一次启动

用[网络章节](01-network.md)的方法分别模拟“只切断住宅上游”和“只停专口”，保留普通出口。关闭系统代理和 TUN 可能仍留下专口在监听，无法替代这两次演练。始终准备好恢复配置，若需要动整机网络，先和使用这台 Mac 的人约好窗口。

| 每种故障都做一次 | 达标现象 |
| --- | --- |
| 在**已经打开**的专用 Chrome 新开无缓存测试网址，添加不同查询参数 | 出现连接错误，不能显示新取得的 IP |
| 从 Dock / Finder 重新点启动器，再从终端用系统 `open` 打开新链接 | 启动器报告失败，网址没有转到日常浏览器 |
| 恢复该层后重新点启动器，再访问第三个新网址 | 资料路径正确，IP 再次等于固定值 |

只看到旧标签上的数字无法证明断线后仍然联网。启动器在打开新外链时核对一次，已经打开的窗口不会持续检查供应商有没有在保持连通时更换出口。

## D　可选：AI 会用 Ego 时，单独配置四条路径

| 实际发起方 | 对应设置 |
| --- | --- |
| Dock 里的 Ego 与 AI 打开的网页 | Ego 的 Chromium 固定代理策略 |
| Ego 后台 Node 调用 `fetch` | 注入到内置 Node 的代理设置与进程规则 |
| Node 启动的 `curl` 等子进程 | 代理变量与只允许 Ego 住宅专口的子进程沙箱 |
| EgoUpdater 的独立服务 | 匹配其签名标识和实际安装路径的 ProxyBridge 规则 |

**适配前提。** 参考案例使用了 Ego Lite 的 `com.citrolabs.ego.lite`、能执行 `ego-browser skill` 的 Node 接口及 ProxyBridge 4.x。先从官网取得 Ego 与 ProxyBridge，用其本机版的帮助核对 CLI、规则导入与所需权限。策略和进程路径不匹配时停在该项；其他选择是只做 A–C，并让 AI 只使用专用 Chrome。安装过程中如需打开 Ego 做引导，可先保持离线或使用隔离测试环境；验收通过前不用它访问账号。[Ego Lite](https://lite.ego.app/) · [ProxyBridge 的 macOS 安装说明](https://proxybridge.interceptsuite.com/docs/installation-macos/)

### D1　应用策略固定到 Ego 专口

1. 准备好两个独立监听器。用 `/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' '/Applications/ego lite.app/Contents/Info.plist'` 核对标识。若应用安装在其他位置，先按实际路径调整生成器里的应用路径、标识与规则。关闭 Ego。
2. 在仓库根目录生成本机文件。不同读者会得到适用于自己主目录的规则。打开描述文件后，去「系统设置」搜索「描述文件」或「设备管理」，自行核对安装内容后安装，只应管理 Ego 的网络相关偏好。不要替换单位管理的策略。

   ```sh
   route_dir="$HOME/Library/Application Support/ResidentialRoute"
   stage="$(mktemp -d)"
   python3 browser-examples/prepare.py ego "$stage/ego"
   plutil -p "$stage/ego/ego.mobileconfig"
   open "$stage/ego/ego.mobileconfig"
   ```

3. 启动 Ego，进入 `chrome://policy` 点击重新载入。在此窗口确认 `ProxySettings` 生效，模式为 `fixed_servers`，服务器是 `socks5://127.0.0.1:17898`，`QuicAllowed` 为 false，`WebRtcIPHandling` 为 `disable_non_proxied_udp`。若发现早期 Chrome 共用端口、策略冲突、未知策略或只下载未安装，先纠正。退出 Ego 后再做 D2。[Apple 描述文件安装说明](https://support.apple.com/guide/mac-help/install-or-remove-configuration-profiles-mh35561/mac) · [Chrome 策略表](https://chromeenterprise.google/policies/)

### D2　让 ProxyBridge 匹配 Ego 与原厂更新器

1. 先导出现有 ProxyBridge 配置与启动项。若已有其他应用使用该扩展，把下列规则合并进现有配置并保留原来的启动方式；不要再启一个实例抢占同一个系统扩展。首次使用者按官方指引批准扩展与网络权限。在实际机器上核对 Ego 主程序、helpers、用户级与系统级 EgoUpdater 的路径和 bundle ID，确保生成的 `ego.pbprofile` 全部覆盖。
2. 生成文件包含一个本机 SOCKS5 代理 `127.0.0.1:17898`。对上述 Ego 进程，按顺序先只放行到该本机端口的 TCP，接着拒绝其他回环 TCP、拒绝 UDP，最后将外部 TCP 交给该代理的 ID。这里的首条 `DIRECT` 只匹配本机指定端口。最后一条的 action 必须与 `proxyConfigs[].id` 完全一致；失配时 ProxyBridge 可改走直连。DNS 代理默认关闭，系统解析的最终出口仍需独立检查。[ProxyBridge 规则](https://proxybridge.interceptsuite.com/docs/macos-rules/) · [配置文件及缺失 ID 的行为](https://proxybridge.interceptsuite.com/docs/macos-profiles/)
3. 首次配置且无现有实例时，退出 ProxyBridge 图形窗口，用下列命令前台验证。看到扩展启动成功、规则已装载、无失配警告后保留窗口，另开终端继续。启动后打开图形 App 可能导致 CLI 的隧道被接管。系统扩展被关闭时，不能假定后台更新器仍会被拦截。

   ```sh
   /Applications/ProxyBridge.app/Contents/MacOS/ProxyBridge \
     --cli --profile - --verbose 1 < "$stage/ego/ego.pbprofile"
   ```

4. 前台验证和 D4 通过后，首次配置的机器可持久化：先退出 Ego 和前台 ProxyBridge，用本地备份保护同名文件，然后将 `ego.pbprofile` 复制到 `$route_dir/ego.pbprofile`，将生成的 `local.residentialroute.proxybridge.plist` 复制到 `~/Library/LaunchAgents/`。确认各目的地为预期文件，运行下面命令，并在重新登录 macOS 后复验。已有 GUI 开机启动和 CLI LaunchAgent 只选一个。[ProxyBridge 命令行说明](https://proxybridge.interceptsuite.com/docs/macos-cli/)

   ```sh
   launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/local.residentialroute.proxybridge.plist"
   launchctl print "gui/$(id -u)/local.residentialroute.proxybridge"
   ```

### D3　把 AI 的 Ego 命令指向受保护的脚本入口

1. 核对原厂 CLI 与 `browser-examples/ego-browser` 中的 `vendor` 路径。此包装器需要本机 `/usr/bin/python3`、`/usr/bin/sandbox-exec`、以及内置 Node 支持 `http.setGlobalProxyFromEnv` 和显式资源清理语法。版本不同先做本节无网络语法测试。保留原始软件包与原厂 CLI 链接。[Node 的内置代理 API](https://nodejs.org/api/http.html#httpsetglobalproxyfromenvenv)
2. 把示例复制到新的私有目录。在**AI 实际使用的启动环境**中，让此目录出现在 PATH 最前，或直接指定生成的 `ego-browser` 的绝对路径。已有专用目录先备份，再决定是否更新。不用覆盖原厂二进制、修改 App 签名或全局替换系统的 `curl`。

   ```sh
   route_dir="$HOME/Library/Application Support/ResidentialRoute"
   # 仅首次安装；已存在就先查看现有文件并备份。
   (set -e
    mkdir -m 700 "$route_dir/ego-cli"
    install -m 700 browser-examples/ego-browser "$route_dir/ego-cli/"
    install -m 600 browser-examples/ego-network.mjs "$route_dir/ego-cli/")
   export PATH="$route_dir/ego-cli:$PATH"
   command -v ego-browser
   ego-browser skill
   ego-browser nodejs -e 'console.log("Ready", process.versions.node, typeof (await import("node:http")).setGlobalProxyFromEnv)'
   ```

3. `command -v` 应显示此私有路径，最后一项应出现 `Ready` 和 `function`。图形 AI 客户端可能使用不同 PATH；让 AI 通过它平日的工具查询命令来源并再做 D4。受保护 shell 如限制了 Ego 的本机控制通道，先记录具体报错，保留终端沙箱，未通过的 AI 入口标成“未验证”。
4. 包装器把代理设置加载进 Ego **执行脚本的内置 Node**，让常用 `child_process` 子进程通过 macOS 沙箱只出站到 `17898`。脚本直接联网与页面导航分别受约束。自定义 SDK、未适配的 Worker 和原厂 helper 的绝对路径超出这个包装器的覆盖范围。不要把它当作运行任意不受信任代码的隔离环境。若升级后 `command -v` 又指回原厂 helper，先重新指定入口再验收。

### D4　逐项验收，包含真实更新器

在不含任何授权信息的测试页上操作。选一个独立确认的固定地址，在本机比较；公开记录只写「相等 / 不相等」。同一个阶段中的每个请求附不同查询值，以排除缓存。

| 从哪里发起 | 怎么测 |
| --- | --- |
| Dock 手动打开 Ego | 新标签页访问 `https://api.ipify.org/?case=manual`，核对实际回显 |
| AI 用 Ego 打开网页 | 通过 `ego-browser nodejs` 创建 TaskSpace，调用 `page.goto` 打开带新查询值的测试页，读取 `document.body.innerText`，测试完关闭这个测试空间 |
| 内置 Node 和子进程 | 在下面的脚本中分别测 `fetch` 与独立 `curl`，两项都须得到固定地址 |
| 独立 EgoUpdater | 在已匹配规则生效时，用该版本的「仅检查更新」入口，观察 Clash 连接或本机测试日志，确认**真实更新主机与该次检查的新连接**命中 Ego 专口和住宅链。不要用另开 `curl` 访问更新站代替它 |

```sh
ego-browser nodejs <<'JS'
const home = (await import("node:os")).homedir();
const fs = await import("node:fs/promises");
const expected = (await fs.readFile(home + "/Library/Application Support/ResidentialRoute/expected-ip", "utf8")).trim();
const url = "https://api.ipify.org/?case=" + Date.now();
try {
  const r = await fetch(url + "-node", { signal: AbortSignal.timeout(10000) });
  console.log("Node", r.ok && (await r.text()).trim() === expected ? "MATCH" : "MISMATCH");
} catch { console.log("Node FAILED"); }
try {
  const { execFileSync } = await import("node:child_process");
  const s = execFileSync("/usr/bin/curl", ["-q", "-fsS", "--max-time", "10", url + "-child"], { encoding: "utf8" });
  console.log("Child", s.trim() === expected ? "MATCH" : "MISMATCH");
} catch { console.log("Child FAILED"); }
JS
```

AI 网页行可用如下独立探针。先确认本机 `ego-browser skill` 支持这些调用；TaskSpace 名称只用于本次验证。网页失败、CLI 控制通道断开和包装器本身无法运行，要分别记录。后两种情况无法证明网页的断线行为。

```sh
ego-browser nodejs <<'JS'
const task = await taskSpace("住宅出口检查-" + Date.now());
try {
  const p = task.page("p1");
  const expected = (await (await import("node:fs/promises")).readFile(
    (await import("node:os")).homedir() + "/Library/Application Support/ResidentialRoute/expected-ip", "utf8")).trim();
  await p.goto("https://api.ipify.org/?case=ego-page-" + Date.now());
  const actual = await p.evaluate(() => document.body.innerText.trim());
  console.log("Page", actual === expected ? "MATCH" : "MISMATCH");
} finally { await task.finish({keep: []}); }
JS
```

参考案例的用户级更新器带有 `Current/EgoUpdater.app/Contents/Helpers/EgoSoftwareUpdate.bundle/Contents/Helpers/ksadmin`，位于 `~/Library/Application Support/Citro Labs/EgoUpdater/` 下。**先看本机版本的帮助。** 只有其帮助确认 `--list` 是在线的只检查操作，才用 `--list --user-store --productid com.citrolabs.ego.lite --user-initiated`；还要在更新器事件与新建连接中看到成功或失败。若只读到缓存、无法触发、新版改了入口、没有权限观察，均标记“未验证”。检查更新不代表下载、重启和应用更新全过程通过。

Ego 的 Dock 入口、后台脚本及更新器按配置选择代理。它们启动时不会像专用 Chrome 启动器那样自动把实际出口与订单比对；使用前主动执行本节检查。

在正常状态、只断住宅上游、只停 `17898`、恢复后四个阶段，**重复上述四行**。两次故障时，新网页、Node、子进程、更新检查都应失败；恢复后两种脚本回到 MATCH，网页回到原 IP，更新检查重新命中原链。如果出现其他 IP、运行中的其他网络扩展接管流量、或无法证明某项失败是由故障造成，就停止在该入口登录。

## 恢复原设置

1. 退出专用 Chrome 与 Ego。把默认浏览器改回记录的应用，恢复 Finicky 原配置并重新载入。
2. 仅当装过本指南的启动项，运行 `launchctl bootout "gui/$(id -u)/local.residentialroute.proxybridge"`，移走本指南的 plist；若使用既有 ProxyBridge 配置，切回备份并恢复原启动方式。
3. 在「设备管理」移除本指南的 Ego 描述文件，恢复原策略。在 AI 的实际环境恢复原 PATH 或 CLI 路径。重新打开 Ego，确认策略和命令路径都已按预期恢复。
4. 专用 Chrome 资料目录可能包含登录态、书签和工作内容。保留备份，只移走本次创建的启动器和不再需要的规则。最后按网络章节恢复 Clash 配置，测试日常浏览器和网络。
