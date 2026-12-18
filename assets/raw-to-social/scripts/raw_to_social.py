#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""raw-to-social — export RAW photos to social-media-ready sRGB JPEGs.

The pipeline is built around the *camera-rendered JPEG embedded in the RAW*:
every Sony ARW (and many TIFF-based DNG/NEF/CR2/PEF files) carries a
full-resolution JPEG produced by the camera's own imaging pipeline.  This tool
byte-extracts the largest embedded JPEG, orients it, downsamples it with
Lanczos and saves a clean, metadata-free sRGB JPEG for sharing.

Default deliverable
-------------------
* Long edge 2048 px, never upscaled, aspect preserved.
* JPEG quality 92, 4:4:4, baseline, optimized Huffman tables.
* Embedded sRGB IEC61966-2.1 ICC profile.
* Light luminance-only unsharp mask (radius 0.8 px, 55 %, threshold 3).
* No EXIF / GPS / XMP / comment segments; only APP0 + APP2 (ICC).
* Output named ``<stem>.jpg`` in ``select/`` (beside ``--input``; ``./select``
  for explicit file arguments), or in ``--out`` when given.

Safety
------
* The RAW originals are opened read-only and never modified.
* Existing outputs abort the run during preflight, before anything is written;
  ``--force`` is required to overwrite.
* ``--dry-run`` and ``--check`` write nothing.

This is NOT a raw developer: it does not recover highlights, relight, change
the camera colour/tone look or upscale.  The result is exactly the camera's
own JPEG rendering, re-framed and re-encoded for the web.

Requires Python 3.10+, Pillow >= 9.1 and numpy (see requirements.txt).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import platform
import re
import struct
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

TOOL_NAME = "raw-to-social"
__version__ = "0.1.0"
MIN_PYTHON = (3, 10)

# --------------------------------------------------------------------------
# Optional heavy dependencies (imported lazily so --help/--version/--check
# still work when Pillow or numpy is missing).
# --------------------------------------------------------------------------
_IMPORT_ERROR: str | None = None
try:
    import numpy as np
    from PIL import Image, ImageCms, ImageDraw, ImageFilter, ImageFont
    from PIL import __version__ as PILLOW_VERSION
except Exception as _exc:  # pragma: no cover - only when deps are missing
    _IMPORT_ERROR = f"{type(_exc).__name__}: {_exc}"
    np = None  # type: ignore[assignment]
    Image = None  # type: ignore[assignment]
    ImageCms = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageFilter = None  # type: ignore[assignment]
    ImageFont = None  # type: ignore[assignment]
    PILLOW_VERSION = None  # type: ignore[assignment]

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------
SUPPORTED_EXTENSIONS = (".arw", ".dng", ".nef", ".cr2", ".pef")
TESTED_EXTENSIONS = (".arw",)
DEFAULT_LONG_EDGE = 2048
DEFAULT_QUALITY = 92
DEFAULT_SHARPEN = "light"
DEFAULT_CROP_ANCHOR = "center"
DEFAULT_CONTACT_SHEET_COLUMNS = 4
CROP_ANCHORS = ("center", "top", "bottom", "left", "right")

# Luminance-only unsharp presets: name -> (radius px, percent, threshold)
SHARPEN_PRESETS = {
    "none": None,
    "light": (0.8, 55, 3),
    "medium": (1.0, 75, 3),
}

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_PREFLIGHT = 2  # bad input selection, existing outputs, unwritable destination

# sRGB ICC profiles.  On Windows the system "sRGB IEC61966-2.1" profile is used
# (3144 B, same bytes as the delivered reference set).  Elsewhere LittleCMS's
# built-in sRGB is used, which changes only the embedded profile bytes, not
# the pixels.
SRGB_PROFILE_CANDIDATES = [
    Path(r"C:\Windows\System32\spool\drivers\color\sRGB Color Space Profile.icm"),
    Path(r"C:\Windows\System32\spool\drivers\color\sRGB Color Space Profile.icc"),
    Path("/usr/share/color/icc/colord/sRGB.icc"),
    Path("/usr/share/color/icc/sRGB.icc"),
]
ADOBE_RGB_CANDIDATES = [
    Path(r"C:\Windows\System32\spool\drivers\color\AdobeRGB1998.icc"),
    Path("/usr/share/color/icc/colord/AdobeRGB1998.icc"),
]

_SRGB_ICC: bytes | None = None
_SRGB_ICC_SOURCE: str | None = None

TYPE_SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8}

CONTACT_CELL_W = 400
CONTACT_CELL_H = 600
CONTACT_LABEL_H = 28
CONTACT_PAD = 14
CONTACT_BG = (24, 24, 24)


class CliError(Exception):
    """A user-facing error that should end the run with a clean message."""


# ==========================================================================
# sRGB ICC handling
# ==========================================================================
def load_srgb_icc() -> tuple[bytes, str]:
    """Return (icc_bytes, source).  Windows system profile first, then LittleCMS."""
    for p in SRGB_PROFILE_CANDIDATES:
        try:
            data = p.read_bytes()
            prof = ImageCms.ImageCmsProfile(io.BytesIO(data))
            desc = ImageCms.getProfileDescription(prof).strip()
            if "sRGB" in desc:
                return data, f"system profile: {p}"
        except Exception:
            continue
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes(), "LittleCMS built-in sRGB"


def srgb_icc() -> bytes:
    global _SRGB_ICC, _SRGB_ICC_SOURCE
    if _SRGB_ICC is None:
        _SRGB_ICC, _SRGB_ICC_SOURCE = load_srgb_icc()
    return _SRGB_ICC


def srgb_icc_source() -> str:
    srgb_icc()
    return _SRGB_ICC_SOURCE or ""


def icc_description(icc: bytes | None) -> str:
    if not icc:
        return ""
    try:
        return ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(icc))).strip()
    except Exception:
        return "<unparseable>"


# ==========================================================================
# TIFF / EXIF parsing and embedded-JPEG extraction
# ==========================================================================
def _ifd_entries(data: bytes, base: int, off: int, endian: str):
    """Return ([(tag, type, count, value_field_raw)], next_ifd_offset)."""
    if off <= 0 or off + 2 > len(data):
        return [], 0
    n = struct.unpack_from(endian + "H", data, base + off)[0]
    entries = []
    for i in range(n):
        e = base + off + 2 + i * 12
        if e + 12 > len(data):
            break
        tag, typ, cnt = struct.unpack_from(endian + "HHI", data, e)
        entries.append((tag, typ, cnt, data[e + 8:e + 12]))
    nxt_pos = base + off + 2 + n * 12
    nxt = struct.unpack_from(endian + "I", data, nxt_pos)[0] if nxt_pos + 4 <= len(data) else 0
    return entries, nxt


def _entry_int(data: bytes, base: int, endian: str, typ: int, cnt: int, raw: bytes):
    """Decode a SHORT/LONG scalar or vector from an IFD entry value field."""
    size = TYPE_SIZE.get(typ, 1) * cnt
    if size <= 4:
        v = raw[:size]
    else:
        voff = struct.unpack_from(endian + "I", raw, 0)[0]
        v = data[base + voff: base + voff + size]
    if typ == 3:
        return list(struct.unpack_from(endian + "H" * cnt, v, 0))
    if typ == 4:
        return list(struct.unpack_from(endian + "I" * cnt, v, 0))
    if typ == 1:
        return list(v)
    return None


