"""Compose Cycles HQ 2s audition test video, side-by-side comparison vs old 540p/8s/f5.6,
frame-24 keyframe sheet, and objective temporal-flicker / edge-stability metrics.
Uses PIL (Microsoft YaHei) for Chinese text overlays (no ffmpeg drawtext).
"""
import json
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
AUD = os.path.join(V, "试镜")
OLD_DIR = os.path.join(AUD, "frames_cycles")
HQ_DIR = os.path.join(AUD, "frames_cycles_hq")
TIMINGS_HQ = os.path.join(AUD, "hq_test_timings.json")
TIMINGS_BENCH = os.path.join(AUD, "bench_timings.json")
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"

OUT_HQ_MP4 = os.path.join(AUD, "macro_cycles_2s_hq_test.mp4")
OUT_CMP_MP4 = os.path.join(AUD, "macro_cycles_2s_compare_old_vs_hq.mp4")
OUT_KEY_PNG = os.path.join(AUD, "hq_compare_keyframe.png")

N_FRAMES = 48
W, H = 1920, 1080
PANEL_W, PANEL_H = 948, 533
CROP_W, CROP_H = 948, 356
LEFT_X, RIGHT_X = 8, 964
PANEL_Y = 108
CROP_Y = 674
# Normalized crop covering quartz cell, laser beam refraction, upper rim & right flange bolts
# (0.54*1280)/(0.36*720) = 2.668 ~= 948/356 = 2.663 (~1.85x zoom relative to full panel above)
CROP_NORM = (0.26, 0.24, 0.80, 0.60)


def get_font(size):
    return ImageFont.truetype(FONT_PATH, size)


def norm_crop_box(img, norm=CROP_NORM):
    iw, ih = img.size
    return (int(round(norm[0] * iw)), int(round(norm[1] * ih)),
            int(round(norm[2] * iw)), int(round(norm[3] * ih)))


def compute_metrics():
    """Compute temporal flicker (frame-to-frame diff, Laplacian/edge diff) and sharpness metrics."""
    def analyze_seq(folder, upscale_to=(1280, 720)):
        prev_gray = None
        prev_edge = None
        prev_roi = None
        diffs_full = []
        diffs_edge = []
        diffs_roi = []
        lap_vars = []
        second_diffs = []
        g_hist = []

        for fr in range(1, N_FRAMES + 1):
            p = os.path.join(folder, f"f_{fr:04d}.png")
            im = Image.open(p).convert("L")
            if im.size != upscale_to:
                im = im.resize(upscale_to, Image.Resampling.LANCZOS)
            arr = np.asarray(im, dtype=np.float32)

            # Spatial sharpness (discrete Laplacian variance)
            lap = (
                -4.0 * arr[1:-1, 1:-1]
                + arr[:-2, 1:-1] + arr[2:, 1:-1]
                + arr[1:-1, :-2] + arr[1:-1, 2:]
            )
            lap_vars.append(float(np.var(lap)))

            # High-frequency / edge image (Sobel magnitude approx)
            gx = np.abs(arr[:, 2:] - arr[:, :-2])
            gy = np.abs(arr[2:, :] - arr[:-2, :])
            edge = gx[1:-1, :] + gy[:, 1:-1]

            x0, y0, x1, y1 = norm_crop_box(im)
            roi = arr[y0:y1, x0:x1]

            if prev_gray is not None:
                diffs_full.append(float(np.mean(np.abs(arr - prev_gray))))
                diffs_edge.append(float(np.mean(np.abs(edge - prev_edge))))
                diffs_roi.append(float(np.mean(np.abs(roi - prev_roi))))

            # Second temporal difference (measures jitter/boiling beyond smooth camera motion!)
            g_hist.append(arr)
            if len(g_hist) >= 3:
                d2 = np.abs(g_hist[-1] - 2.0 * g_hist[-2] + g_hist[-3])
                second_diffs.append(float(np.mean(d2)))
                g_hist.pop(0)

            prev_gray = arr
            prev_edge = edge
            prev_roi = roi

        # Compute ROI second-order high-freq diff (most sensitive to boiling on static-like edges)
        return {
            "mean_frame_diff": round(float(np.mean(diffs_full)), 4),
            "mean_edge_diff": round(float(np.mean(diffs_edge)), 4),
            "mean_roi_diff": round(float(np.mean(diffs_roi)), 4),
            "mean_2nd_temporal_diff": round(float(np.mean(second_diffs)), 4),
            "mean_laplacian_var": round(float(np.mean(lap_vars)), 2),
        }

    old_m = analyze_seq(OLD_DIR)
    hq_m = analyze_seq(HQ_DIR)

    # Also compute pixel-wise temporal boiling on a quasi-stationary background region?
    # Note: camera moves continuously over frames 1..48, so 2nd temporal difference |I(t+1)-2I(t)+I(t-1)|
    # cancels linear motion intensity shift while catching frame-to-frame denoising flicker.
    # Also compute high-frequency Laplacian 2nd temporal diff inside ROI.
    def roi_hf_boiling(folder, upscale_to=(1280, 720)):
        hist = []
        vals = []
        for fr in range(1, N_FRAMES + 1):
            im = Image.open(os.path.join(folder, f"f_{fr:04d}.png")).convert("L")
            if im.size != upscale_to:
                im = im.resize(upscale_to, Image.Resampling.LANCZOS)
            arr = np.asarray(im, dtype=np.float32)
            x0, y0, x1, y1 = norm_crop_box(im)
            roi = arr[y0:y1, x0:x1]
            # High-pass = roi - gaussian/box blur approx (5x5 via PIL)
            blur = np.asarray(
                im.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(radius=1.5)),
                dtype=np.float32,
            )
            hp = roi - blur
            hist.append(hp)
            if len(hist) >= 3:
                d2 = np.abs(hist[-1] - 2.0 * hist[-2] + hist[-3])
                vals.append(float(np.mean(d2)))
                hist.pop(0)
        return round(float(np.mean(vals)), 4)

    old_m["roi_hf_2nd_diff"] = roi_hf_boiling(OLD_DIR)
    hq_m["roi_hf_2nd_diff"] = roi_hf_boiling(HQ_DIR)
    return {"old": old_m, "hq": hq_m}


