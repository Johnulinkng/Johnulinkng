"""Regenerate both GitHub terminal cards from the 64-column ASCII drawing and its tone map."""
from html import escape
from itertools import groupby
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "assets"


# The tone map follows the character drawing cell for cell, from the darkest
# hair and jacket (0) to the brightest facial highlights (7).
PALETTE = ("#436481", "#557894", "#789ab1", "#99bbcb",
           "#c2d9df", "#d0e6e7", "#e6f4f2", "#f2fffb")
CELL_WIDTH = 3.75
CELL_HEIGHT = 6


def portrait_at(x, y, width, height):
    lines = (ASSETS / "portrait.txt").read_text(encoding="ascii").splitlines()
    tones = (ASSETS / "portrait-tones.txt").read_text(encoding="ascii").splitlines()
    if len(lines) != 50 or len(tones) != len(lines):
        raise ValueError("Expected 50 matching rows of portrait glyphs and tones.")
    rows = []
    for index, (line, shades) in enumerate(zip(lines, tones)):
        if len(line) != len(shades) or len(line) > 64 or not line.isprintable():
            raise ValueError(f"Invalid portrait row {index + 1}.")
        spans = []
        for shade, group in groupby(enumerate(shades), key=lambda cell: cell[1]):
            cells = list(group)
            start = cells[0][0]
            run = line[start:start + len(cells)]
            if shade == " " and run.isspace():
                continue
            if shade not in "01234567" or " " in run:
                raise ValueError(f"Glyphs and tones disagree on row {index + 1}.")
            ink = PALETTE[int(shade)]
            spans.append(
                f'<tspan x="{start * CELL_WIDTH:.2f}" fill="{ink}" '
                f'textLength="{len(run) * CELL_WIDTH:.3f}" lengthAdjust="spacingAndGlyphs">'
                f'{escape(run)}</tspan>'
            )
        if spans:
            rows.append(f'<text y="{(index + .88) * CELL_HEIGHT:.2f}">{"".join(spans)}</text>')
    drawing = "\n".join(rows)
    return f'''<svg x="{x}" y="{y}" width="{width}" height="{height}" viewBox="0 0 240 300" aria-hidden="true">
      <g font-family="Menlo, Consolas, monospace" font-size="6.229" font-weight="700">
{drawing}
      </g>
    </svg>'''


def card(width, height, content):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">Hans · AI engineer</title>
  <desc id="desc">An ASCII portrait of Hans beside his terminal profile. He works on tool-using agents and evaluation.</desc>
  <rect width="{width}" height="{height}" rx="12" fill="#101a23"/>
  <g font-family="Menlo, Consolas, 'DejaVu Sans Mono', monospace" fill="#edf5f4">
{content}
  </g>
</svg>
'''


desktop = f'''
    <text x="28" y="36" font-size="16"><tspan fill="#83ddc8">hans@github</tspan><tspan fill="#beced3">  ~ % neofetch</tspan></text>
    <path d="M0 54H760" stroke="#36464e"/>
    {portrait_at(16, 63, 259, 269)}
    <path d="M291 78V323" stroke="#40515a"/>
    <text x="324" y="134" font-size="60" font-weight="700" letter-spacing="-2">Hans<tspan fill="#87dbc5">.</tspan></text>
    <text x="327" y="172" font-size="29">AI engineer</text>
    <text x="328" y="218" font-size="18" fill="#94c9c0">Focus</text>
    <text x="410" y="218" font-size="18">Agents &amp; evaluation</text>
    <text x="328" y="249" font-size="18" fill="#94c9c0">Stack</text>
    <text x="410" y="249" font-size="18">Python / TypeScript</text>
    <text x="328" y="280" font-size="18" fill="#94c9c0">Tools</text>
    <text x="410" y="280" font-size="18">VS Code / Codex</text>
    <text x="328" y="311" font-size="18" fill="#94c9c0">OS</text>
    <text x="410" y="311" font-size="18">macOS / Darwin</text>
'''
compact = f'''
    <text x="20" y="28" font-size="18"><tspan fill="#83ddc8">hans@github</tspan><tspan fill="#beced3">  ~ % neofetch</tspan></text>
    <path d="M0 43H360" stroke="#36464e"/>
    {portrait_at(53, 48, 250, 213)}
    <path d="M20 265H340" stroke="#40515a"/>
    <text x="20" y="308" font-size="34" font-weight="700" letter-spacing="-1.2">Hans<tspan fill="#87dbc5">.</tspan></text>
    <text x="126" y="307" font-size="21">AI engineer</text>
    <text x="21" y="340" font-size="18" fill="#9bd8cf">Agents &amp; evaluation</text>
'''
(ASSETS / "terminal.svg").write_text(card(760, 345, desktop), encoding="utf-8")
(ASSETS / "terminal-compact.svg").write_text(card(360, 360, compact), encoding="utf-8")
