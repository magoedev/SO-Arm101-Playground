#!/usr/bin/env bash
# Spielt den Kamera-Patch für LeLab ein (USB-Kameras auf /dev/video10+ finden).
# Nach jedem "uv tool upgrade lelab" / Neuinstallation erneut ausführen.
#   ./apply.sh          Patch einspielen
#   ./apply.sh --revert Patch zurücknehmen
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH="$HERE/lelab-linux-cameras.patch"

PY="$HOME/.local/share/uv/tools/lelab/bin/python"
[[ -x "$PY" ]] || { echo "LeLab-Python nicht gefunden: $PY" >&2; exit 1; }
SITE="$("$PY" -c 'import lelab, os; print(os.path.dirname(os.path.dirname(lelab.__file__)))')"
TARGET="$SITE/lelab/server.py"

if [[ "${1:-}" == "--revert" ]]; then
    patch -d "$SITE" -p1 -R --forward < "$PATCH"
    echo "Patch zurückgenommen."
    exit 0
fi

if grep -q 'Probe every /dev/videoN' "$TARGET"; then
    echo "Patch ist bereits eingespielt ($TARGET)."
    exit 0
fi

if ! patch -d "$SITE" -p1 --dry-run --forward < "$PATCH" >/dev/null; then
    echo "Patch passt nicht mehr zur installierten LeLab-Version." >&2
    echo "Prüfen, ob das Problem upstream behoben ist, sonst Patch anpassen:" >&2
    echo "  $TARGET  (Funktion _linux_cameras)" >&2
    exit 1
fi

cp "$TARGET" "$TARGET.orig"
patch -d "$SITE" -p1 --forward --no-backup-if-mismatch < "$PATCH"
echo "Patch eingespielt. Gefundene Kameras:"
"$PY" -c 'from lelab.server import _linux_cameras
for c in _linux_cameras(): print("  /dev/video%d: %s" % (c["index"], c["name"]))' 2>/dev/null
echo "LeLab neu starten, damit die Änderung wirkt."
