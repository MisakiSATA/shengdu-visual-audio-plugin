# SoundRoute

**English** | [Chinese (Simplified)](README.zh_CN.md)

> A KDE Plasma 6 system tray applet that draws PipeWire/PulseAudio routing as a
> live map: application cards on the left, output devices on the right, one
> click to connect.

SoundRoute is not a standalone window or an Electron shell. It is a native
Plasma applet running inside `plasmashell`, with **no background daemon**. It
reads and writes the same volume models as KDE's own volume applet
(`plasma-pa`), so routing stays in sync with the rest of your desktop.

![SoundRoute routing panel](docs/preview-dark.png)

*Dark theme preview with demo data. Real devices and applications come from
PipeWire/PulseAudio at runtime.*

## Features

- **Direct map, no extra hops**: app streams on the left, output devices on the
  right, and a line for every live route.
- **One card per application**: several PipeWire streams from the same app are
  merged into one card labelled with a stream count (`2 streams`). Routing the
  card moves the whole group at once.
- **Two-click routing**: select an app card, then click an output card. Audio
  moves immediately.
- **Readable state**: every card shows where it currently goes; lines highlight
  on hover and selection.
- **Group volume and mute**: drag an app group's volume bar, or mute the group
  from its speaker button. A device's own volume and mute work the same way.
- **Remembered output**: the target is stored per application (by app identity,
  not by stream index). New streams of that app follow the last target, and the
  remembered device is matched by name when a device is replugged.
- **External changes are respected**: if you move an app with another tool
  (for example the standard volume applet), SoundRoute keeps that choice
  instead of snapping the stream back to its saved target.
- **Undo**: after each route a toast offers Undo; `Ctrl+Z` also steps back
  through the last five route changes.
- **Keyboard control**: `1`–`9`, arrow keys, `Enter`, `M`, `Esc`, and `Ctrl+Z`.
- **Default output switcher**: the star on a device card sets the system
  default output.
- **System tray integration**:
  - the tray icon mirrors the default output's volume and mute state;
  - the mouse wheel over the icon changes the default output volume;
  - middle-click toggles mute;
  - left-click opens the full routing panel;
  - the tooltip lists the default output and stream/device counts.
- **Theme aware**: colours follow Plasma's light/dark colour scheme and accent
  colour.
- **Live updates**: device, stream and playback-state changes from
  PipeWire/PulseAudio appear without reopening the panel.
- **Lightweight**: no separate process, no WebView, no network access, no
  telemetry.

After selecting an application (its multiple streams are shown as one group):

![A selected routing source](docs/preview-selected.png)

## Requirements

- KDE Plasma **6.x** (tested on Plasma 6.8.2 and 6.8.4)
- `plasma-pa` — KDE's PipeWire/PulseAudio volume backend
- `kpackagetool6` — provided by the `kpackage` package

Optional, for translations, building and verification:

- `gettext` (`msgfmt`): both installers compile `po/*.po`; without it the
  applet still installs, but untranslated
- CMake 3.21+ for the CMake install method
- `qmllint` (from `qt6-declarative`) for QML linting
- Python 3 with `PyQt6` for the offscreen preview renderer

## Installation

### Option A: kpackagetool6 (simplest)

```bash
git clone https://github.com/MisakiSATA/shengdu-visual-audio-plugin.git
cd shengdu-visual-audio-plugin
./scripts/install.sh
```

The script copies the applet to a temporary staging directory, compiles
`po/*.po` with `msgfmt` into that copy (when gettext is installed), and then
runs `kpackagetool6 --upgrade` / `--install` on the staged copy. The source
tree stays untouched and the installed applet includes its translations. If
`msgfmt` is missing, the script says so and installs without translations.

It installs into your user-level Plasma package directory only. It never edits
your panel and never restarts `plasmashell`.

### Option B: CMake

```bash
cmake -S . -B build -DCMAKE_INSTALL_PREFIX="$HOME/.local"
cmake --build build
cmake --install build
```

This installs to
`$HOME/.local/share/plasma/plasmoids/com.misakisata.soundroute` and compiles
`po/*.po` into the package when catalogs are present. If `po/` does not exist,
the build prints a note and skips translations. For a system-wide install use
`-DCMAKE_INSTALL_PREFIX=/usr` and run the install step with appropriate
privileges. CMake also writes a copy of the catalogs under the standard locale
directory so offscreen previews/tests can resolve them outside plasmashell;
the installed applet itself does not need that copy.

### Add it to a panel or the system tray

1. Right-click the panel → **Enter Edit Mode** → **Add Widgets**.
2. Search for **SoundRoute** (the localized name is shown in non-English
   locales) and drag it onto the panel.
3. To keep it in the system tray: right-click the tray → **Configure System
   Tray** → **Extra Items** → enable **SoundRoute**. It then sits next to the
   standard volume icon.
4. Wheel on the icon adjusts volume, middle-click mutes, left-click opens the
   routing panel.

### After an update

Plasma caches loaded QML. If an updated applet still shows the old UI, restart
Plasma once yourself:

```bash
systemctl --user restart plasma-plasmashell.service
```

None of the project scripts do this automatically.

### Uninstall

```bash
./scripts/uninstall.sh
```

or:

```bash
kpackagetool6 --type Plasma/Applet --remove com.misakisata.soundroute
```

## Usage

Routing is a **two-step** operation: first click the **app card** (not its
volume bar), then click the **upper part** of an output card. The app card
gains an accent border and a "selected" note. The volume bar, speaker button
and star at the bottom of an output card change volume, mute and the system
default output — they do not move routes.

