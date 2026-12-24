"""
PIL/FFmpeg layered compositor for ALL 4 micro atom-motion segments:
  - seg_P3B-1.mp4 : P3B1Intro (Manim) + micro_load (Blender EEVEE) + P3B1Bars (Manim)
  - seg_P3B-2.mp4 : micro_b5_init (Blender EEVEE f=1..81) + cooling/encoding overlay
  - seg_P3B-3.mp4 : micro_b5_ancilla + micro_b5_cz_closeup (420+1015 nm schematic + 53S blockade ring)
  - seg_P3B-4.mp4 : micro_b5_cross + UPGRADED Microwave Echo (warm-gold global pulse wash + 4 breathing pulses, ZERO green oval!) + P3B4Bloch (Manim) + readout timeline

All outputs are 1920x1080 @ 24 fps, subtitle-free, strictly locked to slot_dur in timings_v2.json!
"""
import json
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
TIMINGS_PATH = os.path.join(V_DIR, "audio", "timings_v2.json")
RAW_DIR = os.path.join(V_DIR, "renders_raw")
COMP_DIR = os.path.join(V_DIR, "renders_comp")
HELPER_DIR = os.path.join(COMP_DIR, "_manim_helpers")
os.makedirs(COMP_DIR, exist_ok=True)

FONT_REG = r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf"
FONT_MED = r"C:\Windows\Fonts\Noto Sans SC Medium (TrueType).otf"
FONT_MONO = r"C:\Windows\Fonts\Consolas.ttf"
if not os.path.exists(FONT_MONO):
    FONT_MONO = r"C:\Windows\Fonts\consola.ttf"

VERSION_STAMP = "阶段 IV-H 逻辑重构版（基于 IV-G / R9）"
OFFWHITE = (236, 233, 226)
MUTED = (145, 154, 168)
DIM = (104, 112, 126)
GOLD = (201, 164, 107)
BLUE = (122, 162, 199)
TERRA = (212, 126, 106)
VIOLET = (168, 132, 255)

W, H = 1920, 1080
FPS = 24


def fnt(path, size):
    return ImageFont.truetype(path, int(round(size)))


def draw_text(draw, xy, text, font, fill, anchor="la", alpha=1.0, shadow=190, off=2):
    a = max(0.0, min(1.0, alpha))
    if a <= 0.01:
        return
    x, y = xy
    if shadow > 0:
        draw.text((x + off, y + off), text, font=font,
                  fill=(0, 0, 0, int(shadow * a)), anchor=anchor)
    draw.text((x, y), text, font=font, fill=fill[:3] + (int(255 * a),), anchor=anchor)


def draw_dashed_line(draw, p0, p1, color_rgba, width=2, dash=14, gap=12):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    s = 0.0
    while s < dist:
        e = min(dist, s + dash)
        draw.line([(x0 + ux * s, y0 + uy * s), (x0 + ux * e, y0 + uy * e)], fill=color_rgba, width=width)
        s += dash + gap


def load_seg(seg_id):
    data = json.load(open(TIMINGS_PATH, "r", encoding="utf-8"))
    seg = data["segments"][seg_id]
    cues = {c["cue_id"]: (c["start"] - seg["slot_start"], c["end"] - seg["slot_start"])
            for c in data["cues"] if c["seg_id"] == seg_id}
    return seg["slot_dur"], cues


def add_red_ambience(img_rgb, strength=0.11):
    arr = np.asarray(img_rgb, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    gx = (xx - w * 0.42) / (w * 0.44)
    gy = (yy - h * 0.48) / (h * 0.36)
    g = np.exp(-(gx * gx + gy * gy) * 1.15)
    arr[..., 0] = np.clip(arr[..., 0] + g * strength * 0.90, 0.0, 1.0)
    arr[..., 1] = np.clip(arr[..., 1] + g * strength * 0.14, 0.0, 1.0)
    arr[..., 2] = np.clip(arr[..., 2] + g * strength * 0.09, 0.0, 1.0)
    return arr


def add_warm_echo_wash(arr_float, intensity):
    """Gentle full-field warm-gold global microwave echo pulse wash (NO green oval!)."""
    if intensity <= 0.005:
        return arr_float
    h, w, _ = arr_float.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.55)
    ny = (yy - h * 0.48) / (h * 0.50)
    g = np.exp(-(nx * nx + ny * ny) * 0.9) * intensity * 0.22
    out = arr_float.copy()
    out[..., 0] = np.clip(out[..., 0] + g * 1.00, 0.0, 1.0)
    out[..., 1] = np.clip(out[..., 1] + g * 0.78, 0.0, 1.0)
    out[..., 2] = np.clip(out[..., 2] + g * 0.42, 0.0, 1.0)
    return out


