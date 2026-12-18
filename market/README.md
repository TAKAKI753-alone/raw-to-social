# market/ — ready-to-submit marketplace assets

**Status 2026-12-18:** repo live at <https://github.com/TAKAKI753-alone/raw-to-social>; Release `v0.1.0` + tarball published; `2BingLing/dsh-market` issue #551 opened; awesome-dsh-plugin PR #24438 opened (before the 24 h gate; Re-check workflow handles aging in); npm not published (optional). The kit below is retained as the runbook.

The analysis, rules, sources and caveats live in [`../PUBLISHING.md`](../PUBLISHING.md). Start there if you have not read it.

| File | Used for | Action |
|---|---|---|
| [`awesome-dsh-plugin.yml`](awesome-dsh-plugin.yml) | **The entry file** for `awesome-dsh-plugin/awesome-dsh-plugin` → copy to `data/plugins/TAKAKI753-alone__raw-to-social.yml` | PR #24438 open (age gate pending) |
| [`awesome-dsh-plugin-pr.md`](awesome-dsh-plugin-pr.md) | Fork/branch/commit commands + PR title and body for the awesome PR | PR opened |
| [`2bingling-dsh-market-issue.md`](2bingling-dsh-market-issue.md) | Issue title/body for `2BingLing/dsh-market` (`dsh.market`) — optional, its daily topic scan also finds the repo | Done (#551) |
| [`dsh-so-submission.md`](dsh-so-submission.md) | What to paste on `https://www.dsh.so/submit/`, acceptance criteria, follow-up | Submit |
| [`awesome-deepseek-harness.md`](awesome-deepseek-harness.md) | JSON entry + PR commands + issue-form table for `fendouai/awesome-deepseek-harness` | Optional PR or issue |
| [`repo-metadata.md`](repo-metadata.md) | GitHub About description, topics, social preview, release/badges, repo-level files to confirm | Set up repo |
| [`npm-publish.md`](npm-publish.md) | Preconditions, `npm publish`, artifact verification, clean-profile install, tag/release, update flow | npm |
| [`checklist.md`](checklist.md) | One-page ordered checklist across all channels + expected latency table | Track progress |

## Order of operations

1. `repo-metadata.md` — repo identity, topics, mirror, tests (done).
2. `npm-publish.md` — optional; the release tarball covers installs without npm.
3. `awesome-dsh-plugin.yml` + `awesome-dsh-plugin-pr.md` — after `created_at + 24 h` (branch prepared).
4. `2bingling-dsh-market-issue.md` + `dsh-so-submission.md` — issue #551 done; dsh.so auto-indexes from the topic, explicit submit optional.
5. Everything else is automatic from the `dsh-plugin` topic; verify with `checklist.md`.
6. Optional: `awesome-deepseek-harness.md`, radar `PLUGINS.md` PR, `npx skills add` / skills.sh.

Channels that need **no** submission: YELEBAI/dsh-plugin-marketplace (2 h scan), bradeGithub/DSH-Plugins-Marketplace (2 h scan), Noob-stupid/dsh-plugin-gating-hub (6 h scan, capped), AwesomeHou/dsh-plugin-marketplace (live topic sync), dsh-find-plugin (live topic search), dsh-plugin-radar (auto + optional PR), dshmarket / dshmarket.com / awesome-dsh-plugin.com / native Discover (all follow the awesome list).

Not targets: `zx19491001/dsh-plugin-hub` (sidebar downloader), `wingsky-1/dsh-plugin-hub` (plugin collection), `Pthahnix/awesome-deepseek-harness` (fork — use `fendouai/awesome-deepseek-harness`).
