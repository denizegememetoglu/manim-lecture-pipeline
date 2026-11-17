# -*- coding: utf-8 -*-
"""Shared framework for narrated Manim CE lecture videos (Manim CE 0.19+).

Every narrated step goes through Lecture.say(text, ...):
  * the visual step lasts exactly (audio duration + PAUSE) seconds,
  * the audio start time is logged to timeline/<Scene>.json so the voice
    can be muxed back frame-accurately after rendering.
Durations come from durations.json (key = sha1(text)[:12]).
"""
from manim import *
import os, json, hashlib, math

HERE = os.path.dirname(os.path.abspath(__file__))
DUR_FILE = os.environ.get("PS2_DUR", os.path.join(HERE, "durations.json"))
try:
    DUR = json.load(open(DUR_FILE))
except Exception:
    DUR = {}
COLLECT = os.environ.get("PS2_COLLECT")          # jsonl path: collect narration
SNAP = os.environ.get("PS2_SNAP")                # dir: save a PNG after every beat
CHECK = os.environ.get("PS2_CHECK")              # print layout warnings
TL_DIR = os.environ.get("PS2_TL", os.path.join(HERE, "timeline"))
PAUSE = 0.5

config.background_color = "#14161c"

# ---------------------------------------------------------------- colours
C_X = "#58C4DD"   # x / x1  (blue)
C_X1 = "#58C4DD"
C_X2 = "#83C167"  # green
C_X3 = "#FF9F43"  # orange
C_Y = "#FFE066"   # yellow
C_R = "#FC6255"   # residual / error (red)
C_W = "#C792EA"   # weights / parameters (purple)
C_B = "#5CD0B3"   # intercept / teal
C_OK = "#83C167"
C_DIM = "#8a8f98"
C_HEAD = "#FFE066"
C_PANEL = "#1d2028"
C_CODE = "#1a1d24"

TEMPLATE = TexTemplate()
TEMPLATE.add_to_preamble(r"""
\usepackage{amssymb}
\usepackage{xcolor}
\usepackage{upquote}
\definecolor{cx}{HTML}{58C4DD}\definecolor{cxa}{HTML}{58C4DD}
\definecolor{cxb}{HTML}{83C167}\definecolor{cxc}{HTML}{FF9F43}
\definecolor{cy}{HTML}{FFE066}\definecolor{cr}{HTML}{FC6255}
\definecolor{cw}{HTML}{C792EA}\definecolor{cb}{HTML}{5CD0B3}
\definecolor{cdim}{HTML}{8a8f98}\definecolor{cok}{HTML}{83C167}
\setlength{\parskip}{3pt}
""")

# ---------------------------------------------------------------- layout
FRAME_X, FRAME_Y = 7.111, 4.0
HEAD_BOT = 2.78                     # header occupies y in [HEAD_BOT, 4]
LEFT_X0, LEFT_X1 = -6.98, -3.30     # pinned left panel
WORK_X0, WORK_X1 = -3.12, 6.95      # work area when the panel is shown
WORK_Y0, WORK_Y1 = -3.88, 2.62
FULL_X0, FULL_X1 = -6.95, 6.95      # work area without panel


def work_center(full=False):
    x0 = FULL_X0 if full else WORK_X0
    return np.array([(x0 + WORK_X1) / 2, (WORK_Y0 + WORK_Y1) / 2, 0.0])


def work_width(full=False):
    return WORK_X1 - (FULL_X0 if full else WORK_X0)


WORK_H = WORK_Y1 - WORK_Y0


# ---------------------------------------------------------------- text helpers
def key_of(text):
    return hashlib.sha1(text.strip().encode("utf-8")).hexdigest()[:12]


def est_dur(text):
    return len(text.split()) / 2.35 + 0.4


def T(s, fs=26, color=WHITE, **kw):
    """One line of prose (LaTeX text mode)."""
    return Tex(s, font_size=fs, color=color, tex_template=TEMPLATE, **kw)


