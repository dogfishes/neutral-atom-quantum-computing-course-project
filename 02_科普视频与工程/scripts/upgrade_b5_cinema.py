import os
import math
import bpy
from mathutils import Vector

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
SRC_BLEND = os.path.join(V_DIR, "blend", "B5_X_styleA.blend")
DST_BLEND = os.path.join(V_DIR, "blend", "B5_X_cinema.blend")
OUT_DIR = os.path.join(V_DIR, "视觉标杆")
FRAMES_DIR = os.path.join(OUT_DIR, "frames_clip1")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(FRAMES_DIR, exist_ok=True)

# 1. Open source & immediately save as working copy
bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
bpy.ops.wm.save_as_mainfile(filepath=DST_BLEND)

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.fps = 24
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'None'
sc.view_settings.exposure = 0.0

# 2. Pure black world background (zero ambient wash)
if sc.world and sc.world.node_tree:
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)
            n.inputs['Strength'].default_value = 0.0

# Hide any non-essential ambient lights so emission PSF stays crisp
for obj in bpy.data.objects:
    if obj.type == 'LIGHT':
        obj.hide_render = True

# 3. Configure camera `02 two blocks` for clean cinema framing with breathing room
cam = bpy.data.objects.get('02 two blocks')
if cam is None:
    raise RuntimeError("Camera '02 two blocks' not found")
sc.camera = cam

# Compute bounding box of A and B blocks at frame 627 & 605 to verify framing
def get_ab_bounds(frame):
    sc.frame_set(frame)
    xs, ys = [], []
    for cname in ('02 | A', '02 | B'):
        c = bpy.data.collections.get(cname)
        if not c:
            continue
        for o in c.objects:
            if o.hide_render:
                continue
            xs.append(o.location.x)
            ys.append(o.location.y)
    return min(xs), max(xs), min(ys), max(ys)

b627 = get_ab_bounds(627)
b605 = get_ab_bounds(605)
print("Bounds f627 (x0,x1,y0,y1):", b627)
print("Bounds f605 (x0,x1,y0,y1):", b605)

# Keep dual blocks well-centered with generous dark margins on left/right/bottom for borderless HUD
# Original: (0.0, -88.0, 202.0), rot (0.41, 0, 0)
# Let's pull slightly back and shift slightly up in screen space (look slightly lower in Y)
cam.location = Vector((0.0, -108.0, 265.0))
cam.rotation_euler = (0.37, 0.0, 0.0)
cam.data.lens = 50.0
cam.data.clip_end = 2000.0

