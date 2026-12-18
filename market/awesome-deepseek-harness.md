# awesome-deepseek-harness (fendouai) — curated list entry kit

List: **fendouai/awesome-deepseek-harness** → <https://github.com/fendouai/awesome-deepseek-harness> (68★, pushed 2026-12-04; active).
This is the *ecosystem* directory ("Awesome DeepSeek Harness") — separate from `awesome-dsh-plugin`. It has a generated README + MkDocs site, fed from `data/*.json`.
Do not confuse it with `Pthahnix/awesome-deepseek-harness`, which is only a fork (0★, last push 2026-10-21) — submit the PR to **fendouai's** repo.

- Contribution guide (checked 2026-12-18): `CONTRIBUTING.md`.
- Schema: `schemas/resource.schema.json`.
- Issue form (alternative to a PR): `.github/ISSUE_TEMPLATE/submit-project.yml` → <https://github.com/fendouai/awesome-deepseek-harness/issues/new?template=submit-project.yml> (title `[Submit] raw-to-social`, label `submission`).

## Where the entry goes

`data/plugins.json` — the repo is a DSH plugin (the bundled skill is delivered by the plugin; one entry per repository). `type` is `plugin`; `category` is `automation`; capabilities `workflow`, `automation`, `files`. If maintainers prefer to classify it as a skill, the same schema applies in `data/skills.json` with `"type": "skill"`.

## Entry (JSON — paste as one element of the `data/plugins.json` array)

```json
{
  "id": "raw-to-social",
  "name": "raw-to-social",
  "type": "plugin",
  "category": "automation",
  "repository": "https://github.com/TAKAKI753-alone/raw-to-social",
  "description": "DeepSeek Harness skill plugin that exports RAW photos (Sony ARW tested) to 2048 px sRGB JPEGs from the embedded full-resolution JPEG, with orientation correction, optional 4:5 or 3:4 crops, light sharpening and stripped EXIF/GPS.",
  "description_zh": "DeepSeek Harness 技能插件：从相机 RAW 的内嵌全分辨率 JPEG 导出 2048 像素 sRGB 社交分享 JPEG（Sony ARW 已测试），支持方向校正、可选 4:5 / 3:4 裁切、轻度锐化，并移除 EXIF/GPS。",
  "capabilities": ["workflow", "automation", "files"],
  "status": "experimental",
  "verified": false,
  "stars": 0,
  "install": "dsh plugin --profile web add dsh-skill-raw-to-social",
  "license": "MIT"
}
```

Field notes:

- `status`: `experimental` is the honest state for a v0.1.0 repo younger than a day; change to `active` once it has settled ("active = recent pushes", "experimental = very new or unstable" per CONTRIBUTING).
- `verified`: keep `false` — only a maintainer sets it.
- `stars`: 0 at first; `scripts/update-metadata.py` refreshes it.
- `category` / `capabilities`: `automation` is the closest category in the schema; `files` and `workflow` are valid capabilities. Maintainers may re-file.
- `screenshots` is optional; omit until real screenshots exist (the schema wants https URLs).

## Option A — PR (preferred by CONTRIBUTING)

```bash
gh repo fork fendouai/awesome-deepseek-harness --clone=true --remote=true
cd awesome-deepseek-harness
git checkout -b add-raw-to-social

# add the entry above to data/plugins.json (keep valid JSON; sort is done by generators)

python3 scripts/validate.py
python3 scripts/generate-readme.py
python3 scripts/generate-docs.py
# commit data/ + the regenerated README.md / README.zh-CN.md / docs/ (required by CONTRIBUTING)
git add data/plugins.json README.md README.zh-CN.md docs
git commit -m "Add raw-to-social"
git push -u origin add-raw-to-social
gh pr create --repo fendouai/awesome-deepseek-harness --base main --title "Add raw-to-social" \
  --body "Adds raw-to-social, a DeepSeek Harness skill plugin that exports RAW photos to 2048 px sRGB JPEGs. dsh.bundle + cordis.patch.yml, MIT, npm: dsh-skill-raw-to-social. Entry added to data/plugins.json (type plugin, category automation, status experimental) and README/docs regenerated with the repo scripts."
```

Note: the generated files are large (README is ~9.8 MB); running the three Python scripts is required if you submit a PR. The issue form avoids that.

## Option B — Issue form (lighter)

Open <https://github.com/fendouai/awesome-deepseek-harness/issues/new?template=submit-project.yml> and fill:

| Field | Value |
|---|---|
| Project name | `raw-to-social` |
| Repository URL | `https://github.com/TAKAKI753-alone/raw-to-social` |
| Type | `plugin` |
| Category | `automation` |
| Description (English) | same as `description` above |
| Description (中文) | same as `description_zh` above |
| Capabilities | `workflow`, `automation` (the form's option list; `files` is schema-only) |
| Status | `experimental` |
| License | `MIT` |
| Checkboxes | all three project-targets checks |

## Verification

After merge: the entry appears in `README.md` / `README.zh-CN.md` under Plugins and on <https://deepseekserver.com>; `data/plugins.json` has the entry; `verified` stays `false` until a maintainer checks it.
