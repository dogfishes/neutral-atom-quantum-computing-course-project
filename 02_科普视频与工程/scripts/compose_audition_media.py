"""Compose audition comparison videos and high-res keyframe comparison sheet.
Uses PIL (Microsoft YaHei C:\\Windows\\Fonts\\msyh.ttc) for crisp Chinese overlays
and ffmpeg (H.264 yuv420p CRF 18) for final MP4 assembly.
"""
import json
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
AUD = os.path.join(V, "试镜")
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
LOG_PATH = os.path.join(AUD, "bench_timings.json")


def get_font(size):
    return ImageFont.truetype(FONT_PATH, size)


def run_cmd(cmd):
    print("RUN:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def encode_sequence(pattern, start_num, out_mp4):
    cmd = [
        "ffmpeg", "-y",
        "-framerate", "24",
        "-start_number", str(start_num),
        "-i", pattern,
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-movflags", "+faststart",
        out_mp4,
    ]
    run_cmd(cmd)


def make_compare_overlay(log, out_png):
    w, h = 1920, 1080
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    ee = log.get("eevee", {})
    cy = log.get("cycles", {})
    ee_s = ee.get("seq_summary", {})
    cy_s = cy.get("seq_summary", {})

    f_title = get_font(26)
    f_sub = get_font(20)
    f_badge = get_font(22)

    # Top bar
    d.rectangle([0, 0, w, 68], fill=(6, 11, 22, 215))
    d.line([(0, 68), (w, 68)], fill=(65, 110, 165, 180), width=2)
    d.text((28, 17), "S126-R 整机 5 秒运动试镜对比｜EEVEE OpenGL（无阴影） vs Cycles CPU（8s + OIDN 物理折射）", font=f_title, fill=(235, 244, 255, 255))
    d.text((1565, 22), "光路示意：852 / 780 nm", font=f_sub, fill=(255, 165, 165, 240))

    # Center split divider
    d.line([(w // 2, 68), (w // 2, h - 94)], fill=(200, 220, 245, 220), width=3)

    # Engine badges (top-left of each pane)
    d.rounded_rectangle([24, 86, 490, 128], radius=8, fill=(10, 18, 34, 210), outline=(255, 150, 120, 190), width=2)
    d.text((38, 93), "左：EEVEE OpenGL（无阴影 / 假玻璃）", font=f_badge, fill=(255, 215, 195, 255))

    d.rounded_rectangle([w // 2 + 24, 86, w // 2 + 520, 128], radius=8, fill=(10, 18, 34, 210), outline=(90, 200, 255, 210), width=2)
    d.text((w // 2 + 38, 93), "右：Cycles CPU（8 采样 + OIDN 真折射）", font=f_badge, fill=(195, 238, 255, 255))

    # Bottom metrics bar
    d.rectangle([0, h - 94, w, h], fill=(6, 11, 22, 225))
    d.line([(0, h - 94), (w, h - 94)], fill=(65, 110, 165, 180), width=2)

    ee_line1 = f"序列测试：{ee.get('seq_res',[0,0])[0]}×{ee.get('seq_res',[0,0])[1]} @ {ee.get('samples',32)} TAA｜稳态均值 {ee_s.get('steady_mean_sec','?')} s/帧｜总耗时 {ee_s.get('total_sec','?')} s"
    ee_line2 = f"1080p 实测均值：{ee.get('key_1080p_mean_sec','?')} s/帧｜备注：集显必须关闭阴影否则金属全黑；石英呈乳白虚影"
    d.text((28, h - 80), ee_line1, font=f_sub, fill=(235, 220, 210, 255))
    d.text((28, h - 46), ee_line2, font=get_font(18), fill=(195, 180, 170, 235))

    cy_line1 = f"序列测试：{cy.get('seq_res',[0,0])[0]}×{cy.get('seq_res',[0,0])[1]} @ {cy.get('samples',8)} 采样+OIDN｜稳态均值 {cy_s.get('steady_mean_sec','?')} s/帧｜总耗时 {cy_s.get('total_sec','?')} s"
    cy_line2 = f"1080p 实测均值：{cy.get('key_1080p_mean_sec','?')} s/帧｜备注：反弹 4/1/2/4/4；石英折射、铜泽与接触阴影真实"
    d.text((w // 2 + 28, h - 80), cy_line1, font=f_sub, fill=(205, 235, 250, 255))
    d.text((w // 2 + 28, h - 46), cy_line2, font=get_font(18), fill=(165, 205, 225, 235))

    img.save(out_png)


def make_compare_video(log):
    ee_mp4 = os.path.join(AUD, "macro_eevee_5s.mp4")
    cy_mp4 = os.path.join(AUD, "macro_cycles_5s.mp4")
    overlay_png = os.path.join(AUD, "diag_archive", "compare_overlay.png")
    os.makedirs(os.path.dirname(overlay_png), exist_ok=True)
    make_compare_overlay(log, overlay_png)

    out_mp4 = os.path.join(AUD, "macro_compare_eevee_vs_cycles.mp4")
    # Stack left=eevee (960x540 centered vertically inside 960x918 pane) vs right=cycles (960x540)
    # Better: crop/fill each half symmetrically to 960x918? NO — keep full aspect ratio with dark letterbox!
    fc = (
        "[0:v]scale=960:540,pad=960:1080:0:230:#070c17[left];"
        "[1:v]scale=960:540,pad=960:1080:0:230:#070c17[right];"
        "[left][right]hstack=inputs=2[base];"
        "[base][2:v]overlay=0:0,format=yuv420p[v]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-i", ee_mp4,
        "-i", cy_mp4,
        "-i", overlay_png,
        "-filter_complex", fc,
        "-map", "[v]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-movflags", "+faststart",
        out_mp4,
    ]
    run_cmd(cmd)


def make_keyframes_sheet(log):
    ee = log.get("eevee", {})
    cy = log.get("cycles", {})
    cell_w, cell_h = 840, 472
    pad = 24
    header_h = 86
    footer_h = 46
    rows = [(1, "第 1 帧｜石英科学池微距特写"), (60, "第 60 帧｜拉远过渡（线圈与物镜）"), (120, "第 120 帧｜核心区与光路全貌")]

    # Add 4th row: 2x magnified crop of quartz science cell from frame 1 (1920x1080 native!)
    total_w = pad * 3 + cell_w * 2
    total_h = header_h + (len(rows) + 1) * (cell_h + 38 + pad) + footer_h
    canvas = Image.new("RGB", (total_w, total_h), (8, 13, 24))
    d = ImageDraw.Draw(canvas)

    f_h1 = get_font(30)
    f_h2 = get_font(20)
    f_row = get_font(21)

    d.text((pad, 18), "S126-R 整机 1920×1080 原图关键帧对比（EEVEE OpenGL 无阴影 vs Cycles CPU 8s + OIDN）", font=f_h1, fill=(238, 245, 255))
    d.text(
        (pad, 56),
        f"左列：EEVEE OpenGL 32 TAA（1080p 均值 {ee.get('key_1080p_mean_sec','?')} s/帧，关闭阴影+假玻璃）  ｜  右列：Cycles CPU 8s+OIDN（1080p 均值 {cy.get('key_1080p_mean_sec','?')} s/帧，真实折射与阴影）",
        font=f_h2,
        fill=(180, 205, 232),
    )

    y = header_h
    for fr, label in rows:
        p_ee = os.path.join(AUD, f"key_eevee_1080p_f{fr:03d}.png")
        p_cy = os.path.join(AUD, f"key_cycles_1080p_f{fr:03d}.png")
        im_ee = Image.open(p_ee).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        im_cy = Image.open(p_cy).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)

        d.text((pad, y), f"EEVEE｜{label}", font=f_row, fill=(255, 205, 180))
        d.text((pad * 2 + cell_w, y), f"Cycles｜{label}", font=f_row, fill=(160, 225, 255))
        canvas.paste(im_ee, (pad, y + 32))
        canvas.paste(im_cy, (pad * 2 + cell_w, y + 32))
        d.rectangle([pad, y + 32, pad + cell_w, y + 32 + cell_h], outline=(100, 115, 140), width=1)
        d.rectangle([pad * 2 + cell_w, y + 32, pad * 2 + cell_w * 2, y + 32 + cell_h], outline=(90, 175, 220), width=1)
        y += cell_h + 38 + pad

    # Row 4: 2x native-pixel magnified crop of frame 1 quartz science cell center
    im_ee_1 = Image.open(os.path.join(AUD, "key_eevee_1080p_f001.png")).convert("RGB")
    im_cy_1 = Image.open(os.path.join(AUD, "key_cycles_1080p_f001.png")).convert("RGB")
    crop_box = (520, 260, 1360, 732)  # 840x472 native 1080p crop (displayed 1:1 next to 2x scaled views = ~2.3x zoom vs rows above!)
    cr_ee = im_ee_1.crop(crop_box)
    cr_cy = im_cy_1.crop(crop_box)
    d.text((pad, y), "EEVEE｜第 1 帧 1080p 科学池局部 1:1 放大裁切（约 2.3×）", font=f_row, fill=(255, 205, 180))
    d.text((pad * 2 + cell_w, y), "Cycles｜第 1 帧 1080p 科学池局部 1:1 放大裁切（约 2.3×）", font=f_row, fill=(160, 225, 255))
    canvas.paste(cr_ee, (pad, y + 32))
    canvas.paste(cr_cy, (pad * 2 + cell_w, y + 32))
    d.rectangle([pad, y + 32, pad + cell_w, y + 32 + cell_h], outline=(220, 140, 100), width=2)
    d.rectangle([pad * 2 + cell_w, y + 32, pad * 2 + cell_w * 2, y + 32 + cell_h], outline=(90, 205, 255), width=2)

    d.text(
        (pad, total_h - 34),
        "注：光路红线为 852 nm 光镊 / 780 nm 读出光轴示意（非真实拍摄光束）；装置基于阶段 IV-G 终审定稿（基于 R9）三维模型 S126-R_E.blend 副本。",
        font=get_font(17),
        fill=(145, 165, 190),
    )

    out_png = os.path.join(AUD, "macro_compare_keyframes.png")
    canvas.save(out_png)
    print("Saved:", out_png)


def main():
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        log = json.load(f)

    encode_sequence(os.path.join(AUD, "frames_eevee", "f_%04d.png"), 1, os.path.join(AUD, "macro_eevee_5s.mp4"))
    encode_sequence(os.path.join(AUD, "frames_cycles", "f_%04d.png"), 1, os.path.join(AUD, "macro_cycles_5s.mp4"))
    encode_sequence(os.path.join(AUD, "frames_micro", "f_%04d.png"), 105, os.path.join(AUD, "micro_styleA_preview_3s.mp4"))
    make_compare_video(log)
    make_keyframes_sheet(log)
    print("DONE compose_audition_media.py")


if __name__ == "__main__":
    main()