def P(s, width=9.5, fs=26, color=WHITE, align="left"):
    """Wrapped paragraph `width` manim units wide."""
    cm = width / (0.0294 * fs)
    env = {"left": r"\raggedright", "center": r"\centering"}[align]
    return Tex(r"\begin{minipage}{%.3fcm}%s %s\end{minipage}" % (cm, env, s),
               font_size=fs, color=color, tex_template=TEMPLATE)


def M(*s, fs=36, color=WHITE, **kw):
    return MathTex(*s, font_size=fs, color=color, tex_template=TEMPLATE, **kw)


def fit(mob, w=None, h=None):
    """Scale DOWN (never up) so mob fits in w x h."""
    f = 1.0
    if w is not None and mob.width > w:
        f = min(f, w / mob.width)
    if h is not None and mob.height > h:
        f = min(f, h / mob.height)
    if f < 1.0:
        mob.scale(f)
    return mob


def f4(v, d=4):
    s = f"{v:.{d}f}"
    return s.replace("-", "-")


def num(v, d=4):
    """Number string for MathTex (minus sign ok)."""
    return f"{v:.{d}f}"


# ---------------------------------------------------------------- code helpers
_DELIMS = "|!@+;~^`"


def _verb(s):
    for d in _DELIMS:
        if d not in s:
            return r"\verb" + d + s + d
    raise ValueError("no delimiter for " + s)


def CodeLine(*pieces, fs=22, color=WHITE, colors=None):
    """Monospace code line built from pieces (each piece is a submobject)."""
    pieces = [p if p != "" else " " for p in pieces]
    texs = [_verb(p) for p in pieces]
    m = Tex(*texs, font_size=fs, color=color, tex_template=TEMPLATE, arg_separator="")
    if colors:
        for i, c in colors.items():
            m[i].set_color(c)
    return m


class CodeBlock(VGroup):
    """MATLAB listing with line numbers. lines: list of str or list of pieces."""

    def __init__(self, lines, fs=21, start=1, numbers=True, width=None, title=None, min_chars=0, **kw):
        super().__init__(**kw)
        self.fs = fs
        self.lines = VGroup()
        self.nums = VGroup()
        for i, ln in enumerate(lines):
            pieces = ln if isinstance(ln, (list, tuple)) else [ln]
            m = CodeLine(*pieces, fs=fs)
            self.lines.add(m)
        # vertical placement on a fixed baseline grid
        step = fs * 0.0205
        for i, m in enumerate(self.lines):
            m.move_to(ORIGIN, aligned_edge=LEFT)
            m.shift(DOWN * i * step)
        if numbers:
            for i, m in enumerate(self.lines):
                n = Tex(str(start + i), font_size=fs * 0.8, color=C_DIM, tex_template=TEMPLATE)
                n.next_to(m, LEFT, buff=0.3)
                n.set_x(self.lines.get_left()[0] - 0.35, direction=RIGHT)
                self.nums.add(n)
        self.add(self.nums, self.lines)
        cw = CodeLine("MMMMMMMMMM", fs=fs).width / 10
        bw = max(self.width, self.nums.width + 0.35 + min_chars * cw if numbers else min_chars * cw)
        self.bg = RoundedRectangle(corner_radius=0.1, width=bw + 0.45, height=self.height + 0.35,
                             fill_color=C_CODE, fill_opacity=1, stroke_color="#30343d", stroke_width=1.5)
        self.bg.move_to(self).align_to(self, LEFT).shift(LEFT * 0.225)
        self.add_to_back(self.bg)
        if width is not None:
            fit(self, w=width)

    def line(self, i):
        return self.lines[i]

    def scale(self, f, **kw):
        self._sf = getattr(self, "_sf", 1.0) * f
        return super().scale(f, **kw)

    _sf = 1.0


