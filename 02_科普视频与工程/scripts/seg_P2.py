"""
Segment P2 (1920x1080 @ 24 fps, subtitle-free):
- P2_01..03: Three core questions (通用性 / 容错性 / 可扩展性)
- P2_04..07: Gracefully animated M1-M3 editorial list
- P2_07..08b: Redesigned M3 4-factor interactive lock/sweep graphic + concrete metrics callout
- P2_09..11: M2 main goal & lowered test difficulty (5-gate short test)
- P2_14: Clean 3-tier status summary
"""
import os
import sys
import numpy as np
from manim import (
    Scene, VGroup, Line, DashedLine, Circle, Dot, Rectangle, RoundedRectangle,
    Arrow, Text, ValueTracker, always_redraw,
    FadeIn, FadeOut, Create, Transform, LaggedStart, rate_functions,
    UP, DOWN, LEFT, RIGHT, ORIGIN,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cinema_style import (
    BG_BLACK, GOLD, BLUE, TERRA, OFFWHITE, MUTED, DIM,
    CARD_FILL, CARD_STROKE, AXIS_GRAY,
    get_segment_info, TimelineSync, add_dim_backdrop, make_glass_card,
    make_header, make_stamp,
)


class SegP2(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK
        seg = get_segment_info("P2")
        ts = TimelineSync(self, seg)

        add_dim_backdrop(self, "overview.png", opacity=0.15)
        self.add(make_stamp("评价框架与目标"))

        hdr = make_header("评价尺度与最终目标", "从三个基本问题出发 · M1 – M3")
        ts.play_at(0.0, FadeIn(hdr, shift=DOWN * 0.12), run_time=0.65, rate_func=rate_functions.ease_out_cubic)

        # ---- 1. Three core questions (P2_01..03) ----
        q_specs = [
            ("01", "通用性", "能否改程序跑不同算法", BLUE, -4.15),
            ("02", "容错性", "单个错误会不会扩散失控", GOLD, 0.0),
            ("03", "可扩展性", "加资源能否算更多比特、更深线路", OFFWHITE, 4.15),
        ]
        q_groups = []
        for idx_txt, title, desc, col, cx in q_specs:
            # Minimal geometric emblem (no heavy boxes!)
            ring = Circle(radius=0.58, color=col, stroke_width=2.0, stroke_opacity=0.85)
            num = Text(idx_txt, font="Consolas", font_size=22, color=col).move_to(ring)
            emblem = VGroup(ring, num).move_to(np.array([cx, 0.85, 0.0]))
            t_main = Text(title, font="Noto Sans SC", font_size=28, weight="MEDIUM", color=OFFWHITE)
            t_main.next_to(emblem, DOWN, buff=0.34)
            t_desc = Text(desc, font="Noto Sans SC", font_size=15.5, color=MUTED)
            t_desc.next_to(t_main, DOWN, buff=0.16)
            bar = Line(np.array([cx - 1.15, -1.05, 0.0]), np.array([cx + 1.15, -1.05, 0.0]),
                       color=col, stroke_width=1.4, stroke_opacity=0.55)
            q_groups.append(VGroup(emblem, t_main, t_desc, bar))

        ts.play_at(ts.cue_s("P2_01") + 0.5, FadeIn(q_groups[0], shift=UP * 0.2), run_time=0.85, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P2_02"), FadeIn(q_groups[1], shift=UP * 0.2), run_time=0.85, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P2_03"), FadeIn(q_groups[2], shift=UP * 0.2), run_time=0.85, rate_func=rate_functions.ease_out_cubic)

        # ---- 2. Gracefully animated M1–M3 editorial list (P2_04..07) ----
        ts.play_at(ts.cue_s("P2_04") - 0.15, *[FadeOut(g, shift=UP * 0.25) for g in q_groups], run_time=0.55)

        m_rows = [
            ("M1", "理论能力", "真实噪声下能否保护通用计算并有限扩展", BLUE),
            ("M2", "现实实现", "现有商用器件 + 少量简易自制件，能否装得出、跑得通", GOLD),
            ("M3", "性能优化", "在任务、资源、时间、失败率间权衡（不另设新门槛）", OFFWHITE),
        ]
        m_items = []
        m_ys = [1.55, 0.05, -1.45]
        for (code, name, desc, col), my in zip(m_rows, m_ys):
            accent = Rectangle(width=0.07, height=0.86, fill_color=col, fill_opacity=0.92, stroke_width=0)
            accent.move_to(np.array([-5.85, my, 0.0]))
            c_txt = Text(code, font="Consolas", font_size=34, weight="MEDIUM", color=col)
            c_txt.move_to(np.array([-5.15, my, 0.0]), aligned_edge=LEFT)
            n_txt = Text(name, font="Noto Sans SC", font_size=26, weight="MEDIUM", color=OFFWHITE)
            n_txt.move_to(np.array([-3.75, my + 0.16, 0.0]), aligned_edge=LEFT)
            d_txt = Text(desc, font="Noto Sans SC", font_size=16, color=MUTED)
            d_txt.move_to(np.array([-3.75, my - 0.24, 0.0]), aligned_edge=LEFT)
            sep = Line(np.array([-5.85, my - 0.68, 0.0]), np.array([5.85, my - 0.68, 0.0]),
                       color=CARD_STROKE, stroke_width=1.0, stroke_opacity=0.75)
            m_items.append(VGroup(accent, c_txt, n_txt, d_txt, sep))

        ts.play_at(ts.cue_s("P2_05"), FadeIn(m_items[0], shift=RIGHT * 0.22), run_time=0.75, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P2_06"),
                   m_items[0].animate.set_opacity(0.45),
                   FadeIn(m_items[1], shift=RIGHT * 0.22),
                   run_time=0.75, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P2_07"),
                   m_items[1].animate.set_opacity(0.45),
                   FadeIn(m_items[2], shift=RIGHT * 0.22),
                   run_time=0.75, rate_func=rate_functions.ease_out_cubic)

        # ---- 3. REDESIGNED M3 Four-Factor Interactive Lock/Sweep (NO balance scale!) ----
        t_swap = max(ts.cue_s("P2_08") - 0.6, ts.t + 0.2)
        ts.play_at(t_swap, *[FadeOut(it, shift=LEFT * 0.25) for it in m_items], run_time=0.55)

        f_hdr = Text("M3 · 四因素公平对比尺子（固定三项，测第四项边界）", font="Noto Sans SC",
                     font_size=22, weight="MEDIUM", color=GOLD)
        f_hdr.move_to(np.array([0.0, 2.02, 0.0]))

        axis_labels = [
            ("任务", "线路深度 · 逻辑门数"),
            ("资源", "原子数 · 激光功率 · 预算"),
            ("时间", "单轮耗时 · 启动等待"),
            ("失败率", "判错率 · 缺位混入"),
        ]
        axis_ys = [1.02, 0.14, -0.74, -1.62]
        x_a0, x_a1 = -2.35, 3.85

        static_axes = VGroup()
        sub_texts = []
        for (nm, sub), ay in zip(axis_labels, axis_ys):
            lt = Text(nm, font="Noto Sans SC", font_size=24, weight="MEDIUM", color=OFFWHITE)
            lt.move_to(np.array([-5.65, ay + 0.10, 0.0]), aligned_edge=LEFT)
            st = Text(sub, font="Noto Sans SC", font_size=13.5, color=MUTED)
            st.move_to(np.array([-5.65, ay - 0.24, 0.0]), aligned_edge=LEFT)
            sub_texts.append(st)
            track = Line(np.array([x_a0, ay, 0.0]), np.array([x_a1, ay, 0.0]),
                         color=CARD_STROKE, stroke_width=4.0)
            tick_l = Line(np.array([x_a0, ay - 0.14, 0.0]), np.array([x_a0, ay + 0.14, 0.0]), color=AXIS_GRAY, stroke_width=1.4)
            tick_r = Line(np.array([x_a1, ay - 0.14, 0.0]), np.array([x_a1, ay + 0.14, 0.0]), color=AXIS_GRAY, stroke_width=1.4)
            static_axes.add(lt, st, track, tick_l, tick_r)

        # Locked pins on first 3 axes
        lock_xs = [x_a0 + 2.45, x_a0 + 3.15, x_a0 + 2.75]
        lock_pins = VGroup()
        for i in range(3):
            px, py = lock_xs[i], axis_ys[i]
            bar_fill = Line(np.array([x_a0, py, 0.0]), np.array([px, py, 0.0]), color=BLUE, stroke_width=4.2, stroke_opacity=0.85)
            pin = Dot(np.array([px, py, 0.0]), radius=0.11, color=BLUE)
            tag = Text("固定", font="Noto Sans SC", font_size=13.5, color=BLUE)
            tag.move_to(np.array([x_a1 + 0.40, py, 0.0]), aligned_edge=LEFT)
            lock_pins.add(bar_fill, pin, tag)

        # Sweeping tracker on 4th axis (失败率边界)
        sweep_val = ValueTracker(0.72)
        ay4 = axis_ys[3]
        sweep_bar = always_redraw(lambda: Line(
            np.array([x_a0, ay4, 0.0]),
            np.array([x_a0 + (x_a1 - x_a0) * sweep_val.get_value(), ay4, 0.0]),
            color=GOLD, stroke_width=5.0,
        ))
        sweep_dot = always_redraw(lambda: Dot(
            np.array([x_a0 + (x_a1 - x_a0) * sweep_val.get_value(), ay4, 0.0]),
            radius=0.14, color=GOLD,
        ))
        sweep_halo = always_redraw(lambda: Circle(
            radius=0.28, color=GOLD, stroke_width=1.4, stroke_opacity=0.45,
        ).move_to(np.array([x_a0 + (x_a1 - x_a0) * sweep_val.get_value(), ay4, 0.0])))
        sweep_tag = Text("测边界", font="Noto Sans SC", font_size=14, weight="MEDIUM", color=GOLD)
        sweep_tag.move_to(np.array([x_a1 + 0.40, ay4, 0.0]), aligned_edge=LEFT)

        panel_4f = VGroup(f_hdr, static_axes, lock_pins, sweep_tag)
        ts.play_at(ts.t, FadeIn(f_hdr, shift=DOWN * 0.1), LaggedStart(*[FadeIn(a) for a in static_axes], lag_ratio=0.04), run_time=0.85)
        self.add(sweep_bar, sweep_dot, sweep_halo)
        ts.play_at(ts.t, FadeIn(lock_pins), FadeIn(sweep_tag), run_time=0.65)
        # Sweep smoothly across the 4th axis to illustrate boundary probing
        ts.play_at(ts.t, sweep_val.animate.set_value(0.28), run_time=1.4, rate_func=rate_functions.ease_in_out_cubic)
        ts.play_at(ts.t, sweep_val.animate.set_value(0.56), run_time=1.1, rate_func=rate_functions.ease_in_out_cubic)

        # Highlight concrete engineering metric subtitles on P2_08b
        t_08b = ts.cue_s("P2_08b")
        ts.play_at(
            t_08b,
            *[st.animate.set_color(GOLD).scale(1.06) for st in sub_texts],
            run_time=0.75,
            rate_func=rate_functions.ease_out_cubic,
        )
        ts.play_at(
            ts.t + 0.4,
            *[st.animate.scale(1.0 / 1.06) for st in sub_texts],
            run_time=0.65,
            rate_func=rate_functions.ease_in_out_cubic,
        )

        # ---- 4. M2 main goal & lowered test difficulty (P2_09..11) ----
        ts.play_at(
            ts.cue_s("P2_09") - 0.15,
            FadeOut(panel_4f), FadeOut(sweep_bar), FadeOut(sweep_dot), FadeOut(sweep_halo),
            run_time=0.55,
        )

        # Left column: M2 main focus card
        m2_card = make_glass_card(4.50, 3.20, center=np.array([-3.65, 0.0, 0.0]), fill_opacity=0.88)
        m2_bar = Line(
            m2_card.get_corner(UP + LEFT) + RIGHT * 0.14 + DOWN * 0.02,
            m2_card.get_corner(UP + RIGHT) + LEFT * 0.14 + DOWN * 0.02,
            color=GOLD, stroke_width=3.2,
        )
        m2_badge = Text("本次工作主目标", font="Noto Sans SC", font_size=15, weight="MEDIUM", color=GOLD)
        m2_badge.move_to(np.array([-3.65, 0.88, 0.0]))
        m2_title = Text("M2 · 现实实现", font="Noto Sans SC", font_size=28, weight="MEDIUM", color=OFFWHITE)
        m2_title.move_to(np.array([-3.65, 0.22, 0.0]))
        m2_sub1 = Text("先验证现有商用器件加少量自制件", font="Noto Sans SC", font_size=15.5, color=MUTED)
        m2_sub1.move_to(np.array([-3.65, -0.45, 0.0]))
        m2_sub2 = Text("能否装得出、跑得通", font="Noto Sans SC", font_size=16.5, color=OFFWHITE)
        m2_sub2.move_to(np.array([-3.65, -0.88, 0.0]))
        g_m2 = VGroup(m2_card, m2_bar, m2_badge, m2_title, m2_sub1, m2_sub2)

        div_v = DashedLine(np.array([-0.75, 2.05, 0.0]), np.array([-0.75, -2.15, 0.0]), color=CARD_STROKE, stroke_width=1.4)

        # Right column: high initial goal -> lowered 5-gate short test
        c_big = make_glass_card(5.40, 1.55, center=np.array([2.85, 1.15, 0.0]), fill_opacity=0.62)
        c_big_t1 = Text("早期验证目标过高", font="Noto Sans SC", font_size=22, color=MUTED).move_to(c_big.get_center() + UP * 0.28)
        c_big_t2 = Text("百位规模与海量门数 · 看不清小机瓶颈", font="Noto Sans SC", font_size=14.5, color=DIM).move_to(c_big.get_center() + DOWN * 0.26)
        g_big = VGroup(c_big, c_big_t1, c_big_t2)

        arr_down = Arrow(np.array([2.85, 0.28, 0.0]), np.array([2.85, -0.45, 0.0]),
                         color=GOLD, stroke_width=2.6, buff=0.0, max_tip_length_to_length_ratio=0.22)

        c_sm = make_glass_card(5.40, 1.55, center=np.array([2.85, -1.30, 0.0]), fill_opacity=0.90)
        c_sm_bar = Line(
            c_sm.get_corner(UP + LEFT) + RIGHT * 0.14 + DOWN * 0.02,
            c_sm.get_corner(UP + RIGHT) + LEFT * 0.14 + DOWN * 0.02,
            color=BLUE, stroke_width=3.0,
        )
        c_sm_t1 = Text("收缩为五步短测试", font="Noto Sans SC", font_size=22, weight="MEDIUM", color=OFFWHITE).move_to(c_sm.get_center() + UP * 0.28)
        c_sm_t2 = Text("连续五次逻辑受控非门 · 精准定位装载、门与等待误差", font="Noto Sans SC", font_size=14, color=BLUE).move_to(c_sm.get_center() + DOWN * 0.26)
        g_sm = VGroup(c_sm, c_sm_bar, c_sm_t1, c_sm_t2)

        ts.play_at(ts.cue_s("P2_09"), FadeIn(g_m2, shift=RIGHT * 0.18), run_time=0.80, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P2_10"), Create(div_v), FadeIn(g_big, shift=DOWN * 0.15), run_time=0.80, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P2_11"), Create(arr_down), FadeIn(g_sm, shift=DOWN * 0.15), g_big.animate.set_opacity(0.55), run_time=0.85, rate_func=rate_functions.ease_out_cubic)

        # ---- 5. Current Status Summary (P2_14) ----
        ts.play_at(
            ts.cue_s("P2_14") - 0.15,
            FadeOut(VGroup(g_m2, div_v, g_big, arr_down, g_sm)),
            run_time=0.50,
        )

        st_data = [
            ("M2", "设计与仿真", "已完成", BLUE, -4.15),
            ("M3", "权衡与调优", "局部探索", GOLD, 0.0),
            ("M1", "理论容错能力", "尚未通过", TERRA, 4.15),
        ]
        st_groups = []
        for code, lbl, val, col, cx in st_data:
            ring = Circle(radius=0.92, color=col, stroke_width=3.2, stroke_opacity=0.92).move_to(np.array([cx, 0.45, 0.0]))
            inner = Circle(radius=0.82, color=CARD_STROKE, stroke_width=1.0).move_to(ring)
            ct = Text(code, font="Consolas", font_size=36, weight="MEDIUM", color=OFFWHITE).move_to(ring)
            lt = Text(lbl, font="Noto Sans SC", font_size=18, color=MUTED).next_to(ring, DOWN, buff=0.35)
            vt = Text(val, font="Noto Sans SC", font_size=24, weight="MEDIUM", color=col).next_to(lt, DOWN, buff=0.14)
            st_groups.append(VGroup(ring, inner, ct, lt, vt))

        ts.play_at(
            ts.t,
            LaggedStart(*[FadeIn(g, shift=UP * 0.18) for g in st_groups], lag_ratio=0.28),
            run_time=1.35,
            rate_func=rate_functions.ease_out_cubic,
        )
        ts.finish()
