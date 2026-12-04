"""Regenerate both GitHub terminal cards from the 48-column ASCII drawing."""
from html import escape
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "assets"


def portrait_at(x, y, width, height):
    lines = (ASSETS / "portrait.txt").read_text(encoding="ascii").splitlines()
    columns = 48
    if not lines or any(len(line) > columns or not line.isprintable() for line in lines if line):
        raise ValueError("The portrait must contain printable ASCII lines of at most 48 columns.")
    row_height = 300 / (len(lines) + 1)
    rows = []
    for row, line in enumerate(lines):
        if not line.strip():
            continue
        ink = "#aed2d7"
        if 17 <= row <= 32:  # Bring the brow, eyes and lips forward.
            ink = "#e6f3ee"
        elif row >= 37:
            ink = "#85aeba"
        glyphs = "".join(
            f'<tspan x="{column * 5 + .25:g}">{escape(char)}</tspan>'
            for column, char in enumerate(line) if char != " "
        )
        rows.append(f'<text y="{(row + 1) * row_height:.2f}" fill="{ink}">{glyphs}</text>')
    drawing = "\n".join(rows)
    return f'''<svg x="{x}" y="{y}" width="{width}" height="{height}" viewBox="0 0 240 300" aria-hidden="true">
      <g xml:space="preserve" font-family="Menlo, Consolas, monospace" font-size="8.306" font-weight="700">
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