def code_fill(block, i, *pieces, color=WHITE):
    """Create replacement line for blank line i of a CodeBlock."""
    old = block.lines[i]
    m = CodeLine(*pieces, fs=block.fs, color=color)
    m.scale(block._sf)
    m.move_to(old, aligned_edge=LEFT)
    room = block.bg.get_right()[0] - 0.15 - old.get_left()[0]
    if m.width > room:
        m.scale(room / m.width, about_edge=LEFT)
    return m


def Console(lines, fs=21, title="Command Window output"):
    body = VGroup(*[CodeLine(l, fs=fs, color="#E8E8E8") for l in lines])
    step = fs * 0.0205
    for i, m in enumerate(body):
        m.move_to(ORIGIN, aligned_edge=LEFT).shift(DOWN * i * step)
    head = T(title, fs=fs * 0.85, color=C_DIM)
    head.next_to(body, UP, buff=0.18, aligned_edge=LEFT)
    g = VGroup(head, body)
    bg = RoundedRectangle(corner_radius=0.1, width=g.width + 0.45, height=g.height + 0.35,
                          fill_color="#000000", fill_opacity=1, stroke_color=C_OK, stroke_width=1.5)
    bg.move_to(g)
    out = VGroup(bg, head, body)
    out.body = body
    return out


# ---------------------------------------------------------------- tables
class Grid(VGroup):
    """Simple math table. data: list of rows of TeX strings (math mode).
    cells[r][c]; header row 0 drawn with a rule below it when hline=True.
    """

    def __init__(self, data, fs=26, hb=0.32, vb=0.2, col_colors=None, row_colors=None,
                 hline=True, vline=True, first_col_color=C_DIM, line_color="#4a4f5a", **kw):
        super().__init__(**kw)
        nr, nc = len(data), max(len(r) for r in data)
        self.cells = []
        for r, row in enumerate(data):
            cr = []
            for c in range(nc):
                s = row[c] if c < len(row) else ""
                m = MathTex(s if s != "" else r"\,", font_size=fs, tex_template=TEMPLATE)
                if col_colors and c < len(col_colors) and col_colors[c]:
                    m.set_color(col_colors[c])
                if row_colors and r < len(row_colors) and row_colors[r]:
                    m.set_color(row_colors[r])
                if c == 0 and vline and first_col_color:
                    m.set_color(first_col_color)
                cr.append(m)
            self.cells.append(cr)
        colw = [max(self.cells[r][c].width for r in range(nr)) for c in range(nc)]
        rowh = [max(max(self.cells[r][c].height for c in range(nc)), fs * 0.012) for r in range(nr)]
        xs, x = [], 0
        for c in range(nc):
            xs.append(x + colw[c] / 2)
            x += colw[c] + 2 * hb
        ys, y = [], 0
        for r in range(nr):
            ys.append(y - rowh[r] / 2)
            y -= rowh[r] + 2 * vb
        self.entries = VGroup()
        for r in range(nr):
            for c in range(nc):
                self.cells[r][c].move_to([xs[c], ys[r], 0])
                self.entries.add(self.cells[r][c])
        self.add(self.entries)
        W = x - 2 * hb
        self.lines = VGroup()
        left, right = -hb * 0.6, W + hb * 0.6
        top, bot = hb * 0 + vb * 0.5, y + vb * 1.5
        if hline and nr > 1:
            yl = ys[0] - rowh[0] / 2 - vb
            self.lines.add(Line([left, yl, 0], [right, yl, 0], color=line_color, stroke_width=2))
        if vline and nc > 1:
            xl = xs[0] + colw[0] / 2 + hb
            self.lines.add(Line([xl, vb * 0.6, 0], [xl, y + vb * 1.4, 0], color=line_color, stroke_width=2))
        self.add(self.lines)
        self.nr, self.nc = nr, nc
        self._xs, self._ys, self._colw, self._rowh, self._hb, self._vb = xs, ys, colw, rowh, hb, vb
        self.center()

    def cell(self, r, c):
        return self.cells[r][c]

    def row(self, r):
        return VGroup(*self.cells[r])

    def col(self, c, start=0):
        return VGroup(*[self.cells[r][c] for r in range(start, self.nr)])

    def cell_box(self, r, c, color=YELLOW, buff=0.08):
        return SurroundingRectangle(self.cells[r][c], color=color, buff=buff)

    def row_box(self, r, color=YELLOW, buff=0.08):
        return SurroundingRectangle(self.row(r), color=color, buff=buff)

    def col_box(self, c, start=0, color=YELLOW, buff=0.08):
        return SurroundingRectangle(self.col(c, start), color=color, buff=buff)

    def new_cell(self, r, c, s, color=None, fs=None):
        """Replacement MathTex placed at cell (r,c)."""
        old = self.cells[r][c]
        m = MathTex(s, font_size=fs or 26, tex_template=TEMPLATE)
        m.scale(self._scale_factor())
        m.set_color(color or old.get_color())
        m.move_to(old)
        return m

    def _scale_factor(self):
        return getattr(self, "_sf", 1.0)

    def scale(self, f, **kw):
        self._sf = getattr(self, "_sf", 1.0) * f
        return super().scale(f, **kw)


