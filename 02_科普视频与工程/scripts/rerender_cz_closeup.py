"""Re-render ONLY micro_b5_cz_closeup (35 frames @ 1080p EEVEE) centered cleanly on first CZ pair at f=141."""
import os
import time
import bpy
from mathutils import Vector

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
BLEND = os.path.join(V_DIR, "blend", "B5_X_cinema.blend")
OUT_DIR = os.path.join(V_DIR, "renders_raw", "micro_b5_cz_closeup")
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
sc.frame_set(141)

# Find active CZ curve center at f=141
cz_pts = []
c_cz = bpy.data.collections.get("05 | pair annotation")
if c_cz:
    for o in c_cz.objects:
        if o.type == "CURVE" and max(o.scale) > 0.01:
            cz_pts.append(o.matrix_world.translation.copy())
            if len(cz_pts) == 1:
                bb = [o.matrix_world @ Vector(b) for b in o.bound_box]
                mid = sum(bb, Vector((0, 0, 0))) / 8.0
                print("First active CZ curve:", o.name, "mid:", tuple(round(v, 2) for v in mid))

# Find closest 2 atoms to mid
target_mid = mid if 'mid' in locals() else Vector((-49.0, -25.0, 0.0))
# Look top-down angled cleanly on the pair with generous margins (zero bottom clipping!)
cam = bpy.data.objects.get("03 first CZ")
if cam is None:
    raise RuntimeError("03 first CZ not found")
sc.camera = cam

# Remove any existing track-to constraint
for c in list(cam.constraints):
    cam.constraints.remove(c)
tgt = bpy.data.objects.get("CZ_Closeup_Target") or bpy.data.objects.new("CZ_Closeup_Target", None)
if tgt.name not in sc.collection.objects:
    sc.collection.objects.link(tgt)
tgt.location = target_mid
tr = cam.constraints.new(type="TRACK_TO")
tr.target = tgt
tr.track_axis = "TRACK_NEGATIVE_Z"
tr.up_axis = "UP_Y"

cam.location = target_mid + Vector((0.0, -14.0, 22.0))
cam.data.lens = 50.0

sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 1920
sc.render.resolution_y = 1080
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"

t0 = time.perf_counter()
for idx, fr in enumerate(range(128, 163)):
    sc.frame_set(fr)
    sc.render.filepath = os.path.join(OUT_DIR, f"f_{idx:04d}.png")
    bpy.ops.render.render(write_still=True)
print(f"DONE re-framed micro_b5_cz_closeup (35f) in {time.perf_counter()-t0:.1f}s")
