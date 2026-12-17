# SO-Arm101 Playground

Projektüberblick: @README.md

Vorhandene Hardware, Möglichkeiten und Grenzen: @hardware/README.md

- Bei der Planung neuer Projekte oder Umbauten vom Hardware-Inventar ausgehen und die passende Detaildatei in `hardware/` lesen. Zusätzlich nötige Anschaffungen ausdrücklich nennen. Filament kann beliebig bestellt werden und ist keine Einschränkung.
- Ändert sich die Hardware oder wird ein Wert gemessen, `hardware/` aktualisieren.
- Dokumentation auf Deutsch.

## Datenschutz (hart, ohne Ausnahme)

Dieses Repo ist **öffentlich**. Nie hineinschreiben oder committen: Seriennummern, MAC- und IP-Adressen, Standorte und Anschriften, Bild-, Video- und Autor-Metadaten, E-Mail-Adressen, Telefonnummern, Home-Pfade mit Benutzernamen, Tokens und Passwörter. In Doku Platzhalter wie `<SERIENNUMMER>` verwenden.

- Die Git-Hooks in `.githooks/` erzwingen das, Details: `setup/privacy-guard/README.md`. Vor dem ersten Commit prüfen, dass `git config core.hooksPath` den Wert `.githooks` liefert.
- Die Sperre nie umgehen: kein `--no-verify`, kein Ändern von `core.hooksPath`, kein Abschwächen der Regeln. Einträge in `allowlist.txt` nur nach ausdrücklicher Zustimmung des Nutzers.
- Neue Fotos und Videos vor dem Commit ansehen: Sichtbare Typenschilder, Adressen, Gesichter und Bildschirminhalte erkennt die Prüfung nicht.