def grid_fs(g):
    return g._scale_factor()


# ---------------------------------------------------------------- the scene
class Lecture(Scene):
    PROBLEM = ""

    def setup(self):
        self.timeline = []
        self.header_grp = None
        self.panel_grp = None
        self._beat = 0

    # ---- narration-synchronised step
    def say(self, text, *anims, seq=None, rt=None, extra=0.0):
        """Speak `text`; play `anims` (simultaneously) and then `seq`
        (list of animations / lists of animations played one after the
        other, spread over the remaining narration time)."""
        text = " ".join(text.split())
        key = key_of(text)
        if COLLECT:
            with open(COLLECT, "a") as fh:
                fh.write(json.dumps({"scene": type(self).__name__, "key": key, "text": text}) + "\n")
        dur = DUR.get(key, est_dur(text))
        total = dur + PAUSE + extra
        self.timeline.append([key, round(self.renderer.time, 4)])
        used = 0.0
        if anims:
            r = rt if rt is not None else min(1.6, max(0.4, total * 0.45))
            r = max(1 / 15, min(r, total))
            self.play(*anims, run_time=r)
            used += r
        if seq:
            avail = max(total - used, 0.3 * len(seq))
            step = avail / len(seq)
            nsteps = max(1, sum(1 for a in seq if not callable(a)))
            step = avail / nsteps
            for a in seq:
                if hasattr(a, "build") and not isinstance(a, Animation):
                    a = a.build()
                if callable(a) and not isinstance(a, Animation):
                    a()
                    continue
                if isinstance(a, (int, float)):
                    self.wait(max(a, 1 / 15)); used += a
                    continue
                aa = a if isinstance(a, (list, tuple)) else [a]
                r = max(1 / 15, min(step * 0.8, 2.2))
                self.play(*aa, run_time=r)
                w = max(0.0, step - r)
                if w > 1 / 30:
                    self.wait(w)
                used += r + w
        rem = total - used
        if rem > 1 / 30:
            self.wait(rem)
        self._after_beat(text)

    def beat(self, *anims, rt=1.0):
        """Silent animation (no narration)."""
        self.play(*anims, run_time=rt)

    def _after_beat(self, text):
        self._beat += 1
        if CHECK:
            self.check_layout(text)
        if SNAP:
            os.makedirs(SNAP, exist_ok=True)
            self.renderer.update_frame(self, ignore_skipping=True)
            img = self.renderer.camera.get_image()
            img.save(os.path.join(SNAP, f"{type(self).__name__}_{self._beat:03d}.png"))

    def check_layout(self, text):
        for m in self.mobjects:
            if getattr(m, "free", False) or m.get_family() == [m] and m.width == 0:
                continue
            if isinstance(m, Rectangle) and m.width > 13:
                continue
            l, r = m.get_left()[0], m.get_right()[0]
            b, t = m.get_bottom()[1], m.get_top()[1]
            tag = f"[{type(self).__name__} beat {self._beat}] {type(m).__name__}"
            if l < -FRAME_X + 0.02 or r > FRAME_X - 0.02 or b < -FRAME_Y + 0.02 or t > FRAME_Y - 0.02:
                print("LAYOUT OFF-FRAME", tag, f"x[{l:.2f},{r:.2f}] y[{b:.2f},{t:.2f}]", "|", text[:60])
            if m is self.header_grp or m is self.panel_grp:
                continue
            if self.header_grp is not None and t > HEAD_BOT + 0.03:
                print("LAYOUT INTO-HEADER", tag, f"top={t:.2f}", "|", text[:60])
            if self.panel_grp is not None and l < LEFT_X1 + 0.03 and t > -FRAME_Y:
                print("LAYOUT INTO-PANEL", tag, f"left={l:.2f}", "|", text[:60])

    # ---- header (active sub-question)
    def header(self, tag, question="", tag_color=C_HEAD, animate=True):
        tg = T(r"\textbf{" + tag + "}", fs=30, color=tag_color)
        tg.to_corner(UL, buff=0.22)
        grp = VGroup(tg)
        if question:
            q = P(question, width=13.4 - tg.width - 0.4, fs=21, color="#d8dbe0")
            fit(q, h=4.0 - HEAD_BOT - 0.22)
            q.next_to(tg, RIGHT, buff=0.35, aligned_edge=UP)
            q.shift(UP * 0.02)
            grp.add(q)
        rule = Line([-6.95, HEAD_BOT, 0], [6.95, HEAD_BOT, 0], color="#3a3f4a", stroke_width=2)
        grp.add(rule)
        grp.free = False
        old = self.header_grp
        self.header_grp = grp
        if old is None:
            if animate:
                self.play(FadeIn(grp, shift=DOWN * 0.15), run_time=0.8)
            else:
                self.add(grp)
        else:
            self.play(FadeOut(old, shift=UP * 0.15), FadeIn(grp, shift=DOWN * 0.15), run_time=0.8)
        return grp

    def drop_header(self):
        if self.header_grp is not None:
            self.play(FadeOut(self.header_grp), run_time=0.5)
            self.header_grp = None

    # ---- left panel (known data)
    def pin(self, *mobs, title=None, animate=True, rt=0.9):
        """Pin data/knowns on the left panel. mobs are arranged vertically."""
        box = RoundedRectangle(corner_radius=0.12, width=LEFT_X1 - LEFT_X0, height=WORK_Y1 - WORK_Y0,
                               fill_color=C_PANEL, fill_opacity=1, stroke_color="#30343d", stroke_width=1.5)
        box.move_to([(LEFT_X0 + LEFT_X1) / 2, (WORK_Y0 + WORK_Y1) / 2, 0])
        content = VGroup()
        if title:
            content.add(T(r"\textbf{" + title + "}", fs=22, color=C_DIM))
        content.add(*mobs)
        content.arrange(DOWN, buff=0.28, aligned_edge=LEFT)
        fit(content, w=box.width - 0.3, h=box.height - 0.3)
        content.move_to(box).align_to(box, UP).shift(DOWN * 0.15)
        grp = VGroup(box, content)
        grp.content = content
        old = self.panel_grp
        self.panel_grp = grp
        if not animate:
            if old is not None:
                self.remove(old)
            self.add(grp)
        elif old is None:
            self.play(FadeIn(grp, shift=RIGHT * 0.2), run_time=rt)
        else:
            self.play(FadeOut(old), FadeIn(grp), run_time=rt)
        return grp

    def unpin(self):
        if self.panel_grp is not None:
            self.play(FadeOut(self.panel_grp), run_time=0.5)
            self.panel_grp = None

    # ---- work area management
    def work_mobs(self):
        keep = {id(self.header_grp), id(self.panel_grp)}
        return [m for m in self.mobjects if id(m) not in keep]

    def clear_work(self, rt=0.6):
        ms = self.work_mobs()
        if ms:
            self.play(*[FadeOut(m) for m in ms], run_time=rt)

    def place(self, mob, full=None, w=None, h=None, at=None, top=False):
        """Fit mob into the work area (centre, or top-aligned)."""
        if full is None:
            full = self.panel_grp is None
        ww = w or (work_width(full) - 0.2)
        hh = h or (WORK_H - 0.2)
        fit(mob, w=ww, h=hh)
        c = work_center(full)
        mob.move_to(c if at is None else at)
        if top:
            mob.set_y(WORK_Y1 - 0.08 - mob.height / 2)
        return mob

    def wx(self, frac=0.5, full=None):
        if full is None:
            full = self.panel_grp is None
        x0 = FULL_X0 if full else WORK_X0
        return x0 + frac * (WORK_X1 - x0)

    def tear_down(self):
        try:
            os.makedirs(TL_DIR, exist_ok=True)
            with open(os.path.join(TL_DIR, type(self).__name__ + ".json"), "w") as fh:
                json.dump({"scene": type(self).__name__, "events": self.timeline,
                           "total": self.renderer.time}, fh)
        except Exception as e:
            print("timeline write failed", e)


