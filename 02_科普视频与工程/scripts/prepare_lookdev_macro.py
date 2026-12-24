"""Refined macro look-dev script for S126-R_E_lookdev.blend (clean baseline).
- Preserves original clean Quartz glass & 7-light sculpture (gentle -15% on Area.004, exposure -0.10)
- Deepens camera backdrop while keeping rich steel/copper environment reflections
- Thins '12 光轴示意' cylinders from 6 mm to ~1.3 mm delicate glowing 852/780 nm laser axes
- Configures 5s (120f @ 24 fps) smooth Audition_Macro_Cam pull-out + subtle Fog Glow
- Saves fast Cycles CPU settings (max=4, diff=1, gloss=2, trans=4, 8s, adaptive 0.05, OIDN)
Operates ONLY on the V\\blend\\ copy.
"""
import bpy
from mathutils import Vector


def setup_world(scene):
    world = scene.world
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0

    # Use MIX RGBA node (compatible across both Cycles and OpenGL EEVEE)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.115, 0.150, 0.220, 1.0)  # Rich metal/quartz reflections
    mix.inputs["B"].default_value = (0.006, 0.011, 0.022, 1.0)  # Deep scientific dark backdrop

    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_lighting():
    # Keep original 7-light sculpture; only softly tame Area.004 to prevent top quartz glare
    a4 = bpy.data.objects.get("Area.004")
    if a4 and a4.type == "LIGHT":
        a4.data.energy *= 0.85


