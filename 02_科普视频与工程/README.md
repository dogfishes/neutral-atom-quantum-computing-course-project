# 02_科普视频与工程

本目录收录 **S126-R 中性原子量子计算机** 阶段Ⅴ中文三维科普汇报视频的全部轻量交付件与可编辑工程源文件（`阶段 IV-H 逻辑重构版`，全部物理数值与 `IV-G / R9` 100% 一致）。

## 一、成片下载（GitHub Releases）

因单文件体积超过 GitHub 普通仓库 `100 MB` 上限，两份 1080p24 成片 MP4 放置于本仓库 **[GitHub Releases](https://github.com/dogfishes/neutral-atom-quantum-computing-course-project/releases/latest)** 中：

| 文件 | 规格 | 体积 | SHA-256 前 12 位 |
| --- | --- | :---: | :---: |
| `S126-R_Video_1080p24_HardSub_Final.mp4` | 1920×1080 · 24 fps · H.264/AAC · 823.19 s（13.72 min） | 121.17 MB | `453906727DB6` |
| `S126-R_Video_1080p24_NoSub_Master.mp4` | 1920×1080 · 24 fps · H.264/AAC · 823.19 s（13.72 min） | 117.21 MB | `BB1299EA9B02` |

> 配音使用本机免费 `edge-tts`（`zh-CN-YunyangNeural`），全片 126 条字幕与 [旁白定稿_v2.md](旁白定稿_v2.md) 100% 逐字一致。

## 二、本目录内容

- [S126-R_中文字幕.srt](S126-R_中文字幕.srt) — 最终版逐字中文字幕（126 条）
- [旁白定稿_v2.md](旁白定稿_v2.md) — 最终版旁白全文
- [工程与复现清单.md](工程与复现清单.md) — 工具版本、SHA-256 指纹与复现命令
- [音画与素材许可声明.md](音画与素材许可声明.md) — 配音、字体、软件与科学诚实声明
- `blend/` — 7 个可编辑 Blender 5.3.1 工作副本（已去除 `.blend1` 备份）
- `scripts/` — 41 个 Python 制作脚本与 2 个 JSON 配置（Manim CE 0.22.1 / Blender / TTS / 合成脚本，已去除 `__pycache__`）

> 如需重新渲染整部成片，请在对应目录下按 [工程与复现清单.md](工程与复现清单.md) 准备 Blender、Manim CE、MiKTeX、FFmpeg 及原始输出目录。
