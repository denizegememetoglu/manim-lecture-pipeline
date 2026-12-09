# -*- coding: utf-8 -*-
from common import *

SCENES = ["D01_BinarySearchIdea", "D02_WorkedExample", "D03_CodeWalkthrough"]

ARR = [3, 8, 12, 19, 25, 31, 42, 56, 70]
TARGET = 31

CODE = [
    "def binary_search(arr, target):",
    "    lo, hi = 0, len(arr) - 1",
    "    while lo <= hi:",
    "        mid = (lo + hi) // 2",
    "        if arr[mid] == target:",
    "            return mid",
    "        elif arr[mid] < target:",
    "            lo = mid + 1",
    "        else:",
    "            hi = mid - 1",
    "    return -1",
]


def make_array_grid(fs=30, hb=0.28, vb=0.16):
    idx_row = [r"\text{index}"] + [str(i) for i in range(len(ARR))]
    val_row = [r"\text{value}"] + [str(v) for v in ARR]
    return Grid(
        [idx_row, val_row],
        fs=fs,
        hb=hb,
        vb=vb,
        row_colors=[C_DIM, C_X],
        hline=True,
        vline=True,
        first_col_color=C_DIM,
    )


def make_code_block(raw_lines, fs=22, min_chars=36):
    stripped = [ln.lstrip(" ") for ln in raw_lines]
    cb = CodeBlock(stripped, fs=fs, min_chars=min_chars)
    cw = CodeLine("MMMMMMMMMM", fs=fs).width / 10
    for i, ln in enumerate(raw_lines):
        indent = len(ln) - len(ln.lstrip(" "))
        if indent:
            cb.lines[i].shift(RIGHT * indent * cw)
    return cb


# =====================================================================
class D01_BinarySearchIdea(Lecture):
    def construct(self):
        title = T(r"\textbf{Binary Search}", fs=54, color=C_HEAD)
        sub = T("Finding a target in a sorted array by halving the search range", fs=28)
        VGroup(title, sub).arrange(DOWN, buff=0.35).move_to(ORIGIN)
        self.say(
            "In this short lesson we look at binary search: how the idea works, "
            "a step by step trace on a small array, and the code line by line.",
            Write(title),
            FadeIn(sub, shift=UP * 0.2),
        )
        self.play(FadeOut(VGroup(title, sub)), run_time=0.6)

        self.header("Binary Search: Idea", "Locate a target value inside a sorted array without scanning every entry.")
        tab = make_array_grid(fs=30)
        fit(tab, w=11.8)
        tab.move_to([0, 1.35, 0])
        self.say(
            "Here is a sorted array of nine integers, stored at indices zero through eight. "
            "Notice that the values strictly increase from three on the left to seventy on the right.",
            FadeIn(tab),
        )

        # Contrast with linear scan
        lin_note = P(
            r"\textbf{Linear scan:} check index $0, 1, 2, \dots$ one by one. "
            r"In the worst case this takes $n$ comparisons, or $O(n)$ time.",
            width=11.5,
            fs=26,
        )
        lin_note.next_to(tab, DOWN, buff=0.65)
        boxes = [tab.cell_box(1, c, color=C_R) for c in range(1, len(ARR) + 1)]
        scan_seq = [[FadeIn(boxes[0])]]
        for k in range(1, len(boxes)):
            scan_seq.append([FadeOut(boxes[k - 1]), FadeIn(boxes[k])])
        self.say(
            "If we ignore the sorted order and check entries one by one from left to right, "
            "finding a value near the end takes up to n comparisons.",
            FadeIn(lin_note),
            seq=scan_seq,
        )
        self.play(FadeOut(boxes[-1]), FadeOut(lin_note), run_time=0.5)

        # Key halving insight
        mid_box = tab.cell_box(1, 5, color=C_HEAD)
        mid_lbl = M(r"\text{mid} = 4,\quad \text{arr}[4] = 25", fs=32, color=C_HEAD)
        mid_lbl.next_to(tab, DOWN, buff=0.55)
        self.say(
            "Because the array is sorted, we can do much better. Look straight at the middle element, "
            "index four, which holds twenty five.",
            Create(mid_box),
            FadeIn(mid_lbl),
        )

        dim_left = [tab.cell(r, c).animate.set_opacity(0.25) for r in (0, 1) for c in range(1, 6)]
        idea = P(
            r"Suppose $\text{target} = 31$. Since $25 < 31$ and the array is sorted, "
            r"every element at index $\le 4$ is also $< 31$. We discard the entire left half in \textbf{one} check.",
            width=11.5,
            fs=26,
        )
        idea.next_to(mid_lbl, DOWN, buff=0.35)
        self.say(
            "Suppose we are searching for thirty one. Twenty five is smaller than thirty one, "
            "so every element to its left is also smaller. One comparison eliminates indices zero through four at once.",
            FadeIn(idea),
            seq=[dim_left],
        )
        self.play(FadeOut(VGroup(mid_box, mid_lbl, idea)), run_time=0.5)

        # Logarithmic growth
        chain = M(r"n", r"\to", r"\frac{n}{2}", r"\to", r"\frac{n}{4}", r"\to", r"\cdots", r"\to", r"1", fs=38, color=C_OK)
        chain.next_to(tab, DOWN, buff=0.55)
        bound = M(r"\text{At most } \lfloor \log_2 n \rfloor + 1 \text{ comparisons } = O(\log n)", fs=32, color=C_HEAD)
        bound.next_to(chain, DOWN, buff=0.45)
        scale_note = P(
            r"Example: for $n = 1{,}000{,}000$ sorted items, $\lfloor \log_2(10^6) \rfloor + 1 = 20$ checks at most.",
            width=11.5,
            fs=25,
            color=C_DIM,
            align="center",
        )
        scale_note.next_to(bound, DOWN, buff=0.35)
        self.say(
            "Each comparison cuts the remaining range roughly in half: n, then n over two, then n over four, down to one.",
            seq=[
                [FadeIn(chain[0])],
                [FadeIn(chain[1]), FadeIn(chain[2])],
                [FadeIn(chain[3]), FadeIn(chain[4])],
                [FadeIn(c) for c in chain[5:]],
            ],
        )
        self.say(
            "That takes at most floor of log base two of n plus one comparisons, which is big O of log n. "
            "Even for one million sorted items, twenty checks are always enough.",
            Write(bound),
            FadeIn(scale_note),
        )
        self.clear_work()


