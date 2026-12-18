<p align="center">
  <img src="assets/social-preview.png" alt="raw-to-social — Big RAW in. Ready-to-post JPEG out." width="100%">
</p>

# raw-to-social

**Big RAW in. Ready-to-post JPEG out.** A DeepSeek Harness skill (also a plain `SKILL.md` bundle) for photographers who shoot 45–61 MP RAW and want their selects on social media without a Lightroom export marathon.

[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)](assets/raw-to-social/requirements.txt)
[![DSH 0.2+](https://img.shields.io/badge/DSH-0.2%2B-4f46e5?style=flat-square)](https://github.com/deepseek-ai/deepseek-harness)
[![Skill](https://img.shields.io/badge/format-SKILL.md-111827?style=flat-square)](assets/raw-to-social/SKILL.md)

English | [中文](README.zh.md)

---

## The problem

A 61 MP Sony ARW is 60–75 MB. WeChat, Weibo, Xiaohongshu and Instagram display at roughly 1080–1440 px, so sending the RAW is not an option: it is slow, often downscaled unpredictably, and winds up in the cloud. Exporting a 16-frame carousel by hand in Lightroom is tedious, and a generic converter or cloud service can change the camera's colour — or upload private frames somewhere you did not intend.

`raw-to-social` takes the **full-resolution camera-rendered JPEG embedded in each RAW**, corrects orientation, downsamples to one clean social standard, adds a light luminance-only sharpen, strips metadata and writes a ready-to-upload `select/` folder. Nothing leaves your machine.

> It is **not** a RAW developer. It preserves the camera's rendering; for highlight recovery, a custom tone curve or a different colour look, develop the RAW in Lightroom/ACR first.

## What you get

| Property | Default |
| --- | --- |
| Long edge | **2048 px**, never upscaled |
| Aspect | source aspect kept (3:2 → 1365×2048 for a 6336×9504 portrait) |
| Encoding | JPEG **q92**, **4:4:4**, baseline, optimized Huffman |
| Colour | 8-bit **sRGB IEC61966-2.1 ICC** embedded; source sRGB assumed or converted if ICC/AdobeRGB is known |
| Sharpening | light **luminance-only** unsharp mask (0.8 px / 55% / threshold 3) |
| Metadata | EXIF/GPS/XMP stripped; no orientation surprises |
| Size | **0.31–1.21 MB** per image on the 16 test selects (total 10.71 MB) |
| Output | `<stem>.jpg` in **`select/`** beside the source folder; originals untouched |

Every file is reopened and checked after writing: dimensions, ICC, 4:4:4, baseline JPEG and no EXIF. The CLI reports extraction warnings and can write a JSON report and contact sheet for review.

**Verified:** 74 exporter tests on synthetic ARW/DNG/NEF/CR2/PEF fixtures, Node plugin/repo tests, and a 16-image Sony A7R V regression whose outputs are **byte-identical (SHA-256)** to the reference exports (0 failures, 16/16). Also verified at release: clean-profile DSH tarball install, `--dump-config` mount, skill loading with its base-directory hint, and `npx skills add ... --list` discovery (finds 1 skill: `raw-to-social`).

## Install

### 1. As a DSH skill plugin (recommended)

```sh
dsh plugin --profile web add github:TAKAKI753-alone/raw-to-social
```

or from the prebuilt release tarball (no git, no build step):

```sh
dsh plugin --profile web add https://github.com/TAKAKI753-alone/raw-to-social/releases/latest/download/raw-to-social.tgz
```

The package is not on npm yet; the name `dsh-skill-raw-to-social` is reserved for a future release. `github:TAKAKI753-alone/raw-to-social` also installs from source.

Restart DSH, then ask naturally — for example: *"Use raw-to-social to export my 16 selects in F:\Photos\EastCoast to 2048 px JPEGs."* The skill is also available as `/raw-to-social` where slash skills are supported.

The DSH plugin wrapper has **no Node runtime dependencies and no build step**. It registers the bundled skill through `ctx.skills`; removing the bundle uninstalls it cleanly. The skill itself needs **Python 3.10+, Pillow and numpy** (installed below).

### 2. As a plain skill

For Claude Code, Codex, Gemini CLI, Cursor, or DSH's file-system skill provider:

```sh
npx skills add https://github.com/TAKAKI753-alone/raw-to-social --skill raw-to-social   # npx skills needs Node >= 22.20
# or copy the bundle:
cp -r .agents/skills/raw-to-social ~/.dsh/skills/raw-to-social    # DSH
cp -r .agents/skills/raw-to-social ~/.claude/skills/raw-to-social # Claude Code
```

The `.claude-plugin/` files are metadata for the `npx skills` CLI; the skill is exposed through the `.agents/skills/` container (npx installs it into your host's skill folder), not through Claude Code's plugin marketplace.

The skill only needs **Python 3.10+, Pillow and numpy**:

```sh
python -m pip install -r assets/raw-to-social/requirements.txt
```

### 3. From a clone

```sh
git clone https://github.com/TAKAKI753-alone/raw-to-social
cd raw-to-social
npm test                                  # plugin + repo consistency (Node 22+)
python -m unittest discover -s tests -p "test_*.py" -v   # exporter tests (Pillow + numpy)
```

## Use it

```sh
# inspect the environment and supported formats
python assets/raw-to-social/scripts/raw_to_social.py --check

# export 16 named selects into the select/ folder beside the RAWs
python assets/raw-to-social/scripts/raw_to_social.py \
  --input "F:\Photos\EastCoast" \
  --names DSC08928 DSC08929 DSC08930 DSC08943 DSC08944 DSC08979 DSC08983 DSC08984 \
          DSC08989 DSC08991 DSC08992 DSC09003 DSC09007 DSC09010 DSC09014 DSC09019 \
  --out "F:\Photos\EastCoast\select"

# make an Instagram 4:5 set, trimming sky/canopy and keeping the bottom
python assets/raw-to-social/scripts/raw_to_social.py \
  --input "F:\Photos\EastCoast" --names DSC08929 DSC08991 \
  --out "F:\Photos\EastCoast\select-4x5" --aspect 4:5 --crop-anchor bottom
```

Useful flags: `--all`, `--dry-run`, `--force`, `--long-edge`, `--quality`, `--sharpen none|light|medium`, `--aspect W:H`, `--crop-anchor center|top|bottom|left|right`, `--report FILE`, `--contact-sheet FILE`, `--contact-sheet-columns N`, `--check`, `--version`. Run with `--help` for the full list.

<p align="center"><img src="assets/screenshot-terminal.png" alt="raw-to-social terminal demo: export 3 selects, verify 1365x2048 and 0.63–0.85 MB files" width="100%"></p>

> Let the agent pick the flags. In DSH the skill reads the request, confirms the selected files and target crop, dry-runs, exports, and reports any soft-focus or duplicated shots instead of silently dropping them. Where the host can display images, it also reviews the optional contact sheet; dry-run may exit 2 when the target folder already has outputs, because that mirrors the real no-overwrite preflight.

## Platform crops

| Where | Upload | Crop |
| --- | --- | --- |
| WeChat (chat / Moments) | 1365×2048, 3:2 | none; send as original ("原图") when quality matters |
| Weibo / X / Threads | 1365×2048, 3:2 | none |
| Xiaohongshu | 1536×2048, 3:4 | `--aspect 3:4 --crop-anchor bottom` (trim top sky/canopy) |
| Instagram feed | 1638×2048, 4:5 | `--aspect 4:5 --crop-anchor bottom` |
| Instagram Stories / Reels | 9:16 | manual re-crop in the app; automatic 9:16 is too risky |

The default 2048 px is above every in-feed display size and survives one platform recompression. 2560/4096 add bytes that the platforms discard; 1080 throws away zoom detail. Keep the RAW for archive — this is a delivery format. More detail and per-image crop guidance: [`references/platforms.md`](assets/raw-to-social/references/platforms.md).

## How it works

1. Walk the RAW's TIFF IFD chain and byte-extract the **largest valid embedded JPEG** (on the tested Sony A7R V: 9504×6336, 4–9 MB, stored landscape).
2. Read `Orientation` / `ColorSpace` from the RAW EXIF; rotate the embedded JPEG (Orientation 8 → 90° CCW) and keep sRGB. If an embedded ICC or AdobeRGB flag is present, convert with LittleCMS.
3. Crop only if `--aspect` is given, then Lanczos-downsample to the target long edge (2048 default, never upscale).
4. Apply a luminance-only unsharp mask, then save baseline optimized q92 4:4:4 JPEG with the sRGB profile, no EXIF/GPS.
5. Reopen every output and verify size, mode, profile, chroma sampling, baseline marker and metadata.

### Why the camera-embedded JPEG instead of a RAW decode?

On the 16 test frames, the embedded full-res JPEG is the camera's own rendering, matches the embedded 1616×1080 preview (mean ΔE76 ≈ 1.6, max 2.4) and reproduces the exact 9504×6336 framing. On DSC08928, an independent Microsoft Raw Image Decoder (WIC) decode was slightly cooler and flatter (whole-frame ΔE76 ≈ 5.4) and needed a 32/28 px horizontal, 20 px top/bottom border crop. At 2048 px, the camera JPEG's 4:2:2 compression and full-resolution micro-detail are immaterial; its colour and tone are the photographer's in-camera choices. If you need highlight recovery or a custom raw development, this route is intentionally not for you.

## Safety and limits

- **No network, no accounts, no uploads.** The script reads RAWs and writes JPEGs plus the optional report and contact sheet.
- **Originals are never modified.** Existing outputs abort the run unless `--force`.
- **Metadata is stripped**, including GPS and camera serials, for safe sharing. This skill does not add copyright/artist fields.
- **Sony ARW is tested.** TIFF-based DNG/NEF/CR2/PEF with an embedded full-resolution JPEG are best-effort; the script warns when the largest embedded JPEG is preview-sized. CR3, RAF and formats without a full-size embedded JPEG are unsupported.
- **No highlight recovery, HDR, AI upscaling or subject-aware cropping.** Sky glow near clipping in the camera JPEG stays clipped. Deep shadows stay as recorded. 4:5/3:4 crops are fixed-ratio crops; review them.
- **Do not silently cull.** Soft or duplicated frames are reported, not removed.

## Camera compatibility

Tested with **Sony ILCE-7RM5 (A7R V)** + FE 70-200mm F2.8 GM OSS II, 16 selects, 61 MP, 9504×6336 embedded JPEGs. Other Sony ARW bodies with full-size embedded JPEGs should behave the same; other TIFF-based brands are best-effort. If the embedded JPEG is only a preview, the tool warns; use a real raw developer for that camera.

## Project layout

```
raw-to-social/
├─ assets/raw-to-social/        # canonical skill: SKILL.md, scripts, references
├─ .agents/skills/raw-to-social/# same bundle, for plain SKILL.md hosts
├─ lib/index.js                 # DSH plugin: registers the skill on ctx.skills
├─ cordis.patch.yml             # bundle composition layer
├─ scripts/                     # sync/check/set-owner + asset generators
├─ tests/                       # Node plugin tests + Python exporter tests
├─ market/                      # ready-to-submit marketplace metadata
├─ PUBLISHING.md                # where and how to list the skill
└─ screenshots.json             # storefront screenshots
```

## Marketplaces

`raw-to-social` is packaged for the DeepSeek Harness ecosystem: a DSH skill plugin (`dsh.bundle`), a plain `SKILL.md` bundle, and `.claude-plugin` metadata for the skills CLI. The main community routes — awesome-dsh-plugin (the curated list that feeds the dshmarket app and dshmarket.com), 2BingLing/dsh-market (dsh.market), and the topic-driven marketplaces — are documented in [`PUBLISHING.md`](PUBLISHING.md), with copy-paste entries in [`market/`](market/).

## Credits

Built from a real Sony A7R V + FE 70-200mm F2.8 GM II workflow; the 16-image regression set (East Coast Park, Singapore) was exported with the same pipeline that became this skill. The skill, CLI and docs are MIT-licensed. Camera JPEGs and test photographs are not part of the repository.

## License

[MIT](LICENSE) © 2026 raw-to-social contributors
