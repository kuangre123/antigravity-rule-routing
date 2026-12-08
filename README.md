# Antigravity 规则模式分流 Skill

在 Clash Verge Rev / Mihomo 的规则模式下使用 Google Antigravity，保持 `mode: rule`。适用于 Windows 和 macOS。

这套方法将浏览器 Google 登录与 Antigravity 后台请求送到同一个代理组。后台可通过 TUN 接管，也可在关闭 TUN 时通过本地 HTTP 代理端口启动。Google 域名规则处理常见请求，无域名 Google IP 规则补充被接管的 IP 连接。

```mermaid
flowchart LR
    A[浏览器 Google 登录] --> D[Google 域名规则]
    B[Antigravity 后台] -->|TUN 方式| C[虚拟网卡]
    B -->|进程代理方式| H[HTTP 代理端口]
    H --> D
    C --> D
    C --> E[无域名 Google IP 443 规则]
    D --> F[谷歌服务手动组]
    E --> F
    F --> G[当前选中的节点]
```

## 安装 Skill

将仓库放到 AI 客户端支持的 skills 目录。Codex 的常见安装位置如下，已安装同名目录时先检查其内容。

macOS / Linux 终端执行

```bash
mkdir -p ~/.codex/skills
git clone https://github.com/kuangre123/antigravity-rule-routing.git \
  ~/.codex/skills/antigravity-rule-routing
```

Windows PowerShell 执行

```powershell
New-Item -ItemType Directory -Force "$HOME\.codex\skills" | Out-Null
git clone https://github.com/kuangre123/antigravity-rule-routing.git "$HOME\.codex\skills\antigravity-rule-routing"
```

也可以下载仓库 ZIP，解压到对应目录。重新打开会话后使用

```text
使用 $antigravity-rule-routing，帮我检查并配置反重力的规则模式分流。
```

Claude Code 等支持目录式 Skill 的客户端，可将此目录放到其 skills 目录，例如 `~/.claude/skills/antigravity-rule-routing`。安装 Skill 后，由 AI 按当前环境执行配置和验证。

## 手动配置（TUN 方式）

