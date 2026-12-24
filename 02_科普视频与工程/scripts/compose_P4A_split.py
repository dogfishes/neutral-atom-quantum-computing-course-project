"""
Composite real Blender EEVEE micro_xpass (left) vs micro_zloss (right) split-screen
directly into the [P4A_06 .. P4A_08] window of renders_comp/seg_P4A.mp4.
Zero causal-chain splicing: strict vertical divider & clear disclaimer!
"""
import json
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
TIMINGS_PATH = os.path.join(V_DIR, "audio", "timings_v2.json")
RAW_DIR = os.path.join(V_DIR, "renders_raw")
COMP_DIR = os.path.join(V_DIR, "renders_comp")
SRC_P4A = os.path.join(COMP_DIR, "seg_P4A_manim.mp4")
DST_P4A = os.path.join(COMP_DIR, "seg_P4A.mp4")

FONT_REG = r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf"
FONT_MED = r"C:\Windows\Fonts\Noto Sans SC Medium (TrueType).otf"
VERSION_STAMP = "阶段 IV-H 逻辑重构版（基于 IV-G / R9）"

W, H, FPS = 1920, 1080, 24
OFFWHITE = (236, 233, 226)
MUTED = (145, 154, 168)
GOLD = (201, 164, 107)
BLUE = (122, 162, 199)
TERRA = (212, 126, 106)


def fnt(p, s):
    return ImageFont.truetype(p, int(round(s)))


def list_pngs(d):
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".png")) if os.path.isdir(d) else []


def run():
    data = json.load(open(TIMINGS_PATH, "r", encoding="utf-8"))
    seg = data["segments"]["P4A"]
    cues = {c["cue_id"]: (c["start"] - seg["slot_start"], c["end"] - seg["slot_start"])
            for c in data["cues"] if c["seg_id"] == "P4A"}
    t0 = cues["P4A_06"][0] + 0.15
    t1 = cues["P4A_08"][0] - 0.15

    xp = list_pngs(os.path.join(RAW_DIR, "micro_xpass"))
    zl = list_pngs(os.path.join(RAW_DIR, "micro_zloss"))
    if not xp or not zl:
        print("WARN: missing micro_xpass/micro_zloss PNGs; copying manim P4A directly.")
        open(DST_P4A, "wb").write(open(SRC_P4A, "rb").read())
        return

    # Decode SRC_P4A stream frame-by-frame and replace only [t0, t1)
    dec = subprocess.Popen([
        "ffmpeg", "-i", SRC_P4A,
        "-vf", f"scale={W}:{H}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    enc = subprocess.Popen([
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
        "-movflags", "+faststart",
        DST_P4A,
    ], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    fb = W * H * 3
    idx = 0
    while True:
        buf = dec.stdout.read(fb)
        if len(buf) < fb:
            break
        t = idx / FPS
        if t0 <= t < t1:
            u = (t - t0) / max(0.1, t1 - t0)
            ix = min(len(xp) - 1, int(u * (len(xp) - 1)))
            iz = min(len(zl) - 1, int(u * (len(zl) - 1)))
            im_x = Image.open(xp[ix]).convert("RGB").resize((880, 560), Image.Resampling.LANCZOS)
            im_z = Image.open(zl[iz]).convert("RGB").resize((880, 560), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (W, H), (0, 0, 0))
            canvas.paste(im_x, (56, 230))
            canvas.paste(im_z, (984, 230))
            d = ImageDraw.Draw(canvas)
            # Subtle header + strict center divider
            d.text((76, 52), "搬运仿真的两次独立运行（互无因果）", font=fnt(FONT_MED, 36), fill=OFFWHITE)
            d.text((78, 102), "左右为两次独立仿真运行，非同一次实验 · 左例通过，右例 22.032 ms 越界逃逸", font=fnt(FONT_REG, 20), fill=TERRA)
            d.line([(960, 175), (960, 825)], fill=(39, 51, 71), width=2)
            # Panel labels
            d.rectangle([56, 228, 936, 792], outline=(122, 162, 199), width=2)
            d.text((72, 186), "独立运行 A · 顺利完成全部 285 次 CZ", font=fnt(FONT_MED, 24), fill=BLUE)
            d.rectangle([984, 228, 1864, 792], outline=(212, 126, 106), width=2)
            d.text((1000, 186), "独立运行 B · 约 22.032 ms 越界逃逸（CZ 285 → 283）", font=fnt(FONT_MED, 24), fill=TERRA)
            # Bottom note above subtitle safe zone
            d.text((W - 60, H - 140), f"真实 Blender EEVEE 轨迹回放 · 点径放大不代表波函数 · {VERSION_STAMP}",
                   font=fnt(FONT_REG, 15), fill=(125, 134, 148), anchor="ra")
            enc.stdin.write(canvas.tobytes())
        else:
            enc.stdin.write(buf)
        idx += 1

    dec.stdout.close()
    dec.wait()
    enc.stdin.close()
    rc = enc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed rc={rc}")
    print(f"Saved {DST_P4A} ({idx} frames, split window {t0:.2f}..{t1:.2f}s)", flush=True)


if __name__ == "__main__":
    run()
