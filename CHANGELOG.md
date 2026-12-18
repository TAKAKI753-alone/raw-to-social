# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-18

### Added

- `raw-to-social` skill for exporting large RAW photos to social-media-ready sRGB JPEGs.
- DSH skill plugin (`dsh-skill-raw-to-social`) that registers the bundled skill via `ctx.skills` and installs with `dsh plugin add`; no build step, no Node runtime dependencies.
- Python CLI: TIFF/IFD extraction of the largest embedded full-resolution JPEG (Sony ARW tested; TIFF-based DNG/NEF/CR2/PEF best effort), orientation correction, sRGB output, Lanczos 2048 px long edge, light luminance-only unsharp mask, JPEG q92 4:4:4 baseline with embedded sRGB ICC, and EXIF/GPS stripping.
- Optional 4:5 and 3:4 crops with crop anchors, dry-run, collision-safe output, JSON report, contact sheet and environment check.
- Reference docs for platform crops and the technical pipeline.
- Unit tests and a real-world regression check on 16 Sony A7R V selects (byte-identical to the original manual pipeline).
- Bilingual README and marketplace submission kit.