需要可用的 Mihomo 订阅和能访问目标服务的节点。客户端应支持 `GEOSITE`、`IP-ASN`、逻辑规则与 TUN。此处的 `prepend`、`append`、`delete` 属于 Clash Verge Rev 的覆盖编辑格式。其他 Mihomo 客户端按各自方式把组并入 `proxy-groups`，把规则加入 `rules`。 [Mihomo 路由规则](https://wiki.metacubex.one/config/rules/)

1. 在首页将代理模式设为「规则」，开启「虚拟网卡模式（TUN）」。Windows 按提示安装服务并完成 UAC 授权。macOS 按提示安装服务并完成管理员授权。
2. 打开「订阅 → 右键当前订阅 → 编辑代理组 → 高级」，合并 [assets/groups.yaml](assets/groups.yaml)。将 `SG-01`、`SG-02` 换成订阅中的实际节点全名。
3. 打开同一份订阅的「编辑规则 → 高级」，将 [assets/rules.yaml](assets/rules.yaml) 中的六条规则并入 `prepend`。已有的优先拦截规则可放在它们前面。
4. 在「代理 → 谷歌服务」手动选中节点。已有 `Gemini` 或反重力专用组时，检查旧规则的引用和组的指向。
5. 打开 Google 登录页并使用 Antigravity，在「连接」中核对新建请求的链路。完成登录后，用所需模型确认实际回复。

完整的合并方法、Windows 服务故障处理和回退步骤见 [配置与排查](references/clash-verge.md)。

## 关闭 TUN 后使用代理端口启动

该方式已在 macOS、Antigravity 2.38.0 上实测。Clash 保持 `rule`，TUN 关闭，应用主进程和后台继承本地代理环境变量后，后台 Google 请求经混合端口接收，Gemini 成功回复 `OK`。

先保存工作并完全退出 Antigravity，确认 Clash 混合代理端口。在 macOS 上，默认端口为 `7897` 时，可以双击 [scripts/launch-macos.command](scripts/launch-macos.command)。脚本只设置本次应用进程的代理。它会检查已有主进程，提示先退出，随后设置 `HTTP_PROXY`、`HTTPS_PROXY` 和回环绕过，再带 Chromium 代理参数启动应用。

只关闭 TUN 后从 Dock 再次打开应用，可能继续让后台直接连接网络。完整的启动命令、其他端口设置和 Windows PowerShell 用法见 [进程代理启动](references/explicit-proxy.md)。浏览器登录页另按浏览器实际代理设置出站，可继续使用 Clash 系统代理。

## 为什么要补 IP 规则

Antigravity 的后台连接有时只显示目的 IP，进程可能是 `language_server`。域名为空时，需要有能匹配目的 IP 的规则。这里使用的补充规则为

```text
AND,((DOMAIN-REGEX,^$),(DST-PORT,443),(IP-ASN,15169,no-resolve)),谷歌服务
```

它同时要求域名为空、目的端口为 443、目的 IP 属于 Google AS15169。Google Cloud 中满足这些条件的其他服务连接也会经过这个组。`GEOSITE,google` 则会将域名库覆盖的 Google 网页服务送到共同出口。用户需要更窄的分流范围时，应结合实际连接细化规则。 [Mihomo 路由规则](https://wiki.metacubex.one/config/rules/)

TUN 负责网络接管，规则负责选择出口。在这里，TUN 开启时内核仍使用规则模式。 [Mihomo TUN 配置](https://wiki.metacubex.one/config/inbound/tun/)

## 检查接口是否能响应

脚本需要 Python 3.9+ 与 curl。Windows 使用 `curl.exe`。将端口替换成 Clash 当前的混合代理端口。

```bash
python3 scripts/check_endpoints.py --proxy http://127.0.0.1:7897
```

Windows 可使用

```powershell
py -3 scripts/check_endpoints.py --proxy http://127.0.0.1:7897
```

脚本只发送两次匿名请求，分别访问 Google 登录页和 `loadCodeAssist` 初始化 API，并输出 HTTP 状态与耗时。所有请求均通过指定代理，脚本返回码 `0` 表示两次请求都取得 HTTP 响应，返回码 `1` 表示至少一次传输失败。

初始化 API 返回 `401` 时，服务端已响应匿名请求。登录和模型可用性仍需在 Antigravity 中验证。显式 HTTP 代理检查完成后，再从应用实际连接确认所选入口。TUN 方式查看接管连接，进程代理方式查看混合端口收到的 `HTTPS` 请求。

## 验证范围

本方案在 macOS 的 Clash Verge Rev 2.5.10 / Mihomo v1.19.33 上验证过 TUN 规则命中，使用者已确认 Antigravity 可以正常工作。进程代理方式也在 Antigravity 2.38.0 上完成 TUN 关闭期间的实际 Gemini 回复测试。该测试覆盖应用启动和已有账号的模型请求。公开模板使用通用占位节点，并通过隔离合成配置校验。Windows 步骤依据公开文档整理，Windows 实机运行仍待验证。

节点地区、出口 IP 与服务端对账号或模型的地区判断需要分别核实。遇到 `User location is not supported`，应查看具体产品的支持范围和服务端错误。节点名可用于选择线路，实际结果以目标服务响应为准。

## 文件

| 文件 | 用途 |
| --- | --- |
| [SKILL.md](SKILL.md) | AI 执行入口 |
| [references/clash-verge.md](references/clash-verge.md) | Windows / macOS 配置和排查 |
| [references/explicit-proxy.md](references/explicit-proxy.md) | 关闭 TUN 的进程代理启动 |
| [assets/groups.yaml](assets/groups.yaml) | 通用代理组覆盖模板 |
| [assets/rules.yaml](assets/rules.yaml) | 六条前置规则 |
| [scripts/check_endpoints.py](scripts/check_endpoints.py) | 匿名接口连通检查 |
| [scripts/launch-macos.command](scripts/launch-macos.command) | macOS 可双击的进程代理启动文件 |

采用 [MIT 许可证](LICENSE)。
