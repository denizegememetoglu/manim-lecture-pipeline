# Brief for scene writers: narrated Manim CE lecture video (Manim CE 0.19+)

Use this template as the specification for writing a new lecture or delegating sections to multiple writers. Replace bracketed placeholders before starting.

## Audience and goal

[Describe the viewer's background, assumed prerequisites, target depth, and language here. State explicitly which concepts are already familiar and which must be introduced from scratch.]

Teach in a clear, visual, 3Blue1Brown style: build intuition before formulas, move step by step, and keep the screen uncluttered.

## Files in the working directory

- `source.txt`: source material extracted from notes, slides, or PDF (`pdftotext -layout`).
- `verified_numbers.txt`: Python-verified numbers for every example and calculation.
- `common.py`: shared framework (`Lecture` base class, layout helpers, `Grid`, `CodeBlock`, `Console`, `summary_card`). Read it completely before writing scenes; do not modify it (put lecture-specific helpers in your own scene file).
- `s_p01.py`: reference scene file showing style, density, and layout conventions.
- `sheet.py`: contact-sheet generator for visual inspection of beat snapshots.

## Pedagogy

1. Start with "what are we doing and why?" Before showing algebra or code, explain in plain English what the method solves, why it is needed, and what the goal of the current step is.
2. Start each topic or section with a clear overview or problem-statement scene (full frame, no header or left panel) explaining what is given and what will be built or solved.
3. While working through steps, set `self.header("Section tag", "short prompt text")` and keep key inputs or invariants pinned on the left with `self.pin(...)`. Update the pinned panel when new results become known.
4. Keep formulas visible next to substitutions: write the symbolic formula first, keep it on screen, and show the numerical substitution below or beside it. Never erase a formula before plugging values into it.
5. Show every non-trivial step and state where each substituted value came from. Avoid belaboring trivial arithmetic (such as basic multiplication tables or multiplying by one); focus the viewer's attention on the method, intuition, and non-trivial steps.
6. Use visual diagrams, tables (`Grid`), or plots (`axes_plot` / `Axes`) whenever geometry, growth rates, or data relationships clarify the idea.
7. For code walkthroughs, step through lines systematically: highlight the active line(s) in a `CodeBlock`, display a larger focus copy next to a concise explanation, explain unfamiliar syntax or operators, and show concrete output in a `Console` box.
8. End each topic with a `summary_card` listing the key takeaways, formulas, or edge cases.
9. Keep the tone direct and patient. Never write "clearly", "obviously", "it is easy to see", or "trivially".

## Technical rules

- Use only `Tex` and `MathTex` (through helpers `T`, `P`, `M`) plus `CodeLine`, `CodeBlock`, and `Console` for code. Never use `Text`, `MarkupText`, `Paragraph`, or `Code`, because system fonts differ across machines.
- Route all narration through `self.say(text, *anims, seq=[...])`. The string is passed directly to TTS (default voice in `framework/tts2.py`: `en-US-AndrewMultilingualNeural`). Write text to be spoken aloud: "x bar", "y hat", "n divided by two", "log base two of n". Do not put LaTeX commands or math symbols inside narration strings; use plain ASCII punctuation.
- Keep each `self.say(...)` call to 1 to 5 sentences. The beat lasts exactly `audio_duration + 0.5` seconds: `anims` run at the start of the beat, and `seq` items are spread evenly across the remaining narration time (callables in `seq` run immediately without consuming time).
- Narration strings must be deterministic (no randomness, no timestamps), because clip keys are `sha1(text)[:12]`.
- Call `self.clear_work()` between major steps and `self.place(mob, top=True)` to position anchor formulas at the top of the work area. Keep every mobject inside the work area:
  - With pinned panel: `x` in `[-3.12, 6.95]`, `y` in `[-3.88, 2.62]`.
  - Without pinned panel: `x` in `[-6.95, 6.95]`, `y` in `[-3.88, 2.62]`.
- Keep text readable: prose `fs >= 24`, math `fs >= 28` (compact tables in the left panel may be smaller).
- File naming: `s_pNN.py` starting with `from common import *` and a module-level `SCENES = [...]` list in playback order. Give scene classes a sortable prefix (for example `S01_...` or `D01_...`). Split long sections into separate scenes of at most ~6 to 8 minutes of narration each.
- Mandatory self-check before finishing (run with a dedicated `--media_dir`, low CPU priority, and never use `pkill` or `killall` on shared `manim` processes):
  ```bash
  rm -rf snap_pNN
  PS2_CHECK=1 PS2_SNAP=snap_pNN nice -n 10 uv run -q --with manim manim -ql -s --disable_caching \
    --media_dir ../media_pNN s_pNN.py -a 2>&1 | grep -aoE "LAYOUT[^|]*\|.{0,40}|Error.*|Exception.*" | head -40
  ```
  Resolve every `LAYOUT` warning and error. Then generate and visually inspect contact sheets:
  ```bash
  uv run -q --with pillow python sheet.py snap_pNN SCENE_PREFIX sheets_pNN
  ```
  `PS2_CHECK` only checks frame, header, and panel boundaries; inspect the JPGs by eye for overlapping mobjects or unreadable text. Render full videos on CI or a dedicated render host rather than a CPU-limited laptop.
- Verify every displayed number in Python before writing it into a scene.
- Final handoff note: list of scenes, approximate narration word count per scene, and any unresolved issues.
