import QtQuick

// Minimal stand-in for a Plasma PulseObject sink input.  Real streams emit
// property-change signals, which the panel observes through Connections.
QtObject {
    property int index: 0
    property int deviceIndex: 0
    property int volume: 65536
    property bool muted: false
    property bool corked: false
    property var properties: ({})
}
