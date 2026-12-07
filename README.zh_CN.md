# 声渡 · SoundRoute

[English](README.md) | **简体中文**

> 一个 **KDE Plasma 6 系统托盘插件**，把 PipeWire/PulseAudio 的路由关系画成
> 一张实时地图：左边是应用，右边是输出设备，点两下就连好。

声渡不是独立窗口程序，也不是 Electron 外壳。它是运行在 `plasmashell` 内的
原生 Plasma 小程序，**没有常驻后台进程**，读写的音量模型和 KDE 自带的音量
组件（`plasma-pa`）相同，因此路由状态始终和系统保持一致。

![声渡路由面板](docs/preview-dark.zh_CN.png)

*深色主题预览，使用演示数据；实际设备与应用由 PipeWire/PulseAudio 实时提供。*

## 功能

- **直达连线**：左侧应用流、右侧输出设备，每条正在使用的路由都画成一条线，
  没有中间节点。
- **一个应用一张卡片**：同一应用的多条 PipeWire 流会合并成一张卡片，并标出
  路数（如“2 路”）。对卡片做路由时整组一起移动。
- **两步完成路由**：先点应用卡片，再点输出卡片，声音立即改道。
- **状态一眼可读**：卡片上显示当前去向，连线会随悬停和选中高亮。
- **组音量与静音**：应用组的音量条和扬声器按钮作用于该应用的全部流；输出
  设备自己的音量、静音也直接可调。
- **记住输出**：路由目标按应用保存（按应用身份，而不是按流序号）。该应用
  之后新建的流会跟随最近一次选择；设备重新插拔时按设备名匹配。
- **尊重外部改动**：如果你用别的工具（例如系统音量组件）移动了某个应用，
  声渡不会把它强行拉回保存的目标。保存的目标用于新流，不用来覆盖你的手动
  调整。
- **可撤销**：每次路由后提示条提供“撤销”，`Ctrl+Z` 也能回退最近 5 次路由。
- **键盘操作**：`1`–`9`、方向键、`Enter`、`M`、`Esc`、`Ctrl+Z`。
- **默认输出**：设备卡片右下角的星标可直接切换系统默认输出。
- **系统托盘集成**：
  - 托盘图标随默认输出的音量和静音状态变化；
  - 图标上滚动滚轮调整默认输出音量；
  - 中键静音，左键打开完整路由面板；
  - 工具提示显示默认输出和音频流/设备数量。
- **跟随主题**：颜色取自 Plasma 的浅色/深色方案与强调色。
- **实时同步**：设备、音频流和播放状态的变化会自动刷新，不用重开面板。
- **轻量**：没有独立进程、没有 WebView、不联网、无遥测。

选中一个应用后的状态（同一应用的多路音频会合并显示）：

![选中路由源](docs/preview-selected.zh_CN.png)

## 要求

- KDE Plasma **6.x**（已在 Plasma 6.8.2 和 6.8.4 上验证）
- `plasma-pa` —— KDE 的 PipeWire/PulseAudio 音量后端
- `kpackagetool6` —— 由 `kpackage` 包提供

以下依赖用于翻译、构建和验证：

- `gettext`（`msgfmt`）：两种安装方式都会用它编译 `po/*.po`；缺少时仍可安装，
  但不带翻译
- CMake 3.21+，用于 CMake 安装方式
- `qmllint`（`qt6-declarative`），用于 QML 检查
- Python 3 + `PyQt6`，用于离屏预览渲染

## 安装

### 方式 A：kpackagetool6（最简单）

```bash
git clone https://github.com/MisakiSATA/shengdu-visual-audio-plugin.git
cd shengdu-visual-audio-plugin
./scripts/install.sh
```

脚本先把插件复制到临时目录，用 `msgfmt` 把 `po/*.po` 编译进副本的
`contents/locale`（装了 gettext 时），再对副本执行
`kpackagetool6 --upgrade` / `--install`。源码树不会被改动，装好的插件自带
翻译。缺少 `msgfmt` 时脚本会明确提示，并继续以无翻译方式安装。

脚本只安装到当前用户的 Plasma 小程序目录，**不会改你的面板，也不会重启
plasmashell**。

