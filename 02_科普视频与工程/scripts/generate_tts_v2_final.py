"""
Generate final TTS v2 with user-approved punctuation pauses (400/600/700/1000 ms)
at +0% natural pace (zh-CN-YunyangNeural), 8 ms splice fades, -16 LUFS loudnorm.
Single source of truth: scripts/narration_v2_segments.json (100% verbatim vs 旁白定稿_v2.md).

Outputs:
  - audio/narration_v2_full.wav
  - audio/timings_v2.json (includes per-cue and per-sub-clause exact timestamps)
  - 预剪/subtitles_v2.srt (132 cues, verbatim, soft 2-line wrap at punctuation)
"""
import asyncio
import hashlib
import json
import os
import re
import subprocess
import wave
import numpy as np
import edge_tts

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
JSON_PATH = os.path.join(V_DIR, "scripts", "narration_v2_segments.json")
MD_PATH = os.path.join(V_DIR, "旁白定稿_v2.md")
AUDIO_DIR = os.path.join(V_DIR, "audio")
CACHE_DIR = os.path.join(AUDIO_DIR, "cues_v2_final")
PRE_DIR = os.path.join(V_DIR, "预剪")
os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(PRE_DIR, exist_ok=True)

VOICE = "zh-CN-YunyangNeural"
RATE_MAIN = "+0%"
SAMPLE_RATE = 24000

PAUSE_MS = {
    "comma": int(os.environ.get("PAUSE_COMMA", "400")),
    "colon": int(os.environ.get("PAUSE_COLON", "600")),
    "semicolon": int(os.environ.get("PAUSE_SEMI", "700")),
    "period": int(os.environ.get("PAUSE_PERIOD", "1000")),
    "sentence": int(os.environ.get("PAUSE_PERIOD", "1000")),
    "para": int(os.environ.get("PAUSE_PARA", "1050")),
    "section": int(os.environ.get("PAUSE_SECTION", "1200")),
}
ENDCARD_TAIL_S = float(os.environ.get("ENDCARD_TAIL_S", "12.0"))

BANNED_TOKENS = [
    "Patch3", "T58", "W3", "B5", "B4e", "阶段 III-R5", "终审定稿",
    "安捷伦", "9191440", "ALVATEC", "Infleqtion", "Hamamatsu", "滨松",
    "Fairview", "FM9859B", "Special Optics", "FS725", "C15550",
    "对着红点打补丁", "码族", "路由", "X_pass", "Z_loss",
    "245.89", "69.4", "410 行", "nm", "μm", "μK", "ms", "F14", "27 号", "R9",
]

REQUIRED_PHRASES = [
    "尚未搭成实机", "M1", "M2", "M3", "任务、资源、时间和失败率",
    "约八倍", "不能当成确凿丢失标记",
    "两次独立运行", "立刻读出", "等待编码原子", "1.2", "1.6", "2.8",
    "尚未同时实证", "随读出模型反转", "不等于连续纠错的净收益",
    "绝不意味着中性原子永远不能纠错",
    "60 秒", "1 秒", "百分之九十", "允许难度逐步增加", "先做全局思考再修局部",
]


def count_zh_chars(s):
    return sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff")


def audit_script(cues):
    full_text = "".join(c["text"] for c in cues)

    hits = []
    for tok in BANNED_TOKENS:
        if re.fullmatch(r"[A-Za-z]+", tok):
            if re.search(rf"(?<![A-Za-z]){re.escape(tok)}(?![A-Za-z])", full_text):
                hits.append(tok)
        else:
            if tok in full_text:
                hits.append(tok)
    if hits:
        raise AssertionError(f"BANNED TOKENS FOUND in narration v2: {hits}")

    s126_count = full_text.count("S126-R")
    if s126_count != 1:
        raise AssertionError(f"Expected S126-R exactly once, got {s126_count}")

    missing = [p for p in REQUIRED_PHRASES if p not in full_text]
    if missing:
        raise AssertionError(f"MISSING REQUIRED RED-LINE PHRASES: {missing}")

    with open(MD_PATH, "r", encoding="utf-8") as f:
        md_lines = []
        in_body = False
        for line in f:
            s = line.strip()
            if s.startswith("## P1｜"):
                in_body = True
                continue
            if not in_body:
                continue
            if s.startswith("## ") or s.startswith("---"):
                continue
            if s.startswith("*("):
                break
            if s:
                md_lines.append(s)
    md_norm = "".join(md_lines)
    if md_norm != full_text:
        for i, (a, b) in enumerate(zip(md_norm, full_text)):
            if a != b:
                raise AssertionError(
                    f"MD vs JSON mismatch at char {i}: md={md_norm[max(0,i-15):i+25]!r} vs json={full_text[max(0,i-15):i+25]!r}"
                )
        raise AssertionError(f"MD vs JSON length mismatch: md={len(md_norm)} json={len(full_text)}")

    print(f"[AUDIT PASS] cues={len(cues)}, chars={len(full_text)}, S126-R=1, banned=0, required=all, md==json verbatim!")


