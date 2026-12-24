"""Inspect Z_loss.blend and X_pass.blend escaping atom and animation bounds."""
import os
import bpy

F_MOD = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告\ⅣF\电子附件\三维模型\轨迹样例"
for name in ("X_pass.blend", "Z_loss.blend"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(F_MOD, name))
    sc = bpy.context.scene
    print("=" * 60, name)
    # Find objects that disappear/change visibility or move anomalously near frames 900..1150
    for f in (1, 141, 627, 900, 950, 970, 980, 990, 1000, 1050, 1150, sc.frame_end):
        sc.frame_set(f)
        vis_A = sum(1 for o in bpy.data.collections["02 | A"].objects if not o.hide_render)
        vis_B = sum(1 for o in bpy.data.collections["02 | B"].objects if not o.hide_render)
        vis_cz = sum(1 for o in bpy.data.collections["05 | pair annotation"].objects if not o.hide_render)
        if f in (1, 627, 950, 970, 980, 1000, 1150):
            print(f"  f={f:4d}: visA={vis_A} visB={vis_B} visCZ={vis_cz}")
    # Look for custom/text/marker or unusually named objects
    special = [o.name for o in bpy.data.objects if "loss" in o.name.lower() or "miss" in o.name.lower() or "esc" in o.name.lower() or "53" in o.name]
    print("  special names:", special[:20])
    # Compare hidden objects at f=1050
    sc.frame_set(1050)
    hidden_atoms = [o.name for c in ("02 | A", "02 | B") for o in bpy.data.collections[c].objects if o.hide_render]
    print("  hidden atoms at f=1050:", hidden_atoms[:15])
    sc.frame_set(1100)
    hidden_1100 = [o.name for c in ("02 | A", "02 | B") for o in bpy.data.collections[c].objects if o.hide_render]
    print("  hidden atoms at f=1100:", hidden_1100[:15])
    # Print names of CZ annotations not shown or check total CZ across all frames
    cz_active = []
    for f in range(800, 1100, 5):
        sc.frame_set(f)
        n = sum(1 for o in bpy.data.collections["05 | pair annotation"].objects if not o.hide_render)
        if n > 0:
            cz_active.append((f, n))
    print("  CZ active (800..1100 step 5):", cz_active[:20])
