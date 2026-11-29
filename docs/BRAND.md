# cloveY visual identity

**Brand spelling: cloveY. Technical names: clovey.** Use the brand spelling in headings and the Inter wordmark. Keep the import, package, repository, directory, commands and URLs lowercase. The SVGs contain
the symbol itself so they can be used at icon sizes without a font.

## Symbol

The mark uses a lowercase `i` and three isometric directions. In complex numbers,
`i` denotes the imaginary unit. In Cartesian vector notation, bold or hatted `i`
denotes the unit vector in the positive `x` direction. The projected diagonals
and upright line recall the three coordinate axes. The name **cloveY** contains
no letter `i`. The visual reference comes from the mathematics used in the project.
All variants share a 64 × 64 viewBox and a transparent background.

| Concept | Design |
| --- | --- |
| **Waypoint · primary** | The dot marks the projected origin. The two diagonal rays lead toward it and the vertical stem continues below. |
| **Three Rays** | An open isometric triad frames the glyph. The diagonal rays flank the stem and the third extends below it. |

Waypoint makes the projected origin the focus. Its two diverging rays and the stem below the dot form a Y, echoing the capital Y in cloveY. Three Rays keeps the diagonals visually separate from the upright. [Design decision](DECISIONS.md#d012-set-the-display-spelling-and-primary-mark).

Use the matching background version of the logo. Leave at least four viewBox
units of clear space outside the SVG, and keep the width and height equal.
The preview shows the small marks at their actual CSS size. All eight active SVGs were
also rasterized at 16 × 16 and 512 × 512 for inspection.

- Dark background. [Color](../design/logos/waypoint-color-dark.svg) · [Monochrome](../design/logos/waypoint-mono-dark.svg).
- Light background. [Color](../design/logos/waypoint-color-light.svg) · [Monochrome](../design/logos/waypoint-mono-light.svg).
- [All variants](../design/logos/) · [Offline design preview](../design/preview.html) · [Raster proofs](../design/icon-scale-proof.png).
- [Archived Axis, Clover, Ribbon and Saddle studies](../design/archive/).

## Themes and typography

The dark theme uses a near-black blue canvas, warm cream for actions and key
values, and fine outlines on slightly brighter panels. The light theme uses
warm paper and ink-blue accents. Teal supports focus, the warped surface and the
grid.

Use the `text` and `muted` roles for text, `accent` for primary emphasis, and
`on-accent` for type inside accent-filled controls. The faint decorative
`outline` is for panels. Use `control-outline` and `focus` to identify interactive
controls and keyboard focus.

Inter Variable 4.1 uses 400 for body text, 600 for labels, and 750–850 for
headings and key values. Use tabular numbers for values that align in columns.
The base text size is 1 rem, with 1.5 line height. Spacing uses a 0.25 rem base.
The token file supplies the shared scale and exact values.
[Tokens](../design/tokens.json) · [Font license](../design/fonts/OFL-Inter.txt).

## Grid and motion

Use a fine bowed coordinate grid in decorative areas. Keep the actual mark static.
In the preview, the grid starts static. The **Animate grid** checkbox starts or
stops a nine-second opacity cycle. System reduced motion keeps the grid still
even if the preview control was previously enabled.

The desktop app uses native Qt controls, the original Waypoint SVGs and the
bundled Inter Variable 4.1 font. Its **Show warped grid** control exposes the
same grid geometry as a static background on Home. The app reads the Windows
animation preference at launch and suppresses Qt menu and combo animations
when Windows requests reduced motion. Text can be enlarged to 200%.

## Verify or regenerate

From the repository root, run the check for generated assets and WCAG 2.2
contrast using Python 3.11 or newer.

```text
python design/build_assets.py --check
```

After editing the design tokens or symbol geometry, use `--write` to regenerate
the CSS and the SVGs. Open [preview.html](../design/preview.html) locally to inspect
both themes. The font, images and styles load from the repository.
