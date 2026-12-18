# 2BingLing/dsh-market — submission issue kit

Market: **2BingLing/dsh-market** → <https://dsh.market/> (NOT the npm `dshmarket` / `dsh-market/dsh-market`; see `PUBLISHING.md` §2).
This issue is optional but recommended: the market's daily pipeline (06:00) also scans GitHub topics `dsh-plugin` / `dsh` / `deepseek-harness-plugin` / `dsh-bundle` / `dsh-skill` and detects the repo itself. The issue puts the repo straight into the candidate pool and gets an automatic receipt/close.

- New-issue link (pre-fills the template + `submission` label): <https://github.com/2BingLing/dsh-market/issues/new?template=submit_plugin.md>
- Template source (checked 2026-12-18): `.github/ISSUE_TEMPLATE/submit_plugin.md`.
- If creating the issue manually, set title `[提交插件] raw-to-social` and label `submission`.

Replace `TAKAKI753-alone` first (`node scripts/set-owner.mjs <owner>` rewrites it here too).

## Issue title

```
[提交插件] raw-to-social
```

## Issue body

```markdown
## 插件信息

- **GitHub 仓库地址**：https://github.com/TAKAKI753-alone/raw-to-social
- **插件类型**：cordis-plugin（DSH skill plugin：仓库根目录有 `cordis.patch.yml`，安装后通过 `ctx.skills` 注册内嵌的 `raw-to-social` 技能；同时提供纯 `SKILL.md` bundle）
- **一句话简介**：把选中的大尺寸 RAW（Sony ARW 已测试）从相机内嵌的全分辨率 JPEG 批量导出为 2048 px sRGB 社交分享 JPEG，保留相机渲染与取景，只做方向校正、可选 4:5 / 3:4 裁切、轻度锐化和 EXIF/GPS 清理。
- **作者自述简介**：[raw-to-social 面向「选片后快速发社交平台」的场景：直接取 RAW 里内嵌的全分辨率 JPEG，保留相机自己的色彩和取景，而不是重新做 raw 显影；一次把选中的照片导出成统一规格（2048 px 长边、q92 4:4:4、内嵌 sRGB、轻度亮度锐化、去掉 EXIF/GPS）的 `select/` 文件夹。Sony A7R V 的 16 张实拍回归已跑通；全程本地、无上传、不改原片。欢迎试用后反馈。]
- **是否已打 dsh-plugin 相关 topic**：是 —— `dsh-plugin`、`dsh-skill`、`dsh`、`deepseek-harness`、`agent-skills`

## 补充说明（可选）

- **有什么独特功能或使用场景**：面向 45–61 MP RAW 的「选片 → 发图」流程；不需要 Lightroom/ACR；相机 JPEG 渲染 = 摄影师的机内色彩与取景；纯本地的批处理，输出前逐张复核尺寸、ICC、4:4:4、baseline JPEG、无 EXIF；可选 4:5（Instagram）与 3:4（小红书）裁切；不静默删片，软焦/重复会在报告里指出。
- **是否需要额外配置（API Key 等）**：不需要 API Key，也不联网。导出需要 Python 3.10+ 与 Pillow、numpy（`python -m pip install -r assets/raw-to-social/requirements.txt`）；DSH 插件安装本身无 Node 运行时依赖、无构建步骤。
- **有没有截图或演示链接**：仓库 README 与 `assets/social-preview.png`：https://github.com/TAKAKI753-alone/raw-to-social ；安装：`dsh plugin --profile web add dsh-skill-raw-to-social` 或 `dsh plugin --profile web add github:TAKAKI753-alone/raw-to-social`。

> 备注：仓库已打 `dsh-plugin` topic，若每日自动扫描已经命中，可忽略本 issue。
```

## What happens after submitting

- The daily pipeline (06:00) extracts the repo from the issue and runs feature detection: a DSH plugin (`cordis.patch.yml` / `dsh.profile` / `package.json` cordis marker) or a skill (`SKILL.md`). This repo qualifies as a DSH plugin (root `cordis.patch.yml` + `package.json` `dsh.bundle`).
- If accepted: the issue gets an auto-reply with a listing confirmation + badge instructions and is closed automatically. Listing appears after the next daily run.
- If not accepted: the issue is not closed; reopen/comment to ask why. The most common cause is missing DSH markers — this repo has them.
- Verification after ~1 day: search `raw-to-social` on <https://dsh.market/>; the detail page comes from `data/plugins.json` in `2BingLing/dsh-market`.
