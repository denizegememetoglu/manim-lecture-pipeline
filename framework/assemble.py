"""Mux narration into rendered scenes using the logged timelines, then concat.
usage: python assemble.py OUTDIR(with Scene.mp4/.json) AUDIODIR FINAL.mp4 scene1 scene2 ..."""
import sys, os, json, subprocess, wave, numpy as np
src, adir, final, scenes = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
SR = 24000
work = os.path.join(src, "_mux"); os.makedirs(work, exist_ok=True)
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout.strip())
def pcm(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32)
parts = []
for i, s in enumerate(scenes):
    m = os.path.join(work, f"{i:03d}_{s}.mp4")
    if not os.path.exists(os.path.join(src, s + ".mp4")):
        print("skip (no video yet)", s, flush=True)
        continue
    if os.path.exists(m) and os.path.getsize(m) > 0:
        parts.append(m)
        continue
    v, tl = os.path.join(src, s + ".mp4"), json.load(open(os.path.join(src, s + ".json")))
    D = dur(v)
    a = np.zeros(int(D * SR) + SR, dtype=np.float32)
    for key, t in tl["events"]:
        p = os.path.join(adir, key + ".wav")
        if not os.path.exists(p):
            p = os.path.join(adir, key + ".opus")
        c = pcm(p)
        o = int(t * SR)
        n = min(len(c), len(a) - o)
        if n > 0:
            a[o:o + n] += c[:n]
    a = np.clip(a[:int(D * SR)], -32768, 32767).astype(np.int16)
    w = os.path.join(work, s + ".wav")
    with wave.open(w, "wb") as fh:
        fh.setnchannels(1); fh.setsampwidth(2); fh.setframerate(SR); fh.writeframes(a.tobytes())
    m = os.path.join(work, f"{i:03d}_{s}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", w, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", m], check=True)
    parts.append(m)
    print(f"[{i + 1}/{len(scenes)}] {s} {D:.1f}s", flush=True)
lst = os.path.join(work, "list.txt")
open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                "-movflags", "+faststart", final], check=True)
print("final", final, round(dur(final) / 60, 1), "min")
