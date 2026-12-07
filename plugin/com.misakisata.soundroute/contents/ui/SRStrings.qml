import QtQuick
import "audio.js" as Audio

// Shared, translated presentation helpers.  audio.js stays free of sentences
// so it can remain a .pragma library; every user-visible string is built here
// where the Plasma i18nd() context is available.
QtObject {
    id: strings

    function appTitle(stream) {
        return Audio.streamTitle(stream)
               || i18nd("plasma_applet_com.misakisata.soundroute", "Application audio");
    }

    function appOrigin(stream) {
        return Audio.streamOrigin(stream)
               || i18nd("plasma_applet_com.misakisata.soundroute", "Application audio");
    }

    function sinkTitle(sink) {
        if (!sink) {
            return i18nd("plasma_applet_com.misakisata.soundroute", "No output");
        }
        if (Audio.sinkIsBuiltin(sink)) {
            return i18nd("plasma_applet_com.misakisata.soundroute", "Built-in audio");
        }
        return Audio.sinkDescription(sink)
               || i18nd("plasma_applet_com.misakisata.soundroute", "Output device");
    }

    function sinkDetail(sink, streamCount) {
        if (!sink) {
            return "";
        }
        var kind = sink.virtualDevice
                 ? i18nd("plasma_applet_com.misakisata.soundroute", "Virtual link")
                 : i18nd("plasma_applet_com.misakisata.soundroute", "Audio device");
        if (streamCount !== undefined && streamCount > 0) {
            if (streamCount === 1) {
                return i18nd("plasma_applet_com.misakisata.soundroute", "%1 · 1 stream", kind);
            }
            return i18nd("plasma_applet_com.misakisata.soundroute", "%1 · %2 streams",
                         kind, streamCount);
        }
        var state = sink.state === 1
                  ? i18nd("plasma_applet_com.misakisata.soundroute", "Running")
                  : (sink.state === 2
                     ? i18nd("plasma_applet_com.misakisata.soundroute", "Ready")
                     : i18nd("plasma_applet_com.misakisata.soundroute", "Idle"));
        return i18nd("plasma_applet_com.misakisata.soundroute", "%1 · %2", kind, state);
    }
}
