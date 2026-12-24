"""
Generate TTS v2 + exact aligned subtitles_v2.srt + voice preview templates:
- Uses `scripts/narration_v2_segments.json` as SINGLE SOURCE OF TRUTH for BOTH TTS and SRT (100% verbatim!)
- Verifies banned jargon/SKU/codes == 0 hits, required red-line facts all present, and verbatim match vs `旁白定稿_v2.md`
- Synthesizes EVERY cue individually with edge-tts (`zh-CN-YunyangNeural`, `+0%`), inserts explicit breathing pauses:
    comma=160ms, sentence=420ms, para=750ms, section=1100ms
- Outputs:
    - `audio/narration_v2_full.wav` (-16 LUFS normalized, +10 s quiet tail)
    - `audio/timings_v2.json`
    - `预剪/subtitles_v2.srt` (exact cue-level alignment, soft 2-line wrap without changing a single character!)
    - `audio/配音模板_v2_Yunyang_0pct.mp3` (P1 + P2 + P3B-1 full preview at +0%)
    - `audio/配音模板_v2_Yunyang_m5pct.mp3` (P1 comparison preview at -5%)
"""
import asyncio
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
CUE_DIR = os.path.join(AUDIO_DIR, "cues_v2")
PRE_DIR = os.path.join(V_DIR, "预剪")
os.makedirs(CUE_DIR, exist_ok=True)
os.makedirs(PRE_DIR, exist_ok=True)

VOICE = "zh-CN-YunyangNeural"
RATE_MAIN = "+0%"
SAMPLE_RATE = 24000
PAUSE_MS = {
    "comma": 160,
    "sentence": 420,
    "para": 750,
    "section": 1100,
}

BANNED_TOKENS = [
    "Patch3", "T58", "W3", "B5", "B4e", "阶段 III-R5", "终审定稿",
    "安捷伦", "9191440", "ALVATEC", "Infleqtion", "Hamamatsu", "滨松",
    "Fairview", "FM9859B", "Special Optics", "FS725", "C15550",
    "对着红点打补丁", "码族", "路由", "X_pass", "Z_loss",
    "245.89", "69.4", "410 行", "nm", "μm", "μK", "ms", "F14", "27 号", "R9",
]

REQUIRED_PHRASES = [
    "尚未搭成实机", "M1", "M2", "M3", "任务、资源、时间和失败率",
    "不是原论文路线的问题", "约八倍", "绝不等于最终算对", "不能直接当成确凿的丢失标记",
    "严格独立", "做完就立刻读出", "陪等", "1.2", "1.6", "2.8",
    "尚未同时实证", "随读出模型反转", "不等于连续纠错的净收益",
    "完全不出错", "绝不意味着中性原子永远不能纠错",
    "60 秒", "1 秒", "百分之九十", "允许难度逐步增加", "先做全局思考再修局部",
]


def audit_script(cues):
    full_text = "".join(c["text"] for c in cues)

    # 1. Banned tokens (word-boundary safe for short Latin like 'ms'/'nm')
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

    # 2. Check S126-R appears strictly once (in P1 opening sentence)
    s126_count = full_text.count("S126-R")
    if s126_count != 1:
        raise AssertionError(f"Expected S126-R exactly once, got {s126_count}")

    # 3. Required IV-G / IV-H factual red-line phrases
    missing = [p for p in REQUIRED_PHRASES if p not in full_text]
    if missing:
        raise AssertionError(f"MISSING REQUIRED RED-LINE PHRASES: {missing}")

    # 4. Verbatim match against 旁白定稿_v2.md body lines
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
        # locate first mismatch
        for i, (a, b) in enumerate(zip(md_norm, full_text)):
            if a != b:
                raise AssertionError(
                    f"MD vs JSON mismatch at char {i}: md={md_norm[max(0,i-15):i+25]!r} vs json={full_text[max(0,i-15):i+25]!r}"
                )
        raise AssertionError(f"MD vs JSON length mismatch: md={len(md_norm)} json={len(full_text)}")

    print(f"[AUDIT PASS] cues={len(cues)}, chars={len(full_text)}, S126-R count=1, banned=0, required=all, md==json verbatim!")


