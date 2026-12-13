#!/usr/bin/env bash
# Spielt den Kamera-Patch für LeLab ein. Er sorgt dafür, dass LeLab
#   - USB-Kameras auf /dev/video10 und höher findet (Intel-Bildprozessor belegt 0-31),
#   - Kameras unter dem Namen meldet, den Firefox anzeigt (sonst "No browser match"),
#   - eine Kamera nicht aus der Liste wirft, nur weil die Browser-Vorschau sie belegt.
# Nach jedem Update oder jeder Neuinstallation von LeLab erneut ausführen
# (setup/start-lelab.sh macht das automatisch).
#   ./apply.sh           Patch einspielen (ersetzt eine ältere Patch-Version)
#   ./apply.sh --status  nur prüfen: Exit 0 = aktueller Patch ist eingespielt
#   ./apply.sh --quiet   einspielen ohne Kameraliste
#   ./apply.sh --revert  Patch zurücknehmen
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH="$HERE/lelab-linux-cameras.patch"
# Bei jeder Änderung am Patch hochzählen, auch in der Kommentarzeile im Patch.
MARKER="lelab-camera-patch v2"

PY="$(uv tool dir 2>/dev/null)/lelab/bin/python"
[[ -x "$PY" ]] || PY="$HOME/.local/share/uv/tools/lelab/bin/python"
[[ -x "$PY" ]] || { echo "LeLab-Python nicht gefunden: $PY" >&2; exit 1; }
SITE="$("$PY" -c 'import lelab, os; print(os.path.dirname(os.path.dirname(lelab.__file__)))')"
TARGET="$SITE/lelab/server.py"
ORIG="$TARGET.orig"

case "${1:-}" in
    --status)
        if grep -q "$MARKER" "$TARGET"; then echo "Aktueller Patch ist eingespielt."; exit 0; fi
        echo "Aktueller Patch ($MARKER) ist nicht eingespielt."; exit 1 ;;
    --revert)
        [[ -f "$ORIG" ]] || { echo "Keine Sicherung $ORIG gefunden." >&2; exit 1; }
        cp "$ORIG" "$TARGET"
        echo "Patch zurückgenommen."
        exit 0 ;;
    ""|--quiet) ;;
    *) echo "Unbekannte Option: $1" >&2; exit 2 ;;
esac

if grep -q "$MARKER" "$TARGET"; then
    echo "Patch ist bereits eingespielt ($TARGET)."
    exit 0
fi

# Eine ältere Patch-Version ist drin: vom unveränderten Original neu beginnen.
# Nach einem LeLab-Update gibt es keine Sicherung mehr, dann ist server.py frisch.
if [[ -f "$ORIG" ]] && ! patch -d "$SITE" -p1 --dry-run --forward < "$PATCH" >/dev/null 2>&1; then
    echo "Ältere Patch-Version gefunden, stelle das Original wieder her."
    cp "$ORIG" "$TARGET"
fi

if ! patch -d "$SITE" -p1 --dry-run --forward < "$PATCH" >/dev/null; then
    echo "Patch passt nicht mehr zur installierten LeLab-Version." >&2
    echo "Prüfen, ob das Problem upstream behoben ist, sonst Patch anpassen:" >&2
    echo "  $TARGET  (Funktionen _v4l2_camera_name und _linux_cameras)" >&2
    exit 1
fi

[[ -f "$ORIG" ]] || cp "$TARGET" "$ORIG"
patch -d "$SITE" -p1 --forward --no-backup-if-mismatch < "$PATCH" >/dev/null
# Alten Bytecode verwerfen, damit der nächste Start sicher den neuen Code lädt.
rm -f "$SITE"/lelab/__pycache__/server.*.pyc
echo "Patch eingespielt ($MARKER)."

if [[ "${1:-}" != "--quiet" ]]; then
    echo "Gefundene Kameras:"
    "$PY" -c 'from lelab.server import _linux_cameras
for c in _linux_cameras(): print("  /dev/video%d: %s" % (c["index"], c["name"]))' 2>/dev/null
    echo "LeLab neu starten, damit die Änderung wirkt."
fi
