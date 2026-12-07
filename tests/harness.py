"""Shared offscreen harness for the SoundRoute regression scripts.

Everything here is deliberately dependency-free besides PyQt6: the scripts
run with the offscreen QPA platform, never show a window, and never touch the
default audio device.

Audio helpers create temporary null sinks and play silence into them only.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

ROOT = Path(__file__).resolve().parent
PLUGIN_UI = (ROOT.parent / "plugin" / "com.misakisata.soundroute" / "contents" / "ui")
DOMAIN = "plasma_applet_com.misakisata.soundroute"

SKIP_EXIT = 77
QML_ERROR_EXIT = 90

from PyQt6.QtCore import QEventLoop, QPoint, QPointF, QTimer, QUrl, Qt, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlComponent
from PyQt6.QtQuick import QQuickItem, QQuickView
from PyQt6.QtTest import QTest  # noqa: F401  (scripts use it via harness too)

_APP = None
_qml_errors = []
_i18n_refs = []

_ERROR_TOKENS = (
    "ReferenceError",
    "TypeError",
    "SyntaxError",
    "is not defined",
    "Cannot assign",
    "Unable to assign",
    "Invalid property",
    "Cannot read property",
    "Unable to read",
    "Error: ",
)


def _message_handler(mode, context, message):
    if any(token in message for token in _ERROR_TOKENS):
        _qml_errors.append(message)
        print("QML:", message, flush=True)


qInstallMessageHandler(_message_handler)


def app():
    """Return the single QGuiApplication for this process."""
    global _APP
    if _APP is None:
        _APP = QGuiApplication(sys.argv)
    return _APP


def install_i18n(view):
    """Expose the global i18nd() the same way plasmashell does.

    Plasma installs a KLocalizedContext as the QML engine's root context
    object; its invokable methods become global functions.  KI18nContext is
    the QML-creatable form of that class, so the tests exercise the real
    Ki18n code path (and real .mo catalogs when one is installed).
    """
    component = QQmlComponent(view.engine())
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
    _i18n_refs.append((component, context))
    view.rootContext().setContextObject(context)
    return context


def load_view(qml_path, width=940, height=620, resize=True):
    app()
    view = QQuickView()
    install_i18n(view)
    if resize:
        view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
        view.resize(width, height)
    view.setSource(QUrl.fromLocalFile(str(qml_path)))
    if view.status() == QQuickView.Status.Error:
        for error in view.errors():
            print(error.toString(), file=sys.stderr)
        sys.exit(1)
    view.show()
    return view


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def walk(obj):
    yield obj
    if isinstance(obj, QQuickItem):
        for child in obj.childItems():
            yield from walk(child)


def _root_object(target):
    if isinstance(target, QQuickView):
        return target.rootObject()
    return target


def find_all(target, prefix):
    """All items whose C++ class name starts with *prefix*."""
    return [o for o in walk(_root_object(target))
            if o.metaObject().className().startswith(prefix)]


def scene_center(item):
    point = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
    return QPoint(int(round(point.x())), int(round(point.y())))


def scene_xy(item, fraction_x, fraction_y):
    point = item.mapToScene(QPointF(item.width() * fraction_x,
                                   item.height() * fraction_y))
    return QPoint(int(round(point.x())), int(round(point.y())))


def visible_texts(target):
    values = []
    for item in walk(_root_object(target)):
        try:
            if item.property("visible") and isinstance(item.property("text"), str):
                values.append(item.property("text"))
        except Exception:
            pass
    return values


def qml_errors():
    return list(_qml_errors)


def finish_qml(errors=None):
    """Fail the script when any QML runtime error was logged."""
    errors = _qml_errors if errors is None else errors
    print("QML-ERRORS", "[]" if not errors else errors, flush=True)
    if errors:
        sys.exit(QML_ERROR_EXIT)


# --------------------------------------------------------------------- pactl


def pactl(*args, check=True):
    return subprocess.run(["pactl", *args], check=check, text=True,
                          stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE).stdout


def pactl_available():
    if shutil.which("pactl") is None:
        return False
    try:
        pactl("info")
        return True
    except Exception:
        return False


def skip_unless_audio(test_name):
    if not pactl_available():
        print(f"SKIP: {test_name} needs pactl/PipeWire; audio test skipped.",
              flush=True)
        sys.exit(SKIP_EXIT)


def sink_index(name):
    for line in pactl("list", "short", "sinks").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] == name:
            return int(parts[0])
    raise RuntimeError("sink not found: " + name)


def sink_name_for(index):
    for line in pactl("list", "short", "sinks").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and int(parts[0]) == int(index):
            return parts[1]
    return ""


def load_null_sink(name):
    return int(pactl(
        "load-module", "module-null-sink", f"sink_name={name}",
        "rate=48000", "channels=2",
        f"sink_properties=device.description={name}",
    ).strip())


def unload_module(module_id):
    pactl("unload-module", str(module_id), check=False)


def _sink_input_blocks():
    output = pactl("list", "sink-inputs")
    return [block for block in output.split("\n\n") if "Sink Input #" in block]


def sink_inputs(app_name):
    """[(stream index, sink index)] for a given application.name."""
    result = []
    needle = f'application.name = "{app_name}"'
    for block in _sink_input_blocks():
        if needle not in block:
            continue
        index = int(block.split("Sink Input #", 1)[1].split("\n", 1)[0])
        sink = int(block.split("\n\tSink: ", 1)[1].split("\n", 1)[0])
        result.append((index, sink))
    return result


def find_stream_index(app_name):
    streams = sink_inputs(app_name)
    return streams[0][0] if streams else None


def stream_sink(stream_index):
    current = None
    for line in pactl("list", "sink-inputs").splitlines():
        if line.startswith("Sink Input #"):
            current = int(line.split("#", 1)[1])
        elif current == stream_index and line.strip().startswith("Sink:"):
            return int(line.split(":", 1)[1].strip())
    return None


def stream_volume(stream_index):
    for block in _sink_input_blocks():
        if f"Sink Input #{stream_index}" not in block:
            continue
        match = re.search(r"Volume:.*?(\d+)%", block)
        return int(match.group(1)) if match else None
    return None


def stream_volumes(app_name):
    values = []
    needle = f'application.name = "{app_name}"'
    for block in _sink_input_blocks():
        if needle not in block:
            continue
        match = re.search(r"Volume:.*?(\d+)%", block)
        values.append(int(match.group(1)) if match else None)
    return values


def muted_states(app_name):
    states = []
    needle = f'application.name = "{app_name}"'
    for block in _sink_input_blocks():
        if needle in block:
            states.append("Mute: yes" in block)
    return states


def stream_muted(stream_index):
    for block in _sink_input_blocks():
        if f"Sink Input #{stream_index}" in block:
            return "Mute: yes" in block
    return None


def move_sink_input(stream_index, sink):
    pactl("move-sink-input", str(stream_index), str(sink))


def null_sink_count():
    count = 0
    for line in pactl("list", "short", "modules", check=False).splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] == "module-null-sink":
            count += 1
    return count


class AudioFixture:
    """Temporary null sinks plus silent pacat streams.

    Usage:
        with AudioFixture() as audio:
            sink_a = audio.load_sink("sr_test_a")
            audio.start_stream("sr_test_a", "SoundRouteTest")
    The context manager unloads exactly the modules it created, so unrelated
    null sinks (if the user has any) are never touched.
    """

    def __init__(self):
        self.modules = []
        self.streams = []

    def __enter__(self):
        return self

    def load_sink(self, name):
        module_id = load_null_sink(name)
        self.modules.append(module_id)
        wait(350)
        return sink_index(name)

    def start_stream(self, sink, app_name, stream_name=None, binary=None):
        stream_name = stream_name or app_name
        binary = binary or app_name.lower().replace(" ", "")
        process = subprocess.Popen(
            ["pacat", "--playback", "--raw", "--device=" + sink,
             "--rate=48000", "--channels=2", "--format=float32le",
             "--stream-name=" + stream_name, "--client-name=" + stream_name,
             "--property=application.name=" + app_name,
             "--property=application.process.binary=" + binary],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.streams.append(process)
        return process

    def stop_stream(self, process):
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
        if process in self.streams:
            self.streams.remove(process)

    def cleanup(self):
        for process in list(self.streams):
            self.stop_stream(process)
        wait(300)
        for module_id in self.modules:
            try:
                unload_module(module_id)
            except Exception as exc:  # pragma: no cover - best effort
                print("CLEANUP-FAIL", module_id, exc, file=sys.stderr)
        self.modules.clear()
        print("CLEANED", flush=True)

    def __exit__(self, exc_type, exc, traceback):
        self.cleanup()
        return False