# ---------------------------------------------------------------- reusable visuals
def summary_card(title, lines, width=9.0, fs=26):
    """'What to remember' card. lines: list of MathTex / Tex strings
    (strings starting with '$' are treated as Tex prose, others as math)."""
    items = VGroup()
    for s in lines:
        if isinstance(s, Mobject):
            items.add(s)
        elif s.startswith("TXT:"):
            items.add(P(s[4:], width=width - 0.6, fs=fs - 2))
        else:
            items.add(M(s, fs=fs + 4))
    items.arrange(DOWN, buff=0.25, aligned_edge=LEFT)
    head = T(r"\textbf{" + title + "}", fs=fs + 4, color=C_HEAD)
    body = VGroup(head, items).arrange(DOWN, buff=0.3, aligned_edge=LEFT)
    fit(body, w=width - 0.4)
    bg = RoundedRectangle(corner_radius=0.15, width=max(body.width + 0.6, 4), height=body.height + 0.5,
                          fill_color="#20242e", fill_opacity=1, stroke_color=C_HEAD, stroke_width=2)
    bg.move_to(body)
    return VGroup(bg, body)


def running_sum(terms, partials=None, fs=34, color=WHITE, result=None, op="+"):
    """Return (expr, totals, seq): expr is MathTex 't1 + t2 + ... = result',
    totals is a list of MathTex partial totals (placed under expr),
    seq is a list of animation-lists revealing the sum term by term."""
    parts = []
    for i, t in enumerate(terms):
        if i > 0:
            parts.append(op)
        parts.append(t)
    if result is not None:
        parts += ["=", result]
    expr = M(*parts, fs=fs, color=color)
    return expr


