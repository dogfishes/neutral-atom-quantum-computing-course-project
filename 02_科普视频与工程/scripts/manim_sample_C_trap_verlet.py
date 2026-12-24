"""
Manim CE 0.22.1 scene: Sample C (1080p PNG) & Clip 2 (720p 6.0 s MP4)
Dynamic 3D Gaussian optical tweezer potential well + real single Verlet trajectory
Data source: 3b_representative_tracks.csv (utf-8-sig, track_id == 'risk_lost_53_16.08uK')
Strict visual rules: pure black ground, zero blue grid, zero boxed pills,
low-saturation champagne-gold (#C9A46B) + steel-blue (#7AA2C7) + sparing terracotta (#D47E6A),
MathTex for ALL equations/superscripts (zero tofu boxes).
"""
import csv
import math
import numpy as np
from manim import (
    Scene, VGroup, VMobject, Line, DashedLine, Dot, Text, MathTex,
    ValueTracker, always_redraw, linear, smooth, rate_functions,
    UP, DOWN, LEFT, RIGHT, ORIGIN, UL, UR, DL, DR,
)

# Palette (low-saturation editorial cinema)
BG_BLACK = "#000000"
GOLD = "#C9A46B"
GOLD_SOFT = "#E8CFA0"
BLUE = "#7AA2C7"
TERRA = "#D47E6A"
OFFWHITE = "#ECE9E2"
MUTED = "#8B95A5"
DIM = "#4D5666"
OPT_RED = "#9E2A20"
AXIS_GRAY = "#5C6573"

CSV_PATH = (
    r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告\ⅣF\电子附件"
    r"\09_收尾\07_阶段Ⅲ规划\Antigravity复核\ⅢB\3b_representative_tracks.csv"
)


