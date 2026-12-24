"""
Manim CE 0.22.1 scene: Sample D (1080p PNG) & Clip 3 (720p 4.0 s MP4)
QEC Paired Option A Scorecard modeled closely on teacher Fig 12:
- Real dimmed Blender focal-plane backdrop (`raw_b5_bg_1080p.png`)
- Low-saturation vertical gradient bars: champagne-gold (#C9A46B -> #2C2316) vs slate steel-blue (#7AA2C7 -> #182332)
- Crisp white T-error bars & direct values
- ONE subtle dark translucent glass card on the right listing all 3 mandatory caveats + unrewritten baseline
- Strict IV-G red lines: Stage III-R5 measure-when-done bare pair, BOTH grouped (+1.24/+1.64 pp) AND per-site (-2.75/-0.14 pp)
"""
import os
import numpy as np
from manim import (
    Scene, VGroup, ImageMobject, Line, Rectangle, RoundedRectangle, Text,
    FadeIn, Create, GrowFromEdge, LaggedStart, rate_functions,
    UP, DOWN, LEFT, RIGHT, ORIGIN, DR, DL, UL, UR,
    interpolate_color, ManimColor,
)

BG_BLACK = "#000000"
GOLD_TOP = "#C9A46B"
GOLD_BOT = "#2C2316"
BLUE_TOP = "#7AA2C7"
BLUE_BOT = "#182332"
TERRA = "#D47E6A"
OFFWHITE = "#ECE9E2"
MUTED = "#8B95A5"
DIM = "#5A6475"
CARD_FILL = "#0D121C"
CARD_STROKE = "#273347"
AXIS_GRAY = "#5C6573"

BG_PATH = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作\视觉标杆\raw_b5_bg_1080p.png"


def make_gradient_bar(width, height, top_hex, bot_hex, upward=True, n_slices=28):
    """Build a silky smooth vertical gradient bar out of overlapping borderless strips."""
    g = VGroup()
    c_top = ManimColor(top_hex)
    c_bot = ManimColor(bot_hex)
    dh = height / n_slices
    for i in range(n_slices):
        # fraction t from 0 (at zero-baseline) to 1 (at tip)
        t = (i + 0.5) / n_slices
        col = interpolate_color(c_bot, c_top, t)
        # tiny overlap prevents hairline gaps in Cairo
        rect = Rectangle(width=width, height=dh * 1.12, fill_color=col, fill_opacity=1.0, stroke_width=0)
        if upward:
            rect.move_to(UP * (i * dh + dh * 0.5))
        else:
            rect.move_to(DOWN * (i * dh + dh * 0.5))
        g.add(rect)
    # Soft cap hairline at tip for crisp editorial polish
    cap_y = height if upward else -height
    cap = Line(LEFT * (width * 0.5) + UP * cap_y, RIGHT * (width * 0.5) + UP * cap_y,
               color=c_top, stroke_width=1.4, stroke_opacity=0.85)
    g.add(cap)
    return g


def make_error_bar(x, val_y, err_h, cap_w=0.22):
    """Crisp thin white T error bar centered at (x, val_y)."""
    p_lo = np.array([x, val_y - err_h, 0.0])
    p_hi = np.array([x, val_y + err_h, 0.0])
    return VGroup(
        Line(p_lo, p_hi, color=OFFWHITE, stroke_width=1.6, stroke_opacity=0.88),
        Line(p_lo + LEFT * cap_w * 0.5, p_lo + RIGHT * cap_w * 0.5, color=OFFWHITE, stroke_width=1.6, stroke_opacity=0.88),
        Line(p_hi + LEFT * cap_w * 0.5, p_hi + RIGHT * cap_w * 0.5, color=OFFWHITE, stroke_width=1.6, stroke_opacity=0.88),
    )


