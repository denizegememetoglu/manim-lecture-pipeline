"""Chunked edge-tts synthesis with sentence-boundary cutting.

usage: uv run --with edge-tts --with numpy python tts2.py narration.jsonl audio/ durations.json

Many narration segments are sent in ONE request (fewer requests = fewer
'No audio received' failures); the SentenceBoundary events are used to cut
the result back into one WAV clip per segment (key = sha1(text)[:12]).
"""
import sys, os, json, asyncio, re, subprocess, wave
import numpy as np
import edge_tts

VOICE, RATE, SR = "en-US-AndrewMultilingualNeural", "-8%", 24000
MAXCH = int(os.environ.get("MAXCH", "900"))
src, outdir, durf = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(outdir, exist_ok=True)


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def fix(t):
    t = t.strip()
    return t if t[-1] in ".?!" else t + "."


items = {}
for line in open(src):
    d = json.loads(line)
    items.setdefault(d["key"], fix(d["text"]))
todo = [(k, t) for k, t in items.items() if not os.path.exists(os.path.join(outdir, k + ".wav"))]
chunks, cur, n = [], [], 0
for k, t in todo:
    if cur and n + len(t) > MAXCH:
        chunks.append(cur); cur, n = [], 0
    cur.append((k, t)); n += len(t) + 1
if cur:
    chunks.append(cur)
print(f"{len(items)} segments, {len(todo)} to do, {len(chunks)} requests", flush=True)


def decode(mp3bytes):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       input=mp3bytes, capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.int16)


def save(k, pcm):
    p = os.path.join(outdir, k + ".wav")
    with wave.open(p + ".part", "wb") as fh:
        fh.setnchannels(1); fh.setsampwidth(2); fh.setframerate(SR); fh.writeframes(pcm.tobytes())
    os.replace(p + ".part", p)


async def synth(text):
    for attempt in range(40):
        try:
            c = edge_tts.Communicate(text, VOICE, rate=RATE, connect_timeout=8, receive_timeout=25)
            audio, ev = bytearray(), []
            async for ch in c.stream():
                if ch["type"] == "audio":
                    audio += ch["data"]
                elif ch["type"] == "SentenceBoundary":
                    ev.append((ch["offset"] / 1e7, ch["text"]))
            if audio:
                return bytes(audio), ev
        except Exception as e:
            pass
        await asyncio.sleep(0.3 if attempt < 10 else 3)
    raise RuntimeError("TTS failed: " + text[:80])


async def do_chunk(ch, idx):
    text = " ".join(t for _, t in ch)
    audio, ev = await synth(text)
    pcm = decode(audio)
    # map sentences -> segments
    starts, ei = [], 0
    for k, t in ch:
        target, acc = norm(t), ""
        if ei >= len(ev):
            return False
        starts.append(ev[ei][0])
        while ei < len(ev) and len(acc) < len(target):
            acc += norm(ev[ei][1]); ei += 1
        if acc != target:
            print("  mismatch in chunk", idx, "->", t[:60], "|", acc[:40], target[:40], flush=True)
            return False
    starts.append(len(pcm) / SR)
    for i, (k, t) in enumerate(ch):
        a, b = int(starts[i] * SR), int(starts[i + 1] * SR)
        save(k, pcm[a:b])
    return True


async def main():
    sem = asyncio.Semaphore(int(os.environ.get("CONC", "3")))
    done = [0]

    async def run(ch, i):
        async with sem:
            ok = await do_chunk(ch, i)
            if not ok:  # fall back: one request per segment
                for k, t in ch:
                    audio, ev = await synth(t)
                    save(k, decode(audio))
            done[0] += 1
            print(f"chunk {done[0]}/{len(chunks)}", flush=True)
    await asyncio.gather(*[run(c, i) for i, c in enumerate(chunks)])

asyncio.run(main())
dur = json.load(open(durf)) if os.path.exists(durf) else {}
for k in items:
    with wave.open(os.path.join(outdir, k + ".wav")) as fh:
        dur[k] = round(fh.getnframes() / fh.getframerate(), 3)
json.dump(dur, open(durf, "w"))
print("narration minutes:", round(sum(dur[k] for k in items) / 60, 1), flush=True)
