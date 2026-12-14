# Allgemeine Learnings

Projektübergreifende Erkenntnisse: Stolpersteine bei Installation, Einrichtung und Training sowie Grundregeln für Datensätze. Projektspezifisches steht im jeweiligen Projektordner, z. B. [Mützen-Sortierer](../projects/01-gnomehat-sorter/LEARNINGS.md).

**Inhalt**

- Stolpersteine bei Installation und Training
  1. [Upload zu Hugging Face: 403 Forbidden](#1-upload-zu-hugging-face-403-forbidden)
  2. [Python 3.14: lerobot-train und lerobot-rollout stürzen sofort ab](#2-python-314-lerobot-train-und-lerobot-rollout-stürzen-sofort-ab)
  3. [Keine NVIDIA-GPU: Training in der Cloud](#3-keine-nvidia-gpu-training-in-der-cloud)
  4. [LeLab-Einschränkungen](#4-lelab-einschränkungen)
  5. [Training auf a10g-small zu langsam](#5-training-auf-a10g-small-zu-langsam)
  6. [Nach einem LeLab-Update geht nichts mehr](#6-nach-einem-lelab-update-geht-nichts-mehr)
- [Grundregeln für Datensätze](#grundregeln-für-datensätze)
- [Grundregeln für das Ausführen](#grundregeln-für-das-ausführen)

---

## Stolpersteine bei Installation und Training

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

### 2. Python 3.14: lerobot-train und lerobot-rollout stürzen sofort ab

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

**Lösung:** `lerobot-train` mit `--job.target=<flavor>` startet das Training auf HF Jobs. Ein nur lokal vorhandener Datensatz wird automatisch privat hochgeladen, und das fertige Modell wird ins Model-Repo gepusht. Beispiel: [`projects/01-gnomehat-sorter/scripts/train-hf-job.sh`](../projects/01-gnomehat-sorter/scripts/train-hf-job.sh).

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
| **`n_action_steps`** lässt sich für ACT beim Ausführen nicht einstellen | `lerobot-rollout` per Terminal mit `--policy.n_action_steps=30`, siehe [Mützen-Sortierer, Problem 2](../projects/01-gnomehat-sorter/LEARNINGS.md#2-zweites-modell-greift-12-cm-daneben-blindes-ausführen) |
| Der **zusammengeführte Datensatz** landete unter `local/` statt unter dem eigenen Namespace | Ordner verschieben: `mv ~/.cache/huggingface/lerobot/local/<name> ~/.cache/huggingface/lerobot/<user>/<name>` |

Zur Verwechslungsgefahr: **„Use Automatic Mixed Precision“** in LeLab ist *keine* Augmentierung, sondern Rechnen mit 16 statt 32 Bit, um schneller zu sein. Für ACT nicht nötig.

---

### 5. Training auf a10g-small zu langsam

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

### 6. Nach einem LeLab-Update geht nichts mehr

Am 13.12.2026 habe ich LeLab neu installiert, um es zu aktualisieren. Danach trat eine ganze Reihe von Fehlern auf:

| Symptom | Ursache | Lösung |
|---|---|---|
| `'rustypot' is required but not installed` beim Start der Teleoperation | LeLab wurde gestartet, während die Installation noch lief. Ob `rustypot` (die Bibliothek für die Motoren) vorhanden ist, prüft LeRobot nur einmal beim Start und merkt sich das Ergebnis. | LeLab neu starten. Nichts nachinstallieren. |
| Inferenz bricht sofort ab: `TypeError: str \| None is not callable` | `uv tool install` hat das erste Python im PATH genommen, nämlich Python 3.14 aus miniforge (Conda). Unter 3.14 stürzt der Argument-Parser von LeRobot ab, siehe [Stolperstein 2](#2-python-314-lerobot-train-und-lerobot-rollout-stürzen-sofort-ab). | Neu installieren mit `--managed-python --python 3.12`. Dann nimmt uv nur ein Python, das es selbst verwaltet. |
| USB-Kameras fehlen in LeLab | Das Update überschreibt den [Kamera-Patch](README.md#kamera-patch-für-lelab). | Patch erneut einspielen. |
| Eine Kamera zeigt „No browser match“, obwohl sie gefunden wird | LeLab meldet die Kameranamen seit Commit `1dcaf42` so, wie Chrome sie anzeigt (`USB Camera`). Firefox nennt dieselbe Kamera anders, deshalb findet die Vorschau sie nicht. | Kamera-Patch v2: LeLab meldet wieder den Namen, den der Kameratreiber liefert (`USB 2.0 Camera: USB Camera`). |
| Mal fehlt die eine, mal die andere Kamera | LeLab listet nur Kameras, die es selbst öffnen kann. Die Vorschau im Browser hält aber eine Kamera offen. | Kamera-Patch v2: Belegte Kameras bleiben in der Liste. |
| Leader und Follower vertauscht | Die Ports wählt man in der LeLab-Oberfläche. Nach dem Neustart standen sie falsch herum. | In der Oberfläche tauschen. Fest bleiben die Pfade unter `/dev/serial/by-id/`, die sich beim Umstecken nicht ändern. |
| `Failed to enable torque ... 'gripper' (motor ID 6): Operation timed out` | Der Greifermotor hat kurz nicht geantwortet, vermutlich ein Wackelkontakt. Eine Minute später ging es wieder. | Kabel zum Greifer und Stromversorgung prüfen. |

**Lösung für alles zusammen:** LeLab nur noch über [`start-lelab.sh`](start-lelab.sh) starten. Das Skript beendet ein altes LeLab, installiert bei falscher Python-Version neu, prüft die Pakete, spielt den Kamera-Patch ein und zeigt Kameras und Arme an.

**Learning:** Nach einem Update nicht einzeln reparieren, sondern einen Startweg haben, der den gewünschten Zustand jedes Mal prüft und herstellt. Und vor einem Update oder einer Neuinstallation das laufende Programm beenden.

---

## Grundregeln für Datensätze

Gesammelt aus dem [Mützen-Sortierer](../projects/01-gnomehat-sorter/LEARNINGS.md). Gelten für Imitation Learning mit ACT allgemein.

1. **Klein anfangen, dann erweitern.** Erst eine eingeschränkte Version der Aufgabe (ein Objekt, feste Stelle) zum Laufen bringen, dann eine Dimension nach der anderen erweitern: Positionen, Licht, Objekte.
2. **Aufgabe eindeutig machen.** Wenn mehrere gleiche Objekte daliegen und man mal das eine, mal das andere nimmt, lernt das Modell einen Mittelwert und greift dazwischen. Entweder ein Objekt pro Episode oder eine feste Reihenfolge.
3. **Variation systematisch statt zufällig.** Arbeitsfläche gedanklich in ein Raster teilen, pro Feld mehrere Episoden, Objekt jeweils leicht verschoben und gedreht. Wo keine Daten sind, greift das Modell daneben.
4. **Abkürzungen verhindern.** Das Modell nutzt jedes Merkmal, das mit dem Ziel korreliert. Was das Verhalten bestimmen soll (z. B. eine Farbe), darf nicht mit Position, Licht oder Aufnahme-Sitzung zusammenhängen. Varianten deshalb gemischt in einer Sitzung aufnehmen.
5. **Fehler mit vormachen.** 10–15 % Recovery-Episoden: In der Reset-Phase (nicht aufgezeichnet) in eine Fehlerposition fahren, dann in der Episode die Korrektur zeigen. Den Fehler selbst nicht aufnehmen.
6. **Gleichförmige, ruhige Demos.** Immer gleich anfahren, kurz über dem Objekt anhalten, dann greifen. Zögern und Korrigieren lernt das Modell mit.
7. **Bedingungen festnageln.** Licht, Kamera-Position und Ablageorte fixieren, bei Aufnahme und Vorführung gleich. Bildaugmentierung beim Training hilft gegen leichte Lichtunterschiede, ersetzt aber keine Aufnahmen bei anderem Licht.
8. **In Etappen.** Erst etwa 50–60 Episoden, trainieren, testen, dann gezielt dort nachlegen, wo es hakt.
9. **Mengen-Faustregel.** Steps ≈ Epochen × Frames ÷ Batch Size, mit 5–10 Epochen.
10. **Neue Episoden separat aufnehmen und zusammenführen.** So bleibt der Original-Datensatz erhalten, falls die neuen Daten schaden.

## Grundregeln für das Ausführen

- **`n_action_steps` reduzieren**, wenn das Modell ungenau greift. Mit dem ACT-Standardwert 100 führt es über 3 Sekunden blind aus. Mit 20–30 plant es etwa jede Sekunde neu und kann korrigieren.
- **Temporal Ensembling** (`--policy.temporal_ensemble_coeff`) braucht einen Modell-Durchlauf pro Schritt. Auf einer Laptop-CPU (≈ 250 ms pro Durchlauf) geht das nicht.
- **Logs lesen:** „Control loop is running slower than the target FPS“ heißt, dass die Inferenz zu langsam ist. Die LeLab-Logs liegen unter `~/.cache/huggingface/lerobot/inference_logs/`.
