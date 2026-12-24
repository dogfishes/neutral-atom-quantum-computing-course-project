"""Check exact scale/location animations of load.blend, B5_X_cinema.blend, X_pass.blend, Z_loss.blend."""
import os
import bpy

F_MOD = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告\ⅣF\电子附件\三维模型"

# 1. Check X_pass vs Z_loss frame where scale changes or atom diverges
for fn in ("X_pass.blend", "Z_loss.blend"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(F_MOD, "轨迹样例", fn))
    sc = bpy.context.scene
    print("=" * 60, fn)
    objs = {o.name: o for c in ("02 | A", "02 | B") for o in bpy.data.collections[c].objects}
    czs = list(bpy.data.collections["05 | pair annotation"].objects)
    # Check visible scale > 0.01 count across frames
    for f in range(1, sc.frame_end + 1, 60):
        sc.frame_set(f)
        cz_on = sum(1 for o in czs if max(o.scale) > 0.01)
        at_on = sum(1 for o in objs.values() if max(o.scale) > 0.01)
        print(f"  f={f:4d}: atoms_scaled_on={at_on:2d}  cz_scaled_on={cz_on:3d}")
    # Check specific atom 53 and 153 near f=800..1100
    for nm in ("A / D / 53", "B / D / 153"):
        o = objs.get(nm)
        if not o: continue
        locs = []
        for f in range(850, 1080, 30):
            sc.frame_set(f)
            locs.append((f, tuple(round(v, 2) for v in o.location), round(max(o.scale), 2)))
        print(f"  {nm}:", locs)
    # Find which atom disappears early in Z_loss
    dis = []
    for nm, o in objs.items():
        sc.frame_set(1)
        s0 = max(o.scale)
        sc.frame_set(1080)
        s1 = max(o.scale)
        if s0 > 0.01 and s1 < 0.01:
            dis.append(nm)
    print(f"  atoms scale 1->0 by f=1080: {dis}")
    # Check ROI dark vs bright
    rois_dark = [o.name for o in bpy.data.collections["07 | readout"].objects if "dark" in o.name]
    print(f"  ROI dark count={len(rois_dark)}, names={rois_dark[:10]}")

# 2. Check load.blend framing and active atom positions
bpy.ops.wm.open_mainfile(filepath=os.path.join(F_MOD, "load.blend"))
sc = bpy.context.scene
print("=" * 60, "load.blend")
for cn in ("00 | loaded", "01 | sites (reference)"):
    c = bpy.data.collections.get(cn)
    if not c: continue
    sc.frame_set(1)
    xs = [o.location.x for o in c.objects]
    ys = [o.location.y for o in c.objects]
    print(f"  {cn}: count={len(c.objects)} x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}]")
# Check sample atom movement at f=1, 370, 742
sc.frame_set(742)
loaded = list(bpy.data.collections["00 | loaded"].objects)
print("  load f=742 scaled>0.01:", sum(1 for o in loaded if max(o.scale) > 0.01))
print("  load f=742 first 5:", [(o.name, tuple(round(v, 1) for v in o.location), round(max(o.scale), 2)) for o in loaded[:5]])