def term_seq(expr, n_terms, has_result=True):
    """Reveal 'a + b + c = r' term by term. expr built by running_sum."""
    seq = [[FadeIn(expr[0], shift=UP * 0.1)]]
    for i in range(1, n_terms):
        seq.append([FadeIn(expr[2 * i - 1]), FadeIn(expr[2 * i], shift=UP * 0.1)])
    if has_result:
        seq.append([FadeIn(expr[2 * n_terms - 1]), Write(expr[2 * n_terms])])
    return seq


def total_tracker_seq(expr, partial_values, anchor, fs=28, color=C_Y, d=None, prefix=r"\text{running total} = "):
    """Like term_seq but also shows a live running total below `anchor`.
    partial_values: list of strings (running totals after each term).
    Returns (seq, final_total_mobject_holder)."""
    holder = {"m": None}
    seq = []
    n = len(partial_values)
    for i in range(n):
        piece = [FadeIn(expr[0], shift=UP * 0.1)] if i == 0 else \
            [FadeIn(expr[2 * i - 1]), FadeIn(expr[2 * i], shift=UP * 0.1)]
        newt = M(prefix + partial_values[i], fs=fs, color=color)
        newt.next_to(anchor, DOWN, buff=0.3)
        if holder["m"] is None:
            piece.append(FadeIn(newt))
        else:
            piece.append(Transform(holder["m"], newt))
        if holder["m"] is None:
            holder["m"] = newt
        seq.append(piece)
    seq.append([FadeIn(expr[2 * n - 1]), Write(expr[2 * n])])
    return seq, holder


