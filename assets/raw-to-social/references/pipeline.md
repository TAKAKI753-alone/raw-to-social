# Pipeline reference — how `raw_to_social.py` turns RAWs into social JPEGs

This is the technical reference behind the **raw-to-social** skill. It covers
what the exporter does to each pixel, the exact JPEG/ICC settings, the input
formats it can and cannot read, the report/contact-sheet formats, overwrite
safety, and how the output was verified. For *when* to use the skill and the
user-facing workflow, see `SKILL.md`; for platform sizes and crop advice, see
`references/platforms.md`.

Script: `scripts/raw_to_social.py` (single file, Python 3.10+).
Dependencies: `requirements.txt` (Pillow >= 9.1, numpy >= 1.21).
Version: `0.1.0`.

---

## 1. Why the embedded JPEG (and what that means)

A camera RAW is not only sensor data. Sony ARW (and most TIFF-based DNG/NEF/
CR2/PEF) carries several **camera-rendered JPEGs** inside the file, including a
full-resolution one produced by the camera's own imaging pipeline. On the tested
Sony A7R V all 16 reference ARWs embed a **9504×6336** JPEG (4.1–9.2 MB, plus a
1616×1080 preview and a thumbnail); the raw sensor data is not used by this tool.

The original project needed a fully unattended batch export from a Windows
machine where Photoshop 2026/2025 + Camera Raw could not be driven: `Photoshop.exe
-r script.jsx` never executed the script (the process hung at "Not responding"
and exited without a log) and COM failed with `CO_E_SERVER_EXEC_FAILURE
(0x80080005)`; ffmpeg could not decode the ARWs' TIFF compression (32767). The
embedded full-resolution JPEG was the highest-quality source available without
a raw developer, and it is the one this skill uses.

Consequences to be explicit about with users:

- The output is the **camera's own rendering**: camera colour/tone, lens
  corrections, noise reduction, in-camera sharpening, white balance and
  highlight roll-off are whatever the camera baked in. This is **not** an Adobe
  Camera Raw "Adobe Color" or Lightroom render, and there is no highlight
  recovery, shadow lifting, dehaze or AI upscaling.
- The embedded JPEG is usually 4:2:2 and already sharpened by the camera. The
  exporter re-encodes the 2048 px result at 4:4:4 so no further chroma is lost,
  and adds only a light luma sharpening pass.
- If a RAW only embeds a preview-sized JPEG, the tool says so (see §3.3) and
  the result must not be presented as full resolution.
- The original RAW files are opened read-only and are never modified.

Tested source: 16 Sony A7R V (ILCE-7RM5) ARW selects, 9504×6336 embedded JPEG,
EXIF `ColorSpace=1` (sRGB), `Orientation=8`, no ICC in the embedded JPEG.
Synthetic fixtures cover DNG/NEF/CR2/PEF-shaped TIFFs, orientations 2–8,
preview+full embedded pairs, scan-only extraction and preview-sized sources.

---

## 2. Pipeline, step by step

For each selected source, `export_one()` runs:

### 2.1 Extract the largest embedded JPEG

`find_embedded_jpeg(data)` works on the full file bytes:

1. **TIFF IFD walk (primary).** Little- or big-endian TIFF header, IFD0 at the
   offset in bytes 4–7. Walk the IFD chain (next-IFD pointers), following
   `SubIFDs` (0x014A) as well. In every IFD read `JPEGInterchangeFormat`
   (0x0201) + `JPEGInterchangeFormatLength` (0x0202); slice the bytes, require
   an SOI (`FF D8`) start and validate by fully decoding with Pillow.
2. **SOI scan (fallback).** Only if the IFD walk finds no valid JPEG: scan for
   `FF D8 FF` from offset 12, walk each JPEG's markers to its EOI, validate,
   and keep valid candidates. This rescues TIFFs that don't reference their
   embedded JPEG (or exotic layouts).
3. **Selection.** The candidate with the **largest pixel area** wins; ties go
   to the longer byte stream. This reliably picks the full-resolution frame
   over thumbnails and previews. All candidates are recorded in the report.
