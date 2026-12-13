#!/usr/bin/env bash
# Startet LeLab so, dass es mit allen Kameras und dem richtigen Python läuft.
#
#   ./start-lelab.sh            prüfen, bei Bedarf reparieren, LeLab starten
#   ./start-lelab.sh --update   LeLab auf den neuesten Stand bringen, dann starten
#   ./start-lelab.sh --check    nur prüfen und berichten, nichts ändern, nicht starten
#
# Was das Skript sicherstellt:
#   1. Es läuft kein zweites LeLab (ein alter Prozess hält Ports und alten Code).
#   2. LeLab läuft unter Python 3.12 (unter 3.14 stürzt lerobot-rollout ab:
#      "TypeError: str | None is not callable").
#   3. Alle nötigen Pakete sind da (rustypot für die Motoren, OpenCV für die Kameras).
#   4. Der Kamera-Patch ist eingespielt (USB-Kameras auf /dev/video32+, Firefox-Namen).
#   5. Es zeigt, welche Kameras und Arme angeschlossen sind und ob etwas sie blockiert.
set -euo pipefail

PY_VERSION="3.12"
LELAB_SRC="git+https://github.com/huggingface/leLab.git"
LELAB_PORT=8000

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PATCH_SCRIPT="$HERE/lelab-camera-patch/apply.sh"

MODE="start"
case "${1:-}" in
    "") ;;
    --update) MODE="update" ;;
    --check) MODE="check" ;;
    -h|--help) sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unbekannte Option: $1 (erlaubt: --update, --check)" >&2; exit 2 ;;
esac

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
ok()   { printf '    \033[32mOK\033[0m  %s\n' "$*"; }
warn() { printf '    \033[33m!!\033[0m  %s\n' "$*"; }
die()  { printf '\033[31mFehler:\033[0m %s\n' "$*" >&2; exit 1; }

command -v uv >/dev/null || die "uv nicht gefunden. Installation: https://docs.astral.sh/uv/"

TOOL_DIR="$(uv tool dir)/lelab"
PY="$TOOL_DIR/bin/python"
PROBLEMS=0

# ---------------------------------------------------------------------------
# 1. Läuft schon ein LeLab?
# ---------------------------------------------------------------------------
info "Laufende LeLab-Prozesse"
running_pids() { pgrep -f -- '/bin/lelab( |$)' || true; }
PIDS="$(running_pids)"
if [[ -z "$PIDS" ]]; then
    ok "keiner"
elif [[ "$MODE" == "check" ]]; then
    warn "LeLab läuft bereits (PID $(echo $PIDS)). Zum Neustart ohne --check aufrufen."
else
    warn "LeLab läuft bereits (PID $(echo $PIDS))."
    [[ -t 0 ]] || die "LeLab läuft schon. Erst beenden oder das Skript im Terminal starten."
    read -r -p "    Beenden und neu starten? Laufende Aufnahmen brechen ab. [j/N] " answer
    [[ "$answer" =~ ^[jJyY]$ ]] || die "Abgebrochen, LeLab läuft weiter."
    kill -INT $PIDS 2>/dev/null || true
    for _ in $(seq 1 20); do [[ -z "$(running_pids)" ]] && break; sleep 0.5; done
    if [[ -n "$(running_pids)" ]]; then
        kill -TERM $(running_pids) 2>/dev/null || true
        sleep 2
    fi
    [[ -z "$(running_pids)" ]] || die "LeLab ließ sich nicht beenden (PID $(echo $(running_pids)))."
    ok "beendet"
fi

if [[ "$MODE" != "check" ]] && ss -ltn "sport = :$LELAB_PORT" 2>/dev/null | grep -q LISTEN; then
    die "Port $LELAB_PORT ist belegt: $(ss -ltnp "sport = :$LELAB_PORT" 2>/dev/null | tail -n +2)"
fi

# ---------------------------------------------------------------------------
# 2. Python-Version der LeLab-Umgebung, bei Bedarf neu installieren
# ---------------------------------------------------------------------------
info "Python der LeLab-Umgebung"
CURRENT_PY=""
[[ -x "$PY" ]] && CURRENT_PY="$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || true)"

reinstall_reason=""
if [[ -z "$CURRENT_PY" ]]; then
    reinstall_reason="LeLab ist nicht installiert"
elif [[ "$CURRENT_PY" != "$PY_VERSION" ]]; then
    reinstall_reason="LeLab läuft unter Python $CURRENT_PY statt $PY_VERSION"
elif [[ "$MODE" == "update" ]]; then
    reinstall_reason="Update angefordert"
fi

if [[ -z "$reinstall_reason" ]]; then
    ok "Python $CURRENT_PY"
elif [[ "$MODE" == "check" ]]; then
    warn "$reinstall_reason. Ohne --check aufrufen, dann wird neu installiert."
    PROBLEMS=$((PROBLEMS + 1))
