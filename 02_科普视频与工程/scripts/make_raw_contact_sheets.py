"""Build contact sheets to inspect Step 2A macro stills and Step 2B micro sequences."""
import math
import os
from PIL import Image, ImageDraw, ImageFont

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
RAW_DIR = os.path.join(V_DIR, "renders_raw")
PRE_DIR = os.path.join(V_DIR, "预剪")
os.makedirs(PRE_DIR, exist_ok=True)
FONT = ImageFont.truetype(r"C:\Windows\Fonts\Noto Sans SC (TrueType).otf", 20)


def save_grid(items, out_name, cols=3, tw=640, th=360):
    if not items:
        return
    rows = math.ceil(len(items) / cols)
    sh = Image.new("RGB", (cols * tw, rows * th), (12, 14, 18))
    dr = ImageDraw.Draw(sh)
    for k, (lbl, path) in enumerate(items):
        if not os.path.exists(path):
            continue
        im = Image.open(path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(k, cols)
        sh.paste(im, (c * tw, r * th))
        dr.rectangle([c * tw + 6, r * th + 6, c * tw + 260, r * th + 36], fill=(0, 0, 0))
        dr.text((c * tw + 12, r * th + 9), lbl, font=FONT, fill=(236, 233, 226))
    out_p = os.path.join(PRE_DIR, out_name)
    sh.save(out_p)
    print("Saved:", out_p)


if __name__ == "__main__":
    # 1. Macro stills sheet
    ms_dir = os.path.join(RAW_DIR, "macro_stills")
    if os.path.isdir(ms_dir):
        stills = [(f, os.path.join(ms_dir, f)) for f in sorted(os.listdir(ms_dir)) if f.endswith(".png")]
        save_grid(stills, "raw_macro_sheet.png", cols=3)

    # 2. Micro sequences mid-frame sheet
    micro_items = []
    for sub in ("micro_load", "micro_b5_init", "micro_b5_ancilla", "micro_b5_cz_closeup", "micro_b5_cross", "micro_xpass", "micro_zloss"):
        d = os.path.join(RAW_DIR, sub)
        if not os.path.isdir(d):
            continue
        pngs = sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".png"))
        if not pngs:
            continue
        micro_items.append((f"{sub} (start)", pngs[0]))
        micro_items.append((f"{sub} (mid)", pngs[len(pngs)//2]))
        micro_items.append((f"{sub} (end)", pngs[-1]))
    save_grid(micro_items, "raw_micro_sheet.png", cols=3)
