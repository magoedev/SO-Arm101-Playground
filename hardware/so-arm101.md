# SO-ARM101: Leader und Follower

Ein Paar aus Leader (wird von Hand geführt) und Follower (führt aus). Je 5 Gelenke plus Greifer, Originalteile ohne Umbauten.

## Identifikation

Gemessen am 16.12.2026:

| | Follower | Leader |
|---|---|---|
| Versorgung | **12 V** (11,8–11,9 V an den Motoren) | **5 V** (4,9 V an den Motoren) |
| Port heute | `/dev/ttyACM1` | `/dev/ttyACM0` |
| Fester Pfad | `/dev/serial/by-id/usb-1a86_USB_Single_Serial_<SERIENNUMMER>-if00` | `/dev/serial/by-id/usb-1a86_USB_Single_Serial_<SERIENNUMMER>-if00` |
| Kalibrierungs-`id` | `so-arm101-black` | `so-arm101-black` |

> **Netzteile nie vertauschen.** 12 V am Leader können seine Motoren beschädigen.

> **`ttyACM`-Nummern können nach dem Umstecken wechseln.** In Skripten die festen Pfade aus `~/.config/so-arm101/devices.env` verwenden ([Einrichtung](../setup/README.md#feste-gerätepfade-hinterlegen)). Die eigenen Seriennummern zeigt `ls /dev/serial/by-id/`. Sie gehören nicht ins Repo, siehe [Datenschutz-Sperre](../setup/privacy-guard/README.md).

## Motoren

6 Servos Feetech STS3215 pro Arm, IDs 1–6, 4096 Schritte pro Umdrehung (0,09°).

| | Follower | Leader |
|---|---|---|
| Übersetzung (Bauplan) | alle 1:345 | Gelenk 2: 1:345, Gelenke 1 und 3: 1:191, Gelenke 4–6: 1:147 |
| Haltemoment (Projekt-README) | 30 kg·cm (12-V-Version) | 16,5 kg·cm bei 6 V (1:345) |

Die Übersetzungen stammen aus dem offiziellen Bauplan, sie wurden an unseren Motoren nicht nachgeprüft.

## Bewegungsbereich des Followers

Berechnet aus der aktuellen Kalibrierung:

| ID | Gelenk | Bereich |
|---|---|---|
| 1 | `shoulder_pan` (Basis drehen) | 211° |
| 2 | `shoulder_lift` (Schulter) | 210° |
| 3 | `elbow_flex` (Ellbogen) | 194° |
| 4 | `wrist_flex` (Handgelenk neigen) | 204° |
| 5 | `wrist_roll` (Handgelenk drehen) | 335° |
| 6 | `gripper` (Greifer) | 133° |

## Grenzen

| | Wert | Herkunft |
|---|---|---|
| Traglast | ca. 500 g, abhängig von der Armstellung | Händler, nicht gemessen |
| Reichweite | ca. 500 mm | Händler, nicht gemessen |
| Greifkraft an der Spitze | ca. 18 N bei der eingestellten Grenze von 50 % | berechnet im [Greifer-Plan](../hardware-modifications/flexible-greifer/PLAN.md) |
| Steuerrate | 30 Hz Ziel, mit ACT auf der CPU 16–27 Hz | gemessen |

- **5 Gelenke statt 6:** Der Greifer erreicht nicht jede Position in jeder Ausrichtung. Aufgaben so aufbauen, dass von oben oder schräg von vorn gegriffen wird.
- **Keine Kraftregelung:** Der Greifer drückt bis zur Drehmomentgrenze weiter. LeRobot setzt sie für den Greifer auf 50 %.
- **Rückmeldung:** Position, Geschwindigkeit, Last, Spannung und Temperatur je Motor auslesbar. Last ist nur ein grober Ersatz für einen Kraftsensor.
- **Nur ein Follower:** keine zweihändigen Aufgaben.

## Erweitern

- Alle Strukturteile sind 3D-druckbar (Original: PLA+, 0,4-mm-Düse, 0,2 mm Schicht, 15 % Füllung). Ersatzteile passen auf den [Kobra S1](anycubic-kobra-s1.md).
- Nach Umbauten am Greifer unter **eigener `id`** neu kalibrieren, damit die jetzige Kalibrierung erhalten bleibt.

## Quellen

- [Offizielles Repo TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100): Stückliste, Motoren, Druckhinweise
- [Robotics Center: SO-101 Specs](https://www.roboticscenter.ai/hardware/so-101/specs): Traglast und Reichweite
- Einrichtung: [setup/README.md](../setup/README.md)
