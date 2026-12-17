# Installation und Einrichtung

Schritt für Schritt vom ausgepackten SO-101 bis zum ersten Training in der Cloud. Getestet unter Ubuntu auf einem Laptop ohne NVIDIA-GPU.

Was dabei schiefgehen kann und warum, steht in [LEARNINGS.md](LEARNINGS.md).

**Inhalt**

1. [Software installieren](#1-software-installieren)
2. [Arme anschließen](#2-arme-anschließen)
3. [Motoren einrichten und kalibrieren](#3-motoren-einrichten-und-kalibrieren)
4. [Kameras](#4-kameras)
5. [Hugging Face einrichten](#5-hugging-face-einrichten)
6. [Training in der Cloud](#6-training-in-der-cloud)
7. [Wo liegt was?](#7-wo-liegt-was)

---

## 1. Software installieren

> **Python 3.12 verwenden, nicht 3.14.** Unter Python 3.14 stürzen `lerobot-train` und `lerobot-rollout` beim Einlesen der Argumente ab (`TypeError: str | None is not callable`), siehe [LEARNINGS.md](LEARNINGS.md#2-python-314-lerobot-train-und-lerobot-rollout-stürzen-sofort-ab).

### LeRobot

```bash
git clone https://github.com/huggingface/lerobot.git ~/Dev/lerobot
cd ~/Dev/lerobot
uv python pin 3.12
uv sync --locked --extra training --extra dataset --extra feetech --extra hardware
```

Test: `uv run lerobot-train --help` muss ohne Fehler eine lange Optionsliste zeigen.

### LeLab (Web-Oberfläche)

```bash
uv tool install --python 3.12 \
  --with-executables-from huggingface-hub \
  git+https://github.com/huggingface/leLab.git
lelab
```

`--with-executables-from huggingface-hub` installiert gleich das `hf`-Kommando mit. Bei einer späteren Neuinstallation mit `--force` dieselbe Option angeben, sonst verschwinden `hf` und `tiny-agents`.

**Im Alltag LeLab immer über das Startskript starten**, nicht direkt mit `lelab`:

```bash
~/Dev/SO-Arm101-Playground/setup/start-lelab.sh            # prüfen, reparieren, starten
~/Dev/SO-Arm101-Playground/setup/start-lelab.sh --update   # LeLab aktualisieren, dann starten
~/Dev/SO-Arm101-Playground/setup/start-lelab.sh --check    # nur prüfen, nichts ändern
```

Das Skript
- beendet nach Rückfrage ein schon laufendes LeLab. Ein alter Prozess hält sonst die Arme belegt und läuft mit veraltetem Code weiter.
- installiert LeLab neu, wenn es nicht unter Python 3.12 läuft. Dabei nimmt es nur das Python, das uv selbst verwaltet (`--managed-python`), und nie das Python aus Conda, das zuerst im PATH steht. Genau so war LeLab nach einem Update einmal auf Python 3.14 gelandet.
- prüft, dass `rustypot` (Motoren) und OpenCV (Kameras) da sind und `lerobot-rollout` seine Argumente einlesen kann.
- spielt den [Kamera-Patch](#4-kameras) ein, falls er fehlt oder veraltet ist.
- zeigt die angeschlossenen Kameras und Arme und warnt, wenn ein anderes Programm eine Kamera belegt.

---

## 2. Arme anschließen

Beide Arme per USB anschließen und die Ports herausfinden:

```bash
lerobot-find-port
```

Das Skript fragt, ein Kabel abzuziehen, und zeigt dann den passenden Port. Bei mir zurzeit: Follower `/dev/ttyACM1`, Leader `/dev/ttyACM0`. **Diese Nummern können sich nach dem Umstecken ändern.** Fest bleiben die Pfade unter `/dev/serial/by-id/`.

### Feste Gerätepfade hinterlegen

Die festen Pfade stehen in einer lokalen Datei außerhalb des Repos, weil sie Seriennummern enthalten:

```bash
mkdir -p ~/.config/so-arm101
cp ~/Dev/SO-Arm101-Playground/setup/devices.env.example ~/.config/so-arm101/devices.env
ls -l /dev/serial/by-id/ /dev/v4l/by-id/     # eigene Pfade anzeigen und in devices.env eintragen
```

[`rollout.sh`](../projects/01-gnomehat-sorter/scripts/rollout.sh) liest die Datei automatisch. Für die Befehle unten im selben Terminal einmal laden:

```bash
source ~/.config/so-arm101/devices.env
```

### Zugriffsrechte

Zugriffsrechte für den eigenen Benutzer dauerhaft einrichten (danach einmal ab- und wieder anmelden):

```bash
sudo usermod -aG dialout $USER
```

Nur für die aktuelle Sitzung geht auch `sudo chmod 666 "$FOLLOWER_PORT" "$LEADER_PORT"`.

---

## 3. Motoren einrichten und kalibrieren

### Motor-IDs vergeben (einmalig beim Zusammenbau)

```bash
lerobot-setup-motors --teleop.type=so101_leader  --teleop.port="$LEADER_PORT"
lerobot-setup-motors --robot.type=so101_follower --robot.port="$FOLLOWER_PORT"
```

### Kalibrieren

```bash
lerobot-calibrate --robot.type=so101_follower --robot.port="$FOLLOWER_PORT" --robot.id=<name>
lerobot-calibrate --teleop.type=so101_leader  --teleop.port="$LEADER_PORT" --teleop.id=<name>
```

**Die `id` ist wichtig.** Die Kalibrierung wird unter diesem Namen gespeichert (`~/.cache/huggingface/lerobot/calibration/…/<name>.json`). Aufnahme und Ausführung müssen **dieselbe `id`** verwenden. Sonst passt die Kalibrierung nicht, und der Arm greift systematisch daneben.

In LeLab lässt sich ein Roboter mit Ports, Kalibrierung und Kameras als Profil speichern (`~/.cache/huggingface/lerobot/robots/<name>.json`).

---

## 4. Kameras

Empfohlen sind 2 Kameras: eine **fest von oben** und eine **am Greifer**. Die Greiferkamera ist beim Zugreifen entscheidend, weil sie die letzten Zentimeter sieht.

Kameras finden:

```bash
lerobot-find-cameras opencv
```

### Kamera-Patch für LeLab

Auf Laptops mit Intel-Bildprozessor (IPU6/7, z. B. Lunar Lake) belegt der Bildprozessor Dutzende `/dev/video`-Nummern. USB-Kameras landen dann auf `/dev/video32` und höher. LeLab sucht nur auf 0–9 und findet sie nicht.

[`lelab-camera-patch/`](lelab-camera-patch/) ändert drei Dinge in LeLab:
- Es sucht auf allen `/dev/video*` und überspringt die Knoten des Bildprozessors.
- Es meldet Kameras unter dem Namen, den Firefox anzeigt. Seit LeLab-Commit `1dcaf42` nimmt LeLab den Namen, den Chrome anzeigt (bei mir `USB Camera` statt `USB 2.0 Camera: USB Camera`). Firefox findet die Kamera dann nicht mehr und zeigt „No browser match“.
- Es behält eine Kamera in der Liste, auch wenn die Vorschau im Browser sie gerade belegt. Sonst fehlt mal die eine, mal die andere Kamera.

```bash
./lelab-camera-patch/apply.sh            # einspielen (ersetzt eine ältere Patch-Version)
./lelab-camera-patch/apply.sh --status   # prüfen, ob die aktuelle Version drin ist
./lelab-camera-patch/apply.sh --revert   # zurücknehmen
```

Ein Update von LeLab überschreibt den Patch. `start-lelab.sh` spielt ihn bei jedem Start wieder ein, wenn er fehlt.

Tipps:
- Die Kamera oben **fest montieren**. Schon ein leicht verschobener Blickwinkel kann ein trainiertes Modell stören.
- **Gleiches Licht** bei Aufnahme und Ausführung, möglichst eine feste Lampe.
- Die Kamera-Nummern können sich nach dem Umstecken ändern. In LeLab vor jedem Einsatz prüfen. `rollout.sh` nutzt die festen Pfade aus `devices.env`: `CAMERA_1` ist die Kamera oben, `CAMERA_2` die am Greifer.

---

## 5. Hugging Face einrichten

1. Account auf https://huggingface.co anlegen.
2. Access Token mit **Write**-Recht erstellen: https://huggingface.co/settings/tokens
3. Einloggen:
   ```bash
   hf auth login
   hf auth whoami        # zeigt den eigenen Benutzernamen
   ```

> Ein Login per OAuth (Browser) hatte bei mir keine Schreibrechte. Hochladen schlug dann mit `403 Forbidden` fehl.

**Datensätze immer als `<hf-user>/<name>` benennen**, nicht `local/<name>`. Lokal liegen sie unter `~/.cache/huggingface/lerobot/<hf-user>/<name>`, und dieser Pfad ist gleichzeitig die Repo-ID auf dem Hub.

---

## 6. Training in der Cloud

Ohne NVIDIA-GPU lohnt sich lokales Training nicht. [Hugging Face Jobs](https://huggingface.co/docs/hub/jobs) vermietet GPUs pro Sekunde. Dafür muss auf dem HF-Account ein Zahlungsmittel oder Guthaben hinterlegt sein.

```bash
hf jobs hardware        # verfügbare Maschinen und Preise
```

`lerobot-train` startet das Training direkt in der Cloud, wenn man `--job.target` angibt:

```bash
cd ~/Dev/lerobot
uv run lerobot-train \
  --dataset.repo_id=<hf-user>/<dataset> \
  --dataset.image_transforms.enable=true \
  --policy.type=act \
  --policy.repo_id=<hf-user>/<policy-name> \
  --batch_size=8 --steps=<N> --save_freq=5000 --num_workers=10 \
  --job.target=a10g-large
```

- Ein nur lokal vorhandener Datensatz wird automatisch **privat** hochgeladen.
- Das fertige Modell landet im angegebenen Model-Repo.
- Logs ansehen: `hf jobs logs <job-id>`, abbrechen: `hf jobs cancel <job-id>`.

**Wie viele Steps?** `Steps ≈ Epochen × Frames ÷ Batch Size`, mit 5–10 Epochen. Beispiel: 29.426 Frames, Batch 8, 10 Epochen ergeben etwa 37.000 Steps.

**Welche Maschine?** Für ACT reicht eine A10G. Mit Bildaugmentierung ist `a10g-large` (12 CPU-Kerne) deutlich schneller und dadurch sogar billiger als `a10g-small` (4 Kerne), siehe [LEARNINGS.md](LEARNINGS.md#5-training-auf-a10g-small-zu-langsam). `cpu-basic` ist für Training unbrauchbar.

---

## 7. Wo liegt was?

| Pfad | Inhalt |
|---|---|
| `~/.cache/huggingface/lerobot/<user>/<dataset>/` | aufgenommene Datensätze |
| `~/.cache/huggingface/lerobot/calibration/` | Kalibrierungen, pro `id` eine Datei |
| `~/.cache/huggingface/lerobot/robots/` | Roboter-Profile aus LeLab (Ports, Kameras) |
| `~/.cache/huggingface/lerobot/inference_logs/` | Logs von LeLab beim Ausführen einer Policy |
| `~/.cache/huggingface/hub/` | von Hugging Face heruntergeladene Modelle |
| `~/.local/share/uv/tools/lelab/` | LeLab-Installation |
