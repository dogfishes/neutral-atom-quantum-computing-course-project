"""Generate local Chinese edge-tts voiceover, voice comparison samples,
per-segment WAVs, normalized full track, exact timings.json, and draft SRT.
Usage:
  python generate_tts.py [--voice zh-CN-YunyangNeural] [--rate +5%]
"""
import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import edge_tts

V = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
SEG_JSON = os.path.join(V, "scripts", "narration_segments.json")
AUDIO_DIR = os.path.join(V, "audio")
SAMPLE_DIR = os.path.join(AUDIO_DIR, "voice_samples")
SENT_DIR = os.path.join(AUDIO_DIR, "sentences")
SEG_DIR = os.path.join(AUDIO_DIR, "segments")
TIMINGS_JSON = os.path.join(AUDIO_DIR, "timings.json")
FULL_RAW_WAV = os.path.join(AUDIO_DIR, "narration_full_raw.wav")
FULL_WAV = os.path.join(AUDIO_DIR, "narration_full.wav")
DRAFT_SRT = os.path.join(V, "预剪", "animatic_draft.srt")

INTRA_PAUSE_SEC = 0.22
INTER_PAUSE_SEC = 0.80
END_CARD_SEC = 10.0


def ffprobe_duration(path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path,
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def fmt_srt_time(sec):
    ms = int(round(max(0.0, sec) * 1000))
    hh = ms // 3600000
    ms %= 3600000
    mm = ms // 60000
    ms %= 60000
    ss = ms // 1000
    ms %= 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def visual_len(s):
    """Approximate Chinese visual width (CJK=1.0, ASCII=0.55)."""
    total = 0.0
    for ch in s:
        total += 1.0 if ord(ch) > 127 else 0.55
    return total


def wrap_subtitle_lines(text, max_chars=24):
    """Wrap subtitle cleanly into at most 2 lines without breaking numbers/units."""
    text = text.strip()
    if visual_len(text) <= max_chars:
        return [text]
    # Try splitting on natural punctuation near the midpoint
    mid = len(text) / 2.0
    puncts = set("；。！？，：、·—")
    candidates = [i + 1 for i, ch in enumerate(text) if ch in puncts and 4 < i < len(text) - 4]
    if candidates:
        split_at = min(candidates, key=lambda idx: abs(idx - mid))
        l1, l2 = text[:split_at].strip(), text[split_at:].strip()
        if visual_len(l1) <= max_chars + 4 and visual_len(l2) <= max_chars + 4:
            return [l1, l2]
    # Fallback split at nearest space or midpoint
    spaces = [i for i, ch in enumerate(text) if ch == " " and 4 < i < len(text) - 4]
    if spaces:
        split_at = min(spaces, key=lambda idx: abs(idx - mid))
        return [text[:split_at].strip(), text[split_at:].strip()]
    idx = int(mid)
    return [text[:idx].strip(), text[idx:].strip()]


def split_for_srt(sub_text, start_sec, end_sec, max_two_lines=48):
    """Split extra-long sentences into 2 sequential SRT cues proportional to length."""
    if visual_len(sub_text) <= max_two_lines:
        return [(start_sec, end_sec, "\n".join(wrap_subtitle_lines(sub_text)))]
    # Find sentence/clause break near middle
    mid = len(sub_text) / 2.0
    puncts = [i + 1 for i, ch in enumerate(sub_text) if ch in "；。：，" and 6 < i < len(sub_text) - 6]
    if not puncts:
        return [(start_sec, end_sec, "\n".join(wrap_subtitle_lines(sub_text)))]
    idx = min(puncts, key=lambda x: abs(x - mid))
    part1, part2 = sub_text[:idx].strip(), sub_text[idx:].strip()
    ratio = len(part1) / max(1, len(part1) + len(part2))
    t_mid = start_sec + (end_sec - start_sec) * ratio
    return [
        (start_sec, t_mid, "\n".join(wrap_subtitle_lines(part1))),
        (t_mid, end_sec, "\n".join(wrap_subtitle_lines(part2))),
    ]


async def synth_one(text, voice, rate, out_mp3):
    for attempt in range(3):
        try:
            comm = edge_tts.Communicate(text, voice=voice, rate=rate)
            await comm.save(out_mp3)
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 4000:
                return
        except Exception as e:
            print(f"WARN synth retry {attempt+1} for {os.path.basename(out_mp3)}: {e}", flush=True)
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to synthesize {out_mp3}")


def make_silence_wav(path, dur_sec):
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo",
        "-t", f"{dur_sec:.4f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def mp3_to_wav(mp3_path, wav_path):
    cmd = [
        "ffmpeg", "-y", "-i", mp3_path,
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", wav_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def concat_wavs(wav_list, out_wav):
    lst_path = out_wav + ".concat.txt"
    with open(lst_path, "w", encoding="utf-8") as f:
        for p in wav_list:
            esc = p.replace("'", "'\\''")
            f.write(f"file '{esc}'\n")
    cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst_path,
        "-c:a", "pcm_s16le", out_wav,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(lst_path)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default="zh-CN-YunyangNeural")
    parser.add_argument("--rate", default="+5%")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    os.makedirs(SAMPLE_DIR, exist_ok=True)
    os.makedirs(SENT_DIR, exist_ok=True)
    os.makedirs(SEG_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(DRAFT_SRT), exist_ok=True)

    with open(SEG_JSON, "r", encoding="utf-8") as f:
        segments = json.load(f)

    # 1) Voice comparison samples (P1 opening, ~10s)
    sample_text = (
        segments[0]["sentences"][0]["tts_text"]
        + segments[0]["sentences"][1]["tts_text"]
        + segments[0]["sentences"][2]["tts_text"]
    )
    for label, vname in [("Yunyang", "zh-CN-YunyangNeural"), ("Yunxi", "zh-CN-YunxiNeural")]:
        sp = os.path.join(SAMPLE_DIR, f"sample_{label}.mp3")
        if args.force or not (os.path.exists(sp) and os.path.getsize(sp) > 5000):
            await synth_one(sample_text, vname, args.rate, sp)
            print(f"[SAMPLE] {label}: {ffprobe_duration(sp):.2f}s -> {sp}", flush=True)

    # 2) Synthesize every sentence sequentially (gentle on network, reliable resume)
    sil_intra = os.path.join(SENT_DIR, "_silence_intra.wav")
    sil_inter = os.path.join(SENT_DIR, "_silence_inter.wav")
    sil_tail = os.path.join(SENT_DIR, "_silence_tail.wav")
    make_silence_wav(sil_intra, INTRA_PAUSE_SEC)
    make_silence_wav(sil_inter, INTER_PAUSE_SEC)
    make_silence_wav(sil_tail, END_CARD_SEC)

    timeline = {
        "voice": args.voice,
        "rate": args.rate,
        "report_version": "阶段 IV-G 终审定稿（基于 R9）",
        "intra_pause_sec": INTRA_PAUSE_SEC,
        "inter_pause_sec": INTER_PAUSE_SEC,
        "end_card_sec": END_CARD_SEC,
        "segments": [],
    }

    full_wav_parts = []
    srt_cues = []
    cursor = 0.0
    total_chars = 0

    for s_idx, seg in enumerate(segments):
        seg_id = seg["id"]
        seg_start = cursor
        seg_wav_parts = []
        sent_entries = []

        for i, sent in enumerate(seg["sentences"]):
            mp3_path = os.path.join(SENT_DIR, f"{seg_id}_{i:02d}.mp3")
            wav_path = os.path.join(SENT_DIR, f"{seg_id}_{i:02d}.wav")
            if args.force or not (os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 4000):
                await synth_one(sent["tts_text"], args.voice, args.rate, mp3_path)
            if args.force or not (os.path.exists(wav_path) and os.path.getsize(wav_path) > 8000):
                mp3_to_wav(mp3_path, wav_path)

            dur = ffprobe_duration(wav_path)
            st = cursor
            ed = cursor + dur
            cursor = ed
            total_chars += len(re.sub(r"\s+", "", sent["tts_text"]))

            sent_entries.append({
                "index": i,
                "start_sec": round(st, 3),
                "end_sec": round(ed, 3),
                "duration_sec": round(dur, 3),
                "tts_text": sent["tts_text"],
                "sub_text": sent["sub_text"],
                "mp3": os.path.relpath(mp3_path, V).replace("\\", "/"),
            })
            srt_cues.extend(split_for_srt(sent["sub_text"], st, ed))

            seg_wav_parts.append(wav_path)
            if i < len(seg["sentences"]) - 1:
                seg_wav_parts.append(sil_intra)
                cursor += INTRA_PAUSE_SEC

        seg_wav = os.path.join(SEG_DIR, f"{seg_id}.wav")
        concat_wavs(seg_wav_parts, seg_wav)
        seg_end = cursor
        seg_dur = seg_end - seg_start

        timeline["segments"].append({
            "id": seg_id,
            "title": seg["title"],
            "target_sec": seg["target_sec"],
            "start_sec": round(seg_start, 3),
            "end_sec": round(seg_end, 3),
            "duration_sec": round(seg_dur, 3),
            "wav": os.path.relpath(seg_wav, V).replace("\\", "/"),
            "sentences": sent_entries,
        })
        print(f"[SEG] {seg_id:6s} dur={seg_dur:6.2f}s (target {seg['target_sec']:3d}s) | {seg['title']}", flush=True)

        full_wav_parts.append(seg_wav)
        if s_idx < len(segments) - 1:
            full_wav_parts.append(sil_inter)
            cursor += INTER_PAUSE_SEC

    # Add quiet 10 s end-credits card tail
    speech_end_sec = cursor
    full_wav_parts.append(sil_tail)
    cursor += END_CARD_SEC

    concat_wavs(full_wav_parts, FULL_RAW_WAV)
    # Loudness normalization (-16 LUFS, -1.5 dBTP)
    cmd = [
        "ffmpeg", "-y", "-i", FULL_RAW_WAV,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        FULL_WAV,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    actual_total = ffprobe_duration(FULL_WAV)

    timeline["speech_end_sec"] = round(speech_end_sec, 3)
    timeline["end_card_start_sec"] = round(speech_end_sec, 3)
    timeline["total_sec"] = round(actual_total, 3)
    timeline["total_tts_chars"] = total_chars

    with open(TIMINGS_JSON, "w", encoding="utf-8") as f:
        json.dump(timeline, f, indent=2, ensure_ascii=False)

    # Emit SRT
    with open(DRAFT_SRT, "w", encoding="utf-8") as f:
        for idx, (st, ed, text) in enumerate(srt_cues, 1):
            f.write(f"{idx}\n{fmt_srt_time(st)} --> {fmt_srt_time(ed)}\n{text}\n\n")

    print(
        f"DONE TTS voice={args.voice} rate={args.rate} chars={total_chars} "
        f"speech={speech_end_sec:.2f}s total={actual_total:.2f}s ({actual_total/60:.2f} min) "
        f"cues={len(srt_cues)}",
        flush=True,
    )


if __name__ == "__main__":
    asyncio.run(main())
