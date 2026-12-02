# 测试工具

所有测试都是离屏（`QT_QPA_PLATFORM=offscreen`）运行：不弹窗、不发声、不切换焦点。

| 脚本 | 作用 |
| --- | --- |
| `preview.qml` | 模拟应用与设备的静态预览数据源 |
| `preview-selected.qml` | 在上面的基础上选中第一个应用 |
| `capture_preview.py` | 把 QML 渲染成 PNG（供 `scripts/preview.sh` 使用） |
| `live_panel_test.qml` | 接入真实 `SinkInputModel` / `SinkModel` 的测试宿主 |
| `run_click_route.py` | 真实鼠标事件：选中应用 → 点击输出模块 |
| `run_duplicate_route.py` | 同应用多流合并、整组路由、分组音量/静音、路由持久化 |
| `run_volume_drag.py` | 音量条拖动与静音按钮 |
| `run_animation_probe.py` | 活动动画、静音停止、面板收起暂停动画 |
| `run_undo_keyboard.py` | 键盘选择/路由、Ctrl+Z 撤销、提示条撤销按钮 |
| `run_live_stress.py` | 流增删、重复应用分组、卡片回收 |

这些脚本会临时创建 `null-sink` 并播放静音数据，结束时清理；不会改变默认输出。

```bash
./scripts/lint.sh
./scripts/preview.sh                      # 生成 docs 之外的临时预览
QT_QPA_PLATFORM=offscreen python3 -I tests/run_click_route.py
```
