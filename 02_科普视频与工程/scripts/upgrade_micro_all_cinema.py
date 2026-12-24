"""
Upgrade load.blend, X_pass.blend, and Z_loss.blend to cinema PSF dark-field style
(identical approved shader & dual Fog Glow compositor as B5_X_cinema.blend).
Saves working copies ONLY in V\\blend\\ and renders clean text-free 1080p24 PNG sequences.

Modes via MICRO_MODE env var:
  - 'prep'   : upgrade & save working copies only
  - 'load'   : render micro_load (240 frames covering load.blend 1..742)
  - 'b5'     : render micro_b5_init (1..81), micro_b5_ancilla (82..320), micro_b5_cz_closeup (128..162), micro_b5_cross (578..1243 sampled)
  - 'xz'     : render micro_xpass (120 frames) & micro_zloss (120 frames)
  - 'all'    : everything
"""
import os
import time
import bpy
from mathutils import Vector

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
F_MOD = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告\ⅣF\电子附件\三维模型"
RAW_DIR = os.path.join(V_DIR, "renders_raw")
os.makedirs(RAW_DIR, exist_ok=True)

MODE = os.environ.get("MICRO_MODE", "all")


def build_psf_material(mat_name, core_rgba, edge_rgba, strength=5.0, power=2.2, edge_mix=0.45):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    clamp = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(inv.outputs["Value"], clamp.inputs["Value"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = power
    nt.links.new(clamp.outputs["Result"], pw.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = edge_rgba
    cr.color_ramp.elements[1].position = min(0.95, max(0.35, edge_mix + 0.35))
    cr.color_ramp.elements[1].color = core_rgba
    nt.links.new(pw.outputs["Value"], cr.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    nt.links.new(cr.outputs["Color"], em.inputs["Color"])
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def build_flat_soft_material(mat_name, rgba, strength=0.55, alpha=0.55):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba
    em.inputs["Strength"].default_value = strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = alpha
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def build_slm_radial_material(mat_name, core_rgba, strength=2.2):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    length = nt.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    nt.links.new(comb.outputs["Vector"], length.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.20
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    nt.links.new(length.outputs["Value"], mr.inputs["Value"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.9
    nt.links.new(mr.outputs["Result"], pw.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = core_rgba
    em.inputs["Strength"].default_value = strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def apply_cinema_look(sc):
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.fps = 24
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    if sc.world and sc.world.node_tree:
        for n in sc.world.node_tree.nodes:
            if n.type == "BACKGROUND":
                n.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                n.inputs["Strength"].default_value = 0.0
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True

    build_slm_radial_material("SLM", core_rgba=(0.82, 0.065, 0.032, 1.0), strength=2.2)
    build_flat_soft_material("well", rgba=(0.06, 0.14, 0.24, 1.0), strength=0.18, alpha=0.22)
    build_flat_soft_material("detector ROI", rgba=(0.08, 0.24, 0.36, 1.0), strength=0.20, alpha=0.24)
    build_psf_material("D", (0.90, 0.95, 1.00, 1.0), (0.28, 0.48, 0.78, 1.0), strength=5.2, power=2.2, edge_mix=0.48)
    build_psf_material("X", (1.00, 0.94, 0.80, 1.0), (0.82, 0.56, 0.28, 1.0), strength=4.8, power=2.2, edge_mix=0.48)
    build_psf_material("Z", (1.00, 0.94, 0.80, 1.0), (0.80, 0.54, 0.28, 1.0), strength=4.8, power=2.2, edge_mix=0.48)
    build_psf_material("R", (0.84, 0.66, 0.42, 1.0), (0.45, 0.26, 0.14, 1.0), strength=2.2, power=2.4, edge_mix=0.50)
    build_psf_material("AOD", (1.00, 0.22, 0.14, 1.0), (0.72, 0.04, 0.025, 1.0), strength=4.2, power=1.6, edge_mix=0.38)
    build_flat_soft_material("CZ pair / metadata", (0.48, 0.28, 1.00, 1.0), strength=4.4, alpha=0.88)
    build_flat_soft_material("Raman", (0.95, 0.78, 0.52, 1.0), strength=3.2, alpha=0.65)

    for cname in ("02 | A", "02 | B", "02 | R", "00 | loaded"):
        c = bpy.data.collections.get(cname)
        if not c:
            continue
        for o in c.objects:
            if o.type == "MESH":
                # Keep animation scale keyframes untouched! Only scale CZ bevel slightly.
                pass

    c_cz = bpy.data.collections.get("05 | pair annotation")
    if c_cz:
        for o in c_cz.objects:
            if o.type == "CURVE" and o.data:
                o.data.bevel_depth = max(o.data.bevel_depth, 0.26)

    # Dual-layer Fog Glow compositor
    sc.use_nodes = True
    cg = sc.compositing_node_group
    if cg is None:
        cg = bpy.data.node_groups.new("Cinema_Compositor", "CompositorNodeTree")
        sc.compositing_node_group = cg
    cg.nodes.clear()
    if not any(s.in_out == "OUTPUT" and s.name == "Image" for s in cg.interface.items_tree):
        cg.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = cg.nodes.new("CompositorNodeRLayers")
    g1 = cg.nodes.new("CompositorNodeGlare")
    g1.inputs["Type"].default_value = "Fog Glow"
    g1.inputs["Quality"].default_value = "High"
    g1.inputs["Threshold"].default_value = 0.45
    g1.inputs["Strength"].default_value = 0.55
    g1.inputs["Size"].default_value = 0.42
    g2 = cg.nodes.new("CompositorNodeGlare")
    g2.inputs["Type"].default_value = "Fog Glow"
    g2.inputs["Quality"].default_value = "High"
    g2.inputs["Threshold"].default_value = 0.85
    g2.inputs["Strength"].default_value = 0.32
    g2.inputs["Size"].default_value = 0.78
    go = cg.nodes.new("NodeGroupOutput")
    cg.links.new(rl.outputs["Image"], g1.inputs["Image"])
    cg.links.new(g1.outputs["Image"], g2.inputs["Image"])
    cg.links.new(g2.outputs["Image"], go.inputs["Image"])

    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.resolution_percentage = 100


def render_seq(sc, frames, out_dir, w=1920, h=1080, prefix="f_"):
    os.makedirs(out_dir, exist_ok=True)
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    t0 = time.perf_counter()
    rendered = 0
    for idx, fr in enumerate(frames):
        out = os.path.join(out_dir, f"{prefix}{idx:04d}.png")
        if os.path.exists(out) and os.path.getsize(out) > 8000:
            continue
        sc.frame_set(fr)
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        rendered += 1
        if rendered % 25 == 0 or idx == len(frames) - 1:
            print(f"  [{os.path.basename(out_dir)}] {idx+1}/{len(frames)} (src f={fr}) elapsed={time.perf_counter()-t0:.1f}s", flush=True)
    print(f"DONE {os.path.basename(out_dir)}: {len(frames)} frames ({rendered} rendered) in {time.perf_counter()-t0:.1f}s", flush=True)


def prep_and_render_load():
    src = os.path.join(F_MOD, "load.blend")
    dst = os.path.join(V_DIR, "blend", "load_cinema.blend")
    bpy.ops.wm.open_mainfile(filepath=src)
    sc = bpy.context.scene
    apply_cinema_look(sc)
    cam = bpy.data.objects.get("01 register")
    if cam:
        sc.camera = cam
        cam.location = Vector((0.0, -72.0, 445.0))
        cam.rotation_euler = (0.0, 0.0, 0.0)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 480.0
        cam.data.clip_end = 2500.0
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    print("Saved:", dst, flush=True)
    if MODE in ("load", "all"):
        # 185 frames spanning full load.blend rearrangement 1..742 (step=4)
        frames = list(range(1, 743, 4))
        render_seq(sc, frames, os.path.join(RAW_DIR, "micro_load"), w=1920, h=1080)


def render_b5_sequences():
    src = os.path.join(V_DIR, "blend", "B5_X_cinema.blend")
    bpy.ops.wm.open_mainfile(filepath=src)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"

    # 1) micro_b5_init: f=1..81 (step=1 -> 81 frames)
    cam2 = bpy.data.objects.get("02 two blocks")
    sc.camera = cam2
    render_seq(sc, list(range(1, 82)), os.path.join(RAW_DIR, "micro_b5_init"), w=1920, h=1080)

    # 2) micro_b5_ancilla: trips 1-2 ancilla shuttling f=82..320 (step=2 -> 120 frames)
    render_seq(sc, list(range(82, 321, 2)), os.path.join(RAW_DIR, "micro_b5_ancilla"), w=1920, h=1080)

    # 3) micro_b5_cz_closeup: f=128..162 (35 frames) on '03 first CZ'
    cam3 = bpy.data.objects.get("03 first CZ")
    if cam3:
        sc.camera = cam3
        # Ensure clean framing around first CZ pair
        cam3.location = Vector((-48.0, -28.0, 26.0))
        cam3.rotation_euler = (0.62, 0.0, -0.06)
        cam3.data.lens = 45.0
        render_seq(sc, list(range(128, 163)), os.path.join(RAW_DIR, "micro_b5_cz_closeup"), w=1920, h=1080)

    # 4) micro_b5_cross: trip 3 (578..685 step 1 -> 108f) + rest & readout (686..1243 step 3 -> 186f)
    sc.camera = cam2
    cross_frames = list(range(578, 686, 1)) + list(range(688, 1244, 3))
    render_seq(sc, cross_frames, os.path.join(RAW_DIR, "micro_b5_cross"), w=1920, h=1080)


def prep_and_render_xz():
    for tag, rel in [("xpass", "X_pass.blend"), ("zloss", "Z_loss.blend")]:
        src = os.path.join(F_MOD, "轨迹样例", rel)
        dst = os.path.join(V_DIR, "blend", f"{tag}_cinema.blend")
        bpy.ops.wm.open_mainfile(filepath=src)
        sc = bpy.context.scene
        apply_cinema_look(sc)
        cam2 = bpy.data.objects.get("02 two blocks")
        if cam2:
            sc.camera = cam2
            cam2.location = Vector((0.0, -108.0, 265.0))
            cam2.rotation_euler = (0.37, 0.0, 0.0)
            cam2.data.lens = 50.0
            cam2.data.clip_end = 2000.0
        bpy.ops.wm.save_as_mainfile(filepath=dst)
        print("Saved:", dst, flush=True)
        if MODE in ("xz", "all"):
            # Capture cross-block trip 5 -> readout frames around 21.0..23.5 ms + end readout ROI
            # X_pass ends 1243, Z_loss ends 1213
            max_f = min(sc.frame_end, 1213)
            frames = list(range(880, 1000, 2)) + list(range(max_f - 30, max_f + 1, 1))  # 60 + 31 = 91 frames
            render_seq(sc, frames, os.path.join(RAW_DIR, f"micro_{tag}"), w=1920, h=1080)


if __name__ == "__main__":
    if MODE in ("prep", "load", "all"):
        prep_and_render_load()
    if MODE in ("b5", "all"):
        render_b5_sequences()
    if MODE in ("prep", "xz", "all"):
        prep_and_render_xz()
    print("[MICRO] COMPLETE mode=", MODE, flush=True)
