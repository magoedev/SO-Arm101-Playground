# Projekt 01: Mützen-Sortierer

[← SO-Arm101 Playground](../../README.md)

Ein SO-101-Roboterarm lernt per Imitation Learning (ACT-Policy), kleine Strickmützen von einer Palette zu greifen und **nach Farbe zu sortieren**: grüne Mützen auf die eine Palette, rote auf die andere.

Das Projekt war mein erster Einstieg in [LeRobot](https://github.com/huggingface/lerobot). Was am Modell schiefging und wie ich es gelöst habe, steht in **[LEARNINGS.md](LEARNINGS.md)**. Stolpersteine bei Installation und Training stehen in **[setup/LEARNINGS.md](../../setup/LEARNINGS.md)**.

## Aufbau

| Komponente | Details |
|---|---|
| Roboter | SO-101 Follower + Leader (Teleoperation), Feetech-Servos |
| Kameras | 2× OpenCV/USB, 640×480 @ 30 fps: eine fest von oben (`camera_1`), eine am Greifer (`camera_2`) |
| Aufnahme-Software | [LeLab](https://github.com/huggingface/leLab) |
| Rechner | Laptop mit Intel Core Ultra (Lunar Lake), integrierte Intel Arc 140V, **keine NVIDIA-GPU** |
| Training | [Hugging Face Jobs](https://huggingface.co/docs/hub/jobs), Cloud-GPU, pro Sekunde abgerechnet |
| Inferenz | lokal auf der CPU |
| Policy | ACT (Action Chunking with Transformers), ResNet18-Backbone |

**Szene (finale Version):** drei kleine Holzpaletten nebeneinander. Die Mütze wird immer auf die **mittlere** Palette gelegt, der Roboter greift sie und legt sie auf die **obere** Palette (grün) oder die **untere** Palette (rot). Auf den Ziel-Paletten liegen ein paar feste „Deko“-Mützen der jeweiligen Farbe.

## Entwicklung in drei Iterationen

| # | Aufgabe | Episoden | Ergebnis |
|---|---|---|---|
| 1 | 4 grüne Mützen in eine Box legen | 20 | greift meist daneben |
| 2 | 1 grüne Mütze in die Box, Position im 3×3-Raster variiert | 50 | greift 1–2 cm daneben, wiederholt Fehlgriffe endlos |
| 3 | Grün/Rot nach Farbe sortieren, feste Greif-Palette, inkl. Recovery-Episoden | 60 + 10 | sortiert, wenn die Mütze in der Mitte liegt; muss weiter verfeinert werden |

### Stand nach dem ersten Test (13.12.2026)

Das Sortier-Modell [act_gnomehat-sort-v1](https://huggingface.co/magoedev/act_gnomehat-sort-v1) lief in vier autonomen Testläufen über LeLab, zusammen etwa 21 Minuten. Trainiert wurde es auch mit den Recovery-Episoden, also mit vorgemachten Korrekturen nach einem Fehlgriff.

- **Liegt die Mütze in der Mitte der Greif-Palette, ist das Ergebnis in Ordnung.** Das ist eine Beobachtung, keine gemessene Erfolgsquote.
- An den anderen Positionen auf der Palette klappt es noch nicht zuverlässig. Das Modell muss weiter verfeinert werden. Die nächsten Schritte stehen in [LEARNINGS.md](LEARNINGS.md#4-ergebnis-iteration-3-gut-in-der-mitte-unsicher-am-rand).

## Fotos und Videos

- [Sortieren im Test](media/sorter-testing.mp4) (Video, 73 s)
- [Korrektur nach einem Fehlgriff](media/error-recovery-working.mp4) (Video, 29 s)
- [Erste Versuche mit der Teleoperation](media/first-try-teleoperating.jpg) (Foto)

## Datensätze und Policies auf Hugging Face

### Datensätze

| Datensatz | Episoden | Frames | Inhalt |
|---|---|---|---|
| [magoedev/gnomehat-to-box-v1](https://huggingface.co/datasets/magoedev/gnomehat-to-box-v1) | 20 | 7.605 | Iteration 1: 4 Mützen → Box |
| [magoedev/gnomeha_to_box_v2_20261209_212815](https://huggingface.co/datasets/magoedev/gnomeha_to_box_v2_20261209_212815) | 50 | 19.543 | Iteration 2: 1 Mütze → Box, verteilte Positionen |
| [magoedev/gnomehat-sort-v1_20261210_165502](https://huggingface.co/datasets/magoedev/gnomehat-sort-v1_20261210_165502) | 60 | 24.559 | Iteration 3: Farbsortierung, normale Episoden |
| [magoedev/gnomehat-sort-recovery_20261210_172217](https://huggingface.co/datasets/magoedev/gnomehat-sort-recovery_20261210_172217) | 10 | – | Iteration 3: Recovery-Episoden (Korrektur nach Fehlgriff) |
| [magoedev/gnomehat-sort-build-v1](https://huggingface.co/datasets/magoedev/gnomehat-sort-build-v1) | 70 | 29.426 | Iteration 3: zusammengeführt (normal + Recovery), Trainingsgrundlage |

Die Datensätze lassen sich im [LeRobot Dataset Visualizer](https://huggingface.co/spaces/lerobot/visualize_dataset) ansehen.

### Policies (ACT)

| Policy | Trainiert auf | Steps | Hardware | Dauer | Final Loss |
|---|---|---|---|---|---|
| [magoedev/act_gnomehat-to-box-v1](https://huggingface.co/magoedev/act_gnomehat-to-box-v1) | gnomehat-to-box-v1 | 10.000 | a10g-small | 39 min | 0,185 |
| [magoedev/act_2026-12-09_20-49-18](https://huggingface.co/magoedev/act_2026-12-09_20-49-18) | gnomeha_to_box_v2 | 25.000 | t4-small | – | – |
| [magoedev/act_gnomehat-sort-v1](https://huggingface.co/magoedev/act_gnomehat-sort-v1) | gnomehat-sort-build-v1 | 40.000 | a10g-large | ~1 h 53 min | 0,110 |

Das letzte Modell wurde **mit Bildaugmentierung** trainiert (Helligkeit, Kontrast, Sättigung, Farbton, Schärfe).

## Befehle

Die Befehle, die ich verwendet habe, liegen in [`scripts/`](scripts/):

- [`scripts/train-hf-job.sh`](scripts/train-hf-job.sh): Training auf Hugging Face Jobs starten
- [`scripts/rollout.sh`](scripts/rollout.sh): trainierte Policy auf dem Roboter ausführen, mit häufigerem Neuplanen

LeLab selbst starte ich mit [`setup/start-lelab.sh`](../../setup/start-lelab.sh). Das Skript stellt Python 3.12 und den Kamera-Patch sicher.

## Voraussetzungen

Installation und Einrichtung wie in [setup/README.md](../../setup/README.md) beschrieben, insbesondere Python 3.12 und ein Hugging Face Token mit Schreibrecht.

## Präsentation

[presentation/so101-imitation-learning-vortrag.pdf](presentation/so101-imitation-learning-vortrag.pdf): Kurzvortrag (14 Folien) zu Hardware, Tools, Imitation Learning, dem Weg vom Datensatz zur Policy und einem Ausblick auf die Serie. Erzeugt mit [presentation/build/](presentation/build/).

## Links

- LeRobot: https://github.com/huggingface/lerobot
- LeLab: https://github.com/huggingface/leLab
- Hugging Face Jobs: https://huggingface.co/docs/hub/jobs
- „What makes a good dataset“: https://huggingface.co/blog/lerobot-datasets#what-makes-a-good-dataset
