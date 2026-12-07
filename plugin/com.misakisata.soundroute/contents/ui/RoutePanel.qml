import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.private.volume 0.1
import "audio.js" as Audio

Item {
    id: root

    property var sourceModel: null
    property var sinkModel: null
    property var appletConfig: null
    property bool animationsEnabled: true
    property bool groupRefreshPending: false
    property bool groupFullRefreshPending: false
    property bool groupValueRefreshPending: false
    property bool edgeRepaintPending: false

    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    Kirigami.Theme.inherit: false

    implicitWidth: 940
    implicitHeight: 620
    focus: true
    activeFocusOnTab: true

    readonly property var server: Server
    readonly property int sourceCount: _sourceGroupCount
    readonly property int sinkCount: sinkModel ? sinkModel.count : 0
    readonly property bool pipewire: Server.isPipeWire
    readonly property int activeCount: _activeCount
    readonly property bool undoAvailable: undoStack.length > 0
    readonly property var themePalette: palette
    readonly property real cardWidth: Math.max(236, Math.min(292, (graph.width - 84) / 2))
    readonly property real cardHeight: 86
    readonly property real cardGap: 12
    readonly property real listTop: 58
    readonly property real listHeight: Math.max(180, graph.height - listTop - 40)
    readonly property real sourceContentHeight: Math.max(0, sourceCount * (cardHeight + cardGap) - cardGap)
    readonly property real sinkContentHeight: Math.max(0, sinkCount * (cardHeight + cardGap) - cardGap)
    readonly property real sourceMaxScroll: Math.max(0, sourceContentHeight - listHeight)
    readonly property real sinkMaxScroll: Math.max(0, sinkContentHeight - listHeight)

    property var selectedStream: null
    property string selectedGroupKey: ""
    property var undoStack: []
    property int keyboardSinkIndex: -1
    property string selectedTitle: ""
    property int dataRevision: 0
    property int groupRevision: 0
    property int _sourceGroupCount: 0
    property int _activeCount: 0
    property real sourceScroll: 0
    property real sinkScroll: 0
    property bool modelsSettled: false
    property var toastVisible: false
    property string toastText: ""
    property var groupTargets: ({})
    property var groupCache: ({})
    property var routeCounts: ({})

    // Streams that already had their application's saved target applied once.
    // Keeping object identity (not indexes) means a freed and reused stream
    // index is correctly treated as a brand new stream.
    property var routedStreams: []

    signal closeRequested()

    SRPalette { id: palette }
    SRStrings { id: strings }

    ListModel { id: sourceGroups }

    function groupFor(stream) {
        if (!stream) {
            return null;
        }
        var key = Audio.streamGroupKey(stream);
        return key ? root.groupCache[key] || null : null;
    }

    function groupSinkIndexesFor(stream) {
        var entry = groupFor(stream);
        return entry ? entry.sinkIndexes : [];
    }

    function loadRouteTargets() {
        if (!root.appletConfig) {
            return;
        }
        try {
            var parsed = JSON.parse(root.appletConfig.routeTargets || "{}");
            var saved = {};
            var droppedLegacy = false;
            if (parsed && typeof parsed === "object") {
                for (var key in parsed) {
                    // Older releases stored "display title|binary".  Those
                    // keys can never match the identity keys used now, so they
                    // are ignored (and dropped) instead of resurrecting a
                    // wrong route or crashing the panel.
                    if (key.indexOf("|") >= 0) {
                        droppedLegacy = true;
                        continue;
                    }
                    if (key.length > 0) {
                        saved[key] = parsed[key];
                    }
                }
            }
            root.groupTargets = saved;
            if (droppedLegacy) {
                root.saveRouteTargets();
            }
        } catch (error) {
            root.groupTargets = ({});
        }
    }

    function saveRouteTargets() {
        if (!root.appletConfig) {
            return;
        }
        try {
            root.appletConfig.routeTargets = JSON.stringify(root.groupTargets);
        } catch (error) {
            // Configuration is optional; routing still works without it.
        }
    }

    function sinkCardForTarget(target) {
        if (target === undefined || target === null) {
            return null;
        }
        var targetName = typeof target === "object" ? String(target.name || "") : "";
        var targetIndex = typeof target === "object" ? Number(target.index) : Number(target);
        for (var i = 0; i < sinkRepeater.count; ++i) {
            var item = sinkRepeater.itemAt(i);
            if (!item) {
                continue;
            }
            if (targetName.length > 0 && item.sink
                    && String(item.sink.name || "") === targetName) {
                return item;
            }
            if (isFinite(targetIndex) && Number(item.sinkIndex) === targetIndex) {
                return item;
            }
        }
        return null;
    }

    function scheduleGroupRefresh() {
        if (!root.animationsEnabled) {
            root.groupRefreshPending = true;
            return;
        }
        root.groupRefreshPending = false;
        root.groupFullRefreshPending = true;
        root.groupValueRefreshPending = false;
        groupRefreshTimer.restart();
    }

    function scheduleGroupValueRefresh() {
        if (!root.animationsEnabled) {
            root.groupRefreshPending = true;
            return;
        }
        root.groupValueRefreshPending = true;
        if (!groupRefreshTimer.running) {
            groupRefreshTimer.start();
        }
    }

    function refreshSourceGroups() {
        if (!root.animationsEnabled) {
            root.groupRefreshPending = true;
            return;
        }
        var keys = [];
        var groups = ({});
        for (var i = 0; i < sourceCollector.count; ++i) {
            var collectorObject = sourceCollector.objectAt(i);
            if (!collectorObject || !collectorObject.stream) {
                continue;
            }
            var stream = collectorObject.stream;
            var key = Audio.streamGroupKey(stream);
            if (!key) {
                continue;
            }
            if (!groups[key]) {
                groups[key] = [];
                keys.push(key);
            }
            groups[key].push(stream);
        }

        // A saved target is a default for *new* streams of an application,
        // applied exactly once when the stream first appears.  It must never
        // be re-applied on every structural refresh: doing so would undo
        // routing changes the user made in pavucontrol or System Settings.
        var applied = [];
        for (var g = 0; g < keys.length; ++g) {
            var groupKey = keys[g];
            var members = groups[groupKey];
            for (var m = 0; m < members.length; ++m) {
                var member = members[m];
                if (root.routedStreams.indexOf(member) >= 0) {
                    applied.push(member);
                    continue;
                }
                if (root.groupTargets[groupKey] === undefined) {
                    applied.push(member);
                    continue;
                }
                var targetSink = root.sinkCardForTarget(root.groupTargets[groupKey]);
                if (!targetSink) {
                    // The saved device is absent right now.  The stream still
                    // counts as "already seen": retrying later could override
                    // a route the user changed in the meantime.
                    applied.push(member);
                    continue;
                }
                var target = Number(targetSink.sinkIndex);
                if (Number(member.deviceIndex) !== target) {
                    member.deviceIndex = target;
                }
                applied.push(member);
            }
        }
        root.routedStreams = applied;

        var cache = ({});
        var counts = ({});
        for (var c = 0; c < keys.length; ++c) {
            var cacheKey = keys[c];
            var cacheStreams = groups[cacheKey];
            var primary = cacheStreams[0];
            var entry = {
                key: cacheKey,
                streams: cacheStreams,
                primary: primary,
                primaryIndex: Number(primary.index),
                index: c,
                count: cacheStreams.length,
                sinkIndexes: [],
                active: false,
                muted: true,
                volume: 0,
                routeTitle: i18nd("plasma_applet_com.misakisata.soundroute", "Not routed"),
                title: strings.appTitle(primary),
                origin: strings.appOrigin(primary),
                iconName: Audio.appIconName(primary)
            };
            var totalVolume = 0;
            for (var cm = 0; cm < cacheStreams.length; ++cm) {
                var cachedStream = cacheStreams[cm];
                var sinkIndex = Number(cachedStream.deviceIndex);
                if (isFinite(sinkIndex)) {
                    counts[sinkIndex] = (counts[sinkIndex] || 0) + 1;
                    if (entry.sinkIndexes.indexOf(sinkIndex) < 0) {
                        entry.sinkIndexes.push(sinkIndex);
                    }
                }
                if (!cachedStream.corked) {
                    entry.active = true;
                }
                if (!cachedStream.muted) {
                    entry.muted = false;
                }
                totalVolume += Number(cachedStream.volume || 0);
            }
            entry.volume = Audio.volumeFraction(totalVolume / entry.count);
            var routeTitles = [];
            for (var ri = 0; ri < entry.sinkIndexes.length; ++ri) {
                var routeName = root.routeTitleFor(entry.sinkIndexes[ri]);
                if (routeName.length > 0) {
                    routeTitles.push(routeName);
                }
            }
            if (routeTitles.length === 1) {
                entry.routeTitle = routeTitles[0];
            } else if (routeTitles.length > 1) {
                entry.routeTitle = routeTitles[0] + " +" + (routeTitles.length - 1);
            }
            cache[cacheKey] = entry;
        }
        root.groupCache = cache;
        root.routeCounts = counts;

        // Update the small key model in place. Clearing it would destroy and
        // recreate every card whenever one stream appears or disappears.
        var commonRows = Math.min(sourceGroups.count, keys.length);
        for (var l = 0; l < commonRows; ++l) {
            if (sourceGroups.get(l).groupKey !== keys[l]) {
                sourceGroups.setProperty(l, "groupKey", keys[l]);
            }
        }
        while (sourceGroups.count > keys.length) {
            sourceGroups.remove(sourceGroups.count - 1);
        }
        for (var k = sourceGroups.count; k < keys.length; ++k) {
            sourceGroups.append({ "groupKey": keys[k] });
        }

        root._sourceGroupCount = keys.length;
        root.groupRevision++;
        root.scheduleEdges();
        root.scheduleRecompute();
        root.saveScroll();

        // Keep the selected application valid when its first stream disappears.
        if (root.selectedGroupKey !== "" && !cache[root.selectedGroupKey]) {
            root.clearSelection();
        } else if (root.selectedGroupKey !== "" && cache[root.selectedGroupKey]) {
            root.selectedStream = cache[root.selectedGroupKey].primary;
        }
    }

    function refreshGroupValues() {
        var cache = root.groupCache;
        var next = ({});
        var changed = false;
        for (var key in cache) {
            var entry = cache[key];
            if (!entry) {
                continue;
            }
            var active = false;
            var muted = true;
            var totalVolume = 0;
            for (var i = 0; i < entry.streams.length; ++i) {
                var stream = entry.streams[i];
                if (!stream.corked) {
                    active = true;
                }
                if (!stream.muted) {
                    muted = false;
                }
                totalVolume += Number(stream.volume || 0);
            }
            var volume = Audio.volumeFraction(totalVolume / Math.max(1, entry.count));
            if (entry.active !== active || entry.muted !== muted
                    || Math.abs(entry.volume - volume) > 0.0001) {
                var updated = {};
                for (var p in entry) {
                    updated[p] = entry[p];
                }
                updated.active = active;
                updated.muted = muted;
                updated.volume = volume;
                next[key] = updated;
                changed = true;
            } else {
                next[key] = entry;
            }
        }
        if (!changed) {
            return;
        }
        root.groupCache = next;
        root.groupRevision++;
        root.scheduleEdges();
        root.scheduleRecompute();
    }

    function selectSource(stream) {
        if (!stream) {
            return;
        }
        var key = Audio.streamGroupKey(stream);
        if (root.selectedGroupKey === key) {
            root.clearSelection();
            return;
        }
        root.selectedGroupKey = key;
        root.selectedStream = stream;
        root.selectedTitle = strings.appTitle(stream);
        root.keyboardSinkIndex = root.sinkRepeaterIndexForDevice(Number(stream.deviceIndex));
        root.toastVisible = false;
        root.scheduleEdges();
    }

    function clearSelection() {
        if (root.selectedGroupKey !== "" || root.selectedStream !== null) {
            root.selectedGroupKey = "";
            root.selectedStream = null;
            root.selectedTitle = "";
            root.keyboardSinkIndex = -1;
            root.scheduleEdges();
        }
    }

    function setGroupVolume(key, value) {
        var entry = root.groupCache[key];
        if (!entry) {
            return;
        }
        for (var i = 0; i < entry.streams.length; ++i) {
            entry.streams[i].volume = Audio.clampVolume(value * 65536);
        }
        root.scheduleGroupValueRefresh();
    }

    function toggleGroupMute(key) {
        var entry = root.groupCache[key];
        if (!entry) {
            return;
        }
        var nextMuted = !entry.muted;
        for (var i = 0; i < entry.streams.length; ++i) {
            entry.streams[i].muted = nextMuted;
        }
        root.scheduleGroupValueRefresh();
    }

    function sinkRepeaterIndexForDevice(deviceIndex) {
        for (var i = 0; i < sinkRepeater.count; ++i) {
            var item = sinkRepeater.itemAt(i);
            if (item && Number(item.sinkIndex) === Number(deviceIndex)) {
                return i;
            }
        }
        // No such output (unplugged, or a stream on a hidden device).  There is
        // deliberately no fallback to index 0: Enter must never route audio to
        // the first card by accident.
        return -1;
    }

    function markStreamRouted(stream) {
        if (!stream || root.routedStreams.indexOf(stream) >= 0) {
            return;
        }
        var next = root.routedStreams.slice();
        next.push(stream);
        root.routedStreams = next;
    }

    function pushUndo(snapshot) {
        var stack = root.undoStack.slice();
        stack.push(snapshot);
        while (stack.length > 5) {
            stack.shift();
        }
        root.undoStack = stack;
    }

    function undoLastRoute() {
        if (root.undoStack.length === 0) {
            return;
        }
        var stack = root.undoStack.slice();
        var snapshot = stack.pop();
        root.undoStack = stack;
        for (var i = 0; i < snapshot.entries.length; ++i) {
            var entry = snapshot.entries[i];
            try {
                if (entry.stream) {
                    entry.stream.deviceIndex = entry.deviceIndex;
                }
            } catch (error) {
                // The stream may have ended since the route was made.
            }
        }
        if (snapshot.previousTarget === undefined) {
            delete root.groupTargets[snapshot.groupKey];
        } else {
            root.groupTargets[snapshot.groupKey] = snapshot.previousTarget;
        }
        root.saveRouteTargets();
        root.dataRevision++;
        root.showToast(i18nd("plasma_applet_com.misakisata.soundroute",
                             "Undid the route for “%1”", snapshot.title));
        root.scheduleGroupRefresh();
        root.scheduleEdges();
    }

    function selectedSourceIndex() {
        for (var i = 0; i < sourceRepeater.count; ++i) {
            var item = sourceRepeater.itemAt(i);
            if (item && item.groupData && item.groupData.key === root.selectedGroupKey) {
                return i;
            }
        }
        return -1;
    }

    function selectSourceIndex(index) {
        if (index < 0 || index >= sourceRepeater.count) {
            return;
        }
        var item = sourceRepeater.itemAt(index);
        if (item && item.groupData) {
            root.selectSource(item.groupData.primary);
        }
    }

    function moveSourceSelection(delta) {
        if (sourceRepeater.count === 0) {
            return;
        }
        var current = root.selectedSourceIndex();
        if (current < 0) {
            current = delta > 0 ? -1 : 0;
        }
        var next = Math.max(0, Math.min(sourceRepeater.count - 1, current + delta));
        root.selectSourceIndex(next);
    }

    function moveKeyboardSink(delta) {
        if (root.selectedGroupKey === "" || sinkRepeater.count === 0) {
            return;
        }
        var current = root.keyboardSinkIndex;
        if (current < 0) {
            current = delta > 0 ? -1 : sinkRepeater.count;
        }
        var next = Math.max(0, Math.min(sinkRepeater.count - 1, current + delta));
        root.keyboardSinkIndex = next;
        root.scheduleEdges();
    }

    function routeToKeyboardSink() {
        if (root.selectedGroupKey === "") {
            root.showToast(i18nd("plasma_applet_com.misakisata.soundroute", "Select an app module first"));
            return;
        }
        if (root.keyboardSinkIndex < 0 || root.keyboardSinkIndex >= sinkRepeater.count) {
            root.showToast(i18nd("plasma_applet_com.misakisata.soundroute", "Pick an output with ←/→ first"));
            return;
        }
        var item = sinkRepeater.itemAt(root.keyboardSinkIndex);
        if (item) {
            root.routeSelectedTo(item.sink);
        }
    }

    function routeToSinkIndex(index) {
        if (root.selectedGroupKey === "") {
            root.showToast(i18nd("plasma_applet_com.misakisata.soundroute", "Select an app module first"));
            return;
        }
        if (index < 0 || index >= sinkRepeater.count) {
            return;
        }
        var item = sinkRepeater.itemAt(index);
        if (item) {
            root.routeSelectedTo(item.sink);
        }
    }

    function toggleSelectedMute() {
        var entry = root.groupCache[root.selectedGroupKey];
        if (!entry) {
            return;
        }
        var nextMuted = !entry.muted;
        for (var i = 0; i < entry.streams.length; ++i) {
            entry.streams[i].muted = nextMuted;
        }
        root.scheduleGroupValueRefresh();
    }

    function routeSelectedTo(sinkObject) {
        if (!root.selectedStream || root.selectedGroupKey === "") {
            root.showToast(i18nd("plasma_applet_com.misakisata.soundroute",
                                 "Select an app on the left, then an output"));
            return;
        }
        if (!sinkObject) {
            return;
        }
        var targetIndex = Number(sinkObject.index);
        var targetTitle = strings.sinkTitle(sinkObject);
        var entry = root.groupCache[root.selectedGroupKey];
        if (!entry || entry.streams.length === 0) {
            root.clearSelection();
            return;
        }
        var members = entry.streams;
        var snapshot = {
            groupKey: root.selectedGroupKey,
            title: root.selectedTitle,
            previousTarget: root.groupTargets[root.selectedGroupKey],
            entries: []
        };
        for (var si = 0; si < members.length; ++si) {
            snapshot.entries.push({
                stream: members[si],
                deviceIndex: Number(members[si].deviceIndex)
            });
        }
        for (var j = 0; j < members.length; ++j) {
            members[j].deviceIndex = targetIndex;
            root.markStreamRouted(members[j]);
        }
        root.groupTargets[root.selectedGroupKey] = {
            index: targetIndex,
            name: String(sinkObject.name || "")
        };
        root.pushUndo(snapshot);
        root.saveRouteTargets();
        var sourceTitle = root.selectedTitle;
        var streamCount = members.length;
        root.clearSelection();
        root.dataRevision++;
        root.showToast(streamCount > 1
                       ? i18nd("plasma_applet_com.misakisata.soundroute",
                               "Routed “%1” (%2 streams) to %3",
                               sourceTitle, streamCount, targetTitle)
                       : i18nd("plasma_applet_com.misakisata.soundroute",
                               "Routed “%1” to %2",
                               sourceTitle, targetTitle));
        root.scheduleGroupRefresh();
        root.scheduleEdges();
    }

    function showToast(message) {
        toastText = message;
        toastVisible = true;
        toastTimer.restart();
    }

    function scheduleEdges() {
        // Coalesce scroll, hover and model updates into at most one paint per
        // frame instead of repainting the full-width canvas for every event.
        if (edgeRepaintTimer.running) {
            root.edgeRepaintPending = true;
            return;
        }
        root.edgeRepaintPending = false;
        edgeRepaintTimer.start();
    }

    function scheduleRecompute() {
        if (root.animationsEnabled) {
            activeTimer.restart();
        }
    }

    function recomputeActive() {
        var count = 0;
        for (var i = 0; i < sourceRepeater.count; ++i) {
            var item = sourceRepeater.itemAt(i);
            if (item && item.visible && item.active) {
                count++;
            }
        }
        root._activeCount = count;
    }

    function sourceCardY(index) {
        if ((sourceCount * cardHeight + Math.max(0, sourceCount - 1) * cardGap) <= listHeight) {
            return (listHeight - sourceContentHeight) / 2 + index * (cardHeight + cardGap);
        }
        return -Math.min(sourceScroll, sourceMaxScroll) + index * (cardHeight + cardGap);
    }

    function sinkCardY(index) {
        if ((sinkCount * cardHeight + Math.max(0, sinkCount - 1) * cardGap) <= listHeight) {
            return (listHeight - sinkContentHeight) / 2 + index * (cardHeight + cardGap);
        }
        return -Math.min(sinkScroll, sinkMaxScroll) + index * (cardHeight + cardGap);
    }

    function routeTitleFor(deviceIndex) {
        for (var i = 0; i < sinkRepeater.count; ++i) {
            var item = sinkRepeater.itemAt(i);
            if (item && Number(item.sinkIndex) === Number(deviceIndex)) {
                return item.title;
            }
        }
        return "";
    }

    function routeCountFor(sinkIndex) {
        return Number(root.routeCounts[Number(sinkIndex)] || 0);
    }

    function saveScroll() {
        sourceScroll = Math.max(0, Math.min(sourceScroll, sourceMaxScroll));
        sinkScroll = Math.max(0, Math.min(sinkScroll, sinkMaxScroll));
        root.scheduleEdges();
    }

    function colorWithAlpha(color, alpha) {
        return "rgba(" + Math.round(color.r * 255) + ","
                       + Math.round(color.g * 255) + ","
                       + Math.round(color.b * 255) + "," + alpha + ")";
    }

    Connections {
        target: root.sourceModel || null
        ignoreUnknownSignals: true
        function onCountChanged() {
            root.dataRevision++;
            root.saveScroll();
            root.scheduleGroupRefresh();
            root.scheduleRecompute();
            root.scheduleEdges();
        }
    }

    Connections {
        target: root.sinkModel || null
        ignoreUnknownSignals: true
        function onCountChanged() {
            root.dataRevision++;
            root.saveScroll();
            root.scheduleGroupRefresh();
            root.scheduleEdges();
        }
    }

    Component.onCompleted: {
        root.loadRouteTargets();
        root.scheduleGroupRefresh();
        root.scheduleEdges();
        root.scheduleRecompute();
        Qt.callLater(function() { root.forceActiveFocus(); });
    }

    onWidthChanged: root.scheduleEdges()
    onHeightChanged: root.scheduleEdges()

    Shortcut {
        sequence: "Escape"
        context: Qt.WindowShortcut
        enabled: root.selectedGroupKey !== ""
        onActivated: root.clearSelection()
    }

    Shortcut {
        sequence: "Ctrl+Z"
        context: Qt.WindowShortcut
        enabled: root.undoAvailable
        onActivated: root.undoLastRoute()
    }

    Keys.onPressed: function(event) {
        var handled = true;
        var shiftedNumber = -1;
        if (event.key >= Qt.Key_1 && event.key <= Qt.Key_9) {
            shiftedNumber = event.key - Qt.Key_1;
        } else if (event.key === Qt.Key_Exclam) {
            shiftedNumber = 0;
        } else if (event.key === Qt.Key_At) {
            shiftedNumber = 1;
        } else if (event.key === Qt.Key_NumberSign) {
            shiftedNumber = 2;
        } else if (event.key === Qt.Key_Dollar) {
            shiftedNumber = 3;
        } else if (event.key === Qt.Key_Percent) {
            shiftedNumber = 4;
        } else if (event.key === Qt.Key_AsciiCircum) {
            shiftedNumber = 5;
        } else if (event.key === Qt.Key_Ampersand) {
            shiftedNumber = 6;
        } else if (event.key === Qt.Key_Asterisk) {
            shiftedNumber = 7;
        } else if (event.key === Qt.Key_ParenLeft) {
            shiftedNumber = 8;
        }

        if (shiftedNumber >= 0) {
            if (event.modifiers & (Qt.ShiftModifier | Qt.ControlModifier)) {
                root.routeToSinkIndex(shiftedNumber);
            } else {
                root.selectSourceIndex(shiftedNumber);
            }
        } else if (event.key === Qt.Key_Down) {
            root.moveSourceSelection(1);
        } else if (event.key === Qt.Key_Up) {
            root.moveSourceSelection(-1);
        } else if (event.key === Qt.Key_Right) {
            root.moveKeyboardSink(1);
        } else if (event.key === Qt.Key_Left) {
            root.moveKeyboardSink(-1);
        } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
            root.routeToKeyboardSink();
        } else if (event.key === Qt.Key_M
                   && (event.modifiers & (Qt.ControlModifier
                                         | Qt.AltModifier
                                         | Qt.MetaModifier)) === 0) {
            root.toggleSelectedMute();
        } else {
            handled = false;
        }
        event.accepted = handled;
    }

    Timer {
        id: edgeRepaintTimer
        interval: 16
        repeat: false
        onTriggered: {
            if (root.animationsEnabled) {
                edgeCanvas.requestPaint();
            }
            if (root.edgeRepaintPending) {
                root.edgeRepaintPending = false;
                edgeRepaintTimer.start();
            }
        }
    }

    onAnimationsEnabledChanged: {
        if (root.animationsEnabled) {
            root.groupRefreshPending = false;
            root.scheduleGroupRefresh();
            root.scheduleEdges();
            root.scheduleRecompute();
            Qt.callLater(function() { root.forceActiveFocus(); });
        }
    }

    Timer {
        id: activeTimer
        interval: 24
        repeat: false
        onTriggered: root.recomputeActive()
    }

    Timer {
        id: groupRefreshTimer
        interval: 32
        repeat: false
        onTriggered: {
            if (root.groupFullRefreshPending) {
                root.groupFullRefreshPending = false;
                root.groupValueRefreshPending = false;
                root.refreshSourceGroups();
            } else if (root.groupValueRefreshPending) {
                root.groupValueRefreshPending = false;
                root.refreshGroupValues();
            }
        }
    }

    Timer {
        id: settleTimer
        interval: 450
        running: true
        repeat: false
        onTriggered: root.modelsSettled = true
    }

    Timer {
        id: toastTimer
        interval: 2200
        repeat: false
        onTriggered: root.toastVisible = false
    }

    // ---------------------------------------------------------------- Header

    Item {
        id: header
        x: 22
        y: 16
        width: parent.width - 44
        height: 50

        Rectangle {
            id: brandMark
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            width: 34
            height: 34
            radius: 10
            color: palette.accent

            Row {
                anchors.centerIn: parent
                spacing: 3.4
                Repeater {
                    model: [11, 20, 14]
                    Rectangle {
                        width: 3
                        height: modelData
                        radius: 1.5
                        anchors.verticalCenter: parent.verticalCenter
                        color: palette.accentText
                    }
                }
            }
        }

        Text {
            id: brandName
            anchors.left: brandMark.right
            anchors.leftMargin: 12
            anchors.top: parent.top
            anchors.topMargin: 1
            text: i18nd("plasma_applet_com.misakisata.soundroute", "SoundRoute")
            color: palette.foreground
            font.pixelSize: 18
            font.weight: Font.DemiBold
        }

        Text {
            anchors.left: brandName.left
            anchors.top: brandName.bottom
            anchors.topMargin: 1
            text: i18nd("plasma_applet_com.misakisata.soundroute", "SOUNDROUTE / SYSTEM AUDIO")
            color: palette.dim
            font.pixelSize: 8
            font.family: "monospace"
            font.letterSpacing: 0.9
        }

        Rectangle {
            id: enginePill
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(132, engineLabel.implicitWidth + 30)
            height: 27
            radius: 13.5
            color: Qt.rgba(palette.foreground.r, palette.foreground.g, palette.foreground.b, 0.045)
            border.width: 1
            border.color: palette.border

            Rectangle {
                id: engineDot
                anchors.left: parent.left
                anchors.leftMargin: 12
                anchors.verticalCenter: parent.verticalCenter
                width: 6
                height: 6
                radius: 3
                color: root.sinkCount > 0 ? palette.green : palette.amber
            }

            Text {
                id: engineLabel
                anchors.left: engineDot.right
                anchors.leftMargin: 7
                anchors.verticalCenter: parent.verticalCenter
                text: root.sinkCount > 0
                      ? (root.pipewire
                         ? i18nd("plasma_applet_com.misakisata.soundroute", "PIPEWIRE · LIVE")
                         : i18nd("plasma_applet_com.misakisata.soundroute", "PULSEAUDIO · LIVE"))
                      : i18nd("plasma_applet_com.misakisata.soundroute", "WAITING FOR AUDIO")
                color: palette.muted
                font.pixelSize: 8
                font.family: "monospace"
                font.letterSpacing: 0.8
            }
        }
    }

    // ------------------------------------------------------------------ Hero

    Item {
        id: hero
        x: 22
        y: 78
        width: parent.width - 44
        height: 50

        Text {
            id: pageTitle
            anchors.left: parent.left
            anchors.bottom: parent.verticalCenter
            anchors.bottomMargin: -3
            text: i18nd("plasma_applet_com.misakisata.soundroute", "Audio Routes")
            color: palette.foreground
            font.pixelSize: 24
            font.weight: Font.DemiBold
        }

        Text {
            anchors.left: pageTitle.left
            anchors.top: parent.verticalCenter
            anchors.topMargin: 6
            text: i18nd("plasma_applet_com.misakisata.soundroute", "Every sound, to the right output.")
            color: palette.muted
            font.pixelSize: 10
        }

        Row {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            spacing: 24

            Column {
                spacing: -1
                Text {
                    text: ("0" + root.sourceCount).slice(-2)
                    color: root.activeCount > 0 ? palette.foreground : palette.muted
                    font.pixelSize: 20
                    font.weight: Font.DemiBold
                    horizontalAlignment: Text.AlignRight
                    width: 34
                }
                Text {
                    text: i18nd("plasma_applet_com.misakisata.soundroute", "Apps")
                    color: palette.dim
                    font.pixelSize: 8
                    horizontalAlignment: Text.AlignRight
                    width: 34
                }
            }

            Rectangle {
                width: 1
                height: 28
                anchors.verticalCenter: parent.verticalCenter
                color: palette.border
            }

            Column {
                spacing: -1
                Text {
                    text: ("0" + root.sinkCount).slice(-2)
                    color: palette.foreground
                    font.pixelSize: 20
                    font.weight: Font.DemiBold
                    horizontalAlignment: Text.AlignRight
                    width: 34
                }
                Text {
                    text: i18nd("plasma_applet_com.misakisata.soundroute", "Outputs")
                    color: palette.dim
                    font.pixelSize: 8
                    horizontalAlignment: Text.AlignRight
                    width: 34
                }
            }
        }
    }

    // ----------------------------------------------------------------- Graph

    Rectangle {
        id: graph
        x: 22
        y: 136
        width: parent.width - 44
        height: parent.height - y - 18
        radius: 20
        clip: false
        gradient: Gradient {
            GradientStop { position: 0.0; color: palette.panelTop }
            GradientStop { position: 1.0; color: palette.panel }
        }
        border.width: 1
        border.color: palette.border

        Canvas {
            id: backdrop
            anchors.fill: parent
            anchors.margins: 10
            renderTarget: Canvas.FramebufferObject

            onPaint: {
                var ctx = getContext("2d");
                ctx.clearRect(0, 0, width, height);

                var wash = ctx.createLinearGradient(0, 0, width, height);
                wash.addColorStop(0.0, colorWithAlpha(palette.accent, 0.048));
                wash.addColorStop(0.48, colorWithAlpha(palette.accent, 0.014));
                wash.addColorStop(1.0, colorWithAlpha(palette.accent, 0.0));
                ctx.fillStyle = wash;
                ctx.fillRect(0, 0, width, height);

                var dotColor = colorWithAlpha(palette.foreground, 0.045);
                ctx.fillStyle = dotColor;
                var step = 26;
                for (var y = 18; y < height; y += step) {
                    for (var x = 18; x < width; x += step) {
                        ctx.beginPath();
                        ctx.arc(x, y, 0.8, 0, Math.PI * 2);
                        ctx.fill();
                    }
                }
            }

            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            Component.onCompleted: requestPaint()
        }

        Connections {
            target: palette
            function onAccentChanged() { backdrop.requestPaint(); edgeCanvas.requestPaint(); }
            function onForegroundChanged() { backdrop.requestPaint(); edgeCanvas.requestPaint(); }
            function onDarkChanged() { backdrop.requestPaint(); edgeCanvas.requestPaint(); }
        }

        // Column headings
        Item {
            id: sourceHeading
            x: 22
            y: 18
            width: root.cardWidth
            height: 22

            Row {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                spacing: 7

                Item {
                    width: 10
                    height: 12
                    anchors.verticalCenter: parent.verticalCenter
                    Repeater {
                        model: [6, 11, 8]
                        Rectangle {
                            x: index * 3
                            width: 2
                            height: modelData
                            anchors.bottom: parent.bottom
                            radius: 1
                            color: palette.accent
                            opacity: 0.9 - index * 0.16
                        }
                    }
                }

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: i18nd("plasma_applet_com.misakisata.soundroute", "Apps")
                    color: palette.foreground
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                }

                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: countLabel.implicitWidth + 12
                    height: 17
                    radius: 8.5
                    color: Qt.rgba(palette.foreground.r, palette.foreground.g, palette.foreground.b, 0.045)
                    border.width: 1
                    border.color: palette.border

                    Text {
                        id: countLabel
                        anchors.centerIn: parent
                        text: root.sourceCount
                        color: palette.muted
                        font.pixelSize: 8
                        font.family: "monospace"
                    }
                }
            }
        }

        Item {
            id: sinkHeading
            x: graph.width - 22 - root.cardWidth
            y: 18
            width: root.cardWidth
            height: 22

            Row {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                spacing: 7

                Rectangle {
                    width: 8
                    height: 8
                    radius: 4
                    anchors.verticalCenter: parent.verticalCenter
                    color: "transparent"
                    border.width: 1.2
                    border.color: palette.muted
                    Rectangle {
                        anchors.centerIn: parent
                        width: 2.6
                        height: 2.6
                        radius: 1.3
                        color: palette.accent
                    }
                }

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: i18nd("plasma_applet_com.misakisata.soundroute", "Outputs")
                    color: palette.foreground
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                }

                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: sinkCountLabel.implicitWidth + 12
                    height: 17
                    radius: 8.5
                    color: Qt.rgba(palette.foreground.r, palette.foreground.g, palette.foreground.b, 0.045)
                    border.width: 1
                    border.color: palette.border

                    Text {
                        id: sinkCountLabel
                        anchors.centerIn: parent
                        text: root.sinkCount
                        color: palette.muted
                        font.pixelSize: 8
                        font.family: "monospace"
                    }
                }
            }
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 22
            spacing: 6

            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: 4
                height: 4
                radius: 2
                color: root.activeCount > 0 ? palette.green : palette.dim
            }

            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: i18nd("plasma_applet_com.misakisata.soundroute", "DIRECT ROUTES · LIVE")
                color: palette.dim
                font.pixelSize: 8
                font.family: "monospace"
                font.letterSpacing: 0.6
            }
        }

        // Clicking the empty canvas clears the current selection.
        MouseArea {
            id: graphClickArea
            anchors.fill: parent
            z: 1
            acceptedButtons: Qt.LeftButton
            onClicked: root.clearSelection()
        }

        // ---------------------------------------------------------------------------------------------------------------- Edges
        Canvas {
            id: edgeCanvas
            anchors.fill: parent
            z: 0
            renderTarget: Canvas.FramebufferObject

            onPaint: {
                var ctx = getContext("2d");
                ctx.clearRect(0, 0, width, height);
                if (!edgeCanvas.visible) {
                    return;
                }

                var hoverSinkIndex = -1;
                for (var h = 0; h < sinkRepeater.count; ++h) {
                    var hoverSink = sinkRepeater.itemAt(h);
                    if (hoverSink && hoverSink.hovered) {
                        hoverSinkIndex = Number(hoverSink.sinkIndex);
                        break;
                    }
                }

                for (var i = 0; i < sourceRepeater.count; ++i) {
                    var card = sourceRepeater.itemAt(i);
                    if (!card || !card.visible || !card.stream) {
                        continue;
                    }
                    var cy = card.y + card.height / 2;
                    if (cy < -4 || cy > sourceView.height + 4) {
                        continue;
                    }

                    var start = card.mapToItem(edgeCanvas, card.width, card.height / 2);
                    var sinkIndexes = root.groupSinkIndexesFor(card.stream);
                    var selected = root.selectedGroupKey === Audio.streamGroupKey(card.stream);

                    for (var s = 0; s < sinkIndexes.length; ++s) {
                        var sinkIndex = Number(sinkIndexes[s]);
                        var sinkCard = null;
                        for (var j = 0; j < sinkRepeater.count; ++j) {
                            var candidate = sinkRepeater.itemAt(j);
                            if (candidate && Number(candidate.sinkIndex) === sinkIndex) {
                                sinkCard = candidate;
                                break;
                            }
                        }
                        if (!sinkCard) {
                            continue;
                        }
                        var scy = sinkCard.y + sinkCard.height / 2;
                        if (scy < -4 || scy > sinkView.height + 4) {
                            continue;
                        }

                        var end = sinkCard.mapToItem(edgeCanvas, 0, sinkCard.height / 2);
                        var highlighted = selected || card.hovered
                                          || (hoverSinkIndex >= 0 && hoverSinkIndex === sinkIndex);
                        var active = card.active;
                        var alpha = highlighted ? 0.92 : (active ? 0.40 : 0.12);
                        var lineWidth = highlighted ? 1.6 : 1.0;

                        if (highlighted) {
                            edgeCanvas.strokeCurve(ctx, start, end,
                                                   colorWithAlpha(palette.accent, 0.085), 5.5);
                        }
                        edgeCanvas.strokeCurve(ctx, start, end,
                                               colorWithAlpha(highlighted ? palette.accent : palette.foreground,
                                                              alpha),
                                               lineWidth);
                        if (active) {
                            edgeCanvas.drawCurveDot(ctx, start, end, 0.55,
                                                    colorWithAlpha(palette.accent,
                                                                   highlighted ? 1.0 : 0.50),
                                                    highlighted ? 2.1 : 1.5);
                        }
                    }
                }
            }

            function strokeCurve(ctx, a, b, color, lineWidth) {
                var dx = Math.max(40, Math.abs(b.x - a.x));
                ctx.beginPath();
                ctx.moveTo(a.x, a.y);
                ctx.bezierCurveTo(a.x + dx * 0.46, a.y, b.x - dx * 0.40, b.y, b.x, b.y);
                ctx.strokeStyle = color;
                ctx.lineWidth = lineWidth;
                ctx.lineCap = "round";
                ctx.stroke();
            }

            function curvePoint(a, b, t) {
                var dx = Math.max(40, Math.abs(b.x - a.x));
                var c1x = a.x + dx * 0.46;
                var c1y = a.y;
                var c2x = b.x - dx * 0.40;
                var c2y = b.y;
                var mt = 1 - t;
                return {
                    x: mt * mt * mt * a.x + 3 * mt * mt * t * c1x + 3 * mt * t * t * c2x + t * t * t * b.x,
                    y: mt * mt * mt * a.y + 3 * mt * mt * t * c1y + 3 * mt * t * t * c2y + t * t * t * b.y
                };
            }

            function drawCurveDot(ctx, a, b, t, color, radius) {
                var p = edgeCanvas.curvePoint(a, b, t);
                ctx.beginPath();
                ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
                ctx.fillStyle = color;
                ctx.fill();
            }

            Connections {
                target: root
                function onSelectedStreamChanged() { root.scheduleEdges(); }
                function onSelectedGroupKeyChanged() { root.scheduleEdges(); }
                function onSourceScrollChanged() { root.scheduleEdges(); }
                function onSinkScrollChanged() { root.scheduleEdges(); }
                function onDataRevisionChanged() { root.scheduleEdges(); }
                function onGroupRevisionChanged() { root.scheduleEdges(); }
                function onWidthChanged() { edgeCanvas.requestPaint(); }
                function onHeightChanged() { edgeCanvas.requestPaint(); }
            }
        }

        // ---------------------------------------------------------------- Source column
        Item {
            id: sourceView
            x: 22
            y: root.listTop
            width: root.cardWidth
            height: root.listHeight
            clip: true
            z: 2

            Instantiator {
                id: sourceCollector
                model: root.sourceModel

                // Lightweight per-stream observer: no visual item is created for
                // streams that are merged into another application card.
                delegate: QtObject {
                    property var stream: model.PulseObject
                    property Connections streamSignals: Connections {
                        target: model.PulseObject
                                && model.PulseObject.objectName !== undefined
                                ? model.PulseObject : null
                        ignoreUnknownSignals: true
                        function onVolumeChanged() { root.scheduleGroupValueRefresh(); }
                        function onMutedChanged() { root.scheduleGroupValueRefresh(); }
                        function onCorkedChanged() { root.scheduleGroupValueRefresh(); }
                        function onDeviceIndexChanged() { root.scheduleGroupRefresh(); }
                    }
                }

                onObjectAdded: root.scheduleGroupRefresh()
                onObjectRemoved: root.scheduleGroupRefresh()
            }

            Repeater {
                id: sourceRepeater
                model: sourceGroups

                delegate: StreamCard {
                    id: sourceCard

                    readonly property var groupData: {
                        root.groupRevision;
                        return root.groupCache[model.groupKey] || null;
                    }

                    width: sourceView.width
                    height: root.cardHeight
                    visible: groupData !== null
                    y: groupData ? root.sourceCardY(groupData.index) : 0
                    srPalette: root.themePalette
                    stream: groupData ? groupData.primary : null
                    deviceIndex: groupData && groupData.primary
                                 ? Number(groupData.primary.deviceIndex) : 0
                    title: groupData ? groupData.title : ""
                    origin: groupData ? groupData.origin : ""
                    routeTitle: groupData ? groupData.routeTitle : ""
                    streamCount: groupData ? groupData.count : 1
                    iconName: groupData ? groupData.iconName : ""
                    volumeValue: groupData ? groupData.volume : 0
                    muted: groupData ? groupData.muted : false
                    active: groupData ? groupData.active : false
                    selected: root.selectedGroupKey === model.groupKey
                    animationsEnabled: root.animationsEnabled

                    onHoveredChanged: root.scheduleEdges()
                    onActiveChanged: root.scheduleRecompute()
                    onClicked: function() {
                        if (groupData) {
                            root.selectSource(groupData.primary);
                        }
                    }
                    onVolumeMoved: function(value) {
                        root.setGroupVolume(model.groupKey, value);
                    }
                    onMuteClicked: root.toggleGroupMute(model.groupKey)
                }
            }

            WheelHandler {
                acceptedDevices: PointerDevice.Mouse
                onWheel: function(event) {
                    if (root.sourceMaxScroll <= 0) {
                        return;
                    }
                    root.sourceScroll = Math.max(0, Math.min(root.sourceMaxScroll,
                        root.sourceScroll - event.angleDelta.y * 0.35));
                    root.scheduleEdges();
                    event.accepted = true;
                }
            }

            // Empty / initializing message
            Item {
                anchors.centerIn: parent
                width: parent.width
                height: 118
                visible: root.sourceCount === 0

                Rectangle {
                    anchors.fill: parent
                    radius: 14
                    color: Qt.rgba(palette.foreground.r, palette.foreground.g, palette.foreground.b, 0.025)
                    border.width: 1
                    border.color: palette.border
                }

                Kirigami.Icon {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 25
                    width: 26
                    height: 26
                    source: "audio-volume-medium-symbolic"
                    isMask: true
                    color: palette.dim
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 62
                    text: root.modelsSettled
                          ? i18nd("plasma_applet_com.misakisata.soundroute", "Nothing playing")
                          : i18nd("plasma_applet_com.misakisata.soundroute", "Syncing audio graph…")
                    color: palette.muted
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 83
                    width: parent.width - 28
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    text: i18nd("plasma_applet_com.misakisata.soundroute",
                                "Play any audio and its app appears here")
                    color: palette.dim
                    font.pixelSize: 9
                }
            }
        }

        // ---------------------------------------------------------------- Sink column
        Item {
            id: sinkView
            x: graph.width - 22 - root.cardWidth
            y: root.listTop
            width: root.cardWidth
            height: root.listHeight
            clip: true
            z: 2

            Repeater {
                id: sinkRepeater
                model: root.sinkModel

                delegate: SinkCard {
                    id: sinkCard

                    width: sinkView.width
                    height: root.cardHeight
                    y: root.sinkCardY(index)
                    srPalette: root.themePalette
                    sink: model.PulseObject
                    sinkIndex: model.Index
                    title: strings.sinkTitle(model.PulseObject)
                    detail: {
                        root.dataRevision;
                        return strings.sinkDetail(model.PulseObject,
                                                  root.routeCountFor(model.Index));
                    }
                    iconName: Audio.sinkIconName(model.PulseObject)
                    volumeValue: Audio.volumeFraction(model.Volume)
                    muted: model.Muted
                    isDefault: root.server.defaultSink !== null
                               && Number(root.server.defaultSink.index) === Number(model.Index)
                    targetMode: root.selectedStream !== null
                    currentTarget: root.selectedStream !== null
                                   && Number(root.selectedStream.deviceIndex) === Number(model.Index)
                    keyboardTarget: root.selectedGroupKey !== ""
                                    && root.keyboardSinkIndex === index

                    onHoveredChanged: root.scheduleEdges()
                    onClicked: root.routeSelectedTo(model.PulseObject)
                    onVolumeMoved: function(value) {
                        model.PulseObject.volume = Audio.clampVolume(value * 65536);
                    }
                    onMuteClicked: {
                        model.PulseObject.muted = !model.PulseObject.muted;
                    }
                    onDefaultClicked: {
                        model.PulseObject.default = true;
                        root.dataRevision++;
                        root.showToast(i18nd("plasma_applet_com.misakisata.soundroute",
                                             "Set “%1” as the default output",
                                             strings.sinkTitle(model.PulseObject)));
                        root.scheduleEdges();
                    }
                }
            }

            WheelHandler {
                acceptedDevices: PointerDevice.Mouse
                onWheel: function(event) {
                    if (root.sinkMaxScroll <= 0) {
                        return;
                    }
                    root.sinkScroll = Math.max(0, Math.min(root.sinkMaxScroll,
                        root.sinkScroll - event.angleDelta.y * 0.35));
                    root.scheduleEdges();
                    event.accepted = true;
                }
            }

            Item {
                anchors.centerIn: parent
                width: parent.width
                height: 118
                visible: root.sinkCount === 0

                Rectangle {
                    anchors.fill: parent
                    radius: 14
                    color: Qt.rgba(palette.foreground.r, palette.foreground.g, palette.foreground.b, 0.025)
                    border.width: 1
                    border.color: palette.border
                }

                Kirigami.Icon {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 25
                    width: 26
                    height: 26
                    source: "audio-card-symbolic"
                    isMask: true
                    color: palette.amber
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 62
                    text: root.modelsSettled
                          ? i18nd("plasma_applet_com.misakisata.soundroute", "No output devices")
                          : i18nd("plasma_applet_com.misakisata.soundroute", "Syncing audio graph…")
                    color: palette.muted
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 83
                    width: parent.width - 28
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    text: i18nd("plasma_applet_com.misakisata.soundroute",
                                "Connect an output device in System Settings")
                    color: palette.dim
                    font.pixelSize: 9
                }
            }
        }

        // Scrollbars.
        Rectangle {
            visible: root.sourceMaxScroll > 0
            x: sourceView.x + sourceView.width + 5
            y: sourceView.y + 2
            width: 2
            height: sourceView.height - 4
            radius: 1
            color: palette.faint

            Rectangle {
                width: 3
                height: Math.max(26, sourceView.height * sourceView.height / root.sourceContentHeight)
                x: -0.5
                radius: 1.5
                color: palette.muted
                y: (root.sourceMaxScroll <= 0 ? 0 : (sourceView.height - height) * (root.sourceScroll / root.sourceMaxScroll))
            }
        }

        Rectangle {
            visible: root.sinkMaxScroll > 0
            x: sinkView.x - 7
            y: sinkView.y + 2
            width: 2
            height: sinkView.height - 4
            radius: 1
            color: palette.faint

            Rectangle {
                width: 3
                height: Math.max(26, sinkView.height * sinkView.height / root.sinkContentHeight)
                x: -0.5
                radius: 1.5
                color: palette.muted
                y: (root.sinkMaxScroll <= 0 ? 0 : (sinkView.height - height) * (root.sinkScroll / root.sinkMaxScroll))
            }
        }

        // ---------------------------------------------------------------- Hint / toast
        Rectangle {
            id: toast
            visible: opacity > 0
            opacity: root.toastVisible ? 1.0 : 0.0
            anchors.horizontalCenter: parent.horizontalCenter
            y: parent.height - 82
            width: toastLabel.implicitWidth + (root.undoAvailable ? 88 : 34)
            height: 34
            radius: 17
            color: palette.raised
            border.width: 1
            border.color: palette.borderStrong
            z: 6

            Behavior on opacity {
                NumberAnimation { duration: 160; easing.type: Easing.OutCubic }
            }

            Row {
                anchors.centerIn: parent
                spacing: 7
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 15
                    height: 15
                    radius: 7.5
                    color: Qt.rgba(palette.green.r, palette.green.g, palette.green.b, 0.16)
                    Text {
                        anchors.centerIn: parent
                        text: "✓"
                        color: palette.green
                        font.pixelSize: 9
                        font.weight: Font.DemiBold
                    }
                }
                Text {
                    id: toastLabel
                    anchors.verticalCenter: parent.verticalCenter
                    text: root.toastText
                    color: palette.foreground
                    font.pixelSize: 10
                }

                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 1
                    height: 14
                    color: palette.borderStrong
                    visible: root.undoAvailable
                }

                Text {
                    id: undoLabel
                    anchors.verticalCenter: parent.verticalCenter
                    visible: root.undoAvailable
                    text: i18nd("plasma_applet_com.misakisata.soundroute", "Undo")
                    color: palette.accent
                    font.pixelSize: 10
                    font.weight: Font.DemiBold

                    MouseArea {
                        anchors.fill: parent
                        anchors.margins: -7
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.undoLastRoute()
                    }
                }
            }
        }

        Item {
            id: hintBar
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.leftMargin: 22
            anchors.rightMargin: 22
            anchors.bottomMargin: 11
            height: 24
            z: 4

            Text {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width - 120
                elide: Text.ElideRight
                text: root.selectedStream !== null
                      ? i18nd("plasma_applet_com.misakisata.soundroute",
                              "Selected “%1” · click an output on the right",
                              root.selectedTitle)
                      : i18nd("plasma_applet_com.misakisata.soundroute",
                              "Pick an app, then an output · all its streams move together")
                color: root.selectedStream !== null ? palette.accent : palette.dim
                font.pixelSize: 9
            }

            Row {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 5

                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 4
                    height: 4
                    radius: 2
                    color: root.sinkCount > 0 ? palette.green : palette.amber
                }

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: root.selectedStream !== null
                          ? i18nd("plasma_applet_com.misakisata.soundroute",
                                  "←→ pick output · Enter route")
                          : (root.undoAvailable
                             ? i18nd("plasma_applet_com.misakisata.soundroute", "Ctrl+Z undo")
                             : i18nd("plasma_applet_com.misakisata.soundroute", "Auto sync"))
                    color: palette.dim
                    font.pixelSize: 8
                    font.family: "monospace"
                }
            }
        }
    }

    // Allow the host to close the popup if desired.
    function requestClose() {
        root.closeRequested();
    }
}
