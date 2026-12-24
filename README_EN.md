# S126-R Neutral-Atom Quantum Computer | Optics Seminar Course Project

[中文](README.md) | **English**

This repository contains the final deliverables for the **Optics Seminar (`光学讨论班`, Sep–Dec 2026)** course design and numerical study of the **S126-R (126-site target array) neutral-atom quantum computer**. It covers architecture freezing, physical modeling, bill-of-materials (BOM) and budget accounting, layered simulation benchmarks, interactive 3D models, and a Chinese 3D science-communication video project.

> **Baseline Version**: `Stage IV-H Logic-Refactored Edition (based on IV-G / R9)` + Stage V 3D video (Dec 2026)  
> **Scientific Honesty Notice**: S126-R is a **course design and numerical study**; its engineering design is frozen, **no physical machine has been built**, and all documents inside the repository are primarily in Chinese. The 3D renders, optical axes, and atomic animations are pedagogical visualizations or layered-model simulations—they do not represent experimental photographs or achieved fault-tolerant universal quantum computation. All prices are historical reference estimates (excluding tax, shipping, and facility modifications), and actual hardware performance remains subject to the four experimental verifications detailed in the main report.

---

## Quick Access

| Module | Description | Direct Links |
| --- | --- | --- |
| **1. Main Report PDF (34 pp)** | Full architecture, M1–M3 goals, single-atom lifecycle, layered simulations, QEC benchmarks, T-gate study, and 4 experimental verifications | [S126-R_主报告_IV-H.pdf](01_研究报告/S126-R_主报告_IV-H.pdf) |
| **2. Technical Appendix PDF (10 pp)** | Equations, ledger reconciliation rules, step-size convergence tests, reproduction guide, and references | [S126-R_技术附录_IV-H.pdf](01_研究报告/S126-R_技术附录_IV-H.pdf) |
| **3. Research History & Evolution (6 pp)** | Goal refinement, candidate route evolution, selection rationale, and key course-correction reflections | [S126-R_研究历程与架构演化_IV-H.pdf](01_研究报告/S126-R_研究历程与架构演化_IV-H.pdf) |
| **4. Final 3D Video (13.72 min)** | 1080p24 Chinese 3D explainer video (MP4 files hosted on **GitHub Releases**; subtitles, script, and full project source in repo) | [Download on Releases](https://github.com/dogfishes/neutral-atom-quantum-computing-course-project/releases/latest) · [02_科普视频与工程/](02_科普视频与工程/README.md) · [Chinese SRT Subtitles](02_科普视频与工程/S126-R_中文字幕.srt) |
| **5. Key Research Results (01–07)** | Research path, architecture evolution, evaluation framework, final hardware, simulation boundaries, diagrams, and AI-collaboration reflections | [See navigation below](#key-research-results) |
| **6. BOM, Budget & Review** | Unified T74 410-item BOM (`2,458,899.61 USD`), 82-item review list, budget breakdown, coordinates, and offline lookup tool | [BOM CSV](04_三维模型与器件检索/仪器与预算/器件清单.csv) · [Offline Lookup HTML](04_三维模型与器件检索/仪器与预算/器件检索.html) · [Review List (82 rows)](04_三维模型与器件检索/仪器与预算/需复核器件.csv) · [Budget Summary](04_三维模型与器件检索/仪器与预算/分项预算.csv) · [Assembly Coordinates](04_三维模型与器件检索/仪器与预算/装配坐标.csv) · [Custom Parts](04_三维模型与器件检索/仪器与预算/简制与订制.csv) |
| **7. Interactive 3D Models** | Open offline directly in a browser (no internet required), plus Blender scenes and trajectory samples | [Full Machine](04_三维模型与器件检索/三维模型/整机.html) · [Micro Array Stage](04_三维模型与器件检索/三维模型/微观台.html) · [All Model Files](04_三维模型与器件检索/三维模型/) |
| **8. Editable Sources & Supporting Files** | Report LaTeX sources, video `blend/` + `scripts/`, assembly drawings, frozen audit tables, and core design notes | [LaTeX Sources](01_研究报告/LaTeX源码/) · [Supporting Files](05_支撑资料/) |

---

## Key Research Results

- [01 · Research Path & Goal Evolution](03_重点研究成果/01_研究路径与目标演化.md) — Why the scope narrowed and how the legacy three-layer criteria map to the current framing
- [02 · Candidate Architectures & Trade-offs](03_重点研究成果/02_候选架构与技术演化.md) — Six candidate mechanisms, late-stage route comparisons, and why S was selected
- [03 · M1–M3 & Four-Factor Evaluation](03_重点研究成果/03_M1至M3与四因素评估.md) — Current three goal levels and the four-factor trade-off methodology
- [04 · Final Architecture & Instruments](03_重点研究成果/04_最终架构与仪器.md) — Frozen architecture overview, hardware links, and four required experimental verifications
- [05 · Physics Calculations & Simulation Boundaries](03_重点研究成果/05_物理计算与数值仿真.md) — Module-level assumptions, parameter replacement table, and coverage matrix
- [06 · Selected Diagrams](03_重点研究成果/06_精选图谱.md) — Key Mermaid workflow charts (PNG + editable `.mmd` sources) and microwave assembly figure
- [07 · Research Notes & AI Collaboration](03_重点研究成果/07_研究建议与AI协作.md) — Curated lessons learned and collaboration workflow notes

---

## Repository Structure

```text
.
├── README.md                        # Chinese entry page (default)
├── README_EN.md                     # English entry page (this file)
├── .gitignore                       # Excludes local staging assets and build/edit caches
├── 01_研究报告/
│   ├── S126-R_主报告_IV-H.pdf
│   ├── S126-R_技术附录_IV-H.pdf
│   ├── S126-R_研究历程与架构演化_IV-H.pdf
│   ├── 版本指纹.sha256
│   └── LaTeX源码/                   # Editable LaTeX sources (build caches stripped)
├── 02_科普视频与工程/
│   ├── README.md                    # Video specs & Releases download notes
│   ├── S126-R_中文字幕.srt
│   ├── 旁白定稿_v2.md
│   ├── 工程与复现清单.md
│   ├── 音画与素材许可声明.md
│   ├── blend/                       # 7 editable Blender 5.3.1 working scenes
│   └── scripts/                     # 41 Python production scripts + 2 JSON configs
├── 03_重点研究成果/                 # 7 flattened summary notes (01–07.md, zero dead links)
├── 04_三维模型与器件检索/           # Offline HTML models, Blender files & full BOM/budget tables
│   ├── 三维模型/                    # 整机.html / 微观台.html / .blend / trajectory samples
│   ├── 仪器与预算/                  # Unified T74 BOM / 82-item review / lookup HTML / coordinates & budgets
│   ├── 报告取数/                    # Input provenance / data dictionary / logical T audit
│   └── 复现指南.md
└── 05_支撑资料/                     # Curated essential supporting artifacts
    ├── 装配与器件/                  # 正式装配图.pdf / 微波装配.png / checks.txt
    ├── 精选图谱原图与源码/          # 052–066 PNG & Mermaid .mmd sources
    ├── 冻结审计/                    # 仿真覆盖导航.csv / 冻结索引.json
    ├── 设计与复算说明/              # 17 core subsystem design & boundary notes
    └── 代表性脚本/                  # 5 representative Python scripts + README
```

---

## Large Files & Reproduction

Because they exceed GitHub's standard `100 MB` file limit (or bundle many archival slices), the following 3 assets are distributed via **[GitHub Releases](https://github.com/dogfishes/neutral-atom-quantum-computing-course-project/releases/latest)** (recommended tag `v1.0`):

| File | Size | SHA-256 (first 12) | Description |
| --- | :---: | :---: | --- |
| `S126-R_Video_1080p24_HardSub_Final.mp4` | 121.17 MB | `453906727DB6` | Final video with burned-in Chinese subtitles (recommended) |
| `S126-R_Video_1080p24_NoSub_Master.mp4` | 117.21 MB | `BB1299EA9B02` | Clean master without subtitles (pair with `02_科普视频与工程/S126-R_中文字幕.srt`) |
| `S126-R_Electronic_Attachments_IV-F.zip` | 70.44 MB | `008CD8A3E23B` | Full reproduction archive (1,957 files, one-click `复算.py` & archival slices) |

> After extracting `S126-R_Electronic_Attachments_IV-F.zip`, follow [复现指南.md](04_三维模型与器件检索/复现指南.md) and run `python -B -X utf8 复算.py` to verify the core report tables and checksums. For the video pipeline, see [工程与复现清单.md](02_科普视频与工程/工程与复现清单.md).

---

## Acknowledgments & AI Assistance

This project was directed and reviewed by the course author, covering topic selection, goal definition, physical validation criteria, version control, and final acceptance. **GPT** and **Gemini (Antigravity)** were used as AI collaboration tools to assist with literature/archive synthesis, numerical scripts, report editing and typesetting, 3D scene preparation, and video production. Reflections and lessons learned from this collaboration are documented in [07 · Research Notes & AI Collaboration](03_重点研究成果/07_研究建议与AI协作.md).
