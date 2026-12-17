#!/usr/bin/env python3
"""Datenschutz-Prüfung für dieses öffentliche Repo. Nur Standardbibliothek.

  check.py --staged            Index prüfen (pre-commit)
  check.py --message DATEI     Commit-Nachricht prüfen (commit-msg)
  check.py --push REMOTE       alle neuen Commits prüfen (pre-push, Refs über stdin)
  check.py --history           gesamte Historie prüfen (CI)
  check.py --files DATEI ...   Dateien im Arbeitsverzeichnis prüfen
  check.py --strip BILD ...    Metadaten verlustfrei aus JPEG/PNG/WebP entfernen

Exit-Code 0 = sauber, 1 = Fund, 2 = Prüfung fehlgeschlagen (blockiert ebenfalls).
Funde werden maskiert ausgegeben, weil CI-Logs öffentlich sind.
"""
import base64
import fnmatch
import glob
import io
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ALLOWLIST = os.path.join(HERE, "allowlist.txt")
ALLOWLIST_REPO = "setup/privacy-guard/allowlist.txt"
I = re.IGNORECASE

# (Regel, Muster). Gruppe 1 ist der sensible Wert, falls vorhanden.
RULES = [(n, re.compile(p, f)) for n, p, f in [
    ("seriennummer", r"\b(?:usb|ata|nvme|scsi)-[\w.:+-]*_[\w.:+]{4,}-(?:if|port|video-index)\d+", 0),
    ("seriennummer", r"(?:serial(?:[ _-]?(?:number|num|no|nr))?|serien[ _-]?(?:nummer|nr)|\bs/n|service[ _-]?tag)"
                     r"\W{1,8}(?=[A-Z0-9-]*\d)([A-Z0-9][A-Z0-9-]{5,})\b", I),
    ("mac-adresse", r"(?<![\w:-])((?:[0-9a-f]{2}:){5}[0-9a-f]{2}|(?:[0-9a-f]{2}-){5}[0-9a-f]{2})(?![\w:-])", I),
    ("ip-adresse", r"(?<![\d.])((?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3})(?![\d.])", 0),
    ("standort", r"(?<![\d.,])(?<!\d, )(-?[1-8]?\d\.\d{4,}°?\s?[NS]?\s*[,;]\s*-?1?\d{1,2}\.\d{4,})(?![\d.]|\s*,\s*-?\d)", 0),
    ("standort", r"\b(?:lat|latitude|lon|lng|longitude|breitengrad|l[äa]ngengrad)\b\W{1,5}(-?\d{1,3}\.\d{3,})", I),
    ("standort", r"(\d{1,3}°\s*\d{1,2}['′]\s*[\d.,]+\s*(?:\"|″|'')\s*[NSEWO])", 0),
    ("standort", r"((?:maps\.app\.goo\.gl|goo\.gl/maps|google\.[a-z.]+/maps|maps\.google\.|maps\.apple\.com)\S+)", I),
    ("standort", r"(openstreetmap\.org/\S*(?:mlat|#map)\S+)", I),
    ("adresse", r"\b([A-ZÄÖÜ][\wäöüß-]*(?:straße|strasse|str\.|allee|gasse) \d{1,4}[a-z]?)\b", 0),
    ("telefon", r"(?<![\w+])(\+49[\d ()/-]{7,}\d)", 0),
    ("iban", r"\b(DE\d{2}(?: ?\d{4}){4} ?\d{2})\b", 0),
    ("e-mail", r"(?<![\w.+-])([\w.+-]+@(?:[a-z0-9-]+\.)+[a-z]{2,})\b", I),
    ("home-pfad", r"(?:/home/|/Users/|[A-Z]:\\Users\\)([A-Za-z0-9][\w.-]*)", 0),
    ("geheimnis", r"\b(hf_[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|sk-[\w-]{20,}"
                  r"|AKIA[A-Z0-9]{16}|AIza[\w-]{30,}|xox[abprs]-[\w-]{10,})", 0),
    ("geheimnis", r"(-----BEGIN [A-Z ]*PRIVATE KEY-----)", 0),
    ("geheimnis", r"://[^/\s:@<>{}$]+:([^/\s:@<>{}$]{3,})@", 0),
    ("geheimnis", r"(?:password|passwort|passwd|api[_-]?key|secret|token|psk|ssid)[\"']?\s*[:=]\s*"
                  r"[\"']([^\s\"'$<{]{8,})[\"']", I),
    ("autor-metadaten", r"<(?:dc:creator|cp:lastModifiedBy)>([^<]+)<", 0),
    ("autor-metadaten", r"<metadata name=\"(?:Designer|Copyright)\"[^>]*>([^<]+)<", I),
]]
HARMLOS = {
    "e-mail": re.compile(r"(^git@|^noreply@|@users\.noreply\.github\.com$|@example\.(com|org|net)$"
                         r"|\.(png|jpe?g|svg|webp|gif)$)", I),
    "home-pfad": re.compile(r"^(user|username|name|runner|you|dein-?name)$", I),
    "mac-adresse": re.compile(r"^(00.?){6}$|^(ff.?){6}$", I),
}
VERBOTENE_NAMEN = re.compile(r"(^|/)(\.env(\..+)?|id_(rsa|ed25519|ecdsa)|.*\.(pem|key|p12|pfx|kdbx|gpx|kml|kmz)"
                             r"|\.netrc|credentials(\.json)?)$", I)