def read_source_tags(path: Path) -> dict:
    """Read Make/Model/Orientation from IFD0 and ColorSpace from the Exif IFD.

    Metadata is expected in the first few MB (true for ARW/DNG/NEF/CR2/PEF);
    only that head is read, not the whole RAW.
    """
    out = {"orientation": None, "colorspace": None, "make": None, "model": None}
    with open(path, "rb") as f:
        head = f.read(8)
        if len(head) < 8:
            return out
        endian = "<" if head[:2] == b"II" else ">"
        magic, ifd0 = struct.unpack_from(endian + "HI", head, 2)
        if magic != 42:
            return out
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(0)
        data = f.read(min(size, 8_000_000))

    entries, _ = _ifd_entries(data, 0, ifd0, endian)
    exif_off = None
    for tag, typ, cnt, raw in entries:
        if tag == 0x0112:
            v = _entry_int(data, 0, endian, typ, cnt, raw)
            if v:
                out["orientation"] = v[0]
        elif tag in (0x010F, 0x0110):
            size = TYPE_SIZE.get(typ, 1) * cnt
            if size <= 4:
                rawv = raw[:size]
            else:
                voff = struct.unpack_from(endian + "I", raw, 0)[0]
                rawv = data[voff:voff + size]
            s = rawv.split(b"\0")[0].decode("ascii", "replace").strip()
            out["make" if tag == 0x010F else "model"] = s
        elif tag == 0x8769:
            exif_off = struct.unpack_from(endian + "I", raw, 0)[0]
    if exif_off:
        ex_entries, _ = _ifd_entries(data, 0, exif_off, endian)
        for tag, typ, cnt, raw in ex_entries:
            if tag == 0xA001:
                v = _entry_int(data, 0, endian, typ, cnt, raw)
                if v:
                    out["colorspace"] = v[0]
    return out


def _jpeg_end(data: bytes, start: int):
    """Walk JPEG markers from an SOI to find the offset just past EOI."""
    n = len(data)
    i = start + 2
    try:
        while i < n - 1:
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
            if marker == 0xDA:  # SOS: entropy-coded data until EOI
                j = i
                while j < n - 1:
                    if data[j] == 0xFF and data[j + 1] != 0x00:
                        if data[j + 1] == 0xD9:
                            return j + 2
                        j += 2
                        continue
                    j += 1
                return None
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                continue
            if i + 2 > n:
                return None
            seglen = int.from_bytes(data[i:i + 2], "big")
            if seglen < 2:
                return None
            i += seglen
    except Exception:
        return None
    return None


def _valid_jpeg(blob: bytes):
    """Validate with Pillow; return (w, h, mode, icc_len) or None."""
    try:
        im = Image.open(io.BytesIO(blob))
        im.load()
        w, h = im.size
        icc = im.info.get("icc_profile")
        return w, h, im.mode, len(icc) if icc else 0
    except Exception:
        return None


def find_embedded_jpeg(data: bytes) -> dict:
    """Find the largest valid JPEG embedded in a TIFF-based RAW byte stream.

    Primary: walk the TIFF IFD chain (including SubIFDs) and inspect every
    0x0201/0x0202 (JPEGInterchangeFormat / Length) pair.  Fallback: scan for
    SOI markers and walk each JPEG to its EOI.  The largest pixel area wins
    (ties broken by byte length), which selects the full-resolution preview
    over thumbnails.

    Returns a dict with the winning candidate (offset/length/blob/width/height/
    mode/icc_len/method), the other candidates, and ``raw_dims`` (largest
    ImageWidth/ImageLength pair seen in the IFD chain, used to detect
    preview-sized embedded sources).
    """
    candidates = []
    raw_dims = None
    raw_area = 0

    if data[:2] == b"II" and len(data) >= 4 and struct.unpack_from("<H", data, 2)[0] == 42:
        endian = "<"
    elif data[:2] == b"MM" and len(data) >= 4 and struct.unpack_from(">H", data, 2)[0] == 42:
        endian = ">"
    else:
        endian = None

    if endian:
        ifd0 = struct.unpack_from(endian + "I", data, 4)[0]
        seen = set()
        queue = [ifd0]
        while queue and len(seen) < 64:
            off = queue.pop(0)
            if not off or off in seen:
                continue
            seen.add(off)
            entries, nxt = _ifd_entries(data, 0, off, endian)
            if not entries:
                continue
            joff = jlen = None
            dims = {}
            for tag, typ, cnt, raw in entries:
                if tag in (0x0100, 0x0101) and typ in (3, 4):
                    v = _entry_int(data, 0, endian, typ, cnt, raw)
                    if v:
                        dims[tag] = v[0]
                elif tag in (0x0201, 0x0202) and typ in (3, 4, 13):
                    v = _entry_int(data, 0, endian, typ, cnt, raw)
                    if v:
                        if tag == 0x0201:
                            joff = v[0]
                        else:
                            jlen = v[0]
                elif tag == 0x014A:  # SubIFDs
                    v = _entry_int(data, 0, endian, typ, cnt, raw)
                    if v:
                        for so in v[:8]:
                            queue.append(so)
            if 0x0100 in dims and 0x0101 in dims:
                w0, h0 = dims[0x0100], dims[0x0101]
                if 0 < w0 <= 100_000 and 0 < h0 <= 100_000 and w0 * h0 > raw_area:
                    raw_area = w0 * h0
                    raw_dims = [w0, h0]
            if joff and jlen and 0 < joff < len(data) and joff + jlen <= len(data):
                blob = data[joff:joff + jlen]
                if blob[:2] == b"\xff\xd8":
                    v = _valid_jpeg(blob)
                    if v:
                        candidates.append({
                            "offset": joff, "length": jlen, "blob": blob,
                            "width": v[0], "height": v[1], "mode": v[2],
                            "icc_len": v[3], "method": "ifd",
                        })
            if nxt and nxt not in seen:
                queue.append(nxt)

    if not candidates:
        pos = 12
        n = len(data)
        while pos < n - 3 and len(candidates) < 40:
            start = data.find(b"\xff\xd8\xff", pos)
            if start < 0:
                break
            end = _jpeg_end(data, start)
            if end is None or end <= start + 4:
                pos = start + 3
                continue
            blob = data[start:end]
            v = _valid_jpeg(blob)
            if v:
                candidates.append({
                    "offset": start, "length": end - start, "blob": blob,
                    "width": v[0], "height": v[1], "mode": v[2],
                    "icc_len": v[3], "method": "soi-scan",
                })
            pos = end

    if not candidates:
        raise ValueError("no valid embedded JPEG found (not a supported RAW, or the file has no embedded JPEG)")
    best = dict(max(candidates, key=lambda c: (c["width"] * c["height"], c["length"])))
    best["candidates"] = [
        {k: c[k] for k in ("offset", "length", "width", "height", "mode", "method")}
        for c in candidates
    ]
    best["raw_dims"] = raw_dims
    return best


