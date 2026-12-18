# GitHub repository metadata — description, topics, release, badges

Applies to `https://github.com/TAKAKI753-alone/raw-to-social` (replace `TAKAKI753-alone`; `node scripts/set-owner.mjs <owner>` rewrites the whole repo).

## About → Description (≤350 characters; this one is 217)

```
Export selected large RAW photos to social-ready 2048 px sRGB JPEGs (camera-embedded JPEG, no Lightroom, no upload) for WeChat, Weibo, Xiaohongshu, Instagram and X. DSH skill plugin + SKILL.md bundle; Sony ARW tested.
```

Short alternative if a shorter About is preferred (126 chars):

```
Export RAW photos to social-ready sRGB JPEGs: 2048 px, q92 4:4:4, light sharpening, no EXIF/GPS. DSH plugin + SKILL.md bundle.
```

## Topics (GitHub → Settings → Topics; lowercase; keep all of these)

```
dsh-plugin
dsh
dsh-skill
deepseek-harness
agent-skills
claude-skills
raw-photo
sony-arw
photography
image-processing
jpeg
exif
social-media
```

Why each matters:

| Topic | Why |
|---|---|
| `dsh-plugin` | **Required** entry ticket for awesome-dsh-plugin CI, 2BingLing/dsh-market daily scan, YELEBAI 2-hour scan, bradeGithub 2-hour scan, AwesomeHou live sync, dsh.so auto-index, dsh-plugin-radar, Noob-stupid 6-hour index. |
| `dsh`, `deepseek-harness` | 2BingLing scans `dsh`; improves search/classification on other directories; also recommended by bradeGithub STANDARD. |
| `dsh-skill` | 2BingLing scans it; Noob-stupid's **Skills tab** collects `agent-skills` ∪ `claude-skills` ∪ `dsh-skill`; 2BingLing/bradeGithub also look at skill markers. |
| `agent-skills`, `claude-skills` | Generic skill directories (Noob-stupid Skills tab, skills.sh-adjacent discovery); the repo ships `.claude-plugin/` + `.agents/skills/` mirrors. Only honest while those bundles contain the same skill. |
| `raw-photo`, `sony-arw`, `photography`, `image-processing`, `jpeg`, `exif`, `social-media` | Human discovery and keyword classification; not gating anything. |

Do **not** add `dsh-pack` (that is for DSH integration packs, not this bundle).

## Other repository settings

- **Social preview**: upload `assets/social-preview.png` (1280×640) under Settings → General → Social preview.
- **Website**: optional — leave blank, or `https://github.com/TAKAKI753-alone/raw-to-social#readme`. Do not point it to a marketplace before the listing exists.
- **Releases**: tag `v0.1.0` on the release commit; release notes from `CHANGELOG.md`. A GitHub Release tarball is **not required** (npm + source both install); if you attach one for other stores, use a version-free asset name such as `raw-to-social.tgz` (a `latest/download/raw-to-social.tgz` URL then never rots).
- **Default branch**: `main` (the icon URL in `market/awesome-dsh-plugin.yml` assumes `main`; the repo is public).
- **License**: MIT (`LICENSE` + `package.json` `"license": "MIT"`).
- **npm**: repository field points back to `https://github.com/TAKAKI753-alone/raw-to-social`; npm publication is optional (the package is not on npm).

## Repo-level state (verified before first push)

- [x] Owner set to `TAKAKI753-alone`; no uppercase `OWNER` placeholders remain.
- [x] `node scripts/sync-skill.mjs` ran; `.agents/skills/raw-to-social/` is committed and matches `assets/raw-to-social/` (5 files).
- [x] `screenshots.json` references existing files (`assets/screenshot-terminal.png`, `assets/social-preview.png`).
- [x] Exporter, `requirements.txt`, `references/pipeline.md` and Python tests exist: `node scripts/check.mjs` green, plugin tests 4/4, Python 74/74, 16/16 regression hashes identical, `npm pack --dry-run` OK.
- [ ] GitHub Actions CI is not shipped; local checks pass. Add a workflow later with a token that has the `workflow` scope if desired (no market requires one).
- [ ] Optional: `skills.sh.json` at repo root if you want `npx skills add` discovery to be explicit rather than relying on `.agents/skills/` (see `PUBLISHING.md` §12). Not applied by this kit.

## Badges — add only after the listing/index exists

- awesome-dsh-plugin (verified pattern from listed plugins, e.g. `Noob-stupid/dsh-plugin-gating-hub`):
  `[![Awesome DSH Plugin](https://awesome-dsh-plugin.com/badge.svg)](https://awesome-dsh-plugin.com)`
- skills.sh (from <https://www.skills.sh/docs>; page exists once the repo is indexed):
  `[![skills.sh](https://skills.sh/b/TAKAKI753-alone/raw-to-social)](https://skills.sh/TAKAKI753-alone/raw-to-social)`
- dsh.so: the submit page / artifact page provides a badge after listing; take the exact URL from the listing page rather than guessing.

Do not claim "listed on" before the listing is actually live; `awesome-dsh-plugin.com` badge URL is used by listed plugins, so wait for merge.
