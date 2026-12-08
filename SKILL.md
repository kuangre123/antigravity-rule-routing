---
name: antigravity-rule-routing
description: 配置或排查 Google Antigravity 在 Clash Verge Rev / Mihomo 规则模式下的网络分流，支持 TUN 接管和关闭 TUN 后的进程代理启动。适用于规则模式失败、登录与后台出口不一致、language_server 直连、EOF 或超时，涵盖 Windows 和 macOS。
---

# Antigravity 规则模式分流

让 Google 登录和 Antigravity 后台请求经同一个手动代理组出站。应用可通过 TUN 接管，或在启动时明确指定本地 HTTP 代理端口。进入 Mihomo 的流量继续按规则选择出口。

## 先确定当前状态

读取正在使用的订阅、持久覆盖配置，以及当前内核的 `mode`、TUN、代理组和新建连接。Clash Verge 的界面状态、磁盘配置与内核状态可能有差异，以当前控制器 `/configs`、`/proxies`、`/rules`、`/connections` 或客户端实时连接为依据。控制器地址从当前运行实例发现，Unix socket 路径会变化。

用户要求总结或制作配置时，生成可审阅的文件。用户要求修复实际环境时，按已有授权编辑对应的持久覆盖，并验证运行中的配置。已确认可用的节点应优先保留。

## 建立共同出口

1. 确认当前内核为 `rule` 模式。按用户目标选入口。沿用 TUN 时查看 [references/clash-verge.md](references/clash-verge.md) 的服务与系统操作。希望关闭 TUN 时，按 [references/explicit-proxy.md](references/explicit-proxy.md) 完整退出应用，用代理环境变量和 Chromium 代理参数启动新进程，检查主程序与后台的实际继承情况。
2. 选出已有订阅中的可用节点，用实际全名替换 [assets/groups.yaml](assets/groups.yaml) 的 `SG-01`、`SG-02`。精确转义正则元字符，检查保存后的组成员。`select` 需要手动选择，空组回退为 `REJECT`。
3. 将 [assets/rules.yaml](assets/rules.yaml) 并入当前订阅的前置规则。按顺序匹配 Google 登录、OAuth、Antigravity 域名及 Google GeoSite。最后一条补充域名为空、目的端口 443、目的 IP 属于 Google AS15169 的连接。
4. 查找旧规则和组引用。已有的 Google 专用组，例如 `Gemini` 或「反重力节点选择」，可接到共同的「谷歌服务」组。根据实际引用调整，避免组循环。检查合并后执行的扩展脚本是否再次改写 Google 路由。

示例采用较广的 Google 分流范围。Google 网页服务会经过共同出口，无域名 Google Cloud AS15169 的 443 连接也可能被覆盖。用户要求更窄的范围时，根据实时目的域名、进程路径和 IP 补充证据，再调整规则。Chrome 中其他网站继续按其匹配规则选择出口。

## 保存和验证

修改前保存相关覆盖的备份。合并现有列表，保留其他业务规则的顺序和用户需要的优先拦截。用当前安装的 Mihomo 执行 `mihomo -t -d <data-dir> -f <candidate.yaml>` 检查合成后的完整配置，再通过当前客户端或控制器加载。若加载或验证失败，恢复本次修改涉及的备份。

加载后核对实际组成员和选中节点。切换节点后检查新连接，必要时关闭已识别的 Antigravity 旧连接，让应用重新建连。

- Google 登录域名和 Antigravity 后台 Google 连接应落到共同组当前选中的节点。API 返回的规则类型可能写作 `GeoSite`、`AND`，与 YAML 大写类型的写法不同。
- 后台可能显示为 `language_server`，也可能因版本或权限缺少进程信息。结合应用路径、连接时间、源端口或系统连接工具判断。关闭 TUN 的测试需要确认后台新连接由混合端口接收，通常显示为 `HTTPS`，同时核实测试期间 TUN 确实关闭。
- 用 [scripts/check_endpoints.py](scripts/check_endpoints.py) 测试代理能否取得 Google 登录页和匿名初始化 API 的 HTTP 响应。显式 HTTP 代理测试覆盖对应入口，TUN 是否捕获应用仍需查实际连接。
- `loadCodeAssist` 匿名 POST 返回 401，只能证明接口响应。以客户端完成登录、用户所选模型成功回复作为应用可用的验证结果。

用户已确认应用可用时记录该结果，避免为了验证而触发新的模型请求。交付说明写明代理模式、TUN 状态、实际修改、验证结果，以及仍待核实的部分。

## 失败时的判断

| 证据 | 处理方向 |
| --- | --- |
| 浏览器正常，后台请求未被捕获 | 查所选入口。TUN 方式检查服务与接管状态，进程代理方式检查环境变量、旧进程复用和回环绕过 |
| 后台无域名 IP 请求落到其他出口 | 查 AS15169 规则顺序、GeoData 和目的 IP 所属网络 |
| 登录与后台出口不同 | 查当前订阅、前置规则、组引用和扩展脚本 |
| EOF、连接超时 | 对完整初始化接口复测，比较已有备选节点的结果 |
| 400，包含 `User location is not supported` | 记录具体模型、HTTP 错误和 Trace ID，查该产品当前支持范围及官方支持 |
| 已登录，只有特定模型失败 | 查模型权限、额度和该模型的实际错误 |

节点名称中的地区、Google 网页可访问、匿名接口响应分别提供不同证据。地区判断和模型权限应依具体服务响应核实。公开材料仅包含脱敏规则和占位节点，诊断日志中的凭据与订阅信息留在本地。