4. **Declared raw size.** While walking the IFDs, the largest
   `ImageWidth`/`ImageLength` pair (0x0100/0x0101) is remembered as
   `raw_dims`; it is used for the preview-sized heuristic (§3.3). Some files
   don't declare raw dims; then only the absolute size check applies.

Sony A7R V ARW layout for reference: IFD0 → 490 KB preview, IFD1 → 11 KB thumb,
IFD2 → 9,312,164 B full JPEG at offset 684,032 (DSC08928). The full JPEG has no
APP1/ICC and 4:2:2 sampling.

### 2.2 Orientation

- Source of truth: the embedded JPEG's own EXIF Orientation (tag 0x0112) if it
  has a valid 1–8 value (`orientation_source: "embedded-jpeg-exif"`); otherwise
  the RAW/TIFF IFD0 Orientation (`"ifd"`); otherwise 1 (`"default"`). On the
  tested ARWs the embedded JPEG has no EXIF, so IFD0 `Orientation=8` is used.
- Rotation applied before cropping/resizing (`rotate_to_display`), matching
  Pillow's `exif_transpose` mapping:

  | Orientation | Transform | Tested ARW |
  |---|---|---|
  | 1 | none | |
  | 2 | flip left–right | |
  | 3 | rotate 180° | |
  | 4 | flip top–bottom | |
  | 5 | transpose | |
  | 6 | rotate 90° CW | |
  | 7 | transverse | |
  | 8 | **rotate 90° CCW** | 16/16 targets |

- `Orientation=8` on a stored 9504×6336 landscape frame gives a **6336×9504**
  portrait display image. The preview-sized warning uses embedded dims; the
  crop/resize plan uses oriented dims.

### 2.3 Colour → sRGB

The pixels are converted only when the source is known not to be sRGB;
otherwise the identity path is used so nothing shifts.

1. Embedded JPEG has an ICC profile: if the profile description contains
   `sRGB` or `IEC 61966`, no conversion; otherwise LittleCMS
   `profileToProfile` to sRGB with relative-colorimetric intent.
2. No embedded ICC and EXIF `ColorSpace=2` (Adobe RGB): convert using
   `AdobeRGB1998.icc` to sRGB if that profile is available; otherwise warn and
   treat the pixels as sRGB.
3. No embedded ICC and `ColorSpace=1` (sRGB): identity — the tested ARWs.
4. No ICC and no ColorSpace: warn and assume sRGB.

The **output ICC** is `sRGB IEC61966-2.1`, embedded as APP2. On Windows the
system profile `C:\Windows\System32\spool\drivers\color\sRGB Color Space
Profile.icm` (3144 bytes) is used; if it is unavailable (Linux/macOS/other),
LittleCMS's built-in sRGB profile is used instead. That changes only the
embedded profile bytes, not the pixels — but it does mean the *file hash* of an
export is platform-specific; byte-identical reproducibility is verified on the
same OS/profile (see §9).

### 2.4 Optional crop: `--aspect W:H` + `--crop-anchor`

Cropping happens **at full resolution, before downsampling** (so the 2048 px
output contains only real source pixels). `--aspect 4:5` means width:height
`4:5`, i.e. 0.8; `--aspect 3:4` means 0.75. `--crop-anchor` defaults to
`center` and requires `--aspect`.

- If the oriented image is **taller** than the target ratio, height is trimmed:
  `top` keeps the top edge and trims the bottom; `bottom` keeps the bottom edge
  and trims the top (usual choice for portraits: it removes sky/canopy, not
  feet/wheels); `center` trims both. `left`/`right` have no effect on a vertical
  crop and behave as `center`.
- If the image is **wider** than the target ratio, width is trimmed: `left`
  keeps the left edge, `right` the right edge, `center` both; `top`/`bottom`
  behave as `center`.
- Crop size rounding: `round(source_height × aw / ah)` (or
  `round(source_width × ah / aw)`); offsets are integer pixels. Every pixel of
  the output comes from inside the crop; there is never letterboxing or
  stretching.
- If the source already has the requested ratio, the crop box is the full frame
  (a recorded no-op).