def list_pngs(folder):
    if not os.path.isdir(folder):
        return []
    return sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(".png"))


def decode_mp4_frames(mp4_path):
    """Yield PIL RGB 1920x1080 frames from a helper Manim MP4."""
    cmd = [
        "ffmpeg", "-i", mp4_path,
        "-vf", f"scale={W}:{H}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    frame_bytes = W * H * 3
    frames = []
    while True:
        buf = proc.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        frames.append(Image.frombytes("RGB", (W, H), buf))
    proc.wait()
    return frames


def draw_micro_hud(d, title, phase_txt, phase_col, clock_ms, slow_txt, stats, show_scale=True, show_roles=False, note_extra=""):
    # Soft borderless dark corner scrim behind top-right clock so digits stay crisp over glowing atoms
    draw_text(d, (66, 46), title, fnt(FONT_MED, 34), OFFWHITE)
    draw_text(d, (68, 92), phase_txt, fnt(FONT_REG, 19), phase_col)

    rx = W - 70
    draw_text(d, (rx, 48), "实验时间", fnt(FONT_REG, 18), MUTED, anchor="ra")
    draw_text(d, (rx, 74), f"{clock_ms:6.3f} ms", fnt(FONT_MONO, 47), OFFWHITE, anchor="ra")
    draw_text(d, (rx, 130), slow_txt, fnt(FONT_REG, 15), DIM, anchor="ra")

    sy = 176
    for lbl, val, vcol in stats:
        draw_text(d, (rx - 150, sy), lbl, fnt(FONT_REG, 19), MUTED, anchor="ra")
        v_font = FONT_MONO if all(ord(ch) < 128 for ch in val) else FONT_MED
        draw_text(d, (rx, sy - 2), val, fnt(v_font, 22 if v_font == FONT_MONO else 20), vcol, anchor="ra")
        sy += 36

    if show_roles:
        draw_text(d, (68, 868), "●  逻辑块 A · 数据原子（25 颗）", fnt(FONT_REG, 17), BLUE)
        draw_text(d, (68, 898), "●  逻辑块 B · 移动光镊搬运（25 颗）", fnt(FONT_REG, 17), GOLD)

    if show_scale:
        bw = 140
        bx0 = W // 2 - bw // 2
        by = H - 118
        d.line([(bx0, by), (bx0 + bw, by)], fill=(232, 229, 222, 220), width=2)
        draw_text(d, (W // 2, by + 10), "10 μm（示意）", fnt(FONT_REG, 15), MUTED, anchor="ma")

    prov = f"光镊与原子为仿真示意 · 点径放大不代表波函数 · {VERSION_STAMP}"
    if note_extra:
        prov = f"{note_extra} · {prov}"
    draw_text(d, (W - 58, H - 140), prov, fnt(FONT_REG, 14), (128, 136, 150, 210), anchor="ra")


def encode_pipe(out_mp4, frame_iter):
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
        "-movflags", "+faststart",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for img in frame_iter:
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed rc={rc} for {out_mp4}")
    print(f"Saved {out_mp4}", flush=True)


def build_P3B1():
    dur, cues = load_seg("P3B-1")
    n_frames = int(round(dur * FPS))
    print(f"[P3B-1] dur={dur:.2f}s ({n_frames} frames)", flush=True)
    intro_frames = decode_mp4_frames(os.path.join(HELPER_DIR, "P3B1Intro.mp4"))
    bars_frames = decode_mp4_frames(os.path.join(HELPER_DIR, "P3B1Bars.mp4"))
    load_pngs = list_pngs(os.path.join(RAW_DIR, "micro_load"))
    t_load_s = cues["P3B1_04"][0]
    t_freeze_s = cues["P3B1_06"][0]
    t_06_end = cues["P3B1_06"][1]
    t_06b = cues["P3B1_06b"][0]
    t_06b_end = cues["P3B1_06b"][1]
    t_bars_s = cues["P3B1_07"][0]
    t_release_s = t_06b + 0.50 * (t_06b_end - t_06b)
    t_anc_s = t_freeze_s + 0.50 * (t_06_end - t_freeze_s)
    t_side_s = max(t_06b + 0.25, t_release_s - 0.80)
    FREEZE_IDX = min(133, max(0, len(load_pngs) - 1))

    def draw_zone_label(d, xy, text, color, alpha, anchor="mm", align="center"):
        a = max(0.0, min(1.0, alpha))
        if a <= 0.01:
            return
        font = fnt(FONT_MED, 18)
        bbox = d.multiline_textbbox(xy, text, font=font, anchor=anchor, align=align, spacing=4)
        pad_x, pad_y = 12, 6
        d.rounded_rectangle(
            [bbox[0] - pad_x, bbox[1] - pad_y, bbox[2] + pad_x, bbox[3] + pad_y],
            radius=6,
            fill=(8, 12, 20, int(195 * a)),
            outline=color + (int(115 * a),),
            width=1,
        )
        d.multiline_text((xy[0] + 1, xy[1] + 1), text, font=font,
                         fill=(0, 0, 0, int(180 * a)), anchor=anchor, align=align, spacing=4)
        d.multiline_text(xy, text, font=font,
                         fill=color + (int(255 * a),), anchor=anchor, align=align, spacing=4)

    def draw_zone_box(d, rect, color, alpha, width=2):
        a = max(0.0, min(1.0, alpha))
        if a <= 0.01:
            return
        d.rounded_rectangle(rect, radius=10,
                            fill=color + (int(16 * a),),
                            outline=color + (int(215 * a),),
                            width=width)

    def frames():
        for i in range(n_frames):
            t = i / FPS
            if t < t_load_s and intro_frames:
                idx = min(len(intro_frames) - 1, int((t / max(0.1, t_load_s)) * len(intro_frames)))
                yield intro_frames[idx]
            elif t < t_bars_s and load_pngs:
                if t < t_freeze_s:
                    u1 = (t - t_load_s) / max(0.1, t_freeze_s - t_load_s)
                    idx = min(FREEZE_IDX, int(u1 * FREEZE_IDX))
                    clock_ms = u1 * 13.0
                    slow_txt = "教学慢放 · 完整重排过程示意"
                    phase_txt = "侧槽与底行 28 颗储备原子逐个搬来补齐空位"
                    phase_col = GOLD
                    refill_str = f"{int(u1 * 25)} / 25"
                    rel_str = "0 / 24"
                elif t < t_release_s:
                    idx = FREEZE_IDX
                    clock_ms = 13.0
                    slow_txt = "计时已暂停 · 逐区标注 126 位分工"
                    phase_txt = "补位完成 · 暂停计时看清四类原子分工"
                    phase_col = GOLD
                    refill_str = "25 / 25"
                    rel_str = "0 / 24"
                else:
                    u2 = (t - t_release_s) / max(0.1, t_bars_s - t_release_s)
                    idx = min(len(load_pngs) - 1, FREEZE_IDX + int(u2 * (len(load_pngs) - 1 - FREEZE_IDX)))
                    clock_ms = 13.0 + u2 * 5.0
                    slow_txt = "计时恢复 · 释放两侧多余原子"
                    phase_txt = "清理补位侧槽多余原子 · 准备进入冷却编码"
                    phase_col = TERRA
                    refill_str = "25 / 25"
                    rel_str = f"{int(u2 * 24)} / 24"

                arr = add_red_ambience(Image.open(load_pngs[idx]).convert("RGB"), strength=0.10)
                base = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), "RGB")
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)

                # Sequential zone highlights during freeze & early release
                if t >= t_freeze_s:
                    fade_all = 1.0 if t < t_release_s else max(0.0, 1.0 - (t - t_release_s) / 0.90)
                    a_top = min(1.0, (t - t_freeze_s) / 0.45) * (0.48 if t >= t_anc_s else 1.0) * fade_all
                    a_mid = (0.0 if t < t_anc_s else min(1.0, (t - t_anc_s) / 0.45)) * (0.48 if t >= t_06b else 1.0) * fade_all
                    a_bot = (0.0 if t < t_06b else min(1.0, (t - t_06b) / 0.45)) * (0.48 if t >= t_side_s else 1.0) * fade_all
                    side_fade = 1.0 if t < t_release_s + 0.35 else max(0.0, 1.0 - (t - (t_release_s + 0.35)) / 1.40)
                    a_side = (0.0 if t < t_side_s else min(1.0, (t - t_side_s) / 0.40)) * side_fade

                    draw_zone_box(d, [692, 130, 1228, 372], BLUE, a_top)
                    draw_zone_label(d, (960, 404), "① 计算（数据）原子 · 50 颗（逻辑块 A / B）", BLUE, a_top, anchor="mm")

                    draw_zone_box(d, [680, 514, 1264, 804], GOLD, a_mid)
                    draw_zone_label(d, (960, 486), "② 纠错（辅助）原子 · 48 颗", GOLD, a_mid, anchor="mm")

                    draw_zone_box(d, [610, 828, 1310, 875], OFFWHITE, a_bot)
                    draw_zone_label(d, (960, 904), "③ 备用存储原子 · 28 颗", OFFWHITE, a_bot, anchor="mm")

                    draw_zone_box(d, [502, 62, 608, 824], TERRA, a_side)
                    draw_zone_box(d, [1312, 62, 1402, 730], TERRA, a_side)
                    draw_zone_label(d, (484, 444), "④ 补位侧槽\n（补齐后清理）", TERRA, a_side, anchor="rm", align="right")
                    draw_zone_label(d, (1422, 396), "④ 补位侧槽\n（补齐后清理）", TERRA, a_side, anchor="lm", align="left")

                draw_micro_hud(
                    d, "计算原子一生① · 储备补位与重排",
                    phase_txt, phase_col, clock_ms, slow_txt,
                    [("目标阵列", "126 位", OFFWHITE), ("补位动作", refill_str, GOLD), ("释放多余", rel_str, BLUE)],
                )
                if t_freeze_s <= t < t_release_s:
                    # Crisp vector pause icon + label beside clock (zero glyph fallback risk)
                    px_r = W - 360
                    d.rectangle([px_r - 12, 86, px_r - 6, 114], fill=GOLD + (240,))
                    d.rectangle([px_r - 2, 86, px_r + 4, 114], fill=GOLD + (240,))
                    draw_text(d, (px_r - 22, 87), "计时暂停", fnt(FONT_MED, 21), GOLD, anchor="ra")

                yield Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
            elif bars_frames:
                u = (t - t_bars_s) / max(0.1, dur - t_bars_s)
                idx = min(len(bars_frames) - 1, int(u * len(bars_frames)))
                yield bars_frames[idx]
            else:
                yield Image.new("RGB", (W, H), (0, 0, 0))

    encode_pipe(os.path.join(COMP_DIR, "seg_P3B-1.mp4"), frames())


