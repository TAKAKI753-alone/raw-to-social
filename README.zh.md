<p align="center">
  <img src="assets/social-preview.png" alt="raw-to-social — 大体积 RAW 进，可发布 JPEG 出" width="100%">
</p>

# raw-to-social

**大体积 RAW 进，可发布 JPEG 出。** 一个面向 DeepSeek Harness 的 skill（同时也是通用 `SKILL.md` skill 包），为拍摄 45–61 MP RAW 的摄影师准备：把精选片快速导出成适合发社交媒体的 JPEG，不用在 Lightroom 里一张张折腾。

[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)](assets/raw-to-social/requirements.txt)
[![DSH 0.2+](https://img.shields.io/badge/DSH-0.2%2B-4f46e5?style=flat-square)](https://github.com/deepseek-ai/deepseek-harness)
[![Skill](https://img.shields.io/badge/format-SKILL.md-111827?style=flat-square)](assets/raw-to-social/SKILL.md)

[English](README.md) | 中文

---

## 解决什么问题

一张 61 MP 的 Sony ARW 有 60–75 MB。微信、微博、小红书、Instagram 实际显示宽度约 1080–1440 px：直接发 RAW 不现实，上传慢、平台二次压缩不可控，还会进云相册。16 张图在 Lightroom 里手动导出很费时间；随便找个转换器或在线压缩，又可能改变相机色彩——甚至把私人照片传到不该去的地方。

`raw-to-social` 取每张 RAW 里**相机自己生成的全分辨率 JPEG**，校正方向，缩到统一的社交媒体标准，做一点只作用于亮度的轻微锐化，清掉元数据，输出一个可以直接上传的 `select/` 文件夹。全程不联网、不上传。

> 它**不是** RAW 冲印工具。它保留相机的直出观感；如果要恢复高光、自定义调色或曲线，请先在 Lightroom/ACR 里处理 RAW。

## 默认导出规格

| 项目 | 默认值 |
| --- | --- |
| 长边 | **2048 px**，绝不放大 |
| 比例 | 保持原比例（6336×9504 竖图 → 1365×2048） |
| 编码 | JPEG **质量 92**、**4:4:4**、baseline、优化 Huffman |
| 色彩 | 嵌入 8-bit **sRGB IEC61966-2.1 ICC**；源为 sRGB 时不做转换，发现 ICC/AdobeRGB 标记时转换 |
| 锐化 | 只作用于亮度的轻微 USM（0.8 px / 55% / 阈值 3） |
| 元数据 | 清除 EXIF/GPS/XMP，避免方向错乱和位置泄露 |
| 体积 | 16 张测试片：**0.31–1.21 MB/张**，合计 10.71 MB |
| 输出 | 源文件夹旁的 **`select/`** 下 `<原名>.jpg`；原文件不动 |

每张写完后都会重新打开校验：尺寸、ICC、4:4:4、baseline JPEG、无 EXIF。命令行会提示提取异常，可选输出 JSON 报告和联系表（contact sheet）方便挑片。

**已验证：** 74 个导出器测试（合成 ARW/DNG/NEF/CR2/PEF 样本）、Node 插件/仓库测试，以及 16 张 Sony A7R V 实拍回归——输出与参考版本 **SHA-256 逐字节一致**（16/16，0 失败）。发布时还验证了：干净 profile 的 DSH tarball 安装、`--dump-config` 挂载、skill 加载时显示 base directory，以及 `npx skills add ... --list` 发现（找到 1 个 skill：`raw-to-social`）。

## 安装

### 1. 作为 DSH skill 插件（推荐）

```sh
dsh plugin --profile web add github:TAKAKI753-alone/raw-to-social
```

或使用预构建的 Release 包（不需要 git，也没有构建步骤）：

```sh
dsh plugin --profile web add https://github.com/TAKAKI753-alone/raw-to-social/releases/latest/download/raw-to-social.tgz
```

目前还没有发布到 npm；`dsh-skill-raw-to-social` 这个包名留给后续版本。`github:TAKAKI753-alone/raw-to-social` 也可以从源码安装。

重启 DSH，然后直接说人话即可，例如：*“用 raw-to-social 把 F:\Photos\EastCoast 里我选的 16 张导出成 2048 px 的 JPEG。”* 支持斜杠命令的宿主里也可以用 `/raw-to-social`。

DSH 插件外壳**没有 Node 运行时依赖、没有构建步骤**，通过 `ctx.skills` 注册内置 skill；把 bundle 从 profile 移除即可干净卸载。skill 本身需要 **Python 3.10+、Pillow 和 numpy**（安装见下）。

### 2. 作为普通 skill

适用于 Claude Code、Codex、Gemini CLI、Cursor 或 DSH 的文件系统 skill provider：

```sh
npx skills add https://github.com/TAKAKI753-alone/raw-to-social --skill raw-to-social   # npx skills 需要 Node >= 22.20
# 或直接复制：
cp -r .agents/skills/raw-to-social ~/.dsh/skills/raw-to-social    # DSH
cp -r .agents/skills/raw-to-social ~/.claude/skills/raw-to-social # Claude Code
```

`.claude-plugin/` 是给 `npx skills` CLI 用的元数据；skill 通过 `.agents/skills/` 容器分发（npx 会把它装进对应宿主的 skill 目录），不是走 Claude Code 的插件市场。

只需要 **Python 3.10+、Pillow、numpy**：

```sh
python -m pip install -r assets/raw-to-social/requirements.txt
```

### 3. 从源码运行

```sh
git clone https://github.com/TAKAKI753-alone/raw-to-social
cd raw-to-social
npm test                                  # 插件 + 仓库一致性（Node 22+）
python -m unittest discover -s tests -p "test_*.py" -v   # 导出器测试（Pillow + numpy）
```

## 用法

```sh
# 检查环境与支持格式
python assets/raw-to-social/scripts/raw_to_social.py --check

# 把指定的 16 张导出到源文件夹旁的 select/
python assets/raw-to-social/scripts/raw_to_social.py \
  --input "F:\Photos\EastCoast" \
  --names DSC08928 DSC08929 DSC08930 DSC08943 DSC08944 DSC08979 DSC08983 DSC08984 \
          DSC08989 DSC08991 DSC08992 DSC09003 DSC09007 DSC09010 DSC09014 DSC09019 \
  --out "F:\Photos\EastCoast\select"

# 生成 Instagram 4:5 版本：优先裁掉顶部天空/树冠，保留底部
python assets/raw-to-social/scripts/raw_to_social.py \
  --input "F:\Photos\EastCoast" --names DSC08929 DSC08991 \
  --out "F:\Photos\EastCoast\select-4x5" --aspect 4:5 --crop-anchor bottom
```

常用参数：`--all`、`--dry-run`、`--force`、`--long-edge`、`--quality`、`--sharpen none|light|medium`、`--aspect W:H`、`--crop-anchor center|top|bottom|left|right`、`--report FILE`、`--contact-sheet FILE`、`--contact-sheet-columns N`、`--check`、`--version`。完整参数看 `--help`。

<p align="center"><img src="assets/screenshot-terminal.png" alt="raw-to-social 终端演示：导出 3 张，校验 1365×2048 与 0.63–0.85 MB" width="100%"></p>

> 在 DSH 里，参数交给 skill 来选即可。它会先确认选片和裁切比例，dry-run，再导出；遇到虚焦或重复帧会提示，而不是擅自删片。宿主能显示图片时，它还会检查可选的联系表；如果目标文件夹里已有成品，dry-run 会返回 2，因为这与真实导出的“默认不覆盖”预检一致。

## 平台与裁切

| 平台 | 上传规格 | 裁切 |
| --- | --- | --- |
| 微信（聊天 / 朋友圈） | 1365×2048，3:2 | 不裁；在意画质时发送“原图” |
| 微博 / X / Threads | 1365×2048，3:2 | 不裁 |
| 小红书 | 1536×2048，3:4 | `--aspect 3:4 --crop-anchor bottom`（裁顶部天空/树冠） |
| Instagram 信息流 | 1638×2048，4:5 | `--aspect 4:5 --crop-anchor bottom` |
| Instagram Stories / Reels | 9:16 | 建议在 App 内手动裁切；自动 9:16 风险较高 |

默认的 2048 px 已经高于各平台信息流显示尺寸，能扛过一次平台重编码。2560/4096 多出来的体积平台也会丢掉；1080 会损失放大细节。RAW 原片请留着存档——这份导出是交付格式，不是母版。更详细的平台说明和各图裁切建议见 [`references/platforms.md`](assets/raw-to-social/references/platforms.md)。

## 工作方式

1. 遍历 RAW 的 TIFF IFD 链，逐字节提取其中**最大的有效内嵌 JPEG**（测试用的 Sony A7R V 是 9504×6336、4–9 MB，以横向存储）。
2. 从 RAW EXIF 读取 `Orientation` / `ColorSpace`，把内嵌 JPEG 旋转到正确方向（Orientation 8 → 逆时针 90°），保持 sRGB；若发现内嵌 ICC 或 AdobeRGB 标记，用 LittleCMS 转换。
3. 只有在指定 `--aspect` 时先裁切，然后 Lanczos 缩小到目标长边（默认 2048，不放大）。
4. 做亮度通道 USM，再保存为 baseline、优化 Huffman 的 q92 4:4:4 JPEG，嵌入 sRGB profile，不写 EXIF/GPS。
5. 每张成品重新打开校验尺寸、模式、profile、色度采样、baseline 标记和元数据。

### 为什么用相机内嵌 JPEG 而不是 RAW 解码？

16 张测试片的相机内嵌全分辨率 JPEG 是相机自己的成像结果：与内嵌 1616×1080 预览一致（ΔE76 平均 ≈ 1.6，最大 2.4），并且完整保留 9504×6336 画幅。对 DSC08928 而言，用 Microsoft Raw Image Decoder（WIC）独立解码出来的画面略偏冷、偏平（整图 ΔE76 ≈ 5.4），还需要裁掉左 32、右 28、上下各 20 px 的边。缩到 2048 px 后，相机 JPEG 的 4:2:2 压缩和全分辨率微细节差异已不可见，而它的色彩和影调正是摄影师的机内选择。如果你需要恢复高光或自定义 RAW 冲印，这条路故意不适合你。

## 安全与限制

- **不联网、不要账号、不上传**。脚本只读 RAW，写 JPEG 以及可选的报告和联系表。
- **绝不修改原文件**。输出已存在时默认中止，除非用户确认 `--force`。
- **默认清除元数据**，包括 GPS 和机身序列号，便于安全分享；不写版权/作者字段。
- **Sony ARW 已测试**。带全分辨率内嵌 JPEG 的 TIFF 系 RAW（DNG/NEF/CR2/PEF）尽力支持；若最大内嵌 JPEG 只是预览尺寸，脚本会警告。CR3、RAF 以及没有全尺寸内嵌 JPEG 的格式不支持。
- **不做高光恢复、HDR、AI 放大、主体识别裁切**。相机 JPEG 里接近过曝的天空依然过曝，暗部也保持原样。4:5/3:4 是固定比例裁切，需要检查。
- **不擅自删片**。虚焦或重复的帧只提示，不删除。

## 相机兼容性

已测试 **Sony ILCE-7RM5（A7R V）** + FE 70-200mm F2.8 GM OSS II，16 张精选片，61 MP，内嵌 JPEG 9504×6336。其他带全尺寸内嵌 JPEG 的 Sony ARW 机身应该同理；其他 TIFF 系品牌为尽力支持。如果内嵌 JPEG 只是预览，工具会警告；请改用真正的 RAW 冲印软件。

## 项目结构

```
raw-to-social/
├─ assets/raw-to-social/        # 正式 skill：SKILL.md、scripts、references
├─ .agents/skills/raw-to-social/# 同一份 skill 包，给普通 SKILL.md 宿主用
├─ lib/index.js                 # DSH 插件：在 ctx.skills 上注册 skill
├─ cordis.patch.yml             # bundle 组合层
├─ scripts/                     # 同步/检查/设置 owner + 素材生成
├─ tests/                       # Node 插件测试 + Python 导出器测试
├─ market/                      # 可直接提交的市场元数据
├─ PUBLISHING.md                # 上架渠道与步骤
└─ screenshots.json             # 商店截图清单
```

## 市场

`raw-to-social` 同时按 DSH 生态打包：DSH skill 插件（`dsh.bundle`）、普通 `SKILL.md` 包，以及给 skills CLI 用的 `.claude-plugin` 元数据。主要社区渠道——awesome-dsh-plugin（dshmarket 应用与 dshmarket.com 的上游精选列表）、2BingLing/dsh-market（dsh.market），以及按 topic 自动扫描的市场——都写在 [`PUBLISHING.md`](PUBLISHING.md) 里，[`market/`](market/) 里有可直接复制的条目和提交文案。

## 致谢

来自一套真实的 Sony A7R V + FE 70-200mm F2.8 GM II 工作流；16 张回归测试片（新加坡东海岸公园）就是用后来变成这个 skill 的管线导出的。skill、CLI 和文档采用 MIT 许可；测试照片不包含在仓库里。

## 许可证

[MIT](LICENSE) © 2026 raw-to-social contributors
