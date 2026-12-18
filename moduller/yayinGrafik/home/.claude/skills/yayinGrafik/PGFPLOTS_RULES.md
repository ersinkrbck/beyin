# PGFplots Rules (STRICT)

All line graphs MUST be created using PGFplots. These rules are non-negotiable and apply equally to
redrawn figures and to figures created for the first time. Every value below is calibrated for a
consistent look across all papers of a group, so that anything you build from this template renders
identically to the rest of the corpus.

## Template

```latex
\documentclass[tikz]{standalone}
\usepackage{pgfplots}
\pgfplotsset{compat=newest}

\begin{document}
\begin{tikzpicture}

\begin{axis}[
    width=7.5cm,
    height=6cm,
    xlabel={$x$ [unit]},
    ylabel={$y$ [unit]},
    xmin=0, xmax=1,
    ymin=0.0, ymax=1.0,
    grid=both,
    major grid style={line width=0.3pt, gray},
    minor grid style={line width=0.12pt, black!15},
    minor tick num=1,
    legend style={
        at={(0.5,-0.35)},
        anchor=north,
        legend columns=-1,
        draw=none,
        /tikz/every even column/.append style={column sep=0.4cm},
    },
    xtick={0.0, 0.2, 0.4, 0.6, 0.8, 1.0},
    xticklabels={$0.0$, $0.2$, $0.4$, $0.6$, $0.8$, $1.0$},
    ytick={0.0, 0.2, 0.4, 0.6, 0.8, 1.0},
    yticklabels={$0.0$, $0.2$, $0.4$, $0.6$, $0.8$, $1.0$},
    tick align=inside,
    tick pos=left,
    scaled x ticks=false,
    scaled y ticks=false,
]

% Reference / analytical data (black, dashed, 1pt)
\addplot[black, line width=1pt, dashed, domain=0:1] {x^2};
\addlegendentry{Analytical}

% Numerical data (first colour of the order, solid, 0.6pt, NO MARKS)
\addplot[blue, line width=0.6pt]
    table[x=col1, y=col2, col sep=comma] {data.csv};
\addlegendentry{Numerical}

\end{axis}
\end{tikzpicture}
\end{document}
```

## Rules

### 1. Size and layout

1.  **Size:** `width=7.5cm, height=6cm` always. No exceptions.
1a. **Side-by-side panels must have identical PDF heights.** `\includegraphics` aligns baselines, so
    two standalone figures whose legends have different numbers of rows end up with misaligned axis
    frames. Equalize the heights by moving the shorter panel's legend down (a larger axis-to-legend
    gap: make the `at={(0.5,-0.35)}` y-offset more negative) and recompiling until `pdfinfo` reports
    the same page height for every panel of a row.
1b. **Legend text in sentence case:** every legend entry (and every word-only axis label such as
    `Error $[-]$`) starts with a capital letter: `Spectral $512^3$`, `Hexahedral`, `Random`,
    `Adaptive $\Delta t$`, `Other`. Exceptions: entries that start with a math symbol or a number
    (`$128^3$`, `1 rank`) and OpenFOAM keywords / code identifiers (`linear`, `LUST`, `linearUpwind`,
    `backward`, `ddtCorr off`), which keep their exact spelling.

### 2. Legend

2.  **Legend:** ALWAYS outside the plot, below the x-axis, centred, no frame:
    `legend style={at={(0.5,-0.35)}, anchor=north, legend columns=-1, draw=none,
    /tikz/every even column/.append style={column sep=0.4cm}}`. The column separation keeps one
    entry's text from touching the next entry's line sample. `legend columns=-1` (single horizontal
    row) is preferred when the legend fits in the figure width; `legend columns=2` or
    `legend columns=3` are equally acceptable when a single row would overflow. Adjust the `-0.35`
    y-offset if the legend wraps to two or more rows.

### 3. Colour