- Cropping then follows the same resize rule, so **aspect presets never
  upscale**. A 2000×3000 source cropped to 4:5 gives 2000×2500, whose long edge
  (2500) is above 2048 → 1638×2048; a 3000×2000 landscape cropped to 4:5 gives
  1600×2000, long edge 2000 < 2048 → stays **1600×2000**.

Examples on the tested 6336×9504 portrait frames (embedded 9504×6336, ori 8):

| Command | Crop box (oriented px) | Output |
|---|---|---|
| default | none | 1365×2048 |
| `--aspect 4:5 --crop-anchor bottom` | 6336×7920, top 1584 px removed | 1638×2048 |
| `--aspect 4:5 --crop-anchor top` | 6336×7920, bottom 1584 px removed | 1638×2048 |
| `--aspect 3:4 --crop-anchor bottom` | 6336×8448, top 1056 px removed | 1536×2048 |
| landscape 9504×6336 `--aspect 4:5 --crop-anchor left` | 5069×6336, right 4435 px removed | 1638×2048 |

The report records `crop: {aspect, anchor, box:[l,t,r,b], dims:[w,h]}` so a
reviewer can see exactly what was trimmed.

### 2.5 Resize

`target_dims(w, h, long_edge)`:

- if `max(w, h) <= long_edge`: unchanged (never upscales);
- else scale = `long_edge / max(w, h)`; both sides rounded; the long side is
  forced to `long_edge` exactly (rounding safety).

The resampling is Pillow **LANCZOS** with `reducing_gap=3.0`. Example:
6336×9504 → `round(6336×2048/9504)=1365`, long edge 2048 → **1365×2048**.

### 2.6 Sharpening — luminance-only unsharp mask

Default `--sharpen light`: `radius=0.8 px`, `percent=55`, `threshold=3`.
`--sharpen medium` is `1.0 / 75 / 3`; `--sharpen none` skips the pass.

Implementation (`sharpen_luma`): compute Rec.601 luma
`Y = 0.299R + 0.587G + 0.114B`; run Pillow's Gaussian unsharp mask on the
8-bit luma plane; add the resulting luma delta **identically** to R, G and B;
clip to [0, 255]. Because the delta is common to all three channels, hue and
saturation do not move, and there is no colour fringing at high-contrast edges.
When the delta is zero the RGB values are bit-identical (no YCbCr round trip).

Why this amount: 100 % crops of a detailed foliage/bark frame and a surf frame
were compared across none / light / medium. `none` looked slightly soft after
Lanczos; `light` was visibly crisper with no halos or colour fringes; `medium`
was a touch crunchy in fine foliage. `light` is the default. Note the embedded
JPEG has already been sharpened in-camera; the pass is deliberately modest.
Sharpening is applied after resizing (output sharpening), and only when
`--sharpen` is not `none`.

### 2.7 JPEG encode and metadata

`save_jpeg()` calls Pillow with:

| Parameter | Value |
|---|---|
| Format | JPEG, **baseline** (`SOF0`, `progressive=False`) |
| Quality | **92** (default; `--quality 1..100`) |
| Chroma | **4:4:4** (`subsampling=0`) |
| Huffman tables | **optimized** (`optimize=True`) |
| ICC | **sRGB IEC61966-2.1**, APP2, 1 chunk |
| EXIF | none (`exif=b""`): no camera serial, dates, lens, GPS |
| XMP / IPTC / comments | never written |
| Output name | `<stem>.jpg` |

Header segments of the result: `SOF0`, `DQT`, `DHT`, `SOS`, plus `APP0`
(JFIF) and `APP2` (ICC) only. `APP1` (EXIF/XMP), `COM`, `APP13`, `APP14` are
absent, and the output has zero EXIF tags (including GPS). Metadata is *not*
copied from the RAW, so the camera serial/GPS/artist fields never leak.

Measured on the 16 reference exports (1365×2048, q92, 4:4:4): **0.31–1.21 MB**,
median ~0.65 MB, total 10.71 MB. Content drives size: a smooth sky/beach frame
is 0.31 MB, a detailed sand + foliage frame 1.21 MB. q95 gives 0.49–1.53 MB and
is visually indistinguishable at 100 %; q92 is kept as the default. Sizes are
below the "1.5–5 MB" figure sometimes quoted for 2048 px JPEGs because
1365×2048 at q92 4:4:4 simply is that small — which is good for social uploads.