NAMEN_OK = re.compile(r"\.env\.(example|sample|template)$", I)
# Diese Regeln lassen sich bewusst nicht per allowlist.txt freigeben.
NICHT_FREIGEBBAR = {"eigene-hardware", "sperrliste", "metadaten", "dateityp"}


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE).stdout


def read(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


def local_terms():
    """Exakte Werte dieses Rechners: angeschlossene Geräte, Netzwerk, persönliche Sperrliste."""
    terms = []
    for pat in ("/sys/bus/usb/devices/*/serial", "/sys/class/net/*/address", "/sys/class/nvme/*/serial",
                "/sys/class/dmi/id/*_serial"):
        for p in glob.glob(pat):
            try:
                v = read(p).strip()
            except (OSError, UnicodeDecodeError):
                continue
            # Platzhalter wie "0001" oder Busadressen wie "0000:00:14.0" überspringen.
            if len(v) >= 6 and len(set(v) - set("0:.-")) >= 3 and re.search(r"\d", v) \
                    and not re.match(r"^[0-9a-f]{4}:[0-9a-f]{2}:", v):
                terms.append(("eigene-hardware", v.lower()))
    try:
        deny = git("rev-parse", "--git-path", "info/privacy-denylist").decode().strip()
    except (OSError, subprocess.CalledProcessError):
        deny = ""
    if deny and os.path.exists(deny):
        for line in read(deny).splitlines():
            if line.strip() and not line.startswith("#"):
                terms.append(("sperrliste", line.strip().lower()))
    return terms


def load_allow():
    out = []
    for line in read(ALLOWLIST).splitlines() if os.path.exists(ALLOWLIST) else []:
        if line.strip() and not line.startswith("#"):
            parts = [p.strip() for p in line.split("|", 2)]
            if len(parts) != 3:
                raise ValueError("allowlist.txt: erwartet 'regel | pfad | wert'")
            out.append(parts)
    return out


# ---------- Bilder ----------

def exif_only_orientation(tiff):
    """Wert der Orientierung, wenn der EXIF-Block sonst nichts enthält, sonst None."""
    try:
        e = {b"II": "<", b"MM": ">"}[tiff[:2]]
        off, = struct.unpack_from(e + "I", tiff, 4)
        n, = struct.unpack_from(e + "H", tiff, off)
        tag, typ, cnt, val = struct.unpack_from(e + "HHIH", tiff, off + 2)
        nxt, = struct.unpack_from(e + "I", tiff, off + 14)
        if (n, tag, typ, cnt, nxt) == (1, 0x112, 3, 1, 0) and len(tiff) <= off + 18:
            return val
    except (KeyError, struct.error):
        pass
    return None


def exif_orientation(tiff):
    try:
        e = {b"II": "<", b"MM": ">"}[tiff[:2]]
        off, = struct.unpack_from(e + "I", tiff, 4)
        n, = struct.unpack_from(e + "H", tiff, off)
        for i in range(n):
            tag, typ, _, val = struct.unpack_from(e + "HHIH", tiff, off + 2 + 12 * i)
            if tag == 0x112 and typ == 3 and 2 <= val <= 8:
                return val
    except (KeyError, struct.error):
        pass
    return None


def minimal_exif(val):
    return b"II*\0\x08\0\0\0\x01\0" + struct.pack("<HHIHH", 0x112, 3, 1, val, 0) + b"\0\0\0\0"


def jpeg(data):
    """(Funde, bereinigte Datei). Erlaubt sind nur Segmente, die fürs Bild nötig sind."""
    bad, out, pos = [], [b"\xff\xd8"], 2
    while True:
        if data[pos] != 0xFF:
            raise ValueError("beschädigtes JPEG")
        while data[pos + 1] == 0xFF:
            pos += 1
        m = data[pos + 1]
        if m == 0xD9:
            end = pos + 2
            out.append(b"\xff\xd9")
            break
        if m == 0x01 or 0xD0 <= m <= 0xD7:
            out.append(data[pos:pos + 2])
            pos += 2
            continue
        size, = struct.unpack_from(">H", data, pos + 2)
        seg, body = data[pos:pos + 2 + size], data[pos + 4:pos + 2 + size]
        pos += 2 + size
        if m == 0xDA:  # Bilddaten bis zum nächsten echten Marker
            nxt = re.compile(rb"\xff[^\x00\xd0-\xd7\xff]").search(data, pos)
            if not nxt:
                raise ValueError("JPEG ohne Ende")
            out.append(seg + data[pos:nxt.start()])
            pos = nxt.start()
            continue
        if m == 0xE1 and body.startswith(b"Exif\0\0"):
            if exif_only_orientation(body[6:]) is not None:
                out.append(seg)
                continue
            bad.append("EXIF" + (" mit GPS" if b"\x25\x88" in body or b"\x88\x25" in body else ""))
            o = exif_orientation(body[6:])
            if o:
                new = b"Exif\0\0" + minimal_exif(o)
                out.append(b"\xff\xe1" + struct.pack(">H", len(new) + 2) + new)
            continue
        ok = not (0xE0 <= m <= 0xEF or m == 0xFE) \
            or (m == 0xE0 and body[:5] in (b"JFIF\0", b"JFXX\0")) \
            or (m == 0xE2 and body.startswith(b"ICC_PROFILE\0")) \
            or (m == 0xEE and body.startswith(b"Adobe")) \
            or (m == 0xFE and re.fullmatch(rb"Lavc[\d.]+\0?", body))
        if ok:
            out.append(seg)
        else:
            bad.append("Kommentar" if m == 0xFE else "XMP" if b"ns.adobe.com" in body[:40]
                       else "IPTC" if m == 0xED else "APP%d" % (m - 0xE0))
    if data[end:].strip(b"\0\r\n"):
        bad.append("angehängte Daten nach dem Bildende")
    return bad, b"".join(out)


PNG_OK = {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"pHYs", b"bKGD",
          b"sBIT", b"hIST", b"cICP", b"acTL", b"fcTL", b"fdAT"}


def png(data):
    bad, out, pos = [], [data[:8]], 8
    while pos < len(data):
        size, typ = struct.unpack_from(">I4s", data, pos)
        chunk = data[pos:pos + 12 + size]
        if len(chunk) != 12 + size:
            raise ValueError("beschädigtes PNG")
        pos += 12 + size
        if typ in PNG_OK or (typ == b"tEXt" and chunk[8:].startswith(b"Software\0")):
            out.append(chunk)
        else:
            bad.append("PNG-Block " + typ.decode("latin-1"))
        if typ == b"IEND":
            break
    if data[pos:]:
        bad.append("angehängte Daten nach dem Bildende")
    return bad, b"".join(out)


def webp(data):
    bad, out, pos = [], [], 12
    while pos + 8 <= len(data):
        typ, size = struct.unpack_from("<4sI", data, pos)
        chunk = data[pos:pos + 8 + size + (size & 1)]
        pos += 8 + size + (size & 1)
        if typ in (b"VP8 ", b"VP8L", b"ANIM", b"ANMF", b"ALPH", b"ICCP"):
            out.append(chunk)
        elif typ == b"VP8X":
            out.append(chunk[:8] + bytes([chunk[8] & ~0x0C]) + chunk[9:])
        else:
            bad.append("WebP-Block " + typ.decode("latin-1").strip())
    body = b"WEBP" + b"".join(out)
    return bad, b"RIFF" + struct.pack("<I", len(body)) + body


def gif(data):
    bad = []
    if b"\x21\xfe" in data:
        bad.append("möglicher GIF-Kommentar")
    if b"XMP DataXMP" in data:
        bad.append("XMP")
    return bad, None


def image_kind(data):
    if data.startswith(b"\xff\xd8\xff"):
        return jpeg
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return png
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return webp
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return gif
    return None


# ---------- Video, PDF ----------

def boxes(data):
    pos = 0
    while pos + 8 <= len(data):
        size, typ = struct.unpack_from(">I4s", data, pos)
        head = 8
        if size == 1:
            size, = struct.unpack_from(">Q", data, pos + 8)
            head = 16
        elif size == 0:
            size = len(data) - pos
        if size < head or pos + size > len(data):
            if not any(data[pos:]):
                return
            raise ValueError("beschädigtes Video")
        yield typ, data[pos + head:pos + size]
        pos += size


# Vom Encoder vergebener Name der Tonspur, sonst nichts: exakte Inhalte von trak/udta.
SPURNAME_OK = {(b"name", b"Stereo"), (b"titl", b"\0\0\0\0\x55\xc4Stereo\0")}


def video(data):
    """Nur Bild- und Tonspuren, die Encoder-Angabe und der Spurname "Stereo" sind erlaubt."""
    bad = []

    def walk(buf, parent, in_trak=False):
        for typ, body in boxes(buf):
            if in_trak and parent == b"udta" and (typ, body) in SPURNAME_OK:
                continue
            if typ in (b"moov", b"trak", b"mdia", b"udta", b"ilst"):
                walk(body, typ, parent == b"trak")
            elif typ == b"meta":
                walk(body if body[4:8] == b"hdlr" else body[4:], typ)
            elif typ == b"hdlr" and parent == b"mdia" and body[8:12] not in (b"vide", b"soun"):
                bad.append("Zusatzspur (evtl. Telemetrie)")
            elif typ == b"uuid" or (parent == b"udta" and any(body)) \
                    or (parent == b"ilst" and typ != b"\xa9too") or (parent == b"meta" and typ in (b"keys", b"xml ")):
                bad.append("Standort" if typ in (b"\xa9xyz", b"loci") else "Video-Metadaten " + typ.decode("latin-1"))

    walk(data, b"")
    return bad


def pdf(data, path, depth):
    found = []
    if b"/Encrypt" in data:
        return [("dateityp", path, 0, "verschlüsseltes PDF, nicht prüfbar")]
    chunks = [data]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\n?endstream", data, re.S):
        raw = m.group(1)
        try:
            if raw.rstrip().endswith(b"~>"):
                raw = base64.a85decode(raw.strip().removeprefix(b"<~")[:-2])
            if not raw.startswith(b"\xff\xd8"):
                raw = zlib.decompressobj().decompress(raw)
        except (ValueError, zlib.error):
            pass
        if raw.startswith(b"\xff\xd8\xff"):
            found += [("metadaten", path, 0, "Bild im PDF: " + b) for b in jpeg(raw)[0]]
        elif b"/Author" in raw or b"<x:xmpmeta" in raw:
            chunks.append(raw)
    for c in chunks:
        for m in re.finditer(rb"/Author\s*(?:\(((?:\\.|[^\\)])*)\)|<([0-9A-Fa-f\s]*)>)", c):
            v = m.group(1) if m.group(1) is not None else bytes.fromhex(m.group(2).decode())
            v = v.decode("utf-16" if v[:2] in (b"\xfe\xff", b"\xff\xfe") else "latin-1")
            if v.strip() and v not in ("anonymous", "(anonymous)", "\\(anonymous\\)"):
                found.append(("autor-metadaten", path, 0, v))
        if b"<x:xmpmeta" in c:
            found += text(c.decode("utf-8", "replace"), path, depth)
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-", "-"], input=data, capture_output=True, check=True)
        found += text(r.stdout.decode("utf-8", "replace"), path, depth)
    return found


# ---------- Zusammenführung ----------

def text(s, path, depth=0):
    found = []
    for rule, rx in RULES:
        for m in rx.finditer(s):
            v = m.group(1) if rx.groups and m.group(1) else m.group(0)
            if rule in HARMLOS and HARMLOS[rule].search(v):
                continue
            found.append((rule, path, s.count("\n", 0, m.start()) + 1, v))
    for m in re.finditer(r"(?:/9j/|iVBORw0KGgo|UklGR)[A-Za-z0-9+/\\n\s]{200,}={0,2}", s):
        b = re.sub(r"\\n|\s", "", m.group(0)).rstrip("=")
        b = b[:len(b) - (len(b) % 4 == 1)]
        line = s.count("\n", 0, m.start()) + 1
        found += [(r, p, line, v) for r, p, _, v in scan(path, base64.b64decode(b + "=" * (-len(b) % 4)), depth + 1)]
    return found


def scan(path, data, depth=0):
    found = []
    if depth > 3:
        return [("dateityp", path, 0, "zu tief verschachtelt")]
    low = data.lower()
    for rule, term in TERMS:
        for enc in ("utf-8", "utf-16-le"):
            i = low.find(term.encode(enc))
            if i >= 0:
                found.append((rule, path, data.count(b"\n", 0, i) + 1, term))
                break
    try:
        kind = image_kind(data)
        if kind:
            return found + [("metadaten", path, 0, b) for b in kind(data)[0]]
        if data[4:8] == b"ftyp" and data[8:11] not in (b"hei", b"hev", b"mif", b"avi", b"msf"):
            return found + [("metadaten", path, 0, b) for b in video(data)]
        if data.startswith(b"%PDF"):
            return found + pdf(data, path, depth)
        if data.startswith(b"PK\x03\x04"):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for info in z.infolist():
                    if not info.is_dir():
                        if info.file_size > 200_000_000:
                            raise ValueError("Archivinhalt zu groß")
                        found += scan(path + "!" + info.filename, z.read(info), depth + 1)
            return found
        if len(data) >= 84 and len(data) == 84 + 50 * struct.unpack_from("<I", data, 80)[0]:
            return found + text(data[:80].decode("latin-1"), path)  # binäres STL: nur der Kopf ist Text
        if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return found + text(data.decode("utf-16"), path, depth)
        if b"\0" in data[:8192]:
            return found + [("dateityp", path, 0, "unbekanntes Binärformat, nicht prüfbar")]
        return found + text(data.decode("utf-8", "replace"), path, depth)
    except (ValueError, IndexError, struct.error, zipfile.BadZipFile, RuntimeError, NotImplementedError,
            zlib.error, subprocess.CalledProcessError) as e:
        return found + [("dateityp", path, 0, "nicht prüfbar (%s)" % type(e).__name__)]


def scan_file(path, data):
    found = [(r, "Dateiname " + path, 0, v) for r, _, _, v in scan(path, path.encode())]
    if VERBOTENE_NAMEN.search(path) and not NAMEN_OK.search(path):
        found.append(("dateityp", path, 0, "Dateityp gehört nicht in ein öffentliches Repo"))
    return found + scan(path, data)


def scan_objects(*rev_args):
    """Alle Dateistände und Nachrichten, die über die angegebenen Commits erreichbar sind."""
    found = []
    for line in git("-c", "core.quotePath=false", "rev-list", "--objects", *rev_args).decode().splitlines():
        sha, _, path = line.partition(" ")
        typ = git("cat-file", "-t", sha).decode().strip()
        if typ == "blob":
            found += scan_file(path, git("cat-file", "blob", sha))
        elif typ in ("commit", "tag"):
            msg = git("cat-file", typ, sha).partition(b"\n\n")[2]
            found += scan("%s-Nachricht %s" % (typ, sha[:8]), msg)
    return found


def report(found):
    allow = load_allow()
    seen, left = set(), []
    for rule, path, line, v in found:
        ok = rule not in NICHT_FREIGEBBAR and any(
            r == rule and w == v and (fnmatch.fnmatch(path, p) or path == ALLOWLIST_REPO) for r, p, w in allow)
        if not ok and (rule, path, line, v) not in seen:
            seen.add((rule, path, line, v))
            left.append((rule, path, line, v))
    if not left:
        return 0
    print("\n\033[31m✗ BLOCKIERT: sensible Daten gefunden, dieses Repo ist öffentlich.\033[0m\n", file=sys.stderr)
    for rule, path, line, v in left:
        shown = v if rule in ("metadaten", "dateityp") else v[:2] + "***"
        print("  [%s] %s%s: %s" % (rule, path, ":%d" % line if line else "", shown), file=sys.stderr)
    print("\nBildmetadaten entfernen:  python3 setup/privacy-guard/check.py --strip BILD  (danach git add)"
          "\nHilfe und Ausnahmen:      setup/privacy-guard/README.md\n", file=sys.stderr)
    return 1


def strip(paths):
    for p in paths:
        data = read(p, "rb")
        kind = image_kind(data)
        if kind not in (jpeg, png, webp):
            print("%s: nur JPEG, PNG und WebP" % p, file=sys.stderr)
            return 1
        bad, clean = kind(data)
        if bad:
            with open(p, "wb") as f:
                f.write(clean)
        print("%s: %s" % (p, "entfernt: " + ", ".join(bad) if bad else "war schon sauber"))
    return 0


def main(argv):
    global TERMS
    mode, args = (argv[0], argv[1:]) if argv else ("", [])
    if mode == "--strip" and args:
        return strip(args)
    TERMS = local_terms()
    if mode == "--staged":
        names = git("diff", "--cached", "--name-only", "-z", "--no-renames", "--diff-filter=ACMT").decode().split("\0")
        found = []
        for n in filter(None, names):
            if not git("ls-files", "-s", "--", ":(top,literal)" + n).startswith(b"160000"):
                found += scan_file(n, git("show", ":" + n))
        return report(found)
    if mode == "--message" and len(args) == 1:
        msg = read(args[0]).split("# ------------------------ >8")[0]
        return report(scan("Commit-Nachricht", "\n".join(
            "" if x.startswith("#") else x for x in msg.splitlines()).encode()))
    if mode == "--push" and args:
        shas = [f[1] for f in (x.split() for x in sys.stdin) if len(f) == 4 and set(f[1]) != {"0"}]
        return report(scan_objects(*shas, "--not", "--remotes=" + args[0])) if shas else 0
    if mode == "--history":
        return report(scan_objects("HEAD", *args))
    if mode == "--files" and args:
        return report([f for p in args for f in scan_file(p, read(p, "rb"))])
    print(__doc__, file=sys.stderr)
    return 2


TERMS = []
if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # Im Zweifel blockieren, nie durchwinken.
        print("✗ BLOCKIERT: Datenschutz-Prüfung fehlgeschlagen: %s: %s" % (type(e).__name__, e), file=sys.stderr)
        sys.exit(2)
