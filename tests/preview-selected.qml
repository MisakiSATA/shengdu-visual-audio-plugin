import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.volume 0.1

Item {
    id: preview
    width: 940
    height: 620

    Rectangle {
        anchors.fill: parent
        radius: 18
        color: Kirigami.Theme.backgroundColor
    }

    ListModel {
        id: previewSinks
        Component.onCompleted: {
            append({
                "PulseObject": {
                    "description": "Built-in Audio Analog Stereo",
                    "name": "alsa_output.pci-0000_00_1f.3.analog-stereo",
                    "index": 55, "volume": 65536, "muted": true,
                    "state": 0, "virtualDevice": false, "formFactor": "internal"
                },
                "Index": 55, "Volume": 65536, "Muted": true
            });
            append({
                "PulseObject": {
                    "description": "Easy Effects",
                    "name": "easyeffects_sink",
                    "index": 72, "volume": 65536, "muted": false,
                    "state": 1, "virtualDevice": true, "formFactor": "speaker"
                },
                "Index": 72, "Volume": 65536, "Muted": false
            });
            append({
                "PulseObject": {
                    "description": "JM6PRO",
                    "name": "alsa_output.usb-JCALLY_Acoustics_JM6PRO",
                    "index": 17456, "volume": 32768, "muted": false,
                    "state": 2, "virtualDevice": false, "formFactor": "headset"
                },
                "Index": 17456, "Volume": 32768, "Muted": false
            });
        }
    }

    ListModel {
        id: previewSources
        Component.onCompleted: {
            append({
                "PulseObject": {
                    "properties": {
                        "application.name": "Chromium",
                        "application.process.binary": "yesplaymusic",
                        "application.icon_name": "chromium-browser",
                        "media.name": "Playback"
                    },
                    "deviceIndex": 72,
                    "volume": 49152,
                    "muted": false,
                    "corked": false,
                    "index": 101
                },
                "Index": 101,
                "DeviceIndex": 72,
                "Volume": 49152,
                "Muted": false,
                "Corked": false
            });
            append({
                "PulseObject": {
                    "properties": {
                        "application.name": "Chromium",
                        "application.process.binary": "yesplaymusic",
                        "application.icon_name": "chromium-browser",
                        "media.name": "Playback"
                    },
                    "deviceIndex": 72,
                    "volume": 49152,
                    "muted": false,
                    "corked": false,
                    "index": 104
                },
                "Index": 104,
                "DeviceIndex": 72,
                "Volume": 49152,
                "Muted": false,
                "Corked": false
            });
            append({
                "PulseObject": {
                    "properties": {
                        "application.name": "Telegram",
                        "application.process.binary": "Telegram",
                        "application.icon_name": "telegram",
                        "media.name": "Voice message"
                    },
                    "deviceIndex": 17456,
                    "volume": 65536,
                    "muted": false,
                    "corked": false,
                    "index": 102
                },
                "Index": 102,
                "DeviceIndex": 17456,
                "Volume": 65536,
                "Muted": false,
                "Corked": false
            });
            append({
                "PulseObject": {
                    "properties": {
                        "application.name": "mpv",
                        "application.process.binary": "mpv",
                        "application.icon_name": "mpv",
                        "media.name": "Video"
                    },
                    "deviceIndex": 55,
                    "volume": 32768,
                    "muted": true,
                    "corked": false,
                    "index": 103
                },
                "Index": 103,
                "DeviceIndex": 55,
                "Volume": 32768,
                "Muted": true,
                "Corked": false
            });
        }
    }

    Loader {
        id: loader
        anchors.fill: parent
        source: Qt.resolvedUrl("../plugin/com.misakisata.soundroute/contents/ui/RoutePanel.qml")
        onLoaded: {
            item.sourceModel = previewSources;
            item.sinkModel = previewSinks;
            item.width = loader.width;
            item.height = loader.height;
        }
    }

    Timer {
        interval: 500
        repeat: false
        running: true
        onTriggered: {
            if (loader.item) {
                loader.item.selectSource(previewSources.get(0).PulseObject);
            }
        }
    }
}
