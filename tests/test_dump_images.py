"""Tests for dump image extraction and rerun cleanup."""

from __future__ import annotations

import struct
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from docx.shared import Inches

from nure_dl.dump import _jpeg_end, _png_end, _write_embedded_images, dump_report


def _png_bytes() -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    raw = b"\x00\x00\x00\x00"
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def _jpeg_with_thumbnail() -> bytes:
    thumbnail = b"\xff\xd8\xff\xd9"
    app1_payload = b"Exif\x00\x00" + thumbnail
    app1 = b"\xff\xe1" + struct.pack(">H", len(app1_payload) + 2) + app1_payload
    # Minimal SOS + EOI after headers; entropy is empty.
    sos = b"\xff\xda" + struct.pack(">H", 8) + b"\x00" * 6
    return b"\xff\xd8" + app1 + sos + b"\xff\xd9"


class DumpImageParserTests(unittest.TestCase):
    def test_png_parser_requires_valid_chunks(self) -> None:
        png = _png_bytes()
        self.assertEqual(_png_end(png + b"junk", 0), len(png))
        self.assertIsNone(_png_end(b"\x89PNG\r\n\x1a\nIEND" + b"\x00" * 20, 0))

    def test_jpeg_parser_skips_exif_thumbnail(self) -> None:
        jpeg = _jpeg_with_thumbnail()
        self.assertEqual(_jpeg_end(jpeg, 0), len(jpeg))

    def test_jpeg_parser_does_not_combine_truncated_and_following_images(self) -> None:
        jpeg = _jpeg_with_thumbnail()
        self.assertIsNone(_jpeg_end(jpeg[:-2] + jpeg, 0))

    def test_embedded_writer_keeps_multi_scan_jpeg_instead_of_thumbnail(self) -> None:
        thumbnail = _jpeg_with_thumbnail()[:-2] + b"\x11" * 64 + b"\xff\xd9"
        app1_payload = b"Exif\x00\x00" + thumbnail
        app1 = b"\xff\xe1" + struct.pack(">H", len(app1_payload) + 2) + app1_payload
        sos = b"\xff\xda\x00\x08" + b"\x00" * 6
        # A length-prefixed table marker separates the two entropy-coded scans.
        jpeg = (
            b"\xff\xd8"
            + app1
            + sos
            + b"\x12\xff\x00\x34"
            + b"\xff\xc4\x00\x03\x00"
            + sos
            + b"\x56\xff\xd9"
        )
        with TemporaryDirectory() as tmp:
            images = Path(tmp)
            n = _write_embedded_images(b"prefix" + jpeg + b"suffix", images, 0, set())
            self.assertEqual(n, 1)
            self.assertEqual((images / "img-01.jpg").read_bytes(), jpeg)

    def test_embedded_writer_skips_duplicate_hashes(self) -> None:
        png = _png_bytes()
        with TemporaryDirectory() as tmp:
            images = Path(tmp)
            n = _write_embedded_images(png + png, images, 0, set())
            self.assertEqual(n, 1)
            self.assertEqual(len(list(images.glob("img-*"))), 1)


class DumpReportCleanupTests(unittest.TestCase):
    def test_rerun_replaces_previous_images(self) -> None:
        png = _png_bytes()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "report.docx"
            document = Document()
            image_path = root / "pic.png"
            image_path.write_bytes(png)
            document.add_picture(str(image_path), width=Inches(1))
            document.save(src)
            out = root / "out"
            first = dump_report(src, out)
            leftover = first / "images" / "img-99.png"
            leftover.write_bytes(png)
            dump_report(src, out)
            names = sorted(path.name for path in (first / "images").iterdir())
            self.assertEqual(names, ["img-01.png"])


if __name__ == "__main__":
    unittest.main()