| Action | Effect |
| --- | --- |
| Click an app card | Select that application; click again or press `Esc` to cancel |
| Click an output card while an app is selected | Move every stream of that app to the device |
| Drag a volume bar | Adjust the app group's or the device's volume |
| Click a speaker button | Mute/unmute the app group or the device |
| Click the ☆ on a device card | Make it the system default output |
| Wheel over the tray icon | Adjust the default output volume |
| Middle-click the tray icon | Toggle mute on the default output |
| Left-click the tray icon | Open the routing panel |
| `1`–`9` | Select app card N |
| `Shift+1`–`Shift+9` | Route the selected app straight to output N (best effort; desktop shortcuts may intercept) |
| `↑` / `↓` | Move the app selection |
| `←` / `→` | Choose the target output |
| `Enter` | Route the selected app to the highlighted output |
| `M` | Mute/unmute the selected app |
| `Ctrl+Z` | Undo the most recent route change |
| `Esc` | Clear the selection |

### Applications with several audio streams

Electron/Chromium apps such as Chrome or YesPlayMusic can keep more than one
`sink-input` alive (multiple media contexts, a playback instance switch, or an
output device change). SoundRoute groups streams by application identity — the
executable name first, then the application name — rather than by display title
or stream index, shows the count on one card, and moves all of the app's streams
together.

When the app later creates a new stream, that stream joins the most recently
chosen output for the app. If you change an existing stream's output with
another tool, SoundRoute does not force it back to the remembered target; the
saved target is applied to new streams, not used to police your external
changes.

### Undo

Every route change records the previous device and the app's previous saved
target. The toast's **Undo** button and `Ctrl+Z` restore both, up to five
changes back. Streams that have already ended are skipped safely.

## Translations

The applet's UI strings go through standard gettext catalogs in `po/`. English
is the source language; a Simplified Chinese catalog ships with the release.
Both installation paths include translations: `scripts/install.sh` compiles
them into a staged package before calling `kpackagetool6`, and the CMake
install compiles them into the package. The installed catalog is
`contents/locale/<lang>/LC_MESSAGES/plasma_applet_com.misakisata.soundroute.mo`;
Plasma registers that domain for the applet automatically. CMake also writes a
copy under the standard locale directory for offscreen previews/tests, but the
installed applet does not need it.

Plasma selects the catalog that matches your Plasma language; there is no
in-app language switch.

To test a language, change **System Settings → Regional Settings → Language**
and restart `plasmashell`. For a one-off test without changing your settings:

```bash
systemctl --user set-environment LANGUAGE=zh_CN
systemctl --user restart plasma-plasmashell.service
# undo later with: systemctl --user unset-environment LANGUAGE
```

## Design notes

KDE's official volume popup lives in `plasma-pa` as a compiled C++ applet. It
has no public extension point for adding a routing tab, and its QML/C++ pieces
are effectively dead code for third-party extension. SoundRoute therefore uses
the supported native-plugin route instead:

- it is installed as a **Plasma Applet** and can live on a panel or in the
  system tray;
- it reuses the native `SinkModel` / `SinkInputModel` from
  `org.kde.plasma.private.volume`, so device state and app routing stay
  consistent with the system volume applet;
- the tray icon itself is the volume control (wheel/middle-click), and opening
  it shows the routing map.

Embedding the map *inside* the system volume popup would require forking or
patching `plasma-pa` and replacing the system package. That is a different
project and is intentionally not done here.

> Note: `org.kde.plasma.private.volume` is a Plasma private API and may need
> adjustments across Plasma major versions.

## Development and verification

Everything below is offscreen: no window opens and no audio is routed.

```bash
./scripts/check.sh        # qmllint + msgfmt --check + offscreen render
./scripts/lint.sh         # qmllint only
./scripts/preview.sh /tmp/soundroute.png
```

`./scripts/check.sh` runs all three checks, then prints a final
`Result: PASS` or `Result: FAIL` and exits non-zero when any check failed. Use
`--no-preview` on machines without PyQt6.

Build and inspect the install without touching your real Plasma data:

```bash
cmake -S . -B build -DCMAKE_INSTALL_PREFIX=/tmp/soundroute-prefix
cmake --build build
cmake --install build
XDG_DATA_HOME=/tmp/soundroute-prefix/share \
  kpackagetool6 --type Plasma/Applet --list
```

The silent audio regression tests (temporary `null-sink`s, click routing,
group merging, undo, volume drag) are documented in
[`tests/README.md`](tests/README.md). They are not part of `check.sh` because
they create temporary audio devices.

## Project structure

```text
plugin/com.misakisata.soundroute/
├── metadata.json                 # Plasma Applet metadata / tray declaration
├── contents/config/main.xml      # persisted per-app route targets
└── contents/ui/
    ├── main.qml                  # applet entry, tray icon, popup
    ├── RoutePanel.qml            # routing graph, interaction, layout
    ├── StreamCard.qml            # application stream card
    ├── SinkCard.qml              # output device card
    ├── VolumeBar.qml             # custom volume bar
    ├── AudioBars.qml             # playback activity indicator
    ├── SRPalette.qml             # Plasma theme colours
    ├── SRStrings.qml             # translated UI strings
    └── audio.js                  # naming/icon/volume helpers
po/                               # gettext catalogs (optional)
tests/                            # offscreen preview + audio regression tools
scripts/                          # install, uninstall, check, lint, preview
CMakeLists.txt                    # staging + translations + install
.github/workflows/ci.yml          # Arch container CI
```

## Privacy

- Runs entirely locally; no network access, no telemetry.
- Changes only audio routing, volume, mute and the default output.
- The applet's lifetime is managed by `plasmashell`; closing the panel leaves
  no background program behind.

## License

MIT — see [LICENSE](LICENSE). Changes are listed in
[CHANGELOG.md](CHANGELOG.md).
