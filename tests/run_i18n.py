"""Verify that the shipped zh_CN catalog is loaded by Ki18n.

The check compiles po/zh_CN.po with msgfmt into a temporary XDG_DATA_HOME
prefix under locale/zh_CN/LC_MESSAGES/plasma_applet_com.misakisata.soundroute.mo
and runs a tiny QML probe under LANGUAGE=zh_CN and under an English locale.
English is the source language (the msgids), so no English catalog is needed;
the two runs must differ and each must be correct.

If gettext is not installed, a prebuilt catalog (if present) is used; when
neither exists the check is SKIPped.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
PO = PROJECT / "po"
PLUGIN_LOCALE = (PROJECT / "plugin" / "com.misakisata.soundroute"
                 / "contents" / "locale")
MO_NAME = "plasma_applet_com.misakisata.soundroute.mo"
SKIP_EXIT = 77

EXPECTED = {
    "zh_CN": {
        "title": "音频路线",
        "hint": "请先点击左侧的应用模块，再选择输出模块",
        "detail": "虚拟链路 · 2 路接入",
        "builtin": "内建音频",
    },
    "en_US": {
        "title": "Audio Routes",
        "hint": "Select an app on the left, then an output",
        "detail": "Virtual link · 2 streams",
        "builtin": "Built-in audio",
    },
}


def build_catalog(prefix):
    destination = Path(prefix) / "locale" / "zh_CN" / "LC_MESSAGES" / MO_NAME
    destination.parent.mkdir(parents=True, exist_ok=True)
    source_po = PO / "zh_CN.po"
    msgfmt = shutil.which("msgfmt")
    if msgfmt and source_po.exists():
        result = subprocess.run(
            [msgfmt, "--check", "-o", str(destination), str(source_po)],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        if result.returncode != 0:
            print(f"MSGFMT-FAIL:\n{result.stdout}", flush=True)
            return False
        return True
    prebuilt = PLUGIN_LOCALE / "zh_CN" / "LC_MESSAGES" / MO_NAME
    if prebuilt.exists():
        shutil.copy2(prebuilt, destination)
        return True
    return False


def available_locales():
    try:
        result = subprocess.run(["locale", "-a"], text=True,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=20)
    except Exception:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def pick_base_locale():
    """Return an installed, non-C locale, or "" when the machine has none.

    gettext selects the catalog from LANGUAGE, but it ignores LANGUAGE while the
    effective locale is C/POSIX, and setlocale() falls back to C when the
    requested locale was never generated.  So the base locale only has to exist
    and not be C — the language under test comes from LANGUAGE alone.
    """
    available = available_locales()
    by_name = {name.lower(): name for name in available}
    for candidate in ("zh_cn.utf-8", "zh_cn.utf8", "en_us.utf-8", "en_us.utf8"):
        if candidate in by_name:
            return by_name[candidate]
    for name in available:
        lowered = name.lower()
        if lowered in ("c", "posix") or lowered.startswith(("c.", "posix.")):
            continue
        return name
    return ""


def run_probe(prefix, language, base_locale):
    environment = os.environ.copy()
    environment.update({
        "XDG_DATA_HOME": prefix,
        "LANGUAGE": language,
        "LANG": base_locale,
        "LC_ALL": base_locale,
        "QT_QPA_PLATFORM": "offscreen",
        "QT_QUICK_BACKEND": "software",
    })
    result = subprocess.run(
        [sys.executable, "-I", str(ROOT / "i18n_probe.py")],
        env=environment, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, timeout=60,
    )
    values = {}
    for line in result.stdout.splitlines():
        if "=" in line and line.split("=", 1)[0] in EXPECTED[language]:
            key, value = line.split("=", 1)
            values[key] = value
    return result.returncode, result.stdout, values


def main():
    prefix = tempfile.mkdtemp(prefix="soundroute-i18n-")
    try:
        if not build_catalog(prefix):
            print("SKIP: no msgfmt and no prebuilt zh_CN catalog", flush=True)
            sys.exit(SKIP_EXIT)

        base_locale = pick_base_locale()
        if not base_locale:
            print("SKIP: no non-C locale is installed, so gettext would ignore "
                  "LANGUAGE; generate one (for example zh_CN.UTF-8) to verify "
                  "the catalogs", flush=True)
            sys.exit(SKIP_EXIT)
        print(f"base locale: {base_locale}", flush=True)

        runs = ("zh_CN", "en_US")
        results = {}
        for language in runs:
            code, output, values = run_probe(prefix, language, base_locale)
            if code != 0:
                print(f"PROBE-FAIL {language} exit={code}\n{output}", flush=True)
                sys.exit(2)
            print(f"I18N {language}: {values}", flush=True)
            for key, expected in EXPECTED[language].items():
                actual = values.get(key)
                if actual != expected:
                    print(f"TRANSLATION-MISMATCH {language}.{key}: "
                          f"got {actual!r}, expected {expected!r}", flush=True)
                    sys.exit(3)
            results[language] = values

        if results["zh_CN"] == results["en_US"]:
            print("TRANSLATIONS-NOT-DIFFERENT-FAIL", flush=True)
            sys.exit(4)
        print("I18N-LOAD-PASS", flush=True)
    finally:
        shutil.rmtree(prefix, ignore_errors=True)


if __name__ == "__main__":
    main()
