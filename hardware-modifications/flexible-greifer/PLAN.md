# Plan: flexible, abnehmbare Greiferfinger für den SO-101

**Stand:** 16.12.2026 · **Status:** Hülse, Finger und Polster konstruiert ([Dateien und Druckanleitung](README.md)), noch nicht gedruckt

**Ziel:** Empfindliche Gegenstände greifen, ohne sie zu zerdrücken. Der Finger gibt nach, ist 3D-druckbar und lässt sich auf den bestehenden Greifer stecken und wieder abnehmen.

## Rahmenbedingungen

| | |
|---|---|
| Gegenstand | z. B. Schoko-Dominosteine: angenommen ca. 2,5–3 cm Kantenlänge, 10–15 g, dünne Schokohülle (**nachmessen**) |
| Drucker | Anycubic Kobra S1: TPU ab Härte 95A, einfarbig, **nicht über den ACE Pro** |
| Motoren | Follower mit 12 V |
| Backen | unveränderte SO-101-Originalteile |
| Kamera | Standardhalterung am Handgelenk |

## Kurzfassung

- **Machbar, Aufwand gering bis mittel.** Fertige weiche Greifer für den SO-101 gibt es, sie ersetzen aber Originalteile. Eine Aufsteckversion habe ich nicht gefunden, die müssen wir selbst konstruieren.
- **Empfehlung:** weicher Finger aus TPU (gummiartiges Filament) auf einer Steckhülse, zuerst **nur auf der beweglichen Backe**. Auf die feste Backe kommt ein dünnes TPU-Polster.
- **Vorher ein billiger Test:** die fertige weiche Backe aus dem offiziellen Repo drucken. Sie zeigt mit einem einzigen Druckteil, ob TPU für unsere Gegenstände weich genug ist.
- **Aufwand für dich:** etwa 4 bis 7 Stunden Handarbeit, verteilt auf mehrere Tage wegen der Druckzeiten. Material unter 10 €, falls TPU noch fehlt rund 25 bis 35 € für eine Rolle.
- **Größter Folgeaufwand:** Vorhandene Policies passen nicht mehr zuverlässig. Für Aufgaben mit weichen Fingern braucht es neue Aufnahmen.

## Warum der Greifer heute zu fest drückt

Der Greifermotor regelt auf eine Position, nicht auf eine Kraft. Ist ein Gegenstand im Weg, drückt er weiter, bis zur Drehmomentgrenze. LeRobot setzt diese Grenze auf 50 %. An der Backenspitze (82 mm vom Drehpunkt) ergibt das rechnerisch:

| Grenze | Kraft an der Spitze (12-V-Motor, 30 kg·cm) |
|---|---|
| 50 % (LeRobot heute) | ca. 18 N (≈ 1,8 kg) |
| 20 % | ca. 7 N |
| 10 % | ca. 3,6 N |

Zum Vergleich: Ein Dominostein von 15 g braucht bei glatter Schokolade (Reibwert 0,3 angenommen) nur etwa 0,25 N pro Seite, mit doppelter Sicherheit 0,5 N. Der Greifer kann heute also rund das 35-Fache des Nötigen aufbringen.

Ein weicher Finger wirkt wie eine Feder: Schließt der Greifer ein paar Millimeter zu weit, verformt sich der Finger statt des Gegenstands. Dafür genügt **eine** weiche Seite, weil auf beide Seiten dieselbe Kraft wirkt.

**Grenze des Prinzips:** Ist der Finger ganz zusammengedrückt, kommt wieder die volle Motorkraft an. Deshalb gehört eine niedrigere Drehmomentgrenze als zweite Sicherung dazu (Phase 4). Allein reicht sie nicht: Selbst 10 % sind noch ein Mehrfaches des Nötigen, und der Motor muss seine eigene Reibung überwinden.

## Optionen

