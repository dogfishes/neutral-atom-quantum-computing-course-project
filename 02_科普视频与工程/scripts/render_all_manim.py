"""
Render ALL Stage 4 Manim CE 0.22.1 scenes cleanly at 1920x1080 @ 24 fps
and copy outputs to renders_comp/.
"""
import os
import shutil
import subprocess
import time

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
SCRIPTS_DIR = os.path.join(V_DIR, "scripts")
MEDIA_DIR = os.path.join(V_DIR, "renders_comp", "_manim_media")
COMP_DIR = os.path.join(V_DIR, "renders_comp")
HELPER_DIR = os.path.join(COMP_DIR, "_manim_helpers")
os.makedirs(MEDIA_DIR, exist_ok=True)
os.makedirs(HELPER_DIR, exist_ok=True)

JOBS = [
    ("manim_micro_helpers.py", "P3B1Intro", os.path.join(HELPER_DIR, "P3B1Intro.mp4")),
    ("manim_micro_helpers.py", "P3B1Bars", os.path.join(HELPER_DIR, "P3B1Bars.mp4")),
    ("manim_micro_helpers.py", "P3B4Bloch", os.path.join(HELPER_DIR, "P3B4Bloch.mp4")),
    ("seg_P2.py", "SegP2", os.path.join(COMP_DIR, "seg_P2.mp4")),
    ("seg_P4A.py", "SegP4A", os.path.join(COMP_DIR, "seg_P4A_manim.mp4")),
    ("seg_P4B.py", "SegP4B", os.path.join(COMP_DIR, "seg_P4B.mp4")),
    ("seg_P6_1.py", "SegP61", os.path.join(COMP_DIR, "seg_P6-1.mp4")),
    ("seg_P6_2.py", "SegP62", os.path.join(COMP_DIR, "seg_P6-2.mp4")),
]


def main():
    only = set(os.environ.get("MANIM_ONLY", "").split(",")) - {""}
    for script_name, cls_name, dst in JOBS:
        if only and cls_name not in only:
            continue
        script_p = os.path.join(SCRIPTS_DIR, script_name)
        print(f"[MANIM] Rendering {cls_name} from {script_name} ...", flush=True)
        t0 = time.perf_counter()
        cmd = [
            "manim", "render",
            "--resolution", "1920,1080",
            "--fps", "24",
            "--format", "mp4",
            "--media_dir", MEDIA_DIR,
            "-o", f"{cls_name}.mp4",
            script_p, cls_name,
        ]
        subprocess.run(cmd, check=True)
        # Find rendered mp4 under MEDIA_DIR/videos
        stem = os.path.splitext(script_name)[0]
        src = os.path.join(MEDIA_DIR, "videos", stem, "1080p24", f"{cls_name}.mp4")
        if not os.path.exists(src):
            raise FileNotFoundError(f"Expected Manim output missing: {src}")
        shutil.copy2(src, dst)
        print(f"[MANIM] OK {cls_name} -> {dst} ({time.perf_counter()-t0:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
