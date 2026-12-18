## New entry: raw-to-social (category: `skill`)

Adds `data/plugins/TAKAKI753-alone__raw-to-social.yml`. One new file only; generated READMEs are untouched.

**What it is:** `dsh-skill-raw-to-social` — a DeepSeek Harness skill plugin that registers one bundled skill via
`ctx.skills`. The skill and its CLI export RAW photos to social-ready JPEGs by extracting the camera-rendered
full-resolution JPEG embedded in the RAW (Sony ARW tested; other TIFF-based RAW best effort), applying
orientation, optional 4:5 / 3:4 crops and Lanczos downsampling to a 2048 px long edge, then writing baseline
q92 4:4:4 JPEG with an embedded sRGB ICC and stripped EXIF/GPS. Python 3.10+ with Pillow and numpy; no
network, no uploads, originals untouched.

**Why `skill`:** the user-facing capability is the bundled skill (also shipped as a plain `SKILL.md` bundle
under `assets/raw-to-social/` and `.agents/skills/raw-to-social/`); the DSH plugin wrapper makes it
installable with `dsh plugin add`.

### Preconditions

- [x] `package.json` declares `dsh.bundle.patch` (`./cordis.patch.yml`); the patch inserts a loader entry
      whose `name` equals the npm package name `dsh-skill-raw-to-social`; `main` (`lib/index.js`) is committed.
- [ ] Repository created `2026-12-18T15:10:59Z`; this PR opened `2026-12-18`, before the 24 h age gate. The gate should clear at `2026-12-19T15:10:59Z`; the Re-check workflow re-runs aged-in PRs every 6 h.
- [x] Topic `dsh-plugin` is set (plus `dsh`, `dsh-skill`, `deepseek-harness`, `agent-skills`).
- [x] Descriptions are single-line, factual, without marketing terms, and each claim maps to code:
      embedded full-resolution JPEG extraction (`assets/raw-to-social/scripts/raw_to_social.py`), orientation
      handling, `--aspect 4:5|3:4` crops, light luminance-only USM, q92 4:4:4 + sRGB ICC output, EXIF/GPS
      stripping, Sony ARW tested, other TIFF-based RAW best effort.
- [x] `category: skill` — closest fit; happy to see it re-filed if a better category appears.
- [x] `icon` is the GitHub-hosted PNG `assets/icon-512.png` in this repository.
- [x] `screenshots.json` in this repository declares its own screenshots.
- [x] GitHub Release `v0.1.0` includes a prebuilt tarball (`raw-to-social.tgz`); the entry's `tarball:` points to
      `releases/latest/download/raw-to-social.tgz`. npm publication is optional and not done at submission time.
- [x] No `preinstall` / `install` / `postinstall` / `prepare` lifecycle scripts; `prepack` only runs the
      repository consistency check.

### Testing

- Local checks pass: repository consistency (`node scripts/check.mjs`), plugin tests 4/4, exporter tests 74/74, and a 16-image regression whose outputs are byte-identical to the reference set. No GitHub Actions workflow is shipped in this repo.
- Clean-profile tarball install verified: `dsh plugin --profile rawtest add https://github.com/TAKAKI753-alone/raw-to-social/releases/download/v0.1.0/dsh-skill-raw-to-social-0.1.0.tgz` → profile records `dsh-skill-raw-to-social@0.1.0` and `--dump-config` mounts `skill-raw-to-social`. The skill registers as `raw-to-social`; `/raw-to-social` is available where slash skills are supported.
- Real-world regression: 16 Sony A7R V selects exported byte-identically to the reference pipeline; outputs
  re-opened and validated for dimensions, ICC, 4:4:4, baseline JPEG and absence of EXIF.
