# manim-lecture-pipeline

Narrated lecture videos with [Manim Community](https://www.manim.community/). A scene is written as a
sequence of narrated steps: a sentence or two of narration together with the animations that belong
to it. The pipeline synthesizes the narration with edge-tts, makes every step last as long as its
audio, renders the scenes in parallel on GitHub Actions and puts the voice back at the logged
timestamps.

![Excerpt from the demo lecture](docs/img/demo.gif)

The demo in [`examples/demo`](examples/demo/s_p01.py) is a lesson on binary search: 3 scenes, 23
narrated steps, 4 minutes 23 seconds. The excerpt above is silent and sped up. The full video with
narration, exactly as the workflow produced it, is attached to the
[v0.1.0 release](https://github.com/denizegememetoglu/manim-lecture-pipeline/releases/tag/v0.1.0).

I use this to turn problem sets and lecture notes into study videos before exams. Those lectures are
not in this repository. The largest one so far has 15 scene files, 97 scenes and 224 minutes of video.

## How it works

1. **Collect.** The scenes run once as still frames with `PS2_COLLECT` set, which writes every
   narration string to a JSONL file.
2. **Synthesize.** `tts2.py` sends the strings to edge-tts, several per request, and cuts the audio
   back into one WAV per string at the sentence boundaries. A clip is named after its text
   (`sha1(text)[:12]`) and the clip lengths go to `durations.json`.
3. **Render.** `Lecture.say()` looks up the length of its narration and makes the step last that long
   plus half a second. It also logs when the step started to `timeline/<Scene>.json`. The video is
   rendered without sound.
4. **Assemble.** `assemble.py` places every clip at its logged start time, muxes the track into the
   scene and concatenates the scenes.

The audio drives the timing, so speech is never sped up or cut off. Clips are keyed by their text, so
a rerun that still has the `audio/` folder only synthesizes the sentences that changed. Without a
`durations.json` the step length is estimated from the word count, which means the layout can be
checked before any audio exists.

## A scene

```python
from common import *

SCENES = ["S01_Idea"]


class S01_Idea(Lecture):
    def construct(self):
        self.header("Binary search", "Find a value in a sorted array.")
        tab = Grid([[r"\text{index}", "0", "1", "2", "3", "4"],
                    [r"\text{value}", "3", "8", "12", "19", "25"]], hline=True, vline=True)
        self.place(tab, top=True)
        self.say(
            "Here is a sorted array of five numbers, with the index of every entry written above it.",
            FadeIn(tab),
        )
        box = tab.cell_box(1, 3)
        note = P("One comparison with the middle entry rules out half of the array.", width=9)
        note.next_to(tab, DOWN, buff=0.6)
        self.say(
            "Because the array is sorted, we can jump straight to the middle entry. "
            "Whatever we are looking for, one comparison rules out half of the array.",
            Create(box),
            seq=[Indicate(tab.cell(1, 3)), FadeIn(note)],
        )
```

`say(text, *anims, seq=[...])` is the only way narration enters a scene. The animations in `anims`
start together with the sentence. The items of `seq` are spread over the rest of it, so that terms
appear while they are being read. An item of `seq` can be an animation, a list of animations that
play together, an `.animate` builder, a number (a pause in seconds) or a function that is called on
the spot.

The narration is written the way it is spoken ("n over two", "log base two of n"), without LaTeX or
symbols. A scene file is named `s_pNN.py` and lists its scenes in playback order in `SCENES`.

## Check a lecture without rendering it

A full render is slow, so the scenes are first run as still frames. This needs Manim and its system
packages (Cairo, Pango, ffmpeg and a LaTeX distribution with `dvisvgm`, see the
[Manim installation guide](https://docs.manim.community/en/stable/installation.html)). The commands
below use [uv](https://docs.astral.sh/uv/) to get the Python packages.

```bash
mkdir work && cp framework/*.py examples/demo/s_p01.py work/ && cd work

# every scene as still frames: prints layout warnings, saves one PNG per narrated step to snap/
PS2_CHECK=1 PS2_SNAP=snap uv run --with manim manim -ql -s --disable_caching --media_dir media \
  s_p01.py -a 2>&1 | grep -aoE "LAYOUT[^|]*|Error.*"

# 3x3 contact sheets of those PNGs (the second argument is the prefix of the scene class names)
uv run --with pillow python sheet.py snap D0 sheets
```

No output from the first command means that nothing leaves the frame or runs into the header or the
pinned panel. The check does not see two objects on top of each other or text that is too small.
That is what the contact sheets are for:

![Contact sheet of the demo](docs/img/sheet.jpg)

For the demo this takes about 40 seconds on a laptop.

## Render on GitHub Actions

[`render.yml`](.github/workflows/render.yml) runs the whole pipeline. It is started by hand, from the
Actions tab of your fork or with the GitHub CLI:

```bash
gh workflow run render.yml -f dir=examples/demo
gh run watch
gh run download <run-id> -n lecture      # lecture.mp4
```

There is one TTS job per scene file. The scenes are then balanced over up to 20 render jobs by
narration length, and a last job assembles the video. The demo takes about 7 minutes from start to
finish, most of it spent installing Manim and LaTeX on the runners. Useful inputs:

| Input | Meaning |
|---|---|
| `dir` | lecture directory with the `s_p*.py` files (default `examples/demo`) |
| `files` | only these scene files |
| `only` | only these scenes |
| `quality` | Manim quality flag, `-ql`, `-qm` (default, 720p30) or `-qh` |
| `tts_run` | reuse the narration audio of an earlier run instead of synthesizing it again |

[`docs/WORKFLOW.md`](docs/WORKFLOW.md) has the same steps for a local run and for Google Colab.

## Scenes written by coding agents

The scenes can be written by hand, but the setup is meant for handing that work to LLM coding
agents, one agent per scene file. Three things make that workable:

- [`docs/BRIEF_TEMPLATE.md`](docs/BRIEF_TEMPLATE.md) is the brief that every writer gets. It has the
  pedagogy (intuition before formulas, a formula stays on screen while numbers are substituted into
  it, a summary card at the end) and the technical rules.
- With the layout check and the contact sheets a writer can verify its own file without rendering
  video.
- All text is typeset with LaTeX (`Tex` and `MathTex`), never with system fonts, so a frame looks
  the same on a laptop and on a CI runner.

[`docs/LESSONS.md`](docs/LESSONS.md) is the log of what went wrong in real productions and what was
changed because of it.

## Layout

| Path | Contents |
|---|---|
| `framework/common.py` | `Lecture` scene (`say`, `header`, `pin`, `place`, `clear_work`, layout check), text helpers `T`, `P` and `M`, `Grid` tables, `CodeBlock`, `CodeLine` and `Console`, `summary_card`, `axes_plot`, and helpers for sums and matrix products that are revealed term by term (`running_sum`, `term_seq`, `rowcol_seq`) |
| `framework/tts2.py` | narration synthesis with edge-tts |
| `framework/assemble.py` | puts the narration on the timelines and concatenates the scenes |
| `framework/render_all.py` | renders all scenes of a directory in parallel on one machine |
| `framework/make_nb.py` | packs scene files and framework into a Colab notebook that runs the pipeline |
| `framework/sheet.py` | contact sheets |
| `.github/workflows/render.yml` | the pipeline on GitHub Actions |
| `docs/` | workflow guide, brief for scene writers, lessons |
| `examples/demo/` | the binary search demo |

## Notes

- The voice and the speaking rate are the constants `VOICE` and `RATE` at the top of
  `framework/tts2.py` (default `en-US-AndrewMultilingualNeural` at -8%). edge-tts talks to the online
  text-to-speech service of Microsoft Edge, so this step needs network access and is subject to the
  terms of that service.
- The `PS2_` prefix of the environment variables and the `s_p*.py` file names are leftovers from the
  first lecture, which was a problem set.
- Tested with Manim Community 0.22.1, locally and on the GitHub runners.

## Licence

MIT, see [LICENSE](LICENSE).
