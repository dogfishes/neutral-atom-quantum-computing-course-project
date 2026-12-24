"""Smoke-test keyframe renderer with clean isolated timing measurements."""
import json
import os
import time
import bpy

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
OUT_DIR = os.path.join(V, "试镜")
os.makedirs(OUT_DIR, exist_ok=True)
timings = {}


def render_one(tag, frame, out_name, engine=None, res=None, samples=None, cam_name=None):
    scene = bpy.context.scene
    if engine:
        scene.render.engine = engine
    if res:
        scene.render.resolution_x, scene.render.resolution_y = res
    if cam_name and cam_name in bpy.data.objects:
        scene.camera = bpy.data.objects[cam_name]
    if samples is not None:
        if scene.render.engine == "CYCLES":
            scene.cycles.samples = samples
        else:
            scene.eevee.taa_render_samples = samples
    scene.frame_set(frame)
    out_path = os.path.join(OUT_DIR, out_name)
    scene.render.filepath = out_path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t0
    timings[tag] = {
        "file": out_name,
        "engine": scene.render.engine,
        "res": [scene.render.resolution_x, scene.render.resolution_y],
        "samples": samples if samples is not None else (scene.cycles.samples if scene.render.engine == "CYCLES" else scene.eevee.taa_render_samples),
        "frame": frame,
        "seconds": round(dt, 3),
    }
    print(f"[SMOKE] {tag}: {dt:.3f}s -> {out_name}")


def main():
    # --- MACRO S126-R_E ---
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V, "blend", "S126-R_E_lookdev.blend"))
    render_one("macro_eevee_f001_1080p", 1, "smoke_macro_eevee_f001.png", engine="BLENDER_EEVEE", res=(1920, 1080), samples=64)
    render_one("macro_eevee_f120_1080p", 120, "smoke_macro_eevee_f120.png", engine="BLENDER_EEVEE", res=(1920, 1080), samples=64)
    render_one("macro_cycles_f001_1080p_24s", 1, "smoke_macro_cycles_f001_24s.png", engine="CYCLES", res=(1920, 1080), samples=24)
    render_one("macro_cycles_f001_1080p_16s", 1, "smoke_macro_cycles_f001_16s.png", engine="CYCLES", res=(1920, 1080), samples=16)
    render_one("macro_cycles_f120_1080p_24s", 120, "smoke_macro_cycles_f120_24s.png", engine="CYCLES", res=(1920, 1080), samples=24)
    if timings["macro_cycles_f001_1080p_16s"]["seconds"] > 6.0:
        render_one("macro_cycles_f001_720p_16s", 1, "smoke_macro_cycles_f001_720p.png", engine="CYCLES", res=(1280, 720), samples=16)

    # --- MICRO B5_X_styleA ---
    bpy.ops.wm.open_mainfile(filepath=os.path.join(V, "blend", "B5_X_styleA.blend"))
    render_one("micro_eevee_f141_CZ", 141, "micro_styleA_f141_CZ.png", engine="BLENDER_EEVEE", res=(1920, 1080), samples=48, cam_name="03 first CZ")
    render_one("micro_eevee_f627_cross", 627, "micro_styleA_f627_cross.png", engine="BLENDER_EEVEE", res=(1920, 1080), samples=48, cam_name="02 two blocks")
    render_one("micro_cycles_f141_CZ_12s", 141, "smoke_micro_cycles_f141_12s.png", engine="CYCLES", res=(1920, 1080), samples=12, cam_name="03 first CZ")

    log_path = os.path.join(OUT_DIR, "smoke_timings.json")
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(timings, f, indent=2, ensure_ascii=False)
    print("DONE smoke_timings.json")


if __name__ == "__main__":
    main()
