import QtQuick

Item {
    id: control

    property real value: 0.0
    property bool muted: false
    property color accentColor: "#ed8f52"
    property color trackColor: "#3b332b"
    property color knobColor: "#f2eadd"

    signal moved(real value)

    readonly property bool hovered: mouseArea.containsMouse
    readonly property bool dragging: mouseArea.pressed
    readonly property real shownValue: dragging ? dragValue : Math.max(0, Math.min(1, value))
    property real dragValue: 0

    implicitHeight: 20

    Rectangle {
        id: track
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        height: control.hovered || control.dragging ? 5 : 4
        radius: height / 2
        color: control.trackColor
        opacity: control.muted ? 0.45 : 1.0

        Behavior on height {
            NumberAnimation { duration: 90; easing.type: Easing.OutCubic }
        }

        Rectangle {
            id: fill
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            width: Math.max(0, Math.min(1, control.shownValue)) * parent.width
            radius: height / 2
            color: control.muted ? control.trackColor.lighter(1.35) : control.accentColor
        }
    }

    Rectangle {
        id: knob
        width: control.hovered || control.dragging ? 10 : 8
        height: width
        radius: width / 2
        anchors.verticalCenter: parent.verticalCenter
        x: Math.max(0, Math.min(parent.width - width, control.shownValue * parent.width - width / 2))
        color: control.muted ? control.knobColor : control.knobColor
        border.width: 1
        border.color: Qt.rgba(0, 0, 0, 0.18)

        Behavior on width {
            NumberAnimation { duration: 90; easing.type: Easing.OutCubic }
        }

        Rectangle {
            anchors.centerIn: parent
            width: parent.width + 8
            height: width
            radius: width / 2
            color: Qt.rgba(control.accentColor.r, control.accentColor.g, control.accentColor.b, 0.10)
            visible: control.hovered || control.dragging
        }
    }

    Timer {
        id: throttle
        interval: 45
        repeat: false
        property real pendingValue: -1
        onTriggered: {
            if (pendingValue >= 0) {
                control.moved(pendingValue);
                pendingValue = -1;
            }
        }
    }

    function valueAt(x) {
        var width = Math.max(1, mouseArea.width);
        return Math.max(0, Math.min(1, x / width));
    }

    function updateAt(x) {
        dragValue = valueAt(x);
        if (throttle.running) {
            throttle.pendingValue = dragValue;
        } else {
            control.moved(dragValue);
            throttle.start();
        }
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        anchors.topMargin: -6
        anchors.bottomMargin: -6
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor

        onPressed: function(mouse) {
            control.dragValue = control.valueAt(mouse.x);
            control.updateAt(mouse.x);
        }
        onPositionChanged: function(mouse) {
            if (pressed) {
                control.updateAt(mouse.x);
            }
        }
        onReleased: {
            if (throttle.running) {
                throttle.pendingValue = -1;
                throttle.stop();
            }
            control.moved(control.dragValue);
        }
        onCanceled: {
            throttle.pendingValue = -1;
            throttle.stop();
        }
    }
}