### 2.8 Contact sheet (optional, `--contact-sheet JPG`)

Built after the export from the successful outputs, not from the RAW. Default
grid: up to 4 columns (`--contact-sheet-columns 1..8`; capped at the image
count), 400×600 cells, 28 px label strip, 14 px padding, dark `#181818`
background. Each image is fitted **intact** into its cell (letterboxed if its
aspect differs; no recropping); the label is
`<stem>  <w>x<h>  <KB> KB`. The sheet itself is JPEG quality 90, 4:4:4,
optimized, no ICC/EXIF. Cell grid for `n` images, `cols = min(columns, n)`,
`rows = ceil(n/cols)`: width = `cols*400 + (cols+1)*14`, height =
`rows*(600+28) + (rows+1)*14`. Example: 16 images, 4 columns → 1670×2582;
2 images, default → 842×656; 2 images, `--contact-sheet-columns 1` → 428×1298.
The sheet is a QA artifact — keep it out of the upload folder.

---

## 3. Input formats, selection and warnings

### 3.1 Supported formats

| Extension | Status | How it works |
|---|---|---|
| `.arw` (Sony) | **Tested** (16/16 A7R V) | Full-res embedded JPEG in IFD2; Orientation/ColorSpace from IFD0/Exif IFD |
| `.dng`, `.nef`, `.cr2`, `.pef` | **Best effort** | Same TIFF-IFD + embedded-JPEG extraction; works only if the file embeds a full-size JPEG (many do; some DNGs embed only previews) |
| `.cr3`, `.raf`, `.jpg`, `.png`, `.tif`, … | **Not supported** | Rejected with a clear message (CR3 is ISO-BMFF, RAF is not TIFF, etc.) |

Non-ARW inputs always carry a `best-effort format` warning in the report and
on stdout. If the embedded source is preview-sized, do not advertise the result
as full resolution; offer a raw-developer route instead.

### 3.2 Selection rules

Exactly one of these forms:

1. **Positional files:** `raw-to-social A.ARW B.ARW ...`
   (`--out` defaults to `./select`, i.e. `select/` under the current directory).
2. **Folder with explicit names:** `--input DIR --names DSC08928 DSC08929 ...`
   (names may be stems or file names with extension; case-insensitive; at
   least one). Default out: `<DIR>/select`.
3. **Whole folder, explicitly:** `--input DIR --all`. Default out:
   `<DIR>/select`.

`--input` **without** `--names` or `--all` is an error: the tool never sweeps a
folder unless asked. `--all`/`--names` without `--input` is an error; positional
files and `--input` cannot be mixed. Unknown names, ambiguous stems (same stem
with different extensions — pass the extension), duplicate output stems (two
inputs writing `same.jpg`), unsupported extensions and missing files are all
reported before anything is written. `--all` ignores non-RAW files (and
`.cr3`/`.raf`) in the folder.

### 3.3 Preview-sized warning

Two independent triggers set `preview_sized: true` and add warnings:

- **Relative:** `max(embedded w,h) < 0.75 × max(raw_dims)` when the IFD chain
  declares raw dimensions (e.g. embedded 600×400 vs declared 6000×4000).
- **Absolute:** embedded long edge `< 3000 px` (a full-resolution modern camera
  JPEG is normally ≥ 3000 px; the tested A7R V is 9504).

Separately, if the (possibly cropped) source long edge is below `--long-edge`
(default 2048), a `not upscaling` warning is added and the image stays at its
native size. `--check` shows `PREVIEW-SIZED` next to such inputs.

---

## 4. CLI reference

```
raw-to-social [RAW ...]
raw-to-social --input DIR (--names NAME [NAME ...] | --all) [--out DIR] [options]
raw-to-social --check [--input DIR (--names ... | --all)]
```

