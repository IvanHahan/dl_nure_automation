"""Tests for notebook and plain-text dump support."""

from __future__ import annotations

import base64
import json
import struct
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

from nure_dl.dump import dump_report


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


class DumpTextTests(unittest.TestCase):
    def test_txt_and_md_copy_source_text(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "out"
            for name, body in (
                ("notes.txt", "plain notes"),
                ("readme.md", "# heading"),
            ):
                src = root / name
                src.write_text(body, encoding="utf-8")
                dest = dump_report(src, out)
                self.assertEqual((dest / "text.txt").read_text(encoding="utf-8"), body)
                self.assertEqual(list((dest / "images").iterdir()), [])


class DumpNotebookTests(unittest.TestCase):
    def test_ipynb_dumps_cells_outputs_and_images(self) -> None:
        png = _png_bytes()
        notebook = {
            "cells": [
                {
                    "cell_type": "markdown",
                    "source": ["# Lab\n", "intro"],
                },
                {
                    "cell_type": "code",
                    "source": "print(1)\n",
                    "outputs": [
                        {"output_type": "stream", "text": ["1\n"]},
                        {
                            "output_type": "display_data",
                            "data": {
                                "text/plain": "<Figure>",
                                "image/png": base64.b64encode(png).decode("ascii"),
                            },
                        },
                        {
                            "output_type": "error",
                            "ename": "ValueError",
                            "evalue": "bad",
                        },
                    ],
                },
            ]
        }
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "lab.ipynb"
            src.write_text(json.dumps(notebook), encoding="utf-8")
            dest = dump_report(src, root / "out")
            text = (dest / "text.txt").read_text(encoding="utf-8")
            self.assertIn("file=lab.ipynb", text)
            self.assertIn("===== markdown 0 =====", text)
            self.assertIn("# Lab\nintro", text)
            self.assertIn("===== code 1 =====", text)
            self.assertIn("print(1)", text)
            self.assertIn("--- stdout ---", text)
            self.assertIn("1\n", text)
            self.assertIn("--- text/plain ---", text)
            self.assertIn("<Figure>", text)
            self.assertIn("[image img-01.png]", text)
            self.assertIn("--- error ValueError: bad ---", text)
            self.assertEqual((dest / "images" / "img-01.png").read_bytes(), png)

    def test_unsupported_suffix_still_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            src = Path(tmp) / "notes.csv"
            src.write_text("a,b\n", encoding="utf-8")
            with self.assertRaises(ValueError) as raised:
                dump_report(src, Path(tmp) / "out")
            self.assertIn("unsupported type: .csv", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
