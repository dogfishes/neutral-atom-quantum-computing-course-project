"""Check exact differences between X_pass.blend and Z_loss.blend."""
import os
import bpy

F_MOD = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\研究报告\ⅣF\电子附件\三维模型\轨迹样例"

def snapshot(fn):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(F_MOD, fn))
    sc = bpy.context.scene
    res = {}
    for cn in ("02 | A", "02 | B"):
        for o in bpy.data.collections[cn].objects:
            for f in (1, 141, 627, 920, 933, 940, 1000, 1100):
                sc.frame_set(f)
                res[(o.name, f)] = (tuple(round(v, 3) for v in o.location), round(max(o.scale), 3))
    return res

xp = snapshot("X_pass.blend")
zl = snapshot("Z_loss.blend")
diffs = [k for k in xp if xp[k] != zl.get(k)]
print("Diff atom keyframes count:", len(diffs))
for k in diffs[:20]:
    print(" ", k, "X:", xp[k], "Z:", zl.get(k))
