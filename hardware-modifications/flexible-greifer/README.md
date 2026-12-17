# Flexibler Aufsteckfinger für den SO-101

Weicher TPU-Finger zum Aufstecken auf die bewegliche Originalbacke, dazu ein Polster für die feste Backe. Ausgelegt für Schoko-Dominosteine mit 27 mm Kantenlänge (Annahme).

**Stand:** am Rechner konstruiert und gegen die Original-STLs geprüft, **noch nicht gedruckt oder am Arm getestet.** Hintergrund: [Plan](PLAN.md).

![Vorschau](vorschau.png)

## Teile

| Datei | Material | Anzahl | Hinweis |
|---|---|---|---|
| [passprobe_huelse.stl](stl/passprobe_huelse.stl) | PETG | 1 | **zuerst drucken**, kurzes Stück der Hülse |
| [huelse.stl](stl/huelse.stl) | PETG | 1 | PLA geht auch, bricht an den Rastkanten aber leichter |
| [finger_mittel.stl](stl/finger_mittel.stl) | TPU 95A | 1 | Startvariante |
| [finger_weich.stl](stl/finger_weich.stl), [finger_fest.stl](stl/finger_fest.stl) | TPU 95A | nach Bedarf | passen in dieselbe Hülse |
| [polster.stl](stl/polster.stl) | TPU 95A | 1 | für die feste Backe |

Rechnerische Kraft bei 5 mm Eindrücken: weich 0,4 N, mittel 0,8 N, fest 1,1 N. Das Modell ist vereinfacht und die Steifigkeit von TPU 95A streut stark. Real kann die Kraft grob um den Faktor 1,5 bis 2 abweichen, deshalb mit der Küchenwaage nachmessen.

## Drucken (Kobra S1, 0,4-mm-Düse)

Alle Dateien liegen schon richtig auf dem Druckbett. **Nicht drehen, keine Stützen.**

| | Hülse, Passprobe | Finger | Polster |
|---|---|---|---|
| Schichthöhe | 0,2 mm | 0,2 mm | 0,2 mm |
| Wandlinien | 4 | 3 | 3 |
| Füllung | 40 % | 15 % | 15 % |
| Brim | nein | nein | ja, steht hoch |

- TPU von der externen Spule drucken, **nicht über den ACE Pro**, vorher trocknen, langsam drucken.
- In der Slicer-Vorschau prüfen, dass die dünnen Fingerwände durchgehend gefüllt sind (0,8 mm = 2 Linien, 1,2 mm = 3 Linien).

## Montage

1. **Passprobe** von der Greifseite her auf die bewegliche Backe drücken, etwa in deren Mitte. Sie soll hörbar oder spürbar einrasten und kaum wackeln. Zu eng oder zu locker: `SPIEL` in `build.py` um 0,1 ändern.
2. **Finger** seitlich in die offene Seite der Hülse schieben, bis er hinter den beiden kleinen Nasen einrastet.
3. **Hülse** von der Greifseite her aufdrücken. Sie sitzt zwischen den beiden Absätzen der Backe, der gewölbte Bogen zeigt zur Spitze.
4. **Sichern:** ein Stück Draht (1,0–1,4 mm) durch eines der beiden Löcher in Hülse und Backe stecken und die Enden umbiegen. Sind die Löcher der Backe zugedruckt, vorsichtig mit einem 1,5-mm-Bohrer freimachen oder stattdessen ein Gummiband um die Hülse legen.
5. **Polster** von der Spitze her auf die feste Backe schieben, dicke glatte Seite zur Greifseite.

Abbau in umgekehrter Reihenfolge.

## Vor dem ersten Greifen

- **Neu kalibrieren**, unter eigener `id` (z. B. `so-arm101-black-soft`). Finger und Polster berühren sich schon bei etwa 5–10° Öffnung. Dort liegt jetzt „zu“.
- **Drehmoment senken**, siehe Plan. Ist der Finger ganz zusammengedrückt, wirkt wieder die volle Motorkraft.
- Erst mit einem Stück Schaumstoff testen, dann mit Schokolade.
- Für Steine, die noch gegessen werden: Finger und Polster mit Frischhaltefolie überziehen.

## Anpassen

```bash
uv run build.py
```

Das Skript lädt die Originalbacken aus dem offiziellen Repo, erzeugt alle STLs neu und prüft auf Überschneidungen.

| Parameter | Wirkung |
|---|---|
| `OBJEKT` | Kantenlänge, für die die Kontaktfläche parallel steht |
| `SPIEL` | Sitz der Hülse auf der Backe |
| `SPIEL_SCHIENE` | Sitz des Fingers in der Hülse |
| `VARIANTEN` | Wandstärken, also die Härte des Fingers |
| `BAUCH` | Wölbung des Bogens, größer = weicher |
| `POLSTER_SPIEL` | Sitz des Polsters |

Die Originalgeometrie stammt aus [SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100) (Apache 2.0).
