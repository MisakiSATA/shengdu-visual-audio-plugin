import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: card

    property var srPalette: ({
        accent: "#ed8f52",
        accentText: "#1b120c",
        foreground: "#f2ece4",
        muted: "#a89d91",
        dim: "#6f655b",
        border: "#352d26",
        borderStrong: "#514134",
        card: "#1b1815",
        cardHover: "#24201c",
        cardSelected: "#282019",
        green: "#76d2a1",
        amber: "#e3bc70"
    })
    property var stream: null
    property int deviceIndex: 0
    property string title: ""
    property string origin: ""
    property string routeTitle: ""
    property int streamCount: 1
    property string iconName: ""
    property real volumeValue: 0.0
    property bool muted: false
    property bool active: true
    property bool selected: false
    property bool animationsEnabled: true

    signal clicked()
    signal volumeMoved(real value)
    signal muteClicked()

    readonly property bool hovered: hoverHandler.hovered
    readonly property real percent: Math.round(volumeValue * 100)

    width: parent ? parent.width : 280
    implicitHeight: 86
    opacity: active ? 1.0 : 0.68
    Accessible.name: title
                     + (streamCount > 1
                        ? i18nd("plasma_applet_com.misakisata.soundroute", ", %1 streams", streamCount)
                        : "")
                     + (routeTitle.length > 0
                        ? i18nd("plasma_applet_com.misakisata.soundroute", ", output to %1", routeTitle)
                        : "")
                     + i18nd("plasma_applet_com.misakisata.soundroute", ", volume %1%", percent)
    Accessible.role: Accessible.Button

    Behavior on opacity {
        NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
    }

    HoverHandler { id: hoverHandler }

    Rectangle {
        id: surface
        anchors.fill: parent
        radius: 14
        color: card.selected ? card.srPalette.cardSelected
                             : (card.hovered ? card.srPalette.cardHover : card.srPalette.card)
        border.width: card.selected ? 1.4 : (card.hovered ? 1.1 : 1.0)
        border.color: card.selected ? card.srPalette.accent
                                    : (card.hovered ? card.srPalette.borderStrong : card.srPalette.border)

        Behavior on color {
            ColorAnimation { duration: 130; easing.type: Easing.OutCubic }
        }
        Behavior on border.color {
            ColorAnimation { duration: 130; easing.type: Easing.OutCubic }
        }
    }

    Rectangle {
        visible: card.selected
        anchors.left: parent.left
        anchors.leftMargin: 1.5
        anchors.verticalCenter: parent.verticalCenter
        width: 2.5
        height: parent.height - 36
        radius: 1.25
        color: card.srPalette.accent
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: card.clicked()
    }

    Rectangle {
        id: iconTile
        x: 12
        y: 14
        width: 38
        height: 38
        radius: 11
        color: Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b,
                       card.hovered ? 0.18 : 0.12)
        border.width: 1
        border.color: Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b,
                              card.selected ? 0.40 : 0.16)

        Text {
            anchors.centerIn: parent
            text: {
                var source = card.title;
                for (var i = 0; i < source.length; i++) {
                    if (source.charAt(i).trim().length > 0) {
                        return source.charAt(i).toUpperCase();
                    }
                }
                return "♪";
            }
            color: card.srPalette.accent
            font.pixelSize: 17
            font.weight: Font.DemiBold
        }

        Kirigami.Icon {
            id: appIcon
            anchors.centerIn: parent
            width: 29
            height: 29
            source: card.iconName
        }
    }

    Text {
        id: titleLabel
        x: 62
        y: 13
        width: parent.width - x - 46
        height: 20
        text: card.title
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        color: card.srPalette.foreground
        font.pixelSize: 14
        font.weight: Font.DemiBold
    }

    Text {
        id: subtitleLabel
        x: 62
        y: 33
        width: parent.width - x - 24
        height: 15
        text: {
            var base = card.origin;
            if (card.streamCount > 1) {
                base += i18nd("plasma_applet_com.misakisata.soundroute",
                              " · %1 streams", card.streamCount);
            }
            return card.routeTitle.length > 0 ? base + "  →  " + card.routeTitle : base;
        }
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        color: card.srPalette.muted
        font.pixelSize: 10
    }

    AudioBars {
        anchors.right: parent.right
        anchors.rightMargin: 14
        anchors.top: parent.top
        anchors.topMargin: 16
        active: card.active && !card.muted && card.visible && card.animationsEnabled
        barColor: card.muted ? card.srPalette.muted : card.srPalette.accent
        opacity: card.muted ? 0.38 : 1.0
    }

    MouseArea {
        id: muteArea
        x: 9
        y: parent.height - 30
        width: 26
        height: 26
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        Accessible.name: card.muted
                         ? i18nd("plasma_applet_com.misakisata.soundroute", "Unmute")
                         : i18nd("plasma_applet_com.misakisata.soundroute", "Mute")
        onClicked: card.muteClicked()

        Rectangle {
            anchors.fill: parent
            radius: 8
            color: muteArea.containsMouse
                   ? Qt.rgba(card.srPalette.foreground.r, card.srPalette.foreground.g,
                             card.srPalette.foreground.b, 0.08)
                   : "transparent"
        }

        Kirigami.Icon {
            anchors.centerIn: parent
            width: 15
            height: 15
            source: card.muted ? "audio-volume-muted-symbolic" : "audio-volume-medium-symbolic"
            isMask: true
            color: card.muted ? card.srPalette.accent
                              : (muteArea.containsMouse ? card.srPalette.foreground : card.srPalette.muted)
        }
    }

    VolumeBar {
        id: slider
        anchors.left: muteArea.right
        anchors.leftMargin: 5
        anchors.right: percentLabel.left
        anchors.rightMargin: 7
        anchors.verticalCenter: muteArea.verticalCenter
        height: 20
        value: card.volumeValue
        muted: card.muted
        accentColor: card.srPalette.accent
        trackColor: Qt.rgba(card.srPalette.foreground.r, card.srPalette.foreground.g,
                            card.srPalette.foreground.b, 0.16)
        knobColor: card.srPalette.foreground
        Accessible.name: i18nd("plasma_applet_com.misakisata.soundroute", "Volume")
        onMoved: function(value) { card.volumeMoved(value); }
    }

    Text {
        id: percentLabel
        anchors.right: parent.right
        anchors.rightMargin: 14
        anchors.verticalCenter: muteArea.verticalCenter
        width: 36
        text: card.muted
              ? i18nd("plasma_applet_com.misakisata.soundroute", "Muted")
              : card.percent + "%"
        horizontalAlignment: Text.AlignRight
        color: card.muted ? card.srPalette.accent : card.srPalette.muted
        font.pixelSize: 9
        font.family: "monospace"
    }

    Rectangle {
        id: port
        anchors.right: parent.right
        anchors.rightMargin: -1
        anchors.verticalCenter: parent.verticalCenter
        width: card.selected ? 11 : 9
        height: width
        radius: width / 2
        color: card.srPalette.card
        border.width: card.selected ? 2 : 1.2
        border.color: card.selected ? card.srPalette.accent : card.srPalette.borderStrong

        Rectangle {
            anchors.centerIn: parent
            width: 3
            height: 3
            radius: 1.5
            color: card.selected ? card.srPalette.accent : card.srPalette.muted
        }

        SequentialAnimation on scale {
            running: card.selected && card.visible && card.animationsEnabled
            loops: Animation.Infinite
            alwaysRunToEnd: false
            NumberAnimation { to: 1.28; duration: 700; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1.0; duration: 700; easing.type: Easing.InOutSine }
        }
    }

}