# ==========================================================================
# Source probing
# ==========================================================================
def _oriented_dims(embedded_dims, orientation: int):
    """Dimensions after EXIF orientation (orientation 5-8 swap width/height)."""
    w, h = embedded_dims
    if orientation in (5, 6, 7, 8):
        return [h, w]
    return [w, h]


def _preview_warnings(embedded_dims, raw_dims) -> tuple[bool, list[str]]:
    """Decide whether the embedded JPEG looks preview-sized, with warnings."""
    ew, eh = embedded_dims
    warnings = []
    preview_sized = False
    if raw_dims:
        rw, rh = raw_dims
        if max(ew, eh) * 100 < max(rw, rh) * 75:
            preview_sized = True
            warnings.append(
                f"embedded source is preview-sized: {ew}x{eh} vs declared raw dimensions {rw}x{rh}; "
                "output will not be full resolution"
            )
    if not preview_sized and max(ew, eh) < 3000:
        preview_sized = True
        warnings.append(
            f"embedded source is only {ew}x{eh} (long edge below 3000 px) and may be preview-sized; "
            "full-resolution camera JPEGs are usually >= 3000 px on the long edge"
        )
    return preview_sized, warnings


def load_source(path: Path) -> tuple[dict, bytes]:
    """Read, extract and characterise one RAW/TIFF source.  No writes.

    Returns (info, embedded_jpeg_blob).  Raises ValueError/OSError when the
    file cannot be read or has no embedded JPEG.
    """
    path = Path(path)
    ext = path.suffix.lower()
    data = path.read_bytes()
    tags = read_source_tags(path)
    emb = find_embedded_jpeg(data)
    blob = emb["blob"]
    ew, eh = emb["width"], emb["height"]

    # Orientation: the embedded JPEG's own EXIF orientation wins when present
    # (it describes those pixels); otherwise the RAW/TIFF IFD orientation.
    orientation = None
    orientation_source = "ifd"
    try:
        with Image.open(io.BytesIO(blob)) as emb_im:
            v = emb_im.getexif().get(274)
        if isinstance(v, int) and 1 <= v <= 8:
            orientation = v
            orientation_source = "embedded-jpeg-exif"
    except Exception:
        pass
    if orientation is None:
        v = tags.get("orientation")
        if isinstance(v, int) and 1 <= v <= 8:
            orientation = v
            orientation_source = "ifd"
        else:
            orientation = 1
            orientation_source = "default"

    warnings: list[str] = []
    if ext not in TESTED_EXTENSIONS:
        warnings.append(
            f"best-effort format .{ext.lstrip('.')}: only .arw is tested; support depends on a "
            "full-size JPEG embedded in the TIFF IFD chain - verify with --check / --dry-run"
        )
    preview_sized, pw = _preview_warnings((ew, eh), emb.get("raw_dims"))
    warnings.extend(pw)

    info = {
        "name": path.stem,
        "source": str(path),
        "extension": ext,
        "format": "arw" if ext in TESTED_EXTENSIONS else f"best-effort-{ext.lstrip('.')}",
        "source_bytes": len(data),
        "make": tags.get("make"),
        "model": tags.get("model"),
        "orientation": orientation,
        "orientation_source": orientation_source,
        "exif_colorspace": tags.get("colorspace"),
        "raw_dims": emb.get("raw_dims"),
        "embedded": {
            "offset": emb["offset"],
            "length": emb["length"],
            "method": emb["method"],
            "dims": [ew, eh],
            "mode": emb["mode"],
            "icc_bytes": emb["icc_len"],
            "candidates": emb["candidates"],
        },
        "preview_sized": preview_sized,
        "warnings": warnings,
    }
    return info, blob


# ==========================================================================
# Image processing (the default path MUST stay byte-identical to the
# reference exporter: q92, 4:4:4, baseline, optimize, sRGB ICC, no EXIF,
# Lanczos reducing_gap=3.0, light luma-only USM 0.8/55/3).
# ==========================================================================
def rotate_to_display(im, orientation: int):
    """Apply EXIF orientation so the returned image is upright."""
    if orientation == 8:
        return im.transpose(Image.Transpose.ROTATE_90)      # 90 deg CCW
    if orientation == 6:
        return im.transpose(Image.Transpose.ROTATE_270)     # 90 deg CW
    if orientation == 3:
        return im.transpose(Image.Transpose.ROTATE_180)
    if orientation == 2:
        return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if orientation == 4:
        return im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if orientation == 5:
        return im.transpose(Image.Transpose.TRANSPOSE)
    if orientation == 7:
        return im.transpose(Image.Transpose.TRANSVERSE)
    return im


def to_srgb(im, embedded_icc: bytes | None, exif_colorspace):
    """Convert pixels to sRGB only when the source is known not to be sRGB.

    Returns (image, note, warnings).  The common case (embedded JPEG without
    ICC + EXIF ColorSpace=1) is the identity path, so pixels are untouched.
    """
    warnings: list[str] = []
    if embedded_icc:
        try:
            prof = ImageCms.ImageCmsProfile(io.BytesIO(embedded_icc))
            desc = ImageCms.getProfileDescription(prof).strip()
            if "sRGB" in desc or "IEC 61966" in desc:
                return im, f"embedded ICC ({desc}); no conversion needed", warnings
            dst = ImageCms.ImageCmsProfile(io.BytesIO(srgb_icc()))
            out = ImageCms.profileToProfile(
                im, prof, dst, outputMode="RGB",
                renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
            )
            return out, f"converted embedded ICC ({desc}) -> sRGB", warnings
        except Exception as e:
            warnings.append(f"embedded ICC could not be read ({e}); pixels treated as sRGB")
            return im, "embedded ICC unreadable; treated as sRGB", warnings
    if exif_colorspace == 2:  # Adobe RGB
        for p in ADOBE_RGB_CANDIDATES:
            try:
                src = ImageCms.ImageCmsProfile(io.BytesIO(p.read_bytes()))
                dst = ImageCms.ImageCmsProfile(io.BytesIO(srgb_icc()))
                out = ImageCms.profileToProfile(
                    im, src, dst, outputMode="RGB",
                    renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
                )
                return out, "converted EXIF ColorSpace=2 (AdobeRGB) -> sRGB", warnings
            except Exception:
                continue
        warnings.append("EXIF ColorSpace=2 (AdobeRGB) but no AdobeRGB profile is installed; pixels treated as sRGB")
        return im, "ColorSpace=2 (AdobeRGB) conversion skipped; treated as sRGB", warnings
    if exif_colorspace == 1:
        return im, "no embedded ICC; EXIF ColorSpace=1 (sRGB); no conversion", warnings
    warnings.append("no embedded ICC and no EXIF ColorSpace; assumed sRGB")
    return im, "no embedded ICC; assumed sRGB", warnings


