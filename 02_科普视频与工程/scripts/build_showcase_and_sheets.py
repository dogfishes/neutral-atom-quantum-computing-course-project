import os
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFont

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
OUT_DIR = os.path.join(V_DIR, "视觉标杆")
MEDIA_DIR = os.path.join(OUT_DIR, "_manim_media")

# 1. Copy Clip 2 from Manim media dir
clip2_src = os.path.join(MEDIA_DIR, "videos", "manim_sample_C_trap_verlet", "720p24", "clip_2_trap_verlet_720p.mp4")
clip2_dst = os.path.join(OUT_DIR, "clip_2_trap_verlet_720p.mp4")
if os.path.exists(clip2_src):
    shutil.copy2(clip2_src, clip2_dst)
    print("Copied Clip 2:", os.path.getsize(clip2_dst), "bytes")

c1 = os.path.join(OUT_DIR, "clip_1_micro_motion_720p.mp4")
c2 = os.path.join(OUT_DIR, "clip_2_trap_verlet_720p.mp4")
c3 = os.path.join(OUT_DIR, "clip_3_qec_chart_720p.mp4")

for p in (c1, c2, c3):
    assert os.path.exists(p), f"Missing clip: {p}"

# 2. Concatenate showcase with 0.4 s pure-black breather segments
black_mp4 = os.path.join(OUT_DIR, "_black_0p4s.mp4")
subprocess.run([
    "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=1280x720:r=24:d=0.4",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "fast",
    black_mp4,
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# Re-encode clips to identical timebase/SAR/pix_fmt in concat filter for glitch-free playback
showcase = os.path.join(OUT_DIR, "motion_showcase_720p.mp4")
cmd = [
    "ffmpeg", "-y",
    "-i", c1, "-i", black_mp4, "-i", c2, "-i", black_mp4, "-i", c3,
    "-filter_complex",
    "[0:v]scale=1280:720,setsar=1,fps=24,format=yuv420p[v0];"
    "[1:v]scale=1280:720,setsar=1,fps=24,format=yuv420p[v1];"
    "[2:v]scale=1280:720,setsar=1,fps=24,format=yuv420p[v2];"
    "[3:v]scale=1280:720,setsar=1,fps=24,format=yuv420p[v3];"
    "[4:v]scale=1280:720,setsar=1,fps=24,format=yuv420p[v4];"
    "[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[vout]",
    "-map", "[vout]",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
    "-movflags", "+faststart",
    showcase,
]
subprocess.run(cmd, check=True)
print("Saved showcase:", showcase)

# Print ffprobe stats for all 4 MP4s
print("\n=== FFPROBE SUMMARY ===")
for p in (c1, c2, c3, showcase):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,pix_fmt,codec_name,duration",
        "-of", "csv=p=0", p
    ], text=True).strip()
    sz_kb = os.path.getsize(p) / 1024.0
    print(f"  {os.path.basename(p):32s} | {out:42s} | {sz_kb:7.1f} KB")

# 3. Build 2x2 contact sheet of the 4 1080p samples
samples = [
    ("A · 宏观硬件标注", os.path.join(OUT_DIR, "sample_A_macro_callout.png")),
    ("B · 微观跨块光镊", os.path.join(OUT_DIR, "sample_B_micro_motion.png")),
    ("C · 高斯阱 + Verlet", os.path.join(OUT_DIR, "sample_C_trap_verlet.png")),
    ("D · 纠错成对成绩单", os.path.join(OUT_DIR, "sample_D_qec_scorecard.png")),
]
tw, th = 960, 540
gap = 16
hdr_h = 36
sheet_s = Image.new("RGB", (tw * 2 + gap * 3, (th + hdr_h) * 2 + gap * 3), (10, 12, 16))
ds = ImageDraw.Draw(sheet_s)
font_lbl = ImageFont.truetype(r"C:\Windows\Fonts\Noto Sans SC Medium (TrueType).otf", 20)
for idx, (label, sp) in enumerate(samples):
    col = idx % 2
    row = idx // 2
    x0 = gap + col * (tw + gap)
    y0 = gap + row * (th + hdr_h + gap)
    ds.text((x0 + 6, y0 + 6), label, font=font_lbl, fill=(226, 222, 214))
    im = Image.open(sp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    sheet_s.paste(im, (x0, y0 + hdr_h))
cs_samples_path = os.path.join(OUT_DIR, "contact_sheet_samples.png")
sheet_s.save(cs_samples_path)
print("Saved:", cs_samples_path)

# 4. Build 3x4 motion contact sheet (4 frames per clip)
clip_specs = [
    ("Clip 1 · 微观跨块光镊（4.5 s）", c1, [0.3, 1.3, 2.05, 3.6]),
    ("Clip 2 · 高斯阱 + Verlet（6.0 s）", c2, [0.5, 2.1, 3.9, 5.4]),
    ("Clip 3 · 纠错图表生长（4.0 s）", c3, [0.55, 1.35, 2.55, 3.7]),
]
mtw, mth = 480, 270
mgap = 12
mhdr_h = 30
sheet_m = Image.new("RGB", (mtw * 4 + mgap * 5, (mth + mhdr_h) * 3 + mgap * 4), (10, 12, 16))
dm = ImageDraw.Draw(sheet_m)
font_m = ImageFont.truetype(r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf", 17)
tmp_f = os.path.join(OUT_DIR, "_tmp_frame.png")
for r_idx, (label, mp4_p, times) in enumerate(clip_specs):
    y0 = mgap + r_idx * (mth + mhdr_h + mgap)
    dm.text((mgap + 4, y0 + 5), label, font=font_m, fill=(215, 212, 206))
    for c_idx, t_sec in enumerate(times):
        subprocess.run([
            "ffmpeg", "-y", "-ss", f"{t_sec:.2f}", "-i", mp4_p,
            "-frames:v", "1", "-q:v", "2", tmp_f
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        im = Image.open(tmp_f).convert("RGB").resize((mtw, mth), Image.Resampling.LANCZOS)
        x0 = mgap + c_idx * (mtw + mgap)
        sheet_m.paste(im, (x0, y0 + mhdr_h))
        dm.text((x0 + 8, y0 + mhdr_h + 6), f"t={t_sec:.2f}s", font=font_m, fill=(201, 164, 107))
if os.path.exists(tmp_f):
    os.remove(tmp_f)
cs_motion_path = os.path.join(OUT_DIR, "contact_sheet_motion.png")
sheet_m.save(cs_motion_path)
print("Saved:", cs_motion_path)
