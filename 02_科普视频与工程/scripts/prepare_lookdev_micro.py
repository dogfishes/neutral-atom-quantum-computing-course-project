"""Prepare B5_X_styleA.blend with dark-field fluorescence glow shaders (Style A)
matching teacher demo aesthetic + unified S126-R color palette + physical laser colors.
Tuned after keyframe inspection: tight hot-core pinpoint + lush saturated outer halo
so D/R/X/Z and 420 nm CZ arc stay vividly distinguishable at both macro and wide scale.
STRICTLY preserves all object locations, rotations, scales, fcurves, and frame alignments.
Operates ONLY on the V\\blend\\ copy.
"""
import bpy


def build_fluorescence_mat(mat, core_rgba, mid_rgba, edge_rgba, core_strength=5.2, edge_strength=1.45, rim_blend=0.45):
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = rim_blend

    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp_col.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = core_rgba
    cr.elements[1].position = 0.60
    cr.elements[1].color = edge_rgba
    e_mid = cr.elements.new(0.20)
    e_mid.color = mid_rgba

    ramp_str = nt.nodes.new("ShaderNodeValToRGB")
    sr = ramp_str.color_ramp
    sr.elements[0].position = 0.0
    sr.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    sr.elements[1].position = 0.72
    sr.elements[1].color = (edge_strength / max(core_strength, 0.01),) * 3 + (1.0,)

    math_str = nt.nodes.new("ShaderNodeMath")
    math_str.operation = "MULTIPLY"
    math_str.inputs[1].default_value = core_strength

    emit = nt.nodes.new("ShaderNodeEmission")

    nt.links.new(lw.outputs["Facing"], ramp_col.inputs["Fac"])
    nt.links.new(lw.outputs["Facing"], ramp_str.inputs["Fac"])
    nt.links.new(ramp_col.outputs["Color"], emit.inputs["Color"])
    nt.links.new(ramp_str.outputs["Color"], math_str.inputs[0])
    nt.links.new(math_str.outputs["Value"], emit.inputs["Strength"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])


def build_translucent_ring_mat(mat, core_rgba, edge_rgba, strength=2.6, opacity=0.62):
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45

    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.0
    ramp_col.color_ramp.elements[0].color = core_rgba
    ramp_col.color_ramp.elements[1].position = 0.78
    ramp_col.color_ramp.elements[1].color = edge_rgba

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = strength

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = opacity

    nt.links.new(lw.outputs["Facing"], ramp_col.inputs["Fac"])
    nt.links.new(ramp_col.outputs["Color"], emit.inputs["Color"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"


def build_subtle_emissive_mat(mat, color_rgba, strength=0.55, roughness=0.35):
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Emission Color"].default_value = color_rgba
    bsdf.inputs["Emission Strength"].default_value = strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def setup_world(scene):
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("Night_DarkField")
        scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.0025, 0.0045, 0.0105, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_materials():
    # Saturated dark-field fluorescence spots (tight bright core -> vivid pure rim)
    atom_specs = {
        "D": (  # Computing data qubit: ice-blue
            (0.76, 0.96, 1.0, 1.0),
            (0.06, 0.68, 1.0, 1.0),
            (0.01, 0.30, 0.88, 1.0),
            5.2, 1.5, 0.42,
        ),
        "R": (  # Reserve atom: emerald mint
            (0.74, 1.0, 0.90, 1.0),
            (0.04, 0.86, 0.52, 1.0),
            (0.01, 0.44, 0.28, 1.0),
            4.8, 1.3, 0.42,
        ),
        "X": (  # X ancilla: warm amber-orange
            (1.0, 0.90, 0.72, 1.0),
            (1.0, 0.40, 0.04, 1.0),
            (0.80, 0.16, 0.01, 1.0),
            5.4, 1.6, 0.42,
        ),
        "Z": (  # Z ancilla: violet
            (0.90, 0.78, 1.0, 1.0),
            (0.62, 0.20, 1.0, 1.0),
            (0.32, 0.05, 0.78, 1.0),
            5.2, 1.5, 0.42,
        ),
    }
    for name, spec in atom_specs.items():
        m = bpy.data.materials.get(name)
        if m:
            build_fluorescence_mat(m, *spec)

    # 852 nm mobile AOD tweezer ring: honest IR crimson-rose schematic
    m_aod = bpy.data.materials.get("AOD")
    if m_aod:
        build_translucent_ring_mat(
            m_aod,
            core_rgba=(1.0, 0.38, 0.36, 1.0),
            edge_rgba=(0.92, 0.09, 0.14, 1.0),
            strength=2.5,
            opacity=0.60,
        )

    # 420 nm Rydberg CZ gate pair arc: unmistakable blue-violet glow
    m_cz = bpy.data.materials.get("CZ pair / metadata")
    if m_cz:
        build_fluorescence_mat(
            m_cz,
            core_rgba=(0.76, 0.80, 1.0, 1.0),
            mid_rgba=(0.28, 0.32, 1.0, 1.0),
            edge_rgba=(0.16, 0.10, 0.92, 1.0),
            core_strength=5.6,
            edge_strength=2.0,
            rim_blend=0.44,
        )

    # Raman global pulse: warm gold soft glow
    m_raman = bpy.data.materials.get("Raman")
    if m_raman:
        build_translucent_ring_mat(
            m_raman,
            core_rgba=(1.0, 0.92, 0.62, 1.0),
            edge_rgba=(1.0, 0.70, 0.18, 1.0),
            strength=3.0,
            opacity=0.60,
        )

    # 852 nm static SLM traps: visible yet restrained muted crimson rings
    m_slm = bpy.data.materials.get("SLM")
    if m_slm:
        build_subtle_emissive_mat(m_slm, (0.42, 0.12, 0.16, 1.0), strength=0.62, roughness=0.4)

    m_well = bpy.data.materials.get("well")
    if m_well:
        build_subtle_emissive_mat(m_well, (0.025, 0.16, 0.28, 1.0), strength=0.35, roughness=0.35)
    m_roi = bpy.data.materials.get("detector ROI")
    if m_roi:
        build_subtle_emissive_mat(m_roi, (0.08, 0.34, 0.46, 1.0), strength=0.95, roughness=0.3)

    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy = min(o.data.energy, 45000.0)


def setup_compositor(scene):
    nt = bpy.data.node_groups.new("Micro_Compositor", "CompositorNodeTree")
    nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = nt

    rl = nt.nodes.new("CompositorNodeRLayers")
    gl = nt.nodes.new("CompositorNodeGlare")
    out = nt.nodes.new("NodeGroupOutput")

    gl.inputs["Type"].default_value = "Fog Glow"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 0.65
    gl.inputs["Smoothness"].default_value = 0.25
    gl.inputs["Strength"].default_value = 0.38
    gl.inputs["Size"].default_value = 0.68

    nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    nt.links.new(gl.outputs["Image"], out.inputs["Image"])


def setup_render(scene):
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0

    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = False


def main():
    scene = bpy.context.scene
    setup_world(scene)
    setup_materials()
    setup_compositor(scene)
    setup_render(scene)
    bpy.ops.wm.save_mainfile()
    print("DONE prepare_lookdev_micro.py (tuned v2)")


if __name__ == "__main__":
    main()
