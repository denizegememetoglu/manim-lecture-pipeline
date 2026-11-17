"""Build a Colab notebook that runs the WHOLE pipeline for a batch of scene files:
install -> extract -> collect narration -> edge-tts (durations) -> render -> pack (videos+timelines+audio).
usage: python make_nb.py OUT.ipynb BATCHNAME s_p01.py s_p02a.py ...
"""
import json, base64, io, tarfile, os, sys

OUT, BATCH, SEL = sys.argv[1], sys.argv[2], sys.argv[3:]
files = ["common.py", "render_all.py", "tts2.py"] + SEL
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:gz") as tf:
    for f in files:
        tf.add(f)
b64 = base64.b64encode(buf.getvalue()).decode()


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src}


def md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src}


PIPE = r'''
import subprocess, os, glob, json, time
os.chdir('/content/proj')
log = open('pipeline.log', 'a')
def sh(cmd, env=None):
    e = dict(os.environ); e.update(env or {})
    r = subprocess.run(cmd, shell=True, env=e, capture_output=True, text=True)
    log.write(f"$ {cmd}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}\n"); log.flush()
    return r
files = sorted(glob.glob('s_p*.py'))
# 1) collect narration (fast still-frame pass, one media dir per file)
from concurrent.futures import ThreadPoolExecutor
def collect(f):
    out = f'narr_{f[:-3]}.jsonl'
    if os.path.exists(out): os.remove(out)
    sh(f'manim -ql -s --disable_caching --media_dir /content/mc_{f[:-3]} {f} -a', {'PS2_COLLECT': out})
    n = sum(1 for _ in open(out)) if os.path.exists(out) else 0
    log.write(f'COLLECT {f} {n}\n'); log.flush(); print('collected', f, n, flush=True)
with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
    list(ex.map(collect, files))
sh('cat ' + ' '.join(f'narr_{f[:-3]}.jsonl' for f in files) + ' > narr_all.jsonl')
# 2) TTS -> audio/*.wav + durations.json
p = subprocess.Popen('python tts2.py narr_all.jsonl audio durations.json', shell=True, env=dict(os.environ, CONC='4', MAXCH='900'),
                     stdout=log, stderr=log)
p.wait()
print('TTS done', len(glob.glob('audio/*.wav')), flush=True)
# 3) render all scenes (durations.json now exists)
sh('python render_all.py > render.log 2>&1')
print('RENDER DONE', flush=True)
open('ALL_DONE', 'w').write('ok')
'''

cells = [
    md("# Lecture video pipeline (Manim CE + edge-tts)\nRun cells in order. Cell 3 starts the whole pipeline in the background; "
       "cell 4 shows progress; cell 5 packs and downloads results."),
    code("%%bash\nset -e\napt-get -qq update > /dev/null\napt-get -qq install -y libcairo2-dev libpango1.0-dev ffmpeg texlive "
         "texlive-latex-extra dvisvgm zip > /dev/null\npip -q install manim edge-tts\nlatex --version | head -1\n"
         "python -c 'import manim; print(manim.__version__)'"),
    code("import base64, io, tarfile, os\nos.makedirs('/content/proj', exist_ok=True)\nos.chdir('/content/proj')\n"
         "DATA = '" + b64 + "'\ntarfile.open(fileobj=io.BytesIO(base64.b64decode(DATA))).extractall('.')\n"
         "open('pipeline.py', 'w').write(" + repr(PIPE) + ")\nprint(sorted(os.listdir('.')))"),
    code("import subprocess, os\nos.chdir('/content/proj')\nproc = subprocess.Popen('python pipeline.py > pipeline.out 2>&1', "
         "shell=True, start_new_session=True)\nprint('started', proc.pid, os.cpu_count(), 'cpus')"),
    code("%cd /content/proj\n!cat pipeline.out | tail -n 15; echo; tail -n 12 render.log 2>/dev/null; echo; "
         "ls audio 2>/dev/null | wc -l; ls out 2>/dev/null | wc -l; ls ALL_DONE 2>/dev/null"),
    code("# wait until the background pipeline is finished (then the cells below pack + download)\nimport os, time\n"
         "while not os.path.exists('/content/proj/ALL_DONE') and os.system(\"pgrep -f '[p]ipeline.py' > /dev/null\") == 0:\n"
         "    time.sleep(20)\nprint('pipeline finished:', os.path.exists('/content/proj/ALL_DONE'))"),
    code("# pack results: videos + timelines + narration audio (opus)\nimport subprocess, glob, os\nfrom google.colab import files\n"
         "os.chdir('/content/proj')\nos.makedirs('aud', exist_ok=True)\n"
         "for w in glob.glob('audio/*.wav'):\n    o = 'aud/' + os.path.basename(w)[:-4] + '.opus'\n"
         "    if not os.path.exists(o):\n        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libopus', '-b:a', '48k', o])\n"
         "def pack(name, pattern):\n    sel = sorted(glob.glob(pattern))\n    subprocess.run(['zip', '-q', '-j', f'/content/{name}.zip'] + sel, check=True)\n"
         "    print(name, len(sel), 'files', os.path.getsize(f'/content/{name}.zip') // 2**20, 'MB')\n"
         "    files.download(f'/content/{name}.zip')\n"
         "pack('" + BATCH + "_audio', 'aud/*.opus')\npack('" + BATCH + "_meta', 'out/*.json')\n"),
    code("# download videos (one zip per problem prefix to keep files small)\nimport glob, os\n"
         "prefixes = sorted({os.path.basename(p)[:3] for p in glob.glob('/content/proj/out/*.mp4')})\nprint(prefixes)\n"
         "for pre in prefixes:\n    pack('" + BATCH + "_' + pre, f'/content/proj/out/{pre}*.mp4')\n"),
]
nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
                                   "language_info": {"name": "python"}, "colab": {"provenance": []}},
      "nbformat": 4, "nbformat_minor": 0}
json.dump(nb, open(OUT, "w"))
print("notebook", OUT, os.path.getsize(OUT), "bytes;", len(SEL), "scene files")