| Option | Default | Meaning |
|---|---|---|
| `RAW ...` | – | Positional RAW files (`.arw`, `.dng`, `.nef`, `.cr2`, `.pef`); output default `./select` |
| `--input DIR` | – | Folder containing RAWs; must be combined with `--names` or `--all`; output default `<DIR>/select` |
| `--names NAME ...` | – | Stems or file names to pick from `--input`; order preserved; duplicates dropped |
| `--all` | off | All supported RAW files in `--input` (sorted by name) |
| `--out DIR` | see above | Output folder; created if needed; must not be an existing file |
| `--force` | off | Permit overwriting existing `<stem>.jpg` outputs |
| `--long-edge PX` | `2048` | Target long edge (16–16384); never upscales |
| `--quality 1..100` | `92` | JPEG quality |
| `--sharpen {none,light,medium}` | `light` | `light` = luma USM 0.8/55/3; `medium` = 1.0/75/3; `none` |
| `--aspect W:H` | off | Crop at full resolution to this ratio before downsampling (e.g. `4:5`, `3:4`, `1:1`; sides 1–100) |
| `--crop-anchor {center,top,bottom,left,right}` | `center` | Which edge to keep when cropping; **requires** `--aspect` |
| `--report JSON` | off | Write the JSON run report (see §5); parent folders created |
| `--contact-sheet JPG` | off | Write the QA contact sheet (§2.8); parent folders created |
| `--contact-sheet-columns N` | `4` | Columns (1–8), capped at image count |
| `--dry-run` | off | Print selection/plan/crop/target dims; **write nothing** |
| `--check` | off | Check Python/Pillow/numpy/ICC and, if selected, each input; **write nothing** |
| `--version` | – | Print `raw-to-social 0.1.0` and exit |

`--check` and `--dry-run` cannot be combined. `--report`/`--contact-sheet` are
not written in `--dry-run` or `--check` (a note is printed in dry-run).

### 4.1 Exit codes

| Code | Meaning |
|---|---|
| 0 | Success; or `--check` environment+inputs OK; or `--dry-run` plan OK |
| 1 | At least one image failed; `--check` failed; a requested report/contact sheet could not be written; `--dry-run` found an unreadable input |
| 2 | Preflight abort: bad selection/arguments, existing outputs without `--force`, `--out` is a file / cannot be created, no input files |

### 4.2 Overwrite safety

For a real export **and `--dry-run`**, preflight computes every output path
`<out>/<stem>.jpg` and checks all of them **before** creating the output folder
or writing anything. Any existing output without `--force` lists the conflicting
files, writes nothing (not even the non-conflicting images or the report) and
exits **2**. With `--force` the existing outputs are overwritten and the run
prints `overwriting N existing output(s)`. A per-file guard also refuses to
overwrite during the loop if `--force` is absent. `--out` and `--report` may
point at the same folders as long as they are not an output file; contact
sheet/report paths are explicitly given by the user and are always rewritten.

`--check` is informational: if outputs already exist it prints
`note: N output file(s) already exist ... a real export would abort unless
--force is passed` and **still exits 0** (nothing is written). Inputs checked by
`--check` are judged only on readability/extraction; preview-sized sources pass
with warnings. `--check` alone (no inputs) checks the environment.

### 4.3 `--dry-run` vs real export

`--dry-run` probes every selected input (extraction, orientation, crop,
target dims), prints one line per file plus warnings, then the final line
`dry run: would export N file(s) to <out>; no files were written`. It does not
create the output folder, does not write images, report or contact sheet, and
mirrors the real preflight: existing outputs without `--force` → exit 2;
unreadable input → exit 1; otherwise exit 0.

### 4.4 Examples

```powershell
# environment check
python scripts\raw_to_social.py --check

# named subset, select/ beside the source folder
python scripts\raw_to_social.py --input "D:\Photos\Shoot" --names DSC08928 DSC08929

# whole folder (explicit)
python scripts\raw_to_social.py --input "D:\Photos\Shoot" --all

# explicit files -> ./select
python scripts\raw_to_social.py "D:\Photos\Shoot\DSC08928.ARW" "D:\Photos\Shoot\DSC08929.ARW"

# Instagram 4:5, keep the bottom, separate folder
python scripts\raw_to_social.py --input "D:\Photos\Shoot" --names DSC08929 --out "D:\Photos\Shoot\select-4x5" --aspect 4:5 --crop-anchor bottom

# Xiaohongshu 3:4
python scripts\raw_to_social.py --input "D:\Photos\Shoot" --names DSC09003 --out "D:\Photos\Shoot\select-3x4" --aspect 3:4 --crop-anchor bottom

# dry run, then export with QA artifacts kept out of select/
python scripts\raw_to_social.py --input "D:\Photos\Shoot" --names DSC08928 --dry-run
python scripts\raw_to_social.py --input "D:\Photos\Shoot" --names DSC08928 --report "D:\Photos\Shoot\qa\report.json" --contact-sheet "D:\Photos\Shoot\qa\contact-sheet.jpg"
```

