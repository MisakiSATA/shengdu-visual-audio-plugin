# Changelog

All notable changes to SoundRoute are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions use [Semantic Versioning](https://semver.org/).

## [0.5.0] - 2026-12-07

### Added

- gettext-based UI translations (`po/` catalogs, compiled by both installers
  into the package's `contents/locale/<lang>/LC_MESSAGES/`). English is the
  source language and a Simplified Chinese catalog ships with this release;
  Plasma selects the catalog from the interface language.
- CMake build: stage the KPackage, compile translations with `msgfmt`, and
  install to `<prefix>/share/plasma/plasmoids/com.misakisata.soundroute`.
  Falls back to a plain `install(DIRECTORY)` when the Plasma/KPackage CMake
  macros are unavailable.
- GitHub Actions CI in an Arch Linux container: QML lint, catalog validation,
  offscreen preview artifact, CMake install, registry check, and the silent
  regression suite when available.
- `scripts/check.sh`: one offscreen command that runs `qmllint`,
  `msgfmt --check` and the preview renderer and prints PASS/FAIL.
- English `README.md` plus `README.zh_CN.md`, cross-linked.
- `CHANGELOG.md`, `.editorconfig`, `.gitattributes`, and a wider `.gitignore`
  for build/cache artifacts.

### Changed

- Version bumped to 0.5.0; metadata now includes `KPlugin.BugReportUrl` and a
  description that states the multi-stream/group-switch/remembered-output
  behaviour.
- Application identity is derived from identity metadata only — the executable
  name, then the application name — instead of the display title, so grouping
  and remembered targets survive renames, theme changes and stream recreation.
  Streams that expose no identity at all are kept apart instead of being merged.
- Installer/uninstaller messages are clearer and still never restart
  `plasmashell`; they only print the optional restart command.

### Fixed

- A route changed outside SoundRoute is no longer forced back to the saved
  target on the next refresh. Saved targets apply to new streams only.
- Keyboard fallback handling selects the intended app/output when no explicit
  selection exists, including the shifted-number direct-route path.
- `Esc` and `Ctrl+Z` only act on the state they are meant to change.

## [0.4.0] - 2026-12-02

### Changed

- Reduced repaint work: edge canvas repaints are coalesced, per-sink route
  counts are cached, and group value refreshes are batched.
- Group refresh paths update the existing model in place instead of rebuilding
  delegates, lowering idle and playback-time CPU use.

## [0.1.0] - 2026-12-02

### Added

- Initial release of the SoundRoute Plasma 6 applet.
- Two-column routing map with direct app-to-device lines.
- Merging of multiple streams from the same application into one card.
- Two-click routing, group volume, group mute, and default-output switching.
- Per-application remembered output, including newly created streams.
- Undo toast with a five-step history and `Ctrl+Z`.
- Keyboard routing shortcuts and system tray volume/mute integration.
- Plasma light/dark theme awareness and live PipeWire/PulseAudio updates.
