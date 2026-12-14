# Roadmap: Schritt für Schritt zu Agentic Robotics

Der SO-101 Playground ist als Serie angelegt. Jedes Projekt macht den Roboter ein Stück selbstständiger, bis er eine Aufgabe als Ganzes übernimmt.

**Agentic Robotics** heißt: Ein Roboter bekommt ein Ziel, nicht eine Bewegungsabfolge. Er nimmt seine Umgebung wahr, plant die nötigen Schritte, führt sie aus, prüft das Ergebnis und korrigiert sich bei Fehlern. Der Mensch gibt das Ziel vor, setzt die Grenzen und greift nur noch ein, wenn es nötig ist.

Der Weg dorthin führt über einzelne Fähigkeiten, die aufeinander aufbauen: erst eine Bewegung können, dann erkennen, ob sie geklappt hat, dann bei Fehlern neu ansetzen, dann Sprache verstehen, dann planen, dann aus Erfahrung besser werden.

## Überblick

| # | Projekt | Robotik-Ziel | Was der Roboter selbstständig kann | Status |
|---|---|---|---|---|
| 01 | [Mützen-Sortierer](projects/01-gnomehat-sorter/) | Greifen und nach Farbe sortieren | **Ausführen:** eine gelernte Fertigkeit, Entscheidung nach Kamerabild | trainiert, Auswertung läuft |
| 02 | Erfolg erkennen | Prüfen, ob die Mütze richtig liegt | **Prüfen:** erkennt selbst, ob die Aufgabe gelungen ist | geplant |
| 03 | Fehler beheben | Nach einem Fehlgriff neu ansetzen | **Korrigieren:** erkennt Fehlschläge und versucht es erneut | geplant |
| 04 | Sprachsteuerung | „Leg die rote Mütze nach links“ | **Verstehen:** setzt einen Sprachbefehl in Bewegung um | geplant |
| 05 | Aufgaben planen | „Räum alle Mützen auf“ | **Planen:** zerlegt ein Ziel in Schritte und ruft Fertigkeiten auf | geplant |
| 06 | Aus Erfahrung lernen | Schwachstellen erkennen und nachtrainieren | **Lernen:** fordert gezielt neue Vorführungen an und wird besser | geplant |

Die Reihenfolge ist ein Vorschlag. Jeder Schritt baut auf den vorherigen auf.

Entwickelt wird die Serie mit Unterstützung eines KI-Coding-Assistenten (Claude Code). Er erklärt, wertet Protokolle aus, schreibt Code und Doku. Ziel der Serie ist aber der selbstständige Roboter, nicht der Assistent.

---

## 01 · Mützen-Sortierer (läuft, wird verfeinert)

**Fähigkeit:** Ausführen. Der Roboter führt eine per Imitation Learning gelernte Fertigkeit aus: Mütze greifen und nach Farbe ablegen. Die Entscheidung „wohin?“ trifft er allein anhand des Kamerabilds.

**Grenzen:** Er merkt nicht, ob es geklappt hat. Nach einem Fehlgriff greift er immer wieder an dieselbe Stelle. Ein Mensch muss jeden Durchlauf starten und beurteilen.

**Stand (13.12.2026):** Liegt die Mütze in der Mitte, sortiert das Modell ordentlich (beobachtet, nicht gemessen). An den anderen Positionen noch nicht zuverlässig. Nächste Schritte: Erfolgsquote pro Position messen, kürzer neu planen lassen, an schwachen Positionen Episoden nachlegen.

**Gelernt:** Datenqualität entscheidet. Siehe [Learnings](projects/01-gnomehat-sorter/LEARNINGS.md).

---

## 02 · Erfolg erkennen

**Ziel:** Der Roboter weiß, ob seine Aufgabe gelungen ist.

**Idee:** Nach jedem Durchlauf prüft er mit der Oberkamera, ob die Mütze auf der richtigen Palette liegt, per Farberkennung in festen Bildbereichen (OpenCV, eine Bildverarbeitungs-Bibliothek). Später auch während der Bewegung: Hält der Greifer etwas?

**Nebeneffekt:** Damit lässt sich eine objektive Erfolgsquote messen, z. B. um `n_action_steps` 100 gegen 30 oder verschiedene Checkpoints zu vergleichen.

**Fertig, wenn:** Der Roboter meldet nach 20 Durchläufen eine Erfolgsquote, die mit der menschlichen Beurteilung übereinstimmt.