# =====================================================================
class D02_WorkedExample(Lecture):
    def construct(self):
        self.header("Binary Search: Worked Example", r"Trace binary search for target $= 31$ on the $9$-element array.")
        self.pin(
            M(r"\text{target} = 31", fs=30, color=C_HEAD),
            M(r"n = 9", fs=28, color=C_X),
            M(r"\text{mid} = \lfloor (\text{lo} + \text{hi}) / 2 \rfloor", fs=22, color=C_W),
            P(r"$\text{arr}[\text{mid}] < \text{target} \Rightarrow \text{lo} = \text{mid} + 1$", width=3.2, fs=20),
            P(r"$\text{arr}[\text{mid}] > \text{target} \Rightarrow \text{hi} = \text{mid} - 1$", width=3.2, fs=20),
            P(r"$\text{arr}[\text{mid}] = \text{target} \Rightarrow \text{return mid}$", width=3.2, fs=20, color=C_OK),
            title="Search state",
        )

        arr_grid = make_array_grid(fs=26, hb=0.22, vb=0.14)
        fit(arr_grid, w=work_width() - 0.5)
        self.place(arr_grid, top=True)
        arr_grid.shift(DOWN * 0.08)

        trace_data = [
            [r"\text{Step}", r"\text{lo}", r"\text{hi}", r"\text{mid}", r"\text{arr}[\text{mid}]", r"\text{Update}"],
            ["1", "0", "8", "4", "25", r"25 < 31 \Rightarrow \text{lo}=5"],
            ["2", "5", "8", "6", "42", r"42 > 31 \Rightarrow \text{hi}=5"],
            ["3", "5", "5", "5", "31", r"31 = 31 \Rightarrow \text{return } 5"],
        ]
        trace = Grid(
            trace_data,
            fs=24,
            hb=0.22,
            vb=0.16,
            col_colors=[C_DIM, C_X, C_B, C_W, C_Y, WHITE],
            hline=True,
            vline=True,
            first_col_color=C_DIM,
        )
        fit(trace, w=work_width() - 0.5, h=2.7)
        trace.next_to(arr_grid, DOWN, buff=0.55).set_x(self.wx(0.5))
        for r in (1, 2, 3):
            hide(*[trace.cell(r, c) for c in range(6)])

        self.say(
            "Now let us trace the algorithm on our nine elements with target equal to thirty one. "
            "On the left we keep the midpoint rule and the three update cases. Below the array is our trace table.",
            FadeIn(arr_grid),
            FadeIn(trace),
        )

        calc_y = WORK_Y0 + 0.65

        # Step 1: lo=0, hi=8 -> mid=4, arr[4]=25 < 31 -> lo=5
        c1 = M(r"\text{mid} = \lfloor (0 + 8)/2 \rfloor = 4,\quad \text{arr}[4] = 25 < 31 \;\Rightarrow\; \text{lo} = 4 + 1 = 5", fs=26)
        fit(c1, w=work_width() - 0.4)
        c1.move_to([self.wx(0.5), calc_y, 0])
        b1 = arr_grid.cell_box(1, 5, color=C_HEAD)
        dim1 = [arr_grid.cell(r, c).animate.set_opacity(0.25) for r in (0, 1) for c in range(1, 6)]
        row1 = [trace.cell(1, c).animate.set_opacity(1) for c in range(6)]
        self.say(
            "Step one. We start with low equal to zero and high equal to eight. "
            "The midpoint is zero plus eight divided by two, which is four. "
            "Entry four is twenty five, smaller than thirty one, so we discard indices zero through four and set low to five.",
            FadeIn(c1),
            Create(b1),
            seq=[dim1, row1],
        )

        # Step 2: lo=5, hi=8 -> mid=6, arr[6]=42 > 31 -> hi=5
        c2 = M(r"\text{mid} = \lfloor (5 + 8)/2 \rfloor = 6,\quad \text{arr}[6] = 42 > 31 \;\Rightarrow\; \text{hi} = 6 - 1 = 5", fs=26)
        fit(c2, w=work_width() - 0.4)
        c2.move_to([self.wx(0.5), calc_y, 0])
        b2 = arr_grid.cell_box(1, 7, color=C_HEAD)
        dim2 = [arr_grid.cell(r, c).animate.set_opacity(0.25) for r in (0, 1) for c in range(7, 10)]
        row2 = [trace.cell(2, c).animate.set_opacity(1) for c in range(6)]
        self.say(
            "Step two. Low is five and high is eight. Five plus eight is thirteen, and integer division by two gives six. "
            "Entry six is forty two, larger than thirty one, so we discard indices six through eight and set high to five.",
            FadeOut(c1),
            FadeOut(b1),
            FadeIn(c2),
            Create(b2),
            seq=[dim2, row2],
        )

        # Step 3: lo=5, hi=5 -> mid=5, arr[5]=31 == 31 -> return 5
        c3 = M(r"\text{mid} = \lfloor (5 + 5)/2 \rfloor = 5,\quad \text{arr}[5] = 31 = 31 \;\Rightarrow\; \text{found at index } 5", fs=26, color=C_OK)
        fit(c3, w=work_width() - 0.4)
        c3.move_to([self.wx(0.5), calc_y, 0])
        b3 = arr_grid.cell_box(1, 6, color=C_OK)
        row3 = [trace.cell(3, c).animate.set_opacity(1) for c in range(6)]
        self.say(
            "Step three. Both low and high equal five, so one element remains. "
            "Mid is five, and entry five equals thirty one. We return index five after just three checks.",
            FadeOut(c2),
            FadeOut(b2),
            FadeIn(c3),
            Create(b3),
            seq=[row3, [Indicate(arr_grid.cell(1, 6), color=C_OK)]],
        )
        self.say(
            "Notice why the loop must keep running when low equals high: "
            "that final single-element range is where we found the answer."
        )
        self.clear_work()


