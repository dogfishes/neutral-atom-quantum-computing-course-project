"""
Segment P6-1 (1920x1080 @ 24 fps, subtitle-free):
- P61_01..03: Research trajectory convergence timeline
- P61_04..07: Exactly 3 user-specified real pitfalls (plain human Chinese, NO cold T58 jargon!)
"""
import os
import sys
import numpy as np
from manim import (
    Scene, VGroup, Line, Dot, Circle, Rectangle, Arrow, Text,
    FadeIn, FadeOut, Create, LaggedStart, rate_functions,
    UP, DOWN, LEFT, RIGHT, ORIGIN,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cinema_style import (
    BG_BLACK, GOLD, BLUE, TERRA, OFFWHITE, MUTED, DIM, CARD_STROKE,
    get_segment_info, TimelineSync, add_dim_backdrop, make_glass_card,
    make_header, make_stamp,
)


class SegP61(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK
        seg = get_segment_info("P6-1")
        ts = TimelineSync(self, seg)

        add_dim_backdrop(self, "overview.png", opacity=0.10)
        self.add(make_stamp("研究历程与反思"))

        hdr = make_header("研究流程、目标收敛与三次踩坑", "从宏大题目收束到可核查的有限整机")
        ts.play_at(0.0, FadeIn(hdr, shift=DOWN * 0.12), run_time=0.65)

        # ---- 1. Convergence timeline (P61_02..03) ----
        axis = Line(np.array([-5.6, 0.55, 0.0]), np.array([5.6, 0.55, 0.0]), color=CARD_STROKE, stroke_width=2.6)
        milestones = [
            (-4.2, "百位级大挑战", "五次逻辑门短测试", BLUE, "目标一 · 题目收敛"),
            (0.0, "绝对理论极限", "M1–M3 与四因素权衡", GOLD, "目标二 · 评价收敛"),
            (4.2, "无限规模扩展", "有限扩展 · 落成整机", OFFWHITE, "目标三 · 路线收敛"),
        ]
        m_groups = []
        for x, old_t, new_t, col, cap in milestones:
            dot = Dot(np.array([x, 0.55, 0.0]), radius=0.13, color=col)
            ring = Circle(radius=0.25, color=col, stroke_width=1.4, stroke_opacity=0.5).move_to(dot)
            tc = Text(cap, font="Noto Sans SC", font_size=14, color=col).move_to(np.array([x, 1.45, 0.0]))
            to = Text(old_t, font="Noto Sans SC", font_size=19, color=DIM).move_to(np.array([x, -0.15, 0.0]))
            arr = Arrow(np.array([x, -0.45, 0.0]), np.array([x, -1.05, 0.0]), color=col, stroke_width=2.0, buff=0.0, max_tip_length_to_length_ratio=0.28)
            tn = Text(new_t, font="Noto Sans SC", font_size=21, weight="MEDIUM", color=OFFWHITE).move_to(np.array([x, -1.45, 0.0]))
            m_groups.append(VGroup(ring, dot, tc, to, arr, tn))

        ts.play_at(ts.cue_s("P61_01") + 1.6, Create(axis), FadeIn(m_groups[0], shift=UP * 0.16), run_time=0.85, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P61_03"), LaggedStart(FadeIn(m_groups[1], shift=UP * 0.16), FadeIn(m_groups[2], shift=UP * 0.16), lag_ratio=0.35), run_time=1.35)

        # ---- 2. Three real pitfalls (P61_04..07) ----
        ts.play_at(ts.cue_s("P61_04") - 0.15, FadeOut(VGroup(axis, *m_groups)), run_time=0.50)

        p_hdr = Text("三次真实踩坑复盘", font="Noto Sans SC", font_size=22, weight="MEDIUM", color=TERRA)
        p_hdr.move_to(np.array([-5.85, 2.05, 0.0]), aligned_edge=LEFT)
        ts.play_at(ts.cue_s("P61_04"), FadeIn(p_hdr, shift=RIGHT * 0.15), run_time=0.50)

        cases = [
            ("01", "未落实真实仪器被彻底叫停", "反复强调落实真实仪器，AI 却多次回复“尚未进行实机验证”", "结果：被彻底叫停 · 全盘清算"),
            ("02", "照搬论文指标未核查设备", "初温、寿命等关键指标直接套用论文数值，未核实能否做到", "教训：既未核查，也未清晰指出"),
            ("03", "长上下文变傻忘掉原始基线", "对话过长导致 AI 变傻、混入旧假设，偏离既定前提", "教训：竟忘掉 2025 Nature 基线"),
        ]
        c_ys = [1.05, -0.35, -1.75]
        c_groups = []
        for (num, title, desc, impact), cy in zip(cases, c_ys):
            card = make_glass_card(11.75, 1.12, center=np.array([0.0, cy, 0.0]), fill_opacity=0.84)
            accent = Rectangle(width=0.08, height=0.80, fill_color=TERRA, fill_opacity=0.9, stroke_width=0).move_to(np.array([-5.60, cy, 0.0]))
            tn = Text(num, font="Consolas", font_size=28, weight="MEDIUM", color=TERRA).move_to(np.array([-5.15, cy, 0.0]), aligned_edge=LEFT)
            tt = Text(title, font="Noto Sans SC", font_size=22, weight="MEDIUM", color=OFFWHITE).move_to(np.array([-4.30, cy + 0.20, 0.0]), aligned_edge=LEFT)
            td = Text(desc, font="Noto Sans SC", font_size=15, color=MUTED).move_to(np.array([-4.30, cy - 0.22, 0.0]), aligned_edge=LEFT)
            ti = Text(impact, font="Noto Sans SC", font_size=15, weight="MEDIUM", color=GOLD).move_to(np.array([5.55, cy, 0.0]), aligned_edge=RIGHT)
            c_groups.append(VGroup(card, accent, tn, tt, td, ti))

        ts.play_at(ts.cue_s("P61_05"), FadeIn(c_groups[0], shift=RIGHT * 0.22), run_time=0.75, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P61_06"),
                   c_groups[0].animate.set_opacity(0.62),
                   FadeIn(c_groups[1], shift=RIGHT * 0.22),
                   run_time=0.75, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P61_07"),
                   c_groups[1].animate.set_opacity(0.62),
                   FadeIn(c_groups[2], shift=RIGHT * 0.22),
                   run_time=0.75, rate_func=rate_functions.ease_out_cubic)

        ts.finish()