# 4. Helper to build soft-edge optical PSF emission shader (Blender 5.3 EEVEE)
def build_psf_material(mat_name, core_rgba, edge_rgba, strength=5.0, power=2.2, edge_mix=0.45):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    mat.use_nodes = True
    # Blender 5.3 EEVEE blended transparency
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'BLENDED'
    if hasattr(mat, 'blend_method'):
        try:
            mat.blend_method = 'BLEND'
        except Exception:
            pass
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)

    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.location = (-600, 0)
    lw.inputs['Blend'].default_value = 0.5

    # Facing: 0 at center, 1 at grazing edge -> Invert to 1 at center, 0 at edge
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.location = (-400, 0)
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])

    clamp = nt.nodes.new('ShaderNodeClamp')
    clamp.location = (-240, 0)
    nt.links.new(inv.outputs['Value'], clamp.inputs['Value'])

    # Soft Gaussian-like falloff
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.location = (-80, 0)
    pw.inputs[1].default_value = power
    nt.links.new(clamp.outputs['Result'], pw.inputs[0])

    # Color ramp: edge_rgba -> core_rgba
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.location = (100, 180)
    cr.color_ramp.elements[0].position = 0.0
    cr.color_ramp.elements[0].color = edge_rgba
    cr.color_ramp.elements[1].position = min(0.95, max(0.35, edge_mix + 0.35))
    cr.color_ramp.elements[1].color = core_rgba
    nt.links.new(pw.outputs['Value'], cr.inputs['Fac'])

    em = nt.nodes.new('ShaderNodeEmission')
    em.location = (260, 120)
    em.inputs['Strength'].default_value = strength
    nt.links.new(cr.outputs['Color'], em.inputs['Color'])

    trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    trans.location = (260, -100)

    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.location = (440, 40)
    nt.links.new(pw.outputs['Value'], mix.inputs['Fac'])
    nt.links.new(trans.outputs['BSDF'], mix.inputs[1])
    nt.links.new(em.outputs['Emission'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

def build_flat_soft_material(mat_name, rgba, strength=0.55, alpha=0.55):
    """For flat disk SLM sites or thin curves: soft radial fade or subtle clean emission."""
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    mat.use_nodes = True
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'BLENDED'
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (500, 0)

    em = nt.nodes.new('ShaderNodeEmission')
    em.location = (120, 120)
    em.inputs['Color'].default_value = rgba
    em.inputs['Strength'].default_value = strength

    trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    trans.location = (120, -100)

    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.location = (320, 20)
    mix.inputs['Fac'].default_value = alpha
    nt.links.new(trans.outputs['BSDF'], mix.inputs[1])
    nt.links.new(em.outputs['Emission'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

def build_slm_radial_material(mat_name, core_rgba, strength=0.95):
    """Radial soft optical-red Gaussian spot for flat SLM discs using Object XY coords."""
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return
    mat.use_nodes = True
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'BLENDED'
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (640, 0)

    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.location = (-680, 0)

    # Object coords are centered at (0,0,0), bbox approx [-1.22, 1.22]
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    sep.location = (-480, 0)
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    comb.location = (-320, 0)
    nt.links.new(sep.outputs['X'], comb.inputs['X'])
    nt.links.new(sep.outputs['Y'], comb.inputs['Y'])

    length = nt.nodes.new('ShaderNodeVectorMath')
    length.operation = 'LENGTH'
    length.location = (-160, 0)
    nt.links.new(comb.outputs['Vector'], length.inputs[0])

    # Map distance 0..1.20 -> 1..0
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.location = (20, 0)
    mr.clamp = True
    mr.inputs['From Min'].default_value = 0.0
    mr.inputs['From Max'].default_value = 1.20
    mr.inputs['To Min'].default_value = 1.0
    mr.inputs['To Max'].default_value = 0.0
    nt.links.new(length.outputs['Value'], mr.inputs['Value'])

    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.location = (180, 0)
    pw.inputs[1].default_value = 1.9
    nt.links.new(mr.outputs['Result'], pw.inputs[0])

    em = nt.nodes.new('ShaderNodeEmission')
    em.location = (320, 120)
    em.inputs['Color'].default_value = core_rgba
    em.inputs['Strength'].default_value = strength

    trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    trans.location = (320, -100)

    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.location = (480, 20)
    nt.links.new(pw.outputs['Value'], mix.inputs['Fac'])
    nt.links.new(trans.outputs['BSDF'], mix.inputs[1])
    nt.links.new(em.outputs['Emission'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

# Apply cinema PSF materials (matching teacher Figs 10-11 & low-saturation editorial palette)
# Subtle deep 852 nm optical-red Gaussian tweezer bokeh bed (visible in dark field without glare)
build_slm_radial_material('SLM', core_rgba=(0.82, 0.065, 0.032, 1.0), strength=2.2)
# Well / detector ROI kept very subtle so they don't pollute dark field
build_flat_soft_material('well', rgba=(0.06, 0.14, 0.24, 1.0), strength=0.18, alpha=0.22)
build_flat_soft_material('detector ROI', rgba=(0.08, 0.24, 0.36, 1.0), strength=0.20, alpha=0.24)

# Data atoms: cool-white incandescent core fading smoothly to muted steel-blue halo
build_psf_material(
    'D',
    core_rgba=(0.90, 0.95, 1.00, 1.0),
    edge_rgba=(0.28, 0.48, 0.78, 1.0),
    strength=5.2,
    power=2.2,
    edge_mix=0.48,
)
# Ancilla atoms X / Z: warm-white incandescent core fading smoothly to muted champagne-gold halo
build_psf_material(
    'X',
    core_rgba=(1.00, 0.94, 0.80, 1.0),
    edge_rgba=(0.82, 0.56, 0.28, 1.0),
    strength=4.8,
    power=2.2,
    edge_mix=0.48,
)
build_psf_material(
    'Z',
    core_rgba=(1.00, 0.94, 0.80, 1.0),
    edge_rgba=(0.80, 0.54, 0.28, 1.0),
    strength=4.8,
    power=2.2,
    edge_mix=0.48,
)
# Reservoir atoms: subdued warm amber
build_psf_material(
    'R',
    core_rgba=(0.84, 0.66, 0.42, 1.0),
    edge_rgba=(0.45, 0.26, 0.14, 1.0),
    strength=2.2,
    power=2.4,
    edge_mix=0.50,
)

# Active AOD optical tweezer rings: vivid restrained 852 nm optical red with soft halo
build_psf_material(
    'AOD',
    core_rgba=(1.00, 0.22, 0.14, 1.0),
    edge_rgba=(0.72, 0.04, 0.025, 1.0),
    strength=4.2,
    power=1.6,
    edge_mix=0.38,
)

# CZ Rydberg pair curves: soft 420 nm blue-violet glow
build_flat_soft_material(
    'CZ pair / metadata',
    rgba=(0.48, 0.28, 1.00, 1.0),
    strength=4.4,
    alpha=0.88,
)
# Raman pulses: soft warm champagne-white pulse
build_flat_soft_material(
    'Raman',
    rgba=(0.95, 0.78, 0.52, 1.0),
    strength=3.2,
    alpha=0.65,
)

# 5. Slightly enlarge atom halo visual softness (keep physical positions untouched)
# Only subtle scaling of emission spheres (D/X/Z/R) to get creamy bokeh glow without touching rings
for cname in ('02 | A', '02 | B', '02 | R'):
    c = bpy.data.collections.get(cname)
    if not c:
        continue
    for o in c.objects:
        if o.type == 'MESH':
            o.scale = Vector((1.18, 1.18, 1.18))

# Make CZ curve bevel slightly thicker and softer if available
c_cz = bpy.data.collections.get('05 | pair annotation')
if c_cz:
    for o in c_cz.objects:
        if o.type == 'CURVE' and o.data:
            o.data.bevel_depth = max(o.data.bevel_depth, 0.26)

# 6. Dual-layer optical FOG_GLOW compositor (Blender 5.3 API)
sc.use_nodes = True
cg = sc.compositing_node_group
if cg is None:
    cg = bpy.data.node_groups.new("Cinema_Compositor", 'CompositorNodeTree')
    sc.compositing_node_group = cg
cg.nodes.clear()
if not any(s.in_out == 'OUTPUT' and s.name == 'Image' for s in cg.interface.items_tree):
    cg.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')

rl = cg.nodes.new('CompositorNodeRLayers')
rl.location = (-400, 0)

g1 = cg.nodes.new('CompositorNodeGlare')
g1.name = 'Glare_Core'
g1.location = (-100, 0)
g1.inputs['Type'].default_value = 'Fog Glow'
g1.inputs['Quality'].default_value = 'High'
g1.inputs['Threshold'].default_value = 0.45
g1.inputs['Strength'].default_value = 0.55
g1.inputs['Size'].default_value = 0.42

g2 = cg.nodes.new('CompositorNodeGlare')
g2.name = 'Glare_Halo'
g2.location = (180, 0)
g2.inputs['Type'].default_value = 'Fog Glow'
g2.inputs['Quality'].default_value = 'High'
g2.inputs['Threshold'].default_value = 0.85
g2.inputs['Strength'].default_value = 0.32
g2.inputs['Size'].default_value = 0.78

go = cg.nodes.new('NodeGroupOutput')
go.location = (460, 0)

cg.links.new(rl.outputs['Image'], g1.inputs['Image'])
cg.links.new(g1.outputs['Image'], g2.inputs['Image'])
cg.links.new(g2.outputs['Image'], go.inputs['Image'])

# Ensure clean PNG RGBA->RGB output
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.image_settings.color_depth = '8'
sc.render.resolution_percentage = 100

# Save upgraded cinema blend
bpy.ops.wm.save_as_mainfile(filepath=DST_BLEND)
print("Saved:", DST_BLEND)

# 7. Mode control via env var: 'stills' or 'clip'
mode = os.environ.get('B5_MODE', 'stills')
if mode in ('stills', 'all'):
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    for frame, fname in [
        (580, 'raw_b5_bg_1080p.png'),
        (605, 'raw_b5_f605_1080p.png'),
        (627, 'raw_b5_f627_1080p.png'),
    ]:
        sc.frame_set(frame)
        sc.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered still f={frame} -> {fname}")

if mode in ('clip', 'all'):
    sc.render.resolution_x = 1280
    sc.render.resolution_y = 720
    sc.frame_start = 578
    sc.frame_end = 685
    sc.render.filepath = os.path.join(FRAMES_DIR, "f_")
    sc.render.use_file_extension = True
    bpy.ops.render.render(animation=True)
    print("Rendered clip frames 578..685 ->", FRAMES_DIR)