# =====================================================================
class D03_CodeWalkthrough(Lecture):
    def construct(self):
        self.header("Binary Search: Code Walkthrough", "Read the iterative Python implementation line by line.")
        cb = make_code_block(CODE, fs=22, min_chars=36)
        fit(cb, w=6.2, h=5.8)
        cb.move_to([(FULL_X0 + 0.15) + cb.width / 2, (WORK_Y0 + WORK_Y1) / 2, 0])
        self.say(
            "Here is the complete iterative binary search in Python, eleven lines long. "
            "Let us walk through each part and see how it matches our trace.",
            FadeIn(cb),
        )

        expl_x = cb.get_right()[0] + 0.4
        ew = WORK_X1 - expl_x - 0.15
        state = {"box": None, "grp": None}

        def show(idxs, tex, spoken, fs=25):
            target_lines = VGroup(*[cb.lines[i] for i in idxs])
            box = SurroundingRectangle(target_lines, color=C_HEAD, buff=0.06)
            focus = VGroup(*[CodeLine(CODE[i].lstrip(" "), fs=24, color=C_HEAD) for i in idxs])
            focus.arrange(DOWN, buff=0.14, aligned_edge=LEFT)
            fit(focus, w=ew)
            p = P(tex, width=ew, fs=fs)
            fit(p, w=ew, h=4.0)
            grp = VGroup(focus, p).arrange(DOWN, buff=0.35, aligned_edge=LEFT)
            grp.move_to([expl_x + ew / 2, (WORK_Y0 + WORK_Y1) / 2 + 0.2, 0])
            anims = [Create(box), FadeIn(grp)]
            if state["box"] is not None:
                anims += [FadeOut(state["box"]), FadeOut(state["grp"])]
            state["box"], state["grp"] = box, grp
            self.say(spoken, *anims)

        show(
            [0],
            r"Takes a \textbf{sorted} sequence \texttt{arr} and a value \texttt{target} to look up.",
            "Line one defines the function. The caller must pass a sorted array and the target value.",
        )
        show(
            [1],
            r"Initialize inclusive search bounds: \texttt{lo = 0} (first index) and \texttt{hi = len(arr) - 1} (last index).",
            "Line two sets the inclusive bounds low and high to zero and length minus one, covering the whole array.",
        )
        show(
            [2],
            r"Keep searching while the interval $[\text{lo}, \text{hi}]$ is non-empty. Using $<$ instead of $\le$ would skip the single-element case.",
            "Line three loops while low is less than or equal to high. As we saw in step three, the equals sign handles the case where one element remains.",
        )
        show(
            [3],
            r"Integer floor division \texttt{//} computes $\lfloor (\text{lo} + \text{hi}) / 2 \rfloor$, the middle index.",
            "Line four computes the middle index using floor division by two.",
        )
        show(
            [4, 5],
            r"Exact match: return \texttt{mid} immediately.",
            "Lines five and six check for an exact match and return mid right away.",
        )
        show(
            [6, 7],
            r"Middle value is too small, so everything up to \texttt{mid} is ruled out. Move \texttt{lo} to \texttt{mid + 1}.",
            "Lines seven and eight handle a middle value smaller than target. We move low to mid plus one so mid itself is excluded.",
        )
        show(
            [8, 9],
            r"Middle value is too large, so everything from \texttt{mid} onward is ruled out. Move \texttt{hi} to \texttt{mid - 1}.",
            "Lines nine and ten handle the symmetric case where the middle value is larger than target. We move high to mid minus one.",
        )
        show(
            [10],
            r"When $\text{lo} > \text{hi}$, the range is empty and \texttt{target} is not in \texttt{arr}. Return \texttt{-1}.",
            "Line eleven runs only if the loop finishes without a match. Then low has crossed past high, and we return minus one.",
        )

        # Sample output
        self.play(FadeOut(state["box"]), FadeOut(state["grp"]), run_time=0.4)
        cons = Console(
            ["binary_search(arr, 31) -> 5", "binary_search(arr, 20) -> -1"],
            fs=23,
            title="Output",
        )
        fit(cons, w=ew)
        cons.move_to([expl_x + ew / 2, (WORK_Y0 + WORK_Y1) / 2, 0])
        self.say(
            "Testing on our array: searching for thirty one returns index five. "
            "Searching for twenty shrinks the range until low exceeds high, and returns minus one.",
            FadeIn(cons[0]),
            FadeIn(cons[1]),
            seq=[FadeIn(line) for line in cons.body],
        )

        self.clear_work()
        card = summary_card(
            "Remember: Binary Search",
            [
                "TXT:Precondition: input array must be sorted.",
                r"\text{mid} = \lfloor (\text{lo} + \text{hi}) / 2 \rfloor,\qquad \text{loop while } \text{lo} \le \text{hi}",
                r"\text{lo} = \text{mid} + 1 \quad \text{or} \quad \text{hi} = \text{mid} - 1",
                r"\text{Time: } O(\log n),\qquad \text{Extra space: } O(1)",
            ],
            width=9.6,
        )
        self.place(card)
        self.say(
            "To summarize: binary search requires a sorted array, checks the midpoint while low is at most high, "
            "moves past mid on every step, and finishes in logarithmic time with constant extra space.",
            FadeIn(card),
        )
        self.clear_work()