def build_P3B2():
    dur, cues = load_seg("P3B-2")
    n_frames = int(round(dur * FPS))
    print(f"[P3B-2] dur={dur:.2f}s ({n_frames} frames)", flush=True)
    pngs = list_pngs(os.path.join(RAW_DIR, "micro_b5_init"))
    t_02 = cues["P3B2_02"][0]
    t_04 = cues["P3B2_04"][0]
    t_05 = cues["P3B2_05"][0]
    t_06 = cues["P3B2_06"][0]
    xs_a = [int(round(v)) for v in np.linspace(165, 801, 5)]
    xs_b = [int(round(v)) for v in np.linspace(1118, 1754, 5)]
    ys_ab = [int(round(v)) for v in np.linspace(181, 769, 5)]

    def frames():
        for i in range(n_frames):
            t = i / FPS
            u = t / max(0.1, dur)
            idx = min(len(pngs) - 1, int(u * (len(pngs) - 1)))
            arr = add_red_ambience(Image.open(pngs[idx]).convert("RGB"), strength=0.11)
            if 3.5 <= t <= 7.0:
                pulse = math.sin((t - 3.5) / 3.5 * math.pi) * 0.45
                arr = add_warm_echo_wash(arr, pulse)
            base = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), "RGB")
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            hx, hy = 483, 475
            if t >= t_02:
                ba = min(1.0, (t - t_02) / 0.8)
                d.rounded_rectangle([122, 138, 844, 812], radius=14, outline=BLUE + (int(120 * ba),), width=2)
                draw_text(d, (483, 842), "逻辑比特 A（25 数据原子）", fnt(FONT_MED, 21), BLUE, anchor="mm", alpha=ba)
                d.ellipse((hx - 24, hy - 24, hx + 24, hy + 24), outline=GOLD + (int(205 * ba),), width=2)
                draw_text(d, (hx, hy + 34), "追踪计算原子", fnt(FONT_REG, 14), GOLD, anchor="ma", alpha=ba)
            if t >= t_04:
                bb = min(1.0, (t - t_04) / 0.8)
                d.rounded_rectangle([1075, 138, 1797, 812], radius=14, outline=GOLD + (int(120 * bb),), width=2)
                draw_text(d, (1436, 842), "逻辑比特 B（25 数据原子）", fnt(FONT_MED, 21), GOLD, anchor="mm", alpha=bb)

            # P3B2_05: Local Raman pulse rings + phase-rotation arc on tracked atom
            if t >= t_05:
                fade_r = 1.0 if t < t_06 else max(0.0, 1.0 - (t - t_06) / 0.55)
                if fade_r > 0.01:
                    u_r = (t - t_05) / max(0.1, t_06 - t_05)
                    # Expanding translucent blue-gold Raman beam pulse rings
                    for k_ring in range(2):
                        ph = (u_r * 2.2 + k_ring * 0.5) % 1.0
                        rr = 26 + int(ph * 66)
                        ra = (1.0 - ph) * fade_r
                        rcol = BLUE if k_ring == 0 else GOLD
                        d.ellipse((hx - rr, hy - rr, hx + rr, hy + rr),
                                  outline=rcol + (int(210 * ra),), width=3)
                    # Subtle local vertical Raman waist glow
                    d.rectangle([hx - 14, 148, hx + 14, 804], fill=BLUE + (int(22 * fade_r),))
                    # Crisp phase-rotation arc & arrowhead around atom
                    arc_r = 56
                    sweep = 40 + int(min(1.0, u_r * 1.35) * 230)
                    d.arc((hx - arc_r, hy - arc_r, hx + arc_r, hy + arc_r),
                          start=-90, end=-90 + sweep, fill=GOLD + (int(235 * fade_r),), width=3)
                    ang_tip = math.radians(-90 + sweep)
                    tx_a = hx + arc_r * math.cos(ang_tip)
                    ty_a = hy + arc_r * math.sin(ang_tip)
                    ang_l = ang_tip - math.radians(145)
                    ang_r = ang_tip - math.radians(35)
                    d.polygon([
                        (tx_a, ty_a),
                        (tx_a + 12 * math.cos(ang_l), ty_a + 12 * math.sin(ang_l)),
                        (tx_a + 12 * math.cos(ang_r), ty_a + 12 * math.sin(ang_r)),
                    ], fill=GOLD + (int(240 * fade_r),))
                    draw_text(d, (960, 892), "局域拉曼光：翻转单原子内态 · 调准相对相位",
                              fnt(FONT_MED, 21), GOLD, anchor="mm", alpha=min(1.0, (t - t_05) / 0.35) * fade_r)

            # P3B2_06: Subtle nearest-neighbor entangling grid links across Block A & Block B
            if t >= t_06:
                ea = min(1.0, (t - t_06) / 0.75)
                pulse_e = 0.78 + 0.22 * math.sin((t - t_06) * 4.0)
                col_a = BLUE + (int(145 * ea * pulse_e),)
                col_b = GOLD + (int(135 * ea * pulse_e),)
                for r in range(5):
                    for c in range(5):
                        if c < 4:
                            d.line([(xs_a[c], ys_ab[r]), (xs_a[c + 1], ys_ab[r])], fill=col_a, width=2)
                            d.line([(xs_b[c], ys_ab[r]), (xs_b[c + 1], ys_ab[r])], fill=col_b, width=2)
                        if r < 4:
                            d.line([(xs_a[c], ys_ab[r]), (xs_a[c], ys_ab[r + 1])], fill=col_a, width=2)
                            d.line([(xs_b[c], ys_ab[r]), (xs_b[c], ys_ab[r + 1])], fill=col_b, width=2)
                draw_text(d, (960, 892), "双比特纠缠互联 → 25 颗数据原子连成受保护逻辑比特",
                          fnt(FONT_MED, 21), BLUE, anchor="mm", alpha=ea)

            temp_uk = 35.0 - 20.0 * min(1.0, t / 6.0)
            draw_micro_hud(
                d, "计算原子一生② · 冷却归零与编码",
                "降温至约 15 μK · 光泵浦归零 · 编成距离 5 表面码",
                BLUE, u * 0.55, "教学慢放 · 含冷却与初始化示意",
                [("估算温度", f"{temp_uk:4.1f} μK", BLUE), ("工作原子", "98 颗", OFFWHITE), ("码距", "d = 5", GOLD)],
                show_roles=False,
            )
            yield Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    encode_pipe(os.path.join(COMP_DIR, "seg_P3B-2.mp4"), frames())


