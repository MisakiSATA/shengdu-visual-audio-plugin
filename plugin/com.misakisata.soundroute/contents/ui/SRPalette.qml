import QtQuick
import org.kde.kirigami as Kirigami

QtObject {
    id: palette

    readonly property color systemBackground: Kirigami.Theme.backgroundColor
    readonly property color foreground: Kirigami.Theme.textColor
    readonly property color accent: Kirigami.Theme.highlightColor
    readonly property color accentText: Kirigami.Theme.highlightedTextColor

    readonly property real luminance: 0.2126 * systemBackground.r
                                       + 0.7152 * systemBackground.g
                                       + 0.0722 * systemBackground.b
    readonly property bool dark: luminance < 0.5

    readonly property color panel: dark ? Qt.lighter(systemBackground, 1.065)
                                         : Qt.darker(systemBackground, 1.025)
    readonly property color panelTop: dark ? Qt.lighter(systemBackground, 1.085)
                                            : Qt.darker(systemBackground, 1.01)
    readonly property color card: dark ? Qt.lighter(systemBackground, 1.14)
                                        : Qt.darker(systemBackground, 1.055)
    readonly property color cardHover: dark ? Qt.lighter(systemBackground, 1.20)
                                             : Qt.darker(systemBackground, 1.09)
    readonly property color cardSelected: dark ? Qt.lighter(systemBackground, 1.17)
                                                : Qt.darker(systemBackground, 1.065)
    readonly property color raised: dark ? Qt.lighter(systemBackground, 1.26)
                                          : Qt.darker(systemBackground, 1.12)

    readonly property color border: Qt.rgba(foreground.r, foreground.g, foreground.b, dark ? 0.12 : 0.14)
    readonly property color borderStrong: Qt.rgba(foreground.r, foreground.g, foreground.b, dark ? 0.22 : 0.23)
    readonly property color muted: Qt.rgba(foreground.r, foreground.g, foreground.b, 0.62)
    readonly property color dim: Qt.rgba(foreground.r, foreground.g, foreground.b, 0.40)
    readonly property color faint: Qt.rgba(foreground.r, foreground.g, foreground.b, 0.18)

    readonly property color accentSoft: Qt.rgba(accent.r, accent.g, accent.b, 0.14)
    readonly property color accentFaint: Qt.rgba(accent.r, accent.g, accent.b, 0.075)
    readonly property color glow: Qt.rgba(accent.r, accent.g, accent.b, 0.10)
    readonly property color green: "#6ed6a2"
    readonly property color amber: "#e7bd72"
    readonly property color red: "#ee7b75"
}