def target_dims(w: int, h: int, long_edge: int) -> tuple[int, int]:
    """Dimensions after resizing so max(w,h) == long_edge; never upscales."""
    longest = max(w, h)
    if longest <= long_edge:
        return w, h
    scale = long_edge / float(longest)
    tw = int(round(w * scale))
    th = int(round(h * scale))
    # rounding safety: force the long edge to be exactly long_edge
    if w >= h:
        tw = long_edge
    else:
        th = long_edge
    if tw < 1:
        tw = 1
    if th < 1:
        th = 1
    return tw, th


def resize_long_edge(im, long_edge: int):
    """Lanczos downsample to a long edge of long_edge (reducing_gap=3.0)."""
    w, h = im.size
    tw, th = target_dims(w, h, long_edge)
    if (tw, th) == (w, h):
        return im
    return im.resize((tw, th), Image.Resampling.LANCZOS, reducing_gap=3.0)


def compute_crop_box(w: int, h: int, aspect, anchor: str) -> tuple[int, int, int, int]:
    """Crop box (left, top, right, bottom) to reach aspect = (aw, ah).

    Crops at full resolution.  When the source is wider than the target the
    width is trimmed (anchor left/right/center; top/bottom behave as center
    horizontally); when taller, the height is trimmed (anchor top/bottom/
    center; left/right behave as center vertically).
    """
    aw, ah = aspect
    if w * ah > h * aw:  # current wider than target: trim width
        cw = min(w, max(1, int(round(h * aw / ah))))
        ch = h
        if anchor == "left":
            x = 0
        elif anchor == "right":
            x = w - cw
        else:
            x = (w - cw) // 2
        y = 0
    elif w * ah < h * aw:  # current taller than target: trim height
        ch = min(h, max(1, int(round(w * ah / aw))))
        cw = w
        if anchor == "top":
            y = 0
        elif anchor == "bottom":
            y = h - ch
        else:
            y = (h - ch) // 2
        x = 0
    else:
        return (0, 0, w, h)
    return (x, y, x + cw, y + ch)


def plan_geometry(oriented_size, aspect, anchor: str, long_edge: int) -> dict:
    """Plan crop + resize for an oriented image.  Pure function, no pixels.

    Returns crop, cropped_dims, out_dims, resized and any warnings.
    """
    w, h = int(oriented_size[0]), int(oriented_size[1])
    warnings: list[str] = []
    crop = None
    if aspect:
        box = compute_crop_box(w, h, aspect, anchor)
        cw, ch = box[2] - box[0], box[3] - box[1]
        crop = {
            "aspect": f"{aspect[0]}:{aspect[1]}",
            "anchor": anchor,
            "box": [box[0], box[1], box[2], box[3]],
            "dims": [cw, ch],
        }
    else:
        cw, ch = w, h
    tw, th = target_dims(cw, ch, long_edge)
    if max(cw, ch) < long_edge:
        warnings.append(
            f"source long edge {max(cw, ch)} px is below the target {long_edge} px; not upscaling"
        )
    return {
        "crop": crop,
        "cropped_dims": [cw, ch],
        "out_dims": [tw, th],
        "resized": [tw, th] != [cw, ch],
        "warnings": warnings,
    }