Typical run: 16 Sony A7R V frames (70 MB ARW each, 60 MP embedded JPEG) in
~29 s (~1.6–1.9 s/image) on the test machine; peak memory is dominated by one
decoded full-resolution JPEG (~180 MB RGB) plus the raw file bytes.

---

## 5. Report schema (`--report`)

UTF-8 JSON (ensure_ascii=False, 2-space indent, trailing newline). Written after
the export (also when some images fail) and before the final summary line.

```jsonc
{
  "tool": "raw-to-social",
  "version": "0.1.0",
  "generated": "2026-12-18T23:05:11+08:00",
  "environment": {
    "python": "3.13.5", "python_executable": "C:\\...\\python.exe",
    "platform": "Windows-11-...", "pillow": "11.1.0", "numpy": "2.1.3",
    "dependencies_ok": true,
    "icc": {"description": "sRGB IEC61966-2.1", "bytes": 3144,
            "source": "system profile: C:\\Windows\\...\\sRGB Color Space Profile.icm"}
  },
  "run": {
    "mode": "export",
    "selection": {"mode": "names", "input_dir": "F:\\东海岸",
                  "requested_names": ["DSC08928", "..."], "sources": ["F:\\东海岸\\DSC08928.ARW", "..."]},
    "out_dir": "...\\export",
    "long_edge": 2048, "quality": 92, "sharpen": "light",
    "sharpen_preset": {"mode": "luma-only USM", "radius": 0.8, "percent": 55, "threshold": 3},
    "aspect": null, "crop_anchor": null, "force": false,
    "jpeg": {"subsampling": "4:4:4", "baseline": true, "progressive": false,
             "optimize": true, "icc": "sRGB IEC61966-2.1", "exif": "stripped"}
  },
  "contact_sheet": null,          // or {path, ok, columns, rows, images, width, height, bytes}
  "records": [ /* one per selected source, in selection order */ ],
  "summary": {"total": 16, "ok": 16, "failed": 0, "total_bytes": 11232398,
              "min_bytes": 323388, "max_bytes": 1266569, "elapsed_s": 29.3}
}
```

Per-image record (failure records carry `status:"error"` and `error`; fields
after the failure point are absent):

| Field | Meaning |
|---|---|
| `name`, `source`, `extension`, `format` | Stem, absolute source path, lowercase extension, `arw` or `best-effort-<ext>` |
| `status` | `ok` or `error` |
| `source_bytes`, `make`, `model` | File size; Make/Model from IFD0 if present |
| `orientation`, `orientation_source` | Applied EXIF orientation and where it came from (`embedded-jpeg-exif`/`ifd`/`default`) |
| `exif_colorspace`, `color_note` | RAW `ColorSpace` tag and the colour decision taken |
| `raw_dims` | Largest declared IFD dimensions (preview heuristic), or `null` |
| `embedded` | `{offset, length, method: "ifd"|"soi-scan", dims:[w,h], mode, icc_bytes, candidates:[{offset,length,width,height,mode,method}]}` — all embedded JPEGs found, winner first by area |
| `preview_sized`, `warnings` | Boolean and human-readable warning strings (preview-sized, best-effort format, not upscaling, colour warnings) |
| `oriented_dims` | Size after orientation, before crop/resize |
| `crop` | `null` or `{aspect, anchor, box:[l,t,r,b], dims:[w,h]}` |
| `cropped_dims`, `out_dims`, `resized` | After crop; final; whether resizing happened |
| `sharpen` | `null` or `{mode:"luma-only USM", radius, percent, threshold}` |
| `out_path`, `out_bytes`, `out_sha256` | Output file, size and SHA-256 |
| `out_dims`, `out_mode`, `out_sampling`, `out_progressive` | Re-opened from disk: size, mode, chroma (`4:4:4`), progressive flag (false) |
| `out_icc_desc`, `out_icc_bytes`, `out_exif_tags` | Verified ICC description/size and EXIF tag count (0) |
| `elapsed_s` | Wall time for the image |
| `error` | Present on failure (`TypeName: message`); set `RAW_TO_SOCIAL_DEBUG=1` to add `traceback` |

