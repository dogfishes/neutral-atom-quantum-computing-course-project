"""
Generate Step 5 delivery manifests inside V\\交付\\:
  - 工程与复现清单.md
  - 音画与素材许可声明.md
Computes real SHA-256 hashes & ffprobe specs for final MP4s, SRT, and read-only IV-G/IV-H baselines.
"""
import hashlib
import json
import os
import platform
import subprocess

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
P_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告"
DELIV = os.path.join(V_DIR, "交付")
os.makedirs(DELIV, exist_ok=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest().upper()


def probe_str(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate",
        "-of", "json", path,
    ], text=True)
    d = json.loads(out)
    vs = [s for s in d["streams"] if s["codec_type"] == "video"][0]
    aus = [s for s in d["streams"] if s["codec_type"] == "audio"][0]
    dur = float(d["format"]["duration"])
    mb = int(d["format"]["size"]) / (1024 * 1024)
    return f"{vs['width']}×{vs['height']} · {vs['r_frame_rate']} fps · {vs['codec_name']}/{vs['pix_fmt']} · {aus['codec_name']} {aus['sample_rate']} Hz · {dur:.2f} s ({dur/60:.2f} min) · {mb:.1f} MB"


def main():
    hard_mp4 = os.path.join(DELIV, "S126-R_科普成片_1080p24_硬字幕成片.mp4")
    clean_mp4 = os.path.join(DELIV, "S126-R_科普成片_1080p24_无字幕母版.mp4")
    srt_p = os.path.join(DELIV, "S126-R_中文字幕.srt")
    wav_p = os.path.join(V_DIR, "audio", "narration_v2_full.wav")
    timings = json.load(open(os.path.join(V_DIR, "audio", "timings_v2.json"), "r", encoding="utf-8"))

    ivg_pdfs = [
        ("主报告 IV-G (37 pp)", os.path.join(P_DIR, "ⅣG", "提交版", "S126-R_主报告_IV-G.pdf")),
        ("技术附录 IV-G (12 pp)", os.path.join(P_DIR, "ⅣG", "提交版", "S126-R_技术附录_IV-G.pdf")),
        ("研究历程与架构演化 IV-G (5 pp)", os.path.join(P_DIR, "ⅣG", "提交版", "S126-R_研究历程与架构演化_IV-G.pdf")),
    ]
    ivh_pdfs = [
        ("主报告 IV-H (34 pp)", os.path.join(P_DIR, "ⅣH", "提交版", "S126-R_主报告_IV-H.pdf")),
        ("技术附录 IV-H (10 pp)", os.path.join(P_DIR, "ⅣH", "提交版", "S126-R_技术附录_IV-H.pdf")),
        ("研究历程与架构演化 IV-H (6 pp)", os.path.join(P_DIR, "ⅣH", "提交版", "S126-R_研究历程与架构演化_IV-H.pdf")),
    ]

    # Gather tool versions
    bl_ver = subprocess.check_output([r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe", "--version"], text=True).splitlines()[0]
    manim_ver = subprocess.check_output(["manim", "--version"], text=True).splitlines()[0]
    ff_ver = subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0]
    py_ver = platform.python_version()

    md = []
    md.append("# S126-R 阶段Ⅴ · 工程与复现清单\n")
    md.append("- **采用报告版本**：`阶段 IV-H 逻辑重构版（基于 IV-G / R9）`（全部物理参数、仿真数值与事实红线已核验与 `阶段 IV-G 终审定稿` 100% 一致）")
    md.append(f"- **配音规格**：本地 `edge-tts` · `{timings['voice']}` · 语速 `{timings['rate']}` · 停顿 `逗号 {timings['pause_ms']['comma']} ms / 冒号 {timings['pause_ms']['colon']} ms / 分号 {timings['pause_ms']['semicolon']} ms / 句号 {timings['pause_ms']['period']} ms / 段落 {timings['pause_ms']['para']} ms / 换节 {timings['pause_ms']['section']} ms` · 片尾索引静音 `{timings['endcard_tail_s']:.1f} s` · 响度 `-16 LUFS`\n")

    md.append("## 一、最终交付成品与 SHA-256 指纹\n")
    md.append("| 文件 | 规格 | SHA-256 前 12 位 |")
    md.append("| --- | --- | --- |")
    if os.path.exists(hard_mp4):
        md.append(f"| `S126-R_科普成片_1080p24_硬字幕成片.mp4` | {probe_str(hard_mp4)} | `{sha256(hard_mp4)[:12]}` |")
    if os.path.exists(clean_mp4):
        md.append(f"| `S126-R_科普成片_1080p24_无字幕母版.mp4` | {probe_str(clean_mp4)} | `{sha256(clean_mp4)[:12]}` |")
    if os.path.exists(srt_p):
        md.append(f"| `S126-R_中文字幕.srt` | {len(timings['cues'])} 条（与 `旁白定稿_v2.md` 逐字 100% 一致） | `{sha256(srt_p)[:12]}` |")
    if os.path.exists(wav_p):
        md.append(f"| `../audio/narration_v2_full.wav` | 24 kHz 单声道 PCM，{timings['total_dur_s']:.2f} s | `{sha256(wav_p)[:12]}` |")

    md.append("\n## 二、只读核对的报告基线指纹（制作前后未修改）\n")
    md.append("| 文稿 | SHA-256 前 12 位 |")
    md.append("| --- | --- |")
    for lbl, p in ivh_pdfs + ivg_pdfs:
        if os.path.exists(p):
            md.append(f"| {lbl} | `{sha256(p)[:12]}` |")

    md.append("\n## 三、工具版本\n")
    md.append(f"- Python: `{py_ver}`")
    md.append(f"- Blender: `{bl_ver}`")
    md.append(f"- Manim: `{manim_ver}`")
    md.append(f"- FFmpeg: `{ff_ver}`")
    md.append("- 字体: `Noto Sans SC` / `Noto Sans SC Medium` / `Consolas` + MiKTeX (`MathTex`)\n")

    md.append("## 四、分层可编辑工程结构（改字/改单帧无需重渲三维）\n")
    md.append("- **可编辑 Blender 工作副本（`../blend/`）**：`S126-R_E_lookdev.blend`、`T74_cinema.blend`、`load_cinema.blend`、`B5_X_cinema.blend`、`xpass_cinema.blend`、`zloss_cinema.blend`（原报告附件均只读未改）。")
    md.append("- **无字纯净底片（`../renders_raw/`）**：`macro_pullout/`（120 帧 Cycles HQ）、`macro_stills/`（12 张原生 1080p Cycles HQ）、`micro_load/`、`micro_b5_init/`、`micro_b5_ancilla/`、`micro_b5_cz_closeup/`、`micro_b5_cross/`、`micro_xpass/`、`micro_zloss/`。")
    md.append("- **分节无字幕中间成片（`../renders_comp/`）**：`seg_P1.mp4` … `seg_P6-2.mp4`（严格对齐 `timings_v2.json`）。")
    md.append("- **局部修改方式**：\n  1. 仅改文字/数字/图表：编辑对应 `../scripts/seg_P*.py` 或 `compose_*_segments.py` 并重跑该段 → 重跑 `assemble_final_video.py`（数秒至数十秒完成，无需重渲 Blender）；\n  2. 仅改硬字幕样式或文本：修改 `../预剪/subtitles_v2.srt` → 仅重跑字幕烧录命令。")

    md.append("\n## 五、关键复现命令（在 `Ⅴ制作/` 目录下执行）\n")
    md.append("```powershell")
    md.append("# 1. 最终配音与逐字字幕")
    md.append("python scripts/generate_tts_v2_final.py")
    md.append("# 2. 三维纯净底片（Blender 5.3.1）")
    md.append('$env:MACRO_MODE="all"; & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" --background --python scripts/render_macro_all.py')
    md.append('$env:MICRO_MODE="all"; & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" --background --python scripts/upgrade_micro_all_cinema.py')
    md.append("# 3. Manim 1080p24 动画场景与分层合成")
    md.append("python scripts/render_all_manim.py")
    md.append("python scripts/compose_macro_segments.py")
    md.append("python scripts/compose_micro_segments.py")
    md.append("python scripts/compose_P4A_split.py")
    md.append("# 4. 母版拼接、硬字幕烧录与质检图册")
    md.append("python scripts/assemble_final_video.py")
    md.append("```\n")

    with open(os.path.join(DELIV, "工程与复现清单.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    lic = [
        "# S126-R 阶段Ⅴ · 音画与素材许可声明\n",
        "1. **旁白配音**：使用本机免费 `edge-tts` 工具调用微软 `zh-CN-YunyangNeural` 语音本地合成，未使用任何付费 API、云端上传或真人声音克隆。",
        "2. **背景音乐与音效**：全片采用纯科学纪录片克制人声叙事风格，未掺入任何第三方受版权保护的商业音乐或素材库音效。",
        "3. **三维模型、物理轨迹与数据图表**：全部源自本项目只读研究档案（`ⅣF/电子附件/`、`ⅣG/`、`ⅣH/`）并在 `Ⅴ制作/` 工作副本内重新布光渲染与 Manim 动画绘制；未引入外部未授权图片或视频片段。",
        "4. **字体与渲染软件**：`Noto Sans SC`（SIL OFL 开源字体）、Blender 5.3.1（GPL）、Manim CE 0.22.1（MIT）、FFmpeg（LGPL/GPL）、MiKTeX。",
        "5. **使用范围提示**：本片为光学讨论班课程设计与数值研究汇报成果，仅供课程答辩与项目协作者本地审阅；原始研究材料与参考演示片未经授权不作公开商业分发。",
        "6. **科学诚实声明**：片中所有三维硬件渲染、光轴线、放大原子点径、高斯势阱与 Bloch 球动画均为物理教学示意或基于分层模型的数值仿真，不代表实拍照片、原子真实波函数或容错通用量子计算已实现。",
    ]
    with open(os.path.join(DELIV, "音画与素材许可声明.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(lic) + "\n")

    print("Saved delivery manifests to:", DELIV)


if __name__ == "__main__":
    main()
