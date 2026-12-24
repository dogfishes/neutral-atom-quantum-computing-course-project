"""Step 2A: Render Cycles HQ remaining pull-out frames (49..120) and native 1080p hero stills.
Operates ONLY on working copies in V\\blend\\ (never modifies originals!).
Also builds V\\blend\\T74_cinema.blend for the microwave horn close-up.
"""
import os
import shutil
import time
import bpy
from mathutils import Vector

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
F_MOD = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告\ⅣF\电子附件\三维模型"
MACRO_LOOKDEV = os.path.join(V_DIR, "blend", "S126-R_E_lookdev.blend")
T74_SRC = os.path.join(F_MOD, "T74.blend")
T74_DST = os.path.join(V_DIR, "blend", "T74_cinema.blend")

PULLOUT_DIR = os.path.join(V_DIR, "renders_raw", "macro_pullout")
STILLS_DIR = os.path.join(V_DIR, "renders_raw", "macro_stills")
os.makedirs(PULLOUT_DIR, exist_ok=True)
os.makedirs(STILLS_DIR, exist_ok=True)

MODE = os.environ.get("MACRO_MODE", "all")


def apply_cycles_settings(scene, w, h, samples, adaptive, use_dof=False, fstop=9.0):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adaptive
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_animated_seed = False
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 4
    if scene.camera and scene.camera.data:
        scene.camera.data.dof.use_dof = use_dof
        if use_dof:
            scene.camera.data.dof.aperture_fstop = fstop


def copy_existing_pullout():
    src_dir = os.path.join(V_DIR, "试镜", "frames_cycles_hq")
    copied = 0
    for fr in range(1, 49):
        src = os.path.join(src_dir, f"f_{fr:04d}.png")
        dst = os.path.join(PULLOUT_DIR, f"f_{fr:04d}.png")
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            copied += 1
    print(f"[MACRO] Copied {copied} verified HQ pull-out frames (1..48).", flush=True)


def render_pullout_remaining():
    copy_existing_pullout()
    bpy.ops.wm.open_mainfile(filepath=MACRO_LOOKDEV)
    sc = bpy.context.scene
    cam = bpy.data.objects.get("Audition_Macro_Cam")
    if cam:
        sc.camera = cam
    apply_cycles_settings(sc, 1280, 720, samples=24, adaptive=0.02, use_dof=True, fstop=9.0)

    t0_all = time.perf_counter()
    for fr in range(49, 121):
        out = os.path.join(PULLOUT_DIR, f"f_{fr:04d}.png")
        if os.path.exists(out) and os.path.getsize(out) > 10000:
            continue
        sc.frame_set(fr)
        sc.render.filepath = out
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(f"[PULLOUT] f={fr:03d}/120 ({time.perf_counter()-t0:.2f}s)", flush=True)
    print(f"[PULLOUT] DONE in {time.perf_counter()-t0_all:.1f}s", flush=True)


def render_macro_stills():
    bpy.ops.wm.open_mainfile(filepath=MACRO_LOOKDEV)
    sc = bpy.context.scene
    beams_col = bpy.data.collections.get("12 光轴示意")

    shots = [
        ("overview", False, "overview.png", 32),
        ("overview", True, "overview_beams_on.png", 28),
        ("core", False, "core.png", 32),
        ("core", True, "core_beams_on.png", 32),
        ("vacuum", False, "vacuum.png", 28),
        ("manifold", False, "manifold.png", 28),
        ("array", False, "array.png", 28),
        ("read", False, "read.png", 28),
        ("source", False, "source.png", 28),
        ("rf", False, "rf.png", 28),
    ]

    for cam_name, beams_on, fname, smp in shots:
        out = os.path.join(STILLS_DIR, fname)
        if os.path.exists(out) and os.path.getsize(out) > 15000:
            print(f"[STILL] SKIP {fname}", flush=True)
            continue
        cam = bpy.data.objects.get(cam_name)
        if not cam:
            print(f"[STILL] WARN missing cam {cam_name}", flush=True)
            continue
        sc.camera = cam
        if beams_col:
            beams_col.hide_render = not beams_on
            for o in beams_col.objects:
                o.hide_render = not beams_on
        apply_cycles_settings(sc, 1920, 1080, samples=smp, adaptive=0.018, use_dof=False)
        sc.frame_set(1)
        sc.render.filepath = out
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(f"[STILL] {fname} ({time.perf_counter()-t0:.1f}s)", flush=True)

    # Extra glass-cell tight close-up (quartz cell + objective aperture + beams)
    gc_out = os.path.join(STILLS_DIR, "glass_cell_macro.png")
    if not (os.path.exists(gc_out) and os.path.getsize(gc_out) > 15000):
        tgt = bpy.data.objects.get("Audition_Target") or bpy.data.objects.new("GC_Target", None)
        if tgt.name == "GC_Target":
            sc.collection.objects.link(tgt)
        tgt.location = (0.0, 0.0, 0.0)
        gc_data = bpy.data.cameras.new("GlassCell_Cam")
        gc_data.lens = 45.0
        gc_data.clip_start = 0.002
        gc_data.clip_end = 20.0
        gc_cam = bpy.data.objects.new("GlassCell_Cam", gc_data)
        sc.collection.objects.link(gc_cam)
        gc_cam.location = Vector((0.052, -0.058, 0.016))
        tr = gc_cam.constraints.new(type="TRACK_TO")
        tr.target = tgt
        tr.track_axis = "TRACK_NEGATIVE_Z"
        tr.up_axis = "UP_Y"
        sc.camera = gc_cam
        if beams_col:
            beams_col.hide_render = False
            for o in beams_col.objects:
                o.hide_render = False
        apply_cycles_settings(sc, 1920, 1080, samples=32, adaptive=0.018, use_dof=False)
        sc.render.filepath = gc_out
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(f"[STILL] glass_cell_macro.png ({time.perf_counter()-t0:.1f}s)", flush=True)


def render_t74_horn():
    out = os.path.join(STILLS_DIR, "t74_microwave_horn.png")
    if os.path.exists(out) and os.path.getsize(out) > 15000:
        print("[STILL] SKIP t74_microwave_horn.png", flush=True)
        return
    bpy.ops.wm.open_mainfile(filepath=T74_SRC)
    bpy.ops.wm.save_as_mainfile(filepath=T74_DST)
    sc = bpy.context.scene
    # Dark cinema studio world matching S126-R_E_lookdev.blend
    world = sc.world or bpy.data.worlds.new("T74_World")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    wn_out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.14, 0.18, 0.25, 1.0)
    mix.inputs["B"].default_value = (0.005, 0.009, 0.018, 1.0)
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], wn_out.inputs["Surface"])

    # Gentle key boost for clean metallic speculars
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            obj.data.energy *= 1.6

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.05

    apply_cycles_settings(sc, 1920, 1080, samples=32, adaptive=0.018, use_dof=False)
    bpy.ops.wm.save_as_mainfile(filepath=T74_DST)
    sc.frame_set(1)
    sc.render.filepath = out
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"[STILL] t74_microwave_horn.png ({time.perf_counter()-t0:.1f}s)", flush=True)


if __name__ == "__main__":
    if MODE in ("stills", "all"):
        render_macro_stills()
        render_t74_horn()
    if MODE in ("pullout", "all"):
        render_pullout_remaining()
    print("[MACRO] COMPLETE mode=", MODE, flush=True)
