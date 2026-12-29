# HairToolforS3DP

## December 17, 2026

Use this folder to keep the hair tool project separate from the other plugins.

## Project direction

We're pivoting toward creating our own individual, standalone hair tool for
Adobe S3DP.

The goal is an all-around human hair workflow capable of drawing:

- Scalp hair
- Flyaway and stray strands
- Straight, wavy, and curled bunches
- Facial hair as either individual strands or bunched hair
- Eyebrows
- Eyelashes
- Multiple visual styles and grooming patterns for each category

The first implementation should focus only on human hair. Animal fur may be
added after the human workflow is proven.

## Initial workflow direction

The artist should start by selecting a hair category, choosing a style preset,
and drawing directly on a character surface. The tool should produce editable
3D hair geometry in real time, rather than relying on one fixed exported result.

Recommended MVP drawing primitives:

1. Individual strand brushes for flyaways and fine detail
2. Bunch/tuft brushes for straight, wavy, and curled hair
3. Facial hair brushes for mustache, beard, sideburn, and related patterns
4. Dedicated eyebrow brushes
5. Dedicated eyelash brushes

## MVP decisions

- Curves are the first editable grooming primitive.
- The MVP will prove one brush-driven human hair bunch workflow before adding
  category-specific brushes.
- The first preset set is straight, wavy, and curled.
- Painter-independent grooming models and geometry generation come before
  Painter-specific viewport adapters.
- Painter SDK details remain to be verified against the installed version:
  plugin lifecycle, viewport input, surface hit-testing, custom 3D rendering,
  project persistence hooks, and undo integration.

## Output workflow

Scope decision: the tool is for animators and previs and stays inside
Substance 3D Painter. Maya, XGen, RenderMan curve and USD curve export are out
of scope.

Painter's Python API cannot read strokes or the viewport, so the plugin
supplies the hair look and Painter does the painting:

1. **Brush alpha** (Stamp option)
   - Tapered lock: a rounded-profile alpha of the current bunch and flyaways,
     for freehand dabs.
   - Seamless strip: no taper, for continuous lines with Painter's Path tool.
     Painter centres each stamp on a path point, so the strands fill only a
     middle window of the stamp (sized by Length) with soft ends; a short
     window starts the stroke near the first point. Keep Spacing below the
     window size so stamps join.
   - Brush Follow Path and Angle handle rotation; Spacing sets how stamps
     overlap along a path.

2. **Hair layer**
   - A fill layer with a black mask and uniform Base Color, Roughness (from
     shine and dryness) and Height. Painter derives the normal from height.
   - The artist paints the mask with the alpha to reveal the hair.

Possible later work: mesh-card hair for real-time engines.

## MVP acceptance criteria

- Select a category and Straight, Wavy, or Curled.
- Update length, thickness, taper, density, flyaways, and curl.
- Preview the groom and send it to Painter as a brush alpha.
- Create a hair layer with color, roughness, and height ready to paint.
- Save and load grooms as JSON.

## Implementation status

- [x] Project direction and MVP scope recorded
- [x] Groom data model scaffolded
- [x] Straight, wavy, and curled strand generator scaffolded
- [x] Generator tests passing
- [x] Dock UI scaffold
- [x] Dock-native Human Hair panel with logo quick button in the dock location
- [x] Painter lifecycle entry module scaffold
- [x] Offline groom preview
- [x] JSON groom save/load
- [x] Local Painter plugin installer
- [x] Correct Painter plugin directory: Documents/Adobe/Adobe Substance 3D Painter/python/plugins
- [x] In-app Painter smoke test: plugin discovery and dock launch
- [x] Flyaways (0 to 50), hair color presets, shine, dryness, height depth
- [x] Brush alpha sent to Painter (tapered lock and seamless strip stamps)
- [x] Reset Groom button restores default settings
- [x] Flyaways follow the strands by default (same thickness and taper, start at the root); unticking Follow unlocks their own length, thickness, taper, split ends, broken hairs, start, and spread
- [x] Split ends (forked tips) and broken hairs (snapped, blunt end with a kink); snapped hairs never split
- [x] Hair layer with mask, color, roughness, and height
- [x] Category presets (Scalp, Flyaway, Facial Hair, Eyebrow, Eyelash) fill in Length, Thickness, Taper, Density, and Style as starting points
- [ ] Choose a license and add a LICENSE file before the GitHub port
- [ ] Real Substance Painter 3D viewport adapter (public API not present in installed SDK)
- [x] Persistence
