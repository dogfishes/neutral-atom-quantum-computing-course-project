"""
Step 4: Master assembly, styled borderless subtitle burn-in, ffprobe verification,
and multi-page QC contact sheets sampling EVERY segment (from the hard-subbed master!).
"""
import hashlib
import json
import os
import re
import subprocess
import math
from PIL import Image, ImageDraw, ImageFont

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
TIMINGS_PATH = os.path.join(V_DIR, "audio", "timings_v2.json")
WAV_PATH = os.path.join(V_DIR, "audio", "narration_v2_full.wav")
SRT_PATH = os.path.join(V_DIR, "预剪", "subtitles_v2.srt")
COMP_DIR = os.path.join(V_DIR, "renders_comp")
DELIV_DIR = os.path.join(V_DIR, "交付")
PRE_DIR = os.path.join(V_DIR, "预剪")
os.makedirs(DELIV_DIR, exist_ok=True)
os.makedirs(PRE_DIR, exist_ok=True)

SEG_ORDER = ["P1", "P2", "P3A", "P3B-1", "P3B-2", "P3B-3", "P3B-4", "P4A", "P4B", "P5", "P6-1", "P6-2"]
CLEAN_MP4 = os.path.join(DELIV_DIR, "S126-R_科普成片_1080p24_无字幕母版.mp4")
HARDSUB_MP4 = os.path.join(DELIV_DIR, "S126-R_科普成片_1080p24_硬字幕成片.mp4")
ASS_PATH = os.path.join(PRE_DIR, "subtitles_v2_cinema.ass")
FONT_REG = r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf"


def srt_time_to_ass(ts):
    # HH:MM:SS,mmm -> H:MM:SS.cc
    hh, mm, rest = ts.strip().split(":")
    ss, ms = rest.split(",")
    cs = int(round(int(ms) / 10.0))
    if cs == 100:
        cs = 99
    return f"{int(hh)}:{mm}:{ss}.{cs:02d}"


def build_ass_from_srt(srt_path, ass_path):
    """Borderless off-white Noto Sans SC subtitles with subtle dark drop shadow (zero background box)."""
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Noto Sans SC,44,&H00E9EFF2,&H00E9EFF2,&H88000000,&HAA000000,0,0,0,0,100,100,0.5,0,1,1.6,2.2,2,80,80,36,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    raw = open(srt_path, "r", encoding="utf-8").read().strip()
    blocks = re.split(r"\r?\n\r?\n", raw)
    lines = []
    for blk in blocks:
        parts = blk.splitlines()
        if len(parts) < 3:
            continue
        t_line = parts[1]
        m = re.match(r"(\d\d:\d\d:\d\d,\d\d\d)\s*-->\s*(\d\d:\d\d:\d\d,\d\d\d)", t_line)
        if not m:
            continue
        st = srt_time_to_ass(m.group(1))
        en = srt_time_to_ass(m.group(2))
        txt = r"\N".join(parts[2:]).replace("{", r"\{").replace("}", r"\}")
        lines.append(f"Dialogue: 0,{st},{en},Default,,0,0,0,,{txt}")
    with open(ass_path, "w", encoding="utf-8-sig") as f:
        f.write(header + "\n".join(lines) + "\n")
    print(f"Generated ASS ({len(lines)} cues): {ass_path}", flush=True)