| | Lösung | Abnehmbar? | Aufwand | Bewertung |
|---|---|---|---|---|
| A | [Weiche Backe aus dem offiziellen Repo](https://github.com/TheRobotStudio/SO-ARM100/tree/main/Optional/Compliant_Gripper), TPU 95A | Nein, Backe wird umgeschraubt | sehr gering | **Als Vortest**, nur die bewegliche Backe |
| B | [XLeRobot-Finger](https://github.com/Vector-Wangel/XLeRobot/tree/main/hardware), TPU auf PLA-Basis | Nein, Basis ersetzt ein Originalteil | gering bis mittel | Rückfalllösung; Finger evtl. als Vorlage nutzbar |
| C | [Seeed Flexible Gripper](https://www.seeedstudio.com/SO-ARM-Pro101-Flexible-Gripper-3D-p-6990.html), 7,90 $ plus Versand | Wird verschraubt | gering | Für den „SO-ARM101 Pro“; Passung bei uns ungeklärt |
| **D** | **Eigene Steckhülse mit TPU-Finger** | **Ja** | mittel | **Empfohlen** |

Bei A gibt es auch die feste Seite in TPU. Davon rate ich ab: Das Teil trägt zugleich den Greifermotor, und der säße dann in einer weichen Halterung.

## Konstruktion (Option D)

![Konstruktion](vorschau.png)

1. **Hülse (PETG):** wird von der Greifseite her aufgedrückt und rastet über die hinteren Kanten der Backe. Längs sitzt sie zwischen zwei Absätzen der Originalbacke.
2. **Sicherung:** ein Stift durch die Backe. Beide Originalbacken haben laut CAD-Datei schon seitliche Durchgangslöcher, an der beweglichen Backe mit 1,5 mm Durchmesser alle 10 mm. Nichts muss gebohrt werden.
3. **Finger (TPU):** gerade Kontaktwand, hinten von einem Federbogen gestützt. Bei 27 mm Objektgröße steht die Backe rund 29° offen, deshalb wird der Finger zur Spitze hin dicker. Ein klassischer Fin-Ray-Finger wäre dort am dünnsten. Er wird seitlich in eine Schiene der Hülse geschoben, so lassen sich verschiedene Härten testen.
4. **Polster (TPU):** dünner Überzug für die feste Backe, für Reibung und gegen harte Kanten.

**Maße der beweglichen Originalbacke** (aus `Moving_Jaw_SO101.stl`, vor dem Druck am echten Teil nachmessen):

| Abstand vom Drehpunkt | Breite | Dicke |
|---|---|---|
| 30 mm | 19,7 mm | 15,2 mm |
| 45 mm | 16,6 mm | 13,6 mm |
| 60 mm | 14,6 mm | 11,7 mm |
| 75 mm | 10,3 mm | 8,4 mm |

**Härte des Fingers:** Weicheres TPU als 95A scheidet beim Kobra S1 aus, der Finger wird also nur über die Form weicher. Es gibt drei Varianten mit rechnerisch 0,4 / 0,8 / 1,1 N bei 5 mm Eindrücken (vereinfachtes Modell, Wandstärken 0,8 bis 1,6 mm).

**Speziell für Dominosteine:**

- **Kontaktfläche glatt und flächig**, mindestens 15 × 20 mm, ohne Riffelung. Riffeln drücken sich in die Schokolade und setzen sich zu.
- **Fingerspitze bündig mit der Backenspitze**, damit der Stein flach vom Tisch gegriffen werden kann.
- **Platz zwischen den Steinen:** Der weiche Finger ist an der Spitze rund 25 mm dick, dazu kommt die Originalbacke. Dicht an dicht liegende Steine lassen sich so nicht greifen, zum Start 5–6 cm Abstand lassen.
- **Hygiene:** Druckteile haben Rillen und sind nicht ohne Weiteres lebensmittelecht. Sollen die Steine noch gegessen werden, Finger und Polster mit Frischhaltefolie oder lebensmittelechten Fingerlingen überziehen und die Folie regelmäßig wechseln.
- **Wärme:** Schokolade kühl halten und nicht unter warmen Lampen aufnehmen. Weiche Schokolade klebt und verschmiert.

**Druck auf dem Kobra S1:** TPU von der externen Spule zuführen, ACE Pro laut [Anycubic-Anleitung](https://wiki.anycubic.com/de/fdm-3d-printer/kobra-s1-combo/tpu-printing-guide) abklemmen. Filament vorher trocknen, TPU-Profil verwenden, langsam drucken. Hülse aus PETG oder PLA separat drucken.

**Nachteile:**

- **Öffnung:** Finger und Polster berühren sich schon bei etwa 5–10° statt bei −10°. Das kostet 15 bis 20° Öffnungswinkel.
- **Parallel nur bei einer Größe:** Die Kontaktfläche steht genau bei 27 mm parallel. Bei anderen Größen liegt sie leicht schräg an.
- **Kleinteile:** Sehr dünne Dinge lassen sich schlechter greifen. Dominosteine sind dafür groß genug.
- **Kamera:** Die Halterung am Handgelenk bleibt unverändert, weil dort nichts getauscht wird. Der dickere Finger kann aber Sicht auf den Stein nehmen. Das prüfen wir am ersten Druck.

## Ablauf und Aufwand

Die Zeiten sind Schätzungen. „Claude“ heißt: Die Konstruktion entsteht als parametrisches Skript, Änderungen sind danach nur geänderte Zahlen.

| Phase | Was | Wer | Deine Zeit | Druckzeit |
|---|---|---|---|---|
| 0 | Backe und Dominostein messen, Stein wiegen, Kamerabild des Greifers speichern | du | 30 min | – |
| 1 | Vortest: `Compliant_Moving_Jaw_SO101.stl` drucken und anschrauben (13 cm³, ca. 16 g) | du | 1 h | 1–3 h |
| 2 | Hülse, Finger und Polster konstruieren, STL erzeugen | Claude | 15 min Prüfung | – |
| 3 | Kurzes Passstück drucken, anpassen, dann alles drucken; 2–3 Runden | du + Claude | 1,5–3 h | 5–10 h |
| 4 | Kalibrieren, Drehmoment begrenzen, Kraft messen | du + Claude | 1–1,5 h | – |
| 5 | Greiftest mit echten Gegenständen per Leader-Arm | du | 30–60 min | – |

**Entscheidung nach Phase 1:** Drückt die fertige Backe noch Dellen in die Dominosteine, starten wir in Phase 2 gleich mit der weicheren Form (Variante „weich“). Reicht sie dir und stört das Umschrauben nicht, kannst du hier aufhören.

## Software und Kalibrierung

- **Eigene Kalibrierung:** Mit den Fingern ist der Greifer früher „zu“. Den Follower deshalb unter eigener `id` kalibrieren, z. B. `so-arm101-black-soft`. Die bisherige Kalibrierung bleibt so für den Originalgreifer erhalten. Beim Wechsel neu kalibrieren bzw. die zur Bauform passende Kalibrierung laden und das Überschreiben der Motorwerte bestätigen.
- **„Zu“ bewusst festlegen:** Beim Kalibrieren den Finger nur leicht andrücken, nicht ganz zusammenpressen.
- **Drehmoment senken:** LeRobot schreibt beim Verbinden fest `Max_Torque_Limit = 500` für den Greifer (`so_follower.py`, `configure()`). Für die weichen Finger mit 150 (15 %) beginnen und so weit senken, wie der Greifer noch zuverlässig schließt. Das braucht einen kleinen Patch, ähnlich wie beim [LeLab-Kamera-Patch](../../setup/lelab-camera-patch/).
- **Policies:** Aussehen im Kamerabild und Greifposition ändern sich. Den Mützen-Sortierer weiter mit den Originalbacken betreiben. Für neue Aufgaben neue Datensätze aufnehmen und die Bauform im Namen vermerken.

## Fertig, wenn

Die Grenzwerte sind Vorschläge für Dominosteine.

- [ ] An- oder Abbau dauert unter 2 Minuten, ohne Änderung an Originalteilen.
- [ ] Nichts wackelt oder rutscht nach 50 Greifvorgängen.
- [ ] Bei 5 mm Eindrücken liegt die Kraft unter 1 N. Messen: Finger auf eine Küchenwaage drücken, 100 g ≈ 1 N.
- [ ] Bei ganz geschlossenem Leader-Griff bleibt der Dominostein ohne Riss und Delle, 10 von 10 Versuchen.
- [ ] Ein Dominostein wird 10 s gehalten und beim Schwenken des Arms nicht verloren, 10 von 10 Versuchen.

## Risiken

| Risiko | Gegenmaßnahme |
|---|---|
| TPU 95A ist zu steif | Variante „weich“, Bogen stärker wölben (`BAUCH`), dünner Schaumstoff unter der Folie |
| Finger kippt seitlich weg | Finger breiter machen (15–20 mm) |
| Hülse passt nicht wegen Drucktoleranz | Erst die Passprobe drucken, dann `SPIEL` anpassen (Start 0,25 mm) |
| Glatte Schokolade rutscht | Größere Kontaktfläche, griffigere Überzüge testen, erst zuletzt fester greifen |
| Schokolade schmilzt oder klebt am Finger | Kühl arbeiten, Überzug wechseln |
| Kamera sieht den Griff nicht | Finger schmaler, notfalls Kamera versetzen |

## Noch zu klären

1. Genaue Maße und Gewicht der Dominosteine.
2. Sollen die Steine nach dem Greifen noch gegessen werden? Dann ist der Überzug Pflicht.
3. Ist TPU 95A vorhanden?

## Nächster Schritt

Passprobe und `finger_mittel` drucken, siehe [Druckanleitung](README.md). Der Vortest aus Phase 1 ist damit optional, weil die eigene Konstruktion schon vorliegt.

## Quellen

- [Offizielles SO-ARM100/101-Repo](https://github.com/TheRobotStudio/SO-ARM100) (Apache 2.0): Originalteile, Motordaten, weiche Backe samt Druckhinweisen (TPU 95A, 20 % Füllung, mit Stützen)
- [XLeRobot-Hardware](https://github.com/Vector-Wangel/XLeRobot/tree/main/hardware): `SO101_soft_fin.stl`, `step/soft_gripper_finger.step`
- [Fin-Ray-Optimierung, arXiv 2606.03798](https://arxiv.org/abs/2606.03798): 1 mm Rippen, 10 mm Abstand (nur Abstract ausgewertet)
- [Anycubic: TPU auf dem Kobra S1](https://wiki.anycubic.com/de/fdm-3d-printer/kobra-s1-combo/tpu-printing-guide): mindestens 95A, ohne ACE Pro