`out_sha256` is computed from the file as written and is what you compare
across runs/regression sets.

---

## 6. Determinism and byte-identical regression

For a fixed input, options, dependency versions and ICC source, the output is
deterministic: re-running produces byte-identical JPEGs (the test suite asserts
this; a full 16-image second export in QA matched every SHA-256).

The refactored CLI was validated against the original delivered set:

- **16/16 SHA-256 identical** between `staging/final/DSC*.jpg` (delivered
  reference, exported by the original `scripts/final/export_jpg.py`) and the
  new CLI's `qa/raw-to-social-skill/export/DSC*.jpg`, with the same ICC
  (3144 B Windows sRGB), q92, 4:4:4, baseline, optimized, Lanczos
  `reducing_gap=3.0`, light luma USM and no EXIF. The report's `out_sha256`
  agrees with both files. Hashes: `qa/raw-to-social-skill/sha256-compare.txt`.
- Also verified in QA: `--check` (16/16 inputs OK), clean `--dry-run`
  (16 planned, nothing written), default-out dry-run correctly detecting the
  existing `F:\东海岸\select` files as a preflight conflict, and 4:5/3:4 crops
  of real frames (1638×2048 / 1536×2048).

Byte-identical caveat: on non-Windows hosts (or a Windows machine without the
system sRGB profile) the embedded ICC falls back to LittleCMS's built-in sRGB,
so the JPEG bytes differ (pixel data is the same); likewise a different Pillow
or numpy version may change compressed bytes. Compare pixels or rerun on the
same platform when hashes matter.

---

## 7. Tests

Python `unittest` (no real RAW needed — fixtures are generated):

```powershell
# from the repository root
python -m unittest discover -s tests -p "test_*.py" -v
```

- `tests/common.py` — synthetic RAW writer: minimal TIFF-based ARW/DNG/NEF/
  CR2/PEF with embedded JPEG(s), IFD0/IFD1 chain, Exif IFD (`ColorSpace`, a GPS
  pointer), optional preview + full pair, scan-only layout; independent JPEG
  marker parser; CLI subprocess runner; colour assertions.
- `tests/test_pipeline.py` — pure functions: target dimensions / no-upscale /
  rounding, crop boxes and anchors, plan geometry on real A7R V sizes
  (6336×9504 → 1365×2048; 4:5 → 1638×2048; 3:4 → 1536×2048; landscape 4:5),
  orientation mapping against Pillow's canonical `exif_transpose` for 2–8 and
  hand-derived 8/6/3, sharpening invariance on flat colour, preview heuristic,
  extraction (largest wins, scan fallback, preview flag, missing JPEG, embedded
  orientation precedence), constants/spec.
- `tests/test_cli.py` — end-to-end subprocess tests: `--version`/`--help`,
  argument/selection errors (exit 2), `--check` (env-only, inputs, preview flag,
  unreadable input, no writes), input selection and default `select/` folders
  (positional vs `--input`), stems/file names, ambiguity, `--all` ignoring
  non-RAWs, default spec (dims, SOF0, 4:4:4, sRGB ICC, no APP1/COM/GPS/EXIF,
  orientation content), deterministic rerun, sharpen/quality/long-edge options,
  no-upscale, preview-sized source warnings, best-effort DNG/NEF/CR2/PEF,
  partial failure (report + sheet from good images, exit 1), 4:5 and 3:4 crops
  with top/center/bottom and left/center/right anchors verified by pixel colour,
  anchor fallback, same-aspect no-op, crop no-upscale, dry-run (writes nothing,
  plan, conflict mirror, bad input), preflight abort before any write, `--force`,
  report/contact-sheet structure, have dimensions, columns option, UTF-8.

