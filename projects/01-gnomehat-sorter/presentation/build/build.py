"""Build the 16:9 slide deck PDF with reportlab."""

import sys
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import HexColor, white
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent
OUT = Path(sys.argv[1])
ASSETS = HERE / "assets"
PHOTO_TASK = ASSETS / "photo-task.jpg"
PHOTO_ROBOT = ASSETS / "photo-robot.jpg"

pdfmetrics.registerFont(TTFont("Sans", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Mono", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))

W, H = 960, 540
M = 48  # outer margin
TEXT = HexColor("#1a1a1a")
MUTED = HexColor("#5c5c5c")
ACCENT = HexColor("#257de0")
PANEL = HexColor("#f2f5f9")
RULE = HexColor("#d9dee5")
GREEN = HexColor("#2e7d32")
RED = HexColor("#c62828")

TOTAL = 14


def img(path, max_px=1600):
    im = Image.open(path)
    im = im.convert("RGB")
    im.thumbnail((max_px, max_px))
    return ImageReader(im), im.size


def jpeg(im):
    import io

    if im.mode != "RGB":
        return ImageReader(im)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    buf.seek(0)
    return ImageReader(buf)


def draw_image(c, path, x, y, w, h, crop_to_fill=False, max_px=1600):
    """Fit (or fill+crop) an image into the box (x, y, w, h)."""
    im = Image.open(path).convert("RGB")
    if crop_to_fill:
        r_box = w / h
        iw, ih = im.size
        if iw / ih > r_box:
            nw = int(ih * r_box)
            im = im.crop(((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih))
        else:
            nh = int(iw / r_box)
            im = im.crop((0, (ih - nh) // 2, iw, (ih - nh) // 2 + nh))
        im.thumbnail((max_px, max_px))
        c.drawImage(jpeg(im), x, y, w, h)
        return x, y, w, h
    im.thumbnail((max_px, max_px))
    iw, ih = im.size
    s = min(w / iw, h / ih)
    dw, dh = iw * s, ih * s
    dx, dy = x + (w - dw) / 2, y + (h - dh) / 2
    c.drawImage(jpeg(im), dx, dy, dw, dh)
    return dx, dy, dw, dh


def wrap(text, font, size, width):
    words, lines, cur = text.split(" "), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if pdfmetrics.stringWidth(t, font, size) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def para(c, text, x, y, width, size=15, font="Sans", color=TEXT, leading=None):
    """Draw wrapped text with top-left at (x, y). Returns the y below the text."""
    leading = leading or size * 1.35
    c.setFont(font, size)
    c.setFillColor(color)
    for line in wrap(text, font, size, width):
        y -= leading
        c.drawString(x, y + leading - size, line)
    return y


def bullets(c, items, x, y, width, size=15, gap=8, color=TEXT, dot=ACCENT):
    for it in items:
        bold = None
        if isinstance(it, tuple):
            bold, it = it
        c.setFillColor(dot)
        c.circle(x + 3, y - size * 0.62, 2.6, stroke=0, fill=1)
        tx = x + 16
        if bold:
            c.setFont("Sans-Bold", size)
            c.setFillColor(color)
            c.drawString(tx, y - size, bold)
            y -= size * 1.35
            y = para(c, it, tx, y, width - 16, size=size - 1, color=MUTED)
        else:
            y = para(c, it, tx, y, width - 16, size=size, color=color)
        y -= gap
    return y


def header(c, title, kicker=None):
    c.setFillColor(white)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    y = H - M
    if kicker:
        c.setFont("Sans-Bold", 11)
        c.setFillColor(ACCENT)
        c.drawString(M, y - 11, kicker.upper())
        y -= 20
    c.setFont("Sans-Bold", 28)
    c.setFillColor(TEXT)
    c.drawString(M, y - 28, title)
    return y - 28 - 26


GLOSS = {
    1: [("Imitation Learning", "Lernen durch Nachahmen"), ("Policy", "gelerntes Steuerungsmodell: Beobachtung rein, Bewegung raus"),
        ("SO-101", "Modellname eines frei verfügbaren Roboterarms"), ("LeRobot", "Software-Bibliothek von Hugging Face für Roboter-Lernen")],
    2: [("Demonstration", "Vorführung der Aufgabe durch einen Menschen"), ("neuronales Netz", "lernendes Rechenmodell aus vielen verknüpften Rechenschichten")],
    3: [("Follower / Leader", "folgender / führender Arm"), ("Servo", "Elektromotor, der eine Sollposition anfährt"),
        ("USB", "Universal Serial Bus"), ("fps", "frames per second, Bilder pro Sekunde"),
        ("GPU", "Graphics Processing Unit, Grafikprozessor"), ("CPU", "Central Processing Unit, Hauptprozessor"),
        ("NVIDIA", "Grafikkarten-Hersteller; A10G ist ein Modell davon"), ("GB", "Gigabyte"), ("Cloud", "gemietete Rechner im Internet"),
        ("Open Source", "quelloffen, frei nutzbar"), ("Feetech STS3215", "Servo-Modell"), ("3D-Drucker", "Gerät, das Bauteile schichtweise aus Kunststoff aufbaut")],
    4: [("Open Source", "quelloffen, frei nutzbar"), ("PyTorch", "Python-Bibliothek für neuronale Netze"),
        ("ACT", "Action Chunking with Transformers"), ("CLI", "Command Line Interface, Kommandozeile"),
        ("Teleoperation", "Fernsteuerung, hier über den Leader-Arm"), ("Episode", "eine aufgezeichnete Vorführung"),
        ("Repository", "versionierte Projektablage"), ("Hub", "zentrale Online-Ablage"), ("Jobs", "gemietete Rechenaufträge"),
        ("GPU", "Graphics Processing Unit, Grafikprozessor"), ("Policy", "gelerntes Steuerungsmodell")],
    5: [("Imitation Learning", "Lernen durch Nachahmen"), ("Supervised Learning", "überwachtes Lernen mit vorgegebenen Soll-Ausgaben"),
        ("π(a | o)", "Policy: welche Aktion a bei Beobachtung o"), ("Teleoperation", "Fernsteuerung über den Leader-Arm"), ("LLM", "Large Language Model, großes Sprachmodell"),
        ("Supervised Fine-Tuning", "Nachtrainieren mit vorgegebenen Beispielantworten"), ("Label", "Soll-Ausgabe eines Trainingsbeispiels"),
        ("Token", "Wort oder Wortteil"), ("Reward", "Belohnungssignal beim bestärkenden Lernen"), ("Trial-and-Error", "Versuch und Irrtum")],
    6: [("Recovery-Demo", "Korrektur-Vorführung nach einem Fehler"), ("Demo", "Vorführung"),
        ("ACT", "Action Chunking with Transformers, unser Modelltyp"),
        ("CVAE", "Conditional Variational Autoencoder: Netzteil, das zu Beginn eine Variante auswählt")],
    7: [("Episode", "eine aufgezeichnete Vorführung"), ("Leader / Follower", "führender / folgender Arm"), ("Frame", "Einzelbild bzw. ein gespeicherter Zeitpunkt"), ("Parquet", "Dateiformat für Tabellen"),
        ("AV1", "AOMedia Video 1, Videoformat"), ("Hugging Face Hub", "Online-Plattform für Datensätze und Modelle")],
    8: [("ACT", "Action Chunking with Transformers"), ("Transformer", "Netzarchitektur mit Aufmerksamkeitsmechanismus, wie in Sprachmodellen"),
        ("ResNet18", "Bilderkennungsnetz mit 18 Schichten"), ("ImageNet", "große Bilddatenbank zum Vortrainieren"),
        ("Encoder / Decoder", "verdichtet die Eingaben / erzeugt die Ausgabe"), ("Layer", "Schicht"), ("d", "Breite der internen Vektoren"),
        ("dim", "Dimensionen"), ("L1", "mittlerer absoluter Abstand"), ("KL", "Kullback-Leibler-Divergenz, Abstandsmaß zwischen Verteilungen"),
        ("CVAE", "Conditional Variational Autoencoder"), ("GPU / CPU", "Grafik- / Hauptprozessor")],
    9: [("HF", "Hugging Face"), ("GPU", "Graphics Processing Unit, Grafikprozessor"), ("CPU", "Central Processing Unit, Hauptprozessor"), ("Step", "ein Trainingsschritt"), ("Batch", "Beispiele pro Schritt"), ("Epoche", "einmal durch alle Daten"),
        ("Bildaugmentierung", "zufällige Bildveränderung im Training"), ("AdamW", "Optimierungsverfahren"), ("1e-5", "0,00001"),
        ("a10g-large", "Cloud-Maschinentyp mit A10G-Grafikprozessor"), ("Loss", "Fehlermaß, siehe nächste Folie"), ("log", "logarithmische Achse")],
    10: [("Batch", "Beispiele pro Schritt"), ("Bildaugmentierung", "zufällige Bildveränderung im Training"),
         ("Loss", "Fehlermaß: Abweichung der Vorhersage von der Vorführung"), ("Gewichte", "die lernbaren Zahlen im Netz"),
         ("AdamW", "Optimierungsverfahren, das die Gewichte anpasst")],
    11: [("Inferenz", "Ausführen des fertigen Modells"), ("CPU", "Central Processing Unit, Hauptprozessor"), ("ms", "Millisekunden"),
         ("Servo", "Elektromotor, der eine Sollposition anfährt"),
         ("Chunk", "Block von Aktionen"), ("n_action_steps", "Schritte, die ausgeführt werden, bevor neu geplant wird")],
    12: [("Demo", "Vorführung"), ("Recovery", "Korrektur nach einem Fehler"), ("Episode", "eine aufgezeichnete Vorführung"),
         ("Cloud", "gemietete Rechner im Internet"), ("Loss", "Fehlermaß im Training")],
    13: [("Agentic Robotics", "Roboter bekommt ein Ziel und plant, handelt und prüft selbstständig"),
         ("VLA", "Vision-Language-Action, Modell aus Bild + Sprache zu Bewegung"),
         ("LLM", "Large Language Model, großes Sprachmodell"),
         ("Fertigkeit", "einzelne gelernte Bewegungsaufgabe, z. B. „Mütze sortieren“")],
    14: [("ACT", "Action Chunking with Transformers"), ("GitHub", "Online-Plattform für Software-Projekte"), ("Policy", "gelerntes Steuerungsmodell")],
}


def glossary(c, n):
    items = GLOSS.get(n)
    if not items:
        return
    size, lead, maxw = 8.5, 11.5, W - 2 * M
    sep = "   ·   "
    lines, cur, curw = [], [], 0
    for t, d in items:
        w = pdfmetrics.stringWidth(t + ": ", "Sans-Bold", size) + pdfmetrics.stringWidth(d, "Sans", size)
        add = w + (pdfmetrics.stringWidth(sep, "Sans", size) if cur else 0)
        if cur and curw + add > maxw:
            lines.append(cur)
            cur, curw = [], 0
            add = w
        cur.append((t, d))
        curw += add
    if cur:
        lines.append(cur)
    y = 34 + (len(lines) - 1) * lead
    c.setStrokeColor(RULE)
    c.setLineWidth(0.6)
    c.line(M, y + lead + 1, W - M, y + lead + 1)
    for ln in lines:
        x = M
        for i, (t, d) in enumerate(ln):
            if i:
                c.setFont("Sans", size)
                c.setFillColor(RULE)
                c.drawString(x, y, sep)
                x += pdfmetrics.stringWidth(sep, "Sans", size)
            c.setFont("Sans-Bold", size)
            c.setFillColor(TEXT)
            c.drawString(x, y, t + ": ")
            x += pdfmetrics.stringWidth(t + ": ", "Sans-Bold", size)
            c.setFont("Sans", size)
            c.setFillColor(MUTED)
            c.drawString(x, y, d)
            x += pdfmetrics.stringWidth(d, "Sans", size)
        y -= lead


def footer(c, n):
    glossary(c, n)
    c.setFont("Sans", 8)
    c.setFillColor(MUTED)
    c.drawString(M, 14, "SO-101 Mützen-Sortierer · Imitation Learning mit LeRobot")
    c.drawRightString(W - M, 14, f"{n} / {TOTAL}")


def box(c, x, y, w, h, title, sub=None, fill=PANEL, stroke=RULE, tcolor=TEXT, size=13):
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(1)
    c.roundRect(x, y, w, h, 8, stroke=1, fill=1)
    c.setFillColor(tcolor)
    lines = wrap(title, "Sans-Bold", size, w - 16)
    sub_lines = wrap(sub, "Sans", size - 2.5, w - 16) if sub else []
    total = len(lines) * size * 1.25 + len(sub_lines) * (size - 2.5) * 1.3 + (4 if sub else 0)
    ty = y + h / 2 + total / 2
    c.setFont("Sans-Bold", size)
    for ln in lines:
        ty -= size * 1.25
        c.drawCentredString(x + w / 2, ty + 3, ln)
    if sub:
        ty -= 4
        c.setFont("Sans", size - 2.5)
        c.setFillColor(MUTED)
        for ln in sub_lines:
            ty -= (size - 2.5) * 1.3
            c.drawCentredString(x + w / 2, ty + 3, ln)


def arrow(c, x1, y1, x2, y2, color=MUTED, width=1.6):
    import math

    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(width)
    ang = math.atan2(y2 - y1, x2 - x1)
    hx, hy = x2 - 8 * math.cos(ang), y2 - 8 * math.sin(ang)
    c.line(x1, y1, hx, hy)
    p = c.beginPath()
    p.moveTo(x2, y2)
    p.lineTo(hx - 4.5 * math.sin(ang), hy + 4.5 * math.cos(ang))
    p.lineTo(hx + 4.5 * math.sin(ang), hy - 4.5 * math.cos(ang))
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def stat(c, x, y, value, label, w=150):
    c.setFont("Sans-Bold", 26)
    c.setFillColor(ACCENT)
    c.drawString(x, y - 26, value)
    para(c, label, x, y - 32, w, size=11, color=MUTED, leading=14)


def code(c, lines, x, y, w, size=10.5):
    h = len(lines) * size * 1.5 + 16
    c.setFillColor(HexColor("#f6f8fa"))
    c.setStrokeColor(RULE)
    c.roundRect(x, y - h, w, h, 6, stroke=1, fill=1)
    c.setFont("Mono", size)
    c.setFillColor(TEXT)
    ty = y - 8
    for ln in lines:
        ty -= size * 1.5
        c.drawString(x + 10, ty + 3, ln)
    return y - h


# ---------------------------------------------------------------- slides
c = canvas.Canvas(str(OUT), pagesize=(W, H))
c.setTitle("Ein Roboterarm lernt sortieren – Imitation Learning mit LeRobot und dem SO-101")
c.setSubject("Kurzvortrag")
n = 0


def page():
    global n
    n += 1
    footer(c, n)
    c.showPage()


# 1 — Title
c.setFillColor(white)
c.rect(0, 0, W, H, stroke=0, fill=1)
draw_image(c, PHOTO_TASK, W * 0.56, 0, W * 0.44, H, crop_to_fill=True)
c.setFont("Sans-Bold", 12)
c.setFillColor(ACCENT)
c.drawString(M, H - 150, "KURZVORTRAG")
c.setFont("Sans-Bold", 40)
c.setFillColor(TEXT)
c.drawString(M, H - 200, "Ein Roboterarm")
c.drawString(M, H - 248, "lernt sortieren")
para(c, "Imitation Learning mit LeRobot und dem SO-101: von 70 Demonstrationen zur Policy", M, H - 272, 440, size=17, color=MUTED)
c.setFont("Sans", 11)
c.setFillColor(MUTED)
c.drawString(M, 150, "Hardware · Werkzeuge · Grundlagen · Vom Datensatz zur Policy · Erkenntnisse · Ausblick")
yg = 112
c.setStrokeColor(RULE)
c.line(M, yg + 14, W * 0.56 - 30, yg + 14)
for t, d in GLOSS[1]:
    c.setFont("Sans-Bold", 9)
    c.setFillColor(TEXT)
    c.drawString(M, yg, t + ":")
    c.setFont("Sans", 9)
    c.setFillColor(MUTED)
    c.drawString(M + 105, yg, d)
    yg -= 14
n += 1
c.showPage()

# 2 — Task
y = header(c, "Die Aufgabe", "Ziel")
draw_image(c, PHOTO_TASK, M, 72, 300, y - 72 + 6, crop_to_fill=False)
tx, tw = 400, W - 400 - M
y2 = para(c, "Eine Strickmütze liegt auf der mittleren Palette. Der Arm soll sie greifen und nach Farbe ablegen.", tx, y, tw, size=17)
y2 -= 18
for col, label, txt in [(GREEN, "Grün", "auf die obere Palette"), (RED, "Rot", "auf die untere Palette")]:
    c.setFillColor(col)
    c.roundRect(tx, y2 - 22, 14, 14, 3, stroke=0, fill=1)
    c.setFont("Sans-Bold", 16)
    c.setFillColor(TEXT)
    c.drawString(tx + 24, y2 - 20, label)
    c.setFont("Sans", 16)
    c.drawString(tx + 24 + pdfmetrics.stringWidth(label + " ", "Sans-Bold", 16), y2 - 20, txt)
    y2 -= 32
y2 -= 18
bullets(
    c,
    [
        "Kein handgeschriebener Code für Greifen, Bahnplanung oder Farberkennung.",
        "Alles wird aus Demonstrationen gelernt: ein Mensch macht es vor, das Netz imitiert.",
        "Die Entscheidung „wohin?“ steckt nur im Kamerabild, denn die Greif-Position ist immer dieselbe.",
    ],
    tx,
    y2,
    tw,
    size=15,
)
page()

# 3 — Hardware
y = header(c, "Hardware", "Aufbau")
draw_image(c, PHOTO_ROBOT, M, 84, 330, y - 84 + 6, crop_to_fill=True)
tx, tw = M + 330 + 36, W - (M + 330 + 36) - M
rows = [
    ("SO-101 Follower-Arm", "Open-Source-Arm aus dem 3D-Drucker. 6 Servos (Feetech STS3215): 5 Gelenke + Greifer, angesteuert per USB-Bus."),
    ("Leader-Arm", "Baugleicher Arm ohne Last. Der Mensch bewegt ihn, der Follower folgt: so entstehen die Demonstrationen."),
    ("2 USB-Kameras", "640×480 bei 30 fps. Eine fest von oben, eine am Greifer."),
    ("Laptop", "Keine NVIDIA-GPU: Das trainierte Modell läuft beim Ausführen auf der CPU."),
    ("Cloud-GPU", "Training auf einer NVIDIA A10G (24 GB) über Hugging Face Jobs."),
]
yy = y
for t, d in rows:
    c.setFont("Sans-Bold", 14)
    c.setFillColor(TEXT)
    c.drawString(tx, yy - 14, t)
    yy = para(c, d, tx, yy - 18, tw, size=12.5, color=MUTED, leading=16.5)
    yy -= 10
c.setStrokeColor(RULE)
c.line(tx, yy - 2, tx + tw, yy - 2)
para(
    c,
    "Für das Modell ist der Roboter nur ein Vektor: Zustand = 6 Gelenkwinkel, Aktion = 6 Ziel-Gelenkwinkel.",
    tx,
    yy - 8,
    tw,
    size=12.5,
    font="Sans-Bold",
    color=ACCENT,
    leading=16.5,
)
page()

# 4 — Software
y = header(c, "Die Werkzeuge", "Software")
cw = (W - 2 * M - 2 * 24) / 3
cards = [
    (
        "LeRobot",
        "Open-Source-Bibliothek von Hugging Face (PyTorch)",
        [
            "Treiber für Arme, Motoren, Kameras",
            "einheitliches Datensatzformat",
            "fertige Lernverfahren (Policies), z. B. ACT",
            "Befehle für die Kommandozeile (CLI): aufnehmen, trainieren, ausführen",
        ],
    ),
    (
        "LeLab",
        "Web-Oberfläche auf LeRobot",
        [
            "Arme kalibrieren",
            "Teleoperation & Aufnahme von Episoden",
            "Datensätze verwalten und zusammenführen",
            "Training starten, Policy ausführen",
        ],
    ),
    (
        "Hugging Face Hub & Jobs",
        "Ablage und Rechenleistung",
        [
            "Datensätze und Modelle als versionierte Ablage (Repository)",
            "teilen, versionieren, im Browser ansehen",
            "Jobs: Cloud-GPU auf Abruf, pro Sekunde abgerechnet",
            "Training direkt aus LeRobot heraus starten",
        ],
    ),
]
for i, (t, s, items) in enumerate(cards):
    x = M + i * (cw + 24)
    c.setFillColor(PANEL)
    c.setStrokeColor(RULE)
    c.roundRect(x, 82, cw, y - 82, 10, stroke=1, fill=1)
    c.setFillColor(ACCENT)
    c.roundRect(x, y - 6, cw, 6, 3, stroke=0, fill=1)
    c.setFont("Sans-Bold", 19)
    c.setFillColor(TEXT)
    c.drawString(x + 18, y - 40, t)
    yy = para(c, s, x + 18, y - 48, cw - 36, size=12, color=MUTED, leading=15)
    bullets(c, items, x + 18, yy - 16, cw - 36, size=15, gap=12)
page()

# 5 — IL basics
y = header(c, "Imitation Learning = Supervised Learning auf Demonstrationen", "Grundlagen")
# diagram row
bw, bh = 220, 84
yb = y - bh - 6
box(c, M, yb, bw, bh, "Beobachtung", "2 Kamerabilder + 6 Gelenkwinkel")
box(c, M + bw + 70, yb, bw, bh, "Policy  π(a | o)", "neuronales Netz", fill=HexColor("#e7f0fc"), stroke=ACCENT)
box(c, M + 2 * (bw + 70), yb, bw, bh, "Aktion", "6 Ziel-Gelenkwinkel")
arrow(c, M + bw + 6, yb + bh / 2, M + bw + 64, yb + bh / 2)
arrow(c, M + 2 * bw + 76, yb + bh / 2, M + 2 * bw + 134, yb + bh / 2)
c.setFont("Sans", 11.5)
c.setFillColor(MUTED)
c.drawCentredString(M + 2 * (bw + 70) + bw / 2, yb - 18, "Label: was der Mensch in diesem Moment getan hat")
colw = (W - 2 * M - 40) / 2
yy = yb - 52
c.setFont("Sans-Bold", 15)
c.setFillColor(TEXT)
c.drawString(M, yy, "Vergleich mit dem, was ihr kennt")
c.drawString(M + colw + 40, yy, "Unterschiede")
bullets(
    c,
    [
        "Wie Supervised Fine-Tuning bei LLMs (Nachtrainieren mit Beispielen): Eingabe = Beobachtung, Ziel = Aktion des Menschen.",
        "Keine Belohnungsfunktion (Reward), keine Simulation, kein Ausprobieren (Trial-and-Error) am echten Roboter.",
        "Datensatz = aufgezeichnete Teleoperation, eine Episode = eine Vorführung.",
    ],
    M,
    yy - 12,
    colw,
    size=13.5,
)
bullets(
    c,
    [
        "Ausgabe sind stufenlose Zahlenwerte für mehrere Gelenke, kein Wortbaustein (Token) aus einem Vokabular.",
        "Regelkreis in Echtzeit: 30 Mal pro Sekunde eine neue Aktion.",
        "Das Modell beeinflusst seine nächste Eingabe selbst: jeder Fehler ändert, was es als Nächstes sieht.",
    ],
    M + colw + 40,
    yy - 12,
    colw,
    size=13.5,
)
page()

# 6 — what makes it hard
y = header(c, "Was Imitation Learning schwer macht", "Grundlagen")
items = [
    (
        "Kleine Fehler schaukeln sich auf",
        "Das Modell hat nur gesehen, wie alles glatt läuft. Greift der Arm etwas daneben, ist er in einer Lage, die nie vorgeführt wurde, und weiß nicht weiter. Bei uns griff er dann immer wieder ins Leere.",
        "Auch Fehler vorführen: absichtlich daneben greifen und zeigen, wie man korrigiert (Recovery-Demos).",
    ),
    (
        "Mehrere Lösungen sind richtig",
        "Liegen zwei gleiche Mützen da, nimmt der Mensch mal die linke, mal die rechte. Ein einfaches Modell lernt den Durchschnitt beider Bewegungen und greift genau in die Mitte, wo gar keine Mütze liegt.",
        "Eindeutig vorführen (z. B. immer die vorderste Mütze). ACT legt sich zudem vorab fest (CVAE).",
    ),
    (
        "Das Modell lernt Abkürzungen",
        "Es nutzt jeden Hinweis, der zufällig zum Ziel passt. Lagen rote Mützen beim Vorführen immer links, lernt es „links“ statt „rot“. Auch Licht oder Tageszeit können so zum falschen Signal werden.",
        "Farbe und Position beim Aufnehmen gut mischen, Licht und Aufbau gleich halten.",
    ),
]
cw = (W - 2 * M - 2 * 22) / 3
for i, (t, d, fix) in enumerate(items):
    x = M + i * (cw + 22)
    c.setFillColor(PANEL)
    c.setStrokeColor(RULE)
    c.roundRect(x, 80, cw, y - 80, 10, stroke=1, fill=1)
    c.setFont("Sans-Bold", 26)
    c.setFillColor(ACCENT)
    c.drawString(x + 18, y - 38, str(i + 1))
    yy = para(c, t, x + 18, y - 48, cw - 36, size=16, font="Sans-Bold")
    yy = para(c, d, x + 18, yy - 8, cw - 36, size=14, color=MUTED, leading=19.5)
    c.setStrokeColor(RULE)
    c.line(x + 18, 164, x + cw - 18, 164)
    c.setFont("Sans-Bold", 11)
    c.setFillColor(ACCENT)
    c.drawString(x + 18, 146, "GEGENMITTEL")
    para(c, fix, x + 18, 140, cw - 36, size=13.5, color=TEXT, leading=18)
page()

# 7 — data
y = header(c, "Daten sammeln: Fernsteuerung (Teleoperation)", "Datensatz")
para(
    c,
    "Der Mensch führt den Leader-Arm, der Follower macht es nach. 30 Mal pro Sekunde wird gespeichert: beide Kamerabilder, die Gelenkwinkel des Followers (Zustand) und die des Leaders (Aktion).",
    M,
    y,
    W - 2 * M,
    size=14,
    color=MUTED,
)
fw, fh = 150, 112.5
gap = 12
sx = M
syt = y - 64
labels = ["0,0 s", "6,5 s", "9,7 s", "15,1 s"]
for i, (frac, lab) in enumerate(zip([0, 30, 45, 70], labels)):
    x = sx + i * (fw + gap)
    draw_image(c, ASSETS / f"e0_{frac}_camera_1.jpg", x, syt - fh, fw, fh, crop_to_fill=True, max_px=600)
    draw_image(c, ASSETS / f"e0_{frac}_camera_2.jpg", x, syt - 2 * fh - 6, fw, fh, crop_to_fill=True, max_px=600)
    c.setFont("Sans-Bold", 11)
    c.setFillColor(TEXT)
    c.drawString(x, syt + 6, lab)
c.setFont("Sans", 10.5)
c.setFillColor(MUTED)
c.saveState()
c.translate(sx - 10, syt - fh / 2)
c.rotate(90)
c.drawCentredString(0, 0, "oben")
c.restoreState()
c.saveState()
c.translate(sx - 10, syt - 1.5 * fh - 6)
c.rotate(90)
c.drawCentredString(0, 0, "Greifer")
c.restoreState()
c.drawString(sx, syt - 2 * fh - 24, "Episode 0 aus dem Datensatz: Mütze anfahren, greifen, ablegen")
rx = sx + 4 * (fw + gap) + 18
rw = W - M - rx
stat(c, rx, y - 58, "70", "Episoden: 60 normale + 10 Korrektur")
stat(c, rx, y - 128, "29.426", "Frames, also rund 16 Minuten Vorführung")
stat(c, rx, y - 198, "~14 s", "pro Episode im Schnitt")
para(c, "Gespeichert als Tabellen (Parquet) + Videos (AV1), hochgeladen auf den Hugging Face Hub.", rx, y - 270, rw, size=11.5, color=MUTED, leading=15)
page()

# 8 — ACT
y = header(c, "Die Policy: ACT", "Modell · ACT = Action Chunking with Transformers")
# architecture diagram
dx = M
r1 = y - 108
box(c, dx, r1, 128, 46, "Kamera oben", size=12)
box(c, dx, r1 - 62, 128, 46, "Kamera Greifer", size=12)
box(c, dx, r1 - 124, 128, 46, "6 Gelenkwinkel", size=12)
box(c, dx + 160, r1, 112, 46, "ResNet18", "ImageNet-vortrainiert", size=12)
box(c, dx + 160, r1 - 62, 112, 46, "ResNet18", "ImageNet-vortrainiert", size=12)
box(c, dx + 160, r1 - 124, 112, 46, "Linear", size=12)
for k in range(3):
    arrow(c, dx + 130, r1 + 23 - 62 * k, dx + 158, r1 + 23 - 62 * k)
tx_ = dx + 310
box(c, tx_, r1 - 124, 132, 170, "Transformer-Encoder", "4 Layer, d = 512", fill=HexColor("#e7f0fc"), stroke=ACCENT, size=11.5)
for k in range(3):
    arrow(c, dx + 274, r1 + 23 - 62 * k, tx_ - 2, r1 + 23 - 62 * k)
box(c, tx_ + 160, r1 - 124, 112, 170, "Decoder", "1 Layer", fill=HexColor("#e7f0fc"), stroke=ACCENT, size=12.5)
arrow(c, tx_ + 134, r1 - 39, tx_ + 158, r1 - 39)
box(c, tx_ + 302, r1 - 124, 140, 170, "100 Aktionen", "je 6 Ziel-Gelenkwinkel ca. 3,3 s Bewegung", size=12.5)
arrow(c, tx_ + 274, r1 - 39, tx_ + 300, r1 - 39)
# CVAE latent
box(c, tx_ + 6, r1 + 66, 120, 40, "Stil-Variable z", "32-dim", fill=white, size=11.5)
arrow(c, tx_ + 60, r1 + 64, tx_ + 60, r1 + 48)
c.setFont("Sans", 10.5)
c.setFillColor(MUTED)
c.drawString(tx_ + 140, r1 + 90, "CVAE: im Training aus der Demo kodiert,")
c.drawString(tx_ + 140, r1 + 76, "beim Ausführen z = 0")
# notes
yy = r1 - 140
colw = (W - 2 * M - 40) / 2
bullets(
    c,
    [
        ("Action Chunking (Aktionen in Blöcken)", "Statt einer Aktion pro Bild sagt das Netz einen ganzen Block von 100 Schritten voraus. Das glättet die Bewegung und reduziert, wie oft Fehler sich aufschaukeln."),
    ],
    M,
    yy,
    colw,
    size=13,
    gap=4,
)
bullets(
    c,
    [
        ("51,7 Mio. Parameter", "Klein genug für Training in unter 2 h auf einer GPU und Ausführen auf der CPU."),
        ("Loss (Fehlermaß)", "Abstand zur Vorführung (L1) + Strafterm für z (KL)."),
    ],
    M + colw + 40,
    yy,
    colw,
    size=13,
    gap=4,
)
page()

# 9 — training pipeline
y = header(c, "Vom Datensatz zur Policy", "Training")
steps_ = [
    ("Aufnehmen", "LeLab, Teleoperation"),
    ("Datensatz", "Hugging Face Hub"),
    ("Training", "HF Jobs, A10G-GPU"),
    ("Policy", "Hugging Face Hub"),
    ("Ausführen", "Laptop-CPU"),
]
bw = (W - 2 * M - 4 * 26) / 5
for i, (t, s) in enumerate(steps_):
    x = M + i * (bw + 26)
    hl = t == "Training"
    box(c, x, y - 58, bw, 52, t, s, fill=HexColor("#e7f0fc") if hl else PANEL, stroke=ACCENT if hl else RULE, size=13)
    if i < 4:
        arrow(c, x + bw + 3, y - 32, x + bw + 23, y - 32)
yy = y - 84
lw = 390
code(
    c,
    [
        "lerobot-train \\",
        "  --dataset.repo_id=magoedev/gnomehat-sort-build-v1 \\",
        "  --policy.type=act \\",
        "  --dataset.image_transforms.enable=true \\",
        "  --batch_size=8 --steps=40000 \\",
        "  --job.target=a10g-large",
    ],
    M,
    yy,
    lw,
    size=9.5,
)
bullets(
    c,
    [
        "40.000 Steps × Batch 8 = ca. 11 Epochen. Faustregel: Steps = Epochen × Frames ÷ Batch, 5–10 Epochen.",
        "Bildaugmentierung: zufällig Helligkeit, Kontrast, Sättigung, Farbton, Schärfe, gegen wechselndes Licht.",
        "Optimierer AdamW, Lernrate 0,00001 (ACT-Standard).",
        "1 h 53 min auf a10g-large, rund 2,80 $.",
    ],
    M,
    yy - 112,
    lw,
    size=12.5,
    gap=5,
)
cx = M + lw + 30
draw_image(c, ASSETS / "loss.png", cx, 84, W - M - cx, yy - 84 + 4, max_px=1600)
page()

# 10 — one training step, explained
y = header(c, "Was in einem Trainingsschritt passiert", "Training im Detail")
loop = [
    ("1  Beispiele ziehen", "8 zufällige Momente: Kamerabilder, Gelenkwinkel und die nächsten 100 Bewegungen des Menschen"),
    ("2  Bilder verändern", "Helligkeit, Kontrast und Farbe zufällig leicht variiert"),
    ("3  Vorhersagen", "Modell schätzt aus Bild und Gelenkwinkeln die nächsten 100 Bewegungen"),
    ("4  Vergleichen", "Abweichung zwischen Vorhersage und Mensch ergibt den Loss"),
    ("5  Nachjustieren", "alle 51,7 Mio. Gewichte ein winziges Stück in Richtung kleinerer Fehler (AdamW)"),
]
gap = 22
bw = (W - 2 * M - 4 * gap) / 5
bh = 80
yb = y - bh - 2
for i, (t, d) in enumerate(loop):
    x = M + i * (bw + gap)
    hl = i == 3
    box(c, x, yb, bw, bh, t, d, fill=HexColor("#e7f0fc") if hl else PANEL, stroke=ACCENT if hl else RULE, size=12.5)
    if i < 4:
        arrow(c, x + bw + 3, yb + bh / 2, x + bw + gap - 3, yb + bh / 2)
# return loop: from under box 5 back to under box 1
ry = yb - 16
xl, xr = M + bw / 2, W - M - bw / 2
c.setStrokeColor(ACCENT)
c.setLineWidth(1.6)
c.line(xr, yb - 2, xr, ry)
c.line(xr, ry, xl, ry)
arrow(c, xl, ry, xl, yb - 3, color=ACCENT)
lbl = "40.000-mal wiederholen, jedes Mal mit neuen zufälligen Beispielen"
c.setFont("Sans-Bold", 11)
lw_ = pdfmetrics.stringWidth(lbl, "Sans-Bold", 11) + 16
c.setFillColor(white)
c.rect(W / 2 - lw_ / 2, ry - 7, lw_, 14, stroke=0, fill=1)
c.setFillColor(ACCENT)
c.drawCentredString(W / 2, ry - 4, lbl)
# lower half: schematic + how the curve is made
iw = 470
ih = iw * 2.5 / 6.4
top = ry - 18
draw_image(c, ASSETS / "loss_explained.png", M - 6, top - ih, iw, ih, max_px=1600)
c.setFont("Sans", 9)
c.setFillColor(MUTED)
c.drawString(M, top - ih - 10, "Schematische Darstellung für ein Gelenk, keine echten Messwerte")
rx = M + iw + 20
c.setFont("Sans-Bold", 15)
c.setFillColor(TEXT)
c.drawString(rx, top - 18, "So entsteht die Loss-Kurve (Folie 9)")
bullets(
    c,
    [
        "Jeder Schritt liefert eine Zahl: den Loss, also wie weit die Vorhersage danebenlag.",
        "Alle 200 Schritte wird der Durchschnitt notiert. Das ergibt einen Punkt der Kurve, insgesamt 200 Punkte.",
        "Start bei 6,77: Das Modell rät noch. Ende bei 0,11: Vorhersage und Vorführung liegen fast übereinander.",
        "Gemessen wird nur auf den Trainingsdaten. Ob der Arm die Aufgabe wirklich kann, zeigt erst der Test am Roboter.",
    ],
    rx,
    top - 34,
    W - M - rx,
    size=12,
    gap=6,
)
page()

# 11 — inference
y = header(c, "Ausführen auf dem Roboter", "Inferenz (Modell ausführen)")
bw, bh = 170, 62
yb = y - bh - 10
box(c, M, yb, bw, bh, "Kameras + Gelenke", "aktuelle Beobachtung")
box(c, M + bw + 50, yb, bw, bh, "Policy auf der CPU", "250–300 ms pro Durchlauf", fill=HexColor("#e7f0fc"), stroke=ACCENT)
box(c, M + 2 * (bw + 50), yb, bw, bh, "Warteschlange", "Aktions-Chunk")
box(c, M + 3 * (bw + 50), yb, bw, bh, "Servos", "1 Aktion alle 33 ms")
for k in range(3):
    arrow(c, M + bw + 4 + k * (bw + 50), yb + bh / 2, M + bw + 46 + k * (bw + 50), yb + bh / 2)
# feedback loop
c.setStrokeColor(MUTED)
c.setLineWidth(1.2)
c.setDash(4, 3)
lx1, lx2 = M + bw / 2, M + 3 * (bw + 50) + bw / 2
c.line(lx2, yb - 2, lx2, yb - 22)
c.line(lx2, yb - 22, lx1, yb - 22)
c.setDash()
arrow(c, lx1, yb - 22, lx1, yb - 4)
c.setFont("Sans", 10.5)
c.setFillColor(MUTED)
c.drawCentredString((lx1 + lx2) / 2, yb - 36, "Bewegung verändert, was die Kameras als Nächstes sehen")
yy = yb - 70
colw = (W - 2 * M - 30) / 2
for i, (t, sub, body, col) in enumerate(
    [
        (
            "n_action_steps = 100",
            "Standard",
            "Das Modell plant einmal und führt dann über 3 Sekunden blind aus. Die Greifbewegung wird geplant, solange der Arm noch weit weg ist. Ergebnis bei uns: konstant 1–2 cm daneben.",
            RED,
        ),
        (
            "n_action_steps = 30",
            "Lösungsansatz",
            "Neu planen etwa jede Sekunde. Wenn die Greiferkamera die Mütze groß sieht, kann das Modell noch korrigieren. Kostet bei jedem Neuplanen ~250 ms Stocken auf der CPU.",
            GREEN,
        ),
    ]
):
    x = M + i * (colw + 30)
    c.setFillColor(PANEL)
    c.setStrokeColor(RULE)
    c.roundRect(x, yy - 168, colw, 168, 10, stroke=1, fill=1)
    c.setFillColor(col)
    c.roundRect(x, yy - 5, colw, 5, 2.5, stroke=0, fill=1)
    c.setFont("Mono", 15)
    c.setFillColor(TEXT)
    c.drawString(x + 18, yy - 32, t)
    c.setFont("Sans-Bold", 11)
    c.setFillColor(col)
    c.drawRightString(x + colw - 18, yy - 31, sub.upper())
    para(c, body, x + 18, yy - 46, colw - 36, size=15, color=MUTED, leading=21.5)
page()

# 12 — learnings
y = header(c, "Erkenntnisse", "Fazit")
L = [
    ("Daten schlagen Modell.", "Eindeutige, ruhige, gleichförmige Vorführungen bringen mehr als längeres Training."),
    ("Klein anfangen.", "Erst 1 Mütze an fester Stelle, dann eine Dimension nach der anderen erweitern."),
    ("Fehler mit vormachen.", "10–15 % Korrektur-Episoden (Recovery) zeigen, wie man einen Fehlgriff korrigiert."),
    ("Abkürzungen verhindern.", "Farben gemischt in einer Sitzung aufnehmen, jede Farbe an jeder Stelle gleich oft."),
    ("Bedingungen festnageln.", "Licht, Kamera, Paletten fixieren, bei Aufnahme und Vorführung gleich."),
    ("Protokolle lesen.", "Wartet das Training länger auf Daten als es rechnet, ist der Hauptprozessor der Engpass. Die größere Cloud-Maschine war dann schneller und billiger."),
]
colw = (W - 2 * M - 40) / 2
for i, (t, d) in enumerate(L):
    x = M + (i % 2) * (colw + 40)
    yy = y - (i // 2) * 112
    c.setFont("Sans-Bold", 30)
    c.setFillColor(ACCENT)
    c.drawString(x, yy - 30, f"{i + 1}")
    c.setFont("Sans-Bold", 16)
    c.setFillColor(TEXT)
    c.drawString(x + 36, yy - 18, t)
    para(c, d, x + 36, yy - 24, colw - 36, size=13, color=MUTED, leading=17.5)
c.setFont("Sans", 11)
c.setFillColor(MUTED)
c.drawString(M, 82, "Stand: Sortier-Policy trainiert (Loss von 6,77 auf 0,11). Die Auswertung am Roboter läuft noch.")
page()

# 13 — outlook / roadmap
y = header(c, "Ausblick: eine Serie Richtung Agentic Robotics", "Wie geht es weiter?")
para(c, "Jedes Projekt macht den Roboter ein Stück selbstständiger: vom Ausführen einer Bewegung bis zum Planen ganzer Aufgaben.", M, y + 4, W - 2 * M, size=13.5, color=MUTED)
rows = [
    ("01", "Mützen-Sortierer", "Greifen und nach Farbe sortieren", "Ausführen", "eine gelernte Fertigkeit, Entscheidung nach Kamerabild", True),
    ("02", "Erfolg erkennen", "Liegt die Mütze auf der richtigen Palette?", "Prüfen", "erkennt selbst, ob die Aufgabe gelungen ist", False),
    ("03", "Fehler beheben", "Nach einem Fehlgriff neu ansetzen", "Korrigieren", "erkennt Fehlschläge und versucht es erneut", False),
    ("04", "Sprachsteuerung", "„Leg die rote Mütze nach links“ (VLA-Modell)", "Verstehen", "setzt einen Sprachbefehl in Bewegung um", False),
    ("05", "Aufgaben planen", "„Räum alle Mützen auf“ (LLM als Planer)", "Planen", "zerlegt ein Ziel in Schritte, ruft Fertigkeiten auf", False),
    ("06", "Aus Erfahrung lernen", "Schwachstellen finden und nachtrainieren", "Lernen", "fordert gezielt neue Vorführungen an, wird besser", False),
]
top = y - 30
c.setFont("Sans-Bold", 10)
c.setFillColor(ACCENT)
c.drawString(M + 76, top, "PROJEKT · ROBOTIK-ZIEL")
c.drawString(M + 470, top, "WAS DER ROBOTER SELBSTSTÄNDIG KANN")
rh = 47
ry = top - 10
for i, (num, title, goal, role, what, done) in enumerate(rows):
    yt = ry - i * rh
    c.setFillColor(PANEL if i % 2 == 0 else white)
    c.setStrokeColor(PANEL)
    c.roundRect(M + 30, yt - rh + 4, W - 2 * M - 30, rh - 4, 6, stroke=0, fill=1)
    c.setFillColor(GREEN if done else ACCENT)
    c.circle(M + 52, yt - rh / 2 + 2, 13, stroke=0, fill=1)
    c.setFont("Sans-Bold", 11)
    c.setFillColor(white)
    c.drawCentredString(M + 52, yt - rh / 2 - 2, num)
    c.setFont("Sans-Bold", 13.5)
    c.setFillColor(TEXT)
    c.drawString(M + 76, yt - 18, title)
    if done:
        tw = pdfmetrics.stringWidth(title, "Sans-Bold", 13.5)
        c.setFont("Sans-Bold", 8.5)
        c.setFillColor(GREEN)
        c.drawString(M + 76 + tw + 8, yt - 17, "AKTUELL")
    c.setFont("Sans", 11)
    c.setFillColor(MUTED)
    c.drawString(M + 76, yt - 34, goal)
    c.setFont("Sans-Bold", 12.5)
    c.setFillColor(ACCENT if not done else GREEN)
    c.drawString(M + 470, yt - 18, role)
    c.setFont("Sans", 11)
    c.setFillColor(TEXT)
    c.drawString(M + 470, yt - 34, what)
# autonomy arrow on the left
ax = M + 8
arrow(c, ax, ry - 6, ax, ry - 6 * rh + 10, color=ACCENT, width=2)
c.saveState()
c.translate(ax - 6, ry - 3 * rh)
c.rotate(90)
c.setFont("Sans-Bold", 9)
c.setFillColor(ACCENT)
c.drawCentredString(0, 0, "Roboter wird selbstständiger")
c.restoreState()
page()

# 14 — links
y = header(c, "Danke! Fragen?", "Links")
links = [
    ("Datensatz (70 Episoden)", "huggingface.co/datasets/magoedev/gnomehat-sort-build-v1"),
    ("Policy (ACT)", "huggingface.co/magoedev/act_gnomehat-sort-v1"),
    ("Projekt-Dokumentation", "GitHub: SO-Arm101-Playground"),
    ("LeRobot (Software)", "github.com/huggingface/lerobot"),
    ("LeLab (Web-Oberfläche)", "github.com/huggingface/leLab"),
    ("Datensätze im Browser ansehen", "huggingface.co/spaces/lerobot/visualize_dataset"),
]
yy = y - 6
for t, u in links:
    c.setFont("Sans-Bold", 15)
    c.setFillColor(TEXT)
    c.drawString(M, yy - 15, t)
    c.setFont("Mono", 13)
    c.setFillColor(ACCENT)
    c.drawString(M + 290, yy - 15, u)
    if not u.startswith("GitHub:"):
        c.linkURL("https://" + u, (M + 290, yy - 19, M + 290 + pdfmetrics.stringWidth(u, "Mono", 13), yy - 2), relative=0)
    c.setStrokeColor(RULE)
    c.line(M, yy - 30, W - M, yy - 30)
    yy -= 48
page()

c.save()
print("pages", n, "->", OUT)
