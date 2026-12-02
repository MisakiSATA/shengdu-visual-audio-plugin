#!/usr/bin/env bash
set -euo pipefail

ID="com.misakisata.soundroute"
if kpackagetool6 --type Plasma/Applet --remove "$ID"; then
    echo "已卸载 声渡音频路由。"
else
    echo "未安装 声渡音频路由，或卸载失败。"
fi

# Plasma 会缓存已加载的 QML；重载一次可立即生效。
echo "如面板仍显示旧组件，可执行：systemctl --user restart plasma-plasmashell.service"
