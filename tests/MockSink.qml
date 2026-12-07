import QtQuick

// Minimal stand-in for a Plasma PulseObject sink.
QtObject {
    property int index: 0
    property string name: ""
    property string description: ""
    property int volume: 65536
    property bool muted: false
    property int state: 0
    property bool virtualDevice: false
    property string formFactor: "speaker"
}
