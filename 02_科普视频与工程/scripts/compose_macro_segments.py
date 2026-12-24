"""
PIL/FFmpeg layered compositor for:
  - seg_P1.mp4  (Opening hardware showcase + achievement badges synced to timings_v2.json)
  - seg_P3A.mp4 (3 Hardware Bases + 11 Functions over multi-angle Cycles HQ plates + Sample-A callouts)
  - seg_P5.mp4  (Reversed Cycles pull-out + 4 Experimental Life-or-Death Questions + 4 pre-build tails)

All outputs are 1920x1080 @ 24 fps, subtitle-free, strictly locked to exact slot_dur in timings_v2.json!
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
PULLOUT_DIR = os.path.join(V_DIR, "renders_raw", "macro_pullout")
STILLS_DIR = os.path.join(V_DIR, "renders_raw", "macro_stills")
COMP_DIR = os.path.join(V_DIR, "renders_comp")
TMP_ROOT = os.path.join(COMP_DIR, "_tmp_macro")
os.makedirs(COMP_DIR, exist_ok=True)
os.makedirs(TMP_ROOT, exist_ok=True)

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
CARD_FILL = (13, 18, 28, 220)
CARD_STROKE = (39, 51, 71, 240)

W, H = 1920, 1080
FPS = 24


def load_seg(seg_id):
    data = json.load(open(TIMINGS_PATH, "r", encoding="utf-8"))
    seg = data["segments"][seg_id]
    cues = {c["cue_id"]: (c["start"] - seg["slot_start"], c["end"] - seg["slot_start"])
            for c in data["cues"] if c["seg_id"] == seg_id}
    return seg["slot_dur"], cues


def fnt(path, size):
    return ImageFont.truetype(path, int(round(size)))


def draw_text(draw, xy, text, font, fill, anchor="la", alpha=1.0, shadow=225, off=2):
    a = int(round(max(0.0, min(1.0, alpha)) * 255))
    if a <= 1:
        return
    x, y = xy
    if shadow > 0:
        sa = int(shadow * alpha)
        for ox, oy in ((off, off), (-1, 0), (1, 0), (0, -1), (0, 1)):
            draw.text((x + ox, y + oy), text, font=font, fill=(0, 0, 0, sa if (ox, oy) == (off, off) else int(sa * 0.65)), anchor=anchor)
    rgb = fill[:3]
    fa = int((fill[3] if len(fill) == 4 else 255) * alpha)
    draw.text((x, y), text, font=font, fill=rgb + (fa,), anchor=anchor)


def make_scrim_overlay(right_list=False):
    """Soft borderless dark corner/edge scrim so white typography always reads crisply over bright steel."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # Top-left gentle shadow wash for title
    tl = np.exp(-(((xx - 260.0) / 560.0) ** 2 + ((yy - 90.0) / 210.0) ** 2)) * 0.56
    a = tl
    if right_list:
        rl = np.clip((xx - 1460.0) / 380.0, 0.0, 1.0) ** 1.4
        ry = np.clip(1.0 - np.abs(yy - 320.0) / 480.0, 0.0, 1.0) ** 0.8
        a = np.maximum(a, rl * ry * 0.72)
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., 3] = np.clip(a * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


SCRIM_BASE = make_scrim_overlay(right_list=False)
SCRIM_RIGHT = make_scrim_overlay(right_list=True)


def ease_out(u):
    u = max(0.0, min(1.0, u))
    return 1.0 - (1.0 - u) ** 3


def fade_in_out(t, t0, t1, fi=0.45, fo=0.35):
    if t < t0 or t > t1:
        return 0.0
    a = 1.0
    if t - t0 < fi:
        a = min(a, ease_out((t - t0) / fi))
    if t1 - t < fo:
        a = min(a, ease_out((t1 - t) / fo))
    return a


def apply_vignette(img_rgb, edge_dark=0.58, bottom_start=0.84, bottom_solid=0.93):
    arr = np.asarray(img_rgb, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.52)
    ny = (yy - h * 0.48) / (h * 0.56)
    vig = 1.0 - np.clip((nx * nx + ny * ny - 0.35) / 1.35, 0.0, 1.0) ** 1.35 * edge_dark
    bf = np.clip((yy / h - bottom_start) / (bottom_solid - bottom_start), 0.0, 1.0)
    bf = bf * bf * (3.0 - 2.0 * bf)
    vig *= (1.0 - bf)
    arr = np.clip(arr, 0.0, 1.0) ** 1.07
    return Image.fromarray(np.clip(arr * vig[..., None] * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def load_still_cached(name, cache):
    if name not in cache:
        p = os.path.join(STILLS_DIR, name)
        if not os.path.exists(p):
            p = os.path.join(V_DIR, "试镜", "key_cycles_1080p_f060.png")
        img = Image.open(p).convert("RGB")
        if img.size != (W, H):
            img = img.resize((W, H), Image.Resampling.LANCZOS)
        cache[name] = apply_vignette(img, edge_dark=0.56)
    return cache[name]


def ken_burns(img, u, z0=1.00, z1=1.08, px0=0.0, px1=0.0, py0=0.0, py1=0.0):
    u = max(0.0, min(1.0, u))
    z = z0 + (z1 - z0) * u
    cw, ch = W / z, H / z
    cx = W * (0.5 + px0 + (px1 - px0) * u)
    cy = H * (0.5 + py0 + (py1 - py0) * u)
    x0 = max(0.0, min(W - cw, cx - cw * 0.5))
    y0 = max(0.0, min(H - ch, cy - ch * 0.5))
    crop = img.crop((x0, y0, x0 + cw, y0 + ch))
    return crop.resize((W, H), Image.Resampling.BICUBIC)


def draw_leader(draw, ax, ay, mx, my, ex, title, sub, align="right", alpha=1.0):
    a = int(round(max(0.0, min(1.0, alpha)) * 225))
    if a <= 2:
        return
    draw.line([(ax, ay), (mx, my), (ex, my)], fill=(238, 235, 228, a), width=2)
    draw.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), outline=(238, 235, 228, a), width=2)
    draw.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=(238, 235, 228, int(a * 1.1 if a * 1.1 < 255 else 255)))
    if align == "right":
        draw_text(draw, (ex - 16, my - 24), title, fnt(FONT_MED, 29), OFFWHITE, anchor="ra", alpha=alpha)
        if sub:
            draw_text(draw, (ex - 16, my + 8), sub, fnt(FONT_REG, 19), MUTED, anchor="ra", alpha=alpha)
    else:
        draw_text(draw, (ex + 16, my - 24), title, fnt(FONT_MED, 29), OFFWHITE, anchor="la", alpha=alpha)
        if sub:
            draw_text(draw, (ex + 16, my + 8), sub, fnt(FONT_REG, 19), MUTED, anchor="la", alpha=alpha)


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
    for rgb_img in frame_iter:
        proc.stdin.write(rgb_img.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg encode failed rc={rc} for {out_mp4}")
    print(f"Saved {out_mp4}", flush=True)


def get_pullout_frame(idx_1_to_120, cache):
    idx = max(1, min(120, int(idx_1_to_120)))
    if idx not in cache:
        p = os.path.join(PULLOUT_DIR, f"f_{idx:04d}.png")
        img = Image.open(p).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        cache[idx] = apply_vignette(img, edge_dark=0.58)
        # Keep memory modest
        if len(cache) > 16:
            cache.pop(next(iter(cache)))
    return cache[idx]


def build_P1():
    dur, cues = load_seg("P1")
    n_frames = int(round(dur * FPS))
    print(f"[P1] dur={dur:.2f}s ({n_frames} frames)", flush=True)
    scache = {}
    pcache = {}
    out_mp4 = os.path.join(COMP_DIR, "seg_P1.mp4")

    # Timeline phases inside P1
    t_03 = cues["P1_03"][0]
    t_04 = cues["P1_04"][0]
    t_05 = cues["P1_05"][0]
    t_06 = cues["P1_06"][0]
    t_07 = cues["P1_07"][0]

    def frames():
        for i in range(n_frames):
            t = i / FPS
            # Visual plate sequence:
            # 0..5.0s: continuous Cycles HQ pull-out at exact native 24 fps (zero frame duplication!)
            if t < 5.0:
                fr = 1 + min(119, i)
                base = get_pullout_frame(fr, pcache)
            elif t < t_05:
                u = (t - 5.0) / max(0.1, t_05 - 5.0)
                base = ken_burns(load_still_cached("overview_beams_on.png", scache), u, 1.00, 1.09, -0.02, 0.02, 0.0, -0.02)
                if t - 5.0 < 0.55:
                    base = Image.blend(get_pullout_frame(120, pcache), base, ease_out((t - 5.0) / 0.55))
            elif t < t_07:
                u = (t - t_05) / max(0.1, t_07 - t_05)
                base = ken_burns(load_still_cached("core_beams_on.png", scache), u, 1.08, 1.00, 0.02, -0.01, -0.01, 0.01)
            else:
                u = (t - t_07) / max(0.1, dur - t_07)
                base = ken_burns(load_still_cached("overview.png", scache), u, 1.00, 1.06, 0.0, 0.0, 0.0, -0.01)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            # Opening borderless hero title (fades nicely after P1_02)
            a_title = fade_in_out(t, 0.3, t_03 - 0.15, fi=0.9, fo=0.6)
            if a_title > 0.01:
                draw_text(d, (88, 72), "S126-R 中性原子量子计算机", fnt(FONT_MED, 52), OFFWHITE, alpha=a_title, off=3)
                draw_text(d, (90, 140), "三维整机方案 · 物理架构与性能研究", fnt(FONT_REG, 24), GOLD, alpha=a_title, off=2)

            # Corner quiet header once main title recedes
            if t >= t_03 - 0.3:
                a_hdr = fade_in_out(t, t_03 - 0.3, dur, fi=0.6, fo=0.4)
                draw_text(d, (80, 56), "整机方案与阶段成果", fnt(FONT_MED, 36), OFFWHITE, alpha=a_hdr)
                draw_text(d, (82, 106), "先看我们已经做成了什么", fnt(FONT_REG, 19), MUTED, alpha=a_hdr)

            # Right-side clean staggered achievement badges (NO number dump!)
            ach = [
                (t_03, "126 颗中性铷原子目标", GOLD),
                (t_04, "2 个逻辑比特三维布局", BLUE),
                (t_04 + 1.0, "核心空间干涉排查", OFFWHITE),
                (t_05, "可追溯设计预算与全流程时序", OFFWHITE),
                (t_06, "分层物理仿真定位误差", GOLD),
            ]
            ay = 190
            for t_start, txt, col in ach:
                a_b = fade_in_out(t, t_start, t_07 + 0.3, fi=0.55, fo=0.55)
                if a_b > 0.01:
                    d.rectangle([W - 485, ay + 6, W - 479, ay + 36], fill=col + (int(225 * a_b),))
                    draw_text(d, (W - 462, ay + 4), txt, fnt(FONT_REG, 24), OFFWHITE, alpha=a_b)
                ay += 54

            # Honest scope stamp on P1_07
            a_hon = fade_in_out(t, t_07, dur, fi=0.6, fo=0.35)
            if a_hon > 0.01:
                d.rounded_rectangle([W // 2 - 335, 818, W // 2 + 335, 878], radius=10,
                                    fill=(13, 18, 28, int(218 * a_hon)),
                                    outline=(201, 164, 107, int(190 * a_hon)), width=1)
                draw_text(d, (W // 2, 848), "课程设计与数值研究方案  ·  尚未搭成实机",
                          fnt(FONT_MED, 24), GOLD, anchor="mm", alpha=a_hon)

            draw_text(d, (W - 60, H - 140), f"Cycles 路径追踪渲染 · {VERSION_STAMP}",
                      fnt(FONT_REG, 15), (125, 134, 148, 210), anchor="ra")

            comp = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
            yield comp

    encode_pipe(out_mp4, frames())


def build_P3A():
    dur, cues = load_seg("P3A")
    n_frames = int(round(dur * FPS))
    print(f"[P3A] dur={dur:.2f}s ({n_frames} frames)", flush=True)
    scache = {}
    out_mp4 = os.path.join(COMP_DIR, "seg_P3A.mp4")

    t_ov_s = cues["P3A_05"][0]
    t_ov_e = cues["P3A_06"][0]
    t_05b = cues["P3A_05b"][0]
    t_05c = cues["P3A_05c"][0]
    t_05d = cues["P3A_05d"][0]
    t_rev = max(t_05d + 1.0, t_ov_e - 1.6)

    # Darkened backdrop for editorial overview screen (~16% brightness over pure black)
    ov_src = load_still_cached("overview.png", scache)
    ov_bg = Image.fromarray(np.clip(np.asarray(ov_src, dtype=np.float32) * 0.16, 0, 255).astype(np.uint8), mode="RGB")

    # Shot list mapped directly to narration cues
    shots = [
        (0.0, t_ov_s, "core_beams_on.png", "石英科学玻璃池", "核心枢纽 · 超高真空与多向光路",
         [(850, 515, 610, 395, 385, "石英科学腔", "镀增透膜 · 不屏蔽微波", "right"),
          (1050, 815, 1235, 720, 1405, "高 NA 显微物镜", "预抵消玻璃像差 · 聚光成像", "left")], []),
        (t_ov_e, cues["P3A_09"][0], "vacuum.png", "基座 1 · 原子与真空", "功能 01：减速、聚拢与捕获热原子",
         [(995, 585, 690, 355, 455, "线圈与石英池", "提供热蒸气与观测区", "right"),
          (1265, 255, 1345, 195, 1430, "离子泵与抽气阀", "维持科学池超高真空环境", "left")], [1]),
        (cues["P3A_09"][0], cues["P3A_11"][0], "array.png", "基座 2 · 光场与磁场", "功能 02：冷却降温与内态归零",
         [(860, 470, 625, 375, 455, "线圈与冷却光头", "偏振梯度冷却 · 光泵浦", "right")], [2]),
        (cues["P3A_11"][0], cues["P3A_14"][0], "core_beams_on.png", "基座 2 · 静态与移动光镊", "功能 03 存储寻址 · 功能 06 精准搬运",
         [(860, 535, 610, 415, 395, "852 nm 双路光镊", "空间光调制器 + 声光偏转器", "right"),
          (1050, 800, 1235, 705, 1395, "双高 NA 物镜", "聚焦形成光阱阵列", "left")], [3, 6]),
        (cues["P3A_14"][0], cues["P3A_16"][0], "glass_cell_macro.png", "基座 2 · 单 / 双比特门光路", "功能 04 单比特控制 · 功能 05 多比特纠缠",
         [(835, 515, 600, 400, 385, "局域拉曼光", "功能 04 · 单比特控制", "right"),
          (1020, 480, 1205, 360, 1365, "420 + 1015 nm 双色光", "功能 05 · 里德堡纠缠（示意）", "left")], [4, 5]),
        (cues["P3A_16"][0], cues["P3A_19"][0], "t74_microwave_horn.png", "基座 2 · 微波回波与扩展操控", "电磁近场区 · 均匀度须到货实测",
         [(960, 320, 720, 275, 495, "波导馈线接口", "近场区异常可关停退回拉曼", "right"),
          (1135, 620, 1315, 545, 1465, "池外微波喇叭", "回波脉冲护住等待相位", "left")], [11]),
        (cues["P3A_19"][0], cues["P3A_22"][0], "read.png", "基座 3 · 成像与控制", "高灵敏度相机 · 统一时钟 · 波形控制板",
         [(380, 585, 330, 425, 290, "高灵敏度相机", "功能 07 测量 · 功能 08 重排", "right"),
          (1080, 610, 1235, 485, 1365, "透镜与控制支路", "功能 09 同步 · 功能 10 离线译码", "left")], [7, 8, 9, 10]),
        (cues["P3A_22"][0], dur, "overview_beams_on.png", "整机设计预算概览", "仅为估价 · 尚非采购合同", [], []),
    ]

    fn_list = [
        (1, "原子捕获"),
        (2, "冷却归零"),
        (3, "静态存储"),
        (4, "单比特门"),
        (5, "纠缠门"),
        (6, "搬运配对"),
        (7, "测量重置"),
        (8, "补给重排"),
        (9, "全机同步"),
        (10, "离线纠错"),
        (11, "非 Clifford 门"),
    ]

    ov_rows = [
        (t_05b, 205, 145, BLUE, "基座 01", "原子与真空基座", "提供热蒸气与超高真空，捕获中性原子",
         [[("01", "原子捕获")]]),
        (t_05c, 415, 195, GOLD, "基座 02", "光场与磁场基座", "冷却归零、光镊存搬与各类量子门操控",
         [[("02", "冷却归零"), ("03", "静态存储"), ("04", "单比特门")],
          [("05", "纠缠门"), ("06", "搬运配对"), ("11", "非 Clifford 门")]]),
        (t_05d, 665, 165, OFFWHITE, "基座 03", "成像与控制基座", "荧光读出、重排补位、全机同步与离线纠错",
         [[("07", "测量重置"), ("08", "补给重排")],
          [("09", "全机同步"), ("10", "纠错反馈")]]),
    ]

    def frames():
        for i in range(n_frames):
            t = i / FPS
            # Dedicated editorial overview screen during P3A_05 .. P3A_06
            if t_ov_s <= t < t_ov_e:
                base = ov_bg
                if t - t_ov_s < 0.45:
                    prev_img = load_still_cached("core_beams_on.png", scache)
                    base = Image.blend(prev_img, ov_bg, ease_out((t - t_ov_s) / 0.45))

                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)

                a_hdr = fade_in_out(t, t_ov_s, t_ov_e, fi=0.45, fo=0.35)
                draw_text(d, (76, 48), "三套硬件基座与十一项功能", fnt(FONT_MED, 46), OFFWHITE, alpha=a_hdr)
                draw_text(d, (78, 108), "围绕石英科学玻璃池协同工作", fnt(FONT_REG, 25), GOLD, alpha=a_hdr)

                for r_idx, (t_r, ry, rh, col, code_lbl, name_lbl, desc_lbl, grid_rows) in enumerate(ov_rows):
                    # Stagger all 3 base headers in softly during P3A_05 so screen is never empty,
                    # then highlight each base brightly with its function items on P3A_05b/05c/05d.
                    t_preview = t_ov_s + 0.55 + r_idx * 0.45
                    if t < t_preview:
                        continue
                    prev_a = ease_out((t - t_preview) / 0.55)
                    fn_enter = 0.0 if t < t_r - 0.10 else ease_out((t - t_r + 0.10) / 0.55)

                    # Focus brightness: preview=0.45, active=1.0, dimmed after next enters=0.44, final overview=1.0
                    if t < t_r - 0.10:
                        focus_a = 0.45
                    elif r_idx == 0 and t >= t_05c and t < t_rev:
                        focus_a = 1.0 - 0.56 * ease_out((t - t_05c) / 0.45)
                    elif r_idx == 1 and t >= t_05d and t < t_rev:
                        focus_a = 1.0 - 0.56 * ease_out((t - t_05d) / 0.45)
                    elif t >= t_rev:
                        u_rev = ease_out((t - t_rev) / 0.65)
                        base_prev = 0.44 if r_idx < 2 else 1.0
                        focus_a = base_prev + (1.0 - base_prev) * u_rev
                    else:
                        focus_a = 0.45 + 0.55 * fn_enter

                    exit_a = 1.0 if (t_ov_e - t > 0.35) else max(0.0, (t_ov_e - t) / 0.35)
                    ra = prev_a * focus_a * exit_a
                    fa_grid = prev_a * (0.28 + 0.72 * fn_enter) * focus_a * exit_a
                    slide_x = int(round((1.0 - prev_a) * 24))

                    lx = 76 + slide_x
                    # Left vertical accent bar (matching SegP2 editorial style, no heavy boxes!)
                    d.rectangle([lx, ry + 12, lx + 6, ry + rh - 24], fill=col + (int(235 * ra),))
                    draw_text(d, (lx + 28, ry + 26), code_lbl, fnt(FONT_MED, 40), col, alpha=ra)
                    draw_text(d, (lx + 204, ry + 20), name_lbl, fnt(FONT_MED, 34), OFFWHITE, alpha=ra)
                    draw_text(d, (lx + 204, ry + 76), desc_lbl, fnt(FONT_REG, 23), MUTED, alpha=ra)

                    # Right-side borderless inline function index grid (enlarged fonts)
                    gx_start = 920 + slide_x + int(round((1.0 - fn_enter) * 14))
                    col_w = 312
                    gy0 = (ry + 44) if len(grid_rows) == 1 else (ry + 28)
                    for row_k, items in enumerate(grid_rows):
                        gy = gy0 + row_k * 68
                        for col_k, (fnum_s, fname_s) in enumerate(items):
                            fx = gx_start + col_k * col_w
                            draw_text(d, (fx, gy + 2), fnum_s, fnt(FONT_MONO, 28), col, alpha=fa_grid)
                            draw_text(d, (fx + 48, gy), fname_s, fnt(FONT_REG, 29), OFFWHITE, alpha=fa_grid)

                    # Thin subtle horizontal separator (#273347)
                    d.line([(76, ry + rh + 14), (W - 76, ry + rh + 14)],
                           fill=(39, 51, 71, int(195 * prev_a * exit_a)), width=1)

                draw_text(d, (W - 60, H - 140), f"Cycles 路径追踪渲染 · {VERSION_STAMP}",
                          fnt(FONT_REG, 15), (125, 134, 148, 210), anchor="ra")
                yield Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
                continue

            # Find active shot
            s_idx = 0
            for k, sh in enumerate(shots):
                if sh[0] <= t < sh[1]:
                    s_idx = k
                    break
            else:
                s_idx = len(shots) - 1
            t0, t1, img_name, title, sub, leaders, active_fns = shots[s_idx]
            u = (t - t0) / max(0.1, t1 - t0)
            base = ken_burns(load_still_cached(img_name, scache), u, 1.00, 1.07, -0.01, 0.01, 0.0, -0.01)

            # Soft cross-fade at shot transition
            if t - t0 < 0.45 and s_idx > 0:
                prev_img = ov_bg if s_idx == 1 else load_still_cached(shots[s_idx - 1][2], scache)
                alpha_mix = ease_out((t - t0) / 0.45)
                base = Image.blend(prev_img, base, alpha_mix)

            show_rlist = (t_ov_e <= t < cues["P3A_22"][0])
            scrim = SCRIM_RIGHT if show_rlist else SCRIM_BASE
            base_s = Image.alpha_composite(base.convert("RGBA"), scrim)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            # Top-left borderless title
            a_sh = fade_in_out(t, t0, t1, fi=0.45, fo=0.35)
            draw_text(d, (76, 52), title, fnt(FONT_MED, 40), OFFWHITE, alpha=a_sh)
            draw_text(d, (78, 106), sub, fnt(FONT_REG, 21), GOLD if active_fns else MUTED, alpha=a_sh)

            # Precision Sample-A white leader lines
            for (ax, ay, mx, my, ex, lt, ls, al) in leaders:
                draw_leader(d, ax, ay, mx, my, ex, lt, ls, align=al, alpha=fade_in_out(t, t0 + 0.35, t1 - 0.1, fi=0.5, fo=0.35))

            # Right-side gracefully animated borderless 11-function editorial list (ZERO 11-box bottom rail!)
            if show_rlist:
                list_a = fade_in_out(t, t_ov_e, cues["P3A_22"][0], fi=0.6, fo=0.45)
                draw_text(d, (W - 68, 54), "3 套基座 · 11 项功能", fnt(FONT_MED, 21), BLUE, anchor="ra", alpha=list_a)
                ly = 104
                for fnum, fname in fn_list:
                    is_act = fnum in active_fns
                    col = GOLD if is_act else MUTED
                    fa = list_a * (1.0 if is_act else 0.62)
                    if is_act:
                        d.rectangle([W - 238, ly + 4, W - 233, ly + 26], fill=GOLD + (int(240 * list_a),))
                    draw_text(d, (W - 220, ly), f"{fnum:02d}", fnt(FONT_MONO, 19), col, alpha=fa)
                    draw_text(d, (W - 180, ly - 1), fname, fnt(FONT_MED if is_act else FONT_REG, 20), OFFWHITE if is_act else MUTED, alpha=fa)
                    ly += 34

            # Budget sleek bar at P3A_22..23
            if t >= cues["P3A_22"][0]:
                ba = fade_in_out(t, cues["P3A_22"][0], dur, fi=0.55, fo=0.35)
                bw_u = ease_out((t - cues["P3A_22"][0]) / 1.4)
                cx0, cy0, cw, ch = 360, 440, 1200, 190
                d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=14,
                                    fill=(13, 18, 28, int(222 * ba)), outline=(39, 51, 71, int(230 * ba)), width=1)
                draw_text(d, (cx0 + 48, cy0 + 30), "整机设计预算估价（约 246 万美元）", fnt(FONT_MED, 30), OFFWHITE, alpha=ba)
                # Horizontal bar
                bx0, by0, bmax, bh = cx0 + 48, cy0 + 96, 1104, 24
                d.rectangle([bx0, by0, bx0 + bmax, by0 + bh], fill=(28, 36, 52, int(255 * ba)))
                fill_w = int(bmax * 0.86 * bw_u)
                d.rectangle([bx0, by0, bx0 + fill_w, by0 + bh], fill=GOLD + (int(235 * ba),))
                risk_w = int(bmax * 0.11 * bw_u)
                d.rectangle([bx0 + fill_w, by0, bx0 + fill_w + risk_w, by0 + bh], fill=TERRA + (int(225 * ba),))
                draw_text(d, (bx0, by0 + 38), "含商用器件与少量简易自制件", fnt(FONT_REG, 19), BLUE, alpha=ba)
                draw_text(d, (bx0 + bmax, by0 + 38), "含四十多项旧报价待核现货 · 尚非采购合同", fnt(FONT_REG, 19), TERRA, anchor="ra", alpha=ba)

            draw_text(d, (W - 60, H - 140), f"Cycles 路径追踪渲染 · {VERSION_STAMP}",
                      fnt(FONT_REG, 15), (125, 134, 148, 210), anchor="ra")
            yield Image.alpha_composite(base_s, ov).convert("RGB")

    encode_pipe(out_mp4, frames())


def build_P5():
    dur, cues = load_seg("P5")
    n_frames = int(round(dur * FPS))
    print(f"[P5] dur={dur:.2f}s ({n_frames} frames)", flush=True)
    scache = {}
    pcache = {}
    out_mp4 = os.path.join(COMP_DIR, "seg_P5.mp4")

    t_q1 = cues["P5_02"][0]
    t_q2 = cues["P5_02"][0] + 0.50 * (cues["P5_02"][1] - cues["P5_02"][0])
    t_q3 = cues["P5_04"][0]
    t_q4 = cues["P5_05"][0]
    t_tail = cues["P5_06"][0]
    t_opt = cues["P5_08a"][0]
    t_o1 = cues["P5_08b"][0]
    t_o2 = cues["P5_09"][0]
    t_o3 = cues["P5_10"][0]

    opt_src = load_still_cached("overview_beams_on.png", scache)
    opt_bg = Image.fromarray(np.clip(np.asarray(opt_src, dtype=np.float32) * 0.22, 0, 255).astype(np.uint8), mode="RGB")

    def frames():
        for i in range(n_frames):
            t = i / FPS
            if t < 5.0:
                fr = max(1, 120 - i)
                base = get_pullout_frame(fr, pcache)
            elif t < t_opt:
                u = (t - 5.0) / max(0.1, t_opt - 5.0)
                base = ken_burns(load_still_cached("overview.png", scache), u, 1.00, 1.06, 0.0, 0.0, 0.0, -0.01)
                if t - 5.0 < 0.55:
                    base = Image.blend(get_pullout_frame(1, pcache), base, ease_out((t - 5.0) / 0.55))
            else:
                base = opt_bg
                if t - t_opt < 0.55:
                    prev_ov = ken_burns(load_still_cached("overview.png", scache), 1.0, 1.00, 1.06, 0.0, 0.0, 0.0, -0.01)
                    base = Image.blend(prev_ov, opt_bg, ease_out((t - t_opt) / 0.55))

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            # Phase 1 & 1b: Four key questions (enlarged Fig 5 cards & fonts) + 2 pre-build details
            if t < t_opt:
                a_h1 = fade_in_out(t, 0.0, t_opt, fi=0.45, fo=0.35)
                draw_text(d, (68, 48), "留给真实实验的四个关键问题", fnt(FONT_MED, 46), OFFWHITE, alpha=a_h1)
                draw_text(d, (70, 108), "若真搬上实验台，必须最先实测裁决的四件事", fnt(FONT_REG, 25), MUTED, alpha=a_h1)

                q_cards = [
                    (t_q1, 64, 196, "01", "60 秒", "单光镊原子寿命能否达标？", BLUE),
                    (t_q2, 64, 400, "02", "1 秒", "静态存储受保护相干能否达标？", GOLD),
                    (t_q3, 1276, 196, "03", "≥ 90%", "搬运回波最差相位窗对比度", GOLD),
                    (t_q4, 1276, 400, "04", "净收益？", "同任务同资源连续逻辑纠错", TERRA),
                ]
                for ts_q, qx, qy, qn, qv, ql, qcol in q_cards:
                    qa = fade_in_out(t, ts_q, t_tail - 0.1, fi=0.55, fo=0.40)
                    if qa > 0.01:
                        d.rounded_rectangle([qx, qy, qx + 580, qy + 168], radius=14,
                                            fill=(13, 18, 28, int(222 * qa)),
                                            outline=(39, 51, 71, int(238 * qa)), width=1)
                        d.rectangle([qx, qy + 20, qx + 7, qy + 148], fill=qcol + (int(240 * qa),))
                        draw_text(d, (qx + 30, qy + 24), qn, fnt(FONT_MONO, 28), qcol, alpha=qa)
                        draw_text(d, (qx + 548, qy + 18), qv, fnt(FONT_MED, 44), qcol, anchor="ra", alpha=qa)
                        draw_text(d, (qx + 30, qy + 96), ql, fnt(FONT_REG, 28), OFFWHITE, alpha=qa)

                if t >= t_tail - 0.15:
                    ta = fade_in_out(t, t_tail, t_opt - 0.05, fi=0.50, fo=0.35)
                    cx0, cy0, cw, ch = 360, 320, 1200, 270
                    d.rounded_rectangle([cx0, cy0, cx0 + cw, cy0 + ch], radius=14,
                                        fill=(13, 18, 28, int(228 * ta)), outline=(39, 51, 71, int(240 * ta)), width=1)
                    draw_text(d, (cx0 + 50, cy0 + 36), "动工前须落地核清的两项工程细节", fnt(FONT_MED, 32), GOLD, alpha=ta)
                    d.line([(cx0 + 50, cy0 + 92), (cx0 + cw - 50, cy0 + 92)], fill=(39, 51, 71, int(220 * ta)), width=1)
                    tails = [
                        ("01", "支架与镜筒的接缝公差复核", BLUE),
                        ("02", "微波喇叭实物尺寸与近场实测", GOLD),
                    ]
                    ty = cy0 + 124
                    for tn, ttxt, tc in tails:
                        draw_text(d, (cx0 + 54, ty), tn, fnt(FONT_MONO, 26), tc, alpha=ta)
                        draw_text(d, (cx0 + 120, ty - 2), ttxt, fnt(FONT_REG, 29), OFFWHITE, alpha=ta)
                        ty += 64

            # Phase 2: Three future optimization directions (1 + 3 + 4)
            else:
                a_h2 = fade_in_out(t, t_opt, dur, fi=0.50, fo=0.30)
                draw_text(d, (68, 48), "后续三大优化方向", fnt(FONT_MED, 46), OFFWHITE, alpha=a_h2)
                draw_text(d, (70, 108), "主要面向错误率压低 · 支撑连续纠错与长流程计算", fnt(FONT_REG, 25), GOLD, alpha=a_h2)

                opt_cards = [
                    (t_o1, 210, "01", "分区非破坏性中途读出",
                     "辅助原子单独拍照并复用，不照毁计算原子 · 打通连续纠错与长流程", BLUE),
                    (t_o2, 400, "02", "运行期在线持续原子补给",
                     "运行中动态补给原子 · 破解开机等待过长与中途原子丢失", GOLD),
                    (t_o3, 590, "03", "多项硬件误差协同降噪",
                     "同步压低初温、单双比特门误差与等待失相 · 共同跨过纠错门槛", TERRA),
                ]
                for ts_o, oy, onum, otitle, odesc, ocol in opt_cards:
                    if t < ts_o - 0.05:
                        continue
                    oa = min(1.0, (t - ts_o + 0.05) / 0.55)
                    ox0, ox1 = 220, 1700
                    shift_y = int(round((1.0 - ease_out(oa)) * 18))
                    oy_s = oy + shift_y
                    d.rounded_rectangle([ox0, oy_s, ox1, oy_s + 158], radius=14,
                                        fill=(12, 17, 27, int(226 * oa)),
                                        outline=(39, 51, 71, int(235 * oa)), width=1)
                    d.rectangle([ox0, oy_s + 22, ox0 + 7, oy_s + 136], fill=ocol + (int(240 * oa),))
                    draw_text(d, (ox0 + 44, oy_s + 48), onum, fnt(FONT_MONO, 38), ocol, alpha=oa)
                    draw_text(d, (ox0 + 136, oy_s + 30), otitle, fnt(FONT_MED, 34), OFFWHITE, alpha=oa)
                    draw_text(d, (ox0 + 136, oy_s + 92), odesc, fnt(FONT_REG, 25), MUTED, alpha=oa)

            draw_text(d, (W - 60, H - 140), f"Cycles 路径追踪渲染 · {VERSION_STAMP}",
                      fnt(FONT_REG, 15), (125, 134, 148, 210), anchor="ra")
            yield Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    encode_pipe(out_mp4, frames())


if __name__ == "__main__":
    targets = sys.argv[1:] if len(sys.argv) > 1 else ["P1", "P3A", "P5"]
    if "P1" in targets:
        build_P1()
    if "P3A" in targets:
        build_P3A()
    if "P5" in targets:
        build_P5()
