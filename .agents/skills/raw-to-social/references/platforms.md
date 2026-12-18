# Platforms, crops and file sizes

The default is a **2048 px long edge, 3:2, q92 4:4:4 sRGB JPEG**. That is deliberately larger than most in-feed displays: WeChat, Weibo, Xiaohongshu and Instagram re-encode uploads to roughly 1080–1440 px wide, so 2048 px keeps detail through one recompression without producing 70 MB originals or 10 MB uploads.

## One recommendation per platform

| Where | Upload this | Crop | Why |
| --- | --- | --- | --- |
| WeChat chat / Moments | 1365×2048 (3:2) | none; send as original ("原图") if you care about quality | chat recompresses; "原图" keeps the 0.3–1.5 MB file intact |
| Weibo | 1365×2048 (3:2) | none | supports a 2048 px long edge and tap-to-zoom |
| Xiaohongshu (RED) | 1536×2048 (3:4) | trim ~11% of height, usually sky/canopy; `--crop-anchor bottom` | 3:4 is the feed-native portrait ratio; 2:3 gets cropped by the app anyway |
| Instagram feed | 1638×2048 (4:5) | trim ~17% of height, usually sky/canopy; `--crop-anchor bottom` | 4:5 is the tallest feed ratio; 2:3 is auto-cropped |
| Instagram Stories / Reels | 9:16 vertical | manual re-crop in Instagram; this skill does not make 9:16 | subject-dependent; auto-cropping here is too risky |
| X / Threads | 1365×2048 (3:2) | none | no need to crop |
| Archive | keep the ARW or a full-res JPEG | none | never use the 2048 export as the archive |

## Crop anchor

Only crop when the user asks. The pipeline crops at full resolution, then downsamples.

- `--aspect 4:5` on a portrait 3:2 source removes height: **top** keeps the top and trims the bottom; **bottom** keeps the bottom and trims the top sky/canopy; **center** trims both.
- `--aspect 3:4` behaves the same way on portrait sources.
- On a landscape source the same aspect may remove width: **left** keeps the left, **right** keeps the right, **center** trims both. Check the dry-run target dimensions before exporting.
- For people near the bottom of a vertical frame, `--crop-anchor bottom` is usually the safer default: it removes empty sky instead of feet or wheels. Review the result; never crop a subject's head or feet just to hit a ratio.
- Aspect presets never upscale. A source whose long edge is below 2048 stays at native size (with a warning).

## Quality vs size

Measured on 16 Sony A7R V selects (9504×6336 embedded camera JPEGs → 1365×2048):

| Setting | Typical size | Notes |
| --- | --- | --- |
| 2048 q92 4:4:4 (default) | 0.31–1.21 MB | recommended for social |
| 2048 q92 4:2:0 | ~16% smaller | fine for chat; slightly weaker red/orange edges |
| 2048 q95 4:4:4 | ~35% larger | visually indistinguishable at 100%; not worth it for social |
| 2560 / 4096 | 1.5–4× larger | platforms downscale anyway; only useful for your own site or archive |

The default deliberately avoids 1080 px: most services downscale anyway, and a 1080-only file cannot be zoomed or reused. For a messaging-only thumbnail set, use `--long-edge 1080`.

## Good practice

- Post from the exported JPEG, not from a screenshot of the RAW.
- Send "original" in WeChat when quality matters; Moments always recompresses.
- Keep the RAW files and the full-resolution camera JPEGs if you might print or re-edit. The 2048 output is a delivery format, not a master.
- Sky glow and sun highlights are already baked into the camera JPEG on some frames. The exporter does not recover them; that needs a raw developer.
