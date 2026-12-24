"""
Shared low-saturation editorial cinema styling & exact timings_v2.json sync helpers
for ALL Stage 4 Manim CE 0.22.1 scenes (1920x1080 @ 24 fps, subtitle-free!).
"""
import json
import os
import numpy as np
from manim import (
    VGroup, Line, Rectangle, RoundedRectangle, Text, ImageMobject,
    interpolate_color, ManimColor, UP, DOWN, LEFT, RIGHT, ORIGIN,
)

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
TIMINGS_PATH = os.path.join(V_DIR, "audio", "timings_v2.json")
MACRO_STILLS = os.path.join(V_DIR, "renders_raw", "macro_stills")
BENCH_DIR = os.path.join(V_DIR, "视觉标杆")

VERSION_STAMP = "阶段 IV-H 逻辑重构版（基于 IV-G / R9）"

# Locked low-saturation cinema palette (approved benchmarks A..D)
BG_BLACK = "#000000"
BG_SOFT = "#05070D"
GOLD = "#C9A46B"
GOLD_BOT = "#2C2316"
BLUE = "#7AA2C7"
BLUE_BOT = "#182332"
TERRA = "#D47E6A"
TERRA_BOT = "#331E19"
OFFWHITE = "#ECE9E2"
MUTED = "#8B95A5"
DIM = "#5A6475"
CARD_FILL = "#0D121C"
CARD_STROKE = "#273347"
AXIS_GRAY = "#5C6573"
VIOLET_420 = "#8C6CE8"
RED_852 = "#C84B3E"

# Subtitle safe bottom zone: bottom ~11% kept completely clear in Manim (-4.0 .. -3.08)
SAFE_BOT_Y = -3.00