async def synth_one(text, rate, out_mp3, sem):
    async with sem:
        for attempt in range(4):
            try:
                comm = edge_tts.Communicate(text, VOICE, rate=rate)
                await comm.save(out_mp3)
                if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 500:
                    return
            except Exception as e:
                if attempt == 3:
                    raise
                print(f"  [retry {attempt+1}] {text[:18]}... ({e})")
                await asyncio.sleep(1.2 * (attempt + 1))


def mp3_to_pcm_array(mp3_path, wav_path):
    subprocess.run([
        "ffmpeg", "-y", "-i", mp3_path,
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
        wav_path,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with wave.open(wav_path, "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16)
    # Trim excessive trailing/leading pure silence added by edge-tts (keep small 40ms natural margin)
    thresh = 160
    idx = np.where(np.abs(arr) > thresh)[0]
    if len(idx) > 0:
        pad_pre = int(0.035 * SAMPLE_RATE)
        pad_post = int(0.055 * SAMPLE_RATE)
        i0 = max(0, int(idx[0]) - pad_pre)
        i1 = min(len(arr), int(idx[-1]) + pad_post)
        arr = arr[i0:i1]
    return arr


def save_wav(path, arr_int16):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(arr_int16.tobytes())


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
        # pick split point closest to center
        best = min(candidates, key=lambda idx: abs(idx - mid))
        if 6 <= best <= len(text) - 5:
            return text[:best] + "\n" + text[best:]
    return text


async def main():
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        cues = json.load(f)

    audit_script(cues)

    sem = asyncio.Semaphore(4)
    print(f"Synthesizing {len(cues)} cues via edge-tts ({VOICE}, rate={RATE_MAIN})...")
    tasks = []
    for c in cues:
        mp3_p = os.path.join(CUE_DIR, f"{c['cue_id']}.mp3")
        tasks.append(synth_one(c["text"], RATE_MAIN, mp3_p, sem))
    await asyncio.gather(*tasks)

    # Assemble full PCM timeline with exact breathing pauses
    chunks = []
    cur_sample = 0
    cue_timings = []
    seg_ranges = {}

    # Also build P1+P2+P3B-1 template PCM
    tmpl0_chunks = []

    for idx, c in enumerate(cues):
        mp3_p = os.path.join(CUE_DIR, f"{c['cue_id']}.mp3")
        wav_p = os.path.join(CUE_DIR, f"{c['cue_id']}.wav")
        pcm = mp3_to_pcm_array(mp3_p, wav_p)

        start_s = cur_sample / SAMPLE_RATE
        end_s = (cur_sample + len(pcm)) / SAMPLE_RATE
        pause_ms = PAUSE_MS[c["pause_type"]]
        if idx == len(cues) - 1:
            pause_ms = 600  # brief breath before 10s quiet end card
        silence = np.zeros(int(SAMPLE_RATE * pause_ms / 1000.0), dtype=np.int16)

        chunks.append(pcm)
        chunks.append(silence)
        cur_sample += len(pcm) + len(silence)

        if c["seg_id"] in ("P1", "P2", "P3B-1"):
            tmpl0_chunks.append(pcm)
            tmpl0_chunks.append(silence)

        rec = {
            "seg_id": c["seg_id"],
            "cue_id": c["cue_id"],
            "text": c["text"],
            "start": round(start_s, 3),
            "end": round(end_s, 3),
            "dur": round(end_s - start_s, 3),
            "pause_ms": pause_ms,
        }
        cue_timings.append(rec)
        if c["seg_id"] not in seg_ranges:
            seg_ranges[c["seg_id"]] = {"start": round(start_s, 3), "end": round(end_s, 3)}
        else:
            seg_ranges[c["seg_id"]]["end"] = round(end_s, 3)

    speech_dur = cur_sample / SAMPLE_RATE
    # Add 10 s quiet end card tail
    endcard_silence = np.zeros(int(SAMPLE_RATE * 10.0), dtype=np.int16)
    full_pcm = np.concatenate(chunks + [endcard_silence])
    raw_full_wav = os.path.join(AUDIO_DIR, "_narration_v2_raw.wav")
    final_full_wav = os.path.join(AUDIO_DIR, "narration_v2_full.wav")
    save_wav(raw_full_wav, full_pcm)

    # Loudness normalize to -16 LUFS
    subprocess.run([
        "ffmpeg", "-y", "-i", raw_full_wav,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
        final_full_wav,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(raw_full_wav):
        os.remove(raw_full_wav)

    total_dur = len(full_pcm) / SAMPLE_RATE
    print(f"Speech duration: {speech_dur:.2f} s ({speech_dur/60:.2f} min)")
    print(f"Total duration (+10s end card): {total_dur:.2f} s ({total_dur/60:.2f} min)")
    if total_dur > 810.0:
        print("WARNING: total duration exceeded 13.5 min (810 s)!")

    # Write timings_v2.json
    timings_out = {
        "voice": VOICE,
        "rate": RATE_MAIN,
        "pause_ms": PAUSE_MS,
        "speech_dur_s": round(speech_dur, 3),
        "total_dur_s": round(total_dur, 3),
        "segments": seg_ranges,
        "cues": cue_timings,
    }
    timings_path = os.path.join(AUDIO_DIR, "timings_v2.json")
    with open(timings_path, "w", encoding="utf-8") as f:
        json.dump(timings_out, f, ensure_ascii=False, indent=2)

    # Write exact verbatim subtitles_v2.srt
    srt_path = os.path.join(PRE_DIR, "subtitles_v2.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, rec in enumerate(cue_timings, 1):
            body = wrap_subtitle_two_lines(rec["text"], limit=24)
            f.write(f"{i}\n{fmt_srt_ts(rec['start'])} --> {fmt_srt_ts(rec['end'])}\n{body}\n\n")
    print(f"Saved SRT ({len(cue_timings)} cues): {srt_path}")

    # Export preview template 1: P1 + P2 + P3B-1 at +0%
    tmpl0_wav = os.path.join(AUDIO_DIR, "_tmpl0.wav")
    tmpl0_mp3 = os.path.join(AUDIO_DIR, "配音模板_v2_Yunyang_0pct.mp3")
    save_wav(tmpl0_wav, np.concatenate(tmpl0_chunks))
    subprocess.run([
        "ffmpeg", "-y", "-i", tmpl0_wav,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-codec:a", "libmp3lame", "-b:a", "128k",
        tmpl0_mp3,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(tmpl0_wav):
        os.remove(tmpl0_wav)
    print(f"Saved Template (+0%, P1+P2+P3B-1): {tmpl0_mp3}")

    # Export preview template 2: P1 at -5% for pace comparison
    p1_cues = [c for c in cues if c["seg_id"] == "P1"]
    m5_chunks = []
    for c in p1_cues:
        mp3_p = os.path.join(AUDIO_DIR, f"_m5_{c['cue_id']}.mp3")
        wav_p = os.path.join(AUDIO_DIR, f"_m5_{c['cue_id']}.wav")
        await synth_one(c["text"], "-5%", mp3_p, sem)
        pcm = mp3_to_pcm_array(mp3_p, wav_p)
        m5_chunks.append(pcm)
        m5_chunks.append(np.zeros(int(SAMPLE_RATE * PAUSE_MS[c["pause_type"]] / 1000.0), dtype=np.int16))
        for tmp in (mp3_p, wav_p):
            if os.path.exists(tmp):
                os.remove(tmp)
    m5_wav = os.path.join(AUDIO_DIR, "_tmpl_m5.wav")
    m5_mp3 = os.path.join(AUDIO_DIR, "配音模板_v2_Yunyang_m5pct.mp3")
    save_wav(m5_wav, np.concatenate(m5_chunks))
    subprocess.run([
        "ffmpeg", "-y", "-i", m5_wav,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-codec:a", "libmp3lame", "-b:a", "128k",
        m5_mp3,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(m5_wav):
        os.remove(m5_wav)
    print(f"Saved Template (-5%, P1): {m5_mp3}")


if __name__ == "__main__":
    asyncio.run(main())
