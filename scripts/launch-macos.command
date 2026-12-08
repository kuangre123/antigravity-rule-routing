#!/bin/sh
set -eu

proxy="${ANTIGRAVITY_PROXY:-http://127.0.0.1:7897}"
app_path="${ANTIGRAVITY_APP_PATH:-/Applications/Antigravity.app}"
executable="$app_path/Contents/MacOS/Antigravity"

if [ ! -x "$executable" ]; then
    printf '%s\n' '找不到 Antigravity 主程序，请通过 ANTIGRAVITY_APP_PATH 指定应用目录。' >&2
    exit 1
fi

if pgrep -x Antigravity >/dev/null 2>&1; then
    printf '%s\n' 'Antigravity 已在运行。请保存工作并完全退出，再使用此启动文件。' >&2
    exit 1
fi

export HTTP_PROXY="$proxy"
export HTTPS_PROXY="$proxy"
export ALL_PROXY="$proxy"
export http_proxy="$proxy"
export https_proxy="$proxy"
export all_proxy="$proxy"
export NO_PROXY='localhost,127.0.0.1,::1'
export no_proxy="$NO_PROXY"
unset ELECTRON_RUN_AS_NODE

exec "$executable" \
    "--proxy-server=$proxy" \
    '--proxy-bypass-list=localhost;127.0.0.1;[::1]' \
    "$@"
