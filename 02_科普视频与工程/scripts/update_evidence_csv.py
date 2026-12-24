"""Update 镜头证据表_v3.csv with Stage 3 actual segment timestamps and IV-G audit status."""
import csv
import json
import os

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
CSV_PATH = os.path.join(V, "镜头证据表_v3.csv")
TIMINGS_PATH = os.path.join(V, "audio", "timings.json")


def fmt_mmss(sec):
    s = int(round(max(0.0, sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def main():
    with open(TIMINGS_PATH, "r", encoding="utf-8") as f:
        tl = json.load(f)
    seg_map = {s["id"]: s for s in tl["segments"]}

    with open(CSV_PATH, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))

    assert len(rows) == 13, f"Expected 13 rows (header+12), got {len(rows)}"
    for i, r in enumerate(rows):
        assert len(r) == 12, f"Row {i} has {len(r)} cols != 12"

    for r in rows[1:]:
        sid = r[0].strip()
        if sid in seg_map:
            s = seg_map[sid]
            r[1] = f"{fmt_mmss(s['start_sec'])}-{fmt_mmss(s['end_sec'])}"
            r[3] = f"已定稿(旁白定稿.md#{sid}, {s['duration_sec']:.1f}s)"
            r[11] = "阶段3旁白与预剪完成(已核IV-G 1FDC3748C559)"

    with open(CSV_PATH, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    print(f"Updated {CSV_PATH}: {len(rows)} rows x 12 cols")


if __name__ == "__main__":
    main()
