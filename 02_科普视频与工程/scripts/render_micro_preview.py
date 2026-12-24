"""Render 3-second (72f @ 24fps, 1920x1080) Style A micro preview from B5_X_styleA.blend.
Uses camera '02 two blocks' over frames 105-176 (showing parallel X ancilla AOD shuttling,
420 nm Rydberg CZ arcs lighting up across both logical blocks, and continuing shuttle).
Supports frame skipping for resumability and records timing to bench_timings.json.
"""
import json
import os
import statistics
import time
import bpy

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
AUD_DIR = os.path.join(V, "试镜")
SEQ_DIR = os.path.join(AUD_DIR, "frames_micro")
LOG_PATH = os.path.join(AUD_DIR, "bench_timings.json")
os.makedirs(SEQ_DIR, exist_ok=True)


def main():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.eevee.taa_render_samples = 32
    scene.camera = bpy.data.objects["02 two blocks"]

    log = {}
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            log = json.load(f)

    entry = log.setdefault("micro_styleA", {
        "meta": "B5_X_styleA EEVEE 1080p 32 TAA (cam: 02 two blocks, frames 105-176)",
        "seq_res": [1920, 1080],
        "samples": 32,
        "frames": [105, 176],
        "seq_frames_sec": {},
    })

    for fr in range(105, 177):
        out_path = os.path.join(SEQ_DIR, f"f_{fr:04d}.png")
        if os.path.exists(out_path) and os.path.getsize(out_path) > 5000:
            continue
        scene.frame_set(fr)
        scene.render.filepath = out_path
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        entry["seq_frames_sec"][str(fr)] = round(dt, 3)
        if fr in (105, 120, 141, 160, 176):
            print(f"[MICRO] frame {fr}/176: {dt:.2f}s", flush=True)

    vals = [entry["seq_frames_sec"][str(i)] for i in range(105, 177) if str(i) in entry["seq_frames_sec"]]
    if vals:
        steady = vals[1:] if len(vals) > 1 else vals
        entry["seq_summary"] = {
            "count": len(vals),
            "total_sec": round(sum(vals), 2),
            "mean_sec": round(statistics.mean(vals), 3),
            "steady_mean_sec": round(statistics.mean(steady), 3),
            "median_sec": round(statistics.median(vals), 3),
        }

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=2, ensure_ascii=False)
    print(f"[MICRO] DONE summary={entry.get('seq_summary')}")


if __name__ == "__main__":
    main()
