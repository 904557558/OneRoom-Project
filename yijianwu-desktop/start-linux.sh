#!/bin/sh
set -eu

desktop=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
appdata=${APPDATA:-$HOME/AppData/Roaming}
electron=$desktop/node_modules/.bin/electron
app=$desktop
session=game

if [ "${1:-}" = "--modeler" ]; then
    app=$desktop/modeler-app
    session=modeler
    shift
fi

if [ ! -x "$electron" ]; then
    echo '缺少 Electron，请在 yijianwu-desktop 中安装 npm 依赖。' >&2
    exit 1
fi
if [ ! -f "$app/game/index.html" ]; then
    echo '缺少游戏页面，请先用 --prepare-desktop 生成页面。' >&2
    exit 1
fi

mkdir -p -- "$appdata/yijianwu/linux-$session"
APPDATA=$(CDPATH= cd -- "$appdata" && pwd)
export APPDATA
exec "$electron" "$app" --disable-setuid-sandbox --user-data-dir="$APPDATA/yijianwu/linux-$session" "$@"
