"""Resumable audition benchmark runner for S126-R_E_lookdev.blend.
Usage:
  blender -b --gpu-backend opengl S126-R_E_lookdev.blend --python run_audition_bench.py -- eevee
  blender -b S126-R_E_lookdev.blend --python run_audition_bench.py -- cycles
Skips already-rendered PNG frames for full resume capability and records per-frame timings.
"""
import json
import os
import statistics
import sys
import time
import bpy

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
AUD_DIR = os.path.join(V, "试镜")
LOG_PATH = os.path.join(AUD_DIR, "bench_timings.json")


def load_log():
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_log(data):
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def apply_eevee_glass_workaround():
    q = bpy.data.materials.get("Quartz")
    if not q:
        return
    if hasattr(q, "surface_render_method"):
        q.surface_render_method = "BLENDED"
    nt = q.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.86, 0.95, 0.99, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfPrincipled")
    gl.inputs["Base Color"].default_value = (0.75, 0.94, 1.0, 1.0)
    gl.inputs["Roughness"].default_value = 0.04
    if "Coat Weight" in gl.inputs:
        gl.inputs["Coat Weight"].default_value = 0.5
    nt.links.new(lw.outputs["Fresnel"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def run_mode(mode):
    scene = bpy.context.scene
    log = load_log()

    if mode == "eevee":
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = False
        apply_eevee_glass_workaround()
        seq_dir = os.path.join(AUD_DIR, "frames_eevee")
        seq_res = (1280, 720)
        key_prefix = "key_eevee_1080p"
        samples = 32
        meta_label = "BLENDER_EEVEE OpenGL (use_shadows=False, use_raytracing=False, BLENDED Fresnel Quartz)"
    elif mode == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 8
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.05
        scene.cycles.use_denoising = True
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass
        scene.cycles.max_bounces = 4
        scene.cycles.diffuse_bounces = 1
        scene.cycles.glossy_bounces = 2
        scene.cycles.transmission_bounces = 4
        scene.cycles.transparent_max_bounces = 4
        seq_dir = os.path.join(AUD_DIR, "frames_cycles")
        seq_res = (960, 540)
        key_prefix = "key_cycles_1080p"
        samples = 8
        meta_label = "CYCLES CPU (OIDN, adaptive 0.05, bounces 4/1/2/4/4, true Quartz refraction)"
    else:
        raise ValueError(f"Unknown mode: {mode}")

    os.makedirs(seq_dir, exist_ok=True)
    entry = log.setdefault(mode, {
        "meta": meta_label,
        "seq_res": list(seq_res),
        "samples": samples,
        "seq_frames_sec": {},
        "key_1080p_sec": {},
    })

    # 1) Render 120-frame motion sequence
    scene.render.resolution_x, scene.render.resolution_y = seq_res
    for fr in range(1, 121):
        out_path = os.path.join(seq_dir, f"f_{fr:04d}.png")
        if os.path.exists(out_path) and os.path.getsize(out_path) > 10000:
            continue
        scene.frame_set(fr)
        scene.render.filepath = out_path
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        entry["seq_frames_sec"][str(fr)] = round(dt, 3)
        if fr % 10 == 0 or fr == 1 or fr == 120:
            print(f"[{mode.upper()}] frame {fr}/120: {dt:.2f}s", flush=True)
            save_log(log)

    vals = [entry["seq_frames_sec"][str(i)] for i in range(1, 121) if str(i) in entry["seq_frames_sec"]]
    if vals:
        steady = vals[1:] if len(vals) > 1 else vals
        entry["seq_summary"] = {
            "count": len(vals),
            "total_sec": round(sum(vals), 2),
            "mean_sec": round(statistics.mean(vals), 3),
            "steady_mean_sec": round(statistics.mean(steady), 3),
            "median_sec": round(statistics.median(vals), 3),
            "min_sec": round(min(vals), 3),
            "max_sec": round(max(vals), 3),
        }

    # 2) Render 1920x1080 keyframes f1 / f60 / f120
    scene.render.resolution_x, scene.render.resolution_y = (1920, 1080)
    for fr in (1, 60, 120):
        out_path = os.path.join(AUD_DIR, f"{key_prefix}_f{fr:03d}.png")
        if os.path.exists(out_path) and os.path.getsize(out_path) > 10000:
            continue
        scene.frame_set(fr)
        scene.render.filepath = out_path
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        entry["key_1080p_sec"][str(fr)] = round(dt, 3)
        print(f"[{mode.upper()}] 1080p key f{fr:03d}: {dt:.2f}s", flush=True)
        save_log(log)

    kvals = list(entry["key_1080p_sec"].values())
    if kvals:
        entry["key_1080p_mean_sec"] = round(statistics.mean(kvals), 3)
    save_log(log)
    print(f"[{mode.upper()}] DONE summary={entry.get('seq_summary')} key1080_mean={entry.get('key_1080p_mean_sec')}")


if __name__ == "__main__":
    argv = sys.argv
    mode = argv[argv.index("--") + 1] if "--" in argv else "eevee"
    run_mode(mode)
