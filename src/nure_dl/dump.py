"""Dump a PDF/DOCX/DOC/IPYNB/TXT to plain text + image files for the agent to Read."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import zlib
from pathlib import Path

import olefile
import pymupdf
from docx import Document
from loguru import logger

_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
_PNG_SIG = b"\x89PNG\r\n\x1a\n"
_JPEG_SIG = b"\xff\xd8\xff"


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
    if images.exists():
        shutil.rmtree(images)
    images.mkdir()
    suffix = path.suffix.lower()
    if suffix == ".docx":
        _dump_docx(path, dest, images)
    elif suffix == ".doc":
        _dump_doc(path, dest, images)
    elif suffix == ".pdf":
        _dump_pdf(path, dest, images)
    elif suffix == ".ipynb":
        _dump_ipynb(path, dest, images)
    elif suffix in {".txt", ".md"}:
        _dump_text(path, dest)
    else:
        raise ValueError(f"unsupported type: {suffix}")
    logger.info("Dumped {} → {}", path.name, dest)
    return dest


def _safe(value: str) -> str:
    return _UNSAFE.sub("_", value).strip(" .")[:120] or "report"


def _dump_doc(path: Path, dest: Path, images: Path) -> None:
    """Convert legacy ``.doc`` via macOS ``textutil``, then dump as DOCX.

    ``textutil`` often drops embedded pictures, so recover PNG/JPEG payloads
    from OLE streams when the converted file has no images.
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
    if not any(images.iterdir()):
        _extract_ole_bitmaps(path, images)


def _extract_ole_bitmaps(path: Path, images: Path) -> None:
    """Extract validated PNG/JPEG payloads from OLE streams in a ``.doc`` file."""
    if not olefile.isOleFile(path):
        return
    seen = _existing_image_hashes(images)
    n = len(list(images.glob("img-*")))
    with olefile.OleFileIO(path) as ole:
        for entry in ole.listdir():
            data = ole.openstream(entry).read()
            n = _write_embedded_images(data, images, n, seen)


def _write_embedded_images(data: bytes, images: Path, n: int, seen: set[str]) -> int:
    start = 0
    while True:
        png_at = data.find(_PNG_SIG, start)
        jpeg_at = data.find(_JPEG_SIG, start)
        candidates = [pos for pos in (png_at, jpeg_at) if pos >= 0]
        if not candidates:
            break
        i = min(candidates)
        if i == png_at:
            end = _png_end(data, i)
            ext = ".png"
        else:
            end = _jpeg_end(data, i)
            ext = ".jpg"
        if end is None:
            start = i + 1
            continue
        chunk = data[i:end]
        digest = hashlib.sha256(chunk).hexdigest()
        start = end
        if digest in seen or len(chunk) < 64:
            continue
        seen.add(digest)
        n += 1
        (images / f"img-{n:02d}{ext}").write_bytes(chunk)
    return n


def _png_end(data: bytes, start: int) -> int | None:
    if not data.startswith(_PNG_SIG, start):
        return None
    i = start + len(_PNG_SIG)
    saw_ihdr = False
    while i + 12 <= len(data):
        length = int.from_bytes(data[i : i + 4], "big")
        ctype = data[i + 4 : i + 8]
        end = i + 12 + length
        if length < 0 or end > len(data):
            return None
        crc = int.from_bytes(data[end - 4 : end], "big")
        actual = _png_crc(data[i + 4 : end - 4])
        if crc != actual:
            return None
        if ctype == b"IHDR":
            saw_ihdr = True
        i = end
        if ctype == b"IEND":
            return i if saw_ihdr else None
    return None


def _png_crc(payload: bytes) -> int:
    return zlib.crc32(payload) & 0xFFFFFFFF


def _jpeg_end(data: bytes, start: int) -> int | None:
    if not data.startswith(_JPEG_SIG, start):
        return None
    i = start + 2
    n = len(data)
    while i < n:
        if data[i] != 0xFF:
            return None
        while i < n and data[i] == 0xFF:
            i += 1
        if i >= n:
            return None
        marker = data[i]
        i += 1
        if marker == 0xD9:
            return i
        if marker == 0xD8:
            return None
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            continue
        if i + 2 > n:
            return None
        seglen = int.from_bytes(data[i : i + 2], "big")
        if seglen < 2 or i + seglen > n:
            return None
        i += seglen
        if marker != 0xDA:
            continue
        while i < n - 1:
            if data[i] != 0xFF:
                i += 1
                continue
            nxt = data[i + 1]
            if nxt == 0x00:
                i += 2
                continue
            if nxt == 0xFF:
                i += 1
                continue
            if 0xD0 <= nxt <= 0xD7:
                i += 2
                continue
            # A marker ends this scan. Parse it in the outer loop, where
            # another SOS can start the next scan of a progressive JPEG.
            break
    return None


def _existing_image_hashes(images: Path) -> set[str]:
    hashes: set[str] = set()
    for path in images.glob("img-*"):
        if path.is_file():
            hashes.add(hashlib.sha256(path.read_bytes()).hexdigest())
    return hashes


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


def _dump_text(path: Path, dest: Path) -> None:
    (dest / "text.txt").write_text(
        path.read_text(encoding="utf-8", errors="replace"), encoding="utf-8"
    )


def _notebook_text(value: object) -> str:
    if isinstance(value, list):
        return "".join(str(part) for part in value)
    return "" if value is None else str(value)


def _dump_ipynb(path: Path, dest: Path, images: Path) -> None:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    chunks: list[str] = [f"file={path.name}"]
    image_n = 0
    for index, cell in enumerate(notebook.get("cells", [])):
        chunks.append(f"\n===== {cell.get('cell_type', 'cell')} {index} =====")
        chunks.append(_notebook_text(cell.get("source")))
        for output in cell.get("outputs", []):
            if "text" in output:
                chunks.append("--- stdout ---")
                chunks.append(_notebook_text(output.get("text")))
            data = output.get("data") or {}
            if "text/plain" in data:
                chunks.append("--- text/plain ---")
                chunks.append(_notebook_text(data.get("text/plain")))
            for mime, ext in (("image/png", ".png"), ("image/jpeg", ".jpg")):
                if mime not in data:
                    continue
                image_n += 1
                raw = _notebook_text(data.get(mime))
                (images / f"img-{image_n:02d}{ext}").write_bytes(base64.b64decode(raw))
                chunks.append(f"[image img-{image_n:02d}{ext}]")
            if output.get("ename"):
                chunks.append(
                    f"--- error {output.get('ename')}: {output.get('evalue')} ---"
                )
    (dest / "text.txt").write_text("\n".join(chunks), encoding="utf-8")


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
