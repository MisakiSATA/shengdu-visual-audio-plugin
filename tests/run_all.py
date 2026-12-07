"""Run every SoundRoute regression check with one standard-library command.

    python3 -I tests/run_all.py
    python3 -I tests/run_all.py --no-audio

Audio checks create temporary null sinks and play silence; when pactl or the
audio server is missing, or when --no-audio is passed (CI containers), they are
reported as SKIP, never as failures.
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
SKIP_EXIT = 77

CHECKS = [
    ("qmllint", ["bash", str(PROJECT / "scripts" / "lint.sh")], False),
    ("i18n coverage", [sys.executable, "-I", str(ROOT / "check_i18n.py")], False),
    ("i18n catalogs", [sys.executable, "-I", str(ROOT / "run_i18n.py")], False),
    ("model logic", [sys.executable, "-I", str(ROOT / "run_model_logic.py")], False),
    ("click route", [sys.executable, "-I", str(ROOT / "run_click_route.py")], True),
    ("duplicate route", [sys.executable, "-I", str(ROOT / "run_duplicate_route.py")], True),
    ("volume drag", [sys.executable, "-I", str(ROOT / "run_volume_drag.py")], True),
    ("animation probe", [sys.executable, "-I", str(ROOT / "run_animation_probe.py")], True),
    ("undo keyboard", [sys.executable, "-I", str(ROOT / "run_undo_keyboard.py")], True),
    ("live stress", [sys.executable, "-I", str(ROOT / "run_live_stress.py")], True),
]


def audio_available():
    if shutil.which("pactl") is None:
        return False
    try:
        result = subprocess.run(["pactl", "info"], stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=10)
        return result.returncode == 0
    except Exception:
        return False


def null_sink_count():
    if shutil.which("pactl") is None:
        return None
    try:
        output = subprocess.run(["pactl", "list", "short", "modules"],
                                text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=10).stdout
    except Exception:
        return None
    return sum(1 for line in output.splitlines()
               if line.split("\t")[1:2] == ["module-null-sink"])


def main():
    environment = os.environ.copy()
    environment.setdefault("QT_QPA_PLATFORM", "offscreen")
    environment.setdefault("QT_QUICK_BACKEND", "software")

    no_audio = "--no-audio" in sys.argv[1:]
    available = audio_available()
    if no_audio:
        print("audio checks: skipped (--no-audio)", flush=True)
    elif available:
        print("audio backend: available", flush=True)
    else:
        print("audio backend: unavailable", flush=True)
        print("SKIP: audio checks need pactl/PipeWire; they will be skipped.",
              flush=True)

    results = []
    started = time.time()
    for name, command, needs_audio in CHECKS:
        print(f"\n===== {name} =====", flush=True)
        if needs_audio and (no_audio or not available):
            reason = "--no-audio" if no_audio else "no pactl/PipeWire"
            print(f"SKIP: {name} ({reason})", flush=True)
            results.append((name, "SKIP", 0.0))
            continue
        check_started = time.time()
        try:
            code = subprocess.run(command, cwd=PROJECT, env=environment,
                                  timeout=300).returncode
        except subprocess.TimeoutExpired:
            print(f"FAIL: {name} timed out", flush=True)
            code = 124
        elapsed = time.time() - check_started
        if code == 0:
            status = "PASS"
        elif code == SKIP_EXIT:
            status = "SKIP"
        else:
            status = "FAIL"
        print(f"----- {name}: {status} (exit {code}, {elapsed:.1f}s) -----",
              flush=True)
        results.append((name, status, elapsed))

    print("\n===== summary =====", flush=True)
    for name, status, elapsed in results:
        print(f"{status:4}  {name}  ({elapsed:.1f}s)", flush=True)
    passed = sum(1 for _, status, _ in results if status == "PASS")
    skipped = sum(1 for _, status, _ in results if status == "SKIP")
    failed = sum(1 for _, status, _ in results if status == "FAIL")
    print(f"\nPASS {passed}  SKIP {skipped}  FAIL {failed}  "
          f"total {time.time() - started:.1f}s", flush=True)
    count = null_sink_count()
    if count is not None:
        print(f"null-sink modules left: {count}", flush=True)
    if failed:
        sys.exit(1)
    print("RUN-ALL-PASS", flush=True)


if __name__ == "__main__":
    main()
