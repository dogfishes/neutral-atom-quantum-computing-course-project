"""
Segment P6-2 (1920x1080 @ 24 fps, subtitle-free):
- P62_01..02: Single dark glass 3-column summary table (7 '!' lessons + Part 6 archive refactor)
- P62_03..05: Deep-dive 1 — 允许难度逐步增加 (3-step ascending ramp animation)
- P62_06..08: Deep-dive 2 — 先做全局思考再修局部，研究者最好有宏观把控 (zoom out to global network!)
- P62_09 + 10 s tail: Clean typographic end card (ZERO private disk paths!)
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
    BG_BLACK, GOLD, BLUE, TERRA, OFFWHITE, MUTED, DIM, CARD_FILL, CARD_STROKE, VERSION_STAMP,
    get_segment_info, TimelineSync, add_dim_backdrop, make_glass_card,
    make_header, make_stamp,
)


class SegP62(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK
        seg = get_segment_info("P6-2")
        ts = TimelineSync(self, seg)

        add_dim_backdrop(self, "overview.png", opacity=0.08)
        stamp = make_stamp("AI 协作心得与索引")
        self.add(stamp)

        hdr = make_header("和 AI 做长期研究 · 心得简表", "整理自项目复盘文档的 7 条重点标记与档案管理复盘")
        ts.play_at(0.0, FadeIn(hdr, shift=DOWN * 0.12), run_time=0.60)

        # ---- 1. Single dark glass 3-column table (P62_01..02) ----
        card = make_glass_card(12.85, 4.90, center=np.array([0.0, -0.22, 0.0]), fill_opacity=0.88)
        col_xs = [-6.05, -3.70, 1.55]
        th_y = 1.85
        th = VGroup(
            Text("大方向", font="Noto Sans SC", font_size=16, weight="MEDIUM", color=BLUE).move_to(np.array([col_xs[0], th_y, 0.0]), aligned_edge=LEFT),
            Text("心得概括", font="Noto Sans SC", font_size=16, weight="MEDIUM", color=BLUE).move_to(np.array([col_xs[1], th_y, 0.0]), aligned_edge=LEFT),
            Text("简短补充", font="Noto Sans SC", font_size=16, weight="MEDIUM", color=BLUE).move_to(np.array([col_xs[2], th_y, 0.0]), aligned_edge=LEFT),
            Line(np.array([-6.10, th_y - 0.28, 0.0]), np.array([6.10, th_y - 0.28, 0.0]), color=CARD_STROKE, stroke_width=1.2),
        )

        rows = [
            ("一、目标与计划", "先写清成功标准；规划只审目标与成果", "混用概念易做成无止境加码", OFFWHITE),
            ("一、目标与计划", "★ 允许难度逐步增加（下节详讲）", "缩小规模时保留暴露故障的小题", GOLD),
            ("二、选方向", "警惕 AI 顺从；先给事实再听独立判断", "保留首判，追问新增证据", OFFWHITE),
            ("二、选方向", "★ 先做全局思考再修局部（下节详讲）", "先整体归因，避免破坏已有成果", GOLD),
            ("五、分工与沟通", "汇报重点突出、简洁明了", "一屏给结论、对比、代价与问题", OFFWHITE),
            ("五、分工与沟通", "划清红线，多窗分工", "开局写规则；总指挥窗防长上下文", OFFWHITE),
            ("六、档案管理", "留档要能检索、判断和复用", "少堆“最终版”，原件只读留反例", BLUE),
        ]
        row_gs = []
        y0 = 1.24
        dy = 0.59
        for idx, (d_col, summary, note, scol) in enumerate(rows):
            ry = y0 - idx * dy
            c1 = Text(d_col, font="Noto Sans SC", font_size=14.5, color=MUTED).move_to(np.array([col_xs[0], ry, 0.0]), aligned_edge=LEFT)
            c2 = Text(summary, font="Noto Sans SC", font_size=15.5, weight="MEDIUM" if scol != OFFWHITE else "NORMAL", color=scol).move_to(np.array([col_xs[1], ry, 0.0]), aligned_edge=LEFT)
            c3 = Text(note, font="Noto Sans SC", font_size=14, color=DIM).move_to(np.array([col_xs[2], ry, 0.0]), aligned_edge=LEFT)
            rg = VGroup(c1, c2, c3)
            if idx < len(rows) - 1:
                rg.add(Line(np.array([-6.05, ry - dy * 0.5, 0.0]), np.array([6.05, ry - dy * 0.5, 0.0]),
                            color=CARD_STROKE, stroke_width=0.7, stroke_opacity=0.45))
            row_gs.append(rg)

        ts.play_at(ts.cue_s("P62_01") + 0.2, FadeIn(card), FadeIn(th), run_time=0.65)
        ts.play_at(ts.t, LaggedStart(*[FadeIn(r, shift=RIGHT * 0.14) for r in row_gs], lag_ratio=0.18), run_time=2.6, rate_func=rate_functions.ease_out_cubic)
        # Highlight the two starred rows right before diving into them
        ts.play_at(max(ts.t, ts.cue_s("P62_03") - 1.15),
                   row_gs[1].animate.set_opacity(1.0),
                   row_gs[3].animate.set_opacity(1.0),
                   *[row_gs[i].animate.set_opacity(0.45) for i in (0, 2, 4, 5, 6)],
                   run_time=0.55)

        # ---- 2. Deep-Dive 1: 允许难度逐步增加 (P62_03..05) ----
        ts.play_at(ts.cue_s("P62_03") - 0.15, FadeOut(VGroup(hdr, card, th, *row_gs)), run_time=0.50)

        h1 = make_header("重点心得一 · 允许难度逐步增加", "先聚焦核心物理问题，再视情况调整最终目标")
        ts.play_at(ts.cue_s("P62_03"), FadeIn(h1, shift=DOWN * 0.12), run_time=0.55)

        steps_data = [
            (-4.2, -0.88, 1.98, "第 1 档", "先降低目标", "关注更小、更简单的情景", BLUE),
            (0.0, -0.32, 2.52, "第 2 档", "聚焦核心物理", "先看清关键物理问题\n与核心故障瓶颈", GOLD),
            (4.2, 0.24, 3.06, "第 3 档", "视情况调整目标", "后续再决定是否更改\n最终目标、降低难度", OFFWHITE),
        ]
        s_blocks = []
        for cx, cy, bh, st, title, desc, col in steps_data:
            base = make_glass_card(3.55, bh, center=np.array([cx, cy, 0.0]), fill_opacity=0.84)
            top_line = Line(base.get_left() + UP * (bh * 0.5), base.get_right() + UP * (bh * 0.5), color=col, stroke_width=3.0)
            t_st = Text(st, font="Noto Sans SC", font_size=15, weight="MEDIUM", color=col).move_to(np.array([cx, cy + bh * 0.5 - 0.34, 0.0]))
            t_ti = Text(title, font="Noto Sans SC", font_size=21, weight="MEDIUM", color=OFFWHITE).next_to(t_st, DOWN, buff=0.16)
            t_de = Text(desc, font="Noto Sans SC", font_size=14, color=MUTED, line_spacing=1.28).next_to(t_ti, DOWN, buff=0.22)
            s_blocks.append(VGroup(base, top_line, t_st, t_ti, t_de))

        warn_bar = Text("原则：先聚焦核心物理问题，再视情况逐步调整最终目标", font="Noto Sans SC", font_size=18, weight="MEDIUM", color=GOLD)
        warn_bar.move_to(np.array([0.0, -2.42, 0.0]))

        ts.play_at(ts.cue_s("P62_04"), FadeIn(s_blocks[0], shift=UP * 0.25), run_time=0.85, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.cue_s("P62_05"), FadeIn(s_blocks[1], shift=UP * 0.25), FadeIn(s_blocks[2], shift=UP * 0.25), run_time=1.05, rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.t + 0.15, FadeIn(warn_bar, shift=UP * 0.1), run_time=0.60)

        # ---- 3. Deep-Dive 2: 先做全局思考再修局部 (P62_06..08) ----
        ts.play_at(ts.cue_s("P62_06") - 0.15, FadeOut(VGroup(h1, *s_blocks, warn_bar)), run_time=0.50)

        h2 = make_header("重点心得二 · 先做全局思考再修局部", "研究者本身最好有宏观把控，先归因再动手")
        ts.play_at(ts.cue_s("P62_06"), FadeIn(h2, shift=DOWN * 0.12), run_time=0.55)

        # Start zoomed in on one terracotta error node, then zoom out to global network
        center_pos = np.array([0.0, -0.15, 0.0])
        err_core = Dot(center_pos, radius=0.22, color=TERRA)
        err_ring = Circle(radius=0.45, color=TERRA, stroke_width=2.0, stroke_opacity=0.8).move_to(center_pos)
        err_lbl = Text("新出现的局部报错", font="Noto Sans SC", font_size=18, color=TERRA).next_to(err_ring, DOWN, buff=0.25)

        ts.play_at(ts.cue_s("P62_07"), FadeIn(VGroup(err_core, err_ring, err_lbl)), run_time=0.65)

        # Global network nodes around center
        node_specs = [
            (-3.8, 0.95, "编码方式", BLUE),
            (-3.6, -1.25, "搬运路径", GOLD),
            (3.8, 0.95, "读出估计", BLUE),
            (3.6, -1.25, "整体噪声", GOLD),
            (0.0, 1.55, "辅助开销与反馈", OFFWHITE),
        ]
        net_nodes = VGroup()
        net_edges = VGroup()
        for nx, ny, nlbl, ncol in node_specs:
            p = np.array([nx, ny, 0.0])
            edge = Line(center_pos, p, color=CARD_STROKE, stroke_width=2.0)
            nd = Circle(radius=0.34, fill_color=CARD_FILL, fill_opacity=0.92, stroke_color=ncol, stroke_width=2.2).move_to(p)
            nt = Text(nlbl, font="Noto Sans SC", font_size=18, weight="MEDIUM", color=OFFWHITE).next_to(nd, DOWN if ny < 0 else UP, buff=0.18)
            net_edges.add(edge)
            net_nodes.add(VGroup(nd, nt))
        # Cross links to show systemic coupling
        net_edges.add(Line(np.array([-3.8, 0.95, 0.0]), np.array([0.0, 1.55, 0.0]), color=CARD_STROKE, stroke_width=1.3))
        net_edges.add(Line(np.array([3.8, 0.95, 0.0]), np.array([0.0, 1.55, 0.0]), color=CARD_STROKE, stroke_width=1.3))
        net_edges.add(Line(np.array([-3.6, -1.25, 0.0]), np.array([3.6, -1.25, 0.0]), color=CARD_STROKE, stroke_width=1.2))

        global_note = Text("先统一分析编码、搬运与噪声再选切入点 · 避免破坏已有成果", font="Noto Sans SC", font_size=18, color=BLUE)
        global_note.move_to(np.array([0.0, -2.50, 0.0]))

        ts.play_at(ts.cue_s("P62_08") - 0.35,
                   FadeOut(err_lbl),
                   Create(net_edges),
                   FadeIn(net_nodes, shift=ORIGIN),
                   err_ring.animate.set_color(GOLD).scale(1.18),
                   run_time=1.35,
                   rate_func=rate_functions.ease_out_cubic)
        ts.play_at(ts.t + 0.1, FadeIn(global_note, shift=UP * 0.1), run_time=0.60)

        # ---- 4. Clean Typographic End Card (P62_09 + 10 s quiet tail, ZERO disk paths!) ----
        ts.play_at(ts.cue_s("P62_09") - 0.2,
                   FadeOut(VGroup(h2, err_core, err_ring, net_edges, net_nodes, global_note, stamp)),
                   run_time=0.70)

        end_title = Text("S126-R 中性原子量子计算机", font="Noto Sans SC", font_size=40, weight="MEDIUM", color=OFFWHITE)
        end_title.move_to(np.array([0.0, 1.55, 0.0]))
        end_sub = Text("课程设计与数值研究方案 · 尚未搭成实机", font="Noto Sans SC", font_size=19, color=GOLD)
        end_sub.next_to(end_title, DOWN, buff=0.22)
        end_line = Line(LEFT * 3.8, RIGHT * 3.8, color=CARD_STROKE, stroke_width=1.4).next_to(end_sub, DOWN, buff=0.40)

        ver_txt = Text(f"采用报告版本：{VERSION_STAMP}", font="Noto Sans SC", font_size=18, color=BLUE)
        ver_txt.next_to(end_line, DOWN, buff=0.38)
        eq_txt = Text("物理参数、仿真数值与事实红线与 阶段 IV-G 终审定稿 完全一致", font="Noto Sans SC", font_size=14, color=MUTED)
        eq_txt.next_to(ver_txt, DOWN, buff=0.14)

        idx_title = Text("配套可查阅成果（见课程交付包内相对目录）", font="Noto Sans SC", font_size=15, color=DIM)
        idx_title.next_to(eq_txt, DOWN, buff=0.42)
        idx_items = Text(
            "主报告（34 页）  ·  技术附录（10 页）  ·  研究历程与架构演化（6 页）\n"
            "电子附件：整机三维模型  ·  微观运行台  ·  器件检索表  ·  复现指南与代码",
            font="Noto Sans SC", font_size=14.5, color=OFFWHITE, line_spacing=1.45,
        )
        idx_items.next_to(idx_title, DOWN, buff=0.18)

        thanks = Text("感谢观看", font="Noto Sans SC", font_size=18, color=GOLD)
        thanks.move_to(np.array([0.0, -2.55, 0.0]))

        end_all = VGroup(end_title, end_sub, end_line, ver_txt, eq_txt, idx_title, idx_items, thanks)
        ts.play_at(ts.cue_s("P62_09"), FadeIn(end_all, shift=UP * 0.14), run_time=1.0, rate_func=rate_functions.ease_out_cubic)

        # ---- 5. Smooth transition -> Key References Slide (6 core academic papers, NO vendor manuals) ----
        t_ref = ts.cue_s("P62_09") + 5.8
        ref_hdr = Text("主要参考文献", font="Noto Sans SC", font_size=30, weight="MEDIUM", color=OFFWHITE).move_to(np.array([0.0, 2.68, 0.0]))
        ref_sub = Text("节选自《技术附录》核心物理与架构参考论文（不含仪器手册）", font="Noto Sans SC", font_size=14, color=MUTED).move_to(np.array([0.0, 2.22, 0.0]))
        ref_line = Line(np.array([-6.05, 1.92, 0.0]), np.array([6.05, 1.92, 0.0]), color=CARD_STROKE, stroke_width=1.4)

        ref_entries = [
            ("[1]", "Bluvstein et al. (2025)  ·  Nature (10.1038/s41586-025-09848-5)",
             "A fault-tolerant neutral-atom architecture for universal quantum computation", "分区操控、丢失判别与容错基线", GOLD),
            ("[2]", "Chiu et al. (2025)  ·  arXiv:2506.20660",
             "Continuous operation of a coherent 3,000-qubit system", "光镊寿命与静存相干参照", BLUE),
            ("[3]", "Evered et al. (2023)  ·  arXiv:2304.05420",
             "High-fidelity parallel entangling gates on a neutral atom quantum computer", "里德堡双比特门与激光配置", BLUE),
            ("[4]", "Evered et al. (2026)  ·  arXiv:2604.25987",
             "High-fidelity entangling gates and nonlocal circuits with neutral atoms", "含丢失门保真度与光场参数", BLUE),
            ("[5]", "Brown et al. (2018)  ·  arXiv:1811.01448",
             "Grey-molasses optical-tweezer loading: Controlling collisions for scaling atom-array assembly", "光镊单阱装载假设参照", BLUE),
            ("[6]", "Chin et al. (2017)  ·  arXiv:1707.05965",
             "Polarization gradient cooling of single atoms in optical dipole traps", "单原子偏振梯度冷却参照", BLUE),
        ]
        ref_rows = []
        y_r0 = 1.44
        dy_r = 0.68
        for idx, (num, cite, title_en, role_zh, ncol) in enumerate(ref_entries):
            ry = y_r0 - idx * dy_r
            tn = Text(num, font="Consolas", font_size=16, color=ncol).move_to(np.array([-6.05, ry + 0.13, 0.0]), aligned_edge=LEFT)
            tc = Text(cite, font="Noto Sans SC", font_size=15, weight="MEDIUM", color=OFFWHITE).move_to(np.array([-5.42, ry + 0.13, 0.0]), aligned_edge=LEFT)
            tr = Text(role_zh, font="Noto Sans SC", font_size=13.5, color=BLUE).move_to(np.array([6.05, ry + 0.13, 0.0]), aligned_edge=RIGHT)
            tt = Text(title_en, font="Noto Sans SC", font_size=12.5, color=MUTED).move_to(np.array([-5.42, ry - 0.17, 0.0]), aligned_edge=LEFT)
            rg = VGroup(tn, tc, tr, tt)
            if idx < len(ref_entries) - 1:
                rg.add(Line(np.array([-6.05, ry - dy_r * 0.50, 0.0]), np.array([6.05, ry - dy_r * 0.50, 0.0]),
                            color=CARD_STROKE, stroke_width=0.7, stroke_opacity=0.45))
            ref_rows.append(rg)

        ts.play_at(t_ref, FadeOut(end_all, shift=UP * 0.16), run_time=0.70)
        ts.play_at(ts.t,
                   FadeIn(VGroup(ref_hdr, ref_sub), shift=UP * 0.10),
                   Create(ref_line),
                   LaggedStart(*[FadeIn(r, shift=UP * 0.10) for r in ref_rows], lag_ratio=0.10),
                   run_time=1.05, rate_func=rate_functions.ease_out_cubic)
        ts.finish()
