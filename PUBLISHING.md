# Publishing raw-to-social

Where and how to list `raw-to-social` — the DSH skill plugin `dsh-skill-raw-to-social` with its bundled `raw-to-social` skill — in the DeepSeek Harness ecosystem, and the exact steps, constraints and verification for each route.

**Prepared:** 2026-12-18 (all mechanisms below were fetched/read on that date). **Status on 2026-12-18:** the repo is live at <https://github.com/TAKAKI753-alone/raw-to-social>; Release `v0.1.0` includes a prebuilt tarball; `2BingLing/dsh-market` issue <https://github.com/2BingLing/dsh-market/issues/551> is open; the `awesome-dsh-plugin` PR is <https://github.com/awesome-dsh-plugin/awesome-dsh-plugin/pull/24438> (opened before the 24 h gate; its Re-check workflow re-runs aged-in PRs). The topic-driven markets pick the repo up from `dsh-plugin`; npm is not published (the release tarball is the no-npm install path).
**Copy-paste assets:** [`market/`](market/) — entry YAML, PR/issue bodies, npm runbook, repo metadata, one-page checklist.
**Owner:** `TAKAKI753-alone`; uppercase placeholders have been replaced by `node scripts/set-owner.mjs`.

Ecosystem rules change quickly and most channels are third-party community projects. Re-read each market's own docs right before submitting; §15 lists what is uncertain or was not independently verified.

---

## 0. TL;DR — what to do, in order

| When | Action | Asset |
|---|---|---|
| **T-0** (repo fix) — **done** | Owner set, `.agents` mirror synced, tests green, topics + About description set, Release `v0.1.0` and tarball published. GitHub's social-preview setting is manual (upload `assets/social-preview.png` in Settings if desired). | [market/repo-metadata.md](market/repo-metadata.md), [market/checklist.md](market/checklist.md) |
| **T-0** (npm) — optional | Not published. `dsh-skill-raw-to-social@0.1.0` is ready; the GitHub Release tarball is the no-npm install path. | [market/npm-publish.md](market/npm-publish.md) |
| **T+24 h** (keystone) — **PR open T-0** | PR <https://github.com/awesome-dsh-plugin/awesome-dsh-plugin/pull/24438> adds one file `data/plugins/TAKAKI753-alone__raw-to-social.yml`. This single PR feeds `awesome-dsh-plugin.com`, the `dshmarket` plugin (`dsh-market/dsh-market`), `dshmarket.com`, the native DSH Discover index (`dsh-plugin-catalog`) and aggregators such as `dshget.com`. Opened before the 24 h gate; re-check workflow handles aging in. | [market/awesome-dsh-plugin.yml](market/awesome-dsh-plugin.yml), [market/awesome-dsh-plugin-pr.md](market/awesome-dsh-plugin-pr.md) |
| **T+24 h** — **done T-0** | `2BingLing/dsh-market` issue #551 opened; `dsh.so` auto-indexes from the `dsh-plugin` topic, explicit submit optional. | [market/2bingling-dsh-market-issue.md](market/2bingling-dsh-market-issue.md), [market/dsh-so-submission.md](market/dsh-so-submission.md) |
| **Automatic** | YELEBAI/dsh-plugin-marketplace (every 2 h), bradeGithub/DSH-Plugins-Marketplace (every 2 h), Noob-stupid/dsh-plugin-gating-hub (every 6 h, capped), AwesomeHou/dsh-plugin-marketplace (live topic sync), dsh-find-plugin (live topic search), dsh-plugin-radar (auto + optional PR) — all keyed off the **`dsh-plugin` topic**, no submission. | §6–§12 |
| **Any time** | `npx skills add TAKAKI753-alone/raw-to-social --skill raw-to-social -a universal` for cross-agent distribution; skills.sh indexes by usage (no submit form found). | §13 |
| **Optional** | Add the second curated list **fendouai/awesome-deepseek-harness** (issue or PR); optionally register on dsh-plugin-radar `PLUGINS.md`. | [market/awesome-deepseek-harness.md](market/awesome-deepseek-harness.md) |

**The single most important fact:** in this ecosystem the *curated* list (`awesome-dsh-plugin`) and the *topic* (`dsh-plugin`) are the two roots. The topic is what auto-discovery markets scan; the awesome PR is what the biggest install markets consume. Do both.

---

## 1. What the repo already satisfies (and what is still missing)

Audited against the actual working tree on 2026-12-18 (another teammate was still filling in exporter/tests at the time, so re-check before submitting):

| Requirement | State | Notes |
|---|---|---|
| `package.json` declares `dsh.bundle.patch` → `./cordis.patch.yml` | ✅ | Required by awesome-dsh-plugin; also used by YELEBAI, bradeGithub, AwesomeHou, dsh.so. |
| `cordis.patch.yml` inserts a loader entry whose `name` equals the npm package name | ✅ | `name: 'dsh-skill-raw-to-social'`; the same name is in `package.json`; `lib/index.js` is committed. |
| `main` entry exists in repo (`lib/index.js`) | ✅ | Prebuilt artifact → no build approval needed. |
| No `preinstall` / `install` / `postinstall` / `prepare` scripts | ✅ | Only `test`, `sync`, `check`, `prepack`. `prepack` runs `check.mjs` on publish only. Keeps YELEBAI's GitHub install on the one-click path. |
| `dsh.marketplace` declaration | ✅ | `profiles: ["web", "desktop"]`, `requiresBuildApproval: false`, `requiresRestart: true`, `manualSteps: false` — matches the YELEBAI example, and the `desktop` profile makes the listing visible in the DSH Desktop market. |
| `icon` for awesome-dsh-plugin | ✅ (optional field) | `assets/icon-512.png` (512×512 PNG) exists → GitHub-hosted raster URL usable in the entry. |
| `screenshots.json` in repo | ✅ | References `assets/screenshot-terminal.png` (added during the audit) + `assets/social-preview.png`; both exist. `npm run check` validates them. |
| `assets/raw-to-social/SKILL.md` + `.claude-plugin/` manifests | ✅ | Skill bundle with `name: raw-to-social`; `.claude-plugin/` is metadata for the `npx skills` CLI, not a Claude Code plugin-marketplace install. |
| `.agents/skills/raw-to-social/` mirror | ✅ | 5 files mirrored; `check.mjs` green. |
| Exporter (`assets/raw-to-social/scripts/raw_to_social.py`), `requirements.txt`, `references/pipeline.md`, Python tests | ✅ | 59.5 KB CLI, requirements, 30 KB pipeline reference, 74 tests; 74/74 pass and 16/16 regression outputs SHA-256-identical. |
| Owner identity | ✅ | Set to `TAKAKI753-alone`; no uppercase `OWNER` placeholders remain outside this runbook's explanation. |
| GitHub repo, topics, description, age | ✅ live; ⏳ age gate | Public repo `TAKAKI753-alone/raw-to-social`, default branch `main`, topics set (incl. `dsh-plugin`), About set; created `2026-12-18T15:10:59Z`. PR #24438 is open; the gate clears at `2026-12-19T15:10:59Z` and the Re-check workflow re-runs aged-in PRs every 6 h. |
| npm package | ⏳ optional | Not required for listing; a GitHub Release tarball can supply the same install path. `dsh-skill-raw-to-social` was free on the registry on 2026-12-18 (404). |
| CI | — | No workflow is shipped in the repo: local checks pass (`node scripts/check.mjs`, `node tests/plugin.test.mjs`, 74 Python tests) and a GitHub Actions workflow can be added later with a token that has the `workflow` scope. No market requires one. |

