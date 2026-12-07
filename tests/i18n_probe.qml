import QtQuick

// Loaded with an installed KLocalizedQmlContext (see i18n_probe.py).  This is
// the same global i18nd() path used by the applet inside plasmashell.
Item {
    Component.onCompleted: {
        var domain = "plasma_applet_com.misakisata.soundroute";
        var kind = i18nd(domain, "Virtual link");
        console.log("RESULT|title=" + i18nd(domain, "Audio Routes"));
        console.log("RESULT|hint=" + i18nd(domain, "Select an app on the left, then an output"));
        console.log("RESULT|detail=" + i18nd(domain, "%1 · %2 streams", kind, 2));
        console.log("RESULT|builtin=" + i18nd(domain, "Built-in audio"));
        Qt.quit();
    }
}
