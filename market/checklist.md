# Submission checklist (one page)

Order matters: fix the repo → publish npm → open the curated PR → submit/trigger the rest. Nothing here has been posted from this workspace.

Rules and URLs were checked on **2026-12-18**; re-read each market's own docs before submitting (they change).

## A. Repo readiness (T-0)

- [ ] `node scripts/set-owner.mjs <owner>` — no `TAKAKI753-alone` left (`grep -r TAKAKI753-alone` returns only the script itself / docs examples).
- [ ] Repo created as `TAKAKI753-alone/raw-to-social`, **public**, default branch `main`, MIT license.
- [ ] GitHub topics set: `dsh-plugin` (required), `dsh`, `dsh-skill`, `deepseek-harness`, `agent-skills`, `claude-skills`, `raw-photo`, `sony-arw`, `photography`, `image-processing`, `jpeg`, `exif`, `social-media`. See `market/repo-metadata.md`.
- [ ] About description set from `market/repo-metadata.md`; social preview uploaded (`assets/social-preview.png`).
- [ ] `node scripts/sync-skill.mjs` → `.agents/skills/raw-to-social/` committed (currently empty).
- [ ] `screenshots.json` entries all exist (at last audit both `assets/screenshot-terminal.png` and `assets/social-preview.png` were present).
- [ ] `npm test`, `python -m unittest discover -s tests -p "test_*.py" -v`, `npm run check`, `npm pack --dry-run` all pass. Last `node scripts/check.mjs`: missing `requirements.txt`, `references/pipeline.md`, `.agents/skills/raw-to-social`.
- [ ] Local checks pass: `node scripts/check.mjs`, `node tests/plugin.test.mjs`, 74 Python tests, `npm pack --dry-run`. (No GitHub Actions workflow is shipped; optional to add later.)
- [ ] `package.json`: `dsh.bundle.patch` present, patch entry `name` == package name, `main` committed, `repository`/`homepage`/`bugs` point at the real repo, `license` MIT, `engines.dsh` set.
- [ ] No lifecycle scripts (`preinstall`/`install`/`postinstall`/`prepare`), only `prepack`.
- [ ] README install commands point at the real repo/npm name: `github:TAKAKI753-alone/raw-to-social` and `dsh-skill-raw-to-social`.
- [ ] Clean-profile install works: `dsh plugin --profile rawtest add github:TAKAKI753-alone/raw-to-social`; skill listed after restart.
- [ ] **Wait until `created_at + 24 h`** before opening the awesome-dsh-plugin PR (CI gate; stale verdicts refresh, but a compliant PR from the start is cleaner).

## B. npm (T-0, independent of awesome PR)

- [ ] `dsh-skill-raw-to-social` name still free (`https://registry.npmjs.org/dsh-skill-raw-to-social` → 404; was free on 2026-12-18).
- [ ] `npm login`; `npm publish --access public`.
- [ ] Verify artifact: `npm view dsh-skill-raw-to-social version dist-tags dist.tarball repository.url --json` → `latest` = version, tarball downloads, repository = `TAKAKI753-alone/raw-to-social`.
- [ ] Not a `0.0.0-stage` placeholder; if mirror lags, `curl -X PUT https://registry.npmmirror.com/dsh-skill-raw-to-social/sync`.
- [ ] Tag `v0.1.0` + GitHub Release; clean-profile install with `dsh-skill-raw-to-social@0.1.0` (pin — <24 h releases are skipped by pnpm otherwise).

## C. awesome-dsh-plugin PR (T+24 h) — keystone

- [ ] Fork `awesome-dsh-plugin/awesome-dsh-plugin`; branch `add-TAKAKI753-alone__raw-to-social`.
- [ ] Add **only** `data/plugins/TAKAKI753-alone__raw-to-social.yml` from `market/awesome-dsh-plugin.yml` (fill TAKAKI753-alone; optionally keep the icon line only if `main` branch + `assets/icon-512.png` resolve).
- [ ] Optional local preview `npm ci && node scripts/generate-readme.mjs`; do **not** commit README changes.
- [ ] Open PR with title/body from `market/awesome-dsh-plugin-pr.md`; fill `<REPO_CREATED_AT>`, `<DATE>`, `<VERSION>`; check the boxes.
- [ ] Watch CI: entry count → `dsh.bundle` → repo age → awesome-lint/site build; answer `held: author` on the same branch (one comment).
- [ ] After merge: entry in `awesome-dsh-plugin.com/plugins.json`; `dshmarket` / `dshmarket.com` pick it up; `cdn.jsdelivr.net/npm/dsh-plugin-catalog/index.json` includes it (native Discover).

## D. 2BingLing/dsh-market (T+24 h; optional issue, auto-scan also runs daily 06:00)

- [ ] Open issue from `market/2bingling-dsh-market-issue.md` (template link or manual title `[提交插件] raw-to-social` + label `submission`).
- [ ] Next day (~06:00) check for auto-reply/close; search `raw-to-social` on `dsh.market`. If not listed, reopen/comment.
- [ ] Note: it is separate from `dshmarket` / `dsh-market/dsh-market`.