**Repo name:** `raw-to-social` (slug-safe: matches `^[a-z0-9]+(-[a-z0-9]+)*$`).
**Package name:** `dsh-skill-raw-to-social`; loader entry name matches; npm `repository` field points at the repo.
**Description used in listings** (see [market/awesome-dsh-plugin.yml](market/awesome-dsh-plugin.yml)): every claim maps to code — embedded full-resolution JPEG extraction (`raw_to_social.py`), orientation 90° CCW / EXIF orientation handling, `--aspect 4:5|3:4` crops, Lanczos 2048 px long edge, light luminance-only USM, baseline q92 4:4:4 JPEG + embedded sRGB ICC, EXIF/GPS stripped, Sony ARW tested / other TIFF-based RAW best effort.

---

## 2. Channel map (verified 2026-12-18)

| # | Channel | What it is | How you get in | Needed from us | Our action |
|---|---|---|---|---|---|
| 1 | **awesome-dsh-plugin** `awesome-dsh-plugin/awesome-dsh-plugin` — [repo](https://github.com/awesome-dsh-plugin/awesome-dsh-plugin) · [site](https://awesome-dsh-plugin.com) | Curated list + catalog. Data source is one YAML per plugin under `data/plugins/`; generated READMEs; site + JSON catalog + indexes derive from it. | **Manual PR** adding one file `data/plugins/TAKAKI753-alone__raw-to-social.yml`; CI gate + maintainer review. | `dsh.bundle`, real code, repo ≥ 1 day old, topic `dsh-plugin`, accurate factual description, valid category, exact filename/url/name, icon/tarball rules. | **Mandatory. PR at T+24 h.** |
| 2 | **dshmarket** — npm `dshmarket`; repo `dsh-market/dsh-market`; site [dshmarket.com](https://dshmarket.com) | In-DSH plugin market app (12,000+ plugins) that installs only from the curated registry. | **No separate submission.** Its README: "This repo is the market app, not the catalog … to get listed, open a PR at awesome-dsh-plugin." | Awesome-dsh-plugin entry; npm package mapping only if `repository` points back. | None beyond §4. Verify after merge. |
| 3 | **2BingLing/dsh-market** — site [dsh.market](https://dsh.market) | Separate market (30k+ plugins): web + DSH sidebar plugin; auto-scan + issue submissions; scoring, Chinese search. **Not the same project as #2.** | Daily 06:00 scan of topics `dsh-plugin` / `dsh` / `deepseek-harness-plugin` / `dsh-bundle` / `dsh-skill`, awesome lists, `dsh-external` org, and `[提交插件]` issues. Feature detection: root `SKILL.md`, `skills/*/SKILL.md`, or cordis markers (`cordis.patch.yml` / `dsh.profile` / cordis dep). | Topic `dsh-plugin` + a DSH marker (root `cordis.patch.yml` ✅). Issue optional. | **Issue at T+24 h** (template in `market/`). |
| 4 | **YELEBAI/dsh-plugin-marketplace** — site [dsh-plugin.market](https://dsh-plugin.market) | Verified registry + market with strict static validation and one-click/guided installs. | Auto-scan of `topic:dsh-plugin archived:false` every 2 h at minute 17; no application. | Valid `package.json` (lowercase npm name, semver), `dsh.bundle.patch` safe relative path, patch inserts loader entry whose `name` == npm package name, `main`/entries present, README with `dsh plugin --profile … add github:…`, no lifecycle scripts for one-click, optional `dsh.marketplace`. | **None** — wait and verify. |
| 5 | **bradeGithub/DSH-Plugins-Marketplace** — [repo](https://github.com/bradeGithub/DSH-Plugins-Marketplace) | DSH plugin market (9500+ plugins, 20000+ skills) with static index and one-click install; 210★, pushed today. | Auto-scan of `topic:dsh-plugin` every 2 h; no application. | Topic `dsh-plugin`; root `package.json` with DSH capability → cordis-plugin; README `dsh plugin` command target (npm name or owner/repo); version bump per release. | **None** — verify. Optional disclosure badges. |
| 6 | **dsh.so** — [site](https://www.dsh.so) | Community registry (37,639 listed artifacts) with security scan + install verification ladder; "Declared" until independently tested. | **Explicit submit** at <https://www.dsh.so/submit/> (paste repo URL or npm package, run checks, submit) **and/or** auto-index via topic `dsh-plugin`/`dsh-pack`. | `dsh` field in package.json; README install; SPDX license; slug-safe repo name; scannable source; no blocking security findings; `repository` field linking repo. | **Submit at T+24 h** (or right after npm publish). |
| 7 | **Noob-stupid/dsh-plugin-gating-hub** — renamed from `dsh-plugin-hub`; [repo](https://github.com/Noob-stupid/dsh-plugin-gating-hub) | Plugin Console with built-in multi-source market + static index (500+ plugins / 300 skills by stars), refreshed every 6 h. 139★, pushed today. | Auto-collects `dsh-plugin` / `agent-skills` / `claude-skills` / `dsh-skill` topics; "authors just add the topic — no application needed". | The topics; caps apply (see §9). | **None** — add `dsh-skill` (+ `agent-skills`, `claude-skills`) and verify. |
| 8 | **AwesomeHou/dsh-plugin-marketplace** — [repo](https://github.com/AwesomeHou/dsh-plugin-marketplace) | DSH plugin that live-syncs `topic:dsh-plugin` into a settings-tab market with one-click install + agent tools. 35★; **last push 2026-09-12** (not archived). | Live GitHub topic sync at runtime; no submission. | Topic; root `package.json` declares `dsh.bundle`/`dsh.client`; prefers npm (`name@latest`). | **None** — low-maintenance, still functional; verify. |
| 9 | **awesome-dsh-plugin/dsh-find-plugin** — [repo](https://github.com/awesome-dsh-plugin/dsh-find-plugin) | In-agent plugin search (live GitHub `dsh-plugin` topic, star-ranked). 247★. | Not a listing — it queries GitHub by topic at runtime. | Topic `dsh-plugin`. | None; confirm discoverability. |
| 10 | **AdamPlatin123/dsh-plugin-radar** — [site](https://adamplatin123.github.io/dsh-plugin-radar/) | Ecosystem radar/catalog: 35k records, runtime validation, 15-min snapshots; data consumed by downstream tools. 1510★, active today. | Auto-discovery + **community registration**: add `dsh-plugin` topic, or PR to `PLUGINS.md`. | Topic; optional PR to `PLUGINS.md` (entry marked untested). | Optional PR. |
| 11 | **fendouai/awesome-deepseek-harness** — [repo](https://github.com/fendouai/awesome-deepseek-harness) · [site](https://deepseekserver.com) | Curated ecosystem directory (plugins/skills/workflows/agents/…), 68★, generated README + MkDocs, data in `data/*.json`. | **PR** editing `data/plugins.json` (+ regenerate README/docs with its Python scripts) or the **Submit a Project** issue form. | Schema-valid entry; one entry per repo; license; status; stars. | Optional second curated list at T+24 h. |
| 12 | Aggregators/derived: **dshget.com** (reads awesome-dsh-plugin, hrhgit catalog, OMDSH Hub, GitHub topic), **awesome-dsh-plugin.com**, **dshmarket.com**, **native DSH Discover index** (`dsh-plugin-catalog` npm), **dshbase** | Directories/indexes fed by the awesome list and/or the topic. | No direct submission needed; appear after awesome merge / topic scan. | — | Verify only. |

**Not submission targets (avoid wasted effort):**

- `zx19491001/dsh-plugin-hub` — a sidebar GitHub downloader with built-in seed cards + manual "add repo"; its README says it does **not** do site-wide plugin search. 0★, last push 2026-10-26. Not an auto-discovery market.
- `wingsky-1/dsh-plugin-hub` — a collection of plugins (aggregate package), not a marketplace; also excluded from the awesome list's "no meta-packages" rule.
- `Pthahnix/awesome-deepseek-harness` — a **fork** of `fendouai/awesome-deepseek-harness` (0★, last push 2026-10-21). Submit to the upstream `fendouai` repo.
- `hrhgit/deepseek-harness-plugin-manager`, `omdsh-dev/dsh-hub-workshop` — catalog sources seen inside DSH Get; not independently verified as submission channels.

### Name collisions that matter

- **`dshmarket` ≠ `2BingLing/dsh-market`.** `dshmarket` (npm, one word) is the plugin from **`dsh-market/dsh-market`** (homepage `dshmarket.com`), which reads the awesome-dsh-plugin catalog. **`2BingLing/dsh-market`** is the separate `dsh.market` project that auto-scans topics. They are unrelated; don't send an entry PR to `dsh-market/dsh-market` and don't expect a 2BingLing issue to affect `dshmarket`.
- **"dsh-plugin-hub"** refers to at least three different repos: `Noob-stupid/dsh-plugin-gating-hub` (renamed from `dsh-plugin-hub`; the market described in §9), `zx19491001/dsh-plugin-hub` (downloader), `wingsky-1/dsh-plugin-hub` (bundle). Only the first one auto-indexes topics.

---

## 3. How distribution flows (why the two roots cover most of the ecosystem)

```text
awesome-dsh-plugin PR  ──►  data/plugins/*.yml  ──►  awesome-dsh-plugin.com
                                                   ├─►  awesome-dsh-plugin.com/plugins.json  ──►  dshmarket (dsh-market/dsh-market) / dshmarket.com
                                                   ├─►  npm dsh-plugin-catalog/index.json (format-1 index) ──►  DSH native Discover (experimental "Custom plugin indexes")
                                                   └─►  dshget.com and similar aggregators

GitHub topic dsh-plugin ──► 2BingLing/dsh-market (daily 06:00)  +  its submit issue
                         ├─► YELEBAI/dsh-plugin-marketplace (2 h; strict registry)
                         ├─► bradeGithub/DSH-Plugins-Marketplace (2 h)
                         ├─► Noob-stupid/dsh-plugin-gating-hub (6 h; capped by stars)
                         ├─► AwesomeHou/dsh-plugin-marketplace (live runtime sync)
                         ├─► dsh.so (auto-index; explicit submit also available)
                         ├─► dsh-plugin-radar (+ optional PLUGINS.md PR)
                         ├─► dsh-find-plugin (live in-agent search)
                         └─► dsh-skill / agent-skills / claude-skills topics → skills tabs/indexes (Noob-stupid Skills tab, generic skill directories)

npm dsh-skill-raw-to-social ──► dsh plugin --profile web add dsh-skill-raw-to-social
                             ├─► awesome-dsh-plugin npm mapping/downloads (repository backlink required)
                             ├─► YELEBAI one-click (exact npm version)
                             ├─► bradeGithub update detection; AwesomeHou prefers npm
                             └─► dsh.so npm-channel checks
```

**Official DSH has no default market.** The official guide ("Plugin indexes", <https://deepseek-harness.github.io/deepseek-harness/en/guide/plugin-market>) says: *"DSH ships no index source."* A plugin index is a format-1 JSON file at any https URL; users enable the experimental **Custom plugin indexes** bundle and add a source under **Plugins → Discover → Add index source**. Marketplaces are third-party plugins (or web directories) built on top of that. The awesome-dsh-plugin catalog is published as such an index via the npm package `dsh-plugin-catalog` (`https://cdn.jsdelivr.net/npm/dsh-plugin-catalog/index.json`, also `awesome-dsh-plugin.com/index.json` and `dshmarket.com/index.json`) — so being in the awesome list also feeds native Discover. No self-hosted index is needed for this project.

---

## 4. awesome-dsh-plugin — the keystone PR

**Repo:** <https://github.com/awesome-dsh-plugin/awesome-dsh-plugin> (branch `main`; double-check that `contributing.md` has not changed since 2026-12-18).

### 4.1 Hard rules (from `contributing.md`, fetched 2026-12-18)

- **One file is the whole submission:** add `data/plugins/<owner>__<repo>.yml` — here `data/plugins/TAKAKI753-alone__raw-to-social.yml` (use the exact GitHub login casing; e.g. `Lphehe__dsh-composer-assist.yml`). Do **not** edit `README.md` / `README.zh.md`; they are generated and rebuilt on `main` after merge.
- **One PR adds at most 3 entries** (this is 1).
- **`dsh.bundle` manifest in `package.json`** — declaring only `dsh.client` fails CI. Our repo: `dsh.bundle.patch = "./cordis.patch.yml"`, patch inserts loader entry named `dsh-skill-raw-to-social`, `main` committed. ✅
- **Real, working code** (not a placeholder/README-only repo). ✅
- **Repo at least 1 day old** (CI checks `created_at`). ⏳ wait until `created_at + 24 h`.
- **Topic `dsh-plugin`** on the repo. ⏳ to set.
- **Fields:** `url` (`https://github.com/TAKAKI753-alone/raw-to-social`), `name` (`TAKAKI753-alone/raw-to-social`), `category` (one of `agi ui usage theme model identity session memory tools wsl browser vision voice docs skill workflow git notify dev security remote market fun`), `description.en` (single line, ends with a period), `description.zh` (optional — include it, ours is ready). `description.en` must be factual and accurate; no marketing superlatives; every number/API named must exist.
- **YAML:** a description containing `: ` (colon + space) must be quoted; the template quotes both descriptions (also safe with `4:5`). **No YAML comments in the yml** — the community execution manual warns that YAML comments become data; the template has none.
- **`name`** must be `owner/repo` for new submissions (it is the link text); CI only rejects a name pointing at a different repo.
- **Optional `icon`:** GitHub-hosted raster (png/jpg/jpeg/webp), ~96 px display, square best; SVG/third-party hosts rejected. Our template uses `https://raw.githubusercontent.com/TAKAKI753-alone/raw-to-social/main/assets/icon-512.png` — keep it only if the default branch is `main` and the file is committed; otherwise drop the line.
- **Optional `tarball`:** only for repos that cannot install from source; not needed here (npm + source both install).
- **No `npm:` field:** hand-written `npm:` is rejected. The npm mapping is auto-collected only when the published package's `repository` field points back to this repo. ✅ `repository` points back; npm is not published (optional).
- **Screenshots:** declare them in this repo's `screenshots.json` (1–8 relative paths, or GitHub-hosted https URLs). Ours exists; fix the missing `assets/screenshot-terminal.png`.
- **Official `@deepseek-ai/*` packages** belong in `peerDependencies` with an explicit prerelease branch; our plugin has **no** runtime/peer dependencies, so this does not apply. (The plugin's `BUNDLED_SKILL_RANK = 600` comment explains the intentional hard-coding to avoid a peer dependency.)
- **Not a meta-package:** this repo does something itself (registers a bundled skill via `ctx.skills`), so it is a plugin, not an aggregator. ✅

### 4.2 Category and description rationale

- **`category: skill`** — the user-facing capability is the bundled skill/CLI (also shipped as a plain `SKILL.md` bundle); the DSH wrapper makes it installable. The taxonomy has a `skill` value; category near-misses are fixed by maintainers rather than bounced.
- **`description.en`** (see [market/awesome-dsh-plugin.yml](market/awesome-dsh-plugin.yml)): claims = (1) DSH skill plugin → `package.json` + `lib/index.js`; (2) exports RAW photos, Sony ARW tested → `raw_to_social.py` + tests/README; (3) 2048 px sRGB JPEGs from the embedded full-resolution JPEG → extraction + defaults; (4) orientation correction → IFD/EXIF orientation; (5) optional 4:5 / 3:4 crops → `--aspect`; (6) light sharpening → luminance-only USM; (7) stripped EXIF/GPS → output validation. If any of this changes, update the yml in the same PR that changes the code.
- **Icon:** `assets/icon-512.png` is a 512×512 RGBA PNG (GitHub-hosted raster, allowed).

### 4.3 Steps

Full command/PR-body kit: [market/awesome-dsh-plugin-pr.md](market/awesome-dsh-plugin-pr.md). Summary:

1. Fork `awesome-dsh-plugin/awesome-dsh-plugin`; branch `add-TAKAKI753-alone__raw-to-social`.
2. Copy [market/awesome-dsh-plugin.yml](market/awesome-dsh-plugin.yml) (with `TAKAKI753-alone` filled) to `data/plugins/TAKAKI753-alone__raw-to-social.yml`. **Only that file in the diff.**
3. Optional local validation: `npm ci && node scripts/generate-readme.mjs` (same entry validation as CI); do not commit README changes.
4. Commit, push, open PR titled `Add TAKAKI753-alone/raw-to-social` using the body template; fill `<REPO_CREATED_AT>`, `<DATE>`, `<VERSION>`.
5. CI order: entry count → `dsh.bundle` → repo age → awesome-lint/site build. If a maintainer applies `held: author`, push fixes to the same branch and leave one comment; do not open a new PR.
6. After merge: generated READMEs rebuild automatically; entry shows on the site; site rebuilds automatically — nothing else to touch.

### 4.4 Verification after merge

- `https://awesome-dsh-plugin.com/plugins.json` contains `TAKAKI753-alone/raw-to-social` (and the site page lists it under Skill).
- `dshmarket` (`dsh-market/dsh-market`) shows it (catalog from the awesome registry; typically within a day; the market README says "usually within a day").
- Native Discover: `https://cdn.jsdelivr.net/npm/dsh-plugin-catalog/index.json` (npm package built from the awesome repo; e.g. 2026-12-18 version carried 16,186 entries) lists `dsh-skill-raw-to-social` — add it as an index source in a test profile to confirm.
- Optional badge in README after merge: `[![Awesome DSH Plugin](https://awesome-dsh-plugin.com/badge.svg)](https://awesome-dsh-plugin.com)`.

---

## 5. 2BingLing/dsh-market (dsh.market)

**Separate project from `dshmarket`.** Repo <https://github.com/2BingLing/dsh-market>, site <https://dsh.market>.

- **Auto scan:** daily at 06:00 (schedule as stated in its README; timezone not stated — likely China Standard Time). Sources: topics `dsh-plugin` / `dsh` / `deepseek-harness-plugin` / `dsh-bundle` / `dsh-skill` (multi-way star/updated/created union), two awesome lists, the `dsh-external` org, and `[提交插件]` issues.
- **Detection** (all conditions must pass): not a fork/archived/official; root `SKILL.md` **or** `skills/` dir containing `SKILL.md` **or** cordis markers (`dsh.profile`, `cordis.patch.yml`, …) **or** `package.json` depending on cordis. **Our repo has root `cordis.patch.yml` and `package.json` `dsh.bundle` → qualifies as a cordis plugin** even though the skill itself lives under `assets/raw-to-social/` (if the wrapper ever stops shipping a root cordis marker, add a root `SKILL.md` or `skills/raw-to-social/SKILL.md`; the current `assets/` path alone would not satisfy the "skill-type" branch).
- **Submission:** optional issue using the template — kit: [market/2bingling-dsh-market-issue.md](market/2bingling-dsh-market-issue.md) (title `[提交插件] raw-to-social`, label `submission`; link <https://github.com/2BingLing/dsh-market/issues/new?template=submit_plugin.md>). The issue asks: repo URL, plugin type (skill / cordis-plugin), one-line intro, optional author self-intro, whether the topic is set, plus optional notes.
- **After submitting:** next 06:00 run extracts the repo → feature detection. Pass → auto-reply with listing confirmation + badge instructions, issue auto-closed; data appears after that run. Fail → issue stays open; comment/reopen to ask. The market also has a `[数据修正]` issue template for author self-description/intro/install command/Chinese tags.
- **Verification:** search `raw-to-social` on <https://dsh.market/>; detail page data comes from `data/plugins.json` in the repo.
- **Uncertainty:** 06:00 timezone; detection details can change; the skill is bundled inside a cordis-marked repo, so the listing is a plugin listing rather than a skill listing.

---

## 6. YELEBAI/dsh-plugin-marketplace (dsh-plugin.market) — automatic

Repo <https://github.com/YELEBAI/dsh-plugin-marketplace>; registry `https://raw.githubusercontent.com/YELEBAI/dsh-plugin-marketplace/main/registry/plugins.json`; site <https://dsh-plugin.market>. Scan: every 2 h at minute 17 (`topic:dsh-plugin archived:false`), manual trigger available. **No submission form.**

**Registry validation (what the scanner checks):**

- `package.json` valid JSON, valid lowercase npm package name, semver version. ✅ `dsh-skill-raw-to-social`, `0.1.0`.
- `dsh.bundle.patch` points to a safe relative path. ✅ `./cordis.patch.yml`.
- If `dsh.client` is declared: platform `web` + `./client` export. N/A (host-only plugin).
- Bundle patch is a valid YAML operation array and **inserts at least one loader entry whose `name` equals the npm package name**. ✅ `name: 'dsh-skill-raw-to-social'` — `scripts/check.mjs` enforces this locally too.
- All public fields and the exact commit are schema-validated; the default-branch commit SHA is pinned.
- README must contain a `dsh plugin --profile … add github:…` command. ✅ `dsh plugin --profile web add github:TAKAKI753-alone/raw-to-social`.
- **Lifecycle scripts:** `preinstall` / `install` / `postinstall` / `prepare` on the GitHub source force "guided" (build-approval) installation. Our repo has none (only `prepack`, which does not run on dependency install). So the GitHub source is eligible for automatic one-click; publishing npm gives the cleanest exact-version path.
- npm exact versions: same package name/version, registry URL + SHA-512 integrity, package identity, bundle patch, all runtime entries; npm tarball with runtime artifacts and no lifecycle scripts → one-click.
- Optional `dsh.marketplace` declaration — ours is already the documented shape: `{"profiles":["web","desktop"],"requiresBuildApproval":false,"requiresRestart":true,"manualSteps":false}`. The `desktop` entry makes the listing visible in the DSH Desktop market (desktop lists only entries whose Profile list includes `desktop`).
- Optional `dsh-plugin.json` for dsh-std precheck (not present; not required).

**After the topic is set:** wait ≤ ~2 h; check `dsh-plugin.market/plugin/TAKAKI753-alone/raw-to-social` (the site path format is `.../plugin/<owner>/<repo>`), `registry/plugins.json`, and — if absent — `registry/rejected.json` for the reason. Fix the repo and wait for the next scan (no re-application; the exact commit is re-resolved each scan).

---

## 7. bradeGithub/DSH-Plugins-Marketplace — automatic

Repo <https://github.com/bradeGithub/DSH-Plugins-Marketplace> (210★, pushed today at time of checking; 9500+ plugins / 20000+ skills). Scan: `topic:dsh-plugin` every 2 h, CI-generated static index, no application/issue needed. Its `STANDARD.md` documents recognition/install rules.

- **Type detection order** (root features, first match wins): `preset.yml`+`agent.cordis.yml` → **root `package.json` declaring DSH capability (`dsh` field / `@deepseek-ai/*` dependency) → cordis-plugin** → root `install.ps1` → root `install.sh` → subdir presets → root `package.json` + root `SKILL.md` → root `SKILL.md` → subdir plugin list → subdir skill list → instructions. **Ours hits step 2 → cordis-plugin.** The skill is delivered by the plugin; do not add a root `SKILL.md` expecting a separate skill install — the plugin branch would still win.
- **Install:** README `dsh plugin add <target>` commands are preferred if the target is an npm package name or `owner/repo` (no shell metachars). Our README includes `dsh plugin --profile web add dsh-skill-raw-to-social` → a matching npm target exists once published. Otherwise the market clones, installs deps (`--omit=dev --ignore-scripts`), copies into the profile's `node_modules`, and registers the patch.
- **Requirements/anti-patterns that apply to us:** host interface packages (`@deepseek-ai/*`) must be peer deps — we have none; `main` must exist (`lib/index.js` ✅); bump `version` with every release or update detection breaks; keep `install.ps1`/`install.sh` out of the repo root (none); don't self-register the patch at runtime (the plugin doesn't); package name collision would hide lower-star repos (`dsh-skill-raw-to-social` is unique).
- **Optional badges:** disclosure contract (`SKILL.md` frontmatter or `package.json` `disclosure` — cloud false, network [], offline mode true fits this skill; see its `STANDARD.md` §9 and the `wwumit/skills-catalog` data layer) and third-party verification (`dsh-plugin-verify`) for the "✓ 已验证" badge. Not required for listing.
- **Verify:** search the market index for `TAKAKI753-alone/raw-to-social`; expect `cordis-plugin`.

---

## 8. dsh.so — explicit submission + auto-index

Kit: [market/dsh-so-submission.md](market/dsh-so-submission.md). Short form: at <https://www.dsh.so/submit/> paste `https://github.com/TAKAKI753-alone/raw-to-social`, run checks, choose **dsh plugin (installable via `dsh plugin add`)**, submit. Acceptance criteria: DSH compatibility signal (`dsh` field ✅), README install ✅, SPDX license (`MIT` ✅), slug-safe repo name (`raw-to-social` ✅), scannable source (JS + Python ✅), security scan passes (no secrets/exfiltration/destructive code). Listing carries **Declared** compatibility only. Adding `dsh-plugin` also lets the registry auto-index the repo. Run `set-owner` before submitting (the repo link is read from `repository`).

---

## 9. Noob-stupid/dsh-plugin-gating-hub (formerly `dsh-plugin-hub`) — automatic, capped

Repo <https://github.com/Noob-stupid/dsh-plugin-gating-hub> (139★, pushed 2026-12-18), renamed from `dsh-plugin-hub`; old URLs redirect. It is a plugin console with a built-in multi-source market; its index CI runs every 6 h.

- **Plugins:** any repo with topic `dsh-plugin` is auto-collected (500+ by stars). No application needed.
- **Skills tab:** collects `agent-skills` ∪ `claude-skills` ∪ `dsh-skill` topics (up to 300 by stars); skills install into `~/.dsh/skills/<name>/` (needs the `dsh-skill-filesystem` plugin enabled in the profile). **Add `dsh-skill` (and `agent-skills`/`claude-skills` while the `.claude-plugin` + `.agents/skills` bundles are honest) to be eligible.**
- **Cap:** the static index is capped at 500 plugins / 300 skills per build, ranked by stars; the README says authors either gain stars or wait for the 6 h CI cycle. A brand-new 0★ repo may therefore not appear immediately — check after a few cycles. It is not a rejection; nothing to resubmit.
- **Uncertainty:** whether the Skills tab indexes a skill nested at `assets/raw-to-social/SKILL.md`, and whether it treats a repo that is both a plugin and a skill bundle as one or both. Check the index after the topic is live.
- **Verify:** its plugin index (`marketplace/index.json` via jsDelivr) / the Skills tab; the README states the source is the topics.

---

## 10. AwesomeHou/dsh-plugin-marketplace — automatic, low-maintenance

Repo <https://github.com/AwesomeHou/dsh-plugin-marketplace> (35★, **last push 2026-09-12**, not archived). It is itself a DSH plugin: a settings-tab market that **live-syncs `topic:dsh-plugin` through the GitHub Search API** (with agent tools `market_search` / `market_install`). No submission channel — the topic is the entry. It prefers npm (`name@latest`) for installs, falls back to GitHub, and requires a root-level plugin (`dsh.bundle`/`dsh.client` in `package.json`) for the standard install path — ours qualifies. Because sync is live at runtime, new topic repos appear without a repo update; the caveat is that the project has not been pushed since September 2026, so treat it as a bonus channel rather than a primary one. Verify by searching `TAKAKI753-alone/raw-to-social` in its market tab.

---

## 11. awesome-deepseek-harness (fendouai) — second curated list

Kit (entry JSON, PR commands, issue-form table): [market/awesome-deepseek-harness.md](market/awesome-deepseek-harness.md).
Repo <https://github.com/fendouai/awesome-deepseek-harness> (68★, pushed 2026-12-04; active). Submit to **fendouai**, not to the `Pthahnix` fork.

- **PR path:** edit `data/plugins.json` (entry: `id raw-to-social`, `name raw-to-social`, `type plugin`, `category automation`, `capabilities ["workflow","automation","files"]`, `status experimental`, `verified false`, `stars 0`, `license MIT`, `install "dsh plugin --profile web add dsh-skill-raw-to-social"`), then run `python3 scripts/validate.py && python3 scripts/generate-readme.py && python3 scripts/generate-docs.py` and commit the data change plus the regenerated README.md / README.zh-CN.md / docs/ (required by CONTRIBUTING; the README is ~9.8 MB).
- **Issue path (lighter):** the **Submit a Project** form (`.github/ISSUE_TEMPLATE/submit-project.yml`), title `[Submit] raw-to-social`, label `submission`; fields as in the kit. `capabilities` options in the form omit `files`; select `workflow`, `automation`.
- One entry per repository. If maintainers prefer it under Skills, the same schema applies in `data/skills.json` with `type: skill`.
- Verify: entry in `data/plugins.json`; generated README/site (`deepseekserver.com`).

---

## 12. dsh-find-plugin & dsh-plugin-radar

- **dsh-find-plugin** (<https://github.com/awesome-dsh-plugin/dsh-find-plugin>, 247★, not archived): an in-agent tool that searches GitHub `dsh-plugin` live, star-ranked. Not a listing; the `dsh-plugin` topic is the only requirement. No action; optionally confirm by querying it for "raw-to-social" after the topic is set.
- **dsh-plugin-radar** (<https://github.com/AdamPlatin123/dsh-plugin-radar>, 1510★, pushed today): continuous discovery + runtime validation snapshots (35,147 records / 21,060 usable at the time of its README snapshot), consumed by downstream markets. Auto-discovers the `dsh-plugin` topic; optional stronger registration via a PR to `PLUGINS.md` (entries not covered by tests enter as "untested"). Verification: `data/plugins-all.json` / `PLUGINS-ALL.md`.

---

## 13. npm publish and `npx skills add`

### npm

Runbook: [market/npm-publish.md](market/npm-publish.md). Essentials: fix `TAKAKI753-alone`; `node scripts/sync-skill.mjs`; `npm test` + `npm run check`; `npm publish --access public`; then judge by the registry artifact — `dist-tags.latest == 0.1.0`, `dist.tarball` downloads, `repository.url` points back to the repo, and not a `0.0.0-stage` placeholder. Known npm/pnpm behaviors documented by awesome-dsh-plugin's contributing notes and reproduced there on 2026-12: pnpm-resolved `dsh plugin add <pkg>` skips versions published within the last 24 h (pin `@0.1.0` to test immediately); a new package can briefly resolve to a `0.0.0-stage` placeholder; registry mirrors can lag (force `curl -X PUT https://registry.npmmirror.com/dsh-skill-raw-to-social/sync`). `dsh-skill-raw-to-social` was 404 on the registry on 2026-12-18 (free).

### npx skills add (cross-agent distribution)

The `skills` CLI (<https://github.com/vercel-labs/skills>, docs <https://www.skills.sh/docs>) installs `SKILL.md` bundles into dozens of agents (README: OpenCode, Claude Code, Codex, Cursor and 74 more):

```bash
npx skills add TAKAKI753-alone/raw-to-social --list
npx skills add TAKAKI753-alone/raw-to-social --skill raw-to-social -a universal -y
# or all skills to all detected agents:
npx skills add TAKAKI753-alone/raw-to-social --all
```

- Requires Node ≥ 22.20; installs to the project by default (`./<agent>/skills/` or `.agents/skills/`); `-g` for user-wide (`~/.agents/skills/`).
- **Discovery:** the CLI walks root `SKILL.md`, `skills/`, `.agents/skills/`, and many per-agent containers up to 3 levels deep; a **recursive fallback** runs when no standard container yields a skill. Our skill is at `assets/raw-to-social/SKILL.md`, and `.agents/skills/raw-to-social/SKILL.md` should exist after `npm run sync` → commit the mirror so the standard `.agents/skills/` container matches the README. If you want explicit discovery without relying on the mirror or fallback, add a root `skills.sh.json` (`{"$schema":"https://skills.sh/schemas/skills.sh.schema.json","paths":["./assets"]}`) — optional, not applied here.
- **DSH is not in the CLI's supported-agent table** (the table lists Claude Code, Codex, Cursor, OpenCode, Gemini CLI, Copilot, Windsurf, Cline, Amp, OpenClaw, Droid, Goose, Kilo, Kiro CLI, Roo, Zed, …). `-a universal` installs to `.agents/skills/` (project) / `~/.agents/skills/` (global) — for DSH itself use the plugin route (`dsh plugin add`) or copy the bundle to `~/.dsh/skills/raw-to-social/` (the README already documents this).
- **skills.sh** (<https://www.skills.sh>) is the CLI's directory/leaderboard; its docs show no manual submission form — index pages are created from repos/usage telemetry. Badge: `[![skills.sh](https://skills.sh/b/TAKAKI753-alone/raw-to-social)](https://skills.sh/TAKAKI753-alone/raw-to-social)` once the page exists. Do not promise a skills.sh listing before verifying.

---

## 14. DSH official plugin index (native Discover)

Official guide: <https://deepseek-harness.github.io/deepseek-harness/en/guide/plugin-market> (fetched 2026-12-18). Points that matter:

- "DSH ships no index source." Users enable the experimental **Custom plugin indexes** bundle → **Plugins → Discover → Add index source** → enter an index URL. The index is third-party content; DSH validates format, not claims.
- Index format 1: JSON, ≤ 128 MiB, 2xx without redirects, https; fields `format: 1`, `plugins[]` with `name`, `versions[]` (`version`, `publishTimestamp`, `source {type: npm | git}`, optional `engines.dsh`), optional localized title/description/icon/author/homepage/repository/categories/labels/sort keys. Reference generator in the DSH repo.
- The awesome-dsh-plugin catalog is published in exactly this format via npm `dsh-plugin-catalog` (`https://cdn.jsdelivr.net/npm/dsh-plugin-catalog/index.json`; `awesome-dsh-plugin.com/index.json`; `dshmarket.com/index.json`). `dsh-market`'s README documents adding `https://cdn.jsdelivr.net/npm/dsh-plugin-catalog/index.json` under **Plugins → Discover → Index sources**; the host's Discover tab and the `plugin_market` agent tool then search it.
- **Consequence:** the awesome-dsh-plugin PR also makes the plugin searchable/installable from native Discover for users who add the catalog index. No custom index needs to be hosted by this project. (If you ever wanted a self-owned index, it would be an extra optional distribution channel — not required by any market above.)

---

## 15. Uncertainties, caveats, and things NOT to assume

1. **Everything is third-party and dated.** Ecosystem mechanisms were read on 2026-12-18; market docs change often. Re-read `contributing.md` and each market README before submitting. Numbers (plugin counts, stars, scan caps) are as observed and will drift.
2. **awesome-dsh-plugin repo age gate.** CI requires `created_at + 24 h`. Stale gate verdicts are described as auto-refreshed ("a submission blocked at 0.5 days old qualifies by itself a few hours later"), but the clean path is to open the PR after 24 h. `held: author` is not a rejection.
3. **`dshmarket` vs `2BingLing/dsh-market` vs `dsh-market/dsh-market`** — three names, two projects. Only `awesome-dsh-plugin` takes an entry PR for `dshmarket`; do not open entry PRs on `dsh-market/dsh-market` (its README explicitly says not to).
4. **AwesomeHou has not been pushed since 2026-09-12** (not archived). Its topic sync runs at runtime, so it should still pick the repo up; treat it as low-priority. "Active" for the other markets was judged from `pushed_at`/workflow docs on 2026-12-18.
5. **Noob-stupid caps:** 500 plugins / 300 skills, star-ranked, 6 h cycles → a new 0★ repo may not show immediately. Its Skills-tab handling of a skill nested under `assets/` and of a repo that is both plugin and skill is **not verified**; adding `dsh-skill` is the best signal we control.
6. **fendouai list:** the PR path regenerates a ~9.8 MB README and docs; the issue form is much lighter. `status: experimental` initially is defensible; maintainers may adjust.
7. **skills.sh:** no submission form found in docs; listing/indexing behavior (and whether skill pages exist without CLI installs) is not verified. DSH is not a supported agent of the `skills` CLI; `npx skills add` is for cross-agent distribution, not the DSH install path.
8. **dsh.so:** listing is "Declared" only; the security scanner and maintainer review can still flag things; auto-index via topic is mentioned on the submit page but without a documented interval.
9. **dshget.com / dshbase / dsh.directory / dshfind.com / dshhub.org / dshplugin.online / dshplugin.store / dsharness.org / dsh.deepseek404.com** were seen in search results as additional web directories. Their submission mechanisms were **not** independently verified (dshbase appears to index by the same `dsh-plugin` topic + bundle manifest threshold per bradeGithub's `STANDARD.md`, but I did not verify it; dshget.com's own footer shows it aggregates the awesome list, hrhgit's catalog, OMDSH Hub and the GitHub topic). Do not count on any of them; none is required.
10. **Aggregates without direct submission:** `awesome-dsh-plugin.com`, `dshmarket.com`, `dshget.com`, native Discover catalog. They follow the awesome PR or the topic.
11. **Repo state at time of writing is not final** — the exporter, requirements/pipeline reference, tests and `.agents` mirror were still being added by other tasks during this audit. Last `node scripts/check.mjs` run reported: missing `assets/raw-to-social/requirements.txt`, missing `assets/raw-to-social/references/pipeline.md`, missing `.agents/skills/raw-to-social`. The `assets/screenshot-terminal.png` asset that `screenshots.json` referenced was added during the audit (now passes). `TAKAKI753-alone` placeholders were still present. Re-run the checklist.
12. **Nothing here was submitted or published**, and no listings were verified live after submission (none exist yet). The "expected" timelines in the checklist are from each project's own docs, not measurements of this repo.
13. **YAML comment rule:** the upstream `contributing.md` fetched on 2026-12-18 does not mention comments; the community execution manual (`ElioFanyu/dsh-recovery/docs/awesome-plugin-submission.md`) says comments in the entry become data. The template simply contains none.
14. **npm freshness / placeholder / mirror caveats** are documented community observations (awesome-dsh-plugin contributing, measured on DSH 0.2.2-rc.5 with pnpm 11.28.5); re-verify after publishing.

---

## 16. Sources (all accessed 2026-12-18)

Primary rules:

- awesome-dsh-plugin contributing guide — <https://github.com/awesome-dsh-plugin/awesome-dsh-plugin/blob/main/contributing.md> (raw: `raw.githubusercontent.com/awesome-dsh-plugin/awesome-dsh-plugin/main/contributing.md`)
- awesome-dsh-plugin execution manual (community, upstream-derived) — <https://raw.githubusercontent.com/ElioFanyu/dsh-recovery/refs/heads/main/docs/awesome-plugin-submission.md>
- DSH plugin index official guide — <https://deepseek-harness.github.io/deepseek-harness/en/guide/plugin-market>
- npm catalog package metadata — <https://registry.npmjs.org/dsh-plugin-catalog/latest>

Markets:

- dshmarket (npm metadata, `dsh-market/dsh-market`) — <https://registry.npmjs.org/dshmarket> · README <https://github.com/dsh-market/dsh-market>
- 2BingLing/dsh-market — <https://github.com/2BingLing/dsh-market> · issue template `/.github/ISSUE_TEMPLATE/submit_plugin.md`
- YELEBAI/dsh-plugin-marketplace — <https://github.com/YELEBAI/dsh-plugin-marketplace> · <https://dsh-plugin.market>
- bradeGithub/DSH-Plugins-Marketplace — <https://github.com/bradeGithub/DSH-Plugins-Marketplace> · `STANDARD.md`
- dsh.so — <https://www.dsh.so/submit/> · <https://www.dsh.so/>
- Noob-stupid/dsh-plugin-gating-hub — <https://github.com/Noob-stupid/dsh-plugin-gating-hub>
- AwesomeHou/dsh-plugin-marketplace — <https://github.com/AwesomeHou/dsh-plugin-marketplace>
- awesome-dsh-plugin/dsh-find-plugin — <https://github.com/awesome-dsh-plugin/dsh-find-plugin>
- AdamPlatin123/dsh-plugin-radar — <https://github.com/AdamPlatin123/dsh-plugin-radar>
- fendouai/awesome-deepseek-harness — <https://github.com/fendouai/awesome-deepseek-harness> · `CONTRIBUTING.md`, `schemas/resource.schema.json`, `.github/ISSUE_TEMPLATE/submit-project.yml`
- DSH Get — <https://dshget.com/> (aggregation sources in footer)

Skills CLI / cross-agent:

- vercel-labs/skills — <https://github.com/vercel-labs/skills> · `docs/commands.md`, `docs/creating-skills.md`, `docs/agents.md` · <https://www.skills.sh/docs>

Repo facts: `raw-to-social/package.json`, `cordis.patch.yml`, `lib/index.js`, `assets/raw-to-social/SKILL.md`, `scripts/{check,sync-skill,set-owner}.mjs`, `screenshots.json`, `README.md`, `CHANGELOG.md` in this workspace (2026-12-18).

---

## 17. Maintaining this kit

- The entry in `market/awesome-dsh-plugin.yml` mirrors what is listed on the awesome list. If the plugin's behavior, name, icon, or category changes, update that yml **and** the awesome-list entry in the same change.
- `market/awesome-dsh-plugin-pr.md`, `market/repo-metadata.md`, `market/npm-publish.md`, `market/checklist.md` hold the per-channel copy; `PUBLISHING.md` holds the analysis, rules and sources. Keep the source URLs in §16 current.
- When a market changes its rules, update §2/§15 and add the new source.
