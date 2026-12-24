"""Audit Stage 3 outputs against IV-G red lines, check animatic MP4 via ffprobe,
and extract 6 spot-check PNGs for visual inspection.
"""
import csv
import json
import os
import subprocess

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
NARR_MD = os.path.join(V, "旁白定稿.md")
SRT = os.path.join(V, "预剪", "animatic_draft.srt")
TIMINGS = os.path.join(V, "audio", "timings.json")
MP4 = os.path.join(V, "预剪", "animatic_lowres.mp4")
SPOT_DIR = os.path.join(V, "预剪", "spotcheck")
EVIDENCE_CSV = os.path.join(V, "镜头证据表_v3.csv")


def main():
    os.makedirs(SPOT_DIR, exist_ok=True)
    with open(NARR_MD, "r", encoding="utf-8") as f:
        narr = f.read()
    with open(SRT, "r", encoding="utf-8") as f:
        srt = f.read()
    with open(TIMINGS, "r", encoding="utf-8") as f:
        tl = json.load(f)

    # 1) Mandatory tokens check
    required_narr = [
        "阶段 IV-G 终审定稿（基于 R9）",
        "阶段 III-R5",
        "B4e",
        "FM9859B/SF-10",
        "46 行",
        "一点二四",
        "一点六四",
        "二点七五",
        "零点一四",
        "六十秒",
        "一秒",
        "百分之九十",
        "净收益",
        "T58",
        "Nature",
        "允许难度逐步增加",
        "先全局思考再修局部",
    ]
    missing_narr = [k for k in required_narr if k not in narr]

    required_srt = ["阶段 III-R5", "B4e", "FM9859B/SF-10", "46 行", "1.24", "1.64", "2.75", "0.14", "60 s", "1 s", "90%", "净收益"]
    missing_srt = [k for k in required_srt if k not in srt]

    # 2) Banned tokens check (ignore metadata bullets that mention checking them)
    banned = ["末读", "大算法", "D:\\", "C:\\", "已实现通用容错", "45 行旧"]
    found_banned_narr = [b for b in banned if b in narr]
    found_banned_srt = [b for b in banned if b in srt]
    if "45 行" in srt:
        found_banned_srt.append("45 行")

    # 3) Check spoken text doesn't leak disk paths or stale phrases
    # Also check CSV structure
    with open(EVIDENCE_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    bad_csv_rows = [i for i, r in enumerate(rows) if len(r) != 12]

    # 4) Check ffprobe on MP4
    probe_json = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", MP4
    ], text=True)
    probe = json.loads(probe_json)
    v_stream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    v_dur = float(v_stream.get("duration", probe["format"]["duration"]))
    a_dur = float(a_stream.get("duration", probe["format"]["duration"]))
    f_dur = float(probe["format"]["duration"])

    # 5) Extract 6 spotcheck frames
    seg_map = {s["id"]: s for s in tl["segments"]}
    picks = [
        ("P1_intro.png", seg_map["P1"]["start_sec"] + seg_map["P1"]["duration_sec"] * 0.65),
        ("P3A_mw_budget.png", seg_map["P3A"]["start_sec"] + seg_map["P3A"]["duration_sec"] * 0.58),
        ("P3B3_cz.png", seg_map["P3B-3"]["start_sec"] + seg_map["P3B-3"]["duration_sec"] * 0.30),
        ("P4B_forest.png", seg_map["P4B"]["start_sec"] + seg_map["P4B"]["duration_sec"] * 0.85),
        ("P5_four_q.png", seg_map["P5"]["start_sec"] + seg_map["P5"]["duration_sec"] * 0.85),
        ("P62_table.png", seg_map["P6-2"]["start_sec"] + seg_map["P6-2"]["duration_sec"] * 0.32),
        ("P62_endcard.png", float(tl["total_sec"]) - 3.0),
    ]
    for fname, ts in picks:
        out_p = os.path.join(SPOT_DIR, fname)
        subprocess.run([
            "ffmpeg", "-y", "-ss", f"{ts:.2f}", "-i", MP4, "-frames:v", "1", out_p
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    report = {
        "missing_narr": missing_narr,
        "missing_srt": missing_srt,
        "found_banned_narr": found_banned_narr,
        "found_banned_srt": found_banned_srt,
        "bad_csv_rows": bad_csv_rows,
        "csv_row_count": len(rows),
        "video_codec": v_stream.get("codec_name"),
        "video_res": f"{v_stream.get('width')}x{v_stream.get('height')}",
        "video_fps": v_stream.get("r_frame_rate"),
        "audio_codec": a_stream.get("codec_name"),
        "video_dur_sec": round(v_dur, 3),
        "audio_dur_sec": round(a_dur, 3),
        "format_dur_sec": round(f_dur, 3),
        "av_diff_sec": round(abs(v_dur - a_dur), 3),
        "under_810s": f_dur <= 810.0,
        "spotchecks": [p[0] for p in picks],
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if missing_narr or missing_srt or found_banned_narr or found_banned_srt or bad_csv_rows or f_dur > 810.0 or abs(v_dur - a_dur) >= 0.6:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