### 方式 B：CMake

```bash
cmake -S . -B build -DCMAKE_INSTALL_PREFIX="$HOME/.local"
cmake --build build
cmake --install build
```

这会安装到
`$HOME/.local/share/plasma/plasmoids/com.misakisata.soundroute`；如果存在
`po/*.po`，同时把翻译编译进包内。`po/` 不存在时构建会打印说明并跳过翻译。
安装到系统目录可改用 `-DCMAKE_INSTALL_PREFIX=/usr`，并用相应权限执行安装。
CMake 还会在系统标准 locale 目录放一份副本，供脱离 plasmashell 的离屏预览/
测试使用；已安装的插件本身不需要它。

### 添加到面板或系统托盘

1. 右键点击面板 → **进入编辑模式** → **添加组件**。
2. 搜索 **声渡音频路由**（英文界面下为 **SoundRoute**），拖到面板上。
3. 想放进系统托盘：右键系统托盘 → **配置系统托盘** → **额外项目** →
   启用 **声渡音频路由**。它会和系统音量图标并排显示。
4. 图标上滚动滚轮调音量，中键静音，左键打开路由面板。

### 更新后界面没变？

Plasma 会缓存已加载的 QML。更新后如果仍显示旧界面，请自己重启一次：

```bash
systemctl --user restart plasma-plasmashell.service
```

项目的脚本都不会自动做这件事。

### 卸载

```bash
./scripts/uninstall.sh
```

或：

```bash
kpackagetool6 --type Plasma/Applet --remove com.misakisata.soundroute
```

## 使用

路由是**两步操作**：先点击左侧**应用卡片本体**（不要点卡片底部的音量条），
再点击右侧**输出卡片的上半部分**。被选中的应用卡片会出现强调色边框和
“已选择”提示。输出卡片底部的音量条、扬声器图标和星标分别只负责调音量、
静音和设置系统默认输出，不会切换路由。

| 操作 | 效果 |
| --- | --- |
| 点击应用卡片 | 选中该应用；再点一次或按 `Esc` 取消 |
| 选中应用后点击输出卡片 | 把该应用的全部音频流移到目标设备 |
| 拖动音量条 | 调整应用组或输出设备的音量 |
| 点击扬声器图标 | 静音/取消静音应用组或设备 |
| 点击设备卡片上的 ☆ | 设为系统默认输出 |
| 托盘图标滚轮 | 调整默认输出音量 |
| 托盘图标中键 | 切换默认输出静音 |
| 托盘图标左键 | 打开路由面板 |
| `1`–`9` | 选中第 N 个应用 |
| `Shift+1`–`Shift+9` | 把选中应用直接接到第 N 个输出（尽力而为，可能被桌面快捷键截获） |
| `↑` / `↓` | 切换应用选择 |
| `←` / `→` | 选择目标输出 |
| `Enter` | 将选中应用接到高亮的输出 |
| `M` | 静音/取消静音选中应用 |
| `Ctrl+Z` | 撤销最近一次路由 |
| `Esc` | 取消选择 |

### 同一应用有多路音频

Chrome、YesPlayMusic 等 Electron/Chromium 应用可能同时保留多条
`sink-input`（多个媒体上下文、切换播放实例，或输出设备变化）。声渡按
**应用身份**（优先可执行文件名，其次应用名）而不是显示标题或流序号分组，
把同一应用合成一张卡片并标出路数，路由时一次移动全部流。

之后该应用新建的流会自动接入它最近一次选择的输出。如果你用别的工具改了
已有流的输出，声渡不会把它强行改回保存的目标；保存的目标只用于新流，不会
覆盖你的外部调整。

### 撤销

每次路由都会记录原设备和该应用原来保存的目标。提示条上的“撤销”按钮和
`Ctrl+Z` 会同时恢复这两者，最多回退 5 次。已经结束的流会被安全跳过。

## 翻译

