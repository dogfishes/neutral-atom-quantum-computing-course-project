"""
Compose:
1. Sample A (1920x1080 PNG): Macro hardware callout modeled on teacher Fig 8
   - Zero bottom 11-box rail, zero rounded HUD boxes, thin crisp white leader lines
2. Sample B (1920x1080 PNG): Micro dual-block cross-block move & CZ modeled on teacher Figs 10-11
   - Real Blender EEVEE `raw_b5_f627_1080p.png` (or f605) + subtle optical dashed motion guides + borderless telemetry
3. Clip 1 (1280x720 @ 24 fps MP4, 4.5 s): Continuous Blender EEVEE frames 578..685 + live synced clock & counters
"""
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
OUT_DIR = os.path.join(V_DIR, "视觉标杆")
FRAMES_DIR = os.path.join(OUT_DIR, "frames_clip1")
MACRO_SRC = os.path.join(V_DIR, "试镜", "key_cycles_1080p_f060.png")

FONT_REG = r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf"
FONT_MED = r"C:\Windows\Fonts\Noto Sans SC Medium (TrueType).otf"
FONT_MONO = r"C:\Windows\Fonts\Consolas.ttf"
if not os.path.exists(FONT_MONO):
    FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

# Low-saturation cinema palette
OFFWHITE = (236, 233, 226)
SUBTITLE = (242, 239, 233)
MUTED = (145, 154, 168)
DIM = (104, 112, 126)
GOLD = (201, 164, 107)
BLUE = (122, 162, 199)
TERRA = (212, 134, 110)


def fnt(path, size):
    return ImageFont.truetype(path, int(round(size)))


def draw_text_shadow(draw, xy, text, font, fill, anchor="la", shadow_alpha=185, offset=2):
    x, y = xy
    if shadow_alpha > 0:
        draw.text((x + offset, y + offset), text, font=font,
                  fill=(0, 0, 0, shadow_alpha), anchor=anchor)
    draw.text((x, y), text, font=font, fill=fill + (255,) if len(fill) == 3 else fill, anchor=anchor)


def draw_dashed_line(draw, p0, p1, color_rgba, width=2, dash=14, gap=12):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = (dx * dx + dy * dy) ** 0.5
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    s = 0.0
    while s < dist:
        e = min(dist, s + dash)
        draw.line([(x0 + ux * s, y0 + uy * s), (x0 + ux * e, y0 + uy * e)],
                  fill=color_rgba, width=width)
        s += dash + gap


