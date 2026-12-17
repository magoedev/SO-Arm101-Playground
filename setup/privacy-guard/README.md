# Datenschutz-Sperre

Dieses Repo ist öffentlich. Die Sperre bricht Commits und Pushes ab, sobald sie sensible Daten findet.

## Aktivieren

Einmal pro Klon, Git übernimmt Hooks aus Sicherheitsgründen nicht automatisch:

```bash
git config core.hooksPath .githooks
```

Benötigt wird nur Python ab 3.9. Ist `pdftotext` (Paket `poppler-utils`) installiert, wird auch der Text in PDFs geprüft.

## Was blockiert wird

| Bereich | Beispiele |
|---|---|
| Bilder | EXIF (GPS, Kamera, Datum), XMP, IPTC, Kommentare, angehängte Daten; auch in PDFs, Archiven und als Base64 |
| Videos (MP4, MOV) | Standort, Gerätedaten, Telemetriespuren; einzig der Spurname „Stereo“ ist erlaubt |
| Hardware | Seriennummern, Pfade unter `/dev/serial/by-id/`, MAC-Adressen |
| Dieser Rechner | exakte Seriennummern und MAC-Adressen der gerade angeschlossenen Geräte |
| Standort | Koordinaten, Kartenlinks, Straße mit Hausnummer, GPX/KML |
| Person | E-Mail, Telefon (+49), IBAN, Home-Pfade mit Benutzernamen, Autor in PDF, Office und 3MF |
| Zugänge | Tokens (Hugging Face, GitHub u. a.), private Schlüssel, Passwörter, `.env`, private IP-Adressen |
| Nicht prüfbar | unbekannte Binärformate (z. B. HEIC, MKV), verschlüsselte PDFs |

Schlägt die Prüfung selbst fehl, wird ebenfalls blockiert.

## Wann geprüft wird

1. **`pre-commit`** und **`commit-msg`**: vorgemerkte Dateien und die Commit-Nachricht.
2. **`pre-push`**: alle noch nicht übertragenen Commits. Das fängt auch Commits ab, die mit `--no-verify` entstanden sind.
3. **GitHub Actions**: die gesamte Historie. Das ist nur ein Alarm, denn dann sind die Daten schon öffentlich.

## Wenn etwas blockiert wird

- **Bildmetadaten:** `python3 setup/privacy-guard/check.py --strip foto.jpg`, dann `git add foto.jpg`. Das Bild wird nicht neu komprimiert, die Drehung bleibt erhalten.
- **Video:** `ffmpeg -i ein.mp4 -map 0:v -map 0:a? -map_metadata -1 -c copy aus.mp4`
- **HEIC oder andere Formate:** vorher in JPEG, PNG oder MP4 umwandeln.
- **Text:** durch einen Platzhalter wie `<SERIENNUMMER>` ersetzen.
- **Fund erst beim Push:** Der Wert steckt in einem älteren lokalen Commit. Diesen Commit korrigieren (`git rebase -i`), ein neuer Commit obendrauf reicht nicht.
- **Fehlalarm:** exakten Wert in [`allowlist.txt`](allowlist.txt) eintragen. Für Bildmetadaten, eigene Geräte und die Sperrliste geht das bewusst nicht.

## Eigene Begriffe sperren

Adresse, Namen, WLAN-Name oder Seriennummern nicht angeschlossener Geräte in `.git/info/privacy-denylist` eintragen, einen Begriff pro Zeile. Die Datei liegt in `.git/` und kann nicht committet werden.

## Grenzen

- **Sichtbare Bildinhalte** werden nicht erkannt: Typenschilder, Adressaufkleber, Gesichter, Bildschirme. Fotos vor dem Commit ansehen.
- Koordinaten in Reihen aus drei oder mehr Zahlen (z. B. mit Höhenangabe) werden nicht erkannt, sonst gäbe es Fehlalarme bei Gelenk- und Punktdaten.
- Name und E-Mail-Adresse des Git-Autors stehen in jedem Commit und werden nicht geprüft.
- `git push --no-verify` oder ein Klon ohne aktivierte Hooks umgeht die lokale Sperre. Git kann das nicht verhindern.
- Dateien, die nicht über Git laufen (z. B. Datensätze auf Hugging Face), sind nicht abgedeckt.

## Tests

```bash
python3 setup/privacy-guard/test_check.py
```
