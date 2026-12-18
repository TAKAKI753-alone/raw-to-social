---
name: raw-to-social
description: "Convert, resize and compress large RAW photos to social-media-ready JPEGs. Use when a photographer wants to export selected Sony ARW (or TIFF-based RAW with a full-size embedded JPEG) for WeChat, Weibo, Xiaohongshu, Instagram or X: 2048 px long edge, JPEG q92 4:4:4, embedded sRGB, light sharpening, EXIF/GPS stripped, originals untouched, output in select/. Optional 4:5/3:4 crops. Not a RAW developer; no tone edits or highlight recovery."
---

# RAW to Social

Turn selected large RAW files into upload-ready sRGB JPEGs while keeping the camera's own rendering, framing and aspect ratio. No Lightroom, no upload, no changes to the RAW originals.

## Default deliverable

- Long edge **2048 px**, never upscaled; 3:2 stays 3:2 (a 6336×9504 portrait becomes **1365×2048**).
- **JPEG q92, 4:4:4, baseline, optimized**, embedded **sRGB IEC61966-2.1** profile.
- **Light luminance-only USM** (0.8 px / 55% / threshold 3).
- EXIF/GPS/XMP stripped; output named `<stem>.jpg` inside **`select/`**.
- Input folder given → output `select/` beside it. Explicit file list → output `./select`. Use `--out` when the user wants another place.
- Originals untouched; existing outputs are never overwritten unless the user approves `--force`.

## When to use

Use for requests such as "compress these RAWs for WeChat / Weibo / Xiaohongshu / Instagram / X", "batch-export my selects", "make 2048 px JPEGs", "make 4:5 or 3:4 versions", or "shrink these 70 MB ARW files so I can post them".

Do **not** use for deep RAW development, highlight recovery, HDR, AI upscaling, subject-aware cropping, or a Lightroom/ACR color look. Explain that this skill exports the camera's full-resolution JPEG rendering, then offer a manual raw-developer route instead.

## Workflow

1. **Clarify the selection.** Identify the exact files or folder and whether the user wants all of them or a named subset. When the user has already picked frames, export exactly those; do not broaden to every RAW in the folder without asking. If the user asks for a platform crop, confirm the aspect (4:5 Instagram, 3:4 Xiaohongshu) before cropping.
2. **Check the environment.** From this skill's base directory (shown by the skill loader), run `python scripts/raw_to_social.py --check` (use `python3` if needed). Python 3.10+, Pillow and numpy are required; if missing, ask before installing with `python -m pip install -r requirements.txt` or a virtual environment.
3. **Dry-run first.** Run the export command with `--dry-run` to confirm the selected files, output folder, crop and target dimensions. It writes nothing. If it exits 2 because outputs already exist, do not pass `--force` without the user's approval: choose a new `--out` or ask first. (Dry-run mirrors the real no-overwrite preflight, so a conflict is expected, not a crash.)
4. **Export.**
   - Named subset, `select/` beside the source folder:
     `python scripts/raw_to_social.py --input "D:\Photos\Shoot" --names DSC08928 DSC08929 --out "D:\Photos\Shoot\select"`
   - Whole folder:
     `python scripts/raw_to_social.py --input "D:\Photos\Shoot" --all`
   - Instagram 4:5 version (trim sky/canopy, keep bottom):
     `python scripts/raw_to_social.py --input "D:\Photos\Shoot" --names DSC08929 --out "D:\Photos\Shoot\select-4x5" --aspect 4:5 --crop-anchor bottom`
   - Add `--report qa/export-report.json` and/or `--contact-sheet qa/contact-sheet.jpg` for a review pass; keep those out of the upload folder.
5. **Review, do not silently cull.** If the host can display images, open the contact sheet and at least the first frame and any flagged frame; otherwise use the report and say visual review was not possible. Flag soft-focus subjects, near-duplicates, weak compositions, clipped highlights and deep shadows. Export everything the user asked for, even if a frame is weak; let the user decide what to drop.
6. **Report back.** Give the output folder, file count, total and per-file size range, dimensions, and the spec above. Mention any extraction warnings, failed files, preview-sized sources, or crop decisions. Do not claim files were posted anywhere.

## Rules and limits

- Source is the largest **camera-rendered JPEG embedded in the RAW** (9504×6336 on the tested Sony A7R V), not a raw develop. Camera color/tone are preserved; highlight recovery and shadow lifting beyond the JPEG are not possible.
- Sony ARW is tested. DNG/NEF/CR2/PEF (TIFF-based RAW with an embedded full-resolution JPEG) are best-effort. If the script warns that the embedded source is preview-sized, do not present the result as full resolution; offer a raw-developer route instead.
- CR3, RAF and other formats without a TIFF IFD or full-size embedded JPEG are unsupported; say so instead of guessing.
- Strip metadata by default. If the user needs copyright/artist fields, say this skill does not write them.
- No network access, no upload, no account handling. Only write JPEGs and the optional report/contact sheet.
- The default 2048/q92/4:4:4 export typically lands at 0.3–1.5 MB per image and is intended to survive a platform re-encode. Do not downscale to 1080 unless the user explicitly asks for a thumbnail-grade set.

## References

- `references/platforms.md` — platform dimensions, crop anchors and file-size guidance.
- `references/pipeline.md` — extraction, orientation, color, JPEG settings, limits and verification.
