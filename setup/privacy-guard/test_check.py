#!/usr/bin/env python3
"""Tests der Datenschutz-Prüfung. Testwerte sind erfunden und zerlegt, damit die Sperre sie hier nicht meldet."""
import base64
import importlib.util
import io
import os
import struct
import unittest
import zipfile
import zlib

spec = importlib.util.spec_from_file_location(
    "check", os.path.join(os.path.dirname(os.path.abspath(__file__)), "check.py"))
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def seg(marker, body):
    return b"\xff" + bytes([marker]) + struct.pack(">H", len(body) + 2) + body


def jpg(*segs, tail=b""):
    return b"\xff\xd8" + b"".join(segs) + seg(0xDA, b"\0" * 6) + b"\x01\xff\x00\x02" + b"\xff\xd9" + tail


# Orientierung 6 plus GPS-Verweis
EXIF = seg(0xE1, b"Exif\0\0II*\0\x08\0\0\0\x02\0" + struct.pack("<HHIHH", 0x112, 3, 1, 6, 0)
           + struct.pack("<HHII", 0x8825, 4, 1, 38) + b"\0" * 4)


def chunk(t, b):
    return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))


def png(*extra):
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", b"\0" * 13) + b"".join(extra) + chunk(b"IEND", b"")


def box(t, b):
    return struct.pack(">I", len(b) + 8) + t + b


def rules(data, path="x.txt"):
    return {f[0] for f in c.scan_file(path, data if isinstance(data, bytes) else data.encode())}


