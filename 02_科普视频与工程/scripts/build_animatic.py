"""Build Stage 3 low-res voiced animatic (960x540 @ 24 fps, H.264/AAC)
combining existing Blender renders, dark-field scientific animations,
real Verlet trajectories (3b_representative_tracks.csv), IV-G charts,
PIL Chinese typography, HUD overlays, and burned-in SRT subtitles.

Lightweight encoding (-preset veryfast -crf 22 -threads 2) to stay gentle
on CPU while the Cycles anti-boiling subagent runs in parallel.
"""
import csv
import json
import math
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W_ROOT = r"D:\me\课程资料\专业课\光学讨论班"
A = os.path.join(W_ROOT, "中性原子研究档案")
V = os.path.join(A, "最终交付成果", "视频工程", "Ⅴ制作")
IVG_FIG = os.path.join(A, "最终交付成果", "研究报告", "ⅣG", "可编辑源码", "主报告", "fig")
IVF_MOD = os.path.join(A, "最终交付成果", "研究报告", "ⅣF", "电子附件", "三维模型")
TRACKS_CSV = os.path.join(
    A, "最终交付成果", "研究报告", "ⅣF", "电子附件",
    "09_收尾", "07_阶段Ⅲ规划", "Antigravity复核", "ⅢB", "3b_representative_tracks.csv",
)
AUD = os.path.join(V, "试镜")
TIMINGS_JSON = os.path.join(V, "audio", "timings.json")
FULL_WAV = os.path.join(V, "audio", "narration_full.wav")
OUT_DIR = os.path.join(V, "预剪")
SEG_MP4_DIR = os.path.join(OUT_DIR, "seg_clips")
OUT_MP4 = os.path.join(OUT_DIR, "animatic_lowres.mp4")

FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
WIDTH, HEIGHT = 960, 540
FPS = 24

# Palette (Style A unified dark-field scientific look)
BG = (7, 13, 26)
PANEL = (12, 22, 42)
PANEL_BORDER = (46, 78, 120)
TEXT_MAIN = (236, 244, 255)
TEXT_DIM = (148, 168, 198)
ICE = (56, 189, 248)        # D data atoms / primary accent
EMERALD = (16, 185, 129)    # R reserve / pass / positive
AMBER = (245, 158, 11)      # X ancilla / caution / warning
VIOLET = (168, 85, 247)     # Z ancilla
BLUE_420 = (99, 102, 241)   # 420 nm Rydberg
CRIMSON = (239, 68, 68)     # 852 nm / error / red cross
ROSE = (244, 114, 182)      # 780 nm / highlight
GOLD = (251, 191, 36)       # Raman / highlight star

_FONT_CACHE = {}
_IMG_CACHE = {}


def font(size):
    size = int(size)
    if size not in _FONT_CACHE:
        _FONT_CACHE[size] = ImageFont.truetype(FONT_PATH, size)
    return _FONT_CACHE[size]


def load_img(path, darken=1.0):
    key = (path, darken)
    if key in _IMG_CACHE:
        return _IMG_CACHE[key]
    im = Image.open(path).convert("RGB")
    # Pre-scale large originals once so per-frame Ken Burns crops are ~10x faster
    max_w = int(WIDTH * 1.28)
    max_h = int(HEIGHT * 1.28)
    if im.width > max_w or im.height > max_h:
        ratio = max(max_w / im.width, max_h / im.height)
        im = im.resize((max(WIDTH, int(round(im.width * ratio))), max(HEIGHT, int(round(im.height * ratio)))), Image.Resampling.LANCZOS)
    if darken < 0.999:
        im = ImageEnhance.Brightness(im).enhance(darken)
    _IMG_CACHE[key] = im
    return im


def cover_crop(im, w, h, zoom=1.0, pan_x=0.5, pan_y=0.5):
    """Resize+crop image to cover (w,h) with smooth zoom and pan (0..1)."""
    iw, ih = im.size
    scale = max(w / iw, h / ih) * max(1.0, zoom)
    nw, nh = max(w, int(round(iw * scale))), max(h, int(round(ih * scale)))
    # Use BILINEAR for speed in low-res animatic; still crisp at 540p
    resized = im.resize((nw, nh), Image.Resampling.BILINEAR)
    max_x = max(0, nw - w)
    max_y = max(0, nh - h)
    left = int(round(max_x * min(1.0, max(0.0, pan_x))))
    top = int(round(max_y * min(1.0, max(0.0, pan_y))))
    return resized.crop((left, top, left + w, top + h))


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease_out(x):
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def ease_io(x):
    x = clamp01(x)
    return x * x * (3.0 - 2.0 * x)


