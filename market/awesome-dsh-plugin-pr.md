# awesome-dsh-plugin — PR kit

Target repository: `awesome-dsh-plugin/awesome-dsh-plugin` (branch `main`).
Entry file to add: **`data/plugins/TAKAKI753-alone__raw-to-social.yml`** (exactly one new file — content is `market/awesome-dsh-plugin.yml`).
Rules source: <https://github.com/awesome-dsh-plugin/awesome-dsh-plugin/blob/main/contributing.md> (checked 2026-12-18). Re-read it before opening the PR.

Replace every `TAKAKI753-alone`, `<REPO_CREATED_AT>` and `<DATE>` before using. `node scripts/set-owner.mjs <owner>` in the raw-to-social repo rewrites the `TAKAKI753-alone` placeholders here and in all other templates.

## Commands

```bash
# 1. Fork + clone (or use the web UI: Fork, then add the file via "Add file → Create new file")
gh repo fork awesome-dsh-plugin/awesome-dsh-plugin --clone=true --remote=true
cd awesome-dsh-plugin

# 2. Branch named after the entry
git checkout -b add-TAKAKI753-alone__raw-to-social

# 3. Add exactly one file; no other path should be in the diff
cp ../raw-to-social/market/awesome-dsh-plugin.yml data/plugins/TAKAKI753-alone__raw-to-social.yml

# 4. Optional local preview using the SAME entry validation CI runs.
#    Do not commit README changes: the generated READMEs are rebuilt on main after merge.
npm ci && node scripts/generate-readme.mjs
git checkout -- README.md README.zh.md   # keep the diff to the one new yml file

# 5. Commit, push, open the PR
git add data/plugins/TAKAKI753-alone__raw-to-social.yml
git commit -m "Add TAKAKI753-alone/raw-to-social"
git push -u origin add-TAKAKI753-alone__raw-to-social
gh pr create --repo awesome-dsh-plugin/awesome-dsh-plugin \
  --base main --head TAKAKI753-alone:add-TAKAKI753-alone__raw-to-social \
  --title "Add TAKAKI753-alone/raw-to-social" \
  --body-file ../raw-to-social/market/awesome-dsh-plugin-pr.md
```

If you prefer the web UI: fork → **Add file → Create new file** → path `data/plugins/TAKAKI753-alone__raw-to-social.yml` → paste the yml → **Propose new file** → use the title/body below.

## PR title

```
Add TAKAKI753-alone/raw-to-social
```

## PR body

Markdown — fill in the angle-bracket placeholders, delete options that do not apply, keep it factual. A dated, ready-to-paste version (PR opened 2026-12-18, before the 24 h gate) is in [`awesome-dsh-plugin-pr-body.md`](awesome-dsh-plugin-pr-body.md).

```markdown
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
```

## Notes that keep the PR mergeable

- **One file only.** `git diff --name-only origin/main` must show `data/plugins/TAKAKI753-alone__raw-to-social.yml`. Do not edit generated READMEs, other entries, or the scripts.
- **Repository age ≥ 1 day** is checked by CI. If the repo is younger, the gate verdict says so and is re-checked automatically; alternatively wait until `created_at + 24 h` before opening. Nothing is held against a resubmission.
- **Description must be accurate.** If you change behavior, update the yml description in the same PR that makes the claim true.
- **`: ` in a YAML value needs quotes** — the template already quotes both descriptions.
- **No comments in the yml** — YAML comments would become data.
- **`npm:` is not a field** — the npm mapping is auto-collected only when the published package's `repository` field points back to this repo.
- **`icon`** must be a GitHub-hosted raster (png/jpg/jpeg/webp). If the repo's default branch is not `main` or the icon is removed, drop the `icon:` line or fix the URL.
- **`tarball:`** points at the version-free `raw-to-social.tgz` asset in the latest GitHub Release; keep uploading that asset name with each future release so the URL never rots.
- If a maintainer applies `held: author`, push fixes to the same branch and leave one comment describing what changed. Do not open a new PR.
- One PR may add at most 3 entries; this is 1.

## After merge (verification)

1. `data/plugins/TAKAKI753-alone__raw-to-social.yml` appears on `main`; `README.md` / `README.zh.md` regenerate automatically.
2. The entry appears in `https://awesome-dsh-plugin.com/plugins.json` (and `https://awesome-dsh-plugin.com`).
3. `dshmarket` / `dshmarket.com` pick up the catalog entry (catalog is read from the awesome registry; no separate submission).
4. `https://cdn.jsdelivr.net/npm/dsh-plugin-catalog/index.json` (the format-1 index built from the awesome registry) includes `dsh-skill-raw-to-social` — this is what DSH's experimental **Discover → index source** can search.
