# Präsentation neu erzeugen

`build.py` erzeugt das Vortrags-PDF mit [reportlab](https://www.reportlab.com/).

```bash
cd projects/01-gnomehat-sorter/presentation/build
uv run --no-project --with reportlab --with pillow python build.py ../so101-imitation-learning-vortrag.pdf
```

- **Schriften:** Noto Sans und DejaVu Sans Mono (unter Ubuntu: `sudo apt install fonts-noto-core fonts-dejavu-core`)
- **`assets/`:** Fotos, Kamerabilder aus Episode 0 des Datensatzes und das Loss-Diagramm
- **Loss-Diagramm** neu zeichnen (`assets/loss.txt` = Schritt und Loss aus dem Trainingslog):
  `uv run --no-project --with matplotlib python chart.py`
- **Begriffserklärungen** in der Fußzeile jeder Folie stehen im Dictionary `GLOSS` in `build.py`.
