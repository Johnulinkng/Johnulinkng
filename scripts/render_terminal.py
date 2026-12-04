"""Regenerate both GitHub card sizes from the shared, editable ASCII portrait SVG."""
from pathlib import Path
from xml.etree import ElementTree as ET


ASSETS = Path(__file__).resolve().parents[1] / "assets"
NS = "{http://www.w3.org/2000/svg}"
ET.register_namespace("", NS[1:-1])


def portrait_at(x, y, width, height):
    portrait = ET.parse(ASSETS / "portrait.svg").getroot()
    portrait.attrib.update({
        "x": str(x), "y": str(y), "width": str(width), "height": str(height),
        "aria-hidden": "true",
    })
    for attribute in ("role", "aria-label", "aria-labelledby"):
        portrait.attrib.pop(attribute, None)
    for child in list(portrait):
        if child.tag in (NS + "title", NS + "desc"):
            portrait.remove(child)
    return ET.tostring(portrait, encoding="unicode")


def card(width, height, content):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">Hans · AI engineer</title>
  <desc id="desc">A two-tone character portrait of Hans beside his terminal profile. He works on tool-using agents and evaluation.</desc>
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