def punct_pause_type(ch):
    if ch == "，":
        return "comma"
    if ch == "：":
        return "colon"
    if ch == "；":
        return "semicolon"
    if ch in ("。", "？", "！"):
        return "period"
    return None


def split_cue_into_clauses(text, cue_end_pause_type):
    """Split cue at 。？；： and at ， when both sides have >= 6 Chinese characters."""
    # First split candidate boundaries inside text (not after the very last char)
    clauses = []
    start = 0
    n = len(text)
    for i, ch in enumerate(text):
        if i >= n - 1:
            break
        pt = punct_pause_type(ch)
        if pt is None:
            continue
        left = text[start:i + 1]
        right = text[i + 1:]
        if ch in ("。", "？", "；", "："):
            # Avoid splitting empty quote closers right after punctuation
            if count_zh_chars(right) >= 2:
                clauses.append((left, pt))
                start = i + 1
        elif ch == "，":
            # Split only if both current chunk and remaining chunk have >= 6 Chinese chars
            # (Don't split tiny lead-ins like '第一，' or '注意，')
            # For remaining, check up to the next major break to keep natural flow
            if count_zh_chars(left) >= 6 and count_zh_chars(right) >= 6:
                clauses.append((left, "comma"))
                start = i + 1

    # Final tail clause uses the cue's end pause (respecting actual punctuation for sentence cues)
    tail = text[start:]
    if cue_end_pause_type in ("para", "section"):
        end_pt = cue_end_pause_type
    else:
        last_ch = tail[-1] if tail else ""
        detected = punct_pause_type(last_ch)
        end_pt = detected if detected is not None else cue_end_pause_type
    clauses.append((tail, end_pt))

    # Sanity check: exact concatenation
    assert "".join(t for t, _ in clauses) == text, f"Clause split mismatch: {text!r} -> {clauses!r}"
    return clauses


def cache_key(text):
    h = hashlib.sha1(f"{VOICE}|{RATE_MAIN}|{text}".encode("utf-8")).hexdigest()[:12]
    return h


async def synth_one(text, out_mp3, sem):
    if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
        return
    async with sem:
        for attempt in range(5):
            try:
                comm = edge_tts.Communicate(text, VOICE, rate=RATE_MAIN)
                await comm.save(out_mp3)
                if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
                    return
            except Exception as e:
                if attempt == 4:
                    raise
                print(f"  [retry {attempt+1}] {text[:18]}... ({e})", flush=True)
                await asyncio.sleep(1.5 * (attempt + 1))


