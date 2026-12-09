# WORKFLOW: from source material to finished video

The input does not have to be a problem set. It can be lecture notes, slides, a PDF chapter, or a plain topic list. When there are no numbered problems, use this sequence for each topic: intuition, definition or formula, a small hand-worked numerical example, a plot or visual diagram, code walkthrough (if applicable), and a summary card.

## 0. Setup

- Extract text from PDFs with `pdftotext -layout input.pdf text.txt`.
- Create a working directory (for example `work/`) and copy `framework/*.py` into it alongside your scene files.
- For local single-frame checks with `uv`, run Manim inside an ephemeral environment: `uv run --with manim ...`.

## 1. Verify the numbers

- Compute every number in Python (`fractions`, `math`, `numpy`) and save the results in `verified_numbers.txt`.
- If you follow a specific hand-calculation sequence, match its intermediate rounded values consistently.

## 2. Write the scenes

- Create one file per topic or section named `s_pNN.py` (for example `s_p01.py`, `s_p02.py`).
- Define a module-level `SCENES = [...]` list in playback order.
- Follow the pedagogy and technical rules in `docs/BRIEF_TEMPLATE.md`. When splitting a large lecture across multiple writers or agents, write the first file as a reference pattern and pass the brief, `common.py`, the reference file, and `verified_numbers.txt` to each writer.
- Route all narration through `self.say(text, *anims, seq=[...])`. Write the text as spoken prose (no LaTeX symbols; write "x bar" instead of `\bar{x}`).

## 3. Local layout check (still frames only, no full video render)

```bash
PS2_CHECK=1 PS2_SNAP=snap_pNN nice -n 10 uv run -q --with manim manim -ql -s --disable_caching \
  --media_dir ../media_pNN s_pNN.py -a 2>&1 | grep -aoE "LAYOUT[^|]*|Error.*"
uv run -q --with pillow python sheet.py snap_pNN SCENE_PREFIX sheets_pNN
```

- Always give each Manim process its own `--media_dir`. Sharing one `media/` folder across parallel runs corrupts the LaTeX cache.
- Inspect the generated 3x3 contact sheets in `sheets_pNN/` by eye to catch overlaps or text that is too small.

## 4. Collect narration and synthesize TTS

```bash
PS2_COLLECT=narr_pNN.jsonl uv run -q --with manim manim -ql -s --disable_caching --media_dir ../m s_pNN.py -a
cat narr_*.jsonl > narr_all.jsonl
CONC=3 MAXCH=900 uv run -q --with edge-tts --with numpy python tts2.py narr_all.jsonl audio durations.json
```

- Default voice in `framework/tts2.py`: `en-US-AndrewMultilingualNeural` at rate `-8%` (24 kHz mono WAV). Clip key is `sha1(text)[:12]`.
- Optional local English TTS alternative (Kokoro `af_heart`, not yet wired into `tts2.py`): see `docs/LESSONS.md`.
- `durations.json` drives timing in `Lecture.say()`: each narrated beat lasts `audio_duration + 0.5` seconds, so speech is never sped up or cut off.

## 5. Render scenes

Three rendering options:

1. **GitHub Actions** (`.github/workflows/render.yml`): manual `workflow_dispatch` trigger that collects narration, synthesizes TTS, balances scenes across parallel runners, renders MP4s plus timeline JSONs, and assembles the final video artifact.
   ```bash
   gh workflow run render.yml -f dir=examples/demo
   gh run watch                      # pick the run that just started
   gh run download <run-id> -n lecture
   ```
   Useful inputs: `files` (only some scene files), `only` (only some scenes), `quality` (`-ql`, `-qm`, `-qh`) and `tts_run` (reuse the narration audio of an earlier run instead of synthesizing it again).
2. **Google Colab** (`framework/make_nb.py`):
   ```bash
   python make_nb.py RENDER.ipynb BATCH_NAME s_p01.py s_p02.py
   ```
   Upload the generated notebook to Google Colab and run the cells in order: dependency install, archive extraction, background `pipeline.py` (collect, TTS, `render_all.py`), status polling, and zip download.
3. **Local parallel render** (`framework/render_all.py`):
   ```bash
   python render_all.py
   ```
   Reads `SCENES` from every `s_p*.py` in the current directory and writes `out/<Scene>.mp4` and `out/<Scene>.json`.

## 6. Assemble the final video

```bash
uv run -q --with numpy python assemble.py out audio FINAL.mp4 Scene1 Scene2 ...
ffprobe -v error -show_streams FINAL.mp4 | grep codec_type
```

- `assemble.py` places each WAV/Opus narration clip at the exact timestamp recorded in `out/<Scene>.json` (frame-accurate sync), muxes with `-c:v copy -c:a aac`, and concatenates all scenes into `FINAL.mp4`.

## 7. Review and iterate

- For long lectures, deliver completed sections as standalone videos first rather than waiting for every section.
- Record technical findings and viewer feedback in `docs/LESSONS.md` and update `framework/` when reusable patterns emerge.
