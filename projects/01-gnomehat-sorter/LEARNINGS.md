# Learnings: Mützen-Sortierer

Was beim ersten Projekt mit dem Modell schiefging und wie ich es gelöst habe. Probleme mit Installation, Python-Version, Hugging Face und Cloud-Training sind nicht projektspezifisch und stehen in [setup/LEARNINGS.md](../../setup/LEARNINGS.md).

**Inhalt**

- Probleme mit dem Modell
  1. [Erstes Modell greift daneben: mehrdeutige Aufgabe](#1-erstes-modell-greift-daneben-mehrdeutige-aufgabe)
  2. [Zweites Modell greift 1–2 cm daneben: blindes Ausführen](#2-zweites-modell-greift-12-cm-daneben-blindes-ausführen)
  3. [Roboter wiederholt Fehlgriffe endlos: Recovery-Episoden](#3-roboter-wiederholt-fehlgriffe-endlos-recovery-episoden)
  4. [Ergebnis Iteration 3: gut in der Mitte, unsicher am Rand](#4-ergebnis-iteration-3-gut-in-der-mitte-unsicher-am-rand)
- [Datensatz-Design für die Farbsortierung](#datensatz-design-für-die-farbsortierung)
- [Kosten](#kosten)

---

## Probleme mit dem Modell

### 1. Erstes Modell greift daneben: mehrdeutige Aufgabe

**Setup:** 4 identische grüne Mützen in einem Haufen, pro Episode eine davon in die Box legen. 20 Episoden.

**Symptom:** Der Roboter greift meistens daneben, oft zwischen die Mützen.

**Ursachen:**

1. **Mehrdeutigkeit:** Bei 4 gleichen Mützen habe ich mal die linke, mal die rechte genommen. ACT lernt dann eine Art Mittelwert dieser Bewegungen, und der Greifer landet zwischen den Mützen.
2. **Zu wenig Daten:** 20 Episoden sind für ACT zu wenig.
3. **Anderes Licht:** Aufgenommen bei Tageslicht, getestet bei Kunstlicht am Abend.

**Lösung:** Erst die Aufgabe vereinfachen (1 Mütze pro Episode), Positionen systematisch verteilen (3×3-Raster, 5–6 Episoden pro Punkt, Mütze leicht verschoben und gedreht), dann 50 Episoden aufnehmen.

**Learning:** *Start small, then extend.* Erst eine eingeschränkte Version der Aufgabe zum Laufen bringen, dann eine Dimension nach der anderen erweitern.

---

### 2. Zweites Modell greift 1–2 cm daneben: blindes Ausführen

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

### 3. Roboter wiederholt Fehlgriffe endlos: Recovery-Episoden

**Symptom:** Nach einem Fehlgriff versucht der Roboter immer wieder an derselben falschen Stelle zu greifen.

**Ursache:** In den Trainingsdaten gab es **keinen einzigen Fehlgriff**, jeder Griff hat geklappt. Die Situation „Greifer zu, aber leer“ kannte das Modell nicht. Außerdem hat ACT kein Gedächtnis: Es sieht immer wieder fast dasselbe Bild und macht deshalb immer wieder dasselbe.

**Lösungsansatz: Recovery-Episoden** (etwa 10–15 % der Daten; im Sortier-Modell enthalten, erster Test siehe [Problem 4](#4-ergebnis-iteration-3-gut-in-der-mitte-unsicher-am-rand)):

1. **In der Reset-Phase** (wird nicht aufgezeichnet) den Arm per Leader in eine Fehlgriff-Position fahren: Greifer 1–2 cm neben der Mütze geschlossen. Reset-Zeit dafür auf etwa 20 s erhöhen.
2. **Episode startet:** Greifer öffnen, 2–3 cm anheben, über der Mütze ausrichten, kurz halten, greifen, ablegen.
3. Fehlerrichtung variieren (links, rechts, davor, dahinter, Greifer ganz oder halb zu), beide Farben.

**Wichtig:** Den Fehlgriff selbst **nicht** aufnehmen, sonst lernt das Modell das Danebengreifen.

Die Recovery-Episoden habe ich als eigenen Datensatz aufgenommen und danach mit den normalen Episoden zusammengeführt. So bleibt das Original erhalten, falls die Recovery-Daten schaden.

---

### 4. Ergebnis Iteration 3: gut in der Mitte, unsicher am Rand

**Test (13.12.2026):** Das Modell `act_gnomehat-sort-v1` lief in vier autonomen Läufen über LeLab, zusammen etwa 21 Minuten, Inferenz auf der CPU. Trainiert wurde es auf 60 normalen Episoden und 10 Recovery-Episoden, in denen ich die Korrektur nach einem Fehlgriff vorgemacht habe.

**Beobachtung:** Liegt die Mütze **in der Mitte** der Greif-Palette, greift und sortiert das Modell ordentlich. An den anderen Positionen klappt es noch nicht zuverlässig. Eine Erfolgsquote habe ich noch nicht gemessen.

**Vermutete Ursachen** (noch nicht geprüft):
- **Die Mitte ist am besten abgedeckt.** Laut Aufnahmeplan lagen etwa 30 % der Episoden dort, die vier Ecken teilen sich den Rest. Pro Ecke sind das nur rund 10 Episoden, verteilt auf zwei Farben.
- **Blindes Ausführen:** LeLab führt das Modell mit `n_action_steps=100` aus. Das Modell plant also nur alle gut 3 Sekunden neu. Weicht die Mütze von der Mitte ab, fällt eine kleine Ungenauigkeit beim Anfahren stärker ins Gewicht.
- **Stocken auf der CPU:** Ein einzelner Modell-Durchlauf brauchte bis zu 880 ms. In der Zeit steht der Arm still.

**Nächste Schritte zum Verfeinern**
1. **Erfolgsquote messen:** pro Position (Mitte und vier Ecken) und Farbe je 5 bis 10 Versuche, Ergebnis notieren. Ohne Zahlen lässt sich nicht sagen, ob ein neues Modell besser ist.
2. **Mit kürzerem Neuplanen testen:** `--policy.n_action_steps=30` über [`scripts/rollout.sh`](scripts/rollout.sh) statt LeLab. Das kostet kein neues Training.
3. **Gezielt nachlegen:** Episoden an den schwachen Positionen aufnehmen, als eigenen Datensatz, dann mit dem bisherigen zusammenführen und neu trainieren.

---

## Datensatz-Design für die Farbsortierung

Für die Farbsortierung (Iteration 3) habe ich die Learnings so umgesetzt. Die allgemeine Fassung steht in [setup/LEARNINGS.md](../../setup/LEARNINGS.md#grundregeln-für-datensätze).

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