3.  **Line colours (in order):** `blue`, `red`, `black`, `cyan!80!black`, `magenta!70!black`,
    `green!20!black`, `gray`. Use them in this exact order for data series. Other tints
    (`blue!70!black`, `red!70!black`, etc.) are NOT permitted in body figures.
3a. **One global map per entity.** Fix one colour per entity (scheme, mesh, budget term) and reuse it
    in every figure of the paper, assigning it explicitly per series rather than through the cycle
    list; a variant of an entity keeps its colour and changes its dash pattern (rule 5a). When a
    figure is created from scratch, first check whether the paper already has figures and reuse their
    entity-colour map.
3b. **Colour-vision-safe order.** The order above is chosen for colour-vision safety. The earlier 4th
    and 5th entries, `orange` and `brown`, both collapse onto `red` under deuteranopia and protanopia
    (simulated CIE dE 15 and 16); with cyan and magenta the smallest pairwise distance over normal,
    deuteranopic and protanopic vision rises to 25. Pure `cyan` is separable but too light for a
    0.6 pt line on white (contrast ratio 1.25), hence `cyan!80!black`.

### 4. Line width

4.  **Line width:** `0.6pt` for numerical/data lines. `1pt` for reference, literature, or analytical
    lines. Never use `thick`, `very thick`, `thin`, `ultra thick`, etc.: always an explicit
    `line width=Xpt` value.

### 5. Dash patterns and reference data

5.  **Reference / literature / analytical data:** always `black`, `dashed`, `line width=1pt`. A third
    data series that is also `black` stays distinguishable because it is solid and 0.6 pt.
5a. **A dash pattern must mean something.** Only two meanings are allowed: 1 pt black dashed is the
    reference or a guide line, and a 0.6 pt dash-dot (or densely dotted) is a variant of the series
    with the same colour. Never dash a curve merely to separate two colours: with the palette above
    the colours already separate, and a decorative dash reads as a reference line.

### 6. Markers

6.  **Markers (`mark=`, `only marks`):** forbidden on continuous curves. Markers are permitted ONLY on
    scatter and master-curve plots where each marker represents one independent simulation or one
    independent measurement (for example a master-curve plot where each point is a separate run). In
    that case use `only marks, mark=*, mark size=2.5pt` and apply the standard colour order across
    the markers.

### 7-8. Plot type and font

7.  **No bar graphs** if avoidable. Prefer line plots.
8.  **Font:** do not use `\footnotesize`, `\small`, etc. The class sets the size; do not override it.

### 9-12. Axes and ticks

9.  **Axis limits MUST coincide with the first/last tick.** No hanging whitespace at the right or top.
    If your data peak is 1.72, set `ymax=2.0` and `ytick={0.0, 0.5, 1.0, 1.5, 2.0}`: pick the
    tightest round value above the maximum (and below the minimum).
10. **No axis multipliers.** Never put `x10^4` on an axis. Use proper units (e.g., `10` MPa rather
    than `1` with `x10^7` Pa).
11. **Explicit ticks and tick labels.** Always set both `xtick={...}` and `ytick={...}` lists. To
    control tick-label precision (e.g., to render `1` as `1.00`) write the matching
    `xticklabels={...}` and `yticklabels={...}` lists with each entry wrapped in `$...$` and the
    desired number of decimals, e.g.:
    `ytick={0.50, 0.75, 1.00, 1.25, 1.50}, yticklabels={$0.50$, $0.75$, $1.00$, $1.25$, $1.50$}`.
    The older `/pgf/number format/.cd, fixed, fixed zerofill, precision=N` block remains acceptable
    but is no longer required.
