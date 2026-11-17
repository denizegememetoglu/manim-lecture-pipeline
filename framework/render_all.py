"""Render every scene listed in s_*.py SCENES lists at -qm, in parallel.
Writes out/<Scene>.mp4 and out/<Scene>.json (timeline). Log: render.log"""
import ast, glob, os, subprocess, sys, time, shutil, json
from concurrent.futures import ThreadPoolExecutor
os.makedirs("out", exist_ok=True)
jobs = []
for f in sorted(glob.glob("s_p*.py")):
    tree = ast.parse(open(f).read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SCENES":
            for s in ast.literal_eval(node.value):
                jobs.append((f, s))
only = sys.argv[1:]
if only:
    jobs = [j for j in jobs if j[1] in only or j[0] in only]
jobs = [j for j in jobs if not os.path.exists(f"out/{j[1]}.mp4")]
print(f"{len(jobs)} scenes to render", flush=True)
def run(job):
    f, s = job
    t = time.time()
    md = f"/content/m_{s}" if os.path.isdir("/content") else f"m_{s}"
    r = subprocess.run(["manim", "-qm", "--disable_caching", "-v", "WARNING", "--media_dir", md, f, s],
                       capture_output=True, text=True)
    src = f"{md}/videos/{f[:-3]}/720p30/{s}.mp4"
    ok = r.returncode == 0 and os.path.exists(src)
    if ok:
        shutil.copy(src, f"out/{s}.mp4")
        shutil.copy(f"timeline/{s}.json", f"out/{s}.json")
    else:
        open(f"out/{s}.err", "w").write(r.stdout[-4000:] + "\n" + r.stderr[-8000:])
    print(f"{'OK ' if ok else 'ERR'} {s} {time.time() - t:.0f}s", flush=True)
    return ok
with ThreadPoolExecutor(max_workers=max(1, os.cpu_count() or 2)) as ex:
    res = list(ex.map(run, jobs))
print("DONE", sum(res), "ok,", len(res) - sum(res), "failed", flush=True)