def build_P3B3():
    dur, cues = load_seg("P3B-3")
    n_frames = int(round(dur * FPS))
    print(f"[P3B-3] dur={dur:.2f}s ({n_frames} frames)", flush=True)
    anc_pngs = list_pngs(os.path.join(RAW_DIR, "micro_b5_ancilla"))
    cz_pngs = list_pngs(os.path.join(RAW_DIR, "micro_b5_cz_closeup"))
    t_cz = cues["P3B3_02"][0]
    t_back = cues["P3B3_04"][0]
    t_ideal = cues["P3B3_05"][0]
    t_limit = cues["P3B3_06"][0]

    def frames():
        for i in range(n_frames):
            t = i / FPS
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            if t_cz <= t < t_back and cz_pngs:
                u = (t - t_cz) / max(0.1, t_back - t_cz)
                idx = min(len(cz_pngs) - 1, int(u * (len(cz_pngs) - 1)))
                arr = add_red_ambience(Image.open(cz_pngs[idx]).convert("RGB"), strength=0.08)
                p_glow = 0.5 + 0.5 * math.sin(u * math.pi * 2.0)
                base = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), "RGB")
                cx, cy = W // 2, H // 2
                r_blk = 225
                d.ellipse((cx - r_blk, cy - r_blk, cx + r_blk, cy + r_blk),
                          outline=(140, 108, 232, int(130 + 70 * p_glow)), width=2)
                draw_text(d, (cx, cy - r_blk - 24), "53S 里德堡阻塞区（双激发被抑制）",
                          fnt(FONT_REG, 18), VIOLET, anchor="mm")
                draw_micro_hud(
                    d, "计算原子一生③ · 里德堡纠缠门特写",
                    "420 nm 蓝紫光 + 1015 nm 红外光（示意）· 约 2.5 μm 配对",
                    VIOLET, 2.30 + u * 0.05, "教学慢放 · 门时隙 10 μs",
                    [("配对间距", "2.5 μm", OFFWHITE), ("门时隙", "10 μs", VIOLET), ("累计 CZ", "160 / 285", GOLD)],
                )
            else:
                u = (t / max(0.1, dur)) if t < t_cz else (t - t_back) / max(0.1, dur - t_back)
                idx = min(len(anc_pngs) - 1, int(u * (len(anc_pngs) - 1)))
                arr = add_red_ambience(Image.open(anc_pngs[idx]).convert("RGB"), strength=0.11)
                base = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), "RGB")
                if t < t_cz:
                    ph = "计算原子原地等待 · 辅助原子滑行至 2.5 μm 配对"
                    pcol = GOLD
                    st = [("辅助原子", "48 颗", GOLD), ("趟次", "1–2 / 7", OFFWHITE), ("累计 CZ", "80 / 285", GOLD)]
                elif t < t_ideal:
                    ph = "前两趟校验完成退回待读区 · 准备进入跨块计算"
                    pcol = GOLD
                    st = [("辅助原子", "48 颗", GOLD), ("趟次", "2 / 7", OFFWHITE), ("累计 CZ", "160 / 285", GOLD)]
                elif t < t_limit:
                    ph = "理想流程：中途拍辅助原子 → 经典计算机实时反馈纠错"
                    pcol = BLUE
                    st = [("辅助原子", "48 颗", BLUE), ("理想模式", "实时反馈", BLUE), ("累计 CZ", "160 / 285", GOLD)]
                else:
                    ph = "本机限制：全局破坏性成像 → 算完一起拍再离线译码"
                    pcol = TERRA
                    st = [("辅助原子", "48 颗", GOLD), ("本机模式", "离线译码", TERRA), ("累计 CZ", "160 / 285", GOLD)]
                draw_micro_hud(
                    d, "计算原子一生③ · 配对与辅助原子回溯", ph, pcol,
                    1.2 + (t / dur) * 7.8, "慢放：现实 1 秒 ≈ 画面 200 秒", st, show_roles=True,
                )
            yield Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    encode_pipe(os.path.join(COMP_DIR, "seg_P3B-3.mp4"), frames())