def apply_cinema_vignette(img_rgb, edge_dark=0.58, bottom_bar_start=0.84, bottom_bar_solid=0.92):
    """Apply subtle cinematic vignette + clean soft dark bottom band for borderless subtitles."""
    arr = np.asarray(img_rgb, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.52)
    ny = (yy - h * 0.48) / (h * 0.56)
    r2 = nx * nx + ny * ny
    vig = 1.0 - np.clip((r2 - 0.35) / 1.35, 0.0, 1.0) ** 1.35 * edge_dark
    # Top-left gentle shadow lift so borderless white title reads cleanly
    tl = np.exp(-(((xx - w * 0.14) / (w * 0.34)) ** 2 + ((yy - h * 0.10) / (h * 0.22)) ** 2))
    vig *= (1.0 - 0.52 * tl)
    # Soft bottom fade to pure black subtitle band
    bf = np.clip((yy / h - bottom_bar_start) / (bottom_bar_solid - bottom_bar_start), 0.0, 1.0)
    bf = bf * bf * (3.0 - 2.0 * bf)
    vig *= (1.0 - bf)
    # Slight rich shadow contrast grade (match teacher Fig 8 filmic density)
    arr = np.clip(arr, 0.0, 1.0) ** 1.08
    arr = arr * vig[..., None]
    return Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def make_sample_A():
    print("Building Sample A (macro hardware callout)...")
    base = Image.open(MACRO_SRC).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    base = apply_cinema_vignette(base, edge_dark=0.62, bottom_bar_start=0.84, bottom_bar_solid=0.925)

    # Render crisp vector/text overlay at 2x supersampling then downsample
    W, H = 3840, 2160
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Top-left borderless title block (zero rounded box, zero bottom 11-box rail!)
    draw_text_shadow(d, (124, 96), "基座 2 · 单 / 双比特门光路", fnt(FONT_MED, 74), OFFWHITE, offset=4)
    draw_text_shadow(d, (124, 198), "局域拉曼门  ·  420 + 1015 nm 里德堡光", fnt(FONT_REG, 44), MUTED, offset=3)

    # Top-right minimal borderless system status (replaces ugly 11-box bottom rail!)
    draw_text_shadow(d, (W - 124, 98), "当前聚焦", fnt(FONT_REG, 36), MUTED, anchor="ra", offset=3)
    draw_text_shadow(d, (W - 124, 146), "功能 04 – 05", fnt(FONT_MED, 58), GOLD, anchor="ra", offset=4)
    draw_text_shadow(d, (W - 124, 224), "整机 3 套基座 · 11 项功能", fnt(FONT_REG, 34), DIM + (235,), anchor="ra", offset=2)

    # Precision leader line 1 -> Quartz science cell (x=805, y=565 in 1080p -> 1610, 1130 in 2x)
    ax1, ay1 = 1620, 1125
    m1x, m1y = 1290, 960
    e1x = 995
    d.line([(ax1, ay1), (m1x, m1y), (e1x, m1y)], fill=(238, 235, 228, 225), width=3)
    d.ellipse((ax1 - 16, ay1 - 16, ax1 + 16, ay1 + 16), outline=(238, 235, 228, 210), width=3)
    d.ellipse((ax1 - 6, ay1 - 6, ax1 + 6, ay1 + 6), fill=(238, 235, 228, 255))
    draw_text_shadow(d, (e1x - 28, m1y - 46), "石英科学腔", fnt(FONT_MED, 54), OFFWHITE, anchor="ra", offset=4)
    draw_text_shadow(d, (e1x - 28, m1y + 16), "超高真空 · 原子阵列区", fnt(FONT_REG, 34), MUTED, anchor="ra", offset=3)

    # Precision leader line 2 -> High-NA objective (x=1045, y=755 in 1080p -> 2090, 1510 in 2x)
    ax2, ay2 = 2085, 1480
    m2x, m2y = 2460, 1345
    e2x = 2765
    d.line([(ax2, ay2), (m2x, m2y), (e2x, m2y)], fill=(238, 235, 228, 225), width=3)
    d.ellipse((ax2 - 16, ay2 - 16, ax2 + 16, ay2 + 16), outline=(238, 235, 228, 210), width=3)
    d.ellipse((ax2 - 6, ay2 - 6, ax2 + 6, ay2 + 6), fill=(238, 235, 228, 255))
    draw_text_shadow(d, (e2x + 28, m2y - 46), "高 NA 显微物镜", fnt(FONT_MED, 54), OFFWHITE, anchor="la", offset=4)
    draw_text_shadow(d, (e2x + 28, m2y + 16), "聚焦双色纠缠光 · 收集荧光", fnt(FONT_REG, 34), MUTED, anchor="la", offset=3)

    # Tiny quiet bottom-right provenance line (no box!)
    draw_text_shadow(d, (W - 108, H - 154), "S126-R 整机模型 · Cycles 路径追踪渲染 · 阶段 IV-G 终审定稿（基于 R9）",
                     fnt(FONT_REG, 26), (132, 138, 150, 210), anchor="ra", offset=2)

    # Borderless bottom subtitle
    draw_text_shadow(d, (W // 2, H - 72), "420 与 1015 纳米双色光经物镜聚焦入石英腔，实现原子间里德堡纠缠。",
                     fnt(FONT_REG, 56), SUBTITLE, anchor="mm", shadow_alpha=220, offset=3)

    ov_sm = ov.resize((1920, 1080), Image.Resampling.LANCZOS)
    comp = Image.alpha_composite(base.convert("RGBA"), ov_sm).convert("RGB")
    out_path = os.path.join(OUT_DIR, "sample_A_macro_callout.png")
    comp.save(out_path)
    print("Saved:", out_path)


def add_subtle_red_ambience(img_rgb, strength=0.14):
    """Add an ultra-subtle deep 852 nm optical-red ambient falloff behind the atom array (teacher Figs 10-11)."""
    arr = np.asarray(img_rgb, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Soft wide elliptical glow centered on the active focal plane (mid-left to center)
    gx = (xx - w * 0.38) / (w * 0.42)
    gy = (yy - h * 0.49) / (h * 0.36)
    g = np.exp(-(gx * gx + gy * gy) * 1.15)
    # Faint vertical lattice shimmer matching real 852 nm optical tweezers field
    arr[..., 0] = np.clip(arr[..., 0] + g * strength * 0.90, 0.0, 1.0)
    arr[..., 1] = np.clip(arr[..., 1] + g * strength * 0.14, 0.0, 1.0)
    arr[..., 2] = np.clip(arr[..., 2] + g * strength * 0.09, 0.0, 1.0)
    return Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def render_micro_overlay(w, h, clock_ms, phase_text, phase_color, layers_txt, cz_txt, active_atoms,
                         subtitle_text, show_guides=False, guide_progress=1.0, show_block_labels=True):
    """Render 2x supersampled borderless teacher-Fig-10/11-style HUD overlay."""
    S = 2
    W, H = w * S, h * S
    sc = W / 3840.0  # scales identically across 1080p and 720p!

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Optional subtle dashed optical motion guides (aligned to real rendered Blender rows)
    if show_guides:
        row_ys = [0.168, 0.306, 0.443, 0.581, 0.720]
        # Draw delicate low-opacity dashed horizontal paths showing B gliding into A
        x_start = int(W * 0.56)
        x_end = int(W * 0.14)
        cur_end = int(x_start + (x_end - x_start) * guide_progress)
        for ry in row_ys:
            py = int(H * ry)
            draw_dashed_line(d, (x_start, py), (cur_end, py),
                             color_rgba=(201, 164, 107, 46), width=max(2, int(2.4 * sc)),
                             dash=int(18 * sc), gap=int(18 * sc))

    # Top-left title + subtle phase caption (zero rounded pill!)
    draw_text_shadow(d, (int(132 * sc), int(92 * sc)), "跨块移动光镊取送",
                     fnt(FONT_MED, 66 * sc), OFFWHITE, offset=int(3 * sc))
    draw_text_shadow(d, (int(132 * sc), int(176 * sc)), phase_text,
                     fnt(FONT_REG, 36 * sc), phase_color, offset=int(2 * sc))

    # Subtle role labels sitting cleanly below row 5 in empty dark negative space (zero atom overlap!)
    if show_block_labels:
        draw_text_shadow(d, (int(132 * sc), int(1748 * sc)), "●  逻辑块 A · 数据原子",
                         fnt(FONT_REG, 32 * sc), BLUE + (225,), offset=int(2 * sc))
        draw_text_shadow(d, (int(132 * sc), int(1802 * sc)), "●  逻辑块 B · 移动光镊搬运",
                         fnt(FONT_REG, 32 * sc), GOLD + (225,), offset=int(2 * sc))

    # Top-right borderless clock & tabular counters (exact teacher Fig 11 elegance!)
    rx = W - int(140 * sc)
    draw_text_shadow(d, (rx, int(98 * sc)), "实验时间",
                     fnt(FONT_REG, 36 * sc), MUTED, anchor="ra", offset=int(2 * sc))
    draw_text_shadow(d, (rx, int(146 * sc)), f"{clock_ms:6.3f} ms",
                     fnt(FONT_MONO, 94 * sc), OFFWHITE, anchor="ra", offset=int(4 * sc))
    draw_text_shadow(d, (rx, int(256 * sc)), "慢放：现实 1 秒 ≈ 画面 200 秒",
                     fnt(FONT_REG, 30 * sc), DIM + (235,), anchor="ra", offset=int(2 * sc))

    # Right-aligned tabular counters (zero boxes!)
    stats = [
        ("跨块层数", layers_txt, OFFWHITE),
        ("受控相位门", cz_txt, GOLD),
        ("活跃数据原子", str(active_atoms), BLUE),
    ]
    sy = int(348 * sc)
    for label, val, val_col in stats:
        draw_text_shadow(d, (rx - int(290 * sc), sy), label,
                         fnt(FONT_REG, 38 * sc), MUTED, anchor="ra", offset=int(2 * sc))
        draw_text_shadow(d, (rx, sy - int(4 * sc)), val,
                         fnt(FONT_MONO, 44 * sc), val_col, anchor="ra", offset=int(2 * sc))
        sy += int(72 * sc)

    # Bottom thin white scale bar (10 um) centered in clean dark space
    bar_w = int(280 * sc)
    bar_x0 = int(W * 0.50) - bar_w // 2
    bar_y = H - int(226 * sc)
    d.line([(bar_x0, bar_y), (bar_x0 + bar_w, bar_y)],
           fill=(232, 229, 222, 220), width=max(2, int(3.0 * sc)))
    draw_text_shadow(d, (int(W * 0.50), bar_y + int(22 * sc)), "10 μm（示意）",
                     fnt(FONT_REG, 30 * sc), MUTED, anchor="ma", offset=int(2 * sc))

    # Quiet single-line bottom-right provenance (IV-G red line compliant)
    draw_text_shadow(d, (W - int(112 * sc), H - int(154 * sc)),
                     "光镊与原子为仿真示意 · 点径放大不代表波函数 · 阶段 IV-G 终审定稿（基于 R9）",
                     fnt(FONT_REG, 26 * sc), (128, 136, 150, 210), anchor="ra", offset=int(2 * sc))

    # Borderless bottom subtitle
    draw_text_shadow(d, (W // 2, H - int(72 * sc)), subtitle_text,
                     fnt(FONT_REG, 56 * sc), SUBTITLE, anchor="mm", shadow_alpha=225, offset=int(3 * sc))

    return ov.resize((w, h), Image.Resampling.LANCZOS)


def make_sample_B():
    print("Building Sample B (micro dual-block cross-block CZ)...")
    src = os.path.join(OUT_DIR, "raw_b5_f627_1080p.png")
    base = Image.open(src).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)
    base = add_subtle_red_ambience(base, strength=0.11)
    # Soft bottom band for subtitle breathing room
    ov = render_micro_overlay(
        1920, 1080,
        clock_ms=13.119,
        phase_text="420 + 1015 nm 激发 53S 里德堡门  ·  B4e (XY4 序列) 回波护送",
        phase_color=TERRA,
        layers_txt="1 / 5",
        cz_txt="185 / 285",
        active_atoms=50,
        subtitle_text="B 块 25 颗数据原子跨块配对，在 420 nm 里德堡光下完成受控非门。",
        show_guides=True,
        guide_progress=0.88,
    )
    comp = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
    out_path = os.path.join(OUT_DIR, "sample_B_micro_motion.png")
    comp.save(out_path)
    print("Saved:", out_path)


def make_clip_1():
    print("Compositing Clip 1 (720p @ 24 fps, frames 578..685)...")
    tmp_dir = os.path.join(OUT_DIR, "_clip1_comp")
    os.makedirs(tmp_dir, exist_ok=True)
    f_start, f_end = 578, 685
    total = f_end - f_start + 1
    for idx, f in enumerate(range(f_start, f_end + 1)):
        src = os.path.join(FRAMES_DIR, f"f_{f:04d}.png")
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing rendered frame: {src}")
        base = Image.open(src).convert("RGB")
        if base.size != (1280, 720):
            base = base.resize((1280, 720), Image.Resampling.LANCZOS)
        base = add_subtle_red_ambience(base, strength=0.11)

        # Real synced timeline across 12.100 .. 14.600 ms
        frac = idx / max(1, total - 1)
        clock_ms = 12.100 + frac * 2.500

        if f < 618:
            phase_text = "852 nm 移动光镊跨块取送  ·  B → A 配对"
            phase_color = GOLD
            cz_count = 160
            guides = True
            g_prog = min(1.0, max(0.0, (f - 585) / 33.0))
        elif f <= 634:
            phase_text = "420 + 1015 nm 激发 53S 里德堡门（25 对并行）"
            phase_color = (168, 132, 255)
            # Smooth counter ramp during CZ pulse
            cz_count = 160 + int(round(25 * min(1.0, max(0.0, (f - 623) / 6.0))))
            guides = True
            g_prog = 1.0
        else:
            phase_text = "B4e (XY4 序列) 回波护送返回原位"
            phase_color = TERRA
            cz_count = 185
            guides = False
            g_prog = 0.0

        ov = render_micro_overlay(
            1280, 720,
            clock_ms=clock_ms,
            phase_text=phase_text,
            phase_color=phase_color,
            layers_txt="1 / 5",
            cz_txt=f"{cz_count} / 285",
            active_atoms=50,
            subtitle_text="B 块 25 颗数据原子跨块配对，在 420 nm 里德堡光下完成受控非门。",
            show_guides=guides,
            guide_progress=g_prog,
        )
        comp = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
        comp.save(os.path.join(tmp_dir, f"c_{idx:04d}.png"))

    out_mp4 = os.path.join(OUT_DIR, "clip_1_micro_motion_720p.mp4")
    cmd = [
        "ffmpeg", "-y", "-framerate", "24",
        "-i", os.path.join(tmp_dir, "c_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
        "-movflags", "+faststart",
        out_mp4,
    ]
    subprocess.run(cmd, check=True)
    print("Saved:", out_mp4)


if __name__ == "__main__":
    mode = os.environ.get("COMPOSE_MODE", "all")
    if mode in ("A", "all"):
        make_sample_A()
    if mode in ("B", "all"):
        make_sample_B()
    if mode in ("clip1", "all"):
        make_clip_1()
