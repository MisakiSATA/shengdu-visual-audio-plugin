"""Static i18n coverage check: no hard-coded CJK, every i18nd() has a .po entry.

Pure standard library; run by tests/run_all.py and usable on its own.
"""

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UI = ROOT.parent / "plugin" / "com.misakisata.soundroute" / "contents" / "ui"
PO = ROOT.parent / "po"
DOMAIN = "plasma_applet_com.misakisata.soundroute"

CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
CALL = re.compile(r'i18nd\(\s*"' + re.escape(DOMAIN) + r'"\s*,\s*("(?:[^"\\]|\\.)*")')


def parse_po(path):
    entries = {}
    msgid = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("msgid "):
            msgid = ast.literal_eval(line[len("msgid "):].strip())
        elif line.startswith("msgstr ") and msgid is not None:
            entries[msgid] = ast.literal_eval(line[len("msgstr "):].strip())
            msgid = None
    entries.pop("", None)
    return entries


def qml_msgids():
    found = {}
    for path in sorted(UI.glob("*.qml")):
        text = path.read_text(encoding="utf-8")
        for match in CALL.finditer(text):
            value = ast.literal_eval(match.group(1))
            found.setdefault(value, []).append(path.name)
    return found


def main():
    failures = []
    msgids = qml_msgids()
    print(f"i18n: {len(msgids)} distinct msgids in QML")

    for path in sorted(UI.glob("*.qml")):
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), 1):
            if CJK.search(line):
                failures.append(f"{path.name}:{number}: hard-coded CJK: {line.strip()}")
    for path in sorted(UI.glob("*.js")):
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), 1):
            if CJK.search(line):
                failures.append(f"{path.name}:{number}: hard-coded CJK: {line.strip()}")

    path = PO / "zh_CN.po"
    if not path.exists():
        failures.append(f"missing {path}")
    else:
        entries = parse_po(path)
        missing = [msgid for msgid in msgids if not entries.get(msgid)]
        if missing:
            failures.append(f"zh_CN.po missing {len(missing)} translations: "
                            + repr(missing[:10]))
        print(f"i18n: zh_CN.po has {len(entries)} entries, "
              f"{len(msgids) - len(missing)}/{len(msgids)} msgids covered")

    if failures:
        for failure in failures:
            print("FAIL:", failure, flush=True)
        sys.exit(1)
    print("I18N-COVERAGE-PASS", flush=True)


if __name__ == "__main__":
    main()
