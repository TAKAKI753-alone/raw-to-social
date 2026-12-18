# dsh.so — registry submission kit

Registry: **dsh.so** → <https://www.dsh.so/> (community registry; 37,639 listed artifacts at the time of checking, 2026-12-18). Independent community project, not affiliated with DeepSeek AI.

Two paths, use both:

1. **Auto-index** — add the `dsh-plugin` topic (or `dsh-pack`); the submission page states that adding the topic "lets the registry auto-index your repository".
2. **Explicit submit** — <https://www.dsh.so/submit/>: paste the repository URL (`https://github.com/TAKAKI753-alone/raw-to-social`) or the npm package (`dsh-skill-raw-to-social`) into **Check your repository**, pick entry type, run checks, then click **Submit to dsh.so**.

## Entry type

- Repository: `dsh plugin (installable via dsh plugin add)` — this is a DSH bundle (`dsh.bundle.patch`), not a standalone app.
- The checker detects the channel (GitHub repo vs npm) automatically; for the npm channel it checks the published tarball. Submitting the GitHub URL after npm publish is fine; if the npm tarball is published, the npm channel is the cleaner source.

## Acceptance criteria (from the submit page, checked 2026-12-18)

- **DSH compatibility signal** — at least one of: a `dsh` field in `package.json` ✅ (`dsh.bundle`, `dsh.marketplace`); a `cordis` / `agent.cordis` manifest; a `dsh.plugin.*` manifest; topic `dsh-plugin` or `dsh-pack` ✅.
- **README with install instructions** ✅ (`dsh plugin --profile web add dsh-skill-raw-to-social`, `github:TAKAKI753-alone/raw-to-social`, `npx skills add …`).
- **Open-source license with a recognizable SPDX identifier** ✅ `MIT` in `package.json` + `LICENSE`.
- **Valid plugin id** — the repository name must slug to `^[a-z0-9]+(-[a-z0-9]+)*$` ✅ `raw-to-social`.
- **Scannable source** — the repo contains source files the scanner can analyze ✅ JS (`lib/index.js`, `scripts/*.mjs`) and Python (`assets/raw-to-social/scripts/raw_to_social.py`); the scanner runs AST analysis on JS/TS plus shell/PowerShell, and a heuristic scanner on other languages.
- **Security scan passes** — no blocking findings (hardcoded secrets, exfiltration endpoints, destructive operations, mining). This repo has no network calls, no credentials and no destructive operations; warning-level findings would need manual review.
- Before submitting, replace all `TAKAKI753-alone` placeholders (`node scripts/set-owner.mjs <owner>`) — the `repository` field in `package.json` is how the registry links the package to the repo, and the scanner reads the real repo.

## Fill-in text

- Repository URL / npm package: `https://github.com/TAKAKI753-alone/raw-to-social` (or `dsh-skill-raw-to-social` after npm publish)
- Entry type: **dsh plugin**
- Optional note if the form asks for a one-line summary: "DeepSeek Harness skill plugin that exports RAW photos (Sony ARW tested) to 2048 px sRGB JPEGs from the embedded full-resolution JPEG; no network, no uploads, originals untouched."

## What happens next

- Checks run fresh server-side at submit time; a passing submission is recorded immediately.
- Maintainers merge schema-valid entries into the registry; listing carries **Declared** compatibility only (never "Verified" until independently tested).
- Metadata (stars, forks, last commit) syncs automatically from GitHub; npm entries keep pulling metadata from the package.
- After review, verify: <https://www.dsh.so/search> or the artifact page for `TAKAKI753-alone/raw-to-social`; the registry is at <https://github.com/ihuajiu/dsh.so> (submission tracker: <https://github.com/ihuajiu/dsh-plugin-submissions>).
- To report real compatibility later, the submit page links the official DSH Discussions compatibility template; that is how "Verified" can eventually be earned.

## Notes / uncertainty

- The auto-index via `dsh-plugin` topic is stated on the submit page; the explicit submit is the reliable path because the topic scan is not documented with a fixed interval.
- dsh.so also has a **Skill** section; the source format for skill-only entries is not documented on the submit page beyond the plugin checker. The SKILL.md bundle is a bonus — do not claim a Skills listing until it shows up.
