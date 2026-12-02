import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.plasmoid
import org.kde.plasma.private.volume 0.1
import "audio.js" as Audio

PlasmoidItem {
    id: root

    readonly property var defaultSink: Server.defaultSink
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical

    Plasmoid.status: PlasmaCore.Types.ActiveStatus
    Plasmoid.icon: defaultSink
                   ? Audio.volumeIcon(defaultSink.volume, defaultSink.muted)
                   : "audio-volume-muted-symbolic"
    toolTipMainText: "声渡 · 音频路由"
    toolTipTextFormat: Text.PlainText
    toolTipSubText: {
        var sink = Server.defaultSink;
        var lines = [];
        if (sink) {
            lines.push("默认输出：" + Audio.sinkTitle(sink)
                       + " · " + Audio.volumePercent(sink.volume) + "%");
        } else {
            lines.push("未发现音频输出设备");
        }
        lines.push(audioInputModel.count + " 路音频流 · " + audioSinkModel.count + " 个输出设备");
        return lines.join("\n");
    }

    preferredRepresentation: compactRepresentation

    SinkModel { id: audioSinkModel }
    SinkInputModel { id: audioInputModel }

    readonly property var audioSinks: audioSinkModel
    readonly property var audioInputs: audioInputModel

    compactRepresentation: MouseArea {
        id: compactArea

        readonly property int iconSize: Kirigami.Units.iconSizes.smallMedium
        implicitWidth: iconSize
        implicitHeight: iconSize
        Layout.preferredWidth: root.vertical ? -1 : implicitWidth
        Layout.preferredHeight: root.vertical ? implicitHeight : -1
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor

        Accessible.name: root.defaultSink
                         ? "声渡音频路由，默认输出音量 "
                           + Audio.volumePercent(root.defaultSink.volume) + "%"
                         : "声渡音频路由"
        Accessible.role: Accessible.Button

        onClicked: function(mouse) {
            if (mouse.button === Qt.MiddleButton) {
                if (Server.defaultSink) {
                    Server.defaultSink.muted = !Server.defaultSink.muted;
                }
            } else {
                root.expanded = !root.expanded;
            }
        }

        onWheel: function(wheel) {
            if (!Server.defaultSink) {
                return;
            }
            var step = (wheel.angleDelta.y > 0 ? 0.02 : -0.02) * 65536;
            Server.defaultSink.volume = Audio.clampVolume(Server.defaultSink.volume + step);
            wheel.accepted = true;
        }

        Kirigami.Icon {
            anchors.centerIn: parent
            width: parent.iconSize
            height: parent.iconSize
            source: root.defaultSink
                    ? Audio.volumeIcon(root.defaultSink.volume, root.defaultSink.muted)
                    : "audio-volume-muted-symbolic"
        }

        Rectangle {
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            width: 5
            height: 5
            radius: 2.5
            color: Kirigami.Theme.highlightColor
            border.width: 1
            border.color: Kirigami.Theme.backgroundColor
            visible: audioInputModel.count > 0
        }
    }

    fullRepresentation: PlasmaExtras.Representation {
        id: representation

        implicitWidth: 940
        implicitHeight: 620
        Layout.minimumWidth: 840
        Layout.minimumHeight: 560
        Layout.preferredWidth: 940
        Layout.preferredHeight: 620

        leftPadding: 0
        rightPadding: 0
        topPadding: 0
        bottomPadding: 0

        contentItem: Item {
            RoutePanel {
                anchors.fill: parent
                sourceModel: root.audioInputs
                sinkModel: root.audioSinks
                appletConfig: Plasmoid.configuration
                animationsEnabled: root.expanded
                onCloseRequested: root.expanded = false
            }
        }
    }
}