---

## 03 · Fehler beheben

**Ziel:** Der Roboter erkennt einen Fehlschlag und setzt neu an, statt hängen zu bleiben.

**Idee:** Ein Kontroll-Ablauf um die gelernte Policy: ausführen → prüfen (aus 02) → bei Fehlschlag Arm in eine sichere Ausgangsposition fahren und erneut versuchen, höchstens N-mal. Dazu Recovery-Vorführungen im Datensatz, damit die Policy selbst aus Fehlerlagen herausfindet.

**Fertig, wenn:** Bei absichtlich verschobener Mütze bringt der Roboter die Aufgabe in den meisten Fällen nach höchstens drei Versuchen zu Ende und meldet sonst „nicht geschafft“.

---

## 04 · Sprachsteuerung

**Ziel:** Den Roboter per Satz steuern: „Leg die rote Mütze nach links.“

**Idee:** Ein VLA-Modell (Vision-Language-Action: versteht Bild und Sprache und gibt Bewegungen aus), z. B. SmolVLA aus LeRobot, auf denselben Daten nachtrainieren, mit unterschiedlichen Aufgabentexten pro Episode. Weil solche Modelle auf der Laptop-CPU zu langsam sind, läuft das Modell auf einer Cloud-GPU, und der Laptop schickt Beobachtungen über den LeRobot-Policy-Server (`lerobot-policy-server`).

**Offene Fragen:** Kosten für die GPU im Dauerbetrieb, Verzögerung über das Netzwerk.

**Fertig, wenn:** Zwei verschiedene Sprachbefehle führen bei derselben Mütze zu zwei verschiedenen, richtigen Ablageorten.

---

## 05 · Aufgaben planen

**Ziel:** Mehrschrittige Aufgaben, die keine einzelne Policy kann: „Räum alle Mützen auf“ oder „Sortiere, bis die mittlere Palette leer ist“.

**Idee:** Ein Sprachmodell (LLM, Large Language Model) dient als Planer. Es bekommt die Fähigkeiten des Roboters als Werkzeuge: „Szene anschauen“, „Mütze sortieren“ (ruft die trainierte Policy auf), „Ergebnis prüfen“ (aus 02). Angebunden über MCP (Model Context Protocol, ein Standard, über den KI-Modelle Werkzeuge aufrufen). Der Planer entscheidet, welche Fähigkeit als Nächstes dran ist, prüft das Ergebnis und plant neu.

**Sicherheit:** Arbeitsbereich und Geschwindigkeit begrenzen, Not-Aus griffbereit, jede Aktion protokollieren, keine Bewegung außerhalb der gelernten Fertigkeiten.

**Fertig, wenn:** Der Roboter räumt drei zufällig hingelegte Mützen auf einen einzigen Befehl hin nacheinander richtig auf.

---

## 06 · Aus Erfahrung lernen

**Ziel:** Der Roboter wird mit der Zeit besser, ohne dass der Mensch die Schwachstellen selbst suchen muss.

**Idee:** Der Roboter sammelt seine Fehlschläge (aus 02 und 03), wertet aus, wo sie gehäuft auftreten („rote Mützen unten rechts“), und erstellt daraus einen Aufnahmeplan. **Der Mensch nimmt die Vorführungen auf.** Danach wird nachtrainiert und das neue Modell mit dem alten verglichen. Übernommen wird es nur, wenn es besser ist.

**Fertig, wenn:** Eine komplette Runde (Fehler sammeln → Aufnahmeplan → Nachaufnahme → Training → Vergleich) läuft mit nur zwei menschlichen Eingriffen: Vorführen und Freigeben.

---

## Ideen für später

- **Datensatz-Analyse vor dem Training:** Lücken, Ausreißer und ungleiche Verteilungen automatisch finden.
- **Simulation:** Experimente ohne echten Arm. LeRobot bringt dafür kein fertiges SO-101-Modell mit. Prüfen, ob es ein Simulationsmodell des Arms gibt.
- **Mehrere Fertigkeiten:** z. B. Mütze und Würfel mit unterschiedlicher Greifbewegung, als Bibliothek für den Planer aus 05.
- **Andere Lernverfahren vergleichen:** z. B. Diffusion Policy gegen ACT auf denselben Daten.
- **Erklärvideo pro Projekt:** automatisch aus der Doku erzeugt.
