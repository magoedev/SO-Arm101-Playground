# Hardware-Inventar

Was wir haben, was damit geht und wo die Grenzen liegen. Vor der Planung eines neuen Projekts zuerst hier nachsehen.

**Stand:** 16.12.2026

## Inventar

| Gerät | Rolle | Wichtigste Eckdaten | Details |
|---|---|---|---|
| Dell Pro 14 Premium | Steuerung, Aufnahme, Inferenz | Core Ultra 7 268V, 32 GB RAM, Intel Arc 140V, **keine NVIDIA-GPU** | [notebook.md](notebook.md) |
| SO-ARM101 Leader + Follower | Vormachen und Ausführen | 5 Gelenke + Greifer, Follower 12 V, Leader 5 V | [so-arm101.md](so-arm101.md) |
| 2 USB-Kameras | Sicht von oben und am Greifer | genutzt mit 640×480 @ 30 fps, kein Tiefenbild | [kameras.md](kameras.md) |
| Anycubic Kobra S1 mit ACE Pro | Eigene Teile drucken | 250×250×250 mm, 0,4-mm-Düse, bis 4 Farben, PLA bis ASA, TPU ab 95A | [anycubic-kobra-s1.md](anycubic-kobra-s1.md) |

Nicht im Haus, aber verfügbar: Cloud-GPUs über [Hugging Face Jobs](../setup/README.md#6-training-in-der-cloud).

## Was ist möglich?

| Vorhaben | Geht? | Warum / Bedingung |
|---|---|---|
| Kleine, leichte Dinge greifen und ablegen | ✅ | erprobt mit Strickmützen |
| Per Leader-Arm vormachen und aufnehmen | ✅ | erprobt, 2 Kameras @ 30 fps |
| ACT-Policy lokal ausführen | ✅ mit Einschränkung | CPU braucht 250–300 ms pro Durchlauf, vereinzelt bis 880 ms; der Arm stockt beim Neuplanen |
| Klassische Bildverarbeitung (OpenCV, Farberkennung) | ✅ | läuft problemlos auf der CPU |
| Halterungen, Paletten, Greiferteile, Vorrichtungen drucken | ✅ | bis 250 mm Kantenlänge; größere Teile teilen |
| Mehrfarbig drucken (z. B. Markierungen, Beschriftung, Farbcodes) | ✅ | bis 4 Filamente über den ACE Pro, nicht mit TPU |
| Nachgiebige Greiferfinger | 🟡 konstruiert, noch nicht gedruckt | TPU ab 95A, weicher nur über die Form; siehe [Flexibler Greifer](../hardware-modifications/flexible-greifer/README.md) |
| Empfindliches greifen | 🟡 | Greifer regelt Position, nicht Kraft; braucht weiche Finger und niedrigere Drehmomentgrenze |
| Sprachsteuerung mit VLA-Modell (z. B. SmolVLA) | 🟡 | lokal voraussichtlich zu langsam, GPU-Server in der Cloud nötig |
| Inferenz auf Intel-GPU oder NPU | 🟡 ungetestet | Hardware da, Software nicht eingerichtet |
| Training lokal | ❌ | keine NVIDIA-GPU, stattdessen Cloud |
| Schwere Gegenstände | ❌ | Händlerangabe ca. 500 g, bei ausgestrecktem Arm weniger |
| Zweihändige Aufgaben | ❌ | nur ein Follower |
| Tiefe oder Kraft direkt messen | ❌ | keine Tiefenkamera, kein Kraftsensor; nur Motorlast als grober Hinweis |
| Mobil arbeiten | ❌ | Arm steht fest, beide Arme brauchen ein Netzteil |

✅ erprobt oder unkritisch · 🟡 möglich, aber offen oder mit Zusatzaufwand · ❌ mit diesem Bestand nicht

## Engpässe bei der Planung

1. **Rechenleistung:** Alles über ACT-Größe braucht die Cloud. Training kostet Geld (Sortierer: ca. 2,80 $ pro Lauf), Inferenz aus der Cloud kostet zusätzlich Zeit übers Netz.
2. **Greifkraft:** Der Greifer drückt eher zu fest als zu schwach.
3. **Änderungen am Greifer oder an den Kameras** machen vorhandene Datensätze und Policies unzuverlässig. Umbauten vor der Aufnahme abschließen.
4. **Druck als Stärke:** Eine passende Vorrichtung ist oft billiger als eine robustere Policy.

## Noch zu klären

- [ ] Follower: maximale Öffnung des Greifers, nutzbare Reichweite und Traglast messen.
- [ ] Wiederholgenauigkeit: gleiche Position 10-mal anfahren, Abweichung messen.
- [ ] Werkzeug und Messmittel: Messschieber, Waage, Lampe mit fester Position?

## Pflege

- Pro Gerät eine Datei, dazu je eine Zeile unter „Inventar“. Bei neuer Hardware auch „Was ist möglich?“ prüfen.
- Herkunft der Werte kennzeichnen: **gemessen**, **Hersteller**, **Händler** oder **berechnet**. Unbekanntes unter „Noch zu klären“ eintragen, nicht schätzen.
- Filament ist Verbrauchsmaterial und gehört nicht ins Inventar. Es wird je Projekt bestellt, bei der Planung zählt nur, was der Drucker verarbeiten kann.
- Umbauten werden in [`hardware-modifications/`](../hardware-modifications/) geplant. Ist ein Umbau fertig, hier den neuen Zustand eintragen.
