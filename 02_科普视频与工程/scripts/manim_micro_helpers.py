"""
Manim CE 0.22.1 helper scenes for micro segments (1920x1080 @ 24 fps, subtitle-free):
  1. P3B1Intro  : Single-atom capture physics mechanism -> smooth zoom-out into 6x6 852 nm optical-red bokeh lattice
  2. P3B1Bars   : Sleek gradient bar comparison (Strict 2.35/1.61% vs Patch 20.98/13.17%, 8.2x launch + defect rate note)
  3. P3B4Bloch  : 4.5 s Bloch-equator phase-fan refocusing animation for upgraded XY4 microwave echo!
"""
import math
import os
import sys
import numpy as np
from manim import (
    Scene, VGroup, Circle, Dot, Line, DashedLine, Rectangle, RoundedRectangle,
    Polygon, Arrow, Arc, Text, ValueTracker, always_redraw,
    interpolate_color, ManimColor,
    FadeIn, FadeOut, Create, GrowFromEdge, LaggedStart, rate_functions, linear,
    UP, DOWN, LEFT, RIGHT, ORIGIN,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cinema_style import (
    BG_BLACK, GOLD, GOLD_BOT, BLUE, BLUE_BOT, TERRA, TERRA_BOT,
    OFFWHITE, MUTED, DIM, CARD_STROKE, AXIS_GRAY, RED_852,
    get_segment_info, TimelineSync,
    make_gradient_bar, make_header, make_stamp,
)


class P3B1Intro(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK
        seg = get_segment_info("P3B-1")
        ts = TimelineSync(self, seg)
        t_02 = ts.cue_s("P3B1_02")
        t_03 = ts.cue_s("P3B1_03")
        t_end = ts.cue_s("P3B1_04")
        t_03_mid = t_03 + (t_end - t_03) * 0.48

        hdr = make_header("单颗计算原子的入阵之路（机制示意）", "热蒸气释放 · 磁光阱冷却 · 852 nm 静态光镊捕获")
        ts.play_at(0.0, FadeIn(hdr, shift=DOWN * 0.10), run_time=0.55)

        cell_c = np.array([0.0, 0.12, 0.0])
        # Minimalist Rb vapor source nozzle + translucent quartz glass cell outline
        nozzle_body = Polygon(
            np.array([-5.65, 0.42, 0.0]), np.array([-4.45, 0.28, 0.0]),
            np.array([-4.45, -0.04, 0.0]), np.array([-5.65, -0.18, 0.0]),
            fill_color="#1A1510", fill_opacity=0.85, stroke_color=GOLD, stroke_width=1.6, stroke_opacity=0.80,
        )
        nozzle_tip = Line(np.array([-4.45, 0.28, 0.0]), np.array([-4.45, -0.04, 0.0]), color=GOLD, stroke_width=2.6)
        nozzle_lbl = Text("铷源", font="Noto Sans SC", font_size=16, color=GOLD).next_to(nozzle_body, DOWN, buff=0.18)
        nozzle_grp = VGroup(nozzle_body, nozzle_tip, nozzle_lbl)

        cell_rect = RoundedRectangle(
            corner_radius=0.18, width=6.80, height=3.70,
            fill_color="#0A101A", fill_opacity=0.22,
            stroke_color="#495A75", stroke_width=1.8, stroke_opacity=0.85,
        ).move_to(cell_c)
        # Subtle glass corner ticks
        cell_lbl = Text("石英玻璃池", font="Noto Sans SC", font_size=15, color=MUTED).move_to(cell_c + UP * 1.56 + RIGHT * 2.55)
        cell_grp = VGroup(cell_rect, cell_lbl)

        # Stage 1 caption
        cap1 = Text("① 铷源释放热蒸气，单颗铷原子高速飞入玻璃池", font="Noto Sans SC", font_size=18, color=GOLD).move_to(np.array([0.0, -2.52, 0.0]))
        ts.play_at(ts.t, FadeIn(nozzle_grp), FadeIn(cell_grp), FadeIn(cap1), run_time=0.65)

        # Single luminous hero atom driven by normalized progress tracker u in [0, 2]
        # [0, 1]: fast hot thermal entry & zig-zag inside glass cell
        # [1, 2]: spiraling damped cooling inside MOT beams to exact cell center
        prog = ValueTracker(0.0)
        hero_col = ManimColor(GOLD)
        cool_col = ManimColor(OFFWHITE)
        atom_color_t = ValueTracker(0.0)  # 0=GOLD (hot), 1=OFFWHITE (cool)

        def atom_pos(u):
            if u <= 1.0:
                if u < 0.25:
                    k = u / 0.25
                    x = -4.35 + (k * 3.15)
                    y = 0.12 + 0.18 * math.sin(k * math.pi * 2.0)
                else:
                    k = (u - 0.25) / 0.75
                    x = -1.20 + 2.35 * math.sin(k * math.pi * 2.1) + 0.55 * math.cos(k * math.pi * 4.3)
                    y = 0.12 + 1.18 * math.sin(k * math.pi * 3.4)
                return np.array([x, y, 0.0])
            else:
                k = min(1.0, u - 1.0)
                # Exponentially damped spiral into cell center
                p1 = atom_pos(1.0) - cell_c
                damp = math.exp(-4.2 * k) * (1.0 - k ** 3)
                th = k * math.pi * 4.5
                rx = (p1[0] * math.cos(th) - p1[1] * math.sin(th)) * damp
                ry = (p1[0] * math.sin(th) + p1[1] * math.cos(th)) * damp
                return cell_c + np.array([rx, ry, 0.0])

        def build_hero_atom():
            u = prog.get_value()
            p = atom_pos(u)
            du = 0.012
            p_next = atom_pos(min(2.0, u + du))
            vel = (p_next - p) / du
            speed = float(np.linalg.norm(vel[:2]))
            col = interpolate_color(hero_col, cool_col, atom_color_t.get_value())

            g = VGroup()
            g.add(Dot(p, radius=0.34, color=col, fill_opacity=0.14, stroke_width=0))
            g.add(Dot(p, radius=0.19, color=col, fill_opacity=0.32, stroke_width=0))
            g.add(Dot(p, radius=0.095, color=col, fill_opacity=1.0, stroke_width=0))
            if speed > 0.35 and u < 1.88:
                dir_v = vel / (speed + 1e-6)
                arr_len = min(0.85, 0.18 + speed * 0.075)
                tip = p + dir_v * arr_len
                g.add(Arrow(p + dir_v * 0.12, tip, buff=0.0, color=col,
                            stroke_width=2.4, max_tip_length_to_length_ratio=0.35))
            return g

        hero_dyn = always_redraw(build_hero_atom)
        self.add(hero_dyn)

        dur_s1 = max(0.8, t_02 - ts.t)
        ts.play_at(ts.t, prog.animate.set_value(1.0), run_time=dur_s1, rate_func=linear)

        # ---- Stage ②: 780 nm MOT quadrupole arcs + 795 nm cooling beams ----
        # Anti-Helmholtz symmetric steel-blue dashed quadrupole arcs (stroke only, zero fill!)
        b_arcs = VGroup(
            Arc(radius=1.55, start_angle=math.pi * 0.15, angle=math.pi * 0.70, color=BLUE, stroke_width=2.0, stroke_opacity=0.72, fill_opacity=0.0).shift(cell_c + DOWN * 0.55),
            Arc(radius=1.55, start_angle=-math.pi * 0.85, angle=math.pi * 0.70, color=BLUE, stroke_width=2.0, stroke_opacity=0.72, fill_opacity=0.0).shift(cell_c + UP * 0.55),
        )
        b_dashed = VGroup(
            DashedLine(cell_c + np.array([-2.2, 1.35, 0.0]), cell_c + np.array([2.2, 1.35, 0.0]), color=BLUE, stroke_width=1.3, stroke_opacity=0.6),
            DashedLine(cell_c + np.array([-2.2, -1.35, 0.0]), cell_c + np.array([2.2, -1.35, 0.0]), color=BLUE, stroke_width=1.3, stroke_opacity=0.6),
        )
        b_lbl = Text("磁光阱四极磁场", font="Noto Sans SC", font_size=14, color=BLUE).move_to(cell_c + UP * 1.56 + LEFT * 2.25)

        # 4 opposing optical-red translucent laser beams with inward radiation-pressure arrows
        beam_w = 0.62
        beams = VGroup(
            Rectangle(width=6.4, height=beam_w, fill_color=RED_852, fill_opacity=0.14, stroke_width=0).move_to(cell_c),
            Rectangle(width=beam_w, height=3.5, fill_color=RED_852, fill_opacity=0.14, stroke_width=0).move_to(cell_c),
        )
        in_arrows = VGroup(
            Arrow(cell_c + LEFT * 2.85, cell_c + LEFT * 1.55, color=RED_852, stroke_width=2.6, buff=0, max_tip_length_to_length_ratio=0.22),
            Arrow(cell_c + RIGHT * 2.85, cell_c + RIGHT * 1.55, color=RED_852, stroke_width=2.6, buff=0, max_tip_length_to_length_ratio=0.22),
            Arrow(cell_c + UP * 1.62, cell_c + UP * 0.85, color=RED_852, stroke_width=2.6, buff=0, max_tip_length_to_length_ratio=0.28),
            Arrow(cell_c + DOWN * 1.62, cell_c + DOWN * 0.85, color=RED_852, stroke_width=2.6, buff=0, max_tip_length_to_length_ratio=0.28),
        )
        slow_lbl = Text("热运动大幅减缓", font="Noto Sans SC", font_size=16, color=OFFWHITE).move_to(cell_c + RIGHT * 2.25 + DOWN * 0.68)
        cap2 = Text("② 780 nm 磁光阱与 795 nm 冷却光交汇，减速降温", font="Noto Sans SC", font_size=18, color=OFFWHITE).move_to(np.array([0.0, -2.52, 0.0]))

        dur_s2_in = min(0.75, max(0.35, (t_03 - t_02) * 0.25))
        ts.play_at(
            t_02,
            FadeOut(cap1), FadeIn(cap2),
            FadeIn(beams), FadeIn(in_arrows), FadeIn(b_arcs), FadeIn(b_dashed), FadeIn(b_lbl),
            run_time=dur_s2_in,
        )
        dur_s2_cool = max(0.8, (t_03 - ts.t) - 0.15)
        ts.play_at(
            ts.t,
            prog.animate.set_value(2.0),
            atom_color_t.animate.set_value(1.0),
            FadeIn(slow_lbl, shift=UP * 0.10),
            run_time=dur_s2_cool,
            rate_func=rate_functions.ease_out_cubic,
        )

        # ---- Stage ③: Vertical 852 nm tightly focused optical-red hourglass beam captures hero atom ----
        cap3 = Text("③ 852 nm 紧聚焦光镊形成光阱，将冷原子稳稳捞住", font="Noto Sans SC", font_size=18, color=GOLD).move_to(np.array([0.0, -2.52, 0.0]))
        hourglass_top = Polygon(
            cell_c + np.array([-1.05, 1.85, 0.0]), cell_c + np.array([1.05, 1.85, 0.0]),
            cell_c + np.array([0.22, 0.0, 0.0]), cell_c + np.array([-0.22, 0.0, 0.0]),
            fill_color=RED_852, fill_opacity=0.20, stroke_color=RED_852, stroke_width=1.0, stroke_opacity=0.35,
        )
        hourglass_bot = Polygon(
            cell_c + np.array([-0.22, 0.0, 0.0]), cell_c + np.array([0.22, 0.0, 0.0]),
            cell_c + np.array([1.05, -1.85, 0.0]), cell_c + np.array([-1.05, -1.85, 0.0]),
            fill_color=RED_852, fill_opacity=0.20, stroke_color=RED_852, stroke_width=1.0, stroke_opacity=0.35,
        )
        beam_lbl = Text("852 nm 静态光镊", font="Noto Sans SC", font_size=15, color=RED_852).move_to(cell_c + RIGHT * 1.65 + UP * 1.15)
        hero_trap_halo = Dot(cell_c, radius=0.40, color=RED_852, fill_opacity=0.32, stroke_color=RED_852, stroke_width=1.4)
        hero_static = VGroup(
            Dot(cell_c, radius=0.22, color=BLUE, fill_opacity=0.30, stroke_width=0),
            Dot(cell_c, radius=0.095, color=OFFWHITE, fill_opacity=1.0, stroke_width=0),
        )
        # Swap dynamic hero updater to clean static group seamlessly at exact cell_c
        self.remove(hero_dyn)
        self.add(hero_static)

        ts.play_at(
            t_03,
            FadeOut(cap2), FadeIn(cap3),
            FadeOut(beams), FadeOut(in_arrows), FadeOut(b_arcs), FadeOut(b_dashed), FadeOut(b_lbl), FadeOut(slow_lbl),
            FadeIn(hourglass_top), FadeIn(hourglass_bot), FadeIn(beam_lbl), FadeIn(hero_trap_halo),
            hero_static[1].animate.set_color(BLUE),
            run_time=min(0.85, max(0.45, (t_03_mid - t_03) * 0.55)),
            rate_func=rate_functions.ease_out_cubic,
        )
        ts.wait_until(t_03_mid - 0.1)

        # ---- Stage ④: Smooth zoom-out into Fig-2's 6x6 852 nm optical-red bokeh lattice ----
        gx, gy = np.meshgrid(np.linspace(-2.6, 2.6, 6), np.linspace(-1.45, 1.45, 6))
        p_lat = np.column_stack([gx.ravel(), gy.ravel(), np.zeros(36)])
        empty_idx = {3, 14, 21, 30}
        hero_idx = 15  # center-ish filled site!
        hero_target = p_lat[hero_idx]

        # Build the remaining 35 traps sorted radially outward from hero_target
        other_indices = sorted(
            [i for i in range(36) if i != hero_idx],
            key=lambda idx: float(np.linalg.norm(p_lat[idx][:2] - hero_target[:2])),
        )
        other_traps = []
        for i in other_indices:
            pos = p_lat[i]
            tr = Dot(pos, radius=0.22, color=RED_852, fill_opacity=0.26, stroke_width=0)
            if i in empty_idx:
                other_traps.append(tr)
            else:
                at = Dot(pos, radius=0.075, color=BLUE, fill_opacity=0.95, stroke_width=0)
                other_traps.append(VGroup(tr, at))

        track_ring = Circle(radius=0.31, color=GOLD, stroke_width=2.0, stroke_opacity=0.90).move_to(hero_target)
        track_lbl = Text("追踪原子", font="Noto Sans SC", font_size=13.5, color=GOLD).next_to(track_ring, UP, buff=0.08)
        cap4 = Text("④ 852 nm 静态光镊阵列随机捕获（单阱并非百发百中）", font="Noto Sans SC", font_size=18, color=BLUE).move_to(np.array([0.0, -2.52, 0.0]))

        ts.play_at(
            ts.t,
            FadeOut(cap3), FadeIn(cap4),
            FadeOut(nozzle_grp), FadeOut(cell_grp),
            FadeOut(hourglass_top), FadeOut(hourglass_bot), FadeOut(beam_lbl),
            hero_trap_halo.animate.move_to(hero_target).scale(0.22 / 0.40).set_stroke(opacity=0.0).set_fill(opacity=0.26),
            hero_static.animate.move_to(hero_target).scale(0.79),
            LaggedStart(*[FadeIn(tr, scale=0.65) for tr in other_traps], lag_ratio=0.03),
            run_time=min(1.65, max(0.85, (t_end - ts.t) * 0.58)),
            rate_func=rate_functions.ease_in_out_cubic,
        )
        # Gentle gold tracking ring pulse around our hero atom inside the full array
        ts.play_at(ts.t, FadeIn(track_ring, scale=1.25), FadeIn(track_lbl), run_time=0.45)
        ts.play_at(ts.t, track_ring.animate.scale(1.12).set_stroke(opacity=0.55), run_time=0.45, rate_func=rate_functions.ease_in_out_sine)
        ts.play_at(ts.t, track_ring.animate.scale(1.0 / 1.12).set_stroke(opacity=0.92), run_time=0.45, rate_func=rate_functions.ease_in_out_sine)
        ts.wait_until(t_end)


class P3B1Bars(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK
        self.add(make_stamp("启动放行统计对比（一万次尝试）"))
        hdr = make_header("启动放行率对比：严格规则 vs 允许少量补位", "75% 单阱装载 · 60 s 寿命假设（每次一万次尝试）")
        self.play(FadeIn(hdr, shift=DOWN * 0.10), run_time=0.55)

        x0 = -3.85
        scale_x = 0.28  # 21% -> 5.88 units, ample right margin for labels!
        b_strict_all = make_gradient_bar(2.35 * scale_x, 0.72, MUTED, "#1C2330", horizontal=True).move_to(np.array([x0, 0.90, 0.0]), aligned_edge=LEFT)
        b_strict_ok = make_gradient_bar(1.61 * scale_x, 0.72, BLUE, BLUE_BOT, horizontal=True).move_to(np.array([x0, 0.90, 0.0]), aligned_edge=LEFT)
        l_strict = Text("严格规则", font="Noto Sans SC", font_size=22, color=OFFWHITE).move_to(np.array([x0 - 0.35, 0.90, 0.0]), aligned_edge=RIGHT)
        v_strict = Text("1.61% 齐全 / 2.35% 放行（≈ 144 s）", font="Noto Sans SC", font_size=16, color=BLUE).next_to(b_strict_all, RIGHT, buff=0.22)

        b_patch_all = make_gradient_bar(20.98 * scale_x, 0.72, "#7C6440", GOLD_BOT, horizontal=True).move_to(np.array([x0, -0.75, 0.0]), aligned_edge=LEFT)
        b_patch_ok = make_gradient_bar(13.17 * scale_x, 0.72, GOLD, GOLD_BOT, horizontal=True).move_to(np.array([x0, -0.75, 0.0]), aligned_edge=LEFT)
        l_patch = Text("少量补位", font="Noto Sans SC", font_size=22, color=GOLD).move_to(np.array([x0 - 0.35, -0.75, 0.0]), aligned_edge=RIGHT)
        v_patch = Text("13.17% 齐全 / 20.98% 放行（≈ 16.4 s）", font="Noto Sans SC", font_size=16, color=GOLD).next_to(b_patch_all, RIGHT, buff=0.22)

        badge = Text("开机成功率提升8.2倍，但缺位混入比例也会上升",
                     font="Noto Sans SC", font_size=19, weight="MEDIUM", color=TERRA).move_to(np.array([0.0, -2.25, 0.0]))

        self.play(FadeIn(l_strict), FadeIn(l_patch), run_time=0.45)
        self.play(GrowFromEdge(b_strict_all, LEFT), GrowFromEdge(b_strict_ok, LEFT), FadeIn(v_strict), run_time=0.95)
        self.play(GrowFromEdge(b_patch_all, LEFT), GrowFromEdge(b_patch_ok, LEFT), FadeIn(v_patch), run_time=1.25)
        self.play(FadeIn(badge, shift=UP * 0.12), run_time=0.65)
        self.wait(6.15)  # total ~10 s (trimmed dynamically during compositing)


class P3B4Bloch(Scene):
    def construct(self):
        """Crisp Bloch-equator phase-fan refocusing animation replacing the ugly green oval!"""
        self.camera.background_color = BG_BLACK
        hdr = make_header("微波回波原理（四脉冲 XY4 序列示意）", "定期翻转量子态，抵消缓慢的热失相相位漂移")
        self.play(FadeIn(hdr, shift=DOWN * 0.10), run_time=0.45)

        center = np.array([0.0, -0.15, 0.0])
        R = 2.05
        eq = Circle(radius=R, color=CARD_STROKE, stroke_width=2.2).move_to(center)
        ax_x = DashedLine(center + LEFT * (R + 0.35), center + RIGHT * (R + 0.35), color=AXIS_GRAY, stroke_width=1.2)
        ax_y = DashedLine(center + DOWN * (R + 0.35), center + UP * (R + 0.35), color=AXIS_GRAY, stroke_width=1.2)
        lbl_x = Text("+x", font="Consolas", font_size=15, color=MUTED).next_to(ax_x, RIGHT, buff=0.12)
        lbl_y = Text("+y", font="Consolas", font_size=15, color=MUTED).next_to(ax_y, UP, buff=0.12)
        self.play(Create(eq), Create(ax_x), Create(ax_y), FadeIn(lbl_x), FadeIn(lbl_y), run_time=0.55)

        # 7 spins with different slow drift frequencies
        omegas = np.array([-1.35, -0.90, -0.45, 0.0, 0.45, 0.90, 1.35])
        cols = [BLUE, BLUE, "#9CC0DD", OFFWHITE, "#DEC08A", GOLD, GOLD]
        ang = ValueTracker(0.0)
        flip_sign = ValueTracker(1.0)
        base_angle = ValueTracker(0.0)  # 0 before pi-flip, pi after flip

        def draw_spins():
            g = VGroup()
            a = ang.get_value()
            ba = base_angle.get_value()
            for w, col in zip(omegas, cols):
                th = ba + w * a
                tip = center + R * np.array([math.cos(th), math.sin(th), 0.0])
                g.add(Line(center, tip, color=col, stroke_width=2.2, stroke_opacity=0.82))
                g.add(Dot(tip, radius=0.075, color=col))
            return g

        spins = always_redraw(draw_spins)
        self.add(spins)

        cap = Text("搬运等待中：不同温度原子相位逐渐散开", font="Noto Sans SC", font_size=17, color=TERRA).move_to(np.array([0.0, -2.65, 0.0]))
        self.play(FadeIn(cap), ang.animate.set_value(0.95), run_time=1.35, rate_func=linear)

        cap2 = Text("施加微波 π 翻转脉冲：快慢相位对调", font="Noto Sans SC", font_size=17, color=GOLD).move_to(np.array([0.0, -2.65, 0.0]))
        pulse_ring = Circle(radius=R * 1.15, color=GOLD, stroke_width=3.5, stroke_opacity=0.85).move_to(center)
        self.play(
            FadeOut(cap), FadeIn(cap2),
            FadeIn(pulse_ring), pulse_ring.animate.scale(1.12).set_opacity(0.0),
            base_angle.animate.set_value(math.pi),
            ang.animate.set_value(-0.95),  # mirror image on Bloch equator
            run_time=0.65, rate_func=rate_functions.ease_in_out_cubic,
        )
        self.remove(pulse_ring)

        cap3 = Text("继续演化：散开的相位重新汇聚抵消漂移", font="Noto Sans SC", font_size=17, color=BLUE).move_to(np.array([0.0, -2.65, 0.0]))
        self.play(FadeOut(cap2), FadeIn(cap3), ang.animate.set_value(0.0), run_time=1.35, rate_func=linear)
        self.wait(0.45)
