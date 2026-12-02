# 声渡 · 可视化音频插件（SoundRoute）

> 一个 **KDE Plasma 6 系统托盘插件**，把本机音频路由画成一张可操作的图：
> 应用模块 → 输出设备模块，连线直达。

不是独立窗口程序，也不是 Electron 壳。它作为原生 Plasma 小程序运行在
`plasmashell` 内，**没有常驻后台进程**，直接使用 KDE 自带的
`plasma-pa` 音量模型读写 PipeWire/PulseAudio。

![声渡音频路由面板](docs/preview-dark.png)

*深色主题预览（演示数据；实际设备与应用由 PipeWire/PulseAudio 实时提供）*

## 功能

- **模块直连**：左侧是应用模块，右侧是输出设备模块，路由以直达连线展示，没有中间节点。
- **同一应用多流合并**：YesPlayMusic、Chrome 等应用的多条 PipeWire 流会合并成一张卡片，
  显示“N 路”；路由时整组切换，新出现的同应用流会自动跟随。
- **点击即路由**：选中一个应用模块，再点输出设备模块，音频立即改道。
- **每条链路可读**：应用卡片显示当前去向；全部连线会按选择/悬停高亮。
- **音量与静音**：应用组音量、输出设备音量都能直接拖动；应用卡片中点静音会作用于该应用全部流。
- **记住应用输出**：路由目标按应用保存，设备重新插拔时优先按设备名匹配；插件重载后新流会继续使用保存的目标。
- **轻量运行**：每个应用只创建一张卡片，重复流不再保留隐藏 delegate；分组结果缓存；弹窗收起后暂停活动条、端口脉冲和连线重绘。
- **可撤销**：每次路由后提示条提供“撤销”，也支持 `Ctrl+Z` 回退最近 5 次路由。
- **键盘直达**：`1–9` 选择应用，`↑/↓` 切换应用，`←/→` 选择输出，`Enter` 接入，`M` 静音，`Esc` 取消。
- **默认输出**：设备卡片右下角的星标更改系统默认输出。
- **系统托盘音量集成**：
  - 托盘图标随默认输出音量/静音状态变化。
  - 图标上滚动滚轮即可调音量。
  - 中键切换静音；左键打开完整路由面板。
  - 工具提示显示默认输出和设备/应用数量。
- **随主题适配**：面板颜色跟随 Plasma 的浅色/深色方案与强调色。
- **实时同步**：PipeWire/PulseAudio 的设备、应用和播放状态变化会自动更新。
- **低占用**：无独立进程、无 WebView、无网络访问、无遥测。

选中应用模块后的状态（同一应用的多路音频会合并显示）：

![选中路由源](docs/preview-selected.png)

## 安装

### 需要

- KDE Plasma **6.x**（已在 Plasma 6.8.2 上验证）
- `plasma-pa`（KDE 音频小组件后端）
- `kpackage` / `kpackagetool6`

### 安装插件

```bash
./scripts/install.sh
```

脚本只把小组件安装到你的用户级 Plasma 小程序目录，**不会自动改你的面板**。
然后：

1. 右键点击面板 → **进入编辑模式** → **添加组件**。
2. 搜索「声渡音频路由」，拖到面板上。
3. 点击托盘图标即可打开路由面板。

也可以把它放进系统托盘：右键系统托盘 → **配置系统托盘** → 在
“额外项目/条目”中启用「声渡音频路由」。这样它会和系统音量图标并排出现。

### 更新后不显示新界面？

Plasma 会缓存已加载的 QML。安装/更新后在运行中的面板上如果仍是旧界面，重启一次
Plasma workspace 即可：

```bash
systemctl --user restart plasma-plasmashell.service
```

### 卸载

```bash
./scripts/uninstall.sh
```

## 使用

| 操作 | 效果 |
| --- | --- |
| 点击应用模块 | 选中该应用；再次点击或按 `Esc` 取消 |
| 选中应用后点击输出模块 | 将该应用全部音频流路由到目标设备 |
| 拖动音量条 | 直接调整该应用组或输出设备的音量 |
| 点击扬声器图标 | 静音/取消静音 |
| 点击输出模块右下角的 ☆ | 设为系统默认输出 |
| 托盘图标滚轮 | 调整默认输出音量 |
| 托盘图标中键 | 默认输出静音切换 |
| 托盘图标左键 | 打开路由面板 |
| `1–9` | 选中第 N 个应用模块 |
| `↑ / ↓` | 切换应用模块 |
| `← / →` | 选择目标输出模块 |
| `Enter` | 将选中应用接入当前高亮的输出 |
| `M` | 静音/取消静音选中应用 |
| `Ctrl+Z` | 撤销最近一次路由 |