else
    warn "$reinstall_reason: installiere LeLab mit Python $PY_VERSION neu"
    # --managed-python: nie das Python aus Conda/miniforge oder dem System nehmen,
    #   das zuerst im PATH steht (so landete LeLab einmal auf Python 3.14).
    # --with-executables-from: behält die Kommandos hf und tiny-agents.
    uv tool install --force --reinstall \
        --managed-python --python "$PY_VERSION" \
        --with-executables-from huggingface-hub \
        "$LELAB_SRC"
    CURRENT_PY="$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
    [[ "$CURRENT_PY" == "$PY_VERSION" ]] || die "Nach der Installation läuft LeLab unter Python $CURRENT_PY."
    ok "Python $CURRENT_PY"
fi

# ---------------------------------------------------------------------------
# 3. Pakete und Argument-Parser prüfen
# ---------------------------------------------------------------------------
if [[ -x "$PY" ]]; then
    info "Pakete"
    if "$PY" -c 'import lelab, lerobot, rustypot, cv2' 2>/dev/null; then
        ok "lelab, lerobot, rustypot, cv2 vorhanden"
    else
        warn "Es fehlt ein Paket: $("$PY" -c 'import lelab, lerobot, rustypot, cv2' 2>&1 | tail -1)"
        PROBLEMS=$((PROBLEMS + 1))
    fi
    # Genau hier stürzte lerobot-rollout unter Python 3.14 ab.
    if "$PY" -m lerobot.scripts.lerobot_rollout --help >/dev/null 2>&1; then
        ok "lerobot-rollout liest seine Argumente ein"
    else
        warn "lerobot-rollout --help schlägt fehl:"
        "$PY" -m lerobot.scripts.lerobot_rollout --help 2>&1 | tail -3 | sed 's/^/        /'
        PROBLEMS=$((PROBLEMS + 1))
    fi
fi

# ---------------------------------------------------------------------------
# 4. Kamera-Patch
# ---------------------------------------------------------------------------
info "Kamera-Patch"
if [[ -x "$PY" ]]; then
    if [[ "$MODE" == "check" ]]; then
        if "$PATCH_SCRIPT" --status >/dev/null; then ok "eingespielt"
        else warn "nicht eingespielt"; PROBLEMS=$((PROBLEMS + 1)); fi
    else
        "$PATCH_SCRIPT" --quiet || die "Kamera-Patch ließ sich nicht einspielen (siehe oben)."
        ok "eingespielt"
    fi
fi

# ---------------------------------------------------------------------------
# 5. Angeschlossene Kameras und Arme
# ---------------------------------------------------------------------------
info "USB-Kameras"
found_cam=0
busy_cam=0
for dev in /sys/class/video4linux/video*; do
    [[ -e "$dev" ]] || continue
    idx="$(cat "$dev/index" 2>/dev/null || echo 1)"
    [[ "$idx" == "0" ]] || continue                         # nur Bildeingänge, keine Metadaten-Knoten
    readlink -f "$dev/device" | grep -q '/usb' || continue   # nur USB, keine Bildprozessor-Knoten
    node="/dev/$(basename "$dev")"
    name="$(cat "$dev/name")"
    found_cam=$((found_cam + 1))
    holders="$(fuser "$node" 2>/dev/null | xargs -r -n1 | while read -r pid; do ps -o comm= -p "$pid"; done | sort -u | xargs || true)"
    if [[ -n "$holders" && "$holders" != "lelab" ]]; then
        warn "$node  $name  (belegt von: $holders)"
        busy_cam=1
    else
        ok "$node  $name"
    fi
done
if [[ "$found_cam" -eq 0 ]]; then
    warn "keine USB-Kamera gefunden"
    PROBLEMS=$((PROBLEMS + 1))
elif [[ "$busy_cam" -eq 1 ]]; then
    echo "    Hinweis: Eine Kamera, die Firefox offen hält, ist meist nur die Vorschau eines"
    echo "    alten LeLab-Tabs. Nach dem Start die LeLab-Seite neu laden."
fi

info "Arme (serielle Ports)"
if compgen -G "/dev/serial/by-id/*" >/dev/null; then
    for link in /dev/serial/by-id/*; do ok "$(readlink -f "$link")  $(basename "$link")"; done
else
    warn "keine Arme gefunden"
fi

# ---------------------------------------------------------------------------
# Start
# ---------------------------------------------------------------------------
if [[ "$MODE" == "check" ]]; then
    echo
    if [[ "$PROBLEMS" -eq 0 ]]; then info "Alles in Ordnung."; else info "$PROBLEMS Problem(e) gefunden."; fi
    exit $(( PROBLEMS > 0 ))
fi

[[ "$PROBLEMS" -eq 0 ]] || die "$PROBLEMS Problem(e) gefunden, LeLab wird nicht gestartet."

echo
info "Starte LeLab (Python $CURRENT_PY) auf http://localhost:$LELAB_PORT"
exec "$TOOL_DIR/bin/lelab"