class Test(unittest.TestCase):
    def test_text_blockiert(self):
        for rule, s in [
            ("seriennummer", "/dev/serial/by-id/usb-1a86_USB_Single_Serial_" + "9Z99000001-if00"),
            ("seriennummer", "| Serien" + "nummer | AB12CD34 |"),
            ("seriennummer", 'ATTRS{serial}==' + '"AB12CD34"'),
            ("mac-adresse", "a4:5e:60:" + "12:34:56"),
            ("ip-adresse", "192.168." + "1.20"),
            ("standort", "52.5163" + "12, 13.377701"),
            ("standort", '"latitude": ' + "52.516312"),
            ("standort", "52°30'" + "59.1\"N"),
            ("standort", "https://maps.app." + "goo.gl/abc123"),
            ("adresse", "Muster" + "straße 12"),
            ("telefon", "+49 " + "170 1234567"),
            ("e-mail", "max.muster" + "@firma.de"),
            ("home-pfad", "/home/" + "max/x"),
            ("geheimnis", "hf_" + "a" * 34),
            ("geheimnis", "api_key = " + '"abcdefgh1234"'),
            ("geheimnis", "-----BEGIN OPENSSH " + "PRIVATE KEY-----"),
        ]:
            with self.subTest(rule=rule):
                self.assertIn(rule, rules(s))

    def test_text_erlaubt(self):
        for s in ["/dev/serial/by-id/usb-1a86_USB_Single_Serial_<SERIENNUMMER>-if00", "/dev/ttyACM0",
                  "Serial: siehe Aufkleber", "git@github.com:x/y.git", "/home/<name>/x", "a@example.com",
                  "0.1234, 0.5678, 0.9123", "Verfahrweg 30 mm", "HF_TOKEN=$HF_TOKEN", "2026-12-16 11:21:28"]:
            with self.subTest(s=s):
                self.assertEqual(rules(s), set())

    def test_dateinamen(self):
        self.assertIn("dateityp", rules("x", ".env"))
        self.assertIn("dateityp", rules("x", "a/tour.gpx"))
        self.assertEqual(rules("x", ".env.example"), set())

    def test_jpeg(self):
        self.assertEqual(rules(jpg(seg(0xE0, b"JFIF\0" + b"\0" * 9))), set())
        for bad in (EXIF, seg(0xFE, b"hallo"), seg(0xED, b"Photoshop 3.0\0")):
            self.assertIn("metadaten", rules(jpg(bad)))
        self.assertIn("metadaten", rules(jpg(tail=b"video")))

    def test_jpeg_strip(self):
        clean = c.jpeg(jpg(EXIF, seg(0xFE, b"hallo"), tail=b"video"))[1]
        self.assertEqual(c.jpeg(clean), ([], clean))
        self.assertIn(struct.pack("<HHIHH", 0x112, 3, 1, 6, 0), clean)
        self.assertNotIn(b"\x25\x88", clean)

    def test_png(self):
        self.assertEqual(rules(png(chunk(b"tEXt", b"Software\0Matplotlib"))), set())
        dirty = png(chunk(b"eXIf", b"x"), chunk(b"tEXt", b"Author\0Max"))
        self.assertIn("metadaten", rules(dirty))
        self.assertEqual(c.png(dirty)[1], png())

    def test_webp(self):
        body = b"WEBP" + b"VP8 \x02\0\0\0xx" + b"EXIF\x02\0\0\0xx"
        dirty = b"RIFF" + struct.pack("<I", len(body)) + body
        self.assertIn("metadaten", rules(dirty))
        self.assertEqual(rules(c.webp(dirty)[1]), set())

    def test_video(self):
        ftyp = box(b"ftyp", b"isom" + b"\0" * 4)
        too = box(b"udta", box(b"meta", b"\0" * 4 + box(b"hdlr", b"\0" * 24) + box(b"ilst", box(b"\xa9too", b"Lavf"))))
        self.assertEqual(rules(ftyp + box(b"moov", too)), set())
        self.assertIn("metadaten", rules(ftyp + box(b"moov", box(b"udta", box(b"\xa9xyz", b"+52+13/")))))
        tele = box(b"trak", box(b"mdia", box(b"hdlr", b"\0" * 8 + b"meta" + b"\0" * 12)))
        self.assertIn("metadaten", rules(ftyp + box(b"moov", tele)))

    def test_video_spurname(self):
        def trak(typ, body):
            return box(b"ftyp", b"isom" + b"\0" * 4) + box(b"moov", box(b"trak", box(b"udta", box(typ, body))))
        self.assertEqual(rules(trak(b"name", b"Stereo")), set())
        self.assertEqual(rules(trak(b"titl", b"\0\0\0\0\x55\xc4Stereo\0")), set())
        self.assertIn("metadaten", rules(trak(b"name", b"Max Muster")))
        self.assertIn("metadaten", rules(trak(b"name", b"Stereo Max")))
        self.assertIn("metadaten", rules(trak(b"\xa9xyz", b"Stereo")))
        ohne_trak = box(b"ftyp", b"isom" + b"\0" * 4) + box(b"moov", box(b"udta", box(b"name", b"Stereo")))
        self.assertIn("metadaten", rules(ohne_trak))

    def test_verschachtelt(self):
        dirty = jpg(EXIF, seg(0xE2, b"ICC_PROFILE\0" + b"\0" * 300))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("a.jpg", dirty)
        self.assertIn("metadaten", rules(buf.getvalue()))
        self.assertIn("metadaten", rules(b'"' + base64.b64encode(dirty) + b'"'))

    def test_pdf_autor(self):
        self.assertIn("autor-metadaten", {f[0] for f in self.pdf(b"(Max Muster)")})
        self.assertEqual(self.pdf(b"(anonymous)"), [])

    def pdf(self, author):
        which, c.shutil.which = c.shutil.which, lambda _: None
        try:
            return c.pdf(b"%PDF-1.4\n<< /Author " + author + b" >>", "x.pdf", 0)
        finally:
            c.shutil.which = which

    def test_unbekanntes_blockiert(self):
        self.assertIn("dateityp", rules(b"\0\0\0\x18ftypheic" + b"\0" * 12))
        self.assertIn("dateityp", rules(b"\x01\x02\0\x03"))
        self.assertIn("dateityp", rules(b"\xff\xd8\xff\xe0kaputt"))

    def test_sperrliste(self):
        c.TERMS = [("sperrliste", "geheimwort")]
        try:
            self.assertIn("sperrliste", rules("Das GeheimWort hier"))
        finally:
            c.TERMS = []


if __name__ == "__main__":
    unittest.main()