> **路由是两步操作**：先点击左侧应用卡片（不要点卡片底部的音量条），
> 卡片出现强调色边框、底部提示“已选择…”；然后再点击右侧输出模块卡片的
> 上半部分。同一应用的多条音频流会一起切换。输出卡片底部的音量条、
> 扬声器图标和 ☆ 分别只调音量、静音和设置系统默认输出，不会切换路由。

### 同一应用有多路音频时怎么处理？

YesPlayMusic、Chrome 等 Electron/Chromium 应用可能在多个 `<audio>`/WebAudio
上下文、切换播放实例或音频设备变化时同时保留两条 `sink-input`。插件会按应用
合并成一张卡片，并标注“2 路”等数量；点击输出设备时会一次性移动该应用的全部流。

路由完成后，如果该应用又创建了新的音频流，插件会把新流自动接入最近一次选择的
输出设备，避免“已经开始播放后切不过去”的情况。

## 设计说明

KDE 官方音量弹窗是 `plasma-pa` 中编译死的 C++ 小组件，没有公开的“在音量
弹窗内追加一个页签”的扩展点。这个项目采用 Plasma 官方支持的原生插件路径：

- 以 **Plasma Applet** 的形式安装，可放在面板或系统托盘；
- 复用 `org.kde.plasma.private.volume` 的原生 `SinkModel` / `SinkInputModel`，
  因此设备状态与应用路由和系统音量组件完全同步；
- 托盘图标本身就是一个音量控件（滚轮/中键），点击后展示路由图。

如果你要求它**字面意义上嵌进系统音量弹窗内部**，需要 fork/补丁
`plasma-pa` 的 QML/C++ 组件并替换系统包。这是另一条路线，默认不会去改
用户的系统组件；需要的话可以在此插件之外单独做。

> 注意：KDE 的 `private.volume` 模块属于 Plasma 私有 API，跨 Plasma
> 大版本升级时可能需要跟随调整。

## 项目结构

```text
plugin/com.misakisata.soundroute/
├── metadata.json                 # Plasma Applet 元数据 / 托盘声明
├── contents/config/main.xml      # 保存应用路由目标
└── contents/ui/
    ├── main.qml                  # 小程序入口、托盘图标、弹出面板
    ├── RoutePanel.qml            # 路由图、交互、布局
    ├── StreamCard.qml            # 应用音频卡片
    ├── SinkCard.qml              # 输出设备卡片
    ├── VolumeBar.qml             # 自定义音量条
    ├── AudioBars.qml             # 活动状态指示
    ├── SRPalette.qml             # 跟随 Plasma 主题的颜色
    └── audio.js                  # 名称/图标/音量工具
```

## 开发与静默验证

```bash
./scripts/lint.sh       # qmllint 全部 QML
./scripts/preview.sh    # 离屏渲染预览，不会弹窗
```

`tests/preview.qml` 使用模拟应用源与模拟输出设备，因此可以在不产生声音、
不改变路由的情况下检查视觉和交互。`tests/capture_preview.py`
需要 PyQt6；运行时使用 `offscreen` 平台和软件渲染。

完整的离屏回归测试（点击路由、多流合并、音量/静音、动画暂停、增删流）见
[`tests/README.md`](tests/README.md)。这些脚本会临时创建 `null-sink`
播放静音数据，结束时自动清理。

安装前验证：

```bash
XDG_DATA_HOME=/tmp/soundroute-data \
  kpackagetool6 --type Plasma/Applet --install plugin/com.misakisata.soundroute

XDG_DATA_HOME=/tmp/soundroute-data XDG_CONFIG_HOME=/tmp/soundroute-config \
  QT_QPA_PLATFORM=offscreen \
  plasmawindowed com.misakisata.soundroute
```

## 隐私与占用

- 全本地运行；不联网、不采集数据。
- 不修改除音频路由/音量/静音/默认输出之外的系统设置。
- 插件生命周期由 `plasmashell` 管理；关闭面板不会留下后台程序。

## License

MIT
