"""Tests for atomic JSON receipt writes."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from nure_dl.atomic_json import write_json_atomic


class AtomicJsonTests(unittest.TestCase):
    def test_replace_creates_readable_json(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "publish.json"
            write_json_atomic(path, {"status": "attempting", "posted": "80"})
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "attempting")
            self.assertEqual(data["posted"], "80")
            self.assertFalse(any(path.parent.glob(".publish.json.*.tmp")))

    def test_overwrite_preserves_prior_on_success(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "publish.json"
            write_json_atomic(path, {"status": "attempting", "baseline": "60"})
            write_json_atomic(path, {"status": "ok", "value": "80", "baseline": None})
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "ok")
            self.assertEqual(data["value"], "80")


if __name__ == "__main__":
    unittest.main()