class QECScorecardScene(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK

        # 1. Real dimmed optical focal-plane backdrop (continuous universe with micro clips)
        if os.path.exists(BG_PATH):
            bg = ImageMobject(BG_PATH)
            bg.scale_to_fit_width(14.6)
            bg.set_opacity(0.18)
            bg.move_to(ORIGIN + UP * 0.35)
            self.add(bg)

        # Coordinate mapping for LEFT bar chart
        # Zero baseline at y = -0.02; range [-3.6 .. +2.6] pp
        y_zero = 0.02
        scale_y = 0.50  # units per pp
        x_left = -5.75
        x_right = -0.25

        def y_of(pp):
            return y_zero + pp * scale_y

        # Subtle header & inline legend above chart (borderless, generous air)
        hdr = Text("阶段 III-R5 · 做完即测裸组（选项 A 成对对照）", font="Noto Sans SC",
                   font_size=24, weight="MEDIUM", color=OFFWHITE)
        hdr.move_to(np.array([-2.95, 2.75, 0.0]))

        leg_g = VGroup(
            Rectangle(width=0.22, height=0.14, fill_color=GOLD_TOP, fill_opacity=1.0, stroke_width=0),
            Text("分组读出", font="Noto Sans SC", font_size=15, color=OFFWHITE),
        ).arrange(RIGHT, buff=0.10)
        leg_b = VGroup(
            Rectangle(width=0.22, height=0.14, fill_color=BLUE_TOP, fill_opacity=1.0, stroke_width=0),
            Text("逐位读出（同组对照）", font="Noto Sans SC", font_size=15, color=OFFWHITE),
        ).arrange(RIGHT, buff=0.10)
        legend = VGroup(leg_g, leg_b).arrange(RIGHT, buff=0.45)
        legend.next_to(hdr, DOWN, buff=0.16)

        # Editorial verdict line above each basis group (plenty of clearance above +1.64 error bar!)
        x_grp_x = -4.20
        x_grp_z = -1.68
        v_x = Text("逐位反转落后", font="Noto Sans SC", font_size=16, color=TERRA)
        v_x.move_to(np.array([x_grp_x, y_of(3.38), 0.0]))
        v_z = Text("逐位差距不显著", font="Noto Sans SC", font_size=16, color=GOLD_TOP)
        v_z.move_to(np.array([x_grp_z, y_of(3.38), 0.0]))

        # Zero baseline & subtle y ticks (no arrowheads)
        zero_line = Line(np.array([x_left, y_zero, 0.0]), np.array([x_right, y_zero, 0.0]),
                         color=AXIS_GRAY, stroke_width=1.5)
        y_ticks = VGroup()
        for pp in [-3, -2, -1, 0, 1, 2]:
            yy = y_of(pp)
            y_ticks.add(Line(np.array([x_left - 0.09, yy, 0.0]), np.array([x_left, yy, 0.0]),
                             color=AXIS_GRAY, stroke_width=1.1))
            lbl = Text(f"{pp:+d} pp" if pp != 0 else "0", font="Consolas", font_size=13, color=MUTED)
            lbl.next_to(np.array([x_left - 0.12, yy, 0.0]), LEFT, buff=0.06)
            y_ticks.add(lbl)

        # Group X bars
        bar_w = 0.78
        gap = 0.18
        bx_g = x_grp_x - (bar_w * 0.5 + gap * 0.5)
        bx_b = x_grp_x + (bar_w * 0.5 + gap * 0.5)
        bz_g = x_grp_z - (bar_w * 0.5 + gap * 0.5)
        bz_b = x_grp_z + (bar_w * 0.5 + gap * 0.5)

        b_xg = make_gradient_bar(bar_w, 1.24 * scale_y, GOLD_TOP, GOLD_BOT, upward=True).shift(RIGHT * bx_g + UP * y_zero)
        b_xb = make_gradient_bar(bar_w, 2.75 * scale_y, BLUE_TOP, BLUE_BOT, upward=False).shift(RIGHT * bx_b + UP * y_zero)
        b_zg = make_gradient_bar(bar_w, 1.64 * scale_y, GOLD_TOP, GOLD_BOT, upward=True).shift(RIGHT * bz_g + UP * y_zero)
        b_zb = make_gradient_bar(bar_w, 0.14 * scale_y, BLUE_TOP, BLUE_BOT, upward=False, n_slices=8).shift(RIGHT * bz_b + UP * y_zero)

        eb_xg = make_error_bar(bx_g, y_of(1.24), 0.35 * scale_y)
        eb_xb = make_error_bar(bx_b, y_of(-2.75), 0.38 * scale_y)
        eb_zg = make_error_bar(bz_g, y_of(1.64), 0.35 * scale_y)
        eb_zb = make_error_bar(bz_b, y_of(-0.14), 0.40 * scale_y)

        # Direct crisp value labels (large & unmistakable)
        l_xg = Text("+1.24", font="Consolas", font_size=22, color=GOLD_TOP).next_to(eb_xg, UP, buff=0.10)
        l_xb = Text("−2.75", font="Consolas", font_size=22, color=TERRA).next_to(eb_xb, DOWN, buff=0.10)
        l_zg = Text("+1.64", font="Consolas", font_size=22, color=GOLD_TOP).next_to(eb_zg, UP, buff=0.10)
        l_zb = VGroup(
            Text("−0.14", font="Consolas", font_size=22, color=BLUE_TOP),
            Text("不显著", font="Noto Sans SC", font_size=12, color=MUTED),
        ).arrange(DOWN, buff=0.03).next_to(eb_zb, DOWN, buff=0.10)

        # Basis labels directly below chart (clear separation beneath -2.75!)
        lbl_x = VGroup(
            Text("X 基", font="Noto Sans SC", font_size=23, weight="MEDIUM", color=OFFWHITE),
            Text("假设四项改善后", font="Noto Sans SC", font_size=12.5, color=MUTED),
        ).arrange(DOWN, buff=0.05).move_to(np.array([x_grp_x, -2.50, 0.0]))
        lbl_z = VGroup(
            Text("Z 基", font="Noto Sans SC", font_size=23, weight="MEDIUM", color=OFFWHITE),
            Text("假设四项改善后", font="Noto Sans SC", font_size=12.5, color=MUTED),
        ).arrange(DOWN, buff=0.05).move_to(np.array([x_grp_z, -2.50, 0.0]))

        # Footnote defining sign convention
        chart_foot = Text("指标 = 未编码减距离 5（正值 = 编码少出错）· 竖线为 ±1σ 误差",
                          font="Noto Sans SC", font_size=12, color=DIM)
        chart_foot.move_to(np.array([-2.95, -2.98, 0.0]))

        # ---------------- RIGHT: ONE Ultra-Clean Translucent Glass Card (Teacher Fig 12) ----------------
        card_w, card_h = 5.65, 4.55
        card_cx = 3.55
        card_cy = 0.02
        card_bg = RoundedRectangle(
            corner_radius=0.14, width=card_w, height=card_h,
            fill_color=CARD_FILL, fill_opacity=0.86,
            stroke_color=CARD_STROKE, stroke_width=1.4,
        ).move_to(np.array([card_cx, card_cy, 0.0]))

        card_hdr = Text("成立的三条必要前提与整机边界", font="Noto Sans SC",
                        font_size=19, weight="MEDIUM", color=BLUE_TOP)
        card_hdr.move_to(np.array([card_cx - card_w * 0.5 + 0.42, card_cy + card_h * 0.5 - 0.48, 0.0]), aligned_edge=LEFT)

        card_div = Line(
            np.array([card_cx - card_w * 0.5 + 0.38, card_cy + card_h * 0.5 - 0.80, 0.0]),
            np.array([card_cx + card_w * 0.5 - 0.38, card_cy + card_h * 0.5 - 0.80, 0.0]),
            color=CARD_STROKE, stroke_width=1.0,
        )

        # Column rows with generous vertical rhythm
        rows_data = [
            ("前提 1 · 四项改善", "尚未同时实证", TERRA),
            ("前提 2 · 读出模型", "逐位即反转", GOLD_TOP),
            ("前提 3 · 线路范围", "仅限 B5 短线路", GOLD_TOP),
            ("未改写 · 等时裸组", "仍落后裸原子", MUTED),
        ]
        row_groups = []
        row_ys = [card_cy + 0.88, card_cy + 0.14, card_cy - 0.60, card_cy - 1.34]
        for (ltxt, rtxt, rcol), ry in zip(rows_data, row_ys):
            left_t = Text(ltxt, font="Noto Sans SC", font_size=19, color=OFFWHITE)
            left_t.move_to(np.array([card_cx - card_w * 0.5 + 0.42, ry, 0.0]), aligned_edge=LEFT)
            right_t = Text(rtxt, font="Noto Sans SC", font_size=19, weight="MEDIUM", color=rcol)
            right_t.move_to(np.array([card_cx + card_w * 0.5 - 0.42, ry, 0.0]), aligned_edge=RIGHT)
            rg = VGroup(left_t, right_t)
            row_groups.append(rg)

        # Note inside bottom of card with clear air above it
        card_sub = Text("±1σ · 分组 +1.24 / +1.64 pp   逐位 −2.75 / −0.14 pp",
                        font="Noto Sans SC", font_size=11.5, color=DIM)
        card_sub.move_to(np.array([card_cx, card_cy - card_h * 0.5 + 0.34, 0.0]))

        # Bottom borderless subtitle & tiny version badge (zero overlap!)
        bottom_sub = Text("假设改善后分组看似领先，但换用逐位读出模型即反转，且三条前提缺一不可。",
                          font="Noto Sans SC", font_size=19.5, color="#F2EFE9")
        bottom_sub.to_edge(DOWN, buff=0.22)

        ver_note = Text("仿真 · 阶段 III-R5 · 阶段 IV-G 终审定稿（基于 R9）", font="Noto Sans SC",
                        font_size=10.5, color=DIM)
        ver_note.move_to(np.array([card_cx + card_w * 0.5, -2.98, 0.0]), aligned_edge=RIGHT)

        # ---------------- Smooth 4.0 s Animation Choreography ----------------
        self.add(bottom_sub, ver_note)
        self.play(
            FadeIn(hdr, shift=DOWN * 0.10),
            FadeIn(legend, shift=DOWN * 0.08),
            Create(zero_line),
            FadeIn(y_ticks),
            FadeIn(lbl_x),
            FadeIn(lbl_z),
            FadeIn(chart_foot),
            run_time=0.65,
            rate_func=rate_functions.ease_out_cubic,
        )
        # Grow gradient bars staggered from the zero line!
        self.play(
            LaggedStart(
                GrowFromEdge(b_xg, DOWN),
                GrowFromEdge(b_xb, UP),
                GrowFromEdge(b_zg, DOWN),
                GrowFromEdge(b_zb, UP),
                lag_ratio=0.14,
            ),
            run_time=1.05,
            rate_func=rate_functions.ease_out_cubic,
        )
        # Pop error bars, direct numeric labels, and editorial conclusions
        self.play(
            FadeIn(VGroup(eb_xg, eb_xb, eb_zg, eb_zb)),
            FadeIn(VGroup(l_xg, l_xb, l_zg, l_zb), shift=UP * 0.06),
            FadeIn(VGroup(v_x, v_z), shift=DOWN * 0.05),
            run_time=0.55,
            rate_func=rate_functions.ease_out_cubic,
        )
        # Slide in the single dark glass card & reveal its 4 rows crisply
        self.play(
            FadeIn(VGroup(card_bg, card_hdr, card_div, card_sub), shift=LEFT * 0.22),
            run_time=0.55,
            rate_func=rate_functions.ease_out_cubic,
        )
        self.play(
            LaggedStart(*[FadeIn(rg, shift=LEFT * 0.12) for rg in row_groups], lag_ratio=0.16),
            run_time=0.75,
            rate_func=rate_functions.ease_out_cubic,
        )
        self.wait(0.45)