Total: **74 tests** (35 pipeline + 39 CLI); they run in ~45 s on the test
machine. Test artifacts use a scratch directory: system temp by default; set
`RAW_TO_SOCIAL_TEST_TMP=<dir>` to place it elsewhere (e.g. inside a workspace
when the sandbox's temp area is not writable). `tempfile.mkdtemp`'s 0o700
directories can be unusable under restricted Windows tokens, so `common.py`
uses a plain `mkdir` helper instead.

Verification for the 0.1.0 release: **74/74** tests, **16/16** exports OK, and
**16/16** outputs byte-identical (SHA-256) to the reference set. The personal
photos and the internal QA logs are not shipped in this repository.

---

## 8. Limits and risks

- **Not a raw developer.** No highlight recovery, shadow lifting, WB/exposure
  changes, colour grading, dehaze, AI denoise or upscaling. If the user wants
  those or an ACR/Lightroom look, explain the limit and offer a manual
  raw-developer route instead of promising it.
- **Camera JPEG quality ceiling.** The embedded JPEG is usually 4:2:2, sometimes
  lower quality than a fresh q92 export; output 4:4:4 prevents further chroma
  loss but cannot restore detail the camera discarded. In-camera sharpening and
  noise reduction are baked in.
- **Preview-sized source.** Some RAWs (especially converted DNGs and non-Sony
  bodies) embed only previews. The tool warns and refuses to upscale; do not
  present such output as full resolution. `--check`/`--dry-run` show
  `PREVIEW-SIZED` before any export.
- **Formats.** Only `.arw` is tested. `.dng/.nef/.cr2/.pef` are best-effort and
  depend on a full-size embedded JPEG; `.cr3`/`.raf` and other non-TIFF formats
  are rejected.
- **Metadata.** EXIF/GPS/XMP are stripped, including copyright/artist fields;
  the tool does not write artist or IPTC data. Only the sRGB ICC and JFIF APP0
  headers are emitted with the codec tables.
- **ICC cross-platform bytes.** See §6; pixels are converted only when the
  source is not sRGB.
- **No network, no upload, no accounts.** The tool only writes `<out>/<stem>.jpg`
  plus the optional report and contact sheet; RAW inputs are read-only. It
  never deletes or renames sources.
- **Filenames.** Outputs are `<stem>.jpg`; two sources with the same stem
  cannot be selected in one run (error). Non-ASCII stems/paths are fine
  (UTF-8 report, Windows long paths are the OS's business).
- **Huge images.** A 60 MP embedded JPEG costs ~180 MB decoded plus the raw
  file in memory per image, processed one at a time. Very large batches are
  sequential; ~1.8 s/image is typical.
- **Aspect presets never upscale and never pad.** A landscape frame cropped to
  4:5 with a short edge below 2048 stays smaller than 2048 (e.g. 3000×2000 →
  1600×2000); the warning says so. Check `--dry-run` target dims when cropping
  small or non-portrait sources.

---

## 9. Verified environment

| Item | Value |
|---|---|
| OS | Windows 11 (10.0.26100) |
| Python | 3.13.5 |
| Pillow | 11.1.0 (LittleCMS for ICC) |
| numpy | 2.1.3 |
| Input | 16 Sony A7R V ARW selects, embedded 9504×6336 JPEG, 4:2:2, no ICC, IFD0 `Orientation=8`, Exif `ColorSpace=1` |
| Output | 1365×2048, q92, 4:4:4, baseline, optimized, sRGB IEC61966-2.1 ICC (3144 B), 0.31–1.21 MB |
| Reference identity | 16/16 SHA-256 match with the original delivered set |
| Runtime | 16 frames in 28.7–30.5 s (~1.6–1.9 s/image) |

The original Photoshop/Camera Raw automation dead end is documented in the
project workspace (`scripts/ps/`, `staging/ps/`) but is not part of the skill;
this skill deliberately needs only Python + Pillow + numpy and no Adobe app.
