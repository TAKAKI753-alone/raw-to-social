#!/usr/bin/env python3
"""Generate the repository's marketing raster assets (no photos, no network).

Usage: python scripts/make-assets.py
Produces: assets/social-preview.png (1280x640), assets/icon-512.png (512x512).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FONT_DIR = Path(r"C:\Windows\Fonts")


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for candidate in (FONT_DIR / name, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


BOLD = "segoeuib.ttf"
SEMI = "seguisb.ttf"
REG = "segoeui.ttf"
MONO = "consolab.ttf"

WHITE = (244, 247, 250)
MUTED = (159, 176, 192)
AMBER = (255, 170, 74)
MINT = (80, 220, 180)
NAVY = (8, 15, 26)
CARD = (18, 29, 43)
BORDER = (48, 66, 84)


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def gradient(size, top, bottom):
    w, h = size
    t = np.linspace(0, 1, h)[:, None, None]
    arr = np.array(top, dtype=np.float32)[None, None, :] * (1 - t) + np.array(bottom, dtype=np.float32)[None, None, :] * t
    arr = np.repeat(arr, w, axis=1)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def glow(base, center, radius, color, strength=0.25):
    w, h = base.size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2) / radius
    a = np.clip(1 - d, 0, 1) ** 2 * strength
    arr = np.asarray(base, dtype=np.float32)
    arr = arr * (1 - a[..., None]) + np.array(color, dtype=np.float32)[None, None, :] * a[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def fit_text(draw, xy, text, fill, fnt, anchor="la"):
    draw.text(xy, text, font=fnt, fill=fill, anchor=anchor)


def make_preview():
    W, H = 1280, 640
    im = gradient((W, H), (7, 14, 24), (13, 26, 40))
    im = glow(im, (1120, 90), 500, (255, 150, 60), 0.10)
    im = glow(im, (980, 560), 520, (40, 200, 170), 0.10)

    # faint grid dots
    d = ImageDraw.Draw(im)
    for y in range(40, H, 32):
        for x in range(40, 760, 32):
            d.point((x, y), fill=(26, 41, 56))

    # left copy
    pill_font = font(MONO, 19)
    pill_text = "DEEPSEEK HARNESS SKILL"
    tw = d.textlength(pill_text, font=pill_font)
    d.rounded_rectangle((80, 62, 80 + tw + 36, 100), radius=19, fill=(19, 34, 48), outline=(45, 70, 88), width=1)
    fit_text(d, (80 + 18, 71), pill_text, MINT, pill_font)

    fit_text(d, (78, 128), "Big ", WHITE, font(BOLD, 104))
    w_big = d.textlength("Big ", font=font(BOLD, 104))
    fit_text(d, (78 + w_big, 128), "RAW", AMBER, font(BOLD, 104))
    w_raw = d.textlength("RAW", font=font(BOLD, 104))
    fit_text(d, (78 + w_big + w_raw, 128), " in.", WHITE, font(BOLD, 104))

    fit_text(d, (78, 244), "Ready-to-post", WHITE, font(SEMI, 78))
    fit_text(d, (78, 330), "JPEG out.", WHITE, font(SEMI, 78))
    # underline JPEG accent
    d.rounded_rectangle((80, 424, 520, 431), radius=4, fill=AMBER)

    fit_text(d, (80, 456), "2048 px long edge  ·  q92  ·  4:4:4  ·  sRGB", MUTED, font(REG, 25))
    fit_text(d, (80, 498), "EXIF/GPS stripped  ·  originals untouched  ·  select/", MUTED, font(REG, 25))

    fit_text(d, (80, 584), "raw-to-social", WHITE, font(MONO, 23))
    fit_text(d, (286, 587), "MIT", MUTED, font(MONO, 19))

    # right: before/after cards
    x0, x1 = 860, 1210
    d.rounded_rectangle((x0, 102, x1, 270), radius=22, fill=CARD, outline=BORDER, width=2)
    fit_text(d, (x0 + 26, 122), "ARW", AMBER, font(BOLD, 40))
    fit_text(d, (x1 - 26, 122), "70 MB", WHITE, font(BOLD, 38), anchor="ra")
    fit_text(d, (x0 + 28, 190), "9504 × 6336", MUTED, font(REG, 24))
    fit_text(d, (x1 - 26, 190), "RAW original", MUTED, font(REG, 20), anchor="ra")

    # arrow
    ax, ay = (x0 + x1) // 2, 302
    d.line((ax, 280, ax, 320), fill=AMBER, width=5)
    d.polygon([(ax - 12, 312), (ax + 12, 312), (ax, 330)], fill=AMBER)

    d.rounded_rectangle((x0, 346, x1, 520), radius=22, fill=(14, 45, 44), outline=(45, 150, 126), width=2)
    fit_text(d, (x0 + 26, 366), "JPEG", MINT, font(BOLD, 40))
    fit_text(d, (x1 - 26, 366), "0.8 MB", WHITE, font(BOLD, 38), anchor="ra")
    fit_text(d, (x0 + 28, 434), "1365 × 2048", MUTED, font(REG, 24))
    fit_text(d, (x1 - 26, 434), "ready to post", MUTED, font(REG, 20), anchor="ra")

    fit_text(d, (x0, 556), "camera rendering preserved", MUTED, font(REG, 20))
    fit_text(d, (x1, 556), "no upload", MUTED, font(REG, 20), anchor="ra")

    out = ASSETS / "social-preview.png"
    im.save(out, "PNG", optimize=True)
    print("wrote", out, im.size)


def make_icon():
    S = 512
    im = gradient((S, S), (10, 18, 30), (18, 34, 48))
    im = glow(im, (430, 70), 340, (255, 160, 60), 0.16)
    im = glow(im, (70, 470), 360, (40, 200, 170), 0.14)
    d = ImageDraw.Draw(im)

    # inner border
    d.rounded_rectangle((10, 10, S - 11, S - 11), radius=112, outline=(37, 57, 74), width=3)

    # R -> S monogram
    f_r = font(BOLD, 248)
    f_a = font(BOLD, 150)
    y = 92
    fit_text(d, (74, y), "R", AMBER, f_r)
    fit_text(d, (207, y + 42), "→", WHITE, f_a)
    fit_text(d, (332, y), "S", MINT, f_r)

    fit_text(d, (S // 2, 388), "RAW → SOCIAL", WHITE, font(SEMI, 43), anchor="ma")
    fit_text(d, (S // 2, 448), "DSH SKILL", MUTED, font(MONO, 22), anchor="ma")

    mask = rounded_mask((S, S), 112)
    im.putalpha(mask)
    out = ASSETS / "icon-512.png"
    im.save(out, "PNG", optimize=True)
    print("wrote", out, im.size)


if __name__ == "__main__":
    ASSETS.mkdir(parents=True, exist_ok=True)
    make_preview()
    make_icon()
