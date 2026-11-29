"""Build the theme stylesheet and static SVG exports, or check them in place."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DESKTOP = ROOT.parent / "clovey" / "desktop_assets"

# The diagonal axes project at 30 degrees. A seven-unit gap keeps the dot
# visually separate from the stem even at 16 px.
MARKS: dict[str, tuple[str, str]] = {
    "waypoint": (
        "Two diagonal rays lead toward the dot of a lowercase i at the projected origin.",
        """<path d="M7 6.57L18 12.92M57 6.57L46 12.92" fill="none" stroke="AXIS" stroke-width="7" stroke-linecap="round"/>
  <rect x="27" y="34.5" width="10" height="23.5" rx="2" fill="GLYPH"/>
  <circle cx="32" cy="21" r="6.75" fill="GLYPH"/>""",
    ),
    "three-rays": (
        "Three open isometric rays frame a dotted lowercase i.",
        """<path d="M9 28.72L20.5 35.36M55 28.72L43.5 35.36M32 43V57" fill="none" stroke="AXIS" stroke-width="7" stroke-linecap="round"/>
  <rect x="27.5" y="24" width="9" height="23" rx="2" fill="GLYPH"/>
  <circle cx="32" cy="11" r="6.5" fill="GLYPH"/>""",
    ),
}


def svg_mark(name: str, glyph_ink: str, axes_ink: str) -> str:
    description, geometry = MARKS[name]
    artwork = geometry.replace("AXIS", axes_ink).replace("GLYPH", glyph_ink)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64" role="img" aria-labelledby="{name}-title {name}-description">
  <title id="{name}-title">cloveY — {name}</title>
  <desc id="{name}-description">{description}</desc>
  {artwork}
</svg>
"""


def stylesheet(colors: dict[str, dict[str, str]], shared: dict[str, dict[str, str]]) -> str:
    base = ["/* Generated from tokens.json by build_assets.py. */", ":root {"]
    for group, tokens in shared.items():
        base.extend(f"  --{group}-{name}: {value};" for name, value in tokens.items())
    base.append("}")
    for theme, tokens in colors.items():
        base.extend(["", f'[data-theme="{theme}"] {{', f"  color-scheme: {theme};"])
        base.extend(f"  --color-{name}: {value};" for name, value in tokens.items())
        base.append("}")
    return "\n".join(base) + "\n"


def luminance(color: str) -> float:
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    red, green, blue = linear
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def check_contrast(theme: str, palette: dict[str, str]) -> list[str]:
    backgrounds = ("canvas", "surface", "raised")
    brand_backgrounds = (*backgrounds, "field-glow")
    groups = (
        (
            "text",
            [(fg, bg) for fg in ("text", "muted", "accent") for bg in brand_backgrounds]
            + [("focus", "surface")],
            4.5,
        ),
        ("accent label", [("on-accent", "accent")], 4.5),
        (
            "checkbox",
            [
                ("control-outline", "surface"),
                ("control-outline", "canvas"),
                ("accent", "surface"),
                ("on-accent", "accent"),
            ],
            3.0,
        ),
        (
            "control",
            [(fg, bg) for fg in ("control-outline", "focus", "accent") for bg in backgrounds],
            3.0,
        ),
        (
            "symbol",
            [(fg, bg) for fg in ("mark-axis", "mark-surface", "text") for bg in brand_backgrounds],
            3.0,
        ),
    )
    errors = []
    for label, pairs, minimum in groups:
        ratios = []
        for fg, bg in pairs:
            darker, lighter = sorted((luminance(palette[fg]), luminance(palette[bg])))
            ratio = (lighter + 0.05) / (darker + 0.05)
            ratios.append(ratio)
            if ratio < minimum:
                errors.append(f"{theme} {fg}/{bg}: {ratio:.2f}:1 is below {minimum:.2f}:1")
        print(f"{theme:5} {label:12} minimum {min(ratios):5.2f}:1  required {minimum:.1f}:1")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true", help="Regenerate the derived files.")
    action.add_argument("--check", action="store_true", help="Verify derived files and contrast.")
    args = parser.parse_args()

    token_source = (ROOT / "tokens.json").read_text(encoding="utf-8")
    tokens = json.loads(token_source)
    colors = tokens.pop("color")
    preview = (ROOT / "preview.html").read_text(encoding="utf-8")
    grid = preview.split('<svg class="field-grid"', 1)[1].split("</svg>", 1)[0]
    grid_paths = grid.split(">", 1)[1].strip()
    exports = {
        ROOT / "tokens.css": stylesheet(colors, tokens),
        DESKTOP / "tokens.json": token_source,
        DESKTOP / "warped-grid.svg": (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 430" '
            'fill="none" stroke="#697489" stroke-width="1.4" stroke-opacity=".36">\n'
            f"  {grid_paths}\n</svg>\n"
        ),
        DESKTOP / "OFL-Inter.txt": (ROOT / "fonts" / "OFL-Inter.txt").read_text(encoding="utf-8"),
    }
    errors = []
    for theme, palette in colors.items():
        errors.extend(check_contrast(theme, palette))
        for name in MARKS:
            base = ROOT / "logos"
            exports[base / f"{name}-color-{theme}.svg"] = svg_mark(
                name, palette["mark-axis"], palette["mark-surface"]
            )
            exports[base / f"{name}-mono-{theme}.svg"] = svg_mark(
                name, palette["text"], palette["text"]
            )
        waypoint = f"waypoint-color-{theme}.svg"
        exports[DESKTOP / waypoint] = exports[ROOT / "logos" / waypoint]
        for icon, geometry, color in (
            ("check", "M3 8l3 3 7-7", palette["on-accent"]),
            ("down", "M4 6l4 4 4-4", palette["text"]),
        ):
            exports[DESKTOP / f"{icon}-{theme}.svg"] = (
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">\n'
                f'  <path d="{geometry}" fill="none" stroke="{color}" stroke-width="2"'
                ' stroke-linecap="round" stroke-linejoin="round"/>\n</svg>\n'
            )
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    for path, expected in exports.items():
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_text(expected, encoding="utf-8", newline="\n")
        elif not path.is_file() or path.read_text(encoding="utf-8") != expected:
            errors.append(f"Regenerate {path.relative_to(ROOT.parent)} with --write.")
    if errors:
        parser.exit(1, "\n".join(errors) + "\n")
    print(f"{len(exports)} generated files {'written' if args.write else 'checked'}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
