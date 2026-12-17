# Kameras

Zwei USB-Kameras, beide im Einsatz. Am 16.12.2026 ausgelesen.

| | `camera_1` | `camera_2` |
|---|---|---|
| Position | fest von oben | am Greifer, Standardhalterung |
| Modell | „USB 2.0 Camera“, Hersteller unbekannt | Innomaker U20CAM-720P |
| Gerät heute | `/dev/video32` | `/dev/video34` |
| Maximal (MJPG) | 1920×1080 @ 30 fps | 1280×720 @ 30 fps |
| Genutzt | 640×480 @ 30 fps | 640×480 @ 30 fps |

## Was das für Projekte heißt

- **Höhere Auflösung ist möglich**, aber nur komprimiert (MJPG). Unkomprimiert (YUYV) schaffen beide 30 fps nur bis 640×480.
- **Kein Tiefenbild.** Abstände ergeben sich nur indirekt, etwa aus bekannten Objektgrößen oder Markern.
- **Maximal 30 fps**, schnelle Bewegungen verwischen.
- **Position gehört zum Datensatz.** Wird eine Kamera verschoben, passen vorhandene Policies nicht mehr zuverlässig.
- Die Gerätenummern können sich nach dem Umstecken ändern. In LeLab deshalb vor jedem Lauf prüfen. `rollout.sh` nutzt die festen Pfade aus `devices.env` ([Einrichtung](../setup/README.md#feste-gerätepfade-hinterlegen)).

Die eingebaute Notebook-Kamera nutzen wir für den Roboter nicht.