def axes_plot(x_range, y_range, w=6.0, h=4.0, xlab="x", ylab="y", x_step=None, y_step=None,
              num_fs=20, decimals=False):
    ax = Axes(x_range=list(x_range), y_range=list(y_range), x_length=w, y_length=h,
              tips=False, axis_config={"color": "#9aa0aa", "include_numbers": True,
                                       "font_size": num_fs, "stroke_width": 2},
              )
    xl = MathTex(xlab, font_size=24, tex_template=TEMPLATE).next_to(ax.x_axis, DOWN, buff=0.35)
    xl.align_to(ax.x_axis, RIGHT)
    yl = MathTex(ylab, font_size=24, tex_template=TEMPLATE).next_to(ax.y_axis, UP, buff=0.15)
    g = VGroup(ax, xl, yl)
    g.ax = ax
    return g


def dots_on(ax, xs, ys, color=C_Y, r=0.07):
    return VGroup(*[Dot(ax.c2p(x, y), radius=r, color=color) for x, y in zip(xs, ys)])


def flash_box(mob, color=YELLOW):
    return SurroundingRectangle(mob, color=color, buff=0.07, stroke_width=3)


def statement_layout(title, blocks, width=13.4):
    """Arrange a full problem statement (title + list of mobjects) to fit the
    full frame below y=3.9."""
    t = T(r"\textbf{" + title + "}", fs=34, color=C_HEAD)
    g = VGroup(t, *blocks).arrange(DOWN, buff=0.22, aligned_edge=LEFT)
    fit(g, w=width, h=7.6)
    g.move_to([0, 0, 0]).to_edge(UP, buff=0.2)
    return g


class CellFiller:
    """Fill hidden table cells from a visible calculation line.

        cf = CellFiller(self, anchor_point)
        cell.set_opacity(0)            # hide target cells beforehand
        seq = cf.steps(cell, r"20-40", "-20") + cf.steps(...)
        self.say("...", seq=seq + cf.finish())
    Each call gives: show 'lhs = rhs' at anchor, then fly rhs into the cell.
    """

    def __init__(self, scene, anchor, fs=32, color=WHITE):
        self.scene, self.anchor, self.fs, self.color = scene, anchor, fs, color
        self.cur = None

    def steps(self, cell, lhs, rhs, color=None, fly=True):
        calc = M(lhs, "=", rhs, fs=self.fs, color=self.color)
        calc.move_to(self.anchor)
        if color:
            calc[2].set_color(color)
        prev, self.cur = self.cur, calc
        s1 = [FadeIn(calc, shift=UP * 0.1)] + ([FadeOut(prev)] if prev is not None else [])
        if not fly or cell is None:
            return [s1]
        vis = cell.copy().set_opacity(1)
        s2 = [TransformFromCopy(calc[2], vis)]

        def swap(v=vis, c=cell):
            self.scene.remove(v)
            c.set_opacity(1)
        return [s1, s2, swap]

    def finish(self):
        if self.cur is None:
            return []
        c, self.cur = self.cur, None
        return [[FadeOut(c)]]