def build_P3B4():
    dur, cues = load_seg("P3B-4")
    n_frames = int(round(dur * FPS))
    print(f"[P3B-4] dur={dur:.2f}s ({n_frames} frames)", flush=True)
    cross_pngs = list_pngs(os.path.join(RAW_DIR, "micro_b5_cross"))
    bloch_frames = decode_mp4_frames(os.path.join(HELPER_DIR, "P3B4Bloch.mp4"))

    t_echo = cues["P3B4_05"][0]
    t_read = cues["P3B4_06"][0]
    t_dark = cues["P3B4_07"][0]
    t_bloch_start = t_echo + 1.0
    t_bloch_end = min(t_echo + 5.2, t_read - 0.35)

    def frames():
        for i in range(n_frames):
            t = i / FPS
            # Middle cutaway: crisp Bloch-equator phase-fan refocusing animation
            if t_bloch_start <= t < t_bloch_end and bloch_frames:
                u = (t - t_bloch_start) / max(0.1, t_bloch_end - t_bloch_start)
                idx = min(len(bloch_frames) - 1, int(u * len(bloch_frames)))
                yield bloch_frames[idx]
                continue

            u_all = t / max(0.1, dur)
            idx = min(len(cross_pngs) - 1, int(u_all * (len(cross_pngs) - 1)))
            arr = add_red_ambience(Image.open(cross_pngs[idx]).convert("RGB"), strength=0.11)

            if t_echo - 0.5 <= t < t_bloch_start + 0.2:
                p_cyc = (t - (t_echo - 0.5)) / 1.7 * 4.0
                breath = max(0.0, math.sin(p_cyc * math.pi)) ** 2
                arr = add_warm_echo_wash(arr, breath)

            base = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8), "RGB")
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            if "scrim_tr" not in locals():
                yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
                tr_a = np.exp(-(((xx_ - (W - 210.0)) / 310.0) ** 2 + ((yy_ - 145.0) / 195.0) ** 2)) * 0.78
                sa_ = np.zeros((H, W, 4), dtype=np.uint8)
                sa_[..., 3] = np.clip(tr_a * 255.0, 0, 255).astype(np.uint8)
                scrim_tr = Image.fromarray(sa_, mode="RGBA")
            ov = Image.alpha_composite(scrim_tr, ov)
            d = ImageDraw.Draw(ov)

            row_ys = [0.168, 0.306, 0.443, 0.581, 0.720]
            if t < t_echo:
                clock_ms = 12.1 + (t / max(0.1, t_echo)) * 17.2
                cz_cnt = min(285, 160 + int((t / max(0.1, t_echo)) * 125))
                for ry in row_ys:
                    draw_dashed_line(d, (int(W * 0.56), int(H * ry)), (int(W * 0.14), int(H * ry)),
                                     color_rgba=(201, 164, 107, 46), width=2, dash=10, gap=10)
                draw_micro_hud(
                    d, "计算原子一生④ · 跨块计算与读出",
                    "852 nm 移动光镊五趟跨块 · 完成五次逻辑受控非门",
                    GOLD, clock_ms, "慢放：现实 1 秒 ≈ 画面 200 秒",
                    [("跨块层数", f"{min(5, 1+int(t/3.5))} / 5", OFFWHITE), ("受控相位门", f"{cz_cnt} / 285", GOLD), ("活跃数据原子", "50", BLUE)],
                    show_roles=True,
                )
            elif t < t_read:
                draw_micro_hud(
                    d, "计算原子一生④ · 池外微波喇叭回波保护",
                    "池外微波喇叭穿插 XY4 四脉冲 · 定期翻转抵消相位漂移",
                    GOLD, 24.5, "池外微波喇叭全局回波示意",
                    [("保护方式", "XY4 回波", GOLD), ("受控相位门", "285 / 285", OFFWHITE), ("活跃数据原子", "50", BLUE)],
                    show_roles=True,
                )
            else:
                u_r = (t - t_read) / max(0.1, dur - t_read)
                clock_ms = 29.4 + u_r * 40.0
                draw_micro_hud(
                    d, "计算原子一生④ · 推除与曝光读出",
                    "推除一态 → 相机曝光约 15 ms · 全程约 70 ms（不含重启重试）",
                    BLUE, clock_ms, "读出阶段示意",
                    [("曝光窗口", "15 ms", BLUE), ("总时长", "≈ 70 ms", OFFWHITE), ("译码方式", "离线译码", MUTED)],
                    show_scale=True,
                )
                # Refined cinema readout timeline (fades in smoothly, thin glass pill track + luminous playhead)
                tl_a = min(1.0, (t - t_read) / 0.65)
                tx0, tx1, ty_mid = 280, 1640, 837
                tw = tx1 - tx0
                th_half = 3
                d.rounded_rectangle(
                    [tx0, ty_mid - th_half, tx1, ty_mid + th_half],
                    radius=3,
                    fill=(34, 44, 62, int(210 * tl_a)),
                    outline=(110, 126, 152, int(90 * tl_a)),
                    width=1,
                )
                f1, f2, f3 = 0.42, 0.64, 0.86
                x1, x2, x3 = tx0 + int(tw * f1), tx0 + int(tw * f2), tx0 + int(tw * f3)
                # Subtle phase fills along 6 px pill track
                d.rounded_rectangle([tx0, ty_mid - th_half, x1, ty_mid + th_half], radius=3,
                                    fill=(122, 162, 199, int(195 * tl_a)))
                d.rectangle([x1, ty_mid - th_half, x2, ty_mid + th_half],
                            fill=(112, 122, 138, int(155 * tl_a)))
                d.rectangle([x2, ty_mid - th_half, x3, ty_mid + th_half],
                            fill=(201, 164, 107, int(215 * tl_a)))
                d.rounded_rectangle([x3, ty_mid - th_half, tx1, ty_mid + th_half], radius=3,
                                    fill=(68, 78, 96, int(160 * tl_a)))
                # Subtle hairline ticks & 4 px glowing phase milestone dots
                for xm, col_m in [(tx0, BLUE), (x1, BLUE), (x2, GOLD), (x3, GOLD), (tx1, MUTED)]:
                    d.line([(xm, ty_mid - 8), (xm, ty_mid + 8)], fill=(236, 233, 226, int(95 * tl_a)), width=1)
                    d.ellipse((xm - 3, ty_mid - 3, xm + 3, ty_mid + 3), fill=col_m + (int(225 * tl_a),))
                # Softly animated luminous progress playhead gliding smoothly along track
                u_prog = max(0.0, min(1.0, clock_ms / 70.0))
                px_head = tx0 + int(tw * u_prog)
                head_col = GOLD if f2 <= u_prog <= f3 else BLUE
                d.ellipse((px_head - 11, ty_mid - 11, px_head + 11, ty_mid + 11), fill=head_col + (int(68 * tl_a),))
                d.ellipse((px_head - 6, ty_mid - 6, px_head + 6, ty_mid + 6), fill=head_col + (int(155 * tl_a),))
                d.ellipse((px_head - 3, ty_mid - 3, px_head + 3, ty_mid + 3), fill=OFFWHITE + (int(250 * tl_a),))
                # Cleanly spaced micro-labels below + start/end timestamps at track tips
                draw_text(d, (tx0 - 16, ty_mid), "0 ms", fnt(FONT_MONO, 14), DIM, anchor="rm", alpha=tl_a)
                draw_text(d, (tx1 + 16, ty_mid), "70 ms", fnt(FONT_MONO, 14), DIM, anchor="lm", alpha=tl_a)
                draw_text(d, ((tx0 + x1) // 2, ty_mid + 22), "计算 ≈ 29 ms", fnt(FONT_REG, 16), BLUE, anchor="ma", alpha=tl_a)
                draw_text(d, ((x1 + x2) // 2, ty_mid + 22), "稳定+准备 15 ms", fnt(FONT_REG, 16), MUTED, anchor="ma", alpha=tl_a)
                draw_text(d, ((x2 + x3) // 2, ty_mid + 22), "曝光 15 ms", fnt(FONT_MED, 16), GOLD, anchor="ma", alpha=tl_a)
                draw_text(d, ((x3 + tx1) // 2, ty_mid + 22), "排空 10 ms", fnt(FONT_REG, 16), MUTED, anchor="ma", alpha=tl_a)

                if t >= t_dark:
                    da = min(1.0, (t - t_dark) / 0.5)
                    d.rounded_rectangle([W // 2 - 410, 728, W // 2 + 410, 782], radius=8,
                                        fill=(13, 18, 28, int(225 * da)), outline=(212, 126, 106, int(200 * da)), width=1)
                    draw_text(d, (W // 2, 755), "曝光后暗点歧义：可能是正常推除，也可能是原子早已丢失",
                              fnt(FONT_MED, 20), TERRA, anchor="mm", alpha=da)

            yield Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    encode_pipe(os.path.join(COMP_DIR, "seg_P3B-4.mp4"), frames())


if __name__ == "__main__":
    targets = sys.argv[1:] if len(sys.argv) > 1 else ["P3B-1", "P3B-2", "P3B-3", "P3B-4"]
    if "P3B-1" in targets:
        build_P3B1()
    if "P3B-2" in targets:
        build_P3B2()
    if "P3B-3" in targets:
        build_P3B3()
    if "P3B-4" in targets:
        build_P3B4()