def fmt_mmss(sec):
    s = int(max(0, round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def draw_rounded_box(draw, xy, radius=8, fill=None, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_text_center(draw, cx, cy, text, size=18, fill=TEXT_MAIN):
    f = font(size)
    bbox = draw.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw / 2, cy - th / 2 - bbox[1]), text, font=f, fill=fill)


def draw_text_left(draw, x, y, text, size=16, fill=TEXT_MAIN):
    f = font(size)
    draw.text((x, y), text, font=f, fill=fill)


def draw_badge(draw, x, y, text, color=ICE, bg=(10, 20, 38, 220), size=13, pad_x=9, pad_y=4):
    f = font(size)
    bbox = draw.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    w = tw + pad_x * 2
    h = th + pad_y * 2
    draw_rounded_box(draw, [x, y, x + w, y + h], radius=6, fill=bg, outline=color, width=1)
    draw.text((x + pad_x, y + pad_y - bbox[1]), text, font=f, fill=TEXT_MAIN)
    return w, h


def alpha_blend_rect(img, xy, color_rgba, radius=8, outline_rgba=None, width=1):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle(xy, radius=radius, fill=color_rgba, outline=outline_rgba, width=width)
    out = Image.alpha_composite(img.convert("RGBA"), ov)
    return out.convert("RGB")


def wrap_sub_lines(text, max_w=24):
    def vlen(s):
        return sum(1.0 if ord(c) > 127 else 0.55 for c in s)
    text = text.strip()
    if vlen(text) <= max_w:
        return [text]
    mid = len(text) / 2.0
    puncts = set("；。！？，：、·—")
    cands = [i + 1 for i, c in enumerate(text) if c in puncts and 4 < i < len(text) - 4]
    if cands:
        idx = min(cands, key=lambda k: abs(k - mid))
        return [text[:idx].strip(), text[idx:].strip()]
    idx = int(mid)
    return [text[:idx].strip(), text[idx:].strip()]


def draw_hud_and_sub(img, seg_id, seg_title, global_t, seg_start, seg_end, active_sub, is_endcard=False):
    im = img.convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if not is_endcard:
        hud = f"[预剪] {seg_id} · {seg_title}  ｜  {fmt_mmss(seg_start)}–{fmt_mmss(seg_end)}"
        f_hud = font(11)
        bb = d.textbbox((0, 0), hud, font=f_hud)
        hw = bb[2] - bb[0] + 18
        d.rounded_rectangle([14, 10, 14 + hw, 32], radius=5, fill=(7, 13, 26, 185), outline=(60, 95, 140, 170), width=1)
        d.text((23, 14 - bb[1] // 2), hud, font=f_hud, fill=(190, 212, 240, 235))

        ver = "阶段 IV-G 终审定稿（基于 R9）"
        fv = font(10)
        vbb = d.textbbox((0, 0), ver, font=fv)
        vw = vbb[2] - vbb[0] + 14
        d.rounded_rectangle([WIDTH - 14 - vw, 10, WIDTH - 14, 30], radius=5, fill=(7, 13, 26, 175))
        d.text((WIDTH - 7 - vw, 14 - vbb[1] // 2), ver, font=fv, fill=(150, 175, 210, 220))

        total_approx = 560.0
        prog = clamp01(global_t / total_approx)
        d.rectangle([0, HEIGHT - 3, WIDTH, HEIGHT], fill=(20, 32, 54, 180))
        d.rectangle([0, HEIGHT - 3, int(WIDTH * prog), HEIGHT], fill=ICE + (210,))

    if active_sub:
        lines = wrap_sub_lines(active_sub, max_w=27)
        fs = font(17)
        line_h = 24
        max_tw = 0
        for ln in lines:
            bb = d.textbbox((0, 0), ln, font=fs)
            max_tw = max(max_tw, bb[2] - bb[0])
        box_w = min(WIDTH - 40, max_tw + 28)
        box_h = len(lines) * line_h + 12
        bx = (WIDTH - box_w) // 2
        by = HEIGHT - 14 - box_h
        d.rounded_rectangle([bx, by, bx + box_w, by + box_h], radius=7, fill=(4, 8, 18, 205), outline=(65, 95, 135, 110), width=1)
        for idx, ln in enumerate(lines):
            bb = d.textbbox((0, 0), ln, font=fs)
            tw = bb[2] - bb[0]
            tx = (WIDTH - tw) // 2
            ty = by + 6 + idx * line_h - bb[1]
            d.text((tx, ty), ln, font=fs, fill=(246, 250, 255, 255))

    return Image.alpha_composite(im, ov).convert("RGB")


def extract_video_frames(mp4_path, max_frames=None):
    """Read frames from a short audition MP4 via ffmpeg rawvideo pipe."""
    cmd = ["ffmpeg", "-v", "error", "-i", mp4_path]
    if max_frames:
        cmd += ["-frames:v", str(max_frames)]
    cmd += ["-vf", f"scale={WIDTH}:{HEIGHT}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.check_output(cmd)
    frame_size = WIDTH * HEIGHT * 3
    n = len(raw) // frame_size
    frames = []
    for i in range(n):
        buf = raw[i * frame_size:(i + 1) * frame_size]
        frames.append(Image.frombytes("RGB", (WIDTH, HEIGHT), buf))
    return frames


def load_real_track():
    """Load one representative real Verlet trajectory from 3b_representative_tracks.csv."""
    if not os.path.exists(TRACKS_CSV):
        return None
    ts, xs, cx = [], [], []
    target_id = None
    with open(TRACKS_CSV, "r", encoding="utf-8") as f:
        r = csv.DictReader(f)
        for row in r:
            tid = row.get("track_id", "")
            if target_id is None:
                target_id = tid
            if tid != target_id:
                break
            ts.append(float(row["time_us"]))
            xs.append(float(row["x_um"]))
            cx.append(float(row["cx_trap_um"]))
    if not ts:
        return None
    return {"id": target_id, "t": np.array(ts), "x": np.array(xs), "cx": np.array(cx)}


def make_grid_bg():
    im = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, WIDTH, 48):
        d.line([(x, 0), (x, HEIGHT)], fill=(15, 26, 48), width=1)
    for y in range(0, HEIGHT, 48):
        d.line([(0, y), (WIDTH, y)], fill=(15, 26, 48), width=1)
    return im


def build_base_canvas(bg_img, title=None, subtitle=None):
    im = bg_img.copy()
    d = ImageDraw.Draw(im)
    if title:
        draw_text_left(d, 30, 44, title, size=24, fill=TEXT_MAIN)
    if subtitle:
        draw_text_left(d, 30, 76, subtitle, size=13, fill=TEXT_DIM)
    return im


def render_p1(t, dur, ctx):
    u = t / max(0.01, dur)
    macro_frames = ctx["macro_frames"]
    if t < 6.0 and macro_frames:
        idx = min(len(macro_frames) - 1, int(t * FPS))
        im = macro_frames[idx].copy()
    elif u < 0.42:
        k = (t - 6.0) / max(0.1, dur * 0.42 - 6.0)
        im = cover_crop(load_img(os.path.join(AUD, "key_cycles_1080p_f001.png")), WIDTH, HEIGHT, zoom=1.0 + 0.14 * ease_io(k), pan_x=0.5, pan_y=0.45)
    elif u < 0.72:
        k = (u - 0.42) / 0.30
        im = cover_crop(load_img(os.path.join(AUD, "key_cycles_1080p_f060.png")), WIDTH, HEIGHT, zoom=1.0 + 0.10 * ease_io(k), pan_x=0.48, pan_y=0.50)
    else:
        k = (u - 0.72) / 0.28
        im = cover_crop(load_img(os.path.join(AUD, "key_cycles_1080p_f120.png")), WIDTH, HEIGHT, zoom=1.04 + 0.08 * ease_io(k), pan_x=0.52, pan_y=0.48)

    d = ImageDraw.Draw(im)
    if u < 0.20:
        im = alpha_blend_rect(im, [28, 360, 410, 448], (7, 13, 26, 200), radius=10, outline_rgba=ICE + (190,), width=2)
        d = ImageDraw.Draw(im)
        draw_text_left(d, 44, 372, "S126-R 中性原子量子计算机", size=24, fill=TEXT_MAIN)
        draw_text_left(d, 44, 408, "三维整机设计 · 阶段成果总览", size=14, fill=ICE)

    # Achievement badges appear sequentially
    badges = [
        (0.22, "三维整机建模与干涉初检", ICE),
        (0.34, "410 行预算 · 245.89 万 USD", EMERALD),
        (0.46, "126 颗 Rb-87（98 工作 + 28 储备）", VIOLET),
        (0.58, "B5 全流程时序 ≈ 69.4 ms", AMBER),
        (0.70, "Patch3 齐全启动 8.2×（非答对率）", ROSE),
    ]
    by = 110
    for thresh, txt, col in badges:
        if u >= thresh:
            alpha = int(225 * ease_out((u - thresh) / 0.06))
            im = alpha_blend_rect(im, [28, by, 326, by + 34], (7, 13, 26, int(alpha * 0.88)), radius=6, outline_rgba=col + (alpha,), width=2)
            d = ImageDraw.Draw(im)
            d.ellipse([38, by + 11, 50, by + 23], fill=col)
            draw_text_left(d, 58, by + 8, txt, size=13, fill=TEXT_MAIN)
        by += 44

    if u >= 0.82:
        im = alpha_blend_rect(im, [560, 400, 934, 456], (38, 18, 14, 220), radius=8, outline_rgba=AMBER + (230,), width=2)
        d = ImageDraw.Draw(im)
        draw_text_center(d, 747, 420, "课程设计与数值研究方案", size=16, fill=AMBER)
        draw_text_center(d, 747, 441, "目前尚未搭成实机 · 8.2× ≠ 答对率", size=12, fill=TEXT_MAIN)
    return im


def render_p2(t, dur, ctx):
    u = t / max(0.01, dur)
    im = cover_crop(load_img(os.path.join(AUD, "key_cycles_1080p_f120.png"), darken=0.22), WIDTH, HEIGHT, zoom=1.05 + 0.05 * u)
    im = build_base_canvas(im, "总体目标：M1–M3 与四因素权衡", "评价尺度与路线收束 · W3 → B5 / N7 vs S")
    d = ImageDraw.Draw(im)

    # M1-M3 cascade boxes (left)
    tiers = [
        (0.05, "M1 理论能力", "通用 · 容错 · 有限扩展", CRIMSON, "尚未通过"),
        (0.18, "M2 现实实现", "现有成品 + 少量简制件", EMERALD, "设计仿真已完成"),
        (0.30, "M3 性能优化", "四因素权衡（非新门槛）", AMBER, "局部探索"),
    ]
    for idx, (th, title, desc, col, status) in enumerate(tiers):
        if u >= th:
            y = 118 + idx * 82
            im = alpha_blend_rect(im, [32, y, 420, y + 66], (10, 20, 38, 220), radius=9, outline_rgba=col + (220,), width=2)
            d = ImageDraw.Draw(im)
            draw_text_left(d, 48, y + 10, title, size=18, fill=col)
            draw_text_left(d, 48, y + 36, desc, size=13, fill=TEXT_MAIN)
            draw_badge(d, 286, y + 18, status, color=col, size=11)

    # 4-factor dynamic balance scale (top right)
    if u >= 0.34:
        im = alpha_blend_rect(im, [468, 118, 926, 286], (10, 20, 38, 215), radius=10, outline_rgba=ICE + (190,), width=2)
        d = ImageDraw.Draw(im)
        draw_text_center(d, 697, 138, "M3 四因素动态天平", size=16, fill=ICE)
        angle = 0.14 * math.sin(t * 1.4)
        cx, cy, L = 697, 198, 140
        dx, dy = L * math.cos(angle), L * math.sin(angle)
        d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=ICE, width=4)
        d.polygon([(cx, cy + 2), (cx - 16, cy + 44), (cx + 16, cy + 44)], fill=PANEL_BORDER)
        nodes = [
            (cx - dx, cy - dy - 26, "任务", ICE),
            (cx - dx * 0.42, cy - dy * 0.42 + 24, "资源", EMERALD),
            (cx + dx * 0.42, cy + dy * 0.42 + 24, "时间", AMBER),
            (cx + dx, cy + dy - 26, "失败", CRIMSON),
        ]
        for nx, ny, lbl, col in nodes:
            draw_rounded_box(d, [nx - 34, ny - 16, nx + 34, ny + 16], radius=8, fill=(14, 28, 52), outline=col, width=2)
            draw_text_center(d, nx, ny, lbl, size=13, fill=col)

    # W3 -> B5 & N7/S strip (bottom right)
    if u >= 0.50:
        im = alpha_blend_rect(im, [468, 304, 926, 448], (10, 20, 38, 220), radius=10, outline_rgba=PANEL_BORDER + (230,), width=2)
        d = ImageDraw.Draw(im)
        draw_text_left(d, 488, 318, "W3 (10⁵+10⁴+10³ 门, ≤1%)", size=13, fill=TEXT_DIM)
        draw_text_left(d, 690, 316, "→  B5 五门逻辑测试", size=14, fill=AMBER)
        draw_rounded_box(d, [488, 352, 694, 428], radius=8, fill=(24, 20, 40), outline=VIOLET, width=1)
        draw_text_center(d, 591, 372, "N7 接力改型", size=14, fill=VIOLET)
        draw_text_center(d, 591, 396, "漏检源于新增接力步骤", size=11, fill=TEXT_DIM)
        draw_text_center(d, 591, 414, "（非 2025 Nature 问题）", size=11, fill=TEXT_DIM)

        draw_rounded_box(d, [712, 352, 906, 428], radius=8, fill=(14, 30, 46), outline=EMERALD, width=2)
        draw_text_center(d, 809, 372, "S 表面码（优先）", size=14, fill=EMERALD)
        draw_text_center(d, 809, 396, "未过 M1 · 坐标齐全", size=11, fill=TEXT_MAIN)
        draw_text_center(d, 809, 414, "落成完整整机方案", size=11, fill=EMERALD)

    # Bottom-left completion rings
    if u >= 0.80:
        ring_data = [
            (96, 416, "M1", 0.08, CRIMSON),
            (218, 416, "M2", 1.00, EMERALD),
            (340, 416, "M3", 0.35, AMBER),
        ]
        for rx, ry, lbl, frac, col in ring_data:
            d.ellipse([rx - 30, ry - 30, rx + 30, ry + 30], outline=(40, 56, 80), width=6)
            end_deg = -90 + 360 * frac * ease_out((u - 0.80) / 0.12)
            d.arc([rx - 30, ry - 30, rx + 30, ry + 30], start=-90, end=end_deg, fill=col, width=6)
            draw_text_center(d, rx, ry, lbl, size=14, fill=col)
    return im


def render_p3a(t, dur, ctx):
    u = t / max(0.01, dur)
    # 7-stop hardware tour reusing real renders
    stops = [
        (0.00, 0.12, os.path.join(IVG_FIG, "overview.png"), "总览 · 三套基座支撑 11 项功能", "整机布局概览", [1]),
        (0.12, 0.25, os.path.join(IVG_FIG, "vacuum.png"), "基座 1 · 原子与真空", "ALVATEC 铷源 · Agilent 9191440 · Infleqtion 玻璃池", [1]),
        (0.25, 0.38, os.path.join(IVG_FIG, "core.png"), "基座 2 · 冷却与光镊阵列", "780/795 nm 冷却 · 15 μK · 852 nm SLM/AOD + 双物镜", [2, 3, 6]),
        (0.38, 0.50, os.path.join(IVF_MOD, "detail.png"), "基座 2 · 单/双比特门光路", "拉曼单比特门 · 420+1015 nm 里德堡光", [4, 5]),
        (0.50, 0.67, os.path.join(IVF_MOD, "hero.png"), "基座 2 · 微波回波系统", "R&S SMW200A · FM9859B/SF-10 近场 y=−70 mm", [3, 11]),
        (0.67, 0.84, os.path.join(IVG_FIG, "read.png"), "基座 3 · 成像与经典控制", "C15550-20UP · FS725 10 MHz · 波形控制板", [7, 8, 9, 10]),
        (0.84, 1.01, os.path.join(IVF_MOD, "mount.png"), "410 行预算与待核风险", "合计 2,458,899.61 USD（设计估价 ≠ 采购合同）", list(range(1, 12))),
    ]
    cur = stops[-1]
    for s in stops:
        if s[0] <= u < s[1]:
            cur = s
            break
    s0, s1, img_path, hdr, sub, active_funcs = cur
    k = (u - s0) / max(0.01, s1 - s0)
    darken = 0.28 if s0 >= 0.84 else 0.88
    im = cover_crop(load_img(img_path, darken=darken), WIDTH, HEIGHT, zoom=1.02 + 0.12 * ease_io(k), pan_x=0.35 + 0.30 * k, pan_y=0.45)

    # Top title banner
    im = alpha_blend_rect(im, [20, 42, 610, 100], (7, 13, 26, 205), radius=8, outline_rgba=ICE + (190,), width=1)
    d = ImageDraw.Draw(im)
    draw_text_left(d, 34, 49, hdr, size=20, fill=TEXT_MAIN)
    draw_text_left(d, 34, 76, sub, size=12, fill=ICE)

    # Microwave near-field callout on hero stop
    if s0 == 0.50:
        im = alpha_blend_rect(im, [632, 120, 938, 224], (14, 24, 44, 220), radius=8, outline_rgba=AMBER + (220,), width=2)
        d = ImageDraw.Draw(im)
        draw_text_left(d, 648, 132, "微波近场与装配余量", size=14, fill=AMBER)
        draw_text_left(d, 648, 158, "口面 y = −70 mm < R_far ≈ 120 mm", size=12, fill=TEXT_MAIN)
        draw_text_left(d, 648, 179, "馈线余量 4.76 mm · 长短版待核", size=12, fill=TEXT_DIM)
        draw_text_left(d, 648, 200, "异常可关闭回波退回拉曼", size=12, fill=EMERALD)

    # Budget bar at end
    if s0 >= 0.84:
        p = ease_out(k * 1.4)
        im = alpha_blend_rect(im, [80, 150, 880, 385], (10, 19, 36, 232), radius=12, outline_rgba=ICE + (200,), width=2)
        d = ImageDraw.Draw(im)
        draw_text_center(d, 480, 184, "S126-R 设计预算总览（IV-G 冻结版）", size=20, fill=TEXT_MAIN)
        draw_text_center(d, 480, 222, f"{int(410*p)} 行条目  ·  约 {245.89*p:.2f} 万美元（2,458,899.61 USD）", size=24, fill=EMERALD)
        # Stacked bar
        bx, by, bw, bh = 130, 266, 700, 34
        draw_rounded_box(d, [bx, by, bx + bw, by + bh], radius=6, fill=(22, 34, 58))
        # 141 3D registered, 35 custom, 46 risk (note overlap, shown as indicator pills below)
        draw_rounded_box(d, [bx, by, bx + int(bw * p), by + bh], radius=6, fill=ICE)
        pills = [
            (220, "141 位号三维登记", ICE),
            (465, "35 行简制件", AMBER),
            (700, "46 行旧目录/库存风险", CRIMSON),
        ]
        for px, ptxt, pcol in pills:
            draw_rounded_box(d, [px - 105, 322, px + 105, 358], radius=7, fill=(14, 24, 44), outline=pcol, width=2)
            draw_text_center(d, px, 340, ptxt, size=13, fill=pcol)

    # Bottom 01-11 functional rail (sits cleanly above subtitles)
    rail_y = 414
    im = alpha_blend_rect(im, [20, rail_y, 940, rail_y + 28], (7, 13, 26, 200), radius=6, outline_rgba=PANEL_BORDER + (160,), width=1)
    d = ImageDraw.Draw(im)
    slot_w = 900 / 11.0
    for i in range(1, 12):
        sx = 30 + (i - 1) * slot_w
        active = i in active_funcs
        col = ICE if active and i != 11 else (AMBER if active and i == 11 else (40, 56, 82))
        fill = (20, 62, 102) if active and i != 11 else ((64, 44, 16) if active and i == 11 else (14, 22, 38))
        draw_rounded_box(d, [sx + 3, rail_y + 4, sx + slot_w - 3, rail_y + 24], radius=4, fill=fill, outline=col, width=1)
        draw_text_center(d, sx + slot_w / 2, rail_y + 14, f"{i:02d}", size=11, fill=TEXT_MAIN if active else TEXT_DIM)
    return im


def render_p3b1(t, dur, ctx):
    u = t / max(0.01, dur)
    if t < 7.0:
        # 6-7s schematic frontend capture animation
        im = build_base_canvas(ctx["grid_bg"], "计算原子一生① · 捕获入阵", "【机制示意】Rb-87 蒸气 → 780 nm MOT → 795 nm 灰糖浆 → 852 nm 192 阱")
        d = ImageDraw.Draw(im)
        p = t / 7.0
        stages = [
            (150, "780 nm MOT", "磁光阱减速聚集", ROSE),
            (480, "795 nm 灰糖浆", "进一步降温", AMBER),
            (810, "852 nm 192 阱", "离散光镊捕获", CRIMSON),
        ]
        for idx, (cx, st, sd, col) in enumerate(stages):
            active = p >= idx * 0.28
            draw_rounded_box(d, [cx - 108, 170, cx + 108, 360], radius=12, fill=(14, 24, 44) if active else (10, 16, 30), outline=col if active else PANEL_BORDER, width=2)
            draw_text_center(d, cx, 196, st, size=15, fill=col if active else TEXT_DIM)
            draw_text_center(d, cx, 336, sd, size=12, fill=TEXT_MAIN if active else TEXT_DIM)
            # Moving dots representing atoms
            rng = np.random.default_rng(42 + idx)
            for j in range(18):
                ang = rng.uniform(0, 6.28) + t * (1.5 - 0.35 * idx)
                rad = rng.uniform(8, 56 - idx * 14)
                ax = cx + rad * math.cos(ang)
                ay = 266 + rad * math.sin(ang) * 0.65
                dot_c = ICE if active else TEXT_DIM
                d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=dot_c)
            if idx < 2:
                d.line([(cx + 114, 266), (cx + 216, 266)], fill=ICE if p >= (idx + 1) * 0.28 else PANEL_BORDER, width=3)
        draw_badge(d, 780, 46, "机制示意", color=AMBER, size=12)
        return im

    if u < 0.68:
        im = cover_crop(load_img(os.path.join(IVG_FIG, "array.png"), darken=0.92), WIDTH, HEIGHT, zoom=1.02 + 0.08 * ((u - 0.15) / 0.53))
        im = alpha_blend_rect(im, [24, 44, 392, 160], (7, 13, 26, 215), radius=8, outline_rgba=EMERALD + (210,), width=2)
        d = ImageDraw.Draw(im)
        draw_text_left(d, 38, 54, "目标阵列 126 位（192 候选槽）", size=15, fill=TEXT_MAIN)
        draw_text_left(d, 38, 80, "• 50 数据 + 24 X 辅助 + 24 Z 辅助", size=12, fill=ICE)
        draw_text_left(d, 38, 102, "• 28 储备原子（遇空位即调入补位）", size=12, fill=EMERALD)
        draw_text_left(d, 38, 126, "样例：初抓 150 → 补 25 处 · 释放 24 颗", size=12, fill=AMBER)
        # Highlight one tracked target atom
        pulse = 10 + 5 * math.sin(t * 5.0)
        d.ellipse([440 - pulse, 250 - pulse, 440 + pulse, 250 + pulse], outline=GOLD, width=3)
        draw_badge(d, 462, 232, "锁定：1 颗计算原子", color=GOLD, size=11)
        return im

    # Patch3 8.2x comparison bar
    im = build_base_canvas(ctx["grid_bg"], "启动放行对比：严格 vs Patch3（1 万次尝试）", "75% 单阱装载 / 60 s 寿命假设 · 8.2× ≠ 最终答对率")
    d = ImageDraw.Draw(im)
    p = ease_out((u - 0.68) / 0.18)
    rows = [
        (190, "严格基线", 235, 161, ICE, "235 放行 / 161 齐全（~144 s）"),
        (300, "Patch3 补位", 2098, 1317, EMERALD, "2098 放行 / 1317 齐全（~16.4 s）"),
    ]
    for ry, lbl, launched, full, col, note in rows:
        draw_text_left(d, 60, ry - 26, lbl, size=16, fill=TEXT_MAIN)
        draw_rounded_box(d, [60, ry, 760, ry + 42], radius=6, fill=(18, 30, 52))
        w_l = int(680 * (launched / 2200.0) * p)
        w_f = int(680 * (full / 2200.0) * p)
        if w_l > 4:
            draw_rounded_box(d, [60, ry, 60 + w_l, ry + 42], radius=6, fill=(44, 72, 108))
        if w_f > 4:
            draw_rounded_box(d, [60, ry, 60 + w_f, ry + 42], radius=6, fill=col)
        draw_text_left(d, 60, ry + 50, note, size=13, fill=col)

    im = alpha_blend_rect(im, [630, 150, 916, 240], (34, 18, 28, 230), radius=10, outline_rgba=ROSE + (230,), width=2)
    d = ImageDraw.Draw(im)
    draw_text_center(d, 773, 180, "1317 / 161 ≈ 8.2×", size=22, fill=ROSE)
    draw_text_center(d, 773, 214, "误放风险上升 · 非答对率", size=12, fill=TEXT_MAIN)
    return im


def render_p3b2(t, dur, ctx):
    u = t / max(0.01, dur)
    im = cover_crop(load_img(os.path.join(AUD, "micro_styleA_f141_CZ.png")), WIDTH, HEIGHT, zoom=1.06 + 0.14 * ease_io(u), pan_x=0.38, pan_y=0.48)
    # Breathing logical qubit frames
    glow = int(170 + 70 * math.sin(t * 3.5))
    im = alpha_blend_rect(im, [160, 118, 456, 396], (10, 40, 70, 32), radius=10, outline_rgba=ICE + (glow,), width=3)
    im = alpha_blend_rect(im, [504, 118, 800, 396], (40, 26, 70, 28), radius=10, outline_rgba=VIOLET + (glow,), width=3)
    d = ImageDraw.Draw(im)
    draw_badge(d, 174, 128, "逻辑比特 A（25 数据原子）", color=ICE, size=12)
    draw_badge(d, 518, 128, "逻辑比特 B（25 数据原子）", color=VIOLET, size=12)
    draw_badge(d, 30, 46, "冷却与光泵浦 · 基准 15 μK", color=EMERALD, size=13)
    draw_badge(d, 646, 46, "球径放大标角色 · 非波函数", color=AMBER, size=11)
    return im


def render_p3b3(t, dur, ctx):
    u = t / max(0.01, dur)
    if u < 0.56 and ctx["micro_frames"]:
        idx = int(t * FPS) % len(ctx["micro_frames"])
        im = ctx["micro_frames"][idx].copy()
        d = ImageDraw.Draw(im)
        # Physical clock + slow-mo badge + scale bar
        phys_ms = 0.5 + 8.2 * (u / 0.56)
        draw_badge(d, 20, 44, f"物理时钟 {phys_ms:5.2f} ms ｜ 教学慢放", color=ICE, size=12)
        draw_badge(d, 700, 44, "420 nm 蓝紫 + 1015 nm 红外示意", color=BLUE_420, size=11)
        draw_badge(d, 20, 78, "53S 里德堡阻塞 · 间距 2.5 μm · 门时隙 10 μs", color=GOLD, size=11)
        # Scale bar
        d.line([(790, 456), (900, 456)], fill=TEXT_MAIN, width=3)
        draw_text_center(d, 845, 442, "10 μm（示意）", size=11, fill=TEXT_MAIN)
        return im

    # Branch: ancilla atoms origin & 2 trips / 8 layers / 160 CZ
    im = build_base_canvas(ctx["grid_bg"], "岔开：纠错（辅助）原子从哪来？", "同批 126 颗阵列 · 24 X 辅助 + 24 Z 辅助")
    d = ImageDraw.Draw(im)
    im = alpha_blend_rect(im, [60, 146, 390, 386], (14, 24, 44, 220), radius=10, outline_rgba=AMBER + (220,), width=2)
    im = alpha_blend_rect(im, [570, 146, 900, 386], (24, 18, 44, 220), radius=10, outline_rgba=VIOLET + (220,), width=2)
    d = ImageDraw.Draw(im)
    draw_text_center(d, 225, 174, "24 颗 X 辅助原子", size=17, fill=AMBER)
    draw_text_center(d, 735, 174, "24 颗 Z 辅助原子", size=17, fill=VIOLET)
    for k in range(24):
        col_i, row_i = k % 6, k // 6
        ax = 120 + col_i * 42
        ay = 218 + row_i * 36
        d.ellipse([ax - 8, ay - 8, ax + 8, ay + 8], fill=AMBER)
        zx = 630 + col_i * 42
        zy = 218 + row_i * 36
        d.ellipse([zx - 8, zy - 8, zx + 8, zy + 8], fill=VIOLET)
    d.line([(402, 266), (558, 266)], fill=BLUE_420, width=4)
    draw_text_center(d, 480, 232, "两趟搬运", size=15, fill=TEXT_MAIN)
    draw_text_center(d, 480, 296, "8 层 · 160 CZ", size=16, fill=BLUE_420)
    draw_text_center(d, 480, 326, "暂存校验 → 退回待读", size=12, fill=TEXT_DIM)
    return im


def render_p3b4(t, dur, ctx):
    u = t / max(0.01, dur)
    bg_path = os.path.join(AUD, "micro_styleA_f627_cross.png") if u < 0.6 else os.path.join(IVG_FIG, "cross.png")
    im = cover_crop(load_img(bg_path, darken=0.90 if u < 0.6 else 0.72), WIDTH, HEIGHT, zoom=1.02 + 0.10 * ease_io(u))
    d = ImageDraw.Draw(im)

    # Microwave echo ripple indicator
    rad = 45 + (int(t * 70) % 140)
    d.ellipse([480 - rad, 210 - rad * 0.5, 480 + rad, 210 + rad * 0.5], outline=EMERALD, width=2)
    draw_badge(d, 22, 44, "B 块 25 颗跨块 5 层 = 125 CZ ｜ 累计 285 CZ / 13 层", color=ICE, size=12)
    draw_badge(d, 22, 76, "微波 B4e（XY4 序列）回波保护", color=EMERALD, size=12)

    if u >= 0.70:
        im = alpha_blend_rect(im, [638, 120, 938, 198], (38, 18, 18, 225), radius=8, outline_rgba=AMBER + (220,), width=2)
        d = ImageDraw.Draw(im)
        draw_text_left(d, 654, 134, "暗点 ≠ 确定擦除", size=15, fill=AMBER)
        draw_text_left(d, 654, 162, "可能是推除，也可能是原有丢失", size=12, fill=TEXT_MAIN)

    # Bottom growing IV-G Fig 4.3 proportional timeline bar
    bar_x, bar_y, bar_w, bar_h = 42, 396, 876, 36
    parts = [
        ("计算 29.39 ms", 29.388, ICE),
        ("稳定 5", 5.0, AMBER),
        ("准备 10", 10.0, VIOLET),
        ("曝光 15 ms", 15.0, EMERALD),
        ("排空 10", 10.0, (70, 120, 175)),
    ]
    total_ms = 69.395
    prog = ease_out(min(1.0, u / 0.75))
    draw_rounded_box(d, [bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], radius=6, fill=(14, 24, 44), outline=PANEL_BORDER, width=1)
    cx = bar_x
    for lbl, ms, col in parts:
        pw = int(bar_w * (ms / total_ms) * prog)
        if pw > 2:
            d.rectangle([cx, bar_y + 2, cx + pw, bar_y + bar_h - 2], fill=col)
            if pw > 56:
                draw_text_center(d, cx + pw / 2, bar_y + bar_h / 2, lbl, size=11, fill=(6, 12, 24))
        cx += pw
    draw_text_left(d, bar_x, bar_y - 20, "X 基总时长 ≈ 69.4 ms（Z 基 ≈ 69.2 ms，不含装载重试；另含 6.6 μs 推除）", size=11, fill=TEXT_DIM)
    return im


def render_p4a(t, dur, ctx):
    u = t / max(0.01, dur)
    im = build_base_canvas(ctx["grid_bg"], "仿真方法：分层物理模型 → 稳定子抽样", "不解 2¹²⁶ 完整波函数 · 严格隔离独立样例")
    d = ImageDraw.Draw(im)

    if u < 0.42:
        # Split screen: Gaussian well + real Verlet trajectory curve
        well = cover_crop(load_img(os.path.join(IVG_FIG, "well.png")), 410, 310)
        im.paste(well, (34, 114))
        d.rectangle([34, 114, 444, 424], outline=ICE, width=2)
        draw_badge(d, 44, 124, "高斯光镊势阱 U(r)", color=ICE, size=11)

        # Right plot: real Verlet trajectory from 3b_representative_tracks.csv
        px0, py0, pw, ph = 472, 114, 456, 310
        draw_rounded_box(d, [px0, py0, px0 + pw, py0 + ph], radius=8, fill=(10, 18, 34), outline=EMERALD, width=2)
        tr = ctx["track"]
        if tr is not None:
            ts, xs, cx = tr["t"], tr["x"], tr["cx"]
            # Show first 2500 us window for crisp oscillation visibility
            mask = ts <= ts[0] + 250.0
            if mask.sum() < 10:
                mask = np.ones_like(ts, dtype=bool)
            tt, xx, cc = ts[mask], xs[mask], cx[mask]
            n_show = max(2, int(len(tt) * ease_io(u / 0.42)))
            ymin = min(float(xx.min()), float(cc.min())) - 0.05
            ymax = max(float(xx.max()), float(cc.max())) + 0.05
            pts_c, pts_x = [], []
            for i in range(n_show):
                gx = px0 + 36 + (pw - 56) * (tt[i] - tt[0]) / max(1e-6, tt[-1] - tt[0])
                gy_c = py0 + ph - 36 - (ph - 84) * (cc[i] - ymin) / max(1e-6, ymax - ymin)
                gy_x = py0 + ph - 36 - (ph - 84) * (xx[i] - ymin) / max(1e-6, ymax - ymin)
                pts_c.append((gx, gy_c))
                pts_x.append((gx, gy_x))
            d.line(pts_c, fill=CRIMSON, width=2)
            d.line(pts_x, fill=ICE, width=2)
            if pts_x:
                bx, by = pts_x[-1]
                d.ellipse([bx - 5, by - 5, bx + 5, by + 5], fill=GOLD)
            draw_text_left(d, px0 + 18, py0 + 14, f"真实 Verlet 轨迹（{tr['id']}）", size=13, fill=EMERALD)
            draw_text_left(d, px0 + 18, py0 + ph - 26, "蓝：原子 x(μm)  ｜  红：光镊中心  ｜  数据：3b_representative_tracks.csv", size=10, fill=TEXT_DIM)
        else:
            draw_text_center(d, px0 + pw / 2, py0 + ph / 2, "高斯势阱 + 五次插值 10u³−15u⁴+6u⁵", size=14, fill=ICE)
        return im

    if u < 0.72:
        # Strictly isolated independent samples side-by-side
        draw_rounded_box(d, [40, 122, 456, 404], radius=10, fill=(10, 24, 42), outline=EMERALD, width=2)
        draw_text_center(d, 248, 152, "独立样例 ①：X_pass", size=18, fill=EMERALD)
        draw_text_center(d, 248, 184, "原子顺利通过 · 完成全部门操作", size=13, fill=TEXT_MAIN)
        xp_img = cover_crop(load_img(os.path.join(IVG_FIG, "pair.png")), 376, 174)
        im.paste(xp_img, (60, 208))

        draw_rounded_box(d, [504, 122, 920, 404], radius=10, fill=(32, 16, 24), outline=CRIMSON, width=2)
        draw_text_center(d, 712, 152, "独立样例 ②：Z_loss", size=18, fill=CRIMSON)
        draw_text_center(d, 712, 184, "22.032 ms 越界丢失 · CZ 285 → 283", size=13, fill=AMBER)
        zl_img = cover_crop(load_img(os.path.join(IVG_FIG, "cross.png")), 376, 174)
        im.paste(zl_img, (524, 208))

        # Explicit divider label
        d.line([(480, 122), (480, 404)], fill=AMBER, width=3)
        draw_badge(d, 386, 416, "严格独立样例 · 绝非同一因果链", color=AMBER, size=12)
        return im

    # Layered dataflow diagram
    boxes = [
        (46, "里德堡 CZ", "0.8527% → p_CZ=1.0658%", "26 μK · 2.5 μm", BLUE_420),
        (276, "热光移 + 回波", "3.8 ms / 42 μs", "B4e（XY4 序列）", EMERALD),
        (506, "相机判读", "f=0.560% · g=0.190%", "亮漏 / 空误亮", AMBER),
        (736, "稳定子抽样", "整机统计输出", "不含慢漂移/跨位相关", ICE),
    ]
    for idx, (bx, t1, t2, t3, col) in enumerate(boxes):
        draw_rounded_box(d, [bx, 186, bx + 184, 326], radius=10, fill=(14, 24, 44), outline=col, width=2)
        draw_text_center(d, bx + 92, 218, t1, size=15, fill=col)
        draw_text_center(d, bx + 92, 256, t2, size=12, fill=TEXT_MAIN)
        draw_text_center(d, bx + 92, 288, t3, size=11, fill=TEXT_DIM)
        if idx < 3:
            d.line([(bx + 188, 256), (bx + 226, 256)], fill=ICE, width=3)
    draw_badge(d, 260, 368, "诚实披露：27 号原子轨迹步长未完全收敛", color=AMBER, size=12)
    return im


def render_p4b(t, dur, ctx):
    u = t / max(0.01, dur)
    im = build_base_canvas(ctx["grid_bg"], "整机成绩单与边界（纠错占大头）", "区分：等时裸组（p.23） vs 做完即测裸组（阶段 III-R5，p.25–26）")
    d = ImageDraw.Draw(im)

    if u < 0.27:
        # Phase 1: non-QEC hardware dashboard
        cards = [
            (40, 128, "启动放行", "严格 2.35% / ~144 s", "Patch3 20.98% / ~16.4 s", ICE),
            (490, 128, "计算用时", "B5 X 基 ≈ 69.4 ms", "不含装载重试与实时纠错", EMERALD),
            (40, 268, "机械与近场", "34 对非线圈名义接触/相交", "近场微波须实测场强分布", AMBER),
            (490, 268, "门光抵达功率缺口", "1015 nm：1.652 vs 13.96 W", "420 nm：53.56 vs 160 mW", CRIMSON),
        ]
        for cx, cy, ttl, l1, l2, col in cards:
            draw_rounded_box(d, [cx, cy, cx + 430, cy + 114], radius=10, fill=(14, 24, 44), outline=col, width=2)
            draw_text_left(d, cx + 18, cy + 14, ttl, size=15, fill=col)
            draw_text_left(d, cx + 18, cy + 48, l1, size=17, fill=TEXT_MAIN)
            draw_text_left(d, cx + 18, cy + 80, l2, size=12, fill=TEXT_DIM)
        draw_badge(d, 250, 404, "说明：高功率放大器客观存在，但直接提功率会削弱阻塞比", color=AMBER, size=11)
        return im

    if u < 0.50:
        # Phase 2: p.23 equal-wait bare pair bar chart
        draw_text_left(d, 40, 114, "① 等时等待裸原子对照（主报告 p.23，4096 次，X 基判错率）", size=15, fill=ICE)
        bars = [
            ("关闭回波（d5 编码）", 49.8, CRIMSON),
            ("小残差（d5 编码）", 30.5, AMBER),
            ("理想回波（d5 编码）", 24.9, VIOLET),
            ("陪等未编码双原子（裸对）", 9.8, EMERALD),
        ]
        p = ease_out((u - 0.27) / 0.12)
        for i, (lbl, val, col) in enumerate(bars):
            y = 162 + i * 62
            draw_text_left(d, 48, y + 6, lbl, size=14, fill=TEXT_MAIN)
            draw_rounded_box(d, [280, y, 810, y + 34], radius=5, fill=(18, 30, 52))
            bw = int(520 * (val / 55.0) * p)
            if bw > 3:
                draw_rounded_box(d, [280, y, 280 + bw, y + 34], radius=5, fill=col)
            draw_text_left(d, 822, y + 6, f"{val:.1f}%", size=15, fill=col)
        draw_badge(d, 310, 418, "单次装载便启动且答对概率：1.66%", color=ROSE, size=12)
        return im

    if u < 0.72:
        # Phase 3: p.29 Zero-CZ-error control
        draw_text_left(d, 40, 114, "② 零 CZ 随机错误对照（主报告 p.29，4096 次分组，X 基判错率）", size=15, fill=ICE)
        bars = [
            ("距离 5 编码（CZ=0）", 13.87, CRIMSON),
            ("距离 3 编码（CZ=0）", 11.69, AMBER),
            ("未编码双原子（CZ=0）", 7.18, EMERALD),
        ]
        p = ease_out((u - 0.50) / 0.12)
        for i, (lbl, val, col) in enumerate(bars):
            y = 170 + i * 70
            draw_text_left(d, 48, y + 8, lbl, size=14, fill=TEXT_MAIN)
            draw_rounded_box(d, [280, y, 800, y + 38], radius=5, fill=(18, 30, 52))
            bw = int(510 * (val / 18.0) * p)
            if bw > 3:
                draw_rounded_box(d, [280, y, 280 + bw, y + 38], radius=5, fill=col)
            draw_text_left(d, 814, y + 8, f"{val:.2f}%", size=15, fill=col)
        draw_badge(d, 190, 402, "逐位模型下最接近打平的 d3 Z 仍多错 2.22±1.04 pp（非永远不能纠错）", color=AMBER, size=12)
        return im

    # Phase 4: Option A paired dual-basis forest plot (阶段 III-R5 p.25-26)
    draw_text_left(d, 40, 112, "③ 阶段 III-R5 做完即测裸组 · 假设改善后（选项 A 成对对照）", size=15, fill=ICE)
    draw_text_left(d, 40, 134, "指标 = 未编码减距离 5（正值 = 编码少出错，单位：百分点 pp）", size=12, fill=TEXT_DIM)

    # Zero line and axis
    x0, x_min, x_max = 310, -4.0, 3.0
    plot_w = 570
    def val_to_x(v):
        return x0 + plot_w * (v - x_min) / (x_max - x_min)

    zx = val_to_x(0.0)
    d.line([(zx, 166), (zx, 366)], fill=(180, 195, 215), width=2)
    draw_text_center(d, val_to_x(-2.2), 156, "← 距离 5 落后", size=12, fill=AMBER)
    draw_text_center(d, val_to_x(1.5), 156, "距离 5 领先 →", size=12, fill=EMERALD)

    forest = [
        ("分组读出 · X 基", 1.242, 0.35, EMERALD, "+1.24 ± 0.35 pp"),
        ("分组读出 · Z 基", 1.639, 0.35, EMERALD, "+1.64 ± 0.35 pp"),
        ("逐位读出 · X 基", -2.747, 0.38, CRIMSON, "−2.75 ± 0.38 pp"),
        ("逐位读出 · Z 基", -0.140, 0.40, AMBER, "−0.14 ± 0.40 pp（不显著）"),
    ]
    for idx, (lbl, m, err, col, txt) in enumerate(forest):
        y = 196 + idx * 46
        draw_text_left(d, 46, y - 9, lbl, size=14, fill=TEXT_MAIN)
        lx, rx, mx = val_to_x(m - err), val_to_x(m + err), val_to_x(m)
        d.line([(lx, y), (rx, y)], fill=col, width=4)
        d.line([(lx, y - 7), (lx, y + 7)], fill=col, width=2)
        d.line([(rx, y - 7), (rx, y + 7)], fill=col, width=2)
        d.ellipse([mx - 7, y - 7, mx + 7, y + 7], fill=col)
        tx = rx + 10 if m >= 0 else 730
        if m >= 0:
            draw_text_left(d, tx, y - 9, txt, size=12, fill=col)
        else:
            draw_text_left(d, rx + 12, y - 9, txt, size=12, fill=col)

    # Three mandatory caveat badges
    caveats = [
        (46, "前提 1：四项改善同时达标无实证"),
        (334, "前提 2：结论随读出模型反转"),
        (618, "前提 3：仅限 B5 短线路 ≠ 连续净收益"),
    ]
    for bx, btxt in caveats:
        draw_badge(d, bx, 396, btxt, color=AMBER, size=11)
    return im


def render_p5(t, dur, ctx):
    u = t / max(0.01, dur)
    # Reverse pull-out f001 -> f060 -> f120
    if u < 0.35:
        im = cover_crop(load_img(os.path.join(AUD, "key_cycles_1080p_f001.png"), darken=0.72), WIDTH, HEIGHT, zoom=1.10 - 0.08 * (u / 0.35))
    elif u < 0.70:
        im = cover_crop(load_img(os.path.join(AUD, "key_cycles_1080p_f060.png"), darken=0.72), WIDTH, HEIGHT, zoom=1.08 - 0.06 * ((u - 0.35) / 0.35))
    else:
        im = cover_crop(load_img(os.path.join(AUD, "key_cycles_1080p_f120.png"), darken=0.68), WIDTH, HEIGHT, zoom=1.06 - 0.05 * ((u - 0.70) / 0.30))

    d = ImageDraw.Draw(im)
    draw_badge(d, 30, 44, "若真花钱搭出 S126-R，必须先上实验台测哪四个生死问题？", color=ICE, size=14)

    qs = [
        (0.10, 46, 120, "① 单体光镊寿命 ≥ 60 s ？", "真空与光镊", ICE),
        (0.28, 46, 200, "② 受保护静存相干 ≥ 1 s ？", "不可套用搬运计算期", EMERALD),
        (0.46, 46, 280, "③ 最差搬运回波对比度 ≥ 90% ？", "微波场与真实路径", AMBER),
        (0.64, 46, 360, "④ 连续逻辑计算纠错有净收益 ？", "同任务、同资源对决", ROSE),
    ]
    for th, x, y, q1, q2, col in qs:
        if u >= th:
            im = alpha_blend_rect(im, [x, y, x + 390, y + 62], (8, 16, 32, 224), radius=8, outline_rgba=col + (230,), width=2)
            d = ImageDraw.Draw(im)
            draw_text_left(d, x + 16, y + 9, q1, size=16, fill=col)
            draw_text_left(d, x + 16, y + 36, q2, size=12, fill=TEXT_MAIN)
            # Pointer line toward machine center
            d.line([(x + 390, y + 31), (560, 260 + (y - 240) * 0.35)], fill=col, width=2)
            d.ellipse([554, int(254 + (y - 240) * 0.35), 566, int(266 + (y - 240) * 0.35)], fill=col)

    if u >= 0.80:
        draw_badge(d, 480, 412, "待核：34 对接触/相交 · FM9859B/SF-10 · 46 行风险 · 27 号原子步长", color=TEXT_DIM, size=11)
    return im


def render_p61(t, dur, ctx):
    u = t / max(0.01, dur)
    im = build_base_canvas(ctx["grid_bg"], "研究流程、目标变更与三个踩坑", "从宏大目标一路收束 · 仅保留指定 3 个真实案例")
    d = ImageDraw.Draw(im)

    # Top horizontal evolution timeline
    d.line([(70, 156), (890, 156)], fill=ICE, width=3)
    milestones = [
        (140, "W3 → B5", "十万门缩至五门", ICE),
        (370, "M1–M3", "旧三层改为四因素", EMERALD),
        (600, "有限扩展", "收束可检验尺度", AMBER),
        (820, "选 S 整机", "保留 N7 对照", VIOLET),
    ]
    for mx, mt, md, col in milestones:
        d.ellipse([mx - 9, 147, mx + 9, 165], fill=col)
        draw_text_center(d, mx, 128, mt, size=14, fill=col)
        draw_text_center(d, mx, 182, md, size=11, fill=TEXT_DIM)

    # 3 red-cross incident cards
    cases = [
        (0.30, 46, "案例 ① T58 强制停机", "未齐器件出处、价格与\n停机排查就想转入汇报，\n被及时叫停清账。"),
        (0.50, 344, "案例 ② 1.3 s 静存误搬", "将受保护静存相干套入\n搬运计算期，直接掩盖\n了毫秒级的失相风险。"),
        (0.70, 642, "案例 ③ 长上下文遗忘", "对话过长混入旧假设，\n忘掉了先前指定的\n2025 Nature 实验基线。"),
    ]
    for th, cx, ttl, body in cases:
        if u >= th:
            draw_rounded_box(d, [cx, 224, cx + 272, 412], radius=10, fill=(32, 14, 22), outline=CRIMSON, width=2)
            draw_text_center(d, cx + 136, 256, "✕", size=24, fill=CRIMSON)
            draw_text_center(d, cx + 136, 290, ttl, size=15, fill=AMBER)
            for li, ln in enumerate(body.split("\n")):
                draw_text_center(d, cx + 136, 326 + li * 24, ln, size=12, fill=TEXT_MAIN)
    return im


def render_p62(t, dur, ctx):
    # Note: P6-2 includes the final 10s quiet end-credits card
    speech_dur = max(1.0, dur - 10.0)
    if t >= speech_dur:
        # Clean 10 s end-credits card (NO private disk paths!)
        im = make_grid_bg()
        d = ImageDraw.Draw(im)
        draw_rounded_box(d, [110, 74, 850, 466], radius=14, fill=(10, 19, 36), outline=ICE, width=2)
        draw_text_center(d, 480, 128, "S126-R 中性原子量子计算机", size=26, fill=TEXT_MAIN)
        draw_text_center(d, 480, 168, "阶段 IV-G 终审定稿（基于 R9）", size=17, fill=EMERALD)
        d.line([(200, 198), (760, 198)], fill=PANEL_BORDER, width=1)
        items = [
            "主报告（37 页）  ·  技术附录（12 页）  ·  研究历程与架构演化（5 页）",
            "电子附件包（1957 项）  ·  器件清单（410 行 / 2,458,899.61 USD）",
            "三维模型副本与可复现脚本  ·  中文字幕 SRT + 无字幕干净版",
            "配音：本地免费 edge-tts（zh-CN-YunyangNeural）",
        ]
        for idx, it in enumerate(items):
            draw_text_center(d, 480, 236 + idx * 36, it, size=13, fill=TEXT_MAIN)
        draw_text_center(d, 480, 402, "本片仅作光学讨论班课程设计与数值研究汇报", size=12, fill=AMBER)
        draw_text_center(d, 480, 428, "不构成实物验收、采购合同或容错通用量子计算已实现之证明", size=11, fill=TEXT_DIM)
        return im

    u = t / speech_dur
    if u < 0.45:
        im = build_base_canvas(ctx["grid_bg"], "和 AI 做长期研究 · 极简三列表", "完整覆盖 7 条「！」标记 + 第六部分档案重构")
        d = ImageDraw.Draw(im)
        rows = [
            ("一、目标与计划", "先写清成功标准；规划只审目标与预期成果", "防无止境加码"),
            ("一、目标与计划", "★ 允许难度逐步增加（重点解说）", "留能暴露故障的小题"),
            ("二、选方向", "警惕 AI 顺着你说；先给事实再听判断", "追问新增哪条证据"),
            ("二、选方向", "★ 先全局思考再修局部（重点解说）", "宏观把控防破旧果"),
            ("五、分工沟通", "汇报重点突出、简洁明了", "先结论/新旧值/代价"),
            ("五、分工沟通", "拉清红线，多窗分工", "防上下文过长变傻"),
            ("六、档案管理", "留档要能检索、判断和复用", "别堆「最终版」"),
        ]
        ty = 114
        draw_rounded_box(d, [40, ty, 920, ty + 30], radius=5, fill=(24, 42, 72))
        draw_text_left(d, 56, ty + 7, "大方向", size=12, fill=ICE)
        draw_text_left(d, 232, ty + 7, "心得概括", size=12, fill=ICE)
        draw_text_left(d, 690, ty + 7, "简短补充", size=12, fill=ICE)
        for i, (c1, c2, c3) in enumerate(rows):
            if u < i * 0.045:
                continue
            ry = ty + 36 + i * 38
            is_star = "★" in c2
            bg = (34, 28, 18) if is_star else (12, 22, 42)
            ol = GOLD if is_star else PANEL_BORDER
            draw_rounded_box(d, [40, ry, 920, ry + 32], radius=5, fill=bg, outline=ol, width=1)
            draw_text_left(d, 56, ry + 8, c1, size=11, fill=GOLD if is_star else TEXT_DIM)
            draw_text_left(d, 232, ry + 8, c2, size=12, fill=GOLD if is_star else TEXT_MAIN)
            draw_text_left(d, 690, ry + 8, c3, size=11, fill=TEXT_DIM)
        return im

    if u < 0.72:
        # Highlight 1: ramp diagram
        im = build_base_canvas(ctx["grid_bg"], "重点心得 ①：！允许难度逐步增加", "拆掉附加项 → 保留暴露同类故障的小题 → 逐档加回")
        d = ImageDraw.Draw(im)
        p = ease_out((u - 0.45) / 0.16)
        steps = [
            (130, 350, "最小诊断题", "留核心故障", EMERALD),
            (360, 290, "+ 真实搬运与回波", "测失相", ICE),
            (590, 230, "+ 噪声与读出", "做对照", AMBER),
            (820, 170, "+ 规模与速度", "回到目标", VIOLET),
        ]
        for idx, (sx, sy, st, sd, col) in enumerate(steps):
            if p >= idx * 0.22:
                draw_rounded_box(d, [sx - 85, sy, sx + 85, 400], radius=8, fill=(14, 26, 48), outline=col, width=2)
                draw_text_center(d, sx, sy + 20, st, size=13, fill=col)
                draw_text_center(d, sx, sy + 44, sd, size=11, fill=TEXT_MAIN)
        return im

    # Highlight 2: zoom-out global network diagram
    im = build_base_canvas(ctx["grid_bg"], "重点心得 ②：！先全局思考再修局部", "研究者本身要有宏观把控，先归因瓶颈再动手")
    d = ImageDraw.Draw(im)
    p = ease_io((u - 0.72) / 0.22)
    nodes = [
        (480, 262, "当前报错", CRIMSON),
        (250, 175, "码族", ICE),
        (710, 175, "码距", ICE),
        (200, 330, "路由搬运", AMBER),
        (480, 390, "读出模型", EMERALD),
        (760, 330, "相关噪声", VIOLET),
    ]
    cx0, cy0 = 480, 262
    for nx, ny, lbl, col in nodes[1:]:
        tx = cx0 + (nx - cx0) * p
        ty = cy0 + (ny - cy0) * p
        d.line([(cx0, cy0), (tx, ty)], fill=PANEL_BORDER, width=2)
        draw_rounded_box(d, [tx - 58, ty - 22, tx + 58, ty + 22], radius=8, fill=(14, 24, 44), outline=col, width=2)
        draw_text_center(d, tx, ty, lbl, size=13, fill=col)
    draw_rounded_box(d, [cx0 - 62, cy0 - 24, cx0 + 62, cy0 + 24], radius=10, fill=(44, 16, 22), outline=CRIMSON, width=2)
    draw_text_center(d, cx0, cy0, "单点报错", size=14, fill=CRIMSON)
    return im


RENDERERS = {
    "P1": render_p1,
    "P2": render_p2,
    "P3A": render_p3a,
    "P3B-1": render_p3b1,
    "P3B-2": render_p3b2,
    "P3B-3": render_p3b3,
    "P3B-4": render_p3b4,
    "P4A": render_p4a,
    "P4B": render_p4b,
    "P5": render_p5,
    "P6-1": render_p61,
    "P6-2": render_p62,
}


def find_active_sub(sentences, global_t):
    for s in sentences:
        if s["start_sec"] - 0.05 <= global_t <= s["end_sec"] + 0.12:
            return s["sub_text"]
    return None


def main():
    os.makedirs(SEG_MP4_DIR, exist_ok=True)
    with open(TIMINGS_JSON, "r", encoding="utf-8") as f:
        tl = json.load(f)

    print("Preloading short audition clips & real trajectory...", flush=True)
    ctx = {
        "grid_bg": make_grid_bg(),
        "macro_frames": extract_video_frames(os.path.join(AUD, "macro_cycles_5s.mp4"), max_frames=120),
        "micro_frames": extract_video_frames(os.path.join(AUD, "micro_styleA_preview_3s.mp4"), max_frames=72),
        "track": load_real_track(),
    }

    seg_mp4s = []
    segs = tl["segments"]
    for idx, seg in enumerate(segs):
        seg_id = seg["id"]
        st = float(seg["start_sec"])
        # Extend segment duration cleanly through the inter-segment gap (or 10s end card for last seg)
        if idx < len(segs) - 1:
            ed = float(segs[idx + 1]["start_sec"])
        else:
            ed = float(tl["total_sec"])
        dur = ed - st
        n_frames = max(1, int(round(dur * FPS)))
        out_clip = os.path.join(SEG_MP4_DIR, f"{seg_id}.mp4")
        seg_mp4s.append(out_clip)
        if os.path.exists(out_clip) and os.path.getsize(out_clip) > 50000 and seg_id in ("P1", "P2"):
            print(f"[SKIP] {seg_id:6s} reusing existing clip -> {out_clip}", flush=True)
            continue

        # Render unique frames at 12 fps and output at 24 fps (-r 24 dupes cleanly, 2x faster animatic!)
        ANIM_FPS = 12
        n_render = max(1, int(round(dur * ANIM_FPS)))
        cmd = [
            "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{WIDTH}x{HEIGHT}", "-r", str(ANIM_FPS), "-i", "-",
            "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-threads", "2", "-pix_fmt", "yuv420p", out_clip,
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        fn = RENDERERS[seg_id]
        speech_end = float(tl.get("speech_end_sec", ed))

        for fr in range(n_render):
            lt = fr / ANIM_FPS
            gt = st + lt
            is_end = (seg_id == "P6-2" and gt >= speech_end)
            frame = fn(lt, dur, ctx)
            sub = None if is_end else find_active_sub(seg["sentences"], gt)
            frame = draw_hud_and_sub(frame, seg_id, seg["title"], gt, st, float(seg["end_sec"]), sub, is_endcard=is_end)
            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed on {seg_id} (rc={rc})")
        print(f"[CLIP] {seg_id:6s} render={n_render:4d} out={n_frames:4d} dur={dur:6.2f}s -> {out_clip}", flush=True)

    # Concatenate video segments and mux full normalized audio
    lst_path = os.path.join(SEG_MP4_DIR, "concat.txt")
    with open(lst_path, "w", encoding="utf-8") as f:
        for p in seg_mp4s:
            esc = p.replace("'", "'\\''")
            f.write(f"file '{esc}'\n")

    cmd_mux = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", lst_path,
        "-i", FULL_WAV,
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        OUT_MP4,
    ]
    subprocess.run(cmd_mux, check=True)
    print(f"DONE ANIMATIC -> {OUT_MP4}", flush=True)


if __name__ == "__main__":
    main()