## E. Auto-scan markets (no submission; verify after the listed interval)

- [ ] YELEBAI/dsh-plugin-marketplace — scans `topic:dsh-plugin` every 2 h at :17. Check `dsh-plugin.market/plugin/TAKAKI753-alone/raw-to-social` and `registry/plugins.json` (and `registry/rejected.json` if absent). If rejected, the reason is in `rejected.json`; fix repo, wait for next scan.
- [ ] bradeGithub/DSH-Plugins-Marketplace — scans `topic:dsh-plugin` every 2 h. Check its `registry.json` for `TAKAKI753-alone/raw-to-social`; type should be cordis-plugin. Optional: declare `disclosure` in `SKILL.md` frontmatter / `package.json` for the "披露 ✓" badge (see `STANDARD.md` §9); optional third-party verify (`dsh-plugin-verify`) for "✓ 已验证".
- [ ] Noob-stupid/dsh-plugin-gating-hub — scans topics every 6 h; plugin index is capped (500 by stars) and Skills tab (300) draws from `agent-skills` ∪ `claude-skills` ∪ `dsh-skill`. A brand-new 0★ repo may not enter the capped plugin index immediately; adding `dsh-skill` (done) gets it into the skills candidate pool. No application needed.
- [ ] AwesomeHou/dsh-plugin-marketplace — live GitHub topic sync at runtime; no submission; low maintenance (last push 2026-09-12, not archived). Just confirm `TAKAKI753-alone/raw-to-social` shows in its market search after the topic is set.
- [ ] dsh.so — submit at `dsh.so/submit` with the repo URL (see `market/dsh-so-submission.md`); topic `dsh-plugin` also lets it auto-index. Verify listing; expect "Declared" compatibility only.
- [ ] dsh-plugin-radar — auto-discovers `dsh-plugin` topic; optional stronger registration: PR to its `PLUGINS.md` (community registry). Check `data/plugins-all.json` later.
- [ ] dsh-find-plugin — in-agent live GitHub topic search; no submission; just confirm the repo is discoverable via the topic.

## F. awesome-deepseek-harness (fendouai) (T+24 h; optional second curated list)

- [ ] Add the JSON entry from `market/awesome-deepseek-harness.md` to `data/plugins.json` (or open the issue form).
- [ ] PR path: fork → add entry → `python3 scripts/validate.py && python3 scripts/generate-readme.py && python3 scripts/generate-docs.py` → commit data + regenerated files → PR.
- [ ] Verify on `deepseekserver.com` / README after merge.

## G. npx skills / skills.sh (any time after `.agents/skills` is committed)

- [ ] `npx skills add TAKAKI753-alone/raw-to-social --list` → should show `raw-to-social` (uses `.agents/skills/raw-to-social/` once synced; otherwise recursive fallback).
- [ ] `npx skills add TAKAKI753-alone/raw-to-social --skill raw-to-social -a universal -y` → installs into `.agents/skills/` / `~/.agents/skills/`.
- [ ] For DSH specifically: use the plugin route, or copy the bundle to `~/.dsh/skills/raw-to-social` (DSH is not in the skills CLI's supported-agent table).
- [ ] skills.sh: no submission form is documented; it is the CLI's directory/leaderboard. Check `https://skills.sh/TAKAKI753-alone/raw-to-social` after installs; add the badge only if the page exists.

## H. Post-listing (after each listing is live)

- [ ] Add the awesome-dsh-plugin badge to README (and skills.sh badge once indexed); do not claim a listing before it exists.
- [ ] Optional: record listing URLs in README / CHANGELOG.
- [ ] Release updates: bump version → npm publish → tag; no re-submission needed. Update the awesome yml only if description/category/icon changes.
- [ ] Re-check `awesome-dsh-plugin` "actively maintained" sweep (repos archived/dormant get flagged); keep commits coming.

## Quick reference — expected latency

| Channel | Entry | Expected |
|---|---|---|
| awesome-dsh-plugin | PR (manual review) | usually within ~1 day after CI passes |
| dshmarket / dshmarket.com / awesome-dsh-plugin.com | derived from awesome list | after merge / next catalog refresh |
| native DSH Discover index (`dsh-plugin-catalog`) | derived from awesome list | daily npm publication / next refresh |
| 2BingLing dsh-market | daily 06:00 scan + issue | next daily run; auto-reply on issue |
| YELEBAI dsh-plugin-marketplace | auto, every 2 h (:17) | ≤ ~2 h after topic set |
| bradeGithub DSH-Plugins-Marketplace | auto, every 2 h | ≤ ~2 h after topic set |
| Noob-stupid gating-hub index | auto, every 6 h | ≤ ~6 h; caps may delay |
| AwesomeHou marketplace | live topic sync | immediate on open/refresh |
| dsh.so | submit + topic auto-index | after review (submit page says submit-time scan recorded) |
| dsh-plugin-radar | auto + optional PR | next snapshot after topic; PR adds untested entry |
| awesome-deepseek-harness | issue or PR | maintainer review |
| npm | publish | immediate, with 24 h freshness caveat for pnpm installs |
| npx skills | GitHub source | immediate |