def draw_chrome(canvas, d, frame_idx, hq_log, bench_log, metrics):
    # Top banner
    d.rectangle([0, 0, W, 68], fill=(6, 11, 22))
    d.line([(0, 68), (W, 68)], fill=(65, 115, 175), width=2)
    d.text(
        (24, 15),
        "S126-R Cycles 抗沸腾测试（2 秒 / 48 帧）：旧版 540p·8采样·f/5.6  vs  新版 720p·24采样·f/9·固定种子",
        font=get_font(25),
        fill=(238, 245, 255),
    )
    d.text((1705, 20), f"帧 {frame_idx:02d}/{N_FRAMES}", font=get_font(21), fill=(180, 212, 245))

    # Column badges above full panels
    d.rounded_rectangle([LEFT_X, 74, LEFT_X + 360, 104], radius=6, fill=(28, 20, 20), outline=(235, 145, 115), width=1)
    d.text((LEFT_X + 14, 77), "旧版 540p·8采样·f/5.6", font=get_font(19), fill=(255, 215, 195))

    d.rounded_rectangle([RIGHT_X, 74, RIGHT_X + 440, 104], radius=6, fill=(14, 28, 42), outline=(90, 200, 255), width=1)
    d.text((RIGHT_X + 14, 77), "新版 720p·24采样·f/9·固定种子", font=get_font(19), fill=(195, 238, 255))

    # Crop strip labels
    d.rectangle([0, 646, W, 672], fill=(9, 15, 28))
    d.text((LEFT_X + 6, 648), "局部放大 1.85×（石英池 / 激光折射 / 右法兰边缘）｜旧版 540p 放大", font=get_font(17), fill=(235, 195, 175))
    d.text((RIGHT_X + 6, 648), "局部放大 1.85×（石英池 / 激光折射 / 右法兰边缘）｜新版 720p 放大", font=get_font(17), fill=(170, 228, 255))

    # Vertical split line
    d.line([(W // 2, 68), (W // 2, 1034)], fill=(190, 215, 240), width=2)

    # Bottom metrics bar
    d.rectangle([0, 1034, W, H], fill=(6, 11, 22))
    d.line([(0, 1034), (W, 1034)], fill=(65, 115, 175), width=2)

    old_s = bench_log.get("cycles", {}).get("seq_summary", {})
    hq_s = hq_log.get("summary", {})
    om = metrics["old"]
    hm = metrics["hq"]

    left_txt = (
        f"旧版：960×540 / 8s / 自适应0.05 / 随机种子 / f/5.6 ｜ 稳态 {old_s.get('steady_mean_sec', '?')} s/帧 ｜ "
        f"清晰度(LapVar) {om['mean_laplacian_var']} ｜ ROI高频二阶闪烁 {om['roi_hf_2nd_diff']}"
    )
    right_txt = (
        f"新版：1280×720 / 24s / 自适应0.02 / 固定种子 / f/9.0 ｜ 稳态 {hq_s.get('steady_mean_sec', '?')} s/帧 ｜ "
        f"清晰度(LapVar) {hm['mean_laplacian_var']} ｜ ROI高频二阶闪烁 {hm['roi_hf_2nd_diff']}"
    )
    d.text((16, 1044), left_txt, font=get_font(15), fill=(225, 205, 195))
    d.text((W // 2 + 12, 1044), right_txt, font=get_font(15), fill=(185, 232, 252))


def render_composite_frame(fr, hq_log, bench_log, metrics):
    im_old = Image.open(os.path.join(OLD_DIR, f"f_{fr:04d}.png")).convert("RGB")
    im_hq = Image.open(os.path.join(HQ_DIR, f"f_{fr:04d}.png")).convert("RGB")

    canvas = Image.new("RGB", (W, H), (7, 12, 23))
    d = ImageDraw.Draw(canvas)

    # Full 16:9 panels
    p_old = im_old.resize((PANEL_W, PANEL_H), Image.Resampling.LANCZOS)
    p_hq = im_hq.resize((PANEL_W, PANEL_H), Image.Resampling.LANCZOS)
    canvas.paste(p_old, (LEFT_X, PANEL_Y))
    canvas.paste(p_hq, (RIGHT_X, PANEL_Y))

    # Draw subtle dashed/solid yellow box showing zoomed ROI on full panels
    for ox in (LEFT_X, RIGHT_X):
        rx0 = ox + int(round(CROP_NORM[0] * PANEL_W))
        ry0 = PANEL_Y + int(round(CROP_NORM[1] * PANEL_H))
        rx1 = ox + int(round(CROP_NORM[2] * PANEL_W))
        ry1 = PANEL_Y + int(round(CROP_NORM[3] * PANEL_H))
        d.rectangle([rx0, ry0, rx1, ry1], outline=(255, 220, 90), width=1)

    # Zoomed crops
    c_old = im_old.crop(norm_crop_box(im_old)).resize((CROP_W, CROP_H), Image.Resampling.LANCZOS)
    c_hq = im_hq.crop(norm_crop_box(im_hq)).resize((CROP_W, CROP_H), Image.Resampling.LANCZOS)
    canvas.paste(c_old, (LEFT_X, CROP_Y))
    canvas.paste(c_hq, (RIGHT_X, CROP_Y))

    # Borders
    d.rectangle([LEFT_X, PANEL_Y, LEFT_X + PANEL_W, PANEL_Y + PANEL_H], outline=(180, 120, 100), width=1)
    d.rectangle([RIGHT_X, PANEL_Y, RIGHT_X + PANEL_W, PANEL_Y + PANEL_H], outline=(85, 190, 240), width=1)
    d.rectangle([LEFT_X, CROP_Y, LEFT_X + CROP_W, CROP_Y + CROP_H], outline=(215, 145, 100), width=2)
    d.rectangle([RIGHT_X, CROP_Y, RIGHT_X + CROP_W, CROP_Y + CROP_H], outline=(90, 205, 255), width=2)

    draw_chrome(canvas, d, fr, hq_log, bench_log, metrics)
    return canvas


def encode_hq_mp4():
    cmd = [
        "ffmpeg", "-y",
        "-framerate", "24",
        "-start_number", "1",
        "-i", os.path.join(HQ_DIR, "f_%04d.png"),
        "-frames:v", str(N_FRAMES),
        "-vf", "scale=1920:1080:flags=lanczos,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-movflags", "+faststart",
        OUT_HQ_MP4,
    ]
    print("RUN:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def encode_compare_mp4(hq_log, bench_log, metrics):
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}",
        "-r", "24",
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        OUT_CMP_MP4,
    ]
    print("RUN:", " ".join(cmd), flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fr in range(1, N_FRAMES + 1):
            canvas = render_composite_frame(fr, hq_log, bench_log, metrics)
            if fr == 24:
                canvas.save(OUT_KEY_PNG)
                print("Saved keyframe:", OUT_KEY_PNG, flush=True)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg exited with {rc}")
    except Exception:
        proc.kill()
        raise


def main():
    # Verify all frames exist
    for fr in range(1, N_FRAMES + 1):
        p_hq = os.path.join(HQ_DIR, f"f_{fr:04d}.png")
        p_old = os.path.join(OLD_DIR, f"f_{fr:04d}.png")
        if not os.path.exists(p_hq):
            raise FileNotFoundError(f"Missing HQ frame: {p_hq}")
        if not os.path.exists(p_old):
            raise FileNotFoundError(f"Missing old frame: {p_old}")

    with open(TIMINGS_HQ, "r", encoding="utf-8") as f:
        hq_log = json.load(f)
    with open(TIMINGS_BENCH, "r", encoding="utf-8") as f:
        bench_log = json.load(f)

    print("Computing temporal-flicker & sharpness metrics...", flush=True)
    metrics = compute_metrics()
    print("METRICS:", json.dumps(metrics, indent=2), flush=True)

    # Save metrics into hq_test_timings.json (allowed file)
    hq_log["temporal_metrics_1_48"] = metrics
    with open(TIMINGS_HQ, "w", encoding="utf-8") as f:
        json.dump(hq_log, f, indent=2, ensure_ascii=False)

    encode_hq_mp4()
    encode_compare_mp4(hq_log, bench_log, metrics)
    print("DONE compose_hq_test.py", flush=True)


if __name__ == "__main__":
    main()
