# Clash Verge Rev 配置与排查

## 启用规则模式和 TUN

先确认选中了要使用的订阅。保存当前「编辑代理组」「编辑规则」和已使用的扩展脚本备份，再开始合并。不同客户端版本的按钮位置可能有调整，以下界面以 Clash Verge Rev 2.5.10 为例。

Windows 在「首页 → 网络设置」开启「虚拟网卡模式」。如果出现服务提示，点击「安装服务」并完成 UAC 授权，确认显示服务模式和已开启的 TUN。服务安装失败时，先退出托盘中的应用，再以管理员身份运行。官方文档提供继续使用 Sidecar 的方式，使用该方式启用 TUN 需要管理员权限。 [Windows 常见问题](https://www.clashverge.dev/faq/windows.html)

macOS 在首页启用虚拟网卡，出现安装服务提示时完成管理员授权。通过实时连接确认 Antigravity 后台进入 TUN。 [Clash Verge Rev 虚拟网卡开关](https://github.com/clash-verge-rev/clash-verge-rev/blob/v2.5.10/src/components/shared/proxy-control-switches.tsx)

将代理模式保持为「规则」。TUN 可以单独接管连接，需要为浏览器设置系统代理时也可以启用系统代理。 [Clash Verge Rev 开关说明](https://github.com/clash-verge-rev/clash-verge-rev/blob/v2.5.10/src/locales/zh/settings.json)

## 合并代理组

打开「订阅 → 右键当前订阅 → 编辑代理组 → 高级」。将 [groups.yaml](../assets/groups.yaml) 的组定义加入现有 `prepend`，并将「谷歌服务」加入 `delete`。Clash Verge 的覆盖处理会移除订阅中的同名组，再加入覆盖中的组。本地覆盖若已有同名定义，编辑那一份即可。 [Clash Verge Rev 合并源码](https://github.com/clash-verge-rev/clash-verge-rev/blob/v2.5.10/src-tauri/src/enhance/seq.rs)

示例的 `SG-01` 和 `SG-02` 是节点全名占位符。可以用其他实际可用线路替换。用正则的 `|` 添加备选，节点名包含括号、点号或加号时需转义。例如节点 `Singapore (A)` 的单节点过滤式为

```yaml
filter: '^Singapore \(A\)$'
```

`select` 是手动选择组。保存后打开「代理 → 谷歌服务」检查节点列表并选择主用节点。只有 `REJECT` 时，先查过滤式和实际节点名。

模板通过 `include-all-proxies: true` 读取顶层节点。节点来自 `proxy-providers` 时，将这一行改成实际 provider 的 `use` 列表，例如

```yaml
use:
  - my-provider
```

`my-provider` 也需要替换。保存后核对实际成员和选中节点。 [Mihomo 代理组字段](https://wiki.metacubex.one/config/proxy-groups/)

如果旧规则仍使用 `Gemini` 或「反重力节点选择」，可以将对应的 Google 专用组指向共同出口。按实际组名选用以下定义，并在 `delete` 中加入被替换的原组名。

```yaml
  - name: Gemini
    type: select
    proxies:
      - 谷歌服务

  - name: 反重力节点选择
    type: select
    proxies:
      - 谷歌服务
```

这段内容是现有 `prepend` 列表的条目。原组同时服务其他业务时，优先检查前置 Google 规则能否实现本次分流，按实际目标决定改动范围。

## 合并路由规则

打开同一订阅的「编辑规则 → 高级」，把 [rules.yaml](../assets/rules.yaml) 的六条规则并入现有 `prepend`。保留其他 `append`、`delete` 和已有业务规则。要优先执行的拦截规则排在 Google 规则前面。

例如已有 `DOMAIN,e.crashlytics.com,REJECT`，并且希望继续拦截时，可将该规则移至六条 Google 规则之前。订阅的原条目可通过 `delete` 去重。

配置中 `GEOSITE,google` 覆盖 Google 域名库，无域名 Google AS15169 的 443 连接由 `AND` 补充。前置规则按顺序匹配，提前出现的直连或兜底规则可能改变结果。GeoSite 或 ASN 数据加载失败时，先在设置中更新 GeoData，再重新验证规则。

检查当前订阅的扩展脚本。Clash Verge Rev 会在覆盖合并后运行扩展脚本，脚本可能再次改动组和规则。保存后核对生成配置及运行中的路由。 [Clash Verge Rev 配置生成源码](https://github.com/clash-verge-rev/clash-verge-rev/blob/v2.5.10/src-tauri/src/enhance/mod.rs)

## 查看实际请求

在浏览器打开 Google 登录页，到「连接」搜索 `accounts.google.com`。再查看 Antigravity 的后台请求，常见进程名包含 `language_server`，也可以结合应用路径识别。后台可能只显示 IP 和 443 端口，这种连接应检查 `AND` 的命中。

确认这两类 Google 请求都经过「谷歌服务」当前选中的节点。节点切换只对新建连接生效时，可关闭已识别的旧连接，或让用户在方便时重开 Antigravity。

控制器检查可使用以下只读端点。控制器地址和认证从当前实例发现，保持控制器的本机访问范围。

| 端点 | 检查内容 |
| --- | --- |
| `GET /configs` | 当前模式、TUN、混合代理端口 |
| `GET /proxies/<URL 编码后的组名>` | 当前节点和实际成员 |
| `GET /rules` | 已加载的规则及顺序 |
| `GET /connections` | 新建连接的进程、命中规则和链路 |

控制器可通过 HTTP、本机 Unix socket 等方式提供。磁盘配置记录的 socket 可能与服务模式使用的 socket 不同，应结合当前运行内核或客户端发现可用地址。Windows 可通过 GUI 查看相同信息。

## 接口测试与错误解释

在仓库根目录执行 `python3 scripts/check_endpoints.py --proxy http://127.0.0.1:7897`，Windows 可改用 `py -3`。按当前配置替换端口，输出包含 `curl_exit_code`、`http_status` 和 `seconds`。

匿名初始化接口返回 401 表示 Google API 响应了请求。显式代理测试确认对应网络入口的 HTTP 响应，TUN 捕获情况要结合应用连接判断。登录成功和模型回复则由客户端验证。

| 现象 | 检查方法 |
| --- | --- |
| curl 无法连接代理 | 查内核和混合代理端口 |
| 请求 EOF 或超时 | 查完整 API 请求、命中链路，再比较备选节点 |
| 后台只显示 IP 且走了其他组 | 查规则顺序、AS15169 条件和实际 IP 网络归属 |
| 400，地区不受支持 | 记录具体模型、报错时间和 Trace ID，查产品支持范围及官方支持 |
| 只有某个模型失败 | 查该模型的权限、额度和错误正文 |

服务端的地区判断可能涉及所选模型的后端。Google 网页访问成功、节点标签和 IP 地理库查询各自提供有限证据，模型可用性以实际服务响应为准。 [Antigravity 支持](https://antigravity.google/support)

## 回退

将同一订阅的规则、代理组和本次改过的扩展脚本恢复到各自备份。保存后确认内核加载成功，检查新建连接。按需要恢复本次改动过的 TUN 和系统代理状态。
