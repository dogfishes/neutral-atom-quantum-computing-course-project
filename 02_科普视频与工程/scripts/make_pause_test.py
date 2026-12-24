"""
Generate ~15s punctuation pause comparison templates (Yunyang +0% natural pace):
Includes comma (，), colon (：), semicolon (；), and period (。).
Outputs:
  - audio/停顿测试_15s_A_舒适.mp3  (comma=300ms, colon=420ms, semicolon=480ms, period=680ms)
  - audio/停顿测试_15s_B_从容.mp3  (comma=380ms, colon=520ms, semicolon=580ms, period=820ms)
"""
import asyncio
import os
import subprocess
import wave
import numpy as np
import edge_tts

V_DIR = r"D:\me\课程资料\专业课\光学讨论班\中性原子研究档案\最终交付成果\视频工程\Ⅴ制作"
AUDIO_DIR = os.path.join(V_DIR, "audio")
os.makedirs(AUDIO_DIR, exist_ok=True)

VOICE = "zh-CN-YunyangNeural"
RATE = "+0%"
SAMPLE_RATE = 24000

CLAUSE_LIST = [
    ("评价一台量子计算机，", "comma"),
    ("核心要回答三个问题：", "colon"),
    ("能否改程序跑不同算法，", "comma"),
    ("即通用性；", "semicolon"),
    ("单个错误会不会扩散失控，", "comma"),
    ("即容错性；", "semicolon"),
    ("以及增加资源后能否算更深线路，", "comma"),
    ("即可扩展性。", "period"),
    ("围绕这三个问题，我们定出三层目标。", "period"),
]

PRESETS = {
    "停顿测试_15s_C_400_600_700_1000.mp3": {
        "comma": 400,
        "colon": 600,
        "semicolon": 700,
        "period": 1000,
    },
}


async def synth_one(text, out_mp3):
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(text, VOICE, rate=RATE)
            await comm.save(out_mp3)
            if os.path.exists(out_mp3) and os.path.getsize(out_mp3) > 400:
                return
        except Exception as e:
            if attempt == 3:
                raise
            await asyncio.sleep(1.0 * (attempt + 1))


def mp3_to_trimmed_pcm(mp3_path, wav_path):
    subprocess.run([
        "ffmpeg", "-y", "-i", mp3_path,
        "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le",
        wav_path,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with wave.open(wav_path, "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32)

    # Trim edge-tts excessive head/tail padding cleanly while preserving tiny natural tails
    thresh = 160.0
    idx = np.where(np.abs(arr) > thresh)[0]
    if len(idx) > 0:
        pad_pre = int(0.025 * SAMPLE_RATE)
        pad_post = int(0.035 * SAMPLE_RATE)
        arr = arr[max(0, int(idx[0]) - pad_pre):min(len(arr), int(idx[-1]) + pad_post)]

    # 8 ms fade-in / fade-out to avoid any splice click
    fade_n = min(int(0.008 * SAMPLE_RATE), len(arr) // 4)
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


async def main():
    tmp_files = []
    clause_pcms = []
    for i, (text, ptype) in enumerate(CLAUSE_LIST):
        mp3_p = os.path.join(AUDIO_DIR, f"_pt_{i:02d}.mp3")
        wav_p = os.path.join(AUDIO_DIR, f"_pt_{i:02d}.wav")
        tmp_files.extend([mp3_p, wav_p])
        await synth_one(text, mp3_p)
        pcm = mp3_to_trimmed_pcm(mp3_p, wav_p)
        clause_pcms.append((text, ptype, pcm))
        print(f"  clause {i+1}: {len(pcm)/SAMPLE_RATE:.2f}s | {text}")

    for out_name, pause_map in PRESETS.items():
        chunks = []
        for idx, (text, ptype, pcm) in enumerate(clause_pcms):
            chunks.append(pcm)
            # Small 350 ms quiet tail after very last period so player doesn't clip
            pm = 350 if idx == len(clause_pcms) - 1 else pause_map[ptype]
            chunks.append(np.zeros(int(SAMPLE_RATE * pm / 1000.0), dtype=np.int16))
        full = np.concatenate(chunks)
        raw_wav = os.path.join(AUDIO_DIR, f"_raw_{out_name}.wav")
        tmp_files.append(raw_wav)
        save_wav(raw_wav, full)
        out_mp3 = os.path.join(AUDIO_DIR, out_name)
        subprocess.run([
            "ffmpeg", "-y", "-i", raw_wav,
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
            "-codec:a", "libmp3lame", "-b:a", "128k",
            out_mp3,
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        dur = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate",
            "-of", "csv=p=0", out_mp3
        ], text=True).strip()
        print(f"Saved: {out_name} | {dur} | {os.path.getsize(out_mp3)/1024:.1f} KB")

    for p in tmp_files:
        if os.path.exists(p):
            os.remove(p)
    print("Cleaned up temporary files.")


if __name__ == "__main__":
    asyncio.run(main())
