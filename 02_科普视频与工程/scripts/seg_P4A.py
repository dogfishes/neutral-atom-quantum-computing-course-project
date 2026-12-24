"""
Segment P4A (1920x1080 @ 24 fps, subtitle-free):
- P4A_01..03: 2^126 scaling wall -> 4-layer simulation flow
- P4A_04..05: Sample C upgraded dynamic 3D Gaussian optical-tweezer well + real utf-8-sig Verlet track
- P4A_06..07: Strictly separated independent samples (X_pass vs Z_loss) with explicit disclaimer
- P4A_08..10: Layers 3 & 4 + honest limitations card
"""
import csv
import math
import os
import sys
import numpy as np
from manim import (
    Scene, VGroup, VMobject, Line, DashedLine, Arrow, Dot, Circle, Rectangle,
    ImageMobject, Text, MathTex, ValueTracker, always_redraw,
    FadeIn, FadeOut, Create, LaggedStart, rate_functions, linear,
    UP, DOWN, LEFT, RIGHT, ORIGIN,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cinema_style import (
    V_DIR, BG_BLACK, GOLD, BLUE, TERRA, OFFWHITE, MUTED, DIM,
    CARD_FILL, CARD_STROKE, AXIS_GRAY,
    get_segment_info, TimelineSync, make_glass_card, make_header, make_stamp,
)

TRACK_CSV = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告\ⅣF\电子附件\09_收尾\07_阶段Ⅲ规划\Antigravity复核\ⅢB\3b_representative_tracks.csv"


def load_verlet_track(track_id="risk_lost_53_16.08uK"):
    """Always read with utf-8-sig to handle BOM! Zooms to escape window 21.42..22.032 ms."""
    ts, rs = [], []
    with open(TRACK_CSV, "r", encoding="utf-8-sig", newline="") as f:
        rdr = csv.DictReader(f)
        for r in rdr:
            if r.get("track_id") == track_id:
                t_ms = float(r["time_us"]) / 1000.0
                if 21.40 <= t_ms <= 22.05:
                    rx = float(r["x_um"]) - float(r["cx_trap_um"])
                    ry = float(r["y_um"]) - float(r["cy_trap_um"])
                    ts.append(t_ms)
                    rs.append(math.hypot(rx, ry))
    if not ts:
        raise ValueError(f"Track {track_id} window empty in {TRACK_CSV}")
    return np.array(ts), np.array(rs)


def make_smooth_bokeh_atom(pos, radius_core=0.075, color_core="#FFF4E0", color_edge=GOLD, layers=12):
    g = VGroup()
    for i in range(layers, 0, -1):
        frac = i / layers
        r = radius_core * (1.0 + 3.2 * frac * frac)
        op = 0.055 * ((1.0 - frac) ** 1.3 + 0.25)
        g.add(Dot(pos, radius=r, color=color_edge, fill_opacity=min(0.6, op), stroke_width=0))
    g.add(Dot(pos, radius=radius_core, color=color_core, fill_opacity=1.0, stroke_width=0))
    return g


class SegP4A(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK
        seg = get_segment_info("P4A")
        ts = TimelineSync(self, seg)
        self.add(make_stamp("分层物理仿真方法"))

        hdr = make_header("仿真方法：电脑里怎么算出来", "不解完整指数波函数，而是逐层计算误差再整机抽样")
        ts.play_at(0.0, FadeIn(hdr, shift=DOWN * 0.12), run_time=0.60)

        # ---- 1. 2^126 wall + 4-layer pipeline (P4A_01..03) ----
        big_math = MathTex("2^{126}", font_size=92, color=GOLD).move_to(np.array([-3.8, 0.55, 0.0]))
        big_cap = Text("完整纯态所需振幅数 · 无法直接硬算", font="Noto Sans SC", font_size=16, color=MUTED).next_to(big_math, DOWN, buff=0.28)
        big_g = VGroup(big_math, big_cap)

        layer_specs = [
            ("第 1 层", "随机装载与漏装估算", BLUE),
            ("第 2 层", "三维势阱搬运丢失", GOLD),
            ("第 3 层", "双原子门错误率", "#A288E8"),
            ("第 4 层", "汇入整机稳定子电路抽样", OFFWHITE),
        ]
        l_cards = []
        l_ys = [1.55, 0.55, -0.45, -1.55]
        for (tag, desc, col), ly in zip(layer_specs, l_ys):
            card = make_glass_card(5.55, 0.78, center=np.array([2.95, ly, 0.0]), fill_opacity=0.84)
            bar = Rectangle(width=0.07, height=0.52, fill_color=col, fill_opacity=0.9, stroke_width=0).move_to(np.array([0.42, ly, 0.0]))
            t1 = Text(tag, font="Noto Sans SC", font_size=16, weight="MEDIUM", color=col).move_to(np.array([0.75, ly, 0.0]), aligned_edge=LEFT)
            t2 = Text(desc, font="Noto Sans SC", font_size=17.5, color=OFFWHITE).move_to(np.array([1.95, ly, 0.0]), aligned_edge=LEFT)
            l_cards.append(VGroup(card, bar, t1, t2))

        # Subtle bracket & flow arrows showing Layers 1-3 feeding into Layer 4
        flow_spine = Line(np.array([6.05, 1.55, 0.0]), np.array([6.05, -1.55, 0.0]), color=GOLD, stroke_width=1.8, stroke_opacity=0.80)
        flow_taps = VGroup(
            Line(np.array([5.73, 1.55, 0.0]), np.array([6.05, 1.55, 0.0]), color=BLUE, stroke_width=1.6, stroke_opacity=0.85),
            Line(np.array([5.73, 0.55, 0.0]), np.array([6.05, 0.55, 0.0]), color=GOLD, stroke_width=1.6, stroke_opacity=0.85),
            Line(np.array([5.73, -0.45, 0.0]), np.array([6.05, -0.45, 0.0]), color="#A288E8", stroke_width=1.6, stroke_opacity=0.85),
            Arrow(np.array([6.05, -1.55, 0.0]), np.array([5.70, -1.55, 0.0]), buff=0.0, color=GOLD, stroke_width=2.0, max_tip_length_to_length_ratio=0.35),
        )
        flow_cap = Text("前三层局部算误差与丢失 ──▶ 汇入第四层整机抽样", font="Noto Sans SC",
                        font_size=14, color=GOLD).move_to(np.array([2.95, -2.30, 0.0]))
        flow_arrows = VGroup(flow_spine, flow_taps, flow_cap)

        ts.play_at(ts.cue_s("P4A_02"), FadeIn(big_g, shift=UP * 0.16), run_time=0.85, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P4A_03"), LaggedStart(*[FadeIn(c, shift=LEFT * 0.18) for c in l_cards], lag_ratio=0.16), run_time=1.25)
        ts.play_at(ts.t, FadeIn(flow_arrows, shift=LEFT * 0.08), run_time=0.55)

        # ---- 2. Dynamic 3D Gaussian Well + Real Verlet Escape (P4A_04..05) ----
        ts.play_at(ts.cue_s("P4A_05") - 0.55, FadeOut(VGroup(big_g, *l_cards, flow_arrows)), run_time=0.50)

        t_arr, rel_arr = load_verlet_track("risk_lost_53_16.08uK")
        t_min, t_max = float(t_arr[0]), float(t_arr[-1])

        # Left: Dynamic 3D projected Gaussian potential well
        well_cx, well_cy = -3.45, -0.35
        well_lbl = VGroup(
            MathTex(r"U(r) = -U_0 \exp\!\left(-2r^2/w_0^2\right)", font_size=22, color=BLUE),
            Text("三维高斯光镊势阱 · 速度 Verlet 积分（示意）", font="Noto Sans SC", font_size=13.5, color=MUTED),
        ).arrange(DOWN, buff=0.12).move_to(np.array([well_cx, 2.05, 0.0]))

        # Smooth 14-layer optical-red bokeh glow inside trap waist
        def well_proj(ux, uy):
            depth = 2.05 * math.exp(-2.0 * (ux * ux + uy * uy) / (1.15 * 1.15))
            px = well_cx + ux * 1.55 - uy * 0.52
            py = well_cy + 1.05 - depth + uy * 0.42
            return np.array([px, py, 0.0])

        prog = ValueTracker(0.0)

        def draw_well_grid():
            g = VGroup()
            p = prog.get_value()
            # Subtle horizontal shift showing moving tweezer
            shift_x = (p - 0.5) * 0.25
            for vy in np.linspace(-1.4, 1.4, 9):
                pts = [well_proj(ux, vy) + RIGHT * shift_x for ux in np.linspace(-1.6, 1.6, 33)]
                m = VMobject(stroke_color=BLUE, stroke_width=1.0, stroke_opacity=0.34)
                m.set_points_smoothly(pts)
                g.add(m)
            for vx in np.linspace(-1.6, 1.6, 11):
                pts = [well_proj(vx, uy) + RIGHT * shift_x for uy in np.linspace(-1.4, 1.4, 25)]
                m = VMobject(stroke_color=BLUE, stroke_width=1.0, stroke_opacity=0.28)
                m.set_points_smoothly(pts)
                g.add(m)
            # Atom oscillating inside well while r < 1.35 um, then rising smoothly over rim
            idx = min(len(t_arr) - 1, int(p * (len(t_arr) - 1)))
            rel_u = float(rel_arr[idx])
            if rel_u < 1.35:
                ux_clamped = float(np.clip(rel_u * 0.85 * math.cos(p * 18.0), -1.25, 1.25))
                atom_col = GOLD
            else:
                esc_frac = min(1.0, (rel_u - 1.35) / 2.2)
                ux_clamped = 1.05 + esc_frac * 0.55
                atom_col = TERRA
            pos = well_proj(ux_clamped, 0.0) + RIGHT * shift_x
            g.add(make_smooth_bokeh_atom(pos, radius_core=0.08, color_edge=atom_col, layers=10))
            return g

        well_dyn = always_redraw(draw_well_grid)

        # Right: Real Verlet curve (dx = atom - trap center)
        px0, px1 = 0.55, 6.05
        py0, py1 = -1.75, 1.55
        ax_x = Line(np.array([px0, py0, 0.0]), np.array([px1, py0, 0.0]), color=AXIS_GRAY, stroke_width=1.4)
        ax_y = Line(np.array([px0, py0, 0.0]), np.array([px0, py1, 0.0]), color=AXIS_GRAY, stroke_width=1.4)
        # Rim escape threshold r = 1.35 um (max r = 4.11 um at 22.032 ms)
        def map_pt(t_v, r_v):
            u = (t_v - t_min) / max(1e-6, t_max - t_min)
            v = r_v / 4.4
            return np.array([px0 + u * (px1 - px0), py0 + np.clip(v, 0.0, 1.0) * (py1 - py0), 0.0])

        rim_hi = DashedLine(map_pt(t_min, 1.35), map_pt(t_max, 1.35), color=TERRA, stroke_width=1.4, stroke_opacity=0.72)
        rim_lbl = Text("1.35 μm 阱沿越界阈值", font="Noto Sans SC", font_size=12.5, color=TERRA).move_to(np.array([px0 + 0.15, map_pt(t_min, 1.35)[1] + 0.22, 0.0]), aligned_edge=LEFT)
        p_title = Text("真实 Verlet 轨迹：径向偏离阱心 r(t) (μm)", font="Noto Sans SC", font_size=17, weight="MEDIUM", color=OFFWHITE).move_to(np.array([(px0 + px1) * 0.5, 2.05, 0.0]))
        t_lbl = Text(f"{t_min:.2f} ms", font="Consolas", font_size=12, color=MUTED).move_to(np.array([px0, py0 - 0.24, 0.0]), aligned_edge=LEFT)
        t_lbl2 = Text(f"{t_max:.3f} ms · r=4.11 μm", font="Noto Sans SC", font_size=12.5, color=TERRA).move_to(np.array([px1, py0 - 0.24, 0.0]), aligned_edge=RIGHT)

        def draw_curve():
            p = prog.get_value()
            n_show = max(2, int(p * len(t_arr)))
            pts = [map_pt(float(t_arr[i]), float(rel_arr[i])) for i in range(0, n_show, max(1, len(t_arr) // 180))]
            pts.append(map_pt(float(t_arr[n_show - 1]), float(rel_arr[n_show - 1])))
            m = VMobject(stroke_color=GOLD, stroke_width=2.8)
            m.set_points_as_corners(pts)
            end_d = Dot(pts[-1], radius=0.075, color=TERRA if rel_arr[n_show - 1] > 1.35 else OFFWHITE)
            return VGroup(m, end_d)

        curve_dyn = always_redraw(draw_curve)
        plot_frame = VGroup(well_lbl, ax_x, ax_y, rim_hi, rim_lbl, p_title, t_lbl, t_lbl2)

        ts.play_at(ts.t, FadeIn(plot_frame), run_time=0.55)
        self.add(well_dyn, curve_dyn)
        anim_dur = max(2.8, min(6.5, ts.cue_s("P4A_06") - ts.t - 0.6))
        ts.play_at(ts.t, prog.animate.set_value(1.0), run_time=anim_dur, rate_func=linear)

        # ---- 3. Strictly Separated Independent Examples (P4A_06..07) ----
        ts.play_at(ts.cue_s("P4A_06") - 0.15, FadeOut(VGroup(plot_frame, well_dyn, curve_dyn)), run_time=0.50)

        sep_hdr = Text("搬运仿真的两次独立运行（互无因果）", font="Noto Sans SC",
                       font_size=19, weight="MEDIUM", color=TERRA).move_to(np.array([0.0, 2.15, 0.0]))
        div_mid = Line(np.array([0.0, 1.65, 0.0]), np.array([0.0, -2.05, 0.0]), color=CARD_STROKE, stroke_width=2.0)

        lc = make_glass_card(5.85, 3.25, center=np.array([-3.30, -0.15, 0.0]), fill_opacity=0.82)
        lt1 = Text("独立运行 A · 通过", font="Noto Sans SC", font_size=22, weight="MEDIUM", color=BLUE).move_to(np.array([-3.30, 0.85, 0.0]))
        lt2 = Text("完整走完五次逻辑受控非门", font="Noto Sans SC", font_size=18, color=OFFWHITE).move_to(np.array([-3.30, 0.15, 0.0]))
        lt3 = Text("全部 285 次双比特门均按计划执行", font="Noto Sans SC", font_size=14.5, color=MUTED).move_to(np.array([-3.30, -0.50, 0.0]))
        left_p = VGroup(lc, lt1, lt2, lt3)

        rc = make_glass_card(5.85, 3.25, center=np.array([3.30, -0.15, 0.0]), fill_opacity=0.82)
        rt1 = Text("独立运行 B · 途中越界逃逸", font="Noto Sans SC", font_size=22, weight="MEDIUM", color=TERRA).move_to(np.array([3.30, 0.85, 0.0]))
        rt2 = Text("约 22.032 ms 越界逃逸", font="Noto Sans SC", font_size=18, color=OFFWHITE).move_to(np.array([3.30, 0.15, 0.0]))
        rt3 = Text("实际双比特门从 285 次降至 283 次", font="Noto Sans SC", font_size=14.5, color=GOLD).move_to(np.array([3.30, -0.50, 0.0]))
        right_p = VGroup(rc, rt1, rt2, rt3)

        ts.play_at(ts.cue_s("P4A_06"), FadeIn(sep_hdr), Create(div_mid), FadeIn(left_p, shift=RIGHT * 0.15), FadeIn(right_p, shift=LEFT * 0.15), run_time=0.90)

        # ---- 4. Layers 3-4 + Honest Limitations Card (P4A_08..10) ----
        ts.play_at(ts.cue_s("P4A_08") - 0.15, FadeOut(VGroup(sep_hdr, div_mid, left_p, right_p)), run_time=0.50)

        flow_specs = [
            (-4.2, "第 3 层 · 双原子门", "等效错误率约 1.07%", "#A288E8"),
            (0.0, "第 4 层 · 噪声与抽样", "热失相 + 有限脉宽回波\n+ 相机误判 → 稳定子电路", GOLD),
            (4.2, "输出 · 判错率分布", "与未编码对照组\n在同口径下公平比较", BLUE),
        ]
        f_cards = []
        for fx, ft, fd, fc in flow_specs:
            c = make_glass_card(3.55, 2.05, center=np.array([fx, 0.65, 0.0]), fill_opacity=0.86)
            bar = Line(c.get_left() + UP * 1.02, c.get_right() + UP * 1.02, color=fc, stroke_width=2.8)
            t1 = Text(ft, font="Noto Sans SC", font_size=18.5, weight="MEDIUM", color=fc).move_to(np.array([fx, 1.15, 0.0]))
            t2 = Text(fd, font="Noto Sans SC", font_size=15, color=OFFWHITE, line_spacing=1.3).move_to(np.array([fx, 0.25, 0.0]))
            f_cards.append(VGroup(c, bar, t1, t2))

        ts.play_at(ts.cue_s("P4A_08"), FadeIn(f_cards[0], shift=UP * 0.15), run_time=0.70)
        ts.play_at(ts.cue_s("P4A_09"), FadeIn(f_cards[1], shift=UP * 0.15), FadeIn(f_cards[2], shift=UP * 0.15), run_time=0.95)

        lim_card = make_glass_card(11.95, 1.25, center=np.array([0.0, -1.55, 0.0]), fill_opacity=0.88)
        lim_bar = Rectangle(width=0.08, height=0.88, fill_color=TERRA, fill_opacity=0.9, stroke_width=0).move_to(np.array([-5.70, -1.55, 0.0]))
        lim_t1 = Text("必须披露的仿真局限", font="Noto Sans SC", font_size=17, weight="MEDIUM", color=TERRA).move_to(np.array([-5.35, -1.28, 0.0]), aligned_edge=LEFT)
        lim_t2 = Text("① 一颗代表原子轨迹步长尚未收敛    ② 分段独立抽样未含慢漂移与全局相关噪声    ③ 未逐门耦合原子温度",
                      font="Noto Sans SC", font_size=14.5, color=OFFWHITE).move_to(np.array([-5.35, -1.74, 0.0]), aligned_edge=LEFT)
        lim_g = VGroup(lim_card, lim_bar, lim_t1, lim_t2)
        ts.play_at(ts.cue_s("P4A_10"), FadeIn(lim_g, shift=UP * 0.15), run_time=0.75)

        ts.finish()
