#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PACKAGE="$ROOT/plugin/com.misakisata.soundroute"
ID="com.misakisata.soundroute"

if ! command -v kpackagetool6 >/dev/null 2>&1; then
    echo "缺少 kpackagetool6。请先安装 kpackage。" >&2
    exit 1
fi

if kpackagetool6 --type Plasma/Applet --upgrade "$PACKAGE"; then
    echo "已更新 声渡音频路由。"
else
    kpackagetool6 --type Plasma/Applet --install "$PACKAGE"
    echo "已安装 声渡音频路由。"
fi

cat <<'TIP'

下一步（不会自动改动你的面板）：
  1. 右键点击面板 → 进入编辑模式 → 添加组件。
  2. 搜索「声渡音频路由」并拖到面板上。
  3. 如果希望它出现在系统托盘：在系统托盘中启用“声渡音频路由”
     作为额外项目；也可以直接放在系统托盘旁边使用。
  4. 组件图标上的滚轮调音量，中键静音，左键打开路由面板。

若要卸载：./scripts/uninstall.sh
TIP
