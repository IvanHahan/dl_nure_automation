"""Dump a PDF/DOCX/DOC to plain text + image files for the agent to Read."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pymupdf
from docx import Document
from loguru import logger

_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')


def dump_dir_for(path: Path, out_dir: Path) -> Path:
    """Directory where `dump_report` would write this file's text/images."""
    return out_dir.expanduser().resolve() / _safe(path.stem)


def dump_report(path: Path, out_dir: Path) -> Path:
    path = path.expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    dest = dump_dir_for(path, out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    images = dest / "images"
    images.mkdir(exist_ok=True)
    suffix = path.suffix.lower()
    if suffix == ".docx":
        _dump_docx(path, dest, images)
    elif suffix == ".doc":
        _dump_doc(path, dest, images)
    elif suffix == ".pdf":
        _dump_pdf(path, dest, images)
    else:
        raise ValueError(f"unsupported type: {suffix}")
    logger.info("Dumped {} → {}", path.name, dest)
    return dest


def _safe(value: str) -> str:
    return _UNSAFE.sub("_", value).strip(" .")[:120] or "report"


def _dump_doc(path: Path, dest: Path, images: Path) -> None:
    """Convert legacy ``.doc`` via macOS ``textutil``, then dump as DOCX.

    ``textutil`` often drops embedded pictures, so also carve PNG/JPEG blobs
    from the OLE compound file into ``images/``.
    """
    textutil = shutil.which("textutil")
    if textutil is None:
        raise ValueError(
            "unsupported type: .doc (install macOS textutil or convert to .docx/.pdf)"
        )
    with tempfile.TemporaryDirectory(prefix="nure-doc-") as tmp:
        converted = Path(tmp) / "converted.docx"
        result = subprocess.run(
            [textutil, "-convert", "docx", "-output", str(converted), str(path)],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0 or not converted.is_file():
            detail = (result.stderr or result.stdout or "").strip()
            raise ValueError(
                "failed to convert .doc via textutil"
                + (f": {detail}" if detail else "")
            )
        _dump_docx(converted, dest, images)
    _extract_ole_bitmaps(path, images)


def _extract_ole_bitmaps(path: Path, images: Path) -> None:
    """Best-effort carve of PNG/JPEG payloads embedded in a ``.doc`` OLE file."""
    data = path.read_bytes()
    existing = sorted(images.glob("img-*"))
    n = len(existing)
    for sig, end_marker, ext in (
        (b"\x89PNG\r\n\x1a\n", b"IEND", ".png"),
        (b"\xff\xd8\xff", b"\xff\xd9", ".jpg"),
    ):
        start = 0
        while True:
            i = data.find(sig, start)
            if i < 0:
                break
            if ext == ".png":
                end = data.find(end_marker, i)
                if end < 0:
                    break
                end += 8  # IEND + CRC
            else:
                end = data.find(end_marker, i + 3)
                if end < 0:
                    break
                end += 2
            chunk = data[i:end]
            if len(chunk) < 64:
                start = i + 1
                continue
            n += 1
            (images / f"img-{n:02d}{ext}").write_bytes(chunk)
            start = end


def _dump_docx(path: Path, dest: Path, images: Path) -> None:
    doc = Document(path)
    chunks: list[str] = [p.text for p in doc.paragraphs]
    # Listings are often pasted into Word tables — include them
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text = cell.text.strip()
                if text:
                    chunks.append(text)
    (dest / "text.txt").write_text("\n".join(chunks), encoding="utf-8")

    n = 0
    for rel in doc.part.rels.values():
        if "image" not in rel.reltype:
            continue
        n += 1
        part = rel.target_part
        ext = {
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/gif": ".gif",
            "image/webp": ".webp",
        }.get(getattr(part, "content_type", ""), ".bin")
        (images / f"img-{n:02d}{ext}").write_bytes(part.blob)


def _dump_pdf(path: Path, dest: Path, images: Path) -> None:
    pdf = pymupdf.open(path)
    pages: list[str] = []
    n = 0
    for page in pdf:
        pages.append(page.get_text())
        for img in page.get_images(full=True):
            n += 1
            extracted = pdf.extract_image(img[0])
            ext = "." + (extracted.get("ext") or "bin")
            (images / f"img-{n:02d}{ext}").write_bytes(extracted["image"])
    (dest / "text.txt").write_text("\n".join(pages), encoding="utf-8")
