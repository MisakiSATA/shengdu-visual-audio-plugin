import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QEventLoop, QTimer, QUrl, Qt, qInstallMessageHandler
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQuick import QQuickView, QQuickItem
from PyQt6.QtTest import QTest

ROOT = Path(__file__).resolve().parent
ERRORS = []

def handler(mode, context, message):
    if any(token in message for token in ("Error", "error", "Invalid", "undefined", "Unable", "Cannot", "TypeError")):
        ERRORS.append(message)
        print("QML:", message, flush=True)

qInstallMessageHandler(handler)
app = QGuiApplication(sys.argv)
view = QQuickView()
view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
view.resize(940, 620)
view.setSource(QUrl.fromLocalFile(str(ROOT / "live_panel_test.qml")))
if view.status() == QQuickView.Status.Error:
    for error in view.errors():
        print(error.toString(), file=sys.stderr)
    sys.exit(1)
view.show()
view.requestActivate()

def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()

def walk(obj):
    yield obj
    if isinstance(obj, QQuickItem):
        for child in obj.childItems():
            yield from walk(child)

def pactl(*args):
    return subprocess.run(["pactl", *args], check=True, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

def sink_index(name):
    for line in pactl("list", "short", "sinks").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] == name:
            return int(parts[0])
    raise RuntimeError("sink not found " + name)

def stream_sink(index):
    current = None
    for line in pactl("list", "sink-inputs").splitlines():
        if line.startswith("Sink Input #"):
            current = int(line.split("#", 1)[1])
        elif current == index and line.strip().startswith("Sink:"):
            return int(line.split(":", 1)[1].strip())
    return None

def find_stream_index(app_name):
    for block in pactl("list", "sink-inputs").split("\n\n"):
        if f'application.name = "{app_name}"' in block:
            return int(block.split("Sink Input #", 1)[1].split("\n", 1)[0])
    return None

mods = []
streams = []
try:
    wait(1400)
    mod = int(pactl("load-module", "module-null-sink", "sink_name=sr_undo_test",
                    "rate=48000", "channels=2").strip())
    mods.append(mod)
    wait(400)
    sink_a = sink_index("sr_undo_test")
    app_name = "SoundRouteUndoTest"
    p = subprocess.Popen(
        ["pacat", "--playback", "--raw", "--device=sr_undo_test",
         "--rate=48000", "--channels=2", "--format=float32le",
         "--stream-name=Undo Test", "--client-name=Undo Test",
         "--property=application.name=" + app_name,
         "--property=application.process.binary=soundroutetest"],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    streams.append(p)
    wait(1000)

    panel = view.rootObject().property("panelItem")
    panel.forceActiveFocus()
    wait(150)
    print("SOURCE-COUNT", panel.property("sourceCount"), flush=True)
    print("ACTIVE-FOCUS", panel.property("activeFocus"), flush=True)

    QTest.keyClick(view, Qt.Key.Key_1, Qt.KeyboardModifier.NoModifier)
    wait(300)
    print("SELECTED-BY-KEY", panel.property("selectedGroupKey"), flush=True)
    if not panel.property("selectedGroupKey"):
        print("KEYBOARD-SELECT-FAIL", flush=True)
        sys.exit(2)

    before = stream_sink(find_stream_index(app_name))
    print("KEYBOARD-SINK-INDEX", panel.property("keyboardSinkIndex"), flush=True)
    QTest.keyClick(view, Qt.Key.Key_Left, Qt.KeyboardModifier.NoModifier)
    wait(150)
    print("KEYBOARD-SINK-INDEX-AFTER", panel.property("keyboardSinkIndex"), flush=True)
    QTest.keyClick(view, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
    wait(600)
    after = stream_sink(find_stream_index(app_name))
    print("KEYBOARD-ROUTE", before, "->", after, flush=True)
    if before == after:
        print("KEYBOARD-ROUTE-FAIL", flush=True)
        sys.exit(3)
    if not panel.property("undoAvailable"):
        print("UNDO-STACK-EMPTY", flush=True)
        sys.exit(4)

    QTest.keyClick(view, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    wait(600)
    restored = stream_sink(find_stream_index(app_name))
    print("UNDO-RESTORED", restored, "expected", before, flush=True)
    if restored != before:
        print("UNDO-FAIL", flush=True)
        sys.exit(5)

    # Route again and use the toast's on-screen undo action.
    panel.selectSourceIndex(0)
    wait(200)
    panel.moveKeyboardSink(-1)
    wait(100)
    panel.routeToKeyboardSink()
    wait(600)
    routed_again = stream_sink(find_stream_index(app_name))
    if routed_again == before:
        print("TOAST-UNDO-SETUP-FAIL", flush=True)
        sys.exit(6)
    undo_texts = []
    for obj in walk(view.rootObject()):
        try:
            if obj.property("text") == "撤销" and obj.property("visible"):
                undo_texts.append(obj)
        except Exception:
            pass
    if not undo_texts:
        print("TOAST-UNDO-NOT-FOUND", flush=True)
        sys.exit(7)
    from PyQt6.QtCore import QPoint, QPointF
    label = undo_texts[0]
    pt = label.mapToScene(QPointF(label.width() / 2, label.height() / 2))
    QTest.mouseClick(view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                     QPoint(int(round(pt.x())), int(round(pt.y()))))
    wait(600)
    toast_restored = stream_sink(find_stream_index(app_name))
    print("TOAST-UNDO", routed_again, "->", toast_restored, "expected", before, flush=True)
    if toast_restored != before:
        print("TOAST-UNDO-FAIL", flush=True)
        sys.exit(8)

    print("QML-ERRORS", ERRORS, flush=True)
    print("UNDO-KEYBOARD-PASS", flush=True)
finally:
    for p in streams:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=2)
            except subprocess.TimeoutExpired:
                p.kill()
    wait(300)
    for mod in mods:
        try:
            pactl("unload-module", str(mod))
        except Exception as exc:
            print("CLEANUP-FAIL", exc, file=sys.stderr)
    print("CLEANED", flush=True)
