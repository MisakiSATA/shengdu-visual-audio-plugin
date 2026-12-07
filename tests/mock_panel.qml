import QtQuick
import "../plugin/com.misakisata.soundroute/contents/ui" as SoundRoute

// Offline model-only harness: no PipeWire, no PulseAudio, no audio device.
// It exercises the panel's saved-target and identity logic with mutable mock
// objects, which lets the tests change deviceIndex exactly like pavucontrol.
Item {
    id: harness
    width: 940
    height: 620

    property var panelItem: panel
    property var fakeConfigItem: fakeConfig
    property string savedRoutes: fakeConfig.routeTargets

    property var streamA: streamA
    property var streamA2: streamA2
    property var streamA3: streamA3
    property var streamB: streamB
    property var streamC: streamC
    property var streamD: streamD
    property var streamE: streamE
    property var streamF: streamF
    property var streamUnknown: streamUnknown

    property var sinkA: sinkA
    property var sinkB: sinkB
    property var sinkC: sinkC

    function addStream(stream) {
        sourceModel.append({
            "PulseObject": stream,
            "Index": stream.index,
            "DeviceIndex": stream.deviceIndex,
            "Volume": stream.volume,
            "Muted": stream.muted,
            "Corked": stream.corked
        });
    }

    function removeStream(stream) {
        for (var i = 0; i < sourceModel.count; ++i) {
            if (sourceModel.get(i).PulseObject === stream) {
                sourceModel.remove(i);
                return true;
            }
        }
        return false;
    }

    function addSink(sink) {
        sinkModel.append({
            "PulseObject": sink,
            "Index": sink.index,
            "Volume": sink.volume,
            "Muted": sink.muted
        });
    }

    function setRouteTargets(json) {
        fakeConfig.routeTargets = json;
        panel.loadRouteTargets();
        panel.scheduleGroupRefresh();
    }

    ListModel { id: sourceModel }
    ListModel { id: sinkModel }

    QtObject {
        id: fakeConfig
        property string routeTargets: "{}"
    }

    SoundRoute.RoutePanel {
        id: panel
        anchors.fill: parent
        sourceModel: sourceModel
        sinkModel: sinkModel
        appletConfig: fakeConfig
    }

    MockStream {
        id: streamA
        index: 101
        deviceIndex: 72
        volume: 49152
        properties: ({
            "application.name": "Chromium",
            "application.process.binary": "yesplaymusic",
            "media.name": "Playback"
        })
    }
    MockStream {
        id: streamA2
        index: 102
        deviceIndex: 72
        properties: ({
            "application.name": "Chromium",
            "application.process.binary": "yesplaymusic",
            "media.name": "Playback"
        })
    }
    MockStream {
        id: streamA3
        index: 103
        deviceIndex: 72
        properties: ({
            "application.name": "Chromium",
            "application.process.binary": "yesplaymusic",
            "media.name": "Playback"
        })
    }
    MockStream {
        id: streamB
        index: 104
        deviceIndex: 72
        properties: ({
            "application.name": "Chromium",
            "application.process.binary": "mpv",
            "media.name": "Video"
        })
    }
    MockStream {
        id: streamC
        index: 105
        deviceIndex: 72
        properties: ({
            "application.name": "Chromium",
            "application.process.binary": "yesplaymusic.bin",
            "media.name": "Playback"
        })
    }
    MockStream {
        id: streamD
        index: 106
        deviceIndex: 55
        properties: ({
            "application.name": "My Player",
            "application.process.binary": "mpv",
            "media.name": "Other video"
        })
    }
    MockStream {
        id: streamE
        index: 107
        deviceIndex: 55
    }
    MockStream {
        id: streamF
        index: 108
        deviceIndex: 55
        properties: ({
            "application.name": "VLC",
            "application.process.binary": "vlc",
            "media.name": "Film"
        })
    }
    MockStream {
        id: streamUnknown
        index: 109
        deviceIndex: 9999
        properties: ({
            "application.name": "Unknown App",
            "application.process.binary": "unknownapp",
            "media.name": "Mystery"
        })
    }

    MockSink {
        id: sinkA
        index: 72
        name: "mock_sink_a"
        description: "Mock Sink A Analog Stereo"
        volume: 65536
        state: 1
    }
    MockSink {
        id: sinkB
        index: 17456
        name: "mock_sink_b"
        description: "Mock Sink B"
        volume: 32768
        state: 2
    }
    MockSink {
        id: sinkC
        index: 55
        name: "mock_sink_c"
        description: "Built-in Audio Analog Stereo"
        volume: 65536
        state: 0
        formFactor: "internal"
    }

    Component.onCompleted: {
        addSink(sinkA);
        addSink(sinkB);
        addSink(sinkC);
    }
}