def probe_video(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate",
        "-of", "json", path,
    ], text=True)
    return json.loads(out)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def assemble():
    timings = json.load(open(TIMINGS_PATH, "r", encoding="utf-8"))
    concat_txt = os.path.join(PRE_DIR, "concat_final.txt")
    norm_paths = []
    print("=== Checking 12 segment clips against timings_v2.json ===")
    for sid in SEG_ORDER:
        seg_mp4 = os.path.join(COMP_DIR, f"seg_{sid}.mp4")
        if not os.path.exists(seg_mp4):
            raise FileNotFoundError(f"Missing segment clip: {seg_mp4}")
        target_dur = timings["segments"][sid]["slot_dur"]
        info = probe_video(seg_mp4)
        vs = [s for s in info["streams"] if s["codec_type"] == "video"][0]
        cur_dur = float(info["format"]["duration"])
        print(f"  {sid:6s}: {vs['width']}x{vs['height']} @ {vs['r_frame_rate']} | dur={cur_dur:6.2f}s (target {target_dur:6.2f}s, delta={cur_dur-target_dur:+.3f}s)")
        # Re-normalize strictly to exact target slot_dur with clean 0.18s black fade-in/out & yuv420p 24fps
        norm_p = os.path.join(PRE_DIR, f"_norm_{sid}.mp4")
        fade_out_st = max(0.0, target_dur - 0.18)
        vf = f"scale=1920:1080:flags=lanczos,fps=24,tpad=stop_mode=clone:stop_duration=2,trim=duration={target_dur:.4f},setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.16,fade=t=out:st={fade_out_st:.4f}:d=0.18"
        subprocess.run([
            "ffmpeg", "-y", "-i", seg_mp4,
            "-an", "-vf", vf,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
            norm_p,
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        norm_paths.append(norm_p)

    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in norm_paths:
            esc = p.replace("\\", "/").replace("'", "'\\''")
            f.write(f"file '{esc}'\n")

    # 1. Clean master (video concat + final WAV -> AAC 192k 48kHz)
    print("Building clean master:", CLEAN_MP4, flush=True)
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-i", WAV_PATH,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        CLEAN_MP4,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 2. Hard-subbed master (styled borderless ASS directly from verbatim SRT)
    build_ass_from_srt(SRT_PATH, ASS_PATH)
    ass_esc = ASS_PATH.replace("\\", "/").replace(":", r"\:")
    print("Building hard-subbed master:", HARDSUB_MP4, flush=True)
    subprocess.run([
        "ffmpeg", "-y",
        "-i", CLEAN_MP4,
        "-vf", f"subtitles='{ass_esc}'",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
        "-c:a", "copy",
        "-movflags", "+faststart",
        HARDSUB_MP4,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Cleanup temp norm files
    for p in norm_paths:
        if os.path.exists(p):
            os.remove(p)

    # 3. Verify BOTH masters via ffprobe
    for label, mp4 in [("CLEAN", CLEAN_MP4), ("HARDSUB", HARDSUB_MP4)]:
        info = probe_video(mp4)
        dur = float(info["format"]["duration"])
        sz_mb = int(info["format"]["size"]) / (1024 * 1024)
        vs = [s for s in info["streams"] if s["codec_type"] == "video"][0]
        aus = [s for s in info["streams"] if s["codec_type"] == "audio"][0]
        print(f"[{label}] {vs['width']}x{vs['height']} {vs['r_frame_rate']} {vs['pix_fmt']} | audio={aus['codec_name']} {aus['sample_rate']}Hz | dur={dur:.2f}s ({dur/60:.2f} min) | {sz_mb:.1f} MB | SHA256={sha256_file(mp4)[:12]}", flush=True)
        assert dur <= 840.0, f"Exceeded 14.0 min cap: {dur}"

    # 4. Copy verified SRT to delivery folder
    srt_dst = os.path.join(DELIV_DIR, "S126-R_中文字幕.srt")
    open(srt_dst, "wb").write(open(SRT_PATH, "rb").read())

    # 5. Generate 3-page QC contact sheets from HARDSUB_MP4 (3 frames per segment + end card = 39 frames!)
    samples = []
    for sid in SEG_ORDER:
        sr = timings["segments"][sid]
        s0, s1 = sr["slot_start"], sr["slot_end"]
        d = s1 - s0
        if sid == "P6-2":
            fracs = [0.18, 0.42, 0.68, 0.92]  # incl. table, deep-dive 1, deep-dive 2, end card!
        else:
            fracs = [0.18, 0.52, 0.84]
        for fr in fracs:
            t_s = s0 + d * fr
            samples.append((sid, t_s))

    tw, th = 640, 360
    font_lbl = ImageFont.truetype(FONT_REG, 18)
    per_page = 13 if len(samples) > 36 else 12
    page_groups = [samples[0:12], samples[12:24], samples[24:]]
    for p_idx, grp in enumerate(page_groups, 1):
        cols = 3
        rows = math.ceil(len(grp) / cols)
        sheet = Image.new("RGB", (cols * tw, rows * th), (12, 14, 18))
        draw = ImageDraw.Draw(sheet)
        for k, (sid, t_s) in enumerate(grp):
            tmp_png = os.path.join(PRE_DIR, f"_qc_tmp_{p_idx}_{k}.png")
            subprocess.run([
                "ffmpeg", "-y", "-ss", f"{t_s:.2f}", "-i", HARDSUB_MP4,
                "-frames:v", "1", "-vf", f"scale={tw}:{th}", tmp_png,
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            im = Image.open(tmp_png).convert("RGB")
            r, c = divmod(k, cols)
            sheet.paste(im, (c * tw, r * th))
            draw.rectangle([c * tw + 6, r * th + 6, c * tw + 188, r * th + 34], fill=(0, 0, 0))
            draw.text((c * tw + 12, r * th + 9), f"{sid}  {t_s:6.1f}s", font=font_lbl, fill=(236, 233, 226))
            if os.path.exists(tmp_png):
                os.remove(tmp_png)
        out_sh = os.path.join(PRE_DIR, f"qc_sheet_{p_idx}.png")
        sheet.save(out_sh)
        print(f"Saved QC sheet: {out_sh} ({len(grp)} frames)", flush=True)


if __name__ == "__main__":
    assemble()
