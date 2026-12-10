# Learnings: Probleme und Lösungen

Was beim ersten LeRobot-Projekt mit dem SO-101 schiefging und wie ich es gelöst habe. Grob in der Reihenfolge, in der es aufgetreten ist.

**Inhalt**

- Technische Probleme
  1. [Upload zu Hugging Face: 403 Forbidden](#1-upload-zu-hugging-face-403-forbidden)
  2. [Python 3.14: lerobot-train stürzt sofort ab](#2-python-314-lerobot-train-stürzt-sofort-ab)
  3. [Keine NVIDIA-GPU: Training in der Cloud](#3-keine-nvidia-gpu-training-in-der-cloud)
  4. [LeLab: Training-Option fehlt, Datensatz landet unter local/](#4-lelab-einschränkungen)
  5. [Training mit Augmentierung auf a10g-small zu langsam](#5-training-mit-augmentierung-auf-a10g-small-zu-langsam)
- Probleme mit dem Modell
  6. [Erstes Modell greift daneben: mehrdeutige Aufgabe](#6-erstes-modell-greift-daneben-mehrdeutige-aufgabe)
  7. [Zweites Modell greift 1–2 cm daneben: blindes Ausführen](#7-zweites-modell-greift-12-cm-daneben-blindes-ausführen)
  8. [Roboter wiederholt Fehlgriffe endlos: Recovery-Episoden](#8-roboter-wiederholt-fehlgriffe-endlos-recovery-episoden)
- [Datensatz-Design: Was ich jetzt anders mache](#datensatz-design-was-ich-jetzt-anders-mache)
- [Kosten](#kosten)

---

## Technische Probleme

### 1. Upload zu Hugging Face: 403 Forbidden

**Symptom:** Beim Upload des aufgenommenen Datensatzes aus LeLab:

```
403 Forbidden: You don't have the rights to create a dataset
```

**Ursache:** Zwei Dinge kamen zusammen.

- Der Datensatz hatte die Repo-ID `local/gnomehat-to-box-v1_…`. Beim Hochladen versucht LeLab, ein Repo im Namespace `local` auf dem Hub anzulegen. Der gehört einem nicht.
- Der Login war per OAuth erfolgt, und dieser Login hatte keine Schreibrechte.

**Lösung:**

1. Den Datensatz lokal unter den eigenen Namespace kopieren:
   ```bash
   mkdir -p ~/.cache/huggingface/lerobot/<user>
   cp -r ~/.cache/huggingface/lerobot/local/<dataset> ~/.cache/huggingface/lerobot/<user>/<dataset>
   ```
2. Mit einem Access Token mit **Write**-Recht einloggen (https://huggingface.co/settings/tokens):
   ```bash
   hf auth logout
   hf auth login
   ```

**Learning:** Beim Aufnehmen gleich den Dataset-Namen als `<hf-user>/<name>` angeben. Lokal liegen Datensätze unter `~/.cache/huggingface/lerobot/<repo_id>`, und der Ordnerpfad *ist* die Repo-ID.

---

### 2. Python 3.14: lerobot-train stürzt sofort ab

**Symptom:** Sowohl `lerobot-train` als auch das Ausführen einer Policy in LeLab (`lerobot-rollout`) brechen ab, bevor irgendetwas passiert:

```
File ".../argparse.py", line 1549, in add_argument
    raise TypeError(f'{type_func!r} is not callable')
TypeError: str | None is not callable
```

**Ursache:** Unter Python 3.14 prüft `argparse` strenger. `draccus`, die Bibliothek, mit der LeRobot Kommandozeilen-Argumente einliest, übergibt Typen wie `str | None`, die das neue `argparse` ablehnt. Betroffen waren zwei Installationen: die LeRobot-Umgebung *und* LeLab, das als eigenes `uv tool` mit Python 3.14 installiert war.

**Lösung:** Beide Umgebungen auf Python 3.12 umstellen.

LeRobot-Repo:
```bash
cd ~/Dev/lerobot
uv python pin 3.12
uv sync --locked --extra training --extra dataset
```

LeLab:
```bash
uv tool install --python 3.12 --force \
  --with-executables-from huggingface-hub \
  git+https://github.com/huggingface/leLab.git
```

> **Achtung:** Mit `--with huggingface-hub` statt `--with-executables-from huggingface-hub` verschwinden bei der Neuinstallation die Befehle `hf` und `tiny-agents`.

**Learning:** Bei einem Absturz tief in `argparse`/`draccus` zuerst die Python-Version prüfen. Mit `lerobot-train --help` lässt sich schnell testen, ob das Einlesen der Argumente überhaupt funktioniert.

---

### 3. Keine NVIDIA-GPU: Training in der Cloud

**Situation:** Der Laptop hat nur eine integrierte Intel Arc 140V. PyTorch war als CUDA-Version installiert und lief daher nur auf der CPU.

**Optionen, die ich mir angesehen habe:**

| Option | Bewertung |
|---|---|
| CPU lokal | technisch möglich, aber viele Stunden für ein ACT-Training |
| Intel-GPU (`--policy.device=xpu`) | bräuchte eine spezielle PyTorch-Version, teilt sich den RAM, unklarer Nutzen |
| Google Colab | kostenlose T4, bricht lange Sitzungen aber gern ab |
| **Hugging Face Jobs** | **gewählt:** pro Sekunde abgerechnet, direkt aus `lerobot-train` heraus |

**Lösung:** `lerobot-train` mit `--job.target=<flavor>` startet das Training auf HF Jobs. Ein nur lokal vorhandener Datensatz wird automatisch privat hochgeladen, und das fertige Modell wird ins Model-Repo gepusht. Siehe [`scripts/train-hf-job.sh`](scripts/train-hf-job.sh).

```bash
hf jobs hardware                 # Flavors und Preise
hf jobs logs <job-id>            # Logs ansehen
hf jobs cancel <job-id>          # abbrechen
```

**Learning:** `cpu-basic` ist zwar fast kostenlos, für Training aber unbrauchbar (2 vCPUs, würde Tage dauern). Für ACT reicht eine A10G.

---

### 4. LeLab-Einschränkungen

Drei Dinge gingen in der LeLab-Oberfläche nicht oder anders als erwartet:

| Problem | Lösung |
|---|---|
| **Bildaugmentierung** lässt sich in der Oberfläche nicht einschalten | Training per Terminal mit `--dataset.image_transforms.enable=true` |
| **`n_action_steps`** lässt sich für ACT beim Ausführen nicht einstellen | `lerobot-rollout` per Terminal mit `--policy.n_action_steps=30`, siehe [Problem 7](#7-zweites-modell-greift-12-cm-daneben-blindes-ausführen) |
| Der **zusammengeführte Datensatz** landete unter `local/` statt unter dem eigenen Namespace | Ordner verschieben: `mv ~/.cache/huggingface/lerobot/local/<name> ~/.cache/huggingface/lerobot/<user>/<name>` |

Zur Verwechslungsgefahr: **„Use Automatic Mixed Precision“** in LeLab ist *keine* Augmentierung, sondern Rechnen mit 16 statt 32 Bit, um schneller zu sein. Für ACT nicht nötig.

---

### 5. Training mit Augmentierung auf a10g-small zu langsam

**Symptom:** Das Sortier-Training lief auf `a10g-small` nur mit **1,8 Steps/s**. Beim ersten Training ohne Augmentierung waren es 4,3. Geschätzt hätten 40.000 Steps etwa 6 h und 6 $ gekostet.

**Ursache:** In den Logs war `data_s: 0.29` (Warten auf Daten) größer als `updt_s: 0.25` (Rechnen auf der GPU). `a10g-small` hat nur 4 vCPUs, und die mussten AV1-Videos dekodieren *und* die Bilder augmentieren. Die GPU stand mehr als die Hälfte der Zeit still.

**Lösung:** Job abgebrochen und neu gestartet auf **`a10g-large`** (gleiche GPU, 12 statt 4 vCPUs) mit `--num_workers=10`:

| | a10g-small | a10g-large |
|---|---|---|
| Preis | 1,00 $/h | 1,50 $/h |
| `data_s` | 0,29 s | 0,002 s |
| Tempo | 1,8 Steps/s | 6,0 Steps/s |
| 40k Steps | ~6 h / ~6 $ | **~1 h 53 min / ~2,80 $** |

**Learning:** In den Trainings-Logs `data_s` und `updt_s` vergleichen. Ist `data_s` groß, ist die CPU der Engpass, nicht die GPU, und die größere Maschine ist dann schneller *und* billiger. Nachteil: Auf `a10g-large` stand der Job etwa 14 Minuten in der Warteschlange (`SCHEDULING`).

---

## Probleme mit dem Modell

### 6. Erstes Modell greift daneben: mehrdeutige Aufgabe

**Setup:** 4 identische grüne Mützen in einem Haufen, pro Episode eine davon in die Box legen. 20 Episoden.

**Symptom:** Der Roboter greift meistens daneben, oft zwischen die Mützen.

**Ursachen:**

1. **Mehrdeutigkeit:** Bei 4 gleichen Mützen habe ich mal die linke, mal die rechte genommen. ACT lernt dann eine Art Mittelwert dieser Bewegungen, und der Greifer landet zwischen den Mützen.
2. **Zu wenig Daten:** 20 Episoden sind für ACT zu wenig.
3. **Anderes Licht:** Aufgenommen bei Tageslicht, getestet bei Kunstlicht am Abend.

**Lösung:** Erst die Aufgabe vereinfachen (1 Mütze pro Episode), Positionen systematisch verteilen (3×3-Raster, 5–6 Episoden pro Punkt, Mütze leicht verschoben und gedreht), dann 50 Episoden aufnehmen.

**Learning:** *Start small, then extend.* Erst eine eingeschränkte Version der Aufgabe zum Laufen bringen, dann eine Dimension nach der anderen erweitern.

---

### 7. Zweites Modell greift 1–2 cm daneben: blindes Ausführen

**Setup:** 50 Episoden, 1 Mütze, 25.000 Steps.

**Symptom:** Der Roboter greift konstant 1–2 cm neben die Mütze.

**Ursache:** Das stand in den LeLab-Inferenz-Logs (`~/.cache/huggingface/lerobot/inference_logs/`) und in der Modell-Konfiguration:

- ACT war mit `n_action_steps=100` konfiguriert. Das Modell schaut einmal auf die Kamerabilder und führt dann **100 Schritte (> 3 s) blind** aus. Die Greifbewegung wird geplant, während der Arm noch weit weg ist, und unterwegs nicht korrigiert. Gerade wenn die Greiferkamera die Mütze gut sieht, schaut das Modell nicht hin.
- Die Inferenz lief auf der CPU, mit **250–300 ms** pro Durchlauf. Die Steuerschleife lief deshalb mit 16–27 Hz statt 30 Hz:
  ```
  Control loop is running slower (16.6 Hz) than the target FPS (30 Hz).
  ```

**Lösungsansatz** (Wirkung am Roboter noch nicht ausgewertet): Beim Ausführen `--policy.n_action_steps=30` setzen, ohne neu zu trainieren. Das Modell plant dann etwa jede Sekunde neu. Siehe [`scripts/rollout.sh`](scripts/rollout.sh). Nicht viel tiefer als 20 gehen: Jedes Neuplanen kostet auf der CPU etwa 250 ms, in denen der Arm kurz stockt.

**Was nicht geht:** Temporal Ensembling (`--policy.temporal_ensemble_coeff`) verlangt einen Modell-Durchlauf bei *jedem* Schritt, also 30 pro Sekunde. Bei 250 ms pro Durchlauf auf der CPU ist das unmöglich.

---

### 8. Roboter wiederholt Fehlgriffe endlos: Recovery-Episoden

**Symptom:** Nach einem Fehlgriff versucht der Roboter immer wieder an derselben falschen Stelle zu greifen.

**Ursache:** In den Trainingsdaten gab es **keinen einzigen Fehlgriff**, jeder Griff hat geklappt. Die Situation „Greifer zu, aber leer“ kannte das Modell nicht. Außerdem hat ACT kein Gedächtnis: Es sieht immer wieder fast dasselbe Bild und macht deshalb immer wieder dasselbe.

**Lösungsansatz: Recovery-Episoden** (etwa 10–15 % der Daten; im Sortier-Modell enthalten, Wirkung noch nicht ausgewertet):

1. **In der Reset-Phase** (wird nicht aufgezeichnet) den Arm per Leader in eine Fehlgriff-Position fahren: Greifer 1–2 cm neben der Mütze geschlossen. Reset-Zeit dafür auf etwa 20 s erhöhen.
2. **Episode startet:** Greifer öffnen, 2–3 cm anheben, über der Mütze ausrichten, kurz halten, greifen, ablegen.
3. Fehlerrichtung variieren (links, rechts, davor, dahinter, Greifer ganz oder halb zu), beide Farben.

**Wichtig:** Den Fehlgriff selbst **nicht** aufnehmen, sonst lernt das Modell das Danebengreifen.

Die Recovery-Episoden habe ich als eigenen Datensatz aufgenommen und danach mit den normalen Episoden zusammengeführt. So bleibt das Original erhalten, falls die Recovery-Daten schaden.

---

## Datensatz-Design: Was ich jetzt anders mache

Für die Farbsortierung (Iteration 3) habe ich die Learnings so umgesetzt:

**Szenario eng und eindeutig machen**
- **Feste Greif-Position:** Die Mütze liegt immer auf der mittleren Palette. Weil die Position konstant ist, *muss* das Modell die Farbe verwenden, um das Ziel zu wählen, und kann nicht aus Versehen eine Position lernen.
- **Eine Mütze pro Episode.** Mehrere gleichzeitig wären wieder mehrdeutig.
- **Paletten und Box mit Klebeband markieren.** Das Modell lernt „grün geht dorthin, wo die obere Palette steht“, nicht „grün geht zu den grünen Mützen“. Vertauscht man die Paletten, legt es trotzdem nach oben.

**Variation gezielt einbauen**
- 5 Positionen auf der mittleren Palette (10×10 cm): Mitte und vier Ecken, jeweils ±1–2 cm. Die Mitte etwa 30 % der Episoden, weil man dort bei der Präsentation hinlegt.
- **Jede Farbe an jeder Position gleich oft.** Sonst lernt das Modell die Position statt der Farbe.
- Ausrichtung der Mütze möglichst gleich lassen, mit leichter Drehung (±20°).

**Bedingungen konstant halten**
- **Rot und Grün in derselben Sitzung gemischt aufnehmen.** Bei getrennten Sitzungen (etwa heute grün, morgen rot) kann das Modell Lichtunterschiede statt der Farbe lernen.
- Deko-Mützen auf den Ziel-Paletten bleiben immer gleich, die abgelegte Mütze wird im Reset wieder weggenommen.
- Gleiches Licht bei Aufnahme und Präsentation, Kamera oben fest montiert.

**Faustregeln für Mengen**
- Steps ≈ Epochen × Frames ÷ Batch Size, mit 5–10 Epochen. Bei 29.426 Frames und Batch 8 waren das 40.000 Steps.
- In Etappen vorgehen: erst etwa 60 Episoden, trainieren, testen, dann gezielt dort nachlegen, wo es hakt.
- Die Task-Beschreibung ist für ACT egal, weil ACT keinen Text verwendet. Tippfehler darin schaden nicht, für Sprachmodelle wie SmolVLA aber schon.

---

## Kosten

Alle Trainings liefen auf Hugging Face Jobs. Die Beträge sind aus Laufzeit und Listenpreis geschätzt, nicht aus der Abrechnung.

| Training | Hardware | Dauer | ca. Kosten |
|---|---|---|---|
| act_gnomehat-to-box-v1 (10k Steps) | a10g-small (1,00 $/h) | 39 min | 0,65 $ |
| act_gnomehat-sort-v1, erster Versuch, abgebrochen | a10g-small | ~6 min | 0,10 $ |
| act_gnomehat-sort-v1 (40k Steps) | a10g-large (1,50 $/h) | ~1 h 53 min | 2,80 $ |