界面文案通过 `po/` 下的标准 gettext 目录管理。英文是源语言，另有简体中文
翻译随版本发布。两种安装方式都会带上翻译：`scripts/install.sh` 在调用
`kpackagetool6` 之前把翻译编译进临时副本，CMake 安装则直接编译进包内。
安装后的目录是
`contents/locale/<lang>/LC_MESSAGES/plasma_applet_com.misakisata.soundroute.mo`；
Plasma 会自动为该插件注册这个域。CMake 还会在标准 locale 目录放一份副本，
供离屏预览/测试使用，已安装的插件本身不需要它。

Plasma 根据当前界面语言自动选择，插件内部没有语言开关。

要测试某种语言，可以在 **系统设置 → 区域设置 → 语言** 中切换，然后重启
`plasmashell`。不想改系统设置时可以临时测试：

```bash
systemctl --user set-environment LANGUAGE=zh_CN
systemctl --user restart plasma-plasmashell.service
# 之后可用 systemctl --user unset-environment LANGUAGE 还原
```

## 设计说明

KDE 官方音量弹窗是 `plasma-pa` 里编译死的 C++ 小程序，没有公开的“在音量
弹窗里追加一个页签”的扩展点；它的 QML/C++ 组件对第三方扩展来说基本是死
代码。因此声渡走 Plasma 官方支持的原生插件路线：

- 以 **Plasma Applet** 的形式安装，可放在面板或系统托盘；
- 复用 `org.kde.plasma.private.volume` 的原生 `SinkModel` /
  `SinkInputModel`，设备状态与应用路由和系统音量组件完全同步；
- 托盘图标本身就是音量控件（滚轮/中键），点开则是路由图。

如果要求它**字面意义上嵌进系统音量弹窗内部**，需要 fork 或补丁
`plasma-pa` 并替换系统包。那是另一条路线，本项目默认不去改用户的系统组件。

> 注意：`org.kde.plasma.private.volume` 属于 Plasma 私有 API，跨 Plasma
> 大版本升级时可能需要跟随调整。

## 开发与验证

以下命令全部离屏运行：不弹窗、不改路由、不发声。

```bash
./scripts/check.sh        # qmllint + msgfmt --check + 离屏预览
./scripts/lint.sh         # 仅 qmllint
./scripts/preview.sh /tmp/soundroute.png
```

`./scripts/check.sh` 会在对应类别失败时返回非零，并在最后打印
`Result: PASS` 或 `Result: FAIL`。没有 PyQt6 的机器可以加 `--no-preview`。

不碰真实 Plasma 数据地检查安装：

```bash
cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/tmp/soundroute-prefix
cmake --build build
cmake --install build
XDG_DATA_HOME=/tmp/soundroute-prefix/share \
  kpackagetool6 --type Plasma/Applet --list
```

完整的静默音频回归测试（临时 `null-sink`、点击路由、多流合并、撤销、音量
拖动）见 [`tests/README.md`](tests/README.md)。它们会创建临时音频设备，因此
没有并入 `check.sh`。

## 项目结构

```text
plugin/com.misakisata.soundroute/
├── metadata.json                 # Plasma Applet 元数据 / 托盘声明
├── contents/config/main.xml      # 保存每个应用的路由目标
└── contents/ui/
    ├── main.qml                  # 小程序入口、托盘图标、弹出面板
    ├── RoutePanel.qml            # 路由图、交互、布局
    ├── StreamCard.qml            # 应用音频卡片
    ├── SinkCard.qml              # 输出设备卡片
    ├── VolumeBar.qml             # 自定义音量条
    ├── AudioBars.qml             # 播放活动指示
    ├── SRPalette.qml             # 跟随 Plasma 主题的颜色
    ├── SRStrings.qml             # 翻译后的界面文案
    └── audio.js                  # 名称/图标/音量工具
po/                               # gettext 翻译目录（可选）
tests/                            # 离屏预览与音频回归工具
scripts/                          # install、uninstall、check、lint、preview
CMakeLists.txt                    # 暂存 + 翻译 + 安装
.github/workflows/ci.yml          # Arch 容器 CI
```

## 隐私

- 全本地运行；不联网、不采集数据。
- 只修改音频路由、音量、静音和默认输出。
- 插件生命周期由 `plasmashell` 管理；关闭面板不会留下后台程序。

## License

MIT，详见 [LICENSE](LICENSE)。版本变更见
[CHANGELOG.md](CHANGELOG.md)。