def load_track(track_id="risk_lost_53_16.08uK", t_min_us=21420.0):
    with open(CSV_PATH, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    sub = [r for r in rows if r["track_id"] == track_id]
    assert len(sub) > 1000, f"Unexpected track length for {track_id}: {len(sub)}"
    win = [r for r in sub if float(r["time_us"]) >= t_min_us]
    assert len(win) > 50, f"Window too short: {len(win)}"

    t_ms = np.array([float(r["time_us"]) / 1000.0 for r in win], dtype=float)
    cx = np.array([float(r["cx_trap_um"]) for r in win], dtype=float)
    cy = np.array([float(r["cy_trap_um"]) for r in win], dtype=float)
    dx = np.array([float(r["x_um"]) - float(r["cx_trap_um"]) for r in win], dtype=float)
    dy = np.array([float(r["y_um"]) - float(r["cy_trap_um"]) for r in win], dtype=float)
    dr = np.hypot(dx, dy)
    u_slm = np.array([float(r["trap_us_mK"]) for r in win], dtype=float)
    u_aod = np.array([float(r["trap_ud_mK"]) for r in win], dtype=float)
    alive = np.array([int(r["alive"]) for r in win], dtype=int)
    actions = [r["event_action"] for r in win]
    return dict(t_ms=t_ms, cx=cx, cy=cy, dx=dx, dy=dy, dr=dr,
                u_slm=u_slm, u_aod=u_aod, alive=alive, actions=actions)


def make_glow_atom(pos, core_color=GOLD_SOFT, halo_color=GOLD, scale=1.0, escaped=False):
    g = VGroup()
    c_halo = TERRA if escaped else halo_color
    c_core = "#FFE4DA" if escaped else core_color
    # 10-layer smooth Gaussian PSF falloff (zero hard banding rings)
    for i in range(10, 0, -1):
        frac = i / 10.0
        r = (0.065 + 0.34 * (frac ** 1.45)) * scale
        op = 0.025 + 0.11 * ((1.0 - frac) ** 2.2)
        d = Dot(pos, radius=r, color=c_halo, fill_opacity=op).set_stroke(width=0)
        g.add(d)
    g.add(Dot(pos, radius=0.072 * scale, color=c_core, fill_opacity=0.98).set_stroke(width=0))
    return g


class TrapVerletScene(Scene):
    def construct(self):
        self.camera.background_color = BG_BLACK
        data = load_track("risk_lost_53_16.08uK", t_min_us=21420.0)
        t_arr = data["t_ms"]
        t0, t1 = float(t_arr[0]), float(t_arr[-1])  # ~21.42 .. 22.032 ms
        cy_arr = data["cy"]
        dx_arr = data["dx"]
        dy_arr = data["dy"]
        dr_arr = data["dr"]
        u_tot_arr = data["u_slm"] + data["u_aod"]

        # Map physical progress u in [0, 1] -> smooth non-uniform time mapping
        # Give extra screen time to the dramatic release/escape (21.73 -> 22.032 ms)!
        def u_to_t(u):
            # Piecewise smooth warp: 0..0.32 -> 21.42..21.73, 0.32..1.0 -> 21.73..22.032
            u = float(np.clip(u, 0.0, 1.0))
            t_rel = 21.735
            if u < 0.30:
                return t0 + (t_rel - t0) * (u / 0.30)
            return t_rel + (t1 - t_rel) * ((u - 0.30) / 0.70)

        def interp(t_val, arr):
            return float(np.interp(t_val, t_arr, arr))

        # Subtle title / header (borderless, generous margins)
        title = Text("分层物理仿真 · 高斯光镊与 Verlet 积分", font="Noto Sans SC",
                     font_size=28, weight="MEDIUM", color=OFFWHITE)
        title.to_edge(UP, buff=0.40).to_edge(LEFT, buff=0.65)

        sub_1 = Text("不解", font="Noto Sans SC", font_size=18, color=MUTED)
        sub_eq = MathTex(r"2^{126}", font_size=26, color=GOLD)
        sub_2 = Text("完整波函数 · 逐原子追踪真实热轨迹（位点 53 · 16.08 μK）",
                     font="Noto Sans SC", font_size=18, color=MUTED)
        subtitle = VGroup(sub_1, sub_eq, sub_2).arrange(RIGHT, buff=0.10, aligned_edge=DOWN)
        sub_eq.shift(UP * 0.02)
        subtitle.next_to(title, DOWN, buff=0.10, aligned_edge=LEFT)

        # Progress tracker
        prog = ValueTracker(0.0)

        # Top-right borderless clock & state readout
        def build_clock():
            tv = u_to_t(prog.get_value())
            dr_v = interp(tv, dr_arr)
            is_esc = tv >= 21.89
            is_lost = tv >= 22.025
            lbl = Text("仿真时间", font="Noto Sans SC", font_size=15, color=MUTED)
            clk = Text(f"{tv:6.3f} ms", font="Consolas", font_size=34, color=OFFWHITE)
            if is_lost:
                st_txt, st_col = "22.032 ms 越界逃逸", TERRA
            elif is_esc:
                st_txt, st_col = "越过势垒边缘 · 失束缚", TERRA
            elif tv >= 21.735:
                st_txt, st_col = "交接释放 · 剧烈热振荡", GOLD
            else:
                st_txt, st_col = "移动光镊搬运 · CX move 5", BLUE
            st = Text(st_txt, font="Noto Sans SC", font_size=15, color=st_col)
            grp = VGroup(lbl, clk, st).arrange(DOWN, buff=0.05, aligned_edge=RIGHT)
            grp.to_edge(UP, buff=0.38).to_edge(RIGHT, buff=0.68)
            return grp

        clock_grp = always_redraw(build_clock)

        # ---------------- LEFT PANEL: Dynamic 3D Gaussian Potential Well ----------------
        well_origin = np.array([-3.25, -0.42, 0.0])
        yaw_deg = 28.0
        pitch_deg = 26.0
        cy_base = float(cy_arr[0])  # -20.9 -> -24.0

        def proj3d(x, y, z, shift_x=0.0, yaw=yaw_deg):
            """Simple crisp isometric-perspective projection for 3D potential well."""
            th = math.radians(yaw)
            ph = math.radians(pitch_deg)
            xr = x * math.cos(th) - y * math.sin(th)
            yr = x * math.sin(th) + y * math.cos(th)
            sx = well_origin[0] + shift_x + xr * 0.92
            sy = well_origin[1] + (yr * math.sin(ph) + z * math.cos(ph)) * 0.92
            return np.array([sx, sy, 0.0])

        # Fixed faint optical-red ambient glow beneath well center
        def well_shift_for_t(tv):
            # Subtle lateral motion mirroring CX move 5 -> release settle at target
            cy_v = interp(tv, cy_arr)
            # map [-20.8 .. -24.0] -> [-0.55 .. +0.05]
            return float(np.clip((cy_v + 24.0) * (-0.18), -0.60, 0.15))

        def well_depth_for_t(tv):
            u_tot = interp(tv, u_tot_arr)
            # normalize around [0.735 .. 1.44] mK -> [1.55 .. 2.35]
            return 1.50 + 0.55 * float(np.clip((u_tot - 0.70) / 0.80, 0.0, 1.0))

        w0_phys = 1.05  # visual waist matching ~1 um trap scale
        R_MAX = 2.65
        N_LINES = 13
        N_PTS = 32
        grid_vals = np.linspace(-R_MAX, R_MAX, N_LINES)
        sample_vals = np.linspace(-R_MAX, R_MAX, N_PTS)

        def build_well():
            tv = u_to_t(prog.get_value())
            sx = well_shift_for_t(tv)
            depth = well_depth_for_t(tv)
            dx_v = interp(tv, dx_arr)
            dy_v = interp(tv, dy_arr)
            dr_v = math.hypot(dx_v, dy_v)
            is_esc = dr_v > 1.35

            g = VGroup()

            # Silky smooth deep 852 nm optical-red bokeh glow beneath the well waist (zero banding)
            glow_c = proj3d(0.0, 0.0, -depth * 0.55, shift_x=sx)
            for i in range(14, 0, -1):
                frac = i / 14.0
                rad = 0.28 + 1.85 * (frac ** 1.25)
                op = 0.008 + 0.022 * ((1.0 - frac) ** 2.0)
                g.add(Dot(glow_c, radius=rad, color=OPT_RED, fill_opacity=op).set_stroke(width=0))

            # Gaussian surface wireframe lines (muted steel-blue fading toward edges)
            def u_z(x, y):
                return -depth * math.exp(-1.55 * (x * x + y * y) / (w0_phys * w0_phys)) + 0.65

            for yv in grid_vals:
                pts = [proj3d(xv, yv, u_z(xv, yv), shift_x=sx) for xv in sample_vals]
                depth_factor = math.exp(-0.35 * (yv / R_MAX) ** 2)
                vm = VMobject().set_points_smoothly(pts)
                vm.set_stroke(color=BLUE, width=1.15, opacity=0.18 + 0.42 * depth_factor)
                g.add(vm)

            for xv in grid_vals:
                pts = [proj3d(xv, yv, u_z(xv, yv), shift_x=sx) for yv in sample_vals]
                depth_factor = math.exp(-0.35 * (xv / R_MAX) ** 2)
                vm = VMobject().set_points_smoothly(pts)
                vm.set_stroke(color=BLUE, width=1.15, opacity=0.18 + 0.42 * depth_factor)
                g.add(vm)

            # Highlight rim ring at r = 1.35 um (escape threshold reference)
            ring_pts = [
                proj3d(1.35 * math.cos(a), 1.35 * math.sin(a), u_z(1.35, 0.0), shift_x=sx)
                for a in np.linspace(0, 2 * math.pi, 48)
            ]
            ring = VMobject().set_points_smoothly(ring_pts)
            ring.set_stroke(color=TERRA if is_esc else GOLD, width=1.6, opacity=0.80 if is_esc else 0.42)
            g.add(ring)

            # Atom glowing trajectory trail inside the well (last ~0.16 ms)
            t_trail_start = max(t0, tv - 0.14)
            ts = np.linspace(t_trail_start, tv, 44)
            trail_pts = []
            for tt in ts:
                ax_t = float(np.clip(interp(tt, dx_arr), -2.55, 2.55))
                ay_t = float(np.clip(interp(tt, dy_arr), -2.55, 2.55))
                # scale down only beyond 2.55 so escaped atom glides cleanly over rim
                az_t = u_z(ax_t, ay_t) + 0.11
                trail_pts.append(proj3d(ax_t, ay_t, az_t, shift_x=well_shift_for_t(tt)))
            if len(trail_pts) >= 2:
                # 3 fading segments for comet tail
                n = len(trail_pts)
                for k, (i0, i1, op, w) in enumerate([(0, n // 3 + 1, 0.20, 1.4),
                                                       (n // 3, 2 * n // 3 + 1, 0.42, 2.0),
                                                       (2 * n // 3, n, 0.78, 2.6)]):
                    seg_pts = trail_pts[i0:i1]
                    if len(seg_pts) >= 2:
                        seg = VMobject().set_points_as_corners(seg_pts)
                        seg.set_stroke(color=TERRA if is_esc else GOLD_SOFT, width=w, opacity=op)
                        g.add(seg)

            # Glowing PSF atom riding on the surface (climbs rim & spills out!)
            ax = float(np.clip(dx_v, -2.55, 2.55))
            ay = float(np.clip(dy_v, -2.55, 2.55))
            # After crossing r=2.0, give slight upward float so escape feels dramatic
            lift = 0.11 + max(0.0, dr_v - 1.8) * 0.12
            atom_pos = proj3d(ax, ay, u_z(ax, ay) + lift, shift_x=sx)
            g.add(make_glow_atom(atom_pos, scale=1.05, escaped=is_esc))

            # Subtle potential trap depth vertical drop arrow/line at bottom center
            return g

        well_mobj = always_redraw(build_well)

        # Equation label cleanly below the 3D well
        well_eq = MathTex(
            r"U(r) = -U_0 \exp\!\left(-\frac{2r^2}{w_0^2}\right)",
            font_size=24, color=MUTED,
        )
        well_eq.move_to(np.array([-3.25, -2.52, 0.0]))
        well_cap = Text("高斯光镊势阱 · 随搬运微移", font="Noto Sans SC", font_size=16, color=DIM)
        well_cap.next_to(well_eq, DOWN, buff=0.08)

        # ---------------- RIGHT PANEL: Minimal Single-Track Verlet Plot ----------------
        px0, px1 = 1.05, 6.25
        py0, py1 = -1.95, 1.55
        t_axis_min, t_axis_max = 21.42, 22.06
        dr_max = 4.40

        def map_pt(tv, drv):
            fx = (tv - t_axis_min) / (t_axis_max - t_axis_min)
            fy = drv / dr_max
            return np.array([px0 + fx * (px1 - px0), py0 + fy * (py1 - py0), 0.0])

        # Minimal axes without arrowheads
        x_axis = Line(np.array([px0, py0, 0.0]), np.array([px1, py0, 0.0]),
                      color=AXIS_GRAY, stroke_width=1.4)
        y_axis = Line(np.array([px0, py0, 0.0]), np.array([px0, py1, 0.0]),
                      color=AXIS_GRAY, stroke_width=1.4)

        ticks = VGroup()
        for t_tk in [21.5, 21.6, 21.7, 21.8, 21.9, 22.0]:
            p = map_pt(t_tk, 0.0)
            ticks.add(Line(p + DOWN * 0.06, p, color=AXIS_GRAY, stroke_width=1.2))
            lbl = Text(f"{t_tk:.1f}", font="Consolas", font_size=13, color=MUTED)
            lbl.next_to(p, DOWN, buff=0.10)
            ticks.add(lbl)
        for y_tk in [0, 1, 2, 3, 4]:
            p = map_pt(t_axis_min, float(y_tk))
            ticks.add(Line(p + LEFT * 0.06, p, color=AXIS_GRAY, stroke_width=1.2))
            lbl = Text(f"{y_tk}", font="Consolas", font_size=13, color=MUTED)
            lbl.next_to(p, LEFT, buff=0.12)
            ticks.add(lbl)

        x_lbl = MathTex(r"t\ (\mathrm{ms})", font_size=21, color=MUTED)
        x_lbl.next_to(np.array([px1, py0, 0.0]), DOWN, buff=0.38).shift(LEFT * 0.50)
        y_lbl = Text("相对势阱中心偏离  Δr (μm)", font="Noto Sans SC", font_size=16, color=MUTED)
        y_lbl.next_to(np.array([px0, py1, 0.0]), UP, buff=0.22).shift(RIGHT * 1.15)

        # Escape reference dashed line (1.35 um effective barrier)
        esc_line = DashedLine(
            map_pt(t_axis_min, 1.35), map_pt(t_axis_max, 1.35),
            color=TERRA, stroke_width=1.3, stroke_opacity=0.62, dash_length=0.11,
        )
        esc_lbl = Text("势垒边缘", font="Noto Sans SC", font_size=13, color=TERRA)
        esc_lbl.next_to(map_pt(t_axis_min + 0.015, 1.35), UP, buff=0.06, aligned_edge=LEFT)

        # Vertical subtle cue line at release start (21.735 ms)
        rel_line = DashedLine(
            map_pt(21.735, 0.0), map_pt(21.735, 4.15),
            color=DIM, stroke_width=1.0, stroke_opacity=0.65, dash_length=0.09,
        )
        rel_lbl = Text("交接释放", font="Noto Sans SC", font_size=13, color=MUTED)
        rel_lbl.next_to(map_pt(21.735, 4.15), UP, buff=0.06)

        # Plot title directly above the graph (borderless)
        plot_note = Text("单条真实 Verlet 轨迹  ·  risk_lost_53", font="Noto Sans SC",
                         font_size=15, color=DIM)
        plot_note.move_to(np.array([(px0 + px1) * 0.5, -2.56, 0.0]))

        # Live growing trajectory curve with soft glow + head dot + escape callout
        def build_curve():
            tv = u_to_t(prog.get_value())
            mask = t_arr <= tv + 1e-6
            ts = t_arr[mask]
            drs = dr_arr[mask]
            if len(ts) < 2:
                return VGroup()
            pts = [map_pt(float(t_), float(r_)) for t_, r_ in zip(ts, drs)]
            pts.append(map_pt(tv, interp(tv, dr_arr)))

            g = VGroup()
            # Soft wide glow layer
            glow_curve = VMobject().set_points_as_corners(pts)
            glow_curve.set_stroke(color=BLUE, width=6.5, opacity=0.16)
            g.add(glow_curve)

            # Crisp core curve (gold once above barrier? Keep single color + terracotta tip!)
            core_curve = VMobject().set_points_as_corners(pts)
            core_curve.set_stroke(color=BLUE, width=2.4, opacity=0.95)
            g.add(core_curve)

            # Highlight escaped tail in muted terracotta
            esc_mask = drs >= 1.35
            if np.sum(esc_mask) >= 2:
                e_pts = [map_pt(float(t_), float(r_)) for t_, r_ in zip(ts[esc_mask], drs[esc_mask])]
                e_glow = VMobject().set_points_as_corners(e_pts)
                e_glow.set_stroke(color=TERRA, width=7.0, opacity=0.22)
                e_core = VMobject().set_points_as_corners(e_pts)
                e_core.set_stroke(color=TERRA, width=2.7, opacity=1.0)
                g.add(e_glow, e_core)

            cur_r = interp(tv, dr_arr)
            cur_pt = map_pt(tv, cur_r)
            is_esc = cur_r >= 1.35
            g.add(make_glow_atom(cur_pt, core_color="#FFFFFF", halo_color=BLUE,
                                 scale=0.62, escaped=is_esc))

            # Clean borderless callout when crossed
            if tv >= 21.95:
                end_pt = map_pt(22.032 if tv >= 22.025 else tv, cur_r)
                tag_pos = map_pt(21.68, 3.35)
                leader = Line(end_pt, tag_pos + RIGHT * 0.15, color=TERRA,
                              stroke_width=1.1, stroke_opacity=0.75)
                tag = Text("22.032 ms 越界（alive=0）", font="Noto Sans SC",
                           font_size=15, color=TERRA)
                tag.next_to(tag_pos, LEFT, buff=0.04)
                tag.shift(RIGHT * 1.45 + DOWN * 0.02)
                # Position cleanly left of peak so zero overlap with curve
                tag.move_to(np.array([3.65, 0.88, 0.0]))
                leader = Line(end_pt, tag.get_right() + RIGHT * 0.08,
                              color=TERRA, stroke_width=1.15, stroke_opacity=0.78)
                g.add(leader, tag)
            return g

        live_curve = always_redraw(build_curve)

        # Bottom borderless subtitle + tiny single-line version badge
        sub_b1 = Text("不解", font="Noto Sans SC", font_size=22, color="#F2EFE9")
        sub_beq = MathTex(r"2^{126}", font_size=30, color="#F2EFE9")
        sub_b2 = Text("维波函数，而是在移动高斯光镊中逐帧积分原子真实热轨迹。",
                      font="Noto Sans SC", font_size=22, color="#F2EFE9")
        bottom_sub = VGroup(sub_b1, sub_beq, sub_b2).arrange(RIGHT, buff=0.08, aligned_edge=DOWN)
        sub_beq.shift(UP * 0.03)
        bottom_sub.to_edge(DOWN, buff=0.32)

        ver_note = Text("阶段 IV-G 终审定稿（基于 R9）", font="Noto Sans SC",
                        font_size=11, color="#555E6D")
        ver_note.to_corner(DR, buff=0.14).shift(UP * 0.42)

        # Assemble static chrome & animate smoothly
        self.add(
            title, subtitle, clock_grp,
            well_mobj, well_eq, well_cap,
            x_axis, y_axis, ticks, x_lbl, y_lbl, esc_line, esc_lbl, rel_line, rel_lbl,
            plot_note, live_curve, bottom_sub, ver_note,
        )

        # Total 6.0 s smooth animation: 0.3s settle, 4.9s physics evolution, 0.8s hold on escape
        self.wait(0.30)
        self.play(prog.animate.set_value(1.0), run_time=4.90, rate_func=linear)
        self.wait(0.80)


class TrapVerletStill(TrapVerletScene):
    """Render single 1080p keyframe right at escape moment (t = 22.032 ms)."""
    def construct(self):
        # Reuse exact scene logic but jump directly to final escape frame
        super_data = load_track("risk_lost_53_16.08uK", t_min_us=21420.0)
        self.camera.background_color = BG_BLACK
        # Temporarily run a 1-frame jump by copying construct behavior
        t_arr = super_data["t_ms"]
        t0, t1 = float(t_arr[0]), float(t_arr[-1])
        cy_arr, dx_arr, dy_arr, dr_arr = super_data["cy"], super_data["dx"], super_data["dy"], super_data["dr"]
        u_tot_arr = super_data["u_slm"] + super_data["u_aod"]

        def interp(tv, arr):
            return float(np.interp(tv, t_arr, arr))

        tv = t1  # 22.032 ms

        title = Text("分层物理仿真 · 高斯光镊与 Verlet 积分", font="Noto Sans SC",
                     font_size=28, weight="MEDIUM", color=OFFWHITE)
        title.to_edge(UP, buff=0.40).to_edge(LEFT, buff=0.65)
        sub_1 = Text("不解", font="Noto Sans SC", font_size=18, color=MUTED)
        sub_eq = MathTex(r"2^{126}", font_size=26, color=GOLD)
        sub_2 = Text("完整波函数 · 逐原子追踪真实热轨迹（位点 53 · 16.08 μK）",
                     font="Noto Sans SC", font_size=18, color=MUTED)
        subtitle = VGroup(sub_1, sub_eq, sub_2).arrange(RIGHT, buff=0.10, aligned_edge=DOWN)
        sub_eq.shift(UP * 0.02)
        subtitle.next_to(title, DOWN, buff=0.10, aligned_edge=LEFT)

        clk_grp = VGroup(
            Text("仿真时间", font="Noto Sans SC", font_size=15, color=MUTED),
            Text(f"{tv:6.3f} ms", font="Consolas", font_size=34, color=OFFWHITE),
            Text("22.032 ms 越界逃逸", font="Noto Sans SC", font_size=15, color=TERRA),
        ).arrange(DOWN, buff=0.05, aligned_edge=RIGHT)
        clk_grp.to_edge(UP, buff=0.38).to_edge(RIGHT, buff=0.68)

        well_origin = np.array([-3.25, -0.42, 0.0])
        yaw_deg, pitch_deg = 28.0, 26.0
        def proj3d(x, y, z, shift_x=0.0):
            th, ph = math.radians(yaw_deg), math.radians(pitch_deg)
            xr = x * math.cos(th) - y * math.sin(th)
            yr = x * math.sin(th) + y * math.cos(th)
            return np.array([well_origin[0] + shift_x + xr * 0.92,
                             well_origin[1] + (yr * math.sin(ph) + z * math.cos(ph)) * 0.92, 0.0])

        depth = 1.52
        w0_phys, R_MAX = 1.05, 2.65
        grid_vals = np.linspace(-R_MAX, R_MAX, 13)
        sample_vals = np.linspace(-R_MAX, R_MAX, 32)
        def u_z(x, y):
            return -depth * math.exp(-1.55 * (x * x + y * y) / (w0_phys * w0_phys)) + 0.65

        well_g = VGroup()
        glow_c = proj3d(0.0, 0.0, -depth * 0.55)
        for i in range(14, 0, -1):
            frac = i / 14.0
            rad = 0.28 + 1.85 * (frac ** 1.25)
            op = 0.008 + 0.022 * ((1.0 - frac) ** 2.0)
            well_g.add(Dot(glow_c, radius=rad, color=OPT_RED, fill_opacity=op).set_stroke(width=0))
        for yv in grid_vals:
            df = math.exp(-0.35 * (yv / R_MAX) ** 2)
            well_g.add(VMobject().set_points_smoothly([proj3d(xv, yv, u_z(xv, yv)) for xv in sample_vals])
                       .set_stroke(color=BLUE, width=1.15, opacity=0.18 + 0.42 * df))
        for xv in grid_vals:
            df = math.exp(-0.35 * (xv / R_MAX) ** 2)
            well_g.add(VMobject().set_points_smoothly([proj3d(xv, yv, u_z(xv, yv)) for yv in sample_vals])
                       .set_stroke(color=BLUE, width=1.15, opacity=0.18 + 0.42 * df))
        ring_pts = [proj3d(1.35 * math.cos(a), 1.35 * math.sin(a), u_z(1.35, 0.0))
                    for a in np.linspace(0, 2 * math.pi, 48)]
        well_g.add(VMobject().set_points_smoothly(ring_pts).set_stroke(color=TERRA, width=1.6, opacity=0.82))

        ts = np.linspace(tv - 0.16, tv, 56)
        trail_pts = [proj3d(float(np.clip(interp(tt, dx_arr), -2.55, 2.55)),
                            float(np.clip(interp(tt, dy_arr), -2.55, 2.55)),
                            u_z(float(np.clip(interp(tt, dx_arr), -2.55, 2.55)),
                                float(np.clip(interp(tt, dy_arr), -2.55, 2.55))) + 0.11) for tt in ts]
        n = len(trail_pts)
        for i0, i1, op, w in [(0, n // 3 + 1, 0.20, 1.4), (n // 3, 2 * n // 3 + 1, 0.42, 2.0), (2 * n // 3, n, 0.80, 2.6)]:
            well_g.add(VMobject().set_points_as_corners(trail_pts[i0:i1]).set_stroke(color=TERRA, width=w, opacity=op))
        dx_v, dy_v = interp(tv, dx_arr), interp(tv, dy_arr)
        dr_v = math.hypot(dx_v, dy_v)
        ax, ay = float(np.clip(dx_v, -2.55, 2.55)), float(np.clip(dy_v, -2.55, 2.55))
        well_g.add(make_glow_atom(proj3d(ax, ay, u_z(ax, ay) + 0.11 + max(0.0, dr_v - 1.8) * 0.12), scale=1.08, escaped=True))

        well_eq = MathTex(r"U(r) = -U_0 \exp\!\left(-\frac{2r^2}{w_0^2}\right)", font_size=24, color=MUTED)
        well_eq.move_to(np.array([-3.25, -2.52, 0.0]))
        well_cap = Text("高斯光镊势阱 · 随搬运微移", font="Noto Sans SC", font_size=16, color=DIM)
        well_cap.next_to(well_eq, DOWN, buff=0.08)

        px0, px1, py0, py1 = 1.05, 6.25, -1.95, 1.55
        t_axis_min, t_axis_max, dr_max = 21.42, 22.06, 4.40
        def map_pt(t_, r_):
            return np.array([px0 + (t_ - t_axis_min) / (t_axis_max - t_axis_min) * (px1 - px0),
                             py0 + r_ / dr_max * (py1 - py0), 0.0])

        plot_g = VGroup(
            Line(np.array([px0, py0, 0.0]), np.array([px1, py0, 0.0]), color=AXIS_GRAY, stroke_width=1.4),
            Line(np.array([px0, py0, 0.0]), np.array([px0, py1, 0.0]), color=AXIS_GRAY, stroke_width=1.4),
        )
        for t_tk in [21.5, 21.6, 21.7, 21.8, 21.9, 22.0]:
            p = map_pt(t_tk, 0.0)
            plot_g.add(Line(p + DOWN * 0.06, p, color=AXIS_GRAY, stroke_width=1.2))
            plot_g.add(Text(f"{t_tk:.1f}", font="Consolas", font_size=13, color=MUTED).next_to(p, DOWN, buff=0.10))
        for y_tk in [0, 1, 2, 3, 4]:
            p = map_pt(t_axis_min, float(y_tk))
            plot_g.add(Line(p + LEFT * 0.06, p, color=AXIS_GRAY, stroke_width=1.2))
            plot_g.add(Text(f"{y_tk}", font="Consolas", font_size=13, color=MUTED).next_to(p, LEFT, buff=0.12))
        plot_g.add(MathTex(r"t\ (\mathrm{ms})", font_size=21, color=MUTED).next_to(np.array([px1, py0, 0.0]), DOWN, buff=0.38).shift(LEFT * 0.50))
        plot_g.add(Text("相对势阱中心偏离  Δr (μm)", font="Noto Sans SC", font_size=16, color=MUTED).next_to(np.array([px0, py1, 0.0]), UP, buff=0.22).shift(RIGHT * 1.15))
        plot_g.add(DashedLine(map_pt(t_axis_min, 1.35), map_pt(t_axis_max, 1.35), color=TERRA, stroke_width=1.3, stroke_opacity=0.62, dash_length=0.11))
        plot_g.add(Text("势垒边缘", font="Noto Sans SC", font_size=13, color=TERRA).next_to(map_pt(t_axis_min + 0.015, 1.35), UP, buff=0.06, aligned_edge=LEFT))
        plot_g.add(DashedLine(map_pt(21.735, 0.0), map_pt(21.735, 4.15), color=DIM, stroke_width=1.0, stroke_opacity=0.65, dash_length=0.09))
        plot_g.add(Text("交接释放", font="Noto Sans SC", font_size=13, color=MUTED).next_to(map_pt(21.735, 4.15), UP, buff=0.06))
        plot_g.add(Text("单条真实 Verlet 轨迹  ·  risk_lost_53", font="Noto Sans SC", font_size=15, color=DIM).move_to(np.array([(px0 + px1) * 0.5, -2.56, 0.0])))

        pts = [map_pt(float(t_), float(r_)) for t_, r_ in zip(t_arr, dr_arr)]
        plot_g.add(VMobject().set_points_as_corners(pts).set_stroke(color=BLUE, width=6.5, opacity=0.16))
        plot_g.add(VMobject().set_points_as_corners(pts).set_stroke(color=BLUE, width=2.4, opacity=0.95))
        em = dr_arr >= 1.35
        e_pts = [map_pt(float(t_), float(r_)) for t_, r_ in zip(t_arr[em], dr_arr[em])]
        plot_g.add(VMobject().set_points_as_corners(e_pts).set_stroke(color=TERRA, width=7.0, opacity=0.22))
        plot_g.add(VMobject().set_points_as_corners(e_pts).set_stroke(color=TERRA, width=2.7, opacity=1.0))
        end_pt = map_pt(tv, dr_v)
        plot_g.add(make_glow_atom(end_pt, core_color="#FFFFFF", halo_color=BLUE, scale=0.64, escaped=True))
        tag = Text("22.032 ms 越界（alive=0）", font="Noto Sans SC", font_size=15, color=TERRA).move_to(np.array([3.65, 0.88, 0.0]))
        plot_g.add(Line(end_pt, tag.get_right() + RIGHT * 0.08, color=TERRA, stroke_width=1.15, stroke_opacity=0.78), tag)

        sub_b1 = Text("不解", font="Noto Sans SC", font_size=22, color="#F2EFE9")
        sub_beq = MathTex(r"2^{126}", font_size=30, color="#F2EFE9")
        sub_b2 = Text("维波函数，而是在移动高斯光镊中逐帧积分原子真实热轨迹。", font="Noto Sans SC", font_size=22, color="#F2EFE9")
        bottom_sub = VGroup(sub_b1, sub_beq, sub_b2).arrange(RIGHT, buff=0.08, aligned_edge=DOWN).to_edge(DOWN, buff=0.32)
        sub_beq.shift(UP * 0.03)
        ver_note = Text("阶段 IV-G 终审定稿（基于 R9）", font="Noto Sans SC", font_size=11, color="#555E6D").to_corner(DR, buff=0.14).shift(UP * 0.42)

        self.add(title, subtitle, clk_grp, well_g, well_eq, well_cap, plot_g, bottom_sub, ver_note)
        self.wait(0.05)
