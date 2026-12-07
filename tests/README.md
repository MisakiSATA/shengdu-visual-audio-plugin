# 测试工具

所有测试都是离屏（`QT_QPA_PLATFORM=offscreen`）运行：不弹窗、不发声、不切换焦点。
音频类测试只会临时创建 `null-sink` 并向其中播放静音数据，结束时卸载自己创建的
模块；不改变默认输出，也不会把声音送到真实设备。

一次跑完全部（纯 stdlib，缺 `pactl` 时自动 SKIP 音频类）：

```bash
python3 -I tests/run_all.py
```

## 文件

| 文件 | 作用 |
| --- | --- |
| `harness.py` | 公共离屏窗口、`i18nd` 上下文、控件遍历、pactl 解析与 null-sink/静音流清理 |
| `preview.qml` | 模拟应用与设备的静态预览数据源 |
| `preview-selected.qml` | 在上面的基础上选中第一个应用 |
| `capture_preview.py` | 把 QML 渲染成 PNG（供 `scripts/preview.sh` 使用），并加载真实 `.mo` |
| `live_panel_test.qml` | 接入真实 `SinkInputModel` / `SinkModel` 的测试宿主 |
| `mock_panel.qml` | 完全离线的 mock 模型宿主（不需要 PipeWire） |
| `MockStream.qml` / `MockSink.qml` | 可改写属性的 mock 音频流/设备对象 |
| `i18n_probe.qml` / `i18n_probe.py` | 通过真实 Ki18n 上下文打印翻译后的文案 |
| `run_click_route.py` | 真实鼠标事件：选中应用 → 点击输出模块（两个临时 null-sink 互切） |
| `run_duplicate_route.py` | 同应用多流合并、整组路由、路由持久化、**外部改路由不被改回**、新流继承保存目标、分组音量/静音 |
| `run_volume_drag.py` | 音量条拖动与静音按钮 |
| `run_animation_probe.py` | 活动动画、静音停止、面板收起暂停动画 |
| `run_undo_keyboard.py` | 键盘选择/路由、Ctrl+Z 撤销、提示条撤销按钮 |
| `run_live_stress.py` | 流增删、重复应用分组、卡片回收 |
| `run_model_logic.py` | 离线验证：保存目标只套用一次、身份键稳定且不误合并、旧键忽略、无目标 Enter 只提示、Ctrl+M 不静音 |
| `check_i18n.py` | 静态检查：QML 里没有硬编码中文，`i18nd()` 的每条文案都在 `po/zh_CN.po` 中 |
| `run_i18n.py` | 把 `po/zh_CN.po` 编译出的 `.mo` 放进临时 `XDG_DATA_HOME`，断言中文与英文源文真的被 Ki18n 区分 |
| `run_all.py` | 顺序执行 lint 与全部测试，汇总 PASS/SKIP/FAIL |

## 说明

- `run_model_logic.py` 不需要 PipeWire；它用可变属性的 mock 对象模拟
  pavucontrol 修改 `deviceIndex`，是“外部改路由不被改回”和“身份键稳定”的
  主要回归测试。
- 音频测试按应用名生成唯一的 `application.process.binary`，避免不同测试应用
  在真实 PipeWire 上被错误地合并成一张卡。
- 测试默认使用英文源文案（msgid）；中文文案由 `po/zh_CN.po` 提供，
  `run_i18n.py` 会检查中文与英文源文都能正确显示。gettext 域是
  `plasma_applet_com.misakisata.soundroute`。

单独运行：

```bash
./scripts/lint.sh
./scripts/preview.sh
QT_QPA_PLATFORM=offscreen python3 -I tests/run_click_route.py
```
