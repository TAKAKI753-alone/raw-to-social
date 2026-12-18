# npm publish — dsh-skill-raw-to-social

Package: **`dsh-skill-raw-to-social`** (unscoped; latest `0.1.0` at time of writing).
Registry name check 2026-12-18: `https://registry.npmjs.org/dsh-skill-raw-to-social` returned **404** → the name was free. Re-check before publishing; if it has been taken, change `name` in `package.json` (and the `name:` in `cordis.patch.yml`, which must match the package name) and update the templates.

Nothing here has been published from this workspace — this is the runbook for the maintainer.

## 0. Preconditions (do these first)

```powershell
cd raw-to-social
node scripts/set-owner.mjs <github-owner>     # replaces TAKAKI753-alone everywhere; verifies github login shape
node scripts/sync-skill.mjs                   # fills .agents/skills/raw-to-social/ (required by check)
npm test                                      # plugin + repo consistency; must pass
python -m unittest discover -s tests -p "test_*.py" -v   # exporter tests; must pass
npm run check                                 # manifest, patch, skill mirror, required files
npm pack --dry-run                            # inspect the exact file list
```

Blocking items observed at the last audit (owned by other tasks, not by this kit) — `node scripts/check.mjs` reported exactly:

- `assets/raw-to-social/requirements.txt` missing.
- `assets/raw-to-social/references/pipeline.md` missing.
- `.agents/skills/raw-to-social/` missing → run `node scripts/sync-skill.mjs` and commit it.

`assets/raw-to-social/scripts/raw_to_social.py` and `assets/screenshot-terminal.png` were added during the audit; Python tests were being finished (task-4). Re-run `npm run check` and the test suites before publishing.
- `package.json` `files` includes `assets`, `screenshots.json`, `lib`, `cordis.patch.yml`, READMEs, CHANGELOG, LICENSE — confirm `npm pack --dry-run` contains all of them (the plugin reads `assets/raw-to-social/SKILL.md` at runtime).

`prepack` runs `node scripts/check.mjs` automatically; a failed check aborts `npm publish`.

## 1. Publish

```powershell
npm login              # or: npm whoami  (must print your npm account)
npm publish --access public
```

- Unscoped packages publish public by default; `--access public` is harmless and explicit.
- If 2FA is enabled, append `--otp <code>`.
- Do not commit an npm token; no token is needed in the repo.
- Version must be valid semver; `0.1.0` is set in `package.json`. Bump it for every release (see §5).

## 2. Verify the artifact, not the message

npm's success line is not proof the registry can serve the package yet (documented in awesome-dsh-plugin's contributing notes, observed on npm 11.10.1):

```powershell
npm view dsh-skill-raw-to-social version dist-tags --json
npm view dsh-skill-raw-to-social dist.tarball repository.url license --json
# expected: dist-tags.latest == 0.1.0, tarball downloads, repository.url == git+https://github.com/TAKAKI753-alone/raw-to-social.git
```

Then check the tarball really downloads (`Invoke-WebRequest <dist.tarball> -Method Head`) and that `dist-tags.latest` is not a `0.0.0-stage` placeholder. If it is:

- A first publish can leave only a `0.0.0-stage` placeholder; publishing the same version again attaches the real artifact.
- A registry mirror (npmmirror) can keep showing the placeholder for a while; force a refetch:
  `curl -X PUT https://registry.npmmirror.com/dsh-skill-raw-to-social/sync` and wait a few minutes.
- Judge by `registry.npmjs.org/<name>` + tarball download before submitting any listing.

## 3. Install test in a clean profile

```powershell
# Use a throwaway profile, not your working one.
dsh plugin --profile rawtest add dsh-skill-raw-to-social@0.1.0     # pin the version: see note
# or, before/without npm:
dsh plugin --profile rawtest add github:TAKAKI753-alone/raw-to-social
```

- **24-hour freshness rule** (measured on DSH 0.2.2-rc.5 / pnpm 11.28.5): `dsh plugin add <pkg>` resolves the newest release **at least 24 h old**. To try a just-published version, name it: `dsh-skill-raw-to-social@0.1.0`.
- Check: after restart, the `raw-to-social` skill is listed (`ctx.skills` provider), and `/raw-to-social` is available where slash skills are supported.
- `engines.dsh` is `>=0.2.0`; if the host is older, the install is refused/warned — that is intended.
- Remove the test profile afterwards (`dsh plugin --profile rawtest remove dsh-skill-raw-to-social` or delete the throwaway profile).

## 4. Tag and release

```powershell
git tag -a v0.1.0 -m "raw-to-social v0.1.0"
git push origin main --tags
```

Create the GitHub Release from the tag with notes from `CHANGELOG.md`. A release tarball is optional: install from source and npm both work, and `dsh.bundle.patch` is committed with `lib/` prebuilt, so no build approval is needed.

- No `tarball:` field is needed in the awesome entry (that field is for repos that cannot install from source).
- No `preinstall` / `install` / `postinstall` / `prepare` scripts exist — relevant to YELEBAI's registry, which keeps GitHub installs one-click only when lifecycle scripts are absent. `prepack` only runs on publish, not on install.

## 5. Releasing updates

1. Bump `version` in `package.json` (e.g. `0.1.1`) and add a `CHANGELOG.md` entry.
2. `npm test` + `npm run check`; `npm publish --access public`.
3. Tag + push + GitHub Release.
4. No re-submission is needed for the awesome list or the auto-scan markets: they re-read npm/dist-tags or the repo. Update the awesome yml **only** if the description/category/icon changes (and then change only `data/plugins/TAKAKI753-alone__raw-to-social.yml`). `awesome-dsh-plugin`'s mapping picks up npm automatically because `repository` points back at this repo; never add a hand-written `npm:` key.
5. The 24-hour freshness rule applies to each new npm version; test with `@<version>` immediately after publishing.

## 6. Optional: trusted publishing from GitHub Actions

Not configured; no CI workflow is shipped in this repo. If you later add a release workflow, npm trusted publishing (OIDC) avoids a long-lived token; that is optional and not required for any marketplace above.

## 7. What npm buys you in the markets

| Market | Uses npm for | Notes |
|---|---|---|
| awesome-dsh-plugin | download counts, install convenience | mapping auto-collected only if `repository` points back; `npm:` key rejected in yml |
| dshmarket (dsh-market/dsh-market) | prefers repo-verified npm packages | install source restricted to curated awesome registry |
| YELEBAI/dsh-plugin-marketplace | one-click install from exact npm version | GitHub source with `prepare`/install scripts would be "guided"; ours has none |
| bradeGithub/DSH-Plugins-Marketplace | npm version detection for updates | needs bumped `version` + `dsh` field; repository field for identity |
| AwesomeHou/dsh-plugin-marketplace | prefers `name@latest` from npm | root plugin; needs `dsh.bundle`/`dsh.client` in `package.json` |
| dsh.so | npm-channel submissions | checks the published tarball; repository field links stars/license |
