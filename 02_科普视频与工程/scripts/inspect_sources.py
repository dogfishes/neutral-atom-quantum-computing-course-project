"""Inspect source .blend files (cameras, collections, frame ranges, key materials) read-only."""
import os
import bpy

F_MOD = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告\ⅣF\电子附件\三维模型"
V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"

FILES = [
    os.path.join(V_DIR, "blend", "S126-R_E_lookdev.blend"),
    os.path.join(F_MOD, "T74.blend"),
    os.path.join(F_MOD, "load.blend"),
    os.path.join(F_MOD, "轨迹样例", "X_pass.blend"),
    os.path.join(F_MOD, "轨迹样例", "Z_loss.blend"),
]

for path in FILES:
    print("=" * 72)
    print("FILE:", os.path.basename(path))
    if not os.path.exists(path):
        print("  MISSING!")
        continue
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    print(f"  frames: {sc.frame_start}..{sc.frame_end} @ {sc.render.fps} fps | active_cam: {sc.camera.name if sc.camera else None}")
    print(f"  engine: {sc.render.engine} | res: {sc.render.resolution_x}x{sc.render.resolution_y}")
    cams = [o for o in bpy.data.objects if o.type == "CAMERA"]
    for c in cams:
        print(f"  CAM: {c.name!r} loc={tuple(round(v, 3) for v in c.location)} rot={tuple(round(v, 3) for v in c.rotation_euler)} lens={round(c.data.lens, 1)}")
    cols = [(c.name, len(c.objects), c.hide_render) for c in bpy.data.collections]
    print("  COLLECTIONS:", cols[:20])
    mats = [m.name for m in bpy.data.materials]
    print("  MATERIALS:", mats[:25])
    # Check any lights
    lights = [(o.name, o.data.type, round(o.data.energy, 3)) for o in bpy.data.objects if o.type == "LIGHT"]
    print("  LIGHTS:", lights[:12])
