#!/usr/bin/env python3
"""Render the README/storefront terminal demo (no photos, no network).

The transcript is illustrative but matches the real CLI output format.
Usage: python scripts/make-screenshot.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "screenshot-terminal.png"
FONT_DIR = Path(r"C:\Windows\Fonts")
NAVY = (8, 15, 26)
WHITE = (238, 244, 249)
MUTED = (146, 164, 181)
MINT = (92, 226, 190)
AMBER = (255, 179, 90)
COMMENT = (112, 132, 150)


def font(name, size):
    for p in (FONT_DIR / name, Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


MONO = "consola.ttf"
MONO_B = "consolab.ttf"


def main():
    W, H = 1280, 780
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)

    # soft corner glows
    for r in range(520, 0, -8):
        a = int(22 * (1 - r / 520) ** 2)
        d.ellipse((980 - r, -180 - r // 2, 980 + r, -180 + r), fill=(9 + a // 4, 15 + a // 2, 26 + a))

    # window
    x0, y0, x1, y1 = 38, 34, W - 38, H - 38
    d.rounded_rectangle((x0, y0, x1, y1), radius=20, fill=(12, 20, 31), outline=(38, 55, 72), width=2)
    d.rounded_rectangle((x0, y0, x1, y0 + 54), radius=20, fill=(16, 26, 39))
    d.rectangle((x0, y0 + 32, x1, y0 + 54), fill=(16, 26, 39))
    d.line((x0, y0 + 54, x1, y0 + 54), fill=(38, 55, 72), width=1)
    for i, color in enumerate([(255, 96, 92), (255, 190, 80), (86, 205, 128)]):
        d.ellipse((x0 + 22 + i * 26, y0 + 20, x0 + 36 + i * 26, y0 + 34), fill=color)
    d.text(((x0 + x1) // 2, y0 + 27), "raw-to-social  ·  PowerShell", font=font("segoeui.ttf", 19), fill=MUTED, anchor="mm")

    ff = font(MONO, 21)
    fb = font(MONO_B, 21)
    fsm = font(MONO, 18)
    x = x0 + 34
    y = y0 + 88

    def prompt(text):
        nonlocal y
        d.text((x, y), "PS>", font=fb, fill=MINT)
        d.text((x + 48, y), text, font=ff, fill=WHITE)
        y += 32

    def cont(text):
        nonlocal y
        d.text((x + 48, y), text, font=ff, fill=WHITE)
        y += 32

    prompt("python assets/raw-to-social/scripts/raw_to_social.py `")
    cont("  --input \"D:\\Photos\\EastCoast\" `")
    cont("  --names DSC08929 DSC08991 DSC09007 `")
    cont("  --out \"D:\\Photos\\EastCoast\\select\"")
    y += 10

    d.text((x, y), "raw-to-social 0.1.0 - 3 file(s) -> D:\\Photos\\EastCoast\\select", font=fb, fill=WHITE)
    y += 30
    d.text((x + 14, y), "params: long edge 2048, quality 92, 4:4:4, baseline, optimized, sRGB, sharpen light", font=fsm, fill=MUTED)
    y += 30
    rows = [
        ("DSC08929", "0.79 MB"),
        ("DSC08991", "0.63 MB"),
        ("DSC09007", "0.85 MB"),
    ]
    for i, (name, size) in enumerate(rows, 1):
        d.text((x + 14, y), f"[{i:02d}/3]", font=fsm, fill=MUTED)
        d.text((x + 100, y), name, font=fsm, fill=WHITE)
        d.text((x + 208, y), "OK", font=fb, fill=MINT)
        d.text((x + 252, y), f"1365x2048, {size}", font=fsm, fill=WHITE)
        d.text((x + 478, y), "(source 9504x6336, orientation 8)", font=fsm, fill=COMMENT)
        y += 29
    y += 4
    d.text((x + 14, y), "summary: 3/3 OK, 0 failed; 2.27 MB total (0.63-0.85 MB per image); 5.5 s", font=fsm, fill=MUTED)
    y += 36

    # next prompt + check
    prompt("python assets/raw-to-social/scripts/raw_to_social.py --check")
    d.text((x + 14, y), "python 3.13.5: OK  ·  pillow 11.1.0: OK  ·  numpy 2.1.3: OK", font=fsm, fill=MUTED)
    y += 28
    d.text((x + 14, y), "sRGB ICC: sRGB IEC61966-2.1 (system profile): OK", font=fsm, fill=MUTED)
    y += 28
    d.text((x + 14, y), "check: environment OK", font=fb, fill=MINT)
    y += 38

    # bottom chips
    chips = ["2048 px long edge", "q92", "4:4:4", "sRGB", "EXIF stripped", "originals untouched"]
    cx = x
    for label in chips:
        f = font("segoeui.ttf", 17)
        w = d.textlength(label, font=f)
        d.rounded_rectangle((cx, y, cx + w + 28, y + 34), radius=17, fill=(17, 31, 45), outline=(45, 68, 86), width=1)
        d.text((cx + 14, y + 17), label, font=f, fill=(190, 206, 219), anchor="lm")
        cx += w + 38

    d.text((x1 - 26, y1 - 24), "terminal demo · illustrative paths", font=font("segoeui.ttf", 15), fill=(88, 105, 121), anchor="rs")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.save(OUT, "PNG", optimize=True)
    print("wrote", OUT, im.size)


if __name__ == "__main__":
    main()