def mp3_to_trimmed_pcm(mp3_path, wav_path, pad_pre_s=0.025, pad_post_s=0.035):
    subprocess.run([
        "ffmpeg", "-y", "-i", mp3_path,
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
        wav_path,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with wave.open(wav_path, "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32)

    thresh = 160.0
    idx = np.where(np.abs(arr) > thresh)[0]
    if len(idx) > 0:
        pad_pre = int(round(pad_pre_s * SAMPLE_RATE))
        pad_post = int(round(pad_post_s * SAMPLE_RATE))
        arr = arr[max(0, int(idx[0]) - pad_pre):min(len(arr), int(idx[-1]) + pad_post)]

    # 8 ms fade-in / fade-out to avoid splice clicks
    fade_n = min(int(0.008 * SAMPLE_RATE), max(0, len(arr) // 4))
    if fade_n > 1:
        ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
        arr[:fade_n] *= ramp
        arr[-fade_n:] *= ramp[::-1]

    return np.clip(arr, -32768, 32767).astype(np.int16)


def save_wav(path, pcm):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def fmt_srt_ts(sec):
    ms_total = max(0, int(round(sec * 1000.0)))
    hh, rem = divmod(ms_total, 3600000)
    mm, rem = divmod(rem, 60000)
    ss, ms = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def wrap_subtitle_two_lines(text, limit=24):
    """Wrap purely with newline at natural punctuation without altering ANY character."""
    if len(text) <= limit:
        return text
    mid = len(text) // 2
    candidates = [i + 1 for i, ch in enumerate(text[:-2]) if ch in "，、；：—"]
    if candidates:
        best = min(candidates, key=lambda idx: abs(idx - mid))
        if 6 <= best <= len(text) - 5:
            return text[:best] + "\n" + text[best:]
    return text


async def main():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        cues = json.load(f)

    audit_script(cues)

    # Plan all sub-clauses
    cue_plans = []
    unique_texts = {}
    for c in cues:
        clauses = split_cue_into_clauses(c["text"], c["pause_type"])
        cue_plans.append((c, clauses))
        for t, _ in clauses:
            ck = cache_key(t)
            unique_texts[ck] = t

    total_clauses = sum(len(cl) for _, cl in cue_plans)
    print(f"Split {len(cues)} cues -> {total_clauses} sub-clauses ({len(unique_texts)} unique). Pause map={PAUSE_MS}, endcard={ENDCARD_TAIL_S}s")

    sem = asyncio.Semaphore(5)
    tasks = []
    for ck, text in unique_texts.items():
        mp3_p = os.path.join(CACHE_DIR, f"{ck}.mp3")
        tasks.append(synth_one(text, mp3_p, sem))
    await asyncio.gather(*tasks)
    print("All sub-clause TTS clips synthesized/cached.")

    # Decode PCM clips keyed by (ck, is_b2) so P1/P2/P3A keep exact 25/35 ms padding
    # while Batch 2 trims redundant dead-silence padding to 10/15 ms before explicit pauses.
    pcm_map = {}
    for c, clauses in cue_plans:
        is_b2 = c["seg_id"] not in ("P1", "P2", "P3A")
        pad_pre_s, pad_post_s = (0.010, 0.015) if is_b2 else (0.025, 0.035)
        for sub_text, _ in clauses:
            ck = cache_key(sub_text)
            key = (ck, is_b2)
            if key not in pcm_map:
                mp3_p = os.path.join(CACHE_DIR, f"{ck}.mp3")
                wav_p = os.path.join(CACHE_DIR, f"{ck}_{'b2' if is_b2 else 'b1'}.wav")
                pcm_map[key] = mp3_to_trimmed_pcm(mp3_p, wav_p, pad_pre_s=pad_pre_s, pad_post_s=pad_post_s)

    # Assemble full timeline
    chunks = []
    cur_sample = 0
    cue_timings = []
    seg_ranges = {}

    for c_idx, (c, clauses) in enumerate(cue_plans):
        is_b2 = c["seg_id"] not in ("P1", "P2", "P3A")
        cue_start_s = cur_sample / SAMPLE_RATE
        sub_recs = []
        last_pause_ms = 0
        for s_idx, (sub_text, pt) in enumerate(clauses):
            ck = cache_key(sub_text)
            pcm = pcm_map[(ck, is_b2)]
            s_start = cur_sample / SAMPLE_RATE
            s_end = (cur_sample + len(pcm)) / SAMPLE_RATE

            if c_idx == len(cue_plans) - 1 and s_idx == len(clauses) - 1:
                pm = 600  # brief quiet breath before end card
            else:
                pm = PAUSE_MS[pt]
            sil = np.zeros(int(SAMPLE_RATE * pm / 1000.0), dtype=np.int16)

            chunks.append(pcm)
            chunks.append(sil)
            cur_sample += len(pcm) + len(sil)
            last_pause_ms = pm

            sub_recs.append({
                "text": sub_text,
                "start": round(s_start, 3),
                "end": round(s_end, 3),
                "pause_type": pt,
                "pause_ms": pm,
            })

        cue_end_s = sub_recs[-1]["end"]
        rec = {
            "seg_id": c["seg_id"],
            "cue_id": c["cue_id"],
            "text": c["text"],
            "start": round(cue_start_s, 3),
            "end": round(cue_end_s, 3),
            "dur": round(cue_end_s - cue_start_s, 3),
            "pause_ms": last_pause_ms,
            "sub_clauses": sub_recs,
        }
        cue_timings.append(rec)

        if c["seg_id"] not in seg_ranges:
            seg_ranges[c["seg_id"]] = {"start": round(cue_start_s, 3), "end": round(cue_end_s, 3)}
        else:
            seg_ranges[c["seg_id"]]["end"] = round(cue_end_s, 3)

    speech_plus_pauses_s = cur_sample / SAMPLE_RATE
    endcard_samples = int(round(SAMPLE_RATE * ENDCARD_TAIL_S))
    full_pcm = np.concatenate(chunks + [np.zeros(endcard_samples, dtype=np.int16)])
    total_dur_s = len(full_pcm) / SAMPLE_RATE

    # Check segment span bounds including trailing pause (for zero A/V drift!)
    seg_order = list(seg_ranges.keys())
    for idx, sid in enumerate(seg_order):
        seg_start = 0.0 if idx == 0 else seg_ranges[sid]["start"]
        seg_slot_end = total_dur_s if idx == len(seg_order) - 1 else seg_ranges[seg_order[idx + 1]]["start"]
        seg_ranges[sid]["slot_start"] = round(seg_start, 3)
        seg_ranges[sid]["slot_end"] = round(seg_slot_end, 3)
        seg_ranges[sid]["slot_dur"] = round(seg_slot_end - seg_start, 3)
        seg_ranges[sid]["dur"] = round(seg_ranges[sid]["end"] - seg_ranges[sid]["start"], 3)

    print(f"Speech + pauses: {speech_plus_pauses_s:.3f} s ({speech_plus_pauses_s/60:.2f} min)")
    print(f"Total (+{ENDCARD_TAIL_S:.1f}s endcard): {total_dur_s:.3f} s ({total_dur_s/60:.2f} min)")
    if total_dur_s > 840.0:
        print(f"WARNING: total_dur_s={total_dur_s:.3f} > 840.0 s (14.00 min)!")

    # Save raw & loudnorm WAV
    raw_wav = os.path.join(AUDIO_DIR, "_narration_v2_final_raw.wav")
    final_wav = os.path.join(AUDIO_DIR, "narration_v2_full.wav")
    save_wav(raw_wav, full_pcm)
    subprocess.run([
        "ffmpeg", "-y", "-i", raw_wav,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
        final_wav,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(raw_wav):
        os.remove(raw_wav)

    # Save timings_v2.json
    timings_out = {
        "voice": VOICE,
        "rate": RATE_MAIN,
        "pause_ms": PAUSE_MS,
        "endcard_tail_s": ENDCARD_TAIL_S,
        "speech_dur_s": round(speech_plus_pauses_s, 3),
        "total_dur_s": round(total_dur_s, 3),
        "segments": seg_ranges,
        "cues": cue_timings,
    }
    timings_path = os.path.join(AUDIO_DIR, "timings_v2.json")
    with open(timings_path, "w", encoding="utf-8") as f:
        json.dump(timings_out, f, ensure_ascii=False, indent=2)

    # Save verbatim SRT
    srt_path = os.path.join(PRE_DIR, "subtitles_v2.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, rec in enumerate(cue_timings, 1):
            body = wrap_subtitle_two_lines(rec["text"], limit=24)
            f.write(f"{i}\n{fmt_srt_ts(rec['start'])} --> {fmt_srt_ts(rec['end'])}\n{body}\n\n")

    # Verify strict monotonic SRT & exact verbatim vs MD
    prev_end = -1.0
    srt_joined = []
    for rec in cue_timings:
        assert rec["start"] >= prev_end - 1e-6, f"Non-monotonic cue {rec['cue_id']}: {rec['start']} < {prev_end}"
        assert rec["end"] > rec["start"], f"Zero-length cue {rec['cue_id']}"
        prev_end = rec["end"]
        srt_joined.append(rec["text"])
    assert "".join(srt_joined) == "".join(c["text"] for c in cues)

    # Check ffprobe WAV duration
    probe_dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", final_wav
    ], text=True).strip())
    print(f"Verified WAV duration: {probe_dur:.3f} s (delta vs timings={abs(probe_dur - total_dur_s):.4f} s)")
    print("Per-segment slot durations:")
    for sid in seg_order:
        sr = seg_ranges[sid]
        print(f"  {sid:6s}: {sr['slot_start']:7.2f} -> {sr['slot_end']:7.2f}  ({sr['slot_dur']:6.2f} s)")


if __name__ == "__main__":
    asyncio.run(main())