def load_timings():
    with open(TIMINGS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_segment_info(seg_id):
    data = load_timings()
    seg = data["segments"][seg_id]
    cues = [c for c in data["cues"] if c["seg_id"] == seg_id]
    slot_start = seg["slot_start"]
    # Relative cue timings inside segment slot [0, slot_dur]
    rel = {}
    for c in cues:
        rel[c["cue_id"]] = {
            "start": round(c["start"] - slot_start, 3),
            "end": round(c["end"] - slot_start, 3),
            "dur": c["dur"],
            "text": c["text"],
        }
    return {
        "slot_start": slot_start,
        "slot_end": seg["slot_end"],
        "slot_dur": seg["slot_dur"],
        "total_frames": int(round(seg["slot_dur"] * 24)),
        "cues": rel,
        "cues_list": cues,
    }


class TimelineSync:
    """Tracks elapsed Manim animation time and advances smoothly to exact cue timestamps."""
    def __init__(self, scene, seg_info):
        self.scene = scene
        self.seg = seg_info
        self.t = 0.0

    def cue_s(self, cue_id):
        return self.seg["cues"][cue_id]["start"]

    def cue_e(self, cue_id):
        return self.seg["cues"][cue_id]["end"]

    def wait_until(self, target_t):
        dt = target_t - self.t
        if dt > 0.042:  # >= 1 frame @ 24 fps
            self.scene.wait(dt)
            self.t += dt

    def play_at(self, target_t, *anims, run_time=0.6, rate_func=None):
        """Wait until target_t, then play animations for run_time (clamped safely if tight)."""
        self.wait_until(target_t)
        rt = max(0.08, run_time)
        kwargs = {"run_time": rt}
        if rate_func is not None:
            kwargs["rate_func"] = rate_func
        self.scene.play(*anims, **kwargs)
        self.t += rt

    def finish(self):
        target = self.seg["slot_dur"]
        dt = target - self.t
        if dt > 0.02:
            self.scene.wait(dt)
            self.t += dt


def make_gradient_bar(width, height, top_hex, bot_hex, upward=True, n_slices=28, horizontal=False):
    """Silky borderless gradient bar avoiding Cairo banding."""
    g = VGroup()
    c_top = ManimColor(top_hex)
    c_bot = ManimColor(bot_hex)
    height = max(0.015, height)
    width = max(0.015, width)
    if not horizontal:
        dh = height / n_slices
        for i in range(n_slices):
            t = (i + 0.5) / n_slices
            col = interpolate_color(c_bot, c_top, t)
            rect = Rectangle(width=width, height=dh * 1.14, fill_color=col, fill_opacity=1.0, stroke_width=0)
            y = (i * dh + dh * 0.5) if upward else -(i * dh + dh * 0.5)
            rect.move_to(UP * y)
            g.add(rect)
        cap_y = height if upward else -height
        cap = Line(LEFT * (width * 0.5) + UP * cap_y, RIGHT * (width * 0.5) + UP * cap_y,
                   color=c_top, stroke_width=1.4, stroke_opacity=0.88)
        g.add(cap)
    else:
        dw = width / n_slices
        for i in range(n_slices):
            t = (i + 0.5) / n_slices
            col = interpolate_color(c_bot, c_top, t)
            rect = Rectangle(width=dw * 1.14, height=height, fill_color=col, fill_opacity=1.0, stroke_width=0)
            rect.move_to(RIGHT * (i * dw + dw * 0.5))
            g.add(rect)
        cap = Line(RIGHT * width + DOWN * (height * 0.5), RIGHT * width + UP * (height * 0.5),
                   color=c_top, stroke_width=1.4, stroke_opacity=0.88)
        g.add(cap)
    return g


def make_error_bar(x, val_y, err_h, cap_w=0.22):
    p_lo = np.array([x, val_y - err_h, 0.0])
    p_hi = np.array([x, val_y + err_h, 0.0])
    return VGroup(
        Line(p_lo, p_hi, color=OFFWHITE, stroke_width=1.6, stroke_opacity=0.88),
        Line(p_lo + LEFT * cap_w * 0.5, p_lo + RIGHT * cap_w * 0.5, color=OFFWHITE, stroke_width=1.6, stroke_opacity=0.88),
        Line(p_hi + LEFT * cap_w * 0.5, p_hi + RIGHT * cap_w * 0.5, color=OFFWHITE, stroke_width=1.6, stroke_opacity=0.88),
    )


def make_glass_card(w, h, center=ORIGIN, fill_opacity=0.86, radius=0.14):
    return RoundedRectangle(
        corner_radius=radius, width=w, height=h,
        fill_color=CARD_FILL, fill_opacity=fill_opacity,
        stroke_color=CARD_STROKE, stroke_width=1.35,
    ).move_to(center)


def add_dim_backdrop(scene, filename="overview.png", opacity=0.16, y_shift=0.15):
    candidates = [
        os.path.join(MACRO_STILLS, filename),
        os.path.join(BENCH_DIR, filename),
        os.path.join(BENCH_DIR, "raw_b5_bg_1080p.png"),
        os.path.join(V_DIR, "试镜", "key_cycles_1080p_f060.png"),
    ]
    for p in candidates:
        if os.path.exists(p):
            img = ImageMobject(p)
            img.scale_to_fit_width(14.5)
            img.set_opacity(opacity)
            img.move_to(ORIGIN + UP * y_shift)
            scene.add(img)
            return img
    return None


def make_stamp(text_left="S126-R", extra=""):
    s = f"{text_left} · {VERSION_STAMP}" if not extra else f"{extra} · {VERSION_STAMP}"
    t = Text(s, font="Noto Sans SC", font_size=10.5, color=DIM)
    t.move_to(np.array([6.55, -2.96, 0.0]), aligned_edge=RIGHT)
    return t


def make_header(title, subtitle="", x=-6.45, y=3.28):
    t1 = Text(title, font="Noto Sans SC", font_size=28, weight="MEDIUM", color=OFFWHITE)
    t1.move_to(np.array([x, y, 0.0]), aligned_edge=LEFT)
    if subtitle:
        t2 = Text(subtitle, font="Noto Sans SC", font_size=15, color=MUTED)
        t2.next_to(t1, DOWN, buff=0.10, aligned_edge=LEFT)
        return VGroup(t1, t2)
    return VGroup(t1)
