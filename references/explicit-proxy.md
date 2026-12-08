# 关闭 TUN 的进程代理启动

Clash 保持规则模式，Antigravity 可以在启动时连接本地 HTTP 代理端口。关键是新启动的后台进程也需要收到代理配置。系统代理、桌面图标启动和后台进程继承的环境可能有差异。

官方 VS Code 扩展文档介绍了 `HTTP_PROXY`、`HTTPS_PROXY` 和 `NO_PROXY`。桌面版的 Google 开发者论坛也有通过这些变量启动后台的使用记录。不同产品界面和版本应各自验证。 [官方扩展文档](https://antigravity.google/docs/ide/extensions/vscode/) · [桌面版问题记录](https://discuss.ai.google.dev/t/windows-2-17-0-language-server-exe-ignores-system-proxy-during-startup-causing-infinite-loading-black-screen/184774)

## macOS

先保存工作并通过应用菜单完全退出 Antigravity。确认 Clash 仍在运行，混合代理端口与下方一致。以下示例将代理同时传给主进程和子进程，并为 Chromium 网络请求设置代理端口。

```bash
env -u ELECTRON_RUN_AS_NODE \
  HTTP_PROXY=http://127.0.0.1:7897 \
  HTTPS_PROXY=http://127.0.0.1:7897 \
  ALL_PROXY=http://127.0.0.1:7897 \
  http_proxy=http://127.0.0.1:7897 \
  https_proxy=http://127.0.0.1:7897 \
  all_proxy=http://127.0.0.1:7897 \
  NO_PROXY=localhost,127.0.0.1,::1 \
  no_proxy=localhost,127.0.0.1,::1 \
  /Applications/Antigravity.app/Contents/MacOS/Antigravity \
  --proxy-server=http://127.0.0.1:7897 \
  '--proxy-bypass-list=localhost;127.0.0.1;[::1]'
```

也可以双击 [launch-macos.command](../scripts/launch-macos.command)。端口或应用路径不同时，在终端为启动脚本指定本次参数。

```bash
ANTIGRAVITY_PROXY=http://127.0.0.1:7890 \
ANTIGRAVITY_APP_PATH=/Applications/Antigravity.app \
./scripts/launch-macos.command
```

`NO_PROXY` 让应用与本机后台之间的回环请求直接通信。应用已在运行时，再执行启动命令可能复用旧实例，旧进程的环境随之保留。先退出再启动，并检查新后台的环境与实际连接。

macOS 的应用还可能从登录 shell 合并环境。如果后台继承的代理与启动命令不同，检查 shell 初始化文件中已有的代理设置，按实际冲突调整。后续从 Dock 正常启动时，仍需要重新核实代理是否继承。

## Windows PowerShell

完全退出应用，在同一个 PowerShell 会话中设置变量并启动。将路径替换成当前 Antigravity 主程序的实际位置，端口也按 Clash 设置替换。以下变量影响当前 PowerShell 及其新子进程。

```powershell
$proxy = 'http://127.0.0.1:7897'
$env:HTTP_PROXY = $proxy
$env:HTTPS_PROXY = $proxy
$env:ALL_PROXY = $proxy
$env:NO_PROXY = 'localhost,127.0.0.1,::1'
$app = 'C:\replace-with-actual-path\Antigravity.exe'
Start-Process -FilePath $app -ArgumentList @(
  "--proxy-server=$proxy",
  '--proxy-bypass-list=localhost;127.0.0.1;[::1]'
)
```

保持该窗口内的环境设置仅用于这次启动。设置过 IDE 内的 `http.proxy` 时，仍需查后台新连接。Windows 的这一启动命令尚待实机验证。

## 验证关闭 TUN 时的结果

保持 Clash 的规则模式，关闭 TUN 后检查以下结果。

- 新主进程和后台确实继承了指向混合端口的代理变量。
- 后台 Google 请求在 Clash 中出现，入口为本地混合端口。常见连接类型为 `HTTPS`，请求仍命中 Google 域名规则和共同出口。
- 在此期间发送一条简单消息，模型返回实际答案。

代理端口未运行时会连接失败。只看到主窗口或匿名 API 的 401 响应时，继续检查后台和实际模型请求。

macOS 的 Antigravity 2.38.0 已完成上述三项验证，测试模型为 Gemini。测试使用已登录账号，首次 OAuth 登录及其他模型应继续按实际需求验证。测试结束后按原状态恢复 TUN。需要长期使用此入口时，后续也通过相同的进程代理方式启动。
