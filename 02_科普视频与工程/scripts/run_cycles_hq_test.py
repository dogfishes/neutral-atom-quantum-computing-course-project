"""Cycles HQ anti-boiling 2-second test runner (read-only on S126-R_E_lookdev.blend).
Overrides render settings IN MEMORY ONLY (never calls save_mainfile).
Renders frames 1..48 at 1280x720, 24 samples, adaptive 0.02, OIDN, fixed seed, f/9.0 DoF.
"""
import json
import os
import statistics
import time
import bpy

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
AUD_DIR = os.path.join(V, "试镜")
OUT_DIR = os.path.join(AUD_DIR, "frames_cycles_hq")
LOG_PATH = os.path.join(AUD_DIR, "hq_test_timings.json")

START_FRAME = 1
END_FRAME = 48


def load_log():
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_log(data):
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = bpy.context.scene

    # In-memory overrides only (never save_mainfile)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.cycles.samples = 24
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_animated_seed = False

    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 4

    cam = scene.camera
    if cam is None or cam.data is None:
        raise RuntimeError("No active scene camera found.")
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 9.0

    # Capture effective settings metadata
    settings = {
        "blend_source": bpy.data.filepath,
        "blender_version": bpy.app.version_string,
        "engine": scene.render.engine,
        "device": scene.cycles.device,
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "resolution_percentage": scene.render.resolution_percentage,
        "samples": scene.cycles.samples,
        "use_adaptive_sampling": bool(scene.cycles.use_adaptive_sampling),
        "adaptive_threshold": float(scene.cycles.adaptive_threshold),
        "use_denoising": bool(scene.cycles.use_denoising),
        "denoiser": str(scene.cycles.denoiser),
        "denoising_input_passes": str(getattr(scene.cycles, "denoising_input_passes", "N/A")),
        "use_animated_seed": bool(scene.cycles.use_animated_seed),
        "seed": int(getattr(scene.cycles, "seed", 0)),
        "max_bounces": int(scene.cycles.max_bounces),
        "diffuse_bounces": int(scene.cycles.diffuse_bounces),
        "glossy_bounces": int(scene.cycles.glossy_bounces),
        "transmission_bounces": int(scene.cycles.transmission_bounces),
        "transparent_max_bounces": int(scene.cycles.transparent_max_bounces),
        "dof_use_dof": bool(cam.data.dof.use_dof),
        "dof_aperture_fstop": float(cam.data.dof.aperture_fstop),
        "dof_focus_distance": float(cam.data.dof.focus_distance),
        "camera_name": cam.name,
        "frame_range": [START_FRAME, END_FRAME],
        "fps": scene.render.fps,
    }

    log = load_log()
    log["settings"] = settings
    frames_sec = log.setdefault("frames_sec", {})
    save_log(log)

    print(
        f"[CYCLES-HQ] Start frames {START_FRAME}..{END_FRAME} | "
        f"{settings['resolution'][0]}x{settings['resolution'][1]} | "
        f"samples={settings['samples']} adaptive={settings['adaptive_threshold']} | "
        f"OIDN={settings['use_denoising']} animated_seed={settings['use_animated_seed']} | "
        f"f/{settings['dof_aperture_fstop']}",
        flush=True,
    )

    t_wall0 = time.perf_counter()
    rendered_now = 0
    skipped = 0

    for fr in range(START_FRAME, END_FRAME + 1):
        out_path = os.path.join(OUT_DIR, f"f_{fr:04d}.png")
        if os.path.exists(out_path) and os.path.getsize(out_path) > 10000:
            skipped += 1
            print(f"[CYCLES-HQ] frame {fr:02d}/{END_FRAME}: SKIP (exists)", flush=True)
            continue

        scene.frame_set(fr)
        scene.render.filepath = out_path
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        frames_sec[str(fr)] = round(dt, 3)
        rendered_now += 1
        print(f"[CYCLES-HQ] frame {fr:02d}/{END_FRAME}: {dt:.2f}s", flush=True)
        if fr == START_FRAME or fr % 4 == 0 or fr == END_FRAME:
            save_log(log)

    vals = [frames_sec[str(i)] for i in range(START_FRAME, END_FRAME + 1) if str(i) in frames_sec]
    if vals:
        steady = vals[1:] if len(vals) > 1 else vals
        summary = {
            "count": len(vals),
            "total_sec": round(sum(vals), 2),
            "mean_sec": round(statistics.mean(vals), 3),
            "steady_mean_sec": round(statistics.mean(steady), 3),
            "median_sec": round(statistics.median(vals), 3),
            "min_sec": round(min(vals), 3),
            "max_sec": round(max(vals), 3),
        }
        log["summary"] = summary
    else:
        summary = {}

    log["run_meta"] = {
        "rendered_now": rendered_now,
        "skipped": skipped,
        "wall_sec_this_run": round(time.perf_counter() - t_wall0, 2),
        "concurrent_note": "Stage 3 work ran concurrently in parent session during this test.",
    }
    save_log(log)
    print(f"[CYCLES-HQ] DONE summary={summary}", flush=True)


if __name__ == "__main__":
    main()
