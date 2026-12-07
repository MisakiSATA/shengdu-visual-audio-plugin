"""Silent, offscreen preview renderer for the SoundRoute Plasma applet.

This is a development tool only. It loads the panel through QQuickView on the
offscreen QPA platform, using read-only KDE volume models plus mock playback
sources. No window appears and no audio state is changed.

A KLocalizedQmlContext (the same mechanism Plasma uses to expose the global
i18nd() function) is installed on the engine before the panel is loaded, so
the preview also exercises the real .mo catalogs instead of a stub.
"""
import os
import sys
from pathlib import Path

from PyQt6.QtCore import QTimer, QUrl, Qt, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlComponent
from PyQt6.QtQuick import QQuickView

DOMAIN = "plasma_applet_com.misakisata.soundroute"

qml = os.environ.get(
    "SOUNDROUTE_PREVIEW_QML",
    str(Path(__file__).resolve().parent / "preview.qml"),
)
out = os.environ.get(
    "SOUNDROUTE_PREVIEW_OUT",
    str(Path(__file__).resolve().parent / "preview-capture.png"),
)

_diagnostics = []
_i18n_context = None


def message_handler(mode, context, message):
    if "Error" in message or "error" in message or "Invalid" in message:
        _diagnostics.append(message)


qInstallMessageHandler(message_handler)

app = QGuiApplication(sys.argv)
view = QQuickView()


def install_i18n_context(target_view):
    """Expose the global i18nd() exactly like plasmashell does.

    KI18nContext is the creatable QML form of KLocalizedQmlContext; setting it
    as the root context object makes its invokable methods available as global
    functions to every component loaded by this engine.
    """
    component = QQmlComponent(target_view.engine())
    component.setData(
        ('import org.kde.ki18n\n'
         f'KI18nContext {{ translationDomain: "{DOMAIN}" }}').encode(),
        QUrl(),
    )
    context = component.create()
    if context is None:
        for error in component.errors():
            print(error.toString(), file=sys.stderr)
        raise RuntimeError("could not create KI18nContext")
    target_view.rootContext().setContextObject(context)
    return context


_i18n_context = install_i18n_context(view)

view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
view.resize(940, 620)
view.setColor(Qt.GlobalColor.transparent)
view.setSource(QUrl.fromLocalFile(qml))
if view.status() == QQuickView.Status.Error:
    for error in view.errors():
        print(error.toString(), file=sys.stderr)
    sys.exit(1)

view.show()


def capture():
    image = view.grabWindow()
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(str(path))
    for line in _diagnostics:
        print("QML:", line, file=sys.stderr)
    print(f"{image.width()}x{image.height()} -> {path}")
    app.quit()


# Give the asynchronous PulseAudio/PipeWire models time to populate.
QTimer.singleShot(2200, capture)
app.exec()
