"""
Segment P4B (1920x1080 @ 24 fps, subtitle-free):
Batch 2 clean revision (zero metaphors: no 成绩单/体检/赛制/关灯排查, zero laser-power/zero-CZ slides):
1. P4B_01..03: Launch wait (~144 s vs ~16.4 s), single centered glass card (Fig 2 fixed, no right card)
2. P4B_05..07: Measure-when-done comparison (表 5.2, fixed legend margin)
3. P4B_09..12: Equal-wait ("陪等") control & echo value (表 5.3) + single-shot < 2%
4. P4B_14..15: 6-channel ablation chart (表 5.4)
5. P4B_16..21: Readout-model explainer + Y-axis + paired Option A scorecard + 3 caveats
6. P4B_26..27: Brand-new 3-card encoding-overhead summary + closing takeaway
"""
import os
import sys
import numpy as np
from manim import (
    Scene, VGroup, VMobject, Line, Rectangle, Dot, Text,
    FadeIn, FadeOut, Create, GrowFromEdge, LaggedStart, rate_functions,
    UP, DOWN, LEFT, RIGHT, ORIGIN,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cinema_style import (
    BG_BLACK, GOLD, GOLD_BOT, BLUE, BLUE_BOT, TERRA, TERRA_BOT,
    OFFWHITE, MUTED, DIM, CARD_FILL, CARD_STROKE, AXIS_GRAY,
    get_segment_info, TimelineSync, add_dim_backdrop, make_gradient_bar,
    make_error_bar, make_glass_card, make_header, make_stamp,
)


class SegP4B(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK
        seg = get_segment_info("P4B")
        ts = TimelineSync(self, seg)
        add_dim_backdrop(self, "raw_b5_bg_1080p.png", opacity=0.16, y_shift=0.35)
        self.add(make_stamp("整机性能与纠错表现评估"))

        hdr = make_header("整机性能与纠错表现评估", "以纠错为核心 · 严格区分两套对照口径")
        ts.play_at(0.0, FadeIn(hdr, shift=DOWN * 0.12), run_time=0.55)

        # ---- 1. Launch Wait Comparison (P4B_02..03) — Fig 2 FIXED ----
        c1 = make_glass_card(10.8, 3.65, center=np.array([0.0, -0.05, 0.0]), fill_opacity=0.86)
        c1_t = Text("开机等待时间对比（依据同类实验：75% 抓捕率 / 60 s 寿命）", font="Noto Sans SC",
                    font_size=19, weight="MEDIUM", color=BLUE).move_to(np.array([0.0, 1.18, 0.0]))
        b_strict = make_gradient_bar(7.40, 0.62, TERRA, TERRA_BOT, horizontal=True).move_to(np.array([-4.65, 0.16, 0.0]), aligned_edge=LEFT)
        b_strict_l = Text("严格规则 · 平均 ≈ 144 s", font="Noto Sans SC", font_size=16, color=OFFWHITE).next_to(b_strict, UP, buff=0.13, aligned_edge=LEFT)
        b_strict_v = Text("≈ 144 s", font="Consolas", font_size=20, color=TERRA).next_to(b_strict, RIGHT, buff=0.26)
        b_patch = make_gradient_bar(0.84, 0.62, GOLD, GOLD_BOT, horizontal=True).move_to(np.array([-4.65, -1.06, 0.0]), aligned_edge=LEFT)
        b_patch_l = Text("允许少量补位 · 平均 ≈ 16.4 s（缺位混入增多）", font="Noto Sans SC", font_size=16, color=GOLD).next_to(b_patch, UP, buff=0.13, aligned_edge=LEFT)
        b_patch_v = Text("≈ 16.4 s", font="Consolas", font_size=20, color=GOLD).next_to(b_patch, RIGHT, buff=0.26)
        p1_card = VGroup(c1, c1_t, b_strict_l, b_patch_l)
        p1_bars = VGroup(b_strict, b_strict_v, b_patch, b_patch_v)
        p1_all = VGroup(p1_card, p1_bars)

        ts.play_at(ts.cue_s("P4B_02"), FadeIn(p1_card, shift=UP * 0.14), run_time=0.70)
        ts.play_at(ts.cue_s("P4B_03"),
                   GrowFromEdge(b_strict, LEFT), GrowFromEdge(b_patch, LEFT),
                   FadeIn(b_strict_v), FadeIn(b_patch_v),
                   run_time=1.05, rate_func=rate_functions.ease_out_cubic)

        # ---- 2. Measure-When-Done Comparison (P4B_05..07, 表 5.2) ----
        ts.play_at(ts.cue_s("P4B_05") - 0.15, FadeOut(p1_all), run_time=0.45)

        s2_hdr = Text("口径一 · 做完五次逻辑门立刻读出（判错率 %，越低越好）", font="Noto Sans SC",
                      font_size=20, weight="MEDIUM", color=BLUE).move_to(np.array([0.0, 2.22, 0.0]))
        data_52 = [
            ("分组 · X 基", 9.83, 23.11, -4.35),
            ("分组 · Z 基", 9.78, 20.34, -1.45),
            ("逐位 · X 基", 6.37, 22.85, 1.45),
            ("逐位 · Z 基", 7.36, 19.40, 4.35),
        ]
        y_base = -1.60
        sc_y = 0.125
        axis_52 = Line(np.array([-5.85, y_base, 0.0]), np.array([5.85, y_base, 0.0]), color=AXIS_GRAY, stroke_width=1.4)
        bars_52 = VGroup()
        lbls_52 = VGroup()
        for nm, bare, d5, cx in data_52:
            b1 = make_gradient_bar(0.76, bare * sc_y, BLUE, BLUE_BOT, upward=True).shift(RIGHT * (cx - 0.45) + UP * y_base)
            b2 = make_gradient_bar(0.76, d5 * sc_y, TERRA, TERRA_BOT, upward=True).shift(RIGHT * (cx + 0.45) + UP * y_base)
            v1 = Text(f"{bare:.1f}%", font="Consolas", font_size=14, color=BLUE).next_to(b1, UP, buff=0.08)
            v2 = Text(f"{d5:.1f}%", font="Consolas", font_size=14, color=TERRA).next_to(b2, UP, buff=0.08)
            gn = Text(nm, font="Noto Sans SC", font_size=15.5, color=OFFWHITE).move_to(np.array([cx, y_base - 0.34, 0.0]))
            bars_52.add(b1, b2)
            lbls_52.add(v1, v2, gn)
        leg_52 = VGroup(
            Rectangle(width=0.22, height=0.14, fill_color=BLUE, fill_opacity=1, stroke_width=0),
            Text("未编码（两颗原子）", font="Noto Sans SC", font_size=14, color=OFFWHITE),
            Rectangle(width=0.22, height=0.14, fill_color=TERRA, fill_opacity=1, stroke_width=0),
            Text("距离 5 编码", font="Noto Sans SC", font_size=14, color=OFFWHITE),
        ).arrange(RIGHT, buff=0.18).move_to(np.array([0.0, 1.74, 0.0]))
        foot_52 = Text("现役冻结参数下：两种读出估计、两基全部落后，每百次多错十几次", font="Noto Sans SC",
                       font_size=14.5, color=TERRA).move_to(np.array([0.0, -2.42, 0.0]))

        ts.play_at(ts.cue_s("P4B_05"), FadeIn(s2_hdr), FadeIn(leg_52), Create(axis_52), run_time=0.65)
        ts.play_at(ts.cue_s("P4B_05") + 0.85, LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars_52], lag_ratio=0.10), run_time=1.25, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P4B_07"), FadeIn(lbls_52), FadeIn(foot_52), run_time=0.65)

        # ---- 3. Equal-Wait Control & Echo Value (P4B_09 & P4B_12, 表 5.3) ----
        ts.play_at(ts.cue_s("P4B_09") - 0.15, FadeOut(VGroup(s2_hdr, leg_52, axis_52, bars_52, lbls_52, foot_52)), run_time=0.45)

        s3_hdr = Text("口径切换 · 让未编码原子在阱里等待编码原子一起读出", font="Noto Sans SC",
                      font_size=19.5, weight="MEDIUM", color=GOLD).move_to(np.array([0.0, 2.08, 0.0]))
        data_53 = [
            ("关闭回波", 49.8, TERRA, -3.90),
            ("开回波（小残差）", 30.5, GOLD, -1.30),
            ("理想回波", 24.9, MUTED, 1.30),
            ("等时未编码原子", 9.8, BLUE, 3.90),
        ]
        yb3 = -1.55
        sy3 = 0.056
        ax3 = Line(np.array([-5.6, yb3, 0.0]), np.array([5.6, yb3, 0.0]), color=AXIS_GRAY, stroke_width=1.4)
        bs3, ls3 = VGroup(), VGroup()
        for nm, val, col, cx in data_53:
            bot = TERRA_BOT if col == TERRA else (GOLD_BOT if col == GOLD else BLUE_BOT)
            b = make_gradient_bar(1.15, val * sy3, col, bot, upward=True).shift(RIGHT * cx + UP * yb3)
            vt = Text(f"{val:.1f}%", font="Consolas", font_size=17, color=col).next_to(b, UP, buff=0.10)
            nt = Text(nm, font="Noto Sans SC", font_size=15, color=OFFWHITE).move_to(np.array([cx, yb3 - 0.34, 0.0]))
            bs3.add(b)
            ls3.add(vt, nt)
        note_53 = Text("即使开启回波，同样等待时间下编码组仍多错约 20 个百分点",
                       font="Noto Sans SC", font_size=15.5, color=TERRA).move_to(np.array([0.0, -2.42, 0.0]))

        ts.play_at(ts.cue_s("P4B_09"), FadeIn(s3_hdr), Create(ax3), run_time=0.60)
        ts.play_at(ts.cue_s("P4B_12"),
                   LaggedStart(*[GrowFromEdge(b, DOWN) for b in bs3], lag_ratio=0.14),
                   FadeIn(ls3), FadeIn(note_53),
                   run_time=1.25, rate_func=rate_functions.ease_out_cubic)

        # ---- 4. 6-Channel Ablation Chart (P4B_14..15, 表 5.4) ----
        ts.play_at(ts.cue_s("P4B_14") - 0.15, FadeOut(VGroup(s3_hdr, ax3, bs3, ls3, note_53)), run_time=0.45)

        s4_hdr = Text("六类误差逐一关闭排查（距离 5 减未编码，单位 pp）", font="Noto Sans SC",
                      font_size=19, weight="MEDIUM", color=OFFWHITE).move_to(np.array([0.0, 2.08, 0.0]))
        abl_data = [
            ("全部开启（基线）", 11.11, MUTED),
            ("关闭 CZ 门错误", 3.19, GOLD),
            ("关闭判读错误", 5.27, BLUE),
            ("关闭等待相位噪声", 6.13, BLUE),
            ("关闭单比特 H 错误", 7.73, BLUE),
            ("关闭缺位与损失", 8.40, BLUE),
            ("关闭初态错误", 10.30, BLUE),
        ]
        x_ab0 = -1.60
        sc_ab = 0.56
        ab_line = Line(np.array([x_ab0, 1.55, 0.0]), np.array([x_ab0, -2.05, 0.0]), color=OFFWHITE, stroke_width=1.6, stroke_opacity=0.75)
        ab_zero = Text("0（追平门槛）", font="Noto Sans SC", font_size=12, color=MUTED).next_to(ab_line, DOWN, buff=0.10)
        ab_rows = VGroup()
        for idx, (nm, gap, col) in enumerate(abl_data):
            ry = 1.25 - idx * 0.50
            bot = GOLD_BOT if col == GOLD else BLUE_BOT
            lbl = Text(nm, font="Noto Sans SC", font_size=15, color=OFFWHITE if col == GOLD else MUTED).move_to(np.array([x_ab0 - 0.25, ry, 0.0]), aligned_edge=RIGHT)
            bar = make_gradient_bar(gap * sc_ab, 0.30, col, bot, horizontal=True).move_to(np.array([x_ab0, ry, 0.0]), aligned_edge=LEFT)
            val = Text(f"+{gap:.2f} pp", font="Consolas", font_size=14, color=col).next_to(bar, RIGHT, buff=0.14)
            ab_rows.add(VGroup(lbl, bar, val))
        ab_foot = Text("单项清零无一能跨过零线 · 双比特门排第一，但仍须协同改善", font="Noto Sans SC",
                       font_size=14.5, color=TERRA).move_to(np.array([0.0, -2.62, 0.0]))

        ts.play_at(ts.cue_s("P4B_14"), FadeIn(s4_hdr), Create(ab_line), FadeIn(ab_zero), run_time=0.55)
        ts.play_at(ts.cue_s("P4B_14") + 0.75, LaggedStart(*[FadeIn(r, shift=RIGHT * 0.16) for r in ab_rows], lag_ratio=0.12), run_time=1.35)
        ts.play_at(ts.cue_s("P4B_15"), FadeIn(ab_foot), run_time=0.55)

        # ---- 5. Fig 4 UPGRADED: Readout-Model Explainer + Y-Axis + Paired Option A (P4B_16..21) ----
        ts.play_at(ts.cue_s("P4B_16") - 0.15, FadeOut(VGroup(s4_hdr, ab_line, ab_zero, ab_rows, ab_foot)), run_time=0.45)

        y_zero = 0.02
        scale_y = 0.46
        x_left, x_right = -5.65, -0.25
        y_of = lambda pp: y_zero + pp * scale_y

        d_hdr = Text("回到做完即测 · 四项假设改善后（成对对照）", font="Noto Sans SC",
                     font_size=20.5, weight="MEDIUM", color=OFFWHITE).move_to(np.array([-2.95, 2.42, 0.0]))
        leg_d = VGroup(
            Rectangle(width=0.22, height=0.14, fill_color=GOLD, fill_opacity=1, stroke_width=0),
            Text("分组读出模型", font="Noto Sans SC", font_size=14, color=OFFWHITE),
            Rectangle(width=0.22, height=0.14, fill_color=BLUE, fill_opacity=1, stroke_width=0),
            Text("逐位读出模型", font="Noto Sans SC", font_size=14, color=OFFWHITE),
        ).arrange(RIGHT, buff=0.18).next_to(d_hdr, DOWN, buff=0.12)

        x_gx, x_gz = -4.15, -1.65
        zero_l = Line(np.array([x_left, y_zero, 0.0]), np.array([x_right, y_zero, 0.0]), color=AXIS_GRAY, stroke_width=1.5)
        y_axis_l = Line(np.array([x_left, y_of(-3.2), 0.0]), np.array([x_left, y_of(2.65), 0.0]), color=AXIS_GRAY, stroke_width=1.4)
        y_ax_lbl = Text("未编码 − 编码出错率（pp）", font="Noto Sans SC", font_size=13.5, color=OFFWHITE).move_to(np.array([x_left - 0.62, y_of(2.96), 0.0]), aligned_edge=LEFT)
        dir_up = Text("↑ 朝上：编码更准", font="Noto Sans SC", font_size=12, color=GOLD).move_to(np.array([x_right, y_of(2.35), 0.0]), aligned_edge=RIGHT)
        dir_dn = Text("↓ 朝下：未编码更准", font="Noto Sans SC", font_size=12, color=BLUE).move_to(np.array([x_right, y_of(-3.12), 0.0]), aligned_edge=RIGHT)
        y_ticks = VGroup()
        for pp in [-3, -2, -1, 0, 1, 2]:
            yy = y_of(pp)
            y_ticks.add(Line(np.array([x_left - 0.08, yy, 0.0]), np.array([x_left, yy, 0.0]), color=AXIS_GRAY, stroke_width=1.1))
            y_ticks.add(Text(f"{pp:+d} pp" if pp != 0 else "0", font="Consolas", font_size=12, color=MUTED).next_to(np.array([x_left - 0.11, yy, 0.0]), LEFT, buff=0.05))

        bw, gap = 0.78, 0.18
        bxg = make_gradient_bar(bw, 1.24 * scale_y, GOLD, GOLD_BOT, upward=True).shift(RIGHT * (x_gx - bw * 0.5 - gap * 0.5) + UP * y_zero)
        bxb = make_gradient_bar(bw, 2.75 * scale_y, BLUE, BLUE_BOT, upward=False).shift(RIGHT * (x_gx + bw * 0.5 + gap * 0.5) + UP * y_zero)
        bzg = make_gradient_bar(bw, 1.64 * scale_y, GOLD, GOLD_BOT, upward=True).shift(RIGHT * (x_gz - bw * 0.5 - gap * 0.5) + UP * y_zero)
        bzb = make_gradient_bar(bw, 0.14 * scale_y, BLUE, BLUE_BOT, upward=False, n_slices=8).shift(RIGHT * (x_gz + bw * 0.5 + gap * 0.5) + UP * y_zero)

        ebxg = make_error_bar(x_gx - bw * 0.5 - gap * 0.5, y_of(1.24), 0.35 * scale_y)
        ebxb = make_error_bar(x_gx + bw * 0.5 + gap * 0.5, y_of(-2.75), 0.38 * scale_y)
        ebzg = make_error_bar(x_gz - bw * 0.5 - gap * 0.5, y_of(1.64), 0.35 * scale_y)
        ebzb = make_error_bar(x_gz + bw * 0.5 + gap * 0.5, y_of(-0.14), 0.40 * scale_y)

        lxg = Text("+1.24", font="Consolas", font_size=20, color=GOLD).next_to(ebxg, UP, buff=0.08)
        lxb = Text("−2.75", font="Consolas", font_size=20, color=TERRA).next_to(ebxb, DOWN, buff=0.08)
        lzg = Text("+1.64", font="Consolas", font_size=20, color=GOLD).next_to(ebzg, UP, buff=0.08)
        lzb = VGroup(Text("−0.14", font="Consolas", font_size=20, color=BLUE), Text("打平", font="Noto Sans SC", font_size=12, color=MUTED)).arrange(DOWN, buff=0.03).next_to(ebzb, DOWN, buff=0.08)
        vx = Text("逐位反转落后", font="Noto Sans SC", font_size=14.5, color=TERRA).move_to(np.array([x_gx, -2.02, 0.0]))
        vz = Text("逐位差距打平", font="Noto Sans SC", font_size=14.5, color=GOLD).move_to(np.array([x_gz, -2.02, 0.0]))
        lx = Text("X 基", font="Noto Sans SC", font_size=20, weight="MEDIUM", color=OFFWHITE).move_to(np.array([x_gx, -2.46, 0.0]))
        lz = Text("Z 基", font="Noto Sans SC", font_size=20, weight="MEDIUM", color=OFFWHITE).move_to(np.array([x_gz, -2.46, 0.0]))

        # Right explainer card shown during P4B_16b..16c (cleaned up: 2 bold items, NO 纵轴含义)
        exp_card = make_glass_card(5.65, 4.00, center=np.array([3.55, 0.02, 0.0]), fill_opacity=0.86)
        exp_hdr = Text("两种读出模型说明", font="Noto Sans SC", font_size=21, weight="MEDIUM", color=BLUE).move_to(np.array([3.55 - 2.40, 1.46, 0.0]), aligned_edge=LEFT)
        exp_div = Line(np.array([3.55 - 2.40, 1.12, 0.0]), np.array([3.55 + 2.40, 1.12, 0.0]), color=CARD_STROKE, stroke_width=1.0)
        exp_items = VGroup(
            VGroup(
                Rectangle(width=0.07, height=0.82, fill_color=GOLD, fill_opacity=0.92, stroke_width=0).move_to(np.array([3.55 - 2.38, 0.36, 0.0])),
                Text("分组读出模型", font="Noto Sans SC", font_size=24, weight="MEDIUM", color=GOLD).move_to(np.array([3.55 - 2.15, 0.55, 0.0]), aligned_edge=LEFT),
                Text("同类位置合并取平均，平滑抽样波动", font="Noto Sans SC", font_size=16.5, color=OFFWHITE).move_to(np.array([3.55 - 2.15, 0.08, 0.0]), aligned_edge=LEFT),
            ),
            VGroup(
                Rectangle(width=0.07, height=0.82, fill_color=BLUE, fill_opacity=0.92, stroke_width=0).move_to(np.array([3.55 - 2.38, -1.01, 0.0])),
                Text("逐位读出模型", font="Noto Sans SC", font_size=24, weight="MEDIUM", color=BLUE).move_to(np.array([3.55 - 2.15, -0.82, 0.0]), aligned_edge=LEFT),
                Text("每个原子位置单独估算读出误差", font="Noto Sans SC", font_size=16.5, color=OFFWHITE).move_to(np.array([3.55 - 2.15, -1.29, 0.0]), aligned_edge=LEFT),
            ),
        )
        exp_all = VGroup(exp_card, exp_hdr, exp_div, exp_items)

        # Right 3-caveat card shown during P4B_20..21
        cc = make_glass_card(5.65, 4.40, center=np.array([3.55, 0.02, 0.0]), fill_opacity=0.86)
        ch = Text("成立的三条必要前提与整机边界", font="Noto Sans SC", font_size=18.5, weight="MEDIUM", color=BLUE).move_to(np.array([3.55 - 2.42, 1.72, 0.0]), aligned_edge=LEFT)
        cd = Line(np.array([3.55 - 2.42, 1.40, 0.0]), np.array([3.55 + 2.42, 1.40, 0.0]), color=CARD_STROKE, stroke_width=1.0)
        crows = VGroup()
        for (l, r, col), ry in zip([
            ("前提 1 · 四项改善", "尚未同时实证", TERRA),
            ("前提 2 · 读出模型", "逐位即反转", GOLD),
            ("前提 3 · 线路范围", "仅限五步短测试", GOLD),
            ("结论边界", "不等于连续纠错净收益", MUTED),
        ], [0.85, 0.14, -0.57, -1.28]):
            crows.add(VGroup(
                Text(l, font="Noto Sans SC", font_size=17, color=OFFWHITE).move_to(np.array([3.55 - 2.42, ry, 0.0]), aligned_edge=LEFT),
                Text(r, font="Noto Sans SC", font_size=17, weight="MEDIUM", color=col).move_to(np.array([3.55 + 2.42, ry, 0.0]), aligned_edge=RIGHT),
            ))
        caveat_all = VGroup(cc, ch, cd, crows)

        d_left_all = VGroup(d_hdr, leg_d, zero_l, y_axis_l, y_ax_lbl, dir_up, dir_dn, y_ticks,
                            bxg, bxb, bzg, bzb, ebxg, ebxb, ebzg, ebzb, lxg, lxb, lzg, lzb, vx, vz, lx, lz)

        ts.play_at(ts.cue_s("P4B_16"), FadeIn(VGroup(d_hdr, leg_d, zero_l, y_axis_l, y_ax_lbl, dir_up, dir_dn, y_ticks, lx, lz)), run_time=0.65)
        ts.play_at(ts.cue_s("P4B_16b"), FadeIn(exp_all, shift=LEFT * 0.16), run_time=0.80)
        ts.play_at(ts.cue_s("P4B_17"), GrowFromEdge(bxg, DOWN), GrowFromEdge(bzg, DOWN), FadeIn(VGroup(ebxg, ebzg, lxg, lzg)), run_time=0.95)
        ts.play_at(ts.cue_s("P4B_18"), GrowFromEdge(bxb, UP), GrowFromEdge(bzb, UP), FadeIn(VGroup(ebxb, ebzb, lxb, lzb, vx, vz)), run_time=0.95)
        ts.play_at(ts.cue_s("P4B_20"),
                   FadeOut(exp_all),
                   FadeIn(VGroup(cc, ch, cd), shift=LEFT * 0.18),
                   LaggedStart(*[FadeIn(r, shift=LEFT * 0.10) for r in crows], lag_ratio=0.16),
                   run_time=1.15)

        # ---- 6. Brand-new 3-Card Encoding-Overhead Summary (P4B_26..27) ----
        ts.play_at(ts.cue_s("P4B_26") - 0.15, FadeOut(VGroup(d_left_all, caveat_all)), run_time=0.45)

        s6_hdr = Text("为什么当前配置纠错仍这么困难？", font="Noto Sans SC",
                      font_size=24, weight="MEDIUM", color=OFFWHITE).move_to(np.array([0.0, 2.02, 0.0]))
        oh_specs = [
            (-4.2, "更多工作原子", "2 颗 → 98 颗", "物理比特数大增\n出错通道成倍放大", BLUE),
            (0.0, "更长等待时间", "几 ms → 近 30 ms", "多轮搬运与等待\n热失相与丢失累积", GOLD),
            (4.2, "末尾校验开销", "5 次 → 285 次 CZ", "编码与纠错操作本身\n也会引入额外错误", TERRA),
        ]
        oh_cards = []
        for fx, ft, fstat, fd, fc in oh_specs:
            card = make_glass_card(3.65, 2.65, center=np.array([fx, 0.25, 0.0]), fill_opacity=0.86)
            bar = Line(card.get_left() + UP * 1.325, card.get_right() + UP * 1.325, color=fc, stroke_width=3.2)
            t1 = Text(ft, font="Noto Sans SC", font_size=20, weight="MEDIUM", color=fc).move_to(np.array([fx, 1.05, 0.0]))
            t_st = Text(fstat, font="Noto Sans SC", font_size=23, weight="MEDIUM", color=OFFWHITE).move_to(np.array([fx, 0.34, 0.0]))
            t2 = Text(fd, font="Noto Sans SC", font_size=15, color=MUTED, line_spacing=1.32).move_to(np.array([fx, -0.52, 0.0]))
            oh_cards.append(VGroup(card, bar, t1, t_st, t2))

        take_line_t = Line(np.array([-5.6, -1.78, 0.0]), np.array([5.6, -1.78, 0.0]), color=CARD_STROKE, stroke_width=1.2)
        take_line_b = Line(np.array([-5.6, -2.52, 0.0]), np.array([5.6, -2.52, 0.0]), color=CARD_STROKE, stroke_width=1.2)
        verdict = Text("当前配置未跨过纠错门槛  ≠  中性原子永远不能纠错",
                       font="Noto Sans SC", font_size=22, weight="MEDIUM", color=GOLD).move_to(np.array([0.0, -2.15, 0.0]))
        take_all = VGroup(take_line_t, take_line_b, verdict)

        ts.play_at(ts.cue_s("P4B_26"),
                   FadeIn(s6_hdr, shift=DOWN * 0.12),
                   LaggedStart(*[FadeIn(c, shift=UP * 0.18) for c in oh_cards], lag_ratio=0.18),
                   run_time=1.35)
        ts.play_at(ts.cue_s("P4B_27"), FadeIn(take_all, shift=UP * 0.12), run_time=0.75)

        ts.finish()
