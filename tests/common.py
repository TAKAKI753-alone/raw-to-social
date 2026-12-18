#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared helpers for the raw-to-social Python tests.

Nothing here needs a real camera RAW: ``make_raw`` writes minimal TIFF-based
RAW files (ARW/DNG/NEF/CR2/PEF shaped) with one or two embedded JPEGs, which
is exactly what the exporter consumes.

The helpers deliberately use only the standard library + Pillow; the marker
parser below is an independent check of the saved JPEG headers (it does not
import the exporter's own verification code).
"""
from __future__ import annotations

import io
import os
import struct
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from PIL import Image, ImageDraw

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
SKILL_DIR = REPO_ROOT / "assets" / "raw-to-social"
SCRIPT = SKILL_DIR / "scripts" / "raw_to_social.py"

# Make the CLI importable for pure-function tests.
SCRIPTS_DIR = SKILL_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

RED = (220, 30, 30)
GREEN = (30, 190, 40)
BLUE = (30, 60, 220)
YELLOW = (230, 210, 30)
GREY = (128, 128, 128)

# 3x2 colour grid used by the pure orientation tests
GRID_COLORS = {
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
    "yellow": (255, 255, 0),
    "cyan": (0, 255, 255),
    "magenta": (255, 0, 255),
}


# --------------------------------------------------------------------------
# Temp dirs
# --------------------------------------------------------------------------
def make_tempdir(prefix: str = "rts_") -> Path:
    """Create a scratch directory with normal permissions and return its path.

    ``tempfile.mkdtemp`` creates 0o700 directories, which on Windows becomes a
    restrictive ACL; under locked-down/restricted-token sandboxes the creating
    process can then no longer write into it.  Plain ``mkdir`` inherits the
    parent's permissions and works everywhere.  Set RAW_TO_SOCIAL_TEST_TMP to
    choose the base folder (defaults to the system temp dir).
    """
    base = Path(os.environ.get("RAW_TO_SOCIAL_TEST_TMP") or tempfile.gettempdir())
    base.mkdir(parents=True, exist_ok=True)
    d = base / (prefix + uuid.uuid4().hex[:12])
    d.mkdir()
    return d


# --------------------------------------------------------------------------
# Synthetic images / RAW fixtures
# --------------------------------------------------------------------------
def test_jpeg(width: int, height: int, blocks=(), bg=(128, 128, 128), quality: int = 96) -> bytes:
    """Return JPEG bytes for a solid background with coloured rectangles.

    blocks: iterable of (x0, y0, x1, y1, (r, g, b)) in stored pixel space.
    """
    im = Image.new("RGB", (width, height), bg)
    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1, color in blocks:
        d.rectangle([x0, y0, x1, y1], fill=color)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, subsampling=0, optimize=True, progressive=False)
    return buf.getvalue()


def jpeg_size(blob: bytes):
    with Image.open(io.BytesIO(blob)) as im:
        return im.size


def _pack_ifd(entries, next_off: int) -> bytes:
    out = struct.pack("<H", len(entries))
    for tag, typ, cnt, val in entries:
        out += struct.pack("<HHI", tag, typ, cnt) + val
    out += struct.pack("<I", next_off)
    return out


def _short(v: int) -> bytes:
    return struct.pack("<H", v) + b"\0\0"


def _long(v: int) -> bytes:
    return struct.pack("<I", v)


def _ascii4(s: str) -> bytes:
    b = s.encode("ascii")[:3] + b"\0"
    return b.ljust(4, b"\0")


def make_raw(path, *, full: bytes | None = None, preview: bytes | None = None,
             orientation: int = 1, colorspace: int = 1, raw_dims=None,
             scan_only: bool = False, model: str = "TST") -> Path:
    """Write a minimal TIFF-based RAW with embedded JPEG(s).

    * ``full``    - full-size embedded JPEG (referenced by IFD0, or by IFD1
                    when a preview is also present).
    * ``preview`` - optional smaller preview JPEG referenced by IFD0 (the
                    exporter must pick the largest, i.e. ``full``).
    * ``scan_only`` - do not reference any JPEG from the IFDs; append ``full``
                    after the IFD data so only the SOI-scan fallback can find it.
    * ``raw_dims`` - declared raw dimensions (IFD 0x0100/0x0101); defaults to
                    the full JPEG dims.  Make it larger than the embedded JPEG
                    to simulate a preview-sized embedded source.
    * ``orientation`` / ``colorspace`` - IFD0 Orientation (0x0112) and
                    ExifIFD ColorSpace (0xA001).
    """
    path = Path(path)
    if scan_only:
        if full is None:
            raise ValueError("scan_only needs full JPEG bytes")
    elif full is None and preview is None:
        raise ValueError("need full and/or preview JPEG bytes")
    full_dims = jpeg_size(full) if full is not None else None
    preview_dims = jpeg_size(preview) if preview is not None else None
    if raw_dims is None:
        raw_dims = full_dims if full_dims is not None else preview_dims

    use_preview_ifd = (preview is not None and full is not None and not scan_only)
    if scan_only:
        keys0 = ["w", "h", "ori", "model", "exif"]
        keys1 = []
    elif use_preview_ifd:
        keys0 = ["w", "h", "ori", "model", "exif", "joff", "jlen"]
        keys1 = ["w", "h", "joff", "jlen"]
    else:
        keys0 = ["w", "h", "ori", "model", "exif", "joff", "jlen"]
        keys1 = []

    n0, n1, ne = len(keys0), len(keys1), 2  # Exif IFD: ColorSpace + GPS pointer
    ifd0_off = 8
    ifd0_end = ifd0_off + 2 + n0 * 12 + 4
    ifd1_off = ifd0_end if keys1 else 0
    ifd1_end = ifd1_off + 2 + n1 * 12 + 4 if keys1 else ifd0_end
    exif_off = ifd1_end
    exif_end = exif_off + 2 + ne * 12 + 4
    data_off = exif_end + (exif_end % 2)

    if scan_only:
        full_off = data_off
        preview_off = None
    elif use_preview_ifd:
        preview_off = data_off
        full_off = data_off + len(preview) + (len(preview) % 2)
    else:
        full_off = data_off
        preview_off = None

    first_joff = preview_off if use_preview_ifd else full_off
    first_jlen = len(preview) if use_preview_ifd else len(full)

    entries0 = []
    for k in keys0:
        if k == "w":
            entries0.append((0x0100, 4, 1, _long(int(raw_dims[0]))))
        elif k == "h":
            entries0.append((0x0101, 4, 1, _long(int(raw_dims[1]))))
        elif k == "ori":
            entries0.append((0x0112, 3, 1, _short(int(orientation))))
        elif k == "model":
            entries0.append((0x0110, 2, 4, _ascii4(model)))
        elif k == "exif":
            entries0.append((0x8769, 4, 1, _long(exif_off)))
        elif k == "joff":
            entries0.append((0x0201, 4, 1, _long(first_joff)))
        elif k == "jlen":
            entries0.append((0x0202, 4, 1, _long(first_jlen)))
    entries1 = []
    if keys1:
        for k in keys1:
            if k == "w":
                entries1.append((0x0100, 4, 1, _long(int(full_dims[0]))))
            elif k == "h":
                entries1.append((0x0101, 4, 1, _long(int(full_dims[1]))))
            elif k == "joff":
                entries1.append((0x0201, 4, 1, _long(full_off)))
            elif k == "jlen":
                entries1.append((0x0202, 4, 1, _long(len(full))))
    # A fake GPS pointer tag in the Exif IFD (a real camera writes one); the
    # exporter must never copy it into the output.  Tag 0x8825 -> GPS IFD.
    entries_exif = [(0xA001, 3, 1, _short(int(colorspace)))]
    entries_exif.append((0x8825, 4, 1, _long(0)))  # empty GPS IFD pointer (metadata marker)

    buf = bytearray(b"II" + struct.pack("<H", 42) + struct.pack("<I", 8))
    buf += _pack_ifd(entries0, ifd1_off if keys1 else 0)
    if keys1:
        buf += _pack_ifd(entries1, 0)
    buf += _pack_ifd(entries_exif, 0)
    if len(buf) % 2:
        buf += b"\0"
    assert len(buf) == data_off, (len(buf), data_off)
    if scan_only:
        buf += full
    else:
        if use_preview_ifd:
            buf += preview
            if len(preview) % 2:
                buf += b"\0"
        buf += full
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(buf))
    return path


# --------------------------------------------------------------------------
# CLI runner + independent JPEG header parsing
# --------------------------------------------------------------------------
def run_cli(*args, cwd=None, timeout: int = 240):
    """Run the CLI as a subprocess and return CompletedProcess (text)."""
    cmd = [sys.executable, str(SCRIPT)] + [str(a) for a in args]
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("RAW_TO_SOCIAL_DEBUG", None)
    return subprocess.run(
        cmd, cwd=str(cwd) if cwd is not None else None,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, env=env,
    )


_MARKER_NAMES = {
    0xE0: "APP0", 0xE1: "APP1", 0xE2: "APP2", 0xED: "APP13", 0xEE: "APP14",
    0xDB: "DQT", 0xC0: "SOF0", 0xC1: "SOF1", 0xC2: "SOF2", 0xC4: "DHT",
    0xDD: "DRI", 0xFE: "COM", 0xDA: "SOS", 0xD9: "EOI",
}


def jpeg_markers(data: bytes):
    """Parse the JPEG marker stream up to SOS.  Returns [(name, payload)]."""
    out = []
    i = 2
    n = len(data)
    while i < n - 1:
        if data[i] != 0xFF:
            i += 1
            continue
        while i < n and data[i] == 0xFF:
            i += 1
        if i >= n:
            break
        m = data[i]
        i += 1
        if m == 0xDA:
            out.append(("SOS", b""))
            break
        if m == 0xD9:
            out.append(("EOI", b""))
            break
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            continue
        if i + 2 > n:
            break
        ln = int.from_bytes(data[i:i + 2], "big")
        payload = data[i + 2:i + ln]
        out.append((_MARKER_NAMES.get(m, f"0x{m:02X}"), payload))
        i += ln
    return out


def inspect_jpeg(path) -> dict:
    """Independent summary of a saved JPEG (headers parsed by hand + Pillow)."""
    data = Path(path).read_bytes()
    markers = jpeg_markers(data)
    names = [m[0] for m in markers]
    info = {
        "bytes": len(data),
        "marker_names": names,
        "has_app1": "APP1" in names,
        "has_com": "COM" in names,
        "has_app13": "APP13" in names,
        "has_app14": "APP14" in names,
        "ica_chunks": 0,
    }
    icc_parts = []
    for name, payload in markers:
        if name == "SOF0":
            info["sof"] = "SOF0"
            info["precision"] = payload[0]
            info["height"] = int.from_bytes(payload[1:3], "big")
            info["width"] = int.from_bytes(payload[3:5], "big")
            ncomp = payload[5]
            info["ncomp"] = ncomp
            comps = []
            for ci in range(ncomp):
                hv = payload[7 + ci * 3]
                comps.append((hv >> 4, hv & 0x0F))
            info["comps"] = comps
            info["sampling"] = "4:4:4" if all(c == (1, 1) for c in comps) else str(comps)
        elif name == "SOF2":
            info["sof"] = "SOF2"
        elif name == "APP2" and payload.startswith(b"ICC_PROFILE\x00"):
            icc_parts.append(payload[14:])
    info["icc_bytes"] = sum(len(p) for p in icc_parts)
    if icc_parts:
        icc = b"".join(icc_parts)
        info["icc_bytes"] = len(icc)
        try:
            from PIL import ImageCms
            desc = ImageCms.getProfileDescription(
                ImageCms.ImageCmsProfile(io.BytesIO(icc))).strip()
            info["icc_desc"] = desc
        except Exception as e:  # pragma: no cover
            info["icc_desc"] = f"<unparseable: {e}>"
    else:
        info["icc_desc"] = ""
    with Image.open(path) as im:
        im.load()
        info["mode"] = im.mode
        info["exif_tags"] = len(dict(im.getexif()))
        info["jpeg_progressive"] = bool(im.info.get("progressive", False))
    # GPS-like byte patterns must not survive in the headers
    info["has_gps_bytes"] = b"GPS" in data[:4096]
    return info


# --------------------------------------------------------------------------
# Color helpers for content / orientation assertions
# --------------------------------------------------------------------------
def sample_rgb(im, x: int, y: int):
    return im.getpixel((int(x), int(y)))


def is_red(rgb):
    r, g, b = rgb
    return r > 160 and g < 110 and b < 110


def is_green(rgb):
    r, g, b = rgb
    return g > 130 and r < 120 and b < 120


def is_blue(rgb):
    r, g, b = rgb
    return b > 150 and r < 110 and g < 130


def is_yellow(rgb):
    r, g, b = rgb
    return r > 170 and g > 150 and b < 100


def is_grey(rgb):
    r, g, b = rgb
    return abs(r - g) < 28 and abs(g - b) < 28 and 80 <= r <= 180