12. **Scientific notation policy depends on the axis mode.**
    *Linear axes:* no scientific notation; use plain floats (`0.05`, not `5e-2`). Always set
    `scaled x ticks=false` and `scaled y ticks=false` (or `scaled ticks=false`).
    *Log axes:* use scientific notation as the default. For residual histories or any log axis whose
    range spans several decades far from unity (e.g., $10^{-7}$ to $10^{0}$), let the ticks render as
    $10^{-7}, 10^{-5}, 10^{-3}, 10^{-1}$ (PGFplots' default on log axes, so do not add
    `log ticks with fixed point`). Only add `log ticks with fixed point` when the log-axis range stays
    within a few decades of unity (roughly $10^{-2}$ to $10^{2}$) and the decimal form
    (`0.01, 0.1, 1, 10, 100`) reads more naturally on the rendered figure.

### 13-14. Labels and grid

13. **Axis labels:** use symbols, NOT words. `$U$ [m/s]` not `Velocity [m/s]`. `$t$ [s]` not
    `Time [s]`. Common symbols: $U$ velocity, $t$ time, $p$ pressure, $T$ temperature, $\alpha$ phase
    fraction. Dimensionless quantities use `[-]`. Units in square brackets. Wrap units in `\mathrm{}`
    when they contain text: `$y$ $\left[\mathrm{mm}\right]$`.
14. **Grid:** `grid=both`, with `major grid style={line width=0.3pt, gray}` and
    `minor grid style={line width=0.12pt, black!15}`. For visually busy log--log plots a lighter minor
    grid (`line width=0.08pt, black!10`) is acceptable. `minor tick num=1` is the default; for
    semi-log axes (linear x, log y) split into `minor x tick num=1, minor y tick num=9`. For log--log
    axes a single minor tick per decade (`minor y tick num=1` or omit) is often visually cleaner than
    the default nine subdivisions.

### 15-17. Files and compilation

15. **Data files:** `.csv` or `.dat`, placed in the same folder as the figure's `.tex`. Use
    `\addplot table[x=col1, y=col2, col sep=comma] {file.csv};`. Use `y expr=\thisrowno{0}` for
    column-index selection. Raw solver output stays untouched; extracted columns go to a separate
    `.csv`.
16. **Compilation:** `pdflatex filename.tex` (or `makeGraph.sh`). Each plot is a standalone document
    compiled separately to PDF.
17. **Standalone document class.** Prefer `\documentclass[tikz]{standalone}` (no border) and
    `\pgfplotsset{compat=newest}`. The older `\documentclass[border=5pt]{standalone}` and
    `\pgfplotsset{compat=1.18}` remain acceptable; do not mix the two forms within a single paper.

## Checklist

- [ ] Size: `width=7.5cm, height=6cm` (NEVER 5cm); side-by-side panels equal PDF height (1a)
- [ ] Legend: outside, below, centred, no frame, `column sep=0.4cm`; `columns=-1`, `2`, or `3`
- [ ] Legend entries and word-only labels in sentence case (1b)
- [ ] Colours: blue, red, black, cyan!80!black, magenta!70!black, green!20!black, gray (in order);
      same entity → same colour across the paper (3a)
- [ ] Line width: 0.6pt data, 1pt reference (no `thick` keyword)
- [ ] Reference/analytical/literature: black, dashed, 1pt; no decorative dashes (5, 5a)
- [ ] No markers on continuous curves (markers permitted on scatter plots only)
- [ ] Explicit `xtick={...}` AND `ytick={...}` lists
- [ ] Explicit `xticklabels={...}` AND `yticklabels={...}` when precision matters
- [ ] Axis limits coincide with first/last tick
- [ ] No axis multipliers; on linear axes no scientific notation (`scaled x/y ticks=false`)
- [ ] On log axes: default $10^{x}$ notation when the range spans several decades far from unity;
      `log ticks with fixed point` only within a few decades of unity
- [ ] Axis labels: symbols only with units in brackets
- [ ] Major grid: `0.3pt, gray`; minor grid: `0.12pt, black!15` (or `0.08pt, black!10` on dense
      log--log plots)
- [ ] Data files in the same folder as the figure's `.tex`
- [ ] `tick align=inside, tick pos=left`
- [ ] `\documentclass[tikz]{standalone}`, `\pgfplotsset{compat=newest}`