def hide(*mobs):
    for m in mobs:
        m.set_opacity(0)
    return mobs


PAIR_COLORS = ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF", "#C77DFF", "#FF9F43", "#5CD0B3", "#F78FB3",
               "#A0E7E5", "#FFB86B"]


def rowcol_seq(row_ents, col_ents, terms, result, anchor, fs=30, width=None, color=WHITE,
               result_color=C_HEAD, show_pairs=True, mid=None):
    """Animate ONE entry of a matrix product, pair by pair.

    row_ents / col_ents: the k-th entries of the row (left matrix) and column
    (right matrix). terms: TeX of each product, e.g. r"20\\cdot 11.2".
    mid: optional list of TeX values of each product (e.g. "224"); if given a
    second line 'v1 + v2 + ... = result' is revealed under the first.
    Returns (seq, calc_group). Pair k gets its own colour on BOTH sides, so you
    can see 1st-with-1st, 2nd-with-2nd ...
    """
    parts = []
    for k, t in enumerate(terms):
        if k:
            parts.append("+")
        parts.append(t)
    if mid is None:
        parts += ["=", result]
    calc = M(*parts, fs=fs, color=color)
    calc.move_to(anchor)
    if width:
        fit(calc, w=width)
    group = VGroup(calc)
    line2 = None
    if mid is not None:
        p2 = []
        for k, t in enumerate(mid):
            if k:
                p2.append("+")
            p2.append(t)
        p2 += ["=", result]
        line2 = M(*p2, fs=fs, color=color)
        line2.next_to(calc, DOWN, buff=0.25)
        if width:
            fit(line2, w=width)
        line2[-1].set_color(result_color)
        group.add(line2)
    else:
        calc[-1].set_color(result_color)
    seq = []
    prev = None
    n = len(terms)
    for k in range(n):
        anims = []
        if show_pairs and k < len(row_ents):
            c = PAIR_COLORS[k % len(PAIR_COLORS)]
            hl = VGroup(SurroundingRectangle(row_ents[k], color=c, buff=0.05, stroke_width=3),
                        SurroundingRectangle(col_ents[k], color=c, buff=0.05, stroke_width=3))
            anims.append(Create(hl))
            if prev is not None:
                anims.append(FadeOut(prev))
            prev = hl
        if k:
            anims.append(FadeIn(calc[2 * k - 1]))
        anims.append(FadeIn(calc[2 * k], shift=UP * 0.1))
        seq.append(anims)
    tail = []
    if prev is not None:
        tail.append(FadeOut(prev))
    if mid is None:
        tail += [FadeIn(calc[-2]), Write(calc[-1])]
        seq.append(tail)
    else:
        seq.append(tail + [FadeIn(line2[0])] if tail else [FadeIn(line2[0])])
        for k in range(1, len(mid)):
            seq.append([FadeIn(line2[2 * k - 1]), FadeIn(line2[2 * k])])
        seq.append([FadeIn(line2[-2]), Write(line2[-1])])
    return seq, group


def det2_visual(a, b, c, d, fs=40, label=None):
    """2x2 matrix with the two diagonals drawn (green = +, red = -).
    Returns VGroup(matrix, plus_line, minus_line) (+label)."""
    m = Matrix([[a, b], [c, d]], h_buff=1.3, v_buff=0.9,
               element_to_mobject=lambda s: MathTex(s, font_size=fs, tex_template=TEMPLATE))
    e = m.get_entries()
    pl = Line(e[0].get_center(), e[3].get_center(), color=C_OK, stroke_width=5).scale(0.7)
    mi = Line(e[1].get_center(), e[2].get_center(), color=C_R, stroke_width=5).scale(0.7)
    g = VGroup(m, pl, mi)
    if label:
        lab = MathTex(label, font_size=fs, tex_template=TEMPLATE).next_to(m, LEFT, buff=0.15)
        g.add(lab)
    g.matrix, g.plus, g.minus = m, pl, mi
    return g
