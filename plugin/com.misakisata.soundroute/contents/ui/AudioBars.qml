import QtQuick

Item {
    id: bars
    property color barColor: "#6ed6a2"
    property bool active: true
    implicitWidth: 15
    implicitHeight: 15

    Row {
        anchors.centerIn: parent
        spacing: 2.5

        Repeater {
            model: 3
            Rectangle {
                width: 2.2
                height: active ? 5 + index * 2 : 4
                radius: 1.1
                anchors.verticalCenter: parent.verticalCenter
                color: bars.active ? bars.barColor : bars.barColor
                opacity: bars.active ? 0.9 - index * 0.12 : 0.38

                SequentialAnimation on height {
                    running: bars.active
                    loops: Animation.Infinite
                    alwaysRunToEnd: false
                    PauseAnimation { duration: 120 + index * 70 }
                    NumberAnimation {
                        to: 10 + index * 2
                        duration: 280 + index * 60
                        easing.type: Easing.InOutSine
                    }
                    NumberAnimation {
                        to: 4
                        duration: 320 + index * 40
                        easing.type: Easing.InOutSine
                    }
                }
            }
        }
    }
}