def sharpen_luma(im, radius: float, percent: int, threshold: int):
    """Luminance-only unsharp mask (colour/ hue untouched).

    The unsharp delta is computed on Rec.601 luma and added identically to
    R, G and B, then clipped.  With a zero delta the RGB values are unchanged
    exactly (no YCbCr round-trip), so there is no colour shift or fringing.
    """
    arr = np.asarray(im, dtype=np.float32)
    y = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    y8 = Image.fromarray(np.clip(np.rint(y), 0, 255).astype(np.uint8), "L")
    y_sharp = y8.filter(ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=threshold))
    delta = np.asarray(y_sharp, dtype=np.float32) - np.asarray(y8, dtype=np.float32)
    out = np.clip(arr + delta[..., None], 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGB")


def save_jpeg(im, out_path: Path, quality: int, icc: bytes) -> None:
    """Baseline optimized JPEG, 4:4:4, embedded sRGB ICC, no EXIF/XMP."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(
        out_path,
        format="JPEG",
        quality=quality,
        subsampling=0,            # 4:4:4
        optimize=True,            # optimized Huffman tables
        progressive=False,        # baseline
        icc_profile=icc,          # APP2 ICC
        exif=b"",                 # no EXIF (no GPS / serial / dates)
        # xmp is not passed
    )


def _sampling_label(layer) -> str | None:
    """Chroma subsampling label from Pillow's JPEG layer layout."""
    if not layer or len(layer) < 2:
        return None
    try:
        y = layer[0]
        chroma = layer[1]
        hs = y[1] / chroma[1] if chroma[1] else 1
        vs = y[2] / chroma[2] if chroma[2] else 1
    except Exception:
        return None
    if hs == 2 and vs == 2:
        return "4:2:0"
    if hs == 2 and vs == 1:
        return "4:2:2"
    if hs == 1 and vs == 2:
        return "4:4:0"
    if hs == 1 and vs == 1:
        return "4:4:4"
    return f"{int(hs)}x{int(vs)}"


def verify_output(path: Path) -> dict:
    """Re-open a saved JPEG and report what is actually on disk."""
    data = path.read_bytes()
    with Image.open(io.BytesIO(data)) as chk:
        chk.load()
        icc_out = chk.info.get("icc_profile")
        exif = chk.getexif()
        return {
            "out_bytes": len(data),
            "out_sha256": hashlib.sha256(data).hexdigest(),
            "out_dims": list(chk.size),
            "out_mode": chk.mode,
            "out_sampling": _sampling_label(getattr(chk, "layer", None)),
            "out_progressive": bool(chk.info.get("progressive", False)),
            "out_icc_desc": icc_description(icc_out),
            "out_icc_bytes": len(icc_out) if icc_out else 0,
            "out_exif_tags": len(dict(exif)),
        }


# ==========================================================================
# Run configuration / records
# ==========================================================================
@dataclass
class RunConfig:
    long_edge: int = DEFAULT_LONG_EDGE
    quality: int = DEFAULT_QUALITY
    sharpen: str = DEFAULT_SHARPEN
    aspect: tuple[int, int] | None = None
    crop_anchor: str = DEFAULT_CROP_ANCHOR
    force: bool = False


@dataclass
class Selection:
    mode: str                       # "files" | "names" | "all" | "env"
    input_dir: Path | None
    files: list[Path]
    requested_names: list[str] | None


def _preset_dict(sharpen: str):
    preset = SHARPEN_PRESETS.get(sharpen)
    if not preset:
        return None
    return {"mode": "luma-only USM", "radius": preset[0], "percent": preset[1], "threshold": preset[2]}


def environment_info() -> dict:
    """Describe the runtime for reports and --check."""
    env = {
        "python": platform.python_version(),
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "pillow": PILLOW_VERSION,
        "numpy": getattr(np, "__version__", None) if np is not None else None,
        "dependencies_ok": _IMPORT_ERROR is None,
    }
    if _IMPORT_ERROR is not None:
        env["import_error"] = _IMPORT_ERROR
    else:
        icc = srgb_icc()
        env["icc"] = {
            "description": icc_description(icc),
            "bytes": len(icc),
            "source": srgb_icc_source(),
        }
    return env


def export_one(source: Path, out_dir: Path, cfg: RunConfig) -> dict:
    """Run the full pipeline for one source.  Never raises; returns a record."""
    t0 = time.time()
    source = Path(source)
    rec: dict = {"name": source.stem, "source": str(source), "status": "error"}
    try:
        info, blob = load_source(source)
        rec.update({k: v for k, v in info.items() if k not in ("name", "source")})
        warnings = list(info["warnings"])
        rec["warnings"] = warnings

        im = Image.open(io.BytesIO(blob))
        im.load()
        if im.mode != "RGB":
            im = im.convert("RGB")
        im, color_note, color_warnings = to_srgb(im, im.info.get("icc_profile"), info["exif_colorspace"])
        rec["color_note"] = color_note
        warnings.extend(color_warnings)

        im = rotate_to_display(im, info["orientation"])
        rec["oriented_dims"] = list(im.size)
        geo = plan_geometry(im.size, cfg.aspect, cfg.crop_anchor, cfg.long_edge)
        warnings.extend(geo["warnings"])
        rec["crop"] = geo["crop"]
        rec["cropped_dims"] = geo["cropped_dims"]
        rec["out_dims"] = geo["out_dims"]
        rec["resized"] = geo["resized"]

        if geo["crop"]:
            im = im.crop(tuple(geo["crop"]["box"]))
        im = resize_long_edge(im, cfg.long_edge)
        if list(im.size) != geo["out_dims"]:
            raise RuntimeError(f"internal geometry mismatch: got {im.size}, planned {tuple(geo['out_dims'])}")

        preset = SHARPEN_PRESETS.get(cfg.sharpen)
        if preset:
            im = sharpen_luma(im, preset[0], preset[1], preset[2])
        rec["sharpen"] = _preset_dict(cfg.sharpen)

        out_path = out_dir / f"{source.stem}.jpg"
        if out_path.exists() and not cfg.force:
            raise FileExistsError(f"output already exists (use --force to overwrite): {out_path}")
        save_jpeg(im, out_path, cfg.quality, srgb_icc())
        rec["out_path"] = str(out_path)
        rec.update(verify_output(out_path))
        rec["status"] = "ok"
    except Exception as e:
        rec["status"] = "error"
        rec["error"] = f"{type(e).__name__}: {e}"
        if os.environ.get("RAW_TO_SOCIAL_DEBUG"):
            import traceback
            rec["traceback"] = traceback.format_exc()
    rec["elapsed_s"] = round(time.time() - t0, 2)
    return rec


# ==========================================================================
# Contact sheet
# ==========================================================================
def _contact_sheet_font():
    for fp in (
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        try:
            return ImageFont.truetype(fp, 18)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size=18)
    except Exception:
        return ImageFont.load_default()


def build_contact_sheet(images, out_path: Path, columns: int = DEFAULT_CONTACT_SHEET_COLUMNS) -> dict:
    """Build a JPEG contact sheet from exported images.

    images: iterable of (label, path).  Grid has up to `columns` columns (capped
    at the image count); each cell is 400x600 with the image fitted intact
    (letterboxed if needed) and a label with name, dimensions and file size.
    Returns info dict; raises ValueError/OSError on failure.
    """
    items = [(str(label), Path(p)) for label, p in images if Path(p).exists()]
    if not items:
        raise ValueError("no exported images available for the contact sheet")
    cols = max(1, min(int(columns), len(items)))
    rows = (len(items) + cols - 1) // cols
    width = cols * CONTACT_CELL_W + (cols + 1) * CONTACT_PAD
    height = rows * (CONTACT_CELL_H + CONTACT_LABEL_H) + (rows + 1) * CONTACT_PAD
    sheet = Image.new("RGB", (width, height), CONTACT_BG)
    draw = ImageDraw.Draw(sheet)
    font = _contact_sheet_font()
    for i, (label, p) in enumerate(items):
        r, c = divmod(i, cols)
        x = CONTACT_PAD + c * (CONTACT_CELL_W + CONTACT_PAD)
        y = CONTACT_PAD + r * (CONTACT_CELL_H + CONTACT_LABEL_H + CONTACT_PAD)
        with Image.open(p) as src:
            im = src.convert("RGB")
        w, h = im.size
        scale = min(CONTACT_CELL_W / float(w), CONTACT_CELL_H / float(h))
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        if (nw, nh) != (w, h):
            im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        sheet.paste(im, (x + (CONTACT_CELL_W - nw) // 2, y + (CONTACT_CELL_H - nh) // 2))
        kb = max(1, int(round(p.stat().st_size / 1024.0)))
        draw.text((x + 4, y + CONTACT_CELL_H + 4), f"{label}  {w}x{h}  {kb} KB",
                  fill=(235, 235, 235), font=font)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, "JPEG", quality=90, subsampling=0, optimize=True)
    return {
        "path": str(out_path),
        "ok": True,
        "columns": cols,
        "rows": rows,
        "images": len(items),
        "width": width,
        "height": height,
        "bytes": out_path.stat().st_size,
    }


# ==========================================================================
# Input selection / argument helpers
# ==========================================================================
def parse_aspect(value: str) -> tuple[int, int]:
    """Parse 'W:H' (e.g. '4:5') into (w, h); raise CliError on bad input."""
    m = re.fullmatch(r"\s*(\d+)\s*:\s*(\d+)\s*", str(value or ""))
    if not m:
        raise CliError(f"invalid --aspect '{value}': expected W:H, e.g. 4:5 or 3:4")
    aw, ah = int(m.group(1)), int(m.group(2))
    if aw < 1 or ah < 1 or aw > 100 or ah > 100:
        raise CliError(f"invalid --aspect '{value}': both sides must be between 1 and 100")
    return aw, ah


def _resolve_names(input_dir: Path, names) -> list[Path]:
    """Resolve names (stems or file names) in input_dir; error on any missing."""
    all_files = {p.name.lower(): p for p in input_dir.iterdir() if p.is_file()}
    by_stem: dict[str, list[Path]] = {}
    for p in all_files.values():
        if p.suffix.lower() in SUPPORTED_EXTENSIONS:
            by_stem.setdefault(p.stem.lower(), []).append(p)
    resolved: list[Path] = []
    missing: list[str] = []
    seen: set[Path] = set()
    for raw in names:
        key = str(raw).strip().lower()
        p = None
        direct = all_files.get(key)
        if direct is not None and direct.suffix.lower() in SUPPORTED_EXTENSIONS:
            p = direct
        else:
            cands = by_stem.get(key, [])
            if len(cands) > 1:
                raise CliError(
                    f"name '{raw}' is ambiguous in {input_dir}: "
                    + ", ".join(c.name for c in sorted(cands, key=lambda q: q.name.lower()))
                )
            if cands:
                p = cands[0]
        if p is None:
            missing.append(str(raw))
            continue
        if p not in seen:
            seen.add(p)
            resolved.append(p.resolve())
    if missing:
        avail = sorted(by_stem.keys())
        shown = ", ".join(avail[:12]) + (" ..." if len(avail) > 12 else "")
        raise CliError(
            f"not found in {input_dir}: {', '.join(missing)}"
            + (f" (available stems: {shown})" if avail else " (no supported RAW files in that folder)")
        )
    return resolved


def resolve_selection(args) -> Selection:
    """Turn positional files / --input [--names|--all] into a Selection."""
    positional = [Path(p).expanduser() for p in (args.files or [])]
    if args.input:
        if positional:
            raise CliError("use either positional RAW files or --input DIR, not both")
        input_dir = Path(args.input).expanduser()
        if not input_dir.exists():
            raise CliError(f"input folder does not exist: {input_dir}")
        if not input_dir.is_dir():
            raise CliError(f"--input is not a folder: {input_dir}")
        input_dir = input_dir.resolve()
        if args.names and args.all_files:
            raise CliError("use either --names or --all, not both")
        if not args.names and not args.all_files:
            raise CliError(
                "with --input, select files explicitly: pass --names NAME [NAME ...] or --all "
                "(this tool never exports a whole folder without being asked)"
            )
        if args.names:
            files = _resolve_names(input_dir, args.names)
            return Selection("names", input_dir, files, [str(n) for n in args.names])
        files = sorted(
            (p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS),
            key=lambda p: p.name.lower(),
        )
        if not files:
            raise CliError(
                f"no supported RAW files ({', '.join(SUPPORTED_EXTENSIONS)}) found in {input_dir}"
            )
        return Selection("all", input_dir, [p.resolve() for p in files], None)

    if args.all_files or args.names:
        raise CliError("--all / --names require --input DIR")
    if not positional:
        return Selection("env", None, [], None)
    files: list[Path] = []
    for p in positional:
        if not p.exists():
            raise CliError(f"source file does not exist: {p}")
        if not p.is_file():
            raise CliError(f"not a file: {p}")
        if p.suffix.lower() not in SUPPORTED_EXTENSIONS:
            raise CliError(
                f"unsupported file type '{p.suffix}' for {p.name}: supported extensions are "
                f"{', '.join(SUPPORTED_EXTENSIONS)} (CR3, RAF and other formats are not supported)"
            )
        files.append(p.resolve())
    return Selection("files", None, files, None)


def check_stem_collisions(files) -> None:
    """Two sources with the same stem would write the same output; fail early."""
    seen: dict[str, Path] = {}
    for p in files:
        key = p.stem.lower()
        if key in seen:
            raise CliError(
                f"two inputs would write the same output '{p.stem}.jpg': {seen[key]} and {p}"
            )
        seen[key] = p


def build_parser() -> argparse.ArgumentParser:
    epilog = """\
examples:
  raw-to-social --input "D:\\Photos\\Shoot" --names DSC08928 DSC08929
  raw-to-social --input "D:\\Photos\\Shoot" --all --out "D:\\Photos\\Shoot\\select"
  raw-to-social --input "D:\\Photos\\Shoot" --names DSC08929 --aspect 4:5 --crop-anchor bottom --out "D:\\Photos\\Shoot\\select-4x5"
  raw-to-social D:\\Photos\\Shoot\\DSC08928.ARW D:\\Photos\\Shoot\\DSC08929.ARW
  raw-to-social --check
  raw-to-social --input "D:\\Photos\\Shoot" --all --dry-run

exit codes:
  0  success (or nothing to do)
  1  at least one image failed / --check found a problem / requested QA file failed
  2  preflight abort: bad selection, existing outputs without --force, unwritable output folder
"""
    ap = argparse.ArgumentParser(
        prog=TOOL_NAME,
        description=(
            "Export RAW photos to social-media-ready sRGB JPEGs from the camera-rendered JPEG "
            "embedded in each RAW. Default: 2048 px long edge (never upscaled), JPEG q92 4:4:4 "
            "baseline optimized, embedded sRGB IEC61966-2.1, light luminance-only sharpening, "
            "EXIF/GPS stripped, originals untouched."
        ),
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("files", nargs="*", metavar="RAW",
                    help="RAW file(s) to export; outputs go to ./select unless --out is given")
    ap.add_argument("--input", metavar="DIR",
                    help="folder containing RAW files (use with --names or --all)")
    ap.add_argument("--names", nargs="+", metavar="NAME",
                    help="file stems or file names to select from --input (e.g. DSC08928 DSC08929)")
    ap.add_argument("--all", dest="all_files", action="store_true",
                    help="select every supported RAW file in --input")
    ap.add_argument("--out", metavar="DIR",
                    help="output folder (default: <input>/select for --input, ./select for explicit files)")
    ap.add_argument("--force", action="store_true",
                    help="overwrite existing outputs (default: abort before writing anything)")
    ap.add_argument("--long-edge", type=int, default=DEFAULT_LONG_EDGE, metavar="PX",
                    help=f"target long edge in pixels (default {DEFAULT_LONG_EDGE}); never upscales")
    ap.add_argument("--quality", type=int, default=DEFAULT_QUALITY, metavar="1-100",
                    help=f"JPEG quality (default {DEFAULT_QUALITY})")
    ap.add_argument("--sharpen", choices=["none", "light", "medium"], default=DEFAULT_SHARPEN,
                    help="output sharpening: none, light (default: luma-only USM 0.8/55/3) or medium (1.0/75/3)")
    ap.add_argument("--aspect", metavar="W:H",
                    help="crop to this aspect ratio at full resolution before downsampling, e.g. 4:5 or 3:4")
    ap.add_argument("--crop-anchor", choices=CROP_ANCHORS, default=None, metavar="ANCHOR",
                    help="which edge to keep when cropping: center (default), top, bottom, left, right; requires --aspect")
    ap.add_argument("--report", metavar="JSON",
                    help="write a JSON run report (parameters, per-image dims/sizes/SHA-256, warnings)")
    ap.add_argument("--contact-sheet", metavar="JPG",
                    help="write a JPEG contact sheet of the exported images (keep it out of the upload folder)")
    ap.add_argument("--contact-sheet-columns", type=int, default=DEFAULT_CONTACT_SHEET_COLUMNS, metavar="N",
                    help=f"contact sheet columns (default {DEFAULT_CONTACT_SHEET_COLUMNS}, max 8)")
    ap.add_argument("--dry-run", action="store_true",
                    help="show selection, output paths, crop and target dimensions; write nothing")
    ap.add_argument("--check", action="store_true",
                    help="check the environment (and selected inputs, if any); write nothing")
    ap.add_argument("--version", action="version", version=f"{TOOL_NAME} {__version__}",
                    help="show version and exit")
    return ap


# ==========================================================================
# Report builder / printing
# ==========================================================================
def build_report(selection: Selection, cfg: RunConfig, out_dir: Path, records: list[dict],
                 elapsed: float, contact_sheet: dict | None, mode: str = "export") -> dict:
    ok_records = [r for r in records if r.get("status") == "ok"]
    sizes = [r["out_bytes"] for r in ok_records if "out_bytes" in r]
    return {
        "tool": TOOL_NAME,
        "version": __version__,
        "generated": datetime.now().astimezone().isoformat(timespec="seconds"),
        "environment": environment_info(),
        "run": {
            "mode": mode,
            "selection": {
                "mode": selection.mode,
                "input_dir": str(selection.input_dir) if selection.input_dir else None,
                "requested_names": selection.requested_names,
                "sources": [str(p) for p in selection.files],
            },
            "out_dir": str(out_dir),
            "long_edge": cfg.long_edge,
            "quality": cfg.quality,
            "sharpen": cfg.sharpen,
            "sharpen_preset": _preset_dict(cfg.sharpen),
            "aspect": f"{cfg.aspect[0]}:{cfg.aspect[1]}" if cfg.aspect else None,
            "crop_anchor": cfg.crop_anchor if cfg.aspect else None,
            "force": cfg.force,
            "jpeg": {
                "subsampling": "4:4:4",
                "baseline": True,
                "progressive": False,
                "optimize": True,
                "icc": "sRGB IEC61966-2.1",
                "exif": "stripped",
            },
        },
        "contact_sheet": contact_sheet,
        "records": records,
        "summary": {
            "total": len(records),
            "ok": len(ok_records),
            "failed": len(records) - len(ok_records),
            "total_bytes": sum(sizes),
            "min_bytes": min(sizes) if sizes else None,
            "max_bytes": max(sizes) if sizes else None,
            "elapsed_s": round(elapsed, 2),
        },
    }


def _banner(extra: str = "") -> str:
    return f"{TOOL_NAME} {__version__}" + (f" — {extra}" if extra else "")


def _config_summary(cfg: RunConfig) -> str:
    s = (f"long edge {cfg.long_edge}, quality {cfg.quality}, 4:4:4, baseline, optimized, sRGB, "
         f"sharpen {cfg.sharpen}")
    if cfg.aspect:
        s += f", aspect {cfg.aspect[0]}:{cfg.aspect[1]} (anchor {cfg.crop_anchor})"
    return s


def _print_progress(i: int, n: int, rec: dict) -> None:
    if rec.get("status") == "ok":
        src = rec["embedded"]["dims"]
        print(
            f"  [{i:02d}/{n}] {rec['name']}: OK {rec['out_dims'][0]}x{rec['out_dims'][1]}, "
            f"{rec['out_bytes'] / 1048576:.2f} MB (source {src[0]}x{src[1]}, orientation {rec['orientation']}) "
            f"-> {rec['out_path']}",
            flush=True,
        )
    else:
        print(f"  [{i:02d}/{n}] {rec['name']}: FAILED {rec.get('error')}", flush=True)
    for w in rec.get("warnings", []):
        print(f"           warning: {w}", flush=True)


# ==========================================================================
# Modes
# ==========================================================================
def run_check(selection: Selection, out_dir: Path, conflicts: list[Path], cfg: RunConfig) -> int:
    """Environment + input validation.  Writes nothing.  Returns exit code."""
    print(_banner("environment check"))
    env_ok = True
    py_ok = sys.version_info >= MIN_PYTHON
    print(f"  python {platform.python_version()} ({sys.executable}): "
          + ("OK" if py_ok else f"FAIL — Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ required"))
    if not py_ok:
        env_ok = False
    if _IMPORT_ERROR is None:
        print(f"  pillow {PILLOW_VERSION}: OK")
        print(f"  numpy {np.__version__}: OK")
        try:
            icc = srgb_icc()
            icc_ok = bool(icc)
            print(f"  sRGB ICC: {icc_description(icc)} ({len(icc)} B from {srgb_icc_source()}): "
                  + ("OK" if icc_ok else "FAIL"))
            if not icc_ok:
                env_ok = False
        except Exception as e:
            env_ok = False
            print(f"  sRGB ICC: FAIL — {e}")
    else:
        env_ok = False
        print(f"  pillow: MISSING")
        print(f"  numpy: MISSING")
        print(f"  import error: {_IMPORT_ERROR}")
        print("  install with: python -m pip install -r requirements.txt")
    print(f"  target: {_config_summary(cfg)}")
    print(f"  output folder: {out_dir}")

    inputs_ok = True
    n_ok = 0
    if selection.files:
        print(f"  inputs ({len(selection.files)}):")
        for p in selection.files:
            try:
                info, _blob = load_source(p)
            except Exception as e:
                inputs_ok = False
                print(f"    [fail] {p.name}: {type(e).__name__}: {e}")
                continue
            n_ok += 1
            ew, eh = info["embedded"]["dims"]
            ow, oh = _oriented_dims((ew, eh), info["orientation"])
            geo = plan_geometry((ow, oh), cfg.aspect, cfg.crop_anchor, cfg.long_edge)
            flags = []
            if info["preview_sized"]:
                flags.append("PREVIEW-SIZED")
            if info["format"] != "arw":
                flags.append("best-effort format")
            print(
                f"    [ok] {p.name}: embedded {ew}x{eh} ({info['embedded']['method']}, "
                f"{info['embedded']['length']} B); orientation {info['orientation']} "
                f"({info['orientation_source']}); display {ow}x{oh} -> "
                f"{geo['out_dims'][0]}x{geo['out_dims'][1]}; colorspace {info['exif_colorspace']}"
                + (f"; crop {geo['cropped_dims'][0]}x{geo['cropped_dims'][1]}" if cfg.aspect else "")
                + (f" — {'; '.join(flags)}" if flags else "")
            )
            for w in info["warnings"] + geo["warnings"]:
                print(f"         warning: {w}")
    else:
        print("  inputs: none selected (environment only)")

    if conflicts:
        print(f"  note: {len(conflicts)} output file(s) already exist in {out_dir}; "
              "a real export would abort unless --force is passed")
    all_ok = env_ok and inputs_ok
    if selection.files:
        print(f"check: {n_ok}/{len(selection.files)} inputs OK; environment "
              + ("OK" if env_ok else "FAIL") + "; inputs " + ("OK" if inputs_ok else "FAIL"))
    else:
        print(f"check: environment " + ("OK" if env_ok else "FAIL"))
    return EXIT_OK if all_ok else EXIT_FAILURE


def run_dry_run(selection: Selection, out_dir: Path, outputs: list[Path], conflicts: list[Path],
                cfg: RunConfig, report_requested: bool = False, sheet_requested: bool = False) -> int:
    """Print the plan; write nothing.  Conflicts abort like a real run."""
    n = len(selection.files)
    print(_banner("dry run — nothing will be written"))
    print(f"  output folder: {out_dir}")
    print(f"  params: {_config_summary(cfg)}")
    failures = 0
    for i, source in enumerate(selection.files, 1):
        out_path = out_dir / f"{source.stem}.jpg"
        try:
            info, _blob = load_source(source)
        except Exception as e:
            failures += 1
            print(f"  [{i:02d}/{n}] {source.stem}: ERROR {type(e).__name__}: {e}")
            continue
        ew, eh = info["embedded"]["dims"]
        ow, oh = _oriented_dims((ew, eh), info["orientation"])
        geo = plan_geometry((ow, oh), cfg.aspect, cfg.crop_anchor, cfg.long_edge)
        crop_txt = ""
        if geo["crop"]:
            crop_txt = f"; crop {geo['crop']['box']} -> {geo['cropped_dims'][0]}x{geo['cropped_dims'][1]}"
        exists = " (exists — would need --force)" if out_path.exists() else ""
        print(
            f"  [{i:02d}/{n}] {source.stem}: source {ew}x{eh} ({info['embedded']['method']}), "
            f"orientation {info['orientation']} -> {ow}x{oh}{crop_txt} -> "
            f"{geo['out_dims'][0]}x{geo['out_dims'][1]}{exists} -> {out_path}",
            flush=True,
        )
        for w in list(info["warnings"]) + geo["warnings"]:
            print(f"           warning: {w}", flush=True)

    if conflicts and not cfg.force:
        print(f"error: {len(conflicts)} output file(s) already exist in {out_dir}; nothing was written. "
              "Re-run with --force to overwrite:", file=sys.stderr)
        for p in conflicts:
            print(f"  {p}", file=sys.stderr)
        print("dry run: a real run would abort before writing (preflight conflict)", file=sys.stderr)
        return EXIT_PREFLIGHT
    if conflicts and cfg.force:
        print(f"note: {len(conflicts)} existing output(s) would be overwritten (--force).")
    if failures:
        print(f"dry run: {failures} of {n} input(s) failed to probe; a real run would fail for them",
              file=sys.stderr)
        return EXIT_FAILURE
    print(f"dry run: would export {n} file(s) to {out_dir}; no files were written")
    if report_requested or sheet_requested:
        print("note: --report / --contact-sheet are not written in --dry-run")
    return EXIT_OK


def run_export(selection: Selection, out_dir: Path, outputs: list[Path], conflicts: list[Path],
               cfg: RunConfig, report_path: Path | None, sheet_path: Path | None,
               sheet_columns: int) -> int:
    """Run the batch export (preflight already resolved except conflicts)."""
    n = len(selection.files)
    if conflicts and not cfg.force:
        print(f"error: {len(conflicts)} output file(s) already exist in {out_dir}; nothing was written. "
              "Re-run with --force to overwrite:", file=sys.stderr)
        for p in conflicts:
            print(f"  {p}", file=sys.stderr)
        return EXIT_PREFLIGHT
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"error: cannot create output folder {out_dir}: {e}", file=sys.stderr)
        return EXIT_PREFLIGHT

    t0 = time.time()
    print(_banner(f"{n} file(s) -> {out_dir}"), flush=True)
    print(f"  params: {_config_summary(cfg)}", flush=True)
    if conflicts and cfg.force:
        print(f"  note: overwriting {len(conflicts)} existing output(s) (--force)", flush=True)

    records: list[dict] = []
    failures = 0
    for i, source in enumerate(selection.files, 1):
        rec = export_one(source, out_dir, cfg)
        records.append(rec)
        if rec.get("status") != "ok":
            failures += 1
        _print_progress(i, n, rec)

    elapsed = time.time() - t0
    ok_records = [r for r in records if r.get("status") == "ok"]

    sheet_info = None
    sheet_failed = False
    if sheet_path is not None:
        if ok_records:
            try:
                sheet_info = build_contact_sheet(
                    [(r["name"], r["out_path"]) for r in ok_records], sheet_path, sheet_columns)
                print(f"contact sheet: {sheet_path} ({sheet_info['images']} images, "
                      f"{sheet_info['width']}x{sheet_info['height']})", flush=True)
            except Exception as e:
                sheet_failed = True
                sheet_info = {"path": str(sheet_path), "ok": False, "error": f"{type(e).__name__}: {e}"}
                print(f"error: contact sheet failed: {sheet_info['error']}", file=sys.stderr)
        else:
            sheet_failed = True
            sheet_info = {"path": str(sheet_path), "ok": False, "error": "no images were exported"}
            print("error: contact sheet not written: no images were exported", file=sys.stderr)

    payload = build_report(selection, cfg, out_dir, records, elapsed, sheet_info, mode="export")
    report_failed = False
    if report_path is not None:
        try:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"report: {report_path}", flush=True)
        except OSError as e:
            report_failed = True
            print(f"error: cannot write report {report_path}: {e}", file=sys.stderr)

    sizes = [r["out_bytes"] for r in ok_records if "out_bytes" in r]
    total_mb = sum(sizes) / 1048576.0 if sizes else 0.0
    line = f"summary: {len(ok_records)}/{n} OK, {failures} failed"
    if sizes:
        line += (f"; {total_mb:.2f} MB total "
                 f"({min(sizes) / 1048576:.2f}–{max(sizes) / 1048576:.2f} MB per image)")
    line += f"; {elapsed:.1f} s"
    print(line, flush=True)

    if failures or sheet_failed or report_failed:
        return EXIT_FAILURE
    return EXIT_OK


# ==========================================================================
# main
# ==========================================================================
def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.check and args.dry_run:
            raise CliError("--check and --dry-run cannot be combined")
        if not (16 <= args.long_edge <= 16384):
            raise CliError("--long-edge must be between 16 and 16384")
        if not (1 <= args.quality <= 100):
            raise CliError("--quality must be between 1 and 100")
        if not (1 <= args.contact_sheet_columns <= 8):
            raise CliError("--contact-sheet-columns must be between 1 and 8")
        aspect = parse_aspect(args.aspect) if args.aspect else None
        anchor = args.crop_anchor or DEFAULT_CROP_ANCHOR
        if args.crop_anchor is not None and aspect is None:
            raise CliError("--crop-anchor requires --aspect")
        selection = resolve_selection(args)
        if selection.files:
            check_stem_collisions(selection.files)
        if not selection.files and not args.check:
            raise CliError("no input files: pass RAW files, or --input DIR with --names ... or --all")

        if args.out:
            out_dir = Path(args.out).expanduser().resolve()
        elif selection.input_dir is not None:
            out_dir = selection.input_dir / "select"
        else:
            out_dir = (Path.cwd() / "select").resolve()
        if out_dir.exists() and not out_dir.is_dir():
            raise CliError(f"--out exists and is not a folder: {out_dir}")
        outputs = [out_dir / f"{p.stem}.jpg" for p in selection.files]
        conflicts = [p for p in outputs if p.exists()]
        report_path = Path(args.report).expanduser().resolve() if args.report else None
        sheet_path = Path(args.contact_sheet).expanduser().resolve() if args.contact_sheet else None
        cfg = RunConfig(long_edge=args.long_edge, quality=args.quality, sharpen=args.sharpen,
                        aspect=aspect, crop_anchor=anchor, force=args.force)

        if _IMPORT_ERROR is not None and not args.check:
            raise CliError(
                "Pillow and numpy are required but could not be imported "
                f"({_IMPORT_ERROR}); install them with: python -m pip install -r requirements.txt"
            )
        if args.check:
            return run_check(selection, out_dir, conflicts, cfg)
        if args.dry_run:
            return run_dry_run(selection, out_dir, outputs, conflicts, cfg,
                               report_requested=report_path is not None,
                               sheet_requested=sheet_path is not None)
        return run_export(selection, out_dir, outputs, conflicts, cfg, report_path, sheet_path,
                          args.contact_sheet_columns)
    except CliError as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_PREFLIGHT


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    raise SystemExit(main())
