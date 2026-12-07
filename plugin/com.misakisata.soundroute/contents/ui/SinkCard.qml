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
    property var sink: null
    property int sinkIndex: 0
    property string title: ""
    property string detail: ""
    property string iconName: "audio-card-symbolic"
    property real volumeValue: 0.0
    property bool muted: false
    property bool isDefault: false
    property bool targetMode: false
    property bool currentTarget: false
    property bool keyboardTarget: false

    signal clicked()
    signal volumeMoved(real value)
    signal muteClicked()
    signal defaultClicked()

    readonly property bool hovered: hoverHandler.hovered
    readonly property real percent: Math.round(volumeValue * 100)
    readonly property int state: sink ? sink.state : 3
    readonly property string stateText: state === 1
                                        ? i18nd("plasma_applet_com.misakisata.soundroute", "Running")
                                        : (state === 2
                                           ? i18nd("plasma_applet_com.misakisata.soundroute", "Ready")
                                           : i18nd("plasma_applet_com.misakisata.soundroute", "Idle"))
    readonly property color stateColor: state === 1 ? srPalette.green
                                          : (state === 2 ? srPalette.amber : srPalette.dim)

    width: parent ? parent.width : 280
    implicitHeight: 86
    Accessible.name: title
                     + i18nd("plasma_applet_com.misakisata.soundroute", ", volume %1%", percent)
                     + (isDefault
                        ? i18nd("plasma_applet_com.misakisata.soundroute", ", current default output")
                        : "")
    Accessible.role: Accessible.Button

    HoverHandler { id: hoverHandler }

    Rectangle {
        id: surface
        anchors.fill: parent
        radius: 14
        color: card.targetMode && card.hovered
               ? Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b, 0.10)
               : (card.hovered ? card.srPalette.cardHover : card.srPalette.card)
        border.width: card.keyboardTarget ? 1.8
                     : ((card.targetMode && card.hovered) ? 1.4 : (card.hovered ? 1.1 : 1.0))
        border.color: card.keyboardTarget
                      ? card.srPalette.accent
                      : (card.targetMode && card.hovered)
                      ? card.srPalette.accent
                      : (card.currentTarget && card.targetMode
                         ? Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b, 0.52)
                         : (card.hovered ? card.srPalette.borderStrong : card.srPalette.border))

        Behavior on color {
            ColorAnimation { duration: 130; easing.type: Easing.OutCubic }
        }
        Behavior on border.color {
            ColorAnimation { duration: 130; easing.type: Easing.OutCubic }
        }
    }

    MouseArea {
        id: bodyArea
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton
        hoverEnabled: true
        cursorShape: card.targetMode ? Qt.PointingHandCursor : Qt.ArrowCursor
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
                       card.hovered ? 0.16 : 0.10)
        border.width: 1
        border.color: Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b,
                              card.isDefault ? 0.34 : 0.14)

        Kirigami.Icon {
            anchors.centerIn: parent
            width: 24
            height: 24
            source: card.iconName
            isMask: true
            color: card.srPalette.accent
        }
    }

    Text {
        id: titleLabel
        x: 62
        y: 13
        width: parent.width - x - 98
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
        text: card.detail
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        color: card.srPalette.muted
        font.pixelSize: 10
    }

    Item {
        id: topBadge
        anchors.right: parent.right
        anchors.rightMargin: 12
        anchors.top: parent.top
        anchors.topMargin: 12
        width: card.targetMode ? 52 : 44
        height: 22

        Rectangle {
            anchors.fill: parent
            radius: 10
            visible: card.targetMode
            color: Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b,
                           card.hovered ? 0.16 : 0.10)
            border.width: 1
            border.color: Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b, 0.70)

            Text {
                anchors.centerIn: parent
                text: i18nd("plasma_applet_com.misakisata.soundroute", "Connect")
                color: card.srPalette.accent
                font.pixelSize: 9
                font.weight: Font.DemiBold
            }
        }

        Rectangle {
            anchors.fill: parent
            radius: 10
            visible: !card.targetMode && card.isDefault
            color: Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b, 0.12)
            border.width: 1
            border.color: Qt.rgba(card.srPalette.accent.r, card.srPalette.accent.g, card.srPalette.accent.b, 0.30)

            Text {
                anchors.centerIn: parent
                text: i18nd("plasma_applet_com.misakisata.soundroute", "Default")
                color: card.srPalette.accent
                font.pixelSize: 9
                font.weight: Font.DemiBold
            }
        }

        Row {
            visible: !card.targetMode && !card.isDefault
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            spacing: 4

            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: 5
                height: 5
                radius: 2.5
                color: card.stateColor
            }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: card.stateText
                color: card.srPalette.muted
                font.pixelSize: 8
            }
        }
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
        anchors.rightMargin: 6
        anchors.verticalCenter: muteArea.verticalCenter
        height: 20
        value: card.volumeValue
        muted: card.muted
        accentColor: card.srPalette.accent
        trackColor: Qt.rgba(card.srPalette.foreground.r, card.srPalette.foreground.g,
                            card.srPalette.foreground.b, 0.16)
        knobColor: card.srPalette.foreground
        Accessible.name: i18nd("plasma_applet_com.misakisata.soundroute", "Output volume")
        onMoved: function(value) { card.volumeMoved(value); }
    }

    Text {
        id: percentLabel
        anchors.right: starArea.left
        anchors.rightMargin: 5
        anchors.verticalCenter: muteArea.verticalCenter
        width: 34
        text: card.muted
              ? i18nd("plasma_applet_com.misakisata.soundroute", "Muted")
              : card.percent + "%"
        horizontalAlignment: Text.AlignRight
        color: card.muted ? card.srPalette.accent : card.srPalette.muted
        font.pixelSize: 9
        font.family: "monospace"
    }

    MouseArea {
        id: starArea
        width: 24
        height: 26
        anchors.right: parent.right
        anchors.rightMargin: 9
        anchors.verticalCenter: muteArea.verticalCenter
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        Accessible.name: card.isDefault
                         ? i18nd("plasma_applet_com.misakisata.soundroute", "Current default")
                         : i18nd("plasma_applet_com.misakisata.soundroute", "Set as default output")
        onClicked: {
            if (!card.isDefault) {
                card.defaultClicked();
            }
        }

        Rectangle {
            anchors.fill: parent
            radius: 8
            color: starArea.containsMouse
                   ? Qt.rgba(card.srPalette.foreground.r, card.srPalette.foreground.g,
                             card.srPalette.foreground.b, 0.08)
                   : "transparent"
        }

        Text {
            anchors.centerIn: parent
            text: card.isDefault ? "★" : "☆"
            color: card.isDefault
                   ? card.srPalette.accent
                   : (starArea.containsMouse ? card.srPalette.foreground : card.srPalette.dim)
            font.pixelSize: 15
        }
    }

    Rectangle {
        id: port
        anchors.left: parent.left
        anchors.leftMargin: -1
        anchors.verticalCenter: parent.verticalCenter
        width: card.targetMode ? 11 : 9
        height: width
        radius: width / 2
        color: card.srPalette.card
        border.width: card.targetMode ? 1.8 : 1.2
        border.color: card.targetMode ? card.srPalette.accent : card.srPalette.borderStrong

        Rectangle {
            anchors.centerIn: parent
            width: 3
            height: 3
            radius: 1.5
            color: card.targetMode ? card.srPalette.accent : card.srPalette.muted
        }
    }
}
