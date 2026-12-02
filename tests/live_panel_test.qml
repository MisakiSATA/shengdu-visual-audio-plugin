import QtQuick
import org.kde.plasma.private.volume 0.1
import "../plugin/com.misakisata.soundroute/contents/ui" as SoundRoute

Item {
    id: harness
    width: 940
    height: 620

    property int inputCount: liveInputs.count
    property int sinkCount: liveSinks.count
    property var panelItem: panel
    property string savedRoutes: fakeConfig.routeTargets
    property var fakeConfigItem: fakeConfig

    SinkInputModel { id: liveInputs }
    SinkModel { id: liveSinks }

    QtObject {
        id: fakeConfig
        property string routeTargets: "{}"
    }

    SoundRoute.RoutePanel {
        id: panel
        anchors.fill: parent
        sourceModel: liveInputs
        sinkModel: liveSinks
        appletConfig: fakeConfig
    }
}