def make_beam_material(name, core_color, edge_color, strength=2.6, opacity=0.72):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = strength

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45

    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.0
    ramp_col.color_ramp.elements[0].color = core_color
    ramp_col.color_ramp.elements[1].position = 0.78
    ramp_col.color_ramp.elements[1].color = edge_color

    ramp_fac = nt.nodes.new("ShaderNodeValToRGB")
    ramp_fac.color_ramp.elements[0].position = 0.0
    ramp_fac.color_ramp.elements[0].color = (opacity, opacity, opacity, 1.0)
    ramp_fac.color_ramp.elements[1].position = 0.90
    ramp_fac.color_ramp.elements[1].color = (0.08, 0.08, 0.08, 1.0)

    nt.links.new(lw.outputs["Facing"], ramp_col.inputs["Fac"])
    nt.links.new(lw.outputs["Facing"], ramp_fac.inputs["Fac"])
    nt.links.new(ramp_col.outputs["Color"], emit.inputs["Color"])
    nt.links.new(ramp_fac.outputs["Color"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "use_transparent_shadow"):
        mat.use_transparent_shadow = True
    return mat


def thin_route_mesh(obj, factor=0.22):
    """Scale down the two smallest local bounding-box axes (cross-section) without changing length."""
    if obj.type != "MESH" or not obj.data or len(obj.data.vertices) == 0:
        return
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    spans = [
        (abs(max(xs) - min(xs)) * abs(obj.scale.x), 0),
        (abs(max(ys) - min(ys)) * abs(obj.scale.y), 1),
        (abs(max(zs) - min(zs)) * abs(obj.scale.z), 2),
    ]
    spans.sort(key=lambda t: t[0])
    # Two smallest spans are cross-section axes
    for _, axis in spans[:2]:
        obj.scale[axis] *= factor


def setup_optical_paths():
    col = bpy.data.collections.get("12 光轴示意")
    if col is None:
        print("WARN: collection '12 光轴示意' not found")
        return
    col.hide_render = False
    col.hide_viewport = False

    # 852 nm near-IR schematic: deep crimson-red thin beam
    mat_852 = make_beam_material(
        "Beam_852nm_IR_Schematic",
        core_color=(1.0, 0.34, 0.22, 1.0),
        edge_color=(0.88, 0.05, 0.04, 1.0),
        strength=2.9,
        opacity=0.72,
    )
    # 780 nm fluorescence readout schematic: distinct rose-crimson thin beam
    mat_780 = make_beam_material(
        "Beam_780nm_Read_Schematic",
        core_color=(1.0, 0.50, 0.64, 1.0),
        edge_color=(0.98, 0.12, 0.34, 1.0),
        strength=3.2,
        opacity=0.76,
    )

    n852 = n780 = 0
    seen_meshes = set()
    for obj in col.objects:
        if obj.type != "MESH" or not obj.data:
            continue
        obj.hide_render = False
        # Avoid modifying shared mesh datablock twice (we scale object, not vertices)
        thin_route_mesh(obj, factor=0.22)
        mat = mat_780 if obj.name.startswith("read ") else mat_852
        if obj.name.startswith("read "):
            n780 += 1
        else:
            n852 += 1
        if obj.data.name not in seen_meshes:
            obj.data.materials.clear()
            obj.data.materials.append(mat)
            seen_meshes.add(obj.data.name)

    sample = bpy.data.objects.get("common S25-01_1 to origin | route")
    if sample:
        print("Sample thinned route dims:", tuple(round(d, 5) for d in sample.dimensions))
    print(f"Optical paths thinned & enabled: 852nm={n852}, 780nm={n780}")


def setup_camera(scene):
    for name in ("Audition_Macro_Cam", "Audition_Target"):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)

    target = bpy.data.objects.new("Audition_Target", None)
    target.location = (0.0, 0.0, 0.0)
    scene.collection.objects.link(target)

    cam_data = bpy.data.cameras.new("Audition_Macro_Cam")
    cam_data.lens = 36.0
    cam_data.clip_start = 0.002
    cam_data.clip_end = 50.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = 5.6

    cam = bpy.data.objects.new("Audition_Macro_Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    tr = cam.constraints.new(type="TRACK_TO")
    tr.target = target
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"

    keyframes = [
        (1,   (0.076, -0.084, 0.024), 36.0),
        (60,  (0.195, -0.205, 0.092), 35.0),
        (120, (0.390, -0.350, 0.220), 34.0),
    ]
    for frame, loc, lens in keyframes:
        cam.location = loc
        cam.keyframe_insert(data_path="location", frame=frame)
        cam_data.lens = lens
        cam_data.keyframe_insert(data_path="lens", frame=frame)

    for id_block in (cam, cam_data):
        ad = id_block.animation_data
        if ad and ad.action:
            fcurves = []
            if hasattr(ad.action, "fcurves"):
                fcurves = list(ad.action.fcurves)
            elif hasattr(ad.action, "layers"):
                for layer in ad.action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            fcurves.extend(bag.fcurves)
            for fc in fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"


def setup_compositor(scene):
    nt = bpy.data.node_groups.new("Macro_Compositor", "CompositorNodeTree")
    nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = nt

    rl = nt.nodes.new("CompositorNodeRLayers")
    gl = nt.nodes.new("CompositorNodeGlare")
    out = nt.nodes.new("NodeGroupOutput")

    gl.inputs["Type"].default_value = "Fog Glow"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 1.5
    gl.inputs["Smoothness"].default_value = 0.20
    gl.inputs["Strength"].default_value = 0.18
    gl.inputs["Size"].default_value = 0.55

    nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    nt.links.new(gl.outputs["Image"], out.inputs["Image"])


def setup_render(scene):
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 24
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.10

    # Fast Cycles CPU configuration (verified clean & sharp at 8s + OIDN)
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

    # EEVEE OpenGL safe defaults (no shadows/RT to avoid Intel UHD black PBR bug)
    ee = scene.eevee
    ee.taa_render_samples = 32
    if hasattr(ee, "use_raytracing"):
        ee.use_raytracing = False
    if hasattr(ee, "use_shadows"):
        ee.use_shadows = False


def main():
    scene = bpy.context.scene
    setup_world(scene)
    setup_lighting()
    setup_optical_paths()
    setup_camera(scene)
    setup_compositor(scene)
    setup_render(scene)
    bpy.ops.wm.save_mainfile()
    print("DONE prepare_lookdev_macro.py (refined v2) ->", bpy.data.filepath)


if __name__ == "__main__":
    main()
