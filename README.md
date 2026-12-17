# SO-Arm101 Playground

Experimente mit dem [SO-101](https://github.com/TheRobotStudio/SO-ARM100)-Roboterarm und [LeRobot](https://github.com/huggingface/lerobot): Aufgaben per Teleoperation vormachen, Policies per Imitation Learning trainieren, auf dem echten Arm ausführen. Jedes Projekt dokumentiert, was funktioniert hat und was nicht.

## Projekte

| # | Projekt | Aufgabe | Policy | Status |
|---|---|---|---|---|
| 01 | [Mützen-Sortierer](projects/01-gnomehat-sorter/) | Strickmütze greifen und nach Farbe (grün/rot) auf Paletten sortieren | ACT | trainiert, Auswertung am Roboter läuft |

Die Projekte sind als Serie angelegt: Jedes macht den Roboter ein Stück selbstständiger, bis hin zu **Agentic Robotics**, also einem Roboter, der ein Ziel bekommt und es selbst plant, ausführt und überprüft. Die geplanten nächsten Schritte stehen in der **[ROADMAP.md](ROADMAP.md)**.

## Einrichtung und allgemeine Learnings

Alles, was nicht an ein einzelnes Projekt gebunden ist, steht in [`setup/`](setup/):

- [**setup/README.md**](setup/README.md): Installation und Einrichtung Schritt für Schritt: Arme, Kameras, LeRobot, LeLab, Hugging Face, Cloud-Training
- [**setup/LEARNINGS.md**](setup/LEARNINGS.md): projektübergreifende Learnings: Stolpersteine bei Installation und Training, Grundregeln für gute Datensätze
- [**setup/lelab-camera-patch/**](setup/lelab-camera-patch/): Patch, damit LeLab USB-Kameras auf `/dev/video10` und höher findet
- [**setup/privacy-guard/**](setup/privacy-guard/): Datenschutz-Sperre, die Commits mit sensiblen Daten blockiert. **Nach dem Klonen einmal aktivieren:** `git config core.hooksPath .githooks`

## Aufbau

| Komponente | Details |
|---|---|
| Roboter | SO-101 Follower + Leader (Teleoperation), Feetech STS3215-Servos |
| Kameras | 2× USB, 640×480 @ 30 fps: eine fest von oben, eine am Greifer |
| Rechner | Laptop mit Intel Lunar Lake (Arc 140V), Ubuntu, **keine NVIDIA-GPU** |
| Software | LeRobot, LeLab, Python 3.12 |
| Training | [Hugging Face Jobs](https://huggingface.co/docs/hub/jobs) (Cloud-GPU) |

Alle Geräte mit Eckdaten, Möglichkeiten und Grenzen: **[hardware/](hardware/)**

## Struktur

```
SO-Arm101-Playground/
├── README.md                  ← diese Übersicht
├── ROADMAP.md                 ← geplante Serie Richtung Agentic Robotics
├── CLAUDE.md                  ← Kontext für Claude Code
├── hardware/                  ← Inventar: was wir haben und was damit geht
├── hardware-modifications/    ← Umbauten: Pläne, Konstruktionsskripte, Druckdateien
├── setup/                     ← Installation, Einrichtung, allgemeine Learnings
│   ├── README.md
│   ├── LEARNINGS.md
│   ├── start-lelab.sh         ← LeLab prüfen und starten
│   ├── devices.env.example    ← Vorlage für feste Gerätepfade
│   ├── lelab-camera-patch/
│   └── privacy-guard/
└── projects/
    └── 01-gnomehat-sorter/    ← ein Ordner pro Projekt
        ├── README.md          ← Aufgabe, Iterationen, Datensätze, Policies
        ├── LEARNINGS.md       ← projektspezifische Probleme und Lösungen
        ├── scripts/           ← Trainings- und Ausführungsbefehle
        ├── media/             ← Fotos und Videos
        └── presentation/      ← Kurzvortrag (PDF)
```

Neue Projekte bekommen einen eigenen Ordner `projects/NN-name/` mit derselben Struktur.

## Datensätze und Modelle

Alle Datensätze und Policies liegen öffentlich auf Hugging Face: https://huggingface.co/magoedev
