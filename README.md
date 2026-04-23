# Milestone 7 — Possible Stones

**Skin-swapped stones meet geological noise: forms that could have existed but never did.**

An interactive 3D gallery of 11 deformed, chimeric stone geometries. Each stone carries the visual memory of two real geological origins, but whose form has drifted into an impossible middle ground.

## View the Gallery

**[Open Interactive Gallery](https://maayanmag.github.io/emerging-stones-m7)** — Explore all 11 possible stones on any device (desktop, tablet, mobile).

### Interaction Guide

**Desktop:**
- **Rotate**: Click and drag
- **Zoom**: Scroll wheel
- **Pan**: Right-click and drag

**Mobile / Tablet:**
- **Rotate**: One-finger drag
- **Zoom**: Pinch gesture
- **Pan**: Two-finger drag

## What This Is

Milestone 6 created 11 "mixed stones" by projecting the surface texture of one photogrammetry-scanned stone onto the geometry of another — body of scoria wearing the skin of calcite, for example.

Milestone 7 takes those skin-swapped forms and applies **combined noise deformation** from Milestone 1 to their geometry, while the baked texture warps naturally with the mesh. The result: stones that carry the visual memory of two real geological origins, but whose form has drifted into an impossible middle ground.

## Method

Each M6 mixed stone (GLB with baked color texture on UVs) goes through a 3-layer deformation pipeline:

1. **Geometric deformation** — Subtle twist around Z-axis + bend along X + non-uniform scaling. Shifts the stone's posture.
2. **Fractal noise (fBm)** — 3-octave fractal Brownian motion displacement along vertex normals. Creates medium-scale surface upheaval.
3. **Perlin detail** — Fine-grain Perlin noise adds micro-texture to the surface.

All at **moderate intensity** — the stones remain recognizable as stones, but something is clearly wrong/new about them.

For each of the 11 mixes, 3 candidates are generated with different random seeds. The best candidate is selected automatically based on displacement quality (even distribution, no spike artifacts).

## Input → Output

| # | M6 Mix (Body × Skin) | M7 Output |
|---|----------------------|-----------|
| 01 | Scoria × Calcite | `ps_01_scoria_x_calcite/` |
| 02 | Calcite × Scoria | `ps_02_calcite_x_scoria/` |
| 03 | Kurkar × Flint | `ps_03_kurkar_x_flint/` |
| 04 | Limestone × Patinated Flint | `ps_04_limestone_x_patflint/` |
| 05 | Patinated Flint × Kurkar | `ps_05_patflint_x_kurkar/` |
| 06 | Flint (JLM) × Scoria | `ps_06_flintjlm_x_scoria/` |
| 07 | Flint (Golan) × Calcite | `ps_07_flintgolan_x_calcite/` |
| 08 | Tal Ahmar × Kurkar | `ps_08_talahmar_x_kurkar/` |
| 09 | Scoria × Tal Ahmar | `ps_09_scoria_x_talahmar/` |
| 10 | Calcite × Flint (JLM) | `ps_10_calcite_x_flintjlm/` |
| 11 | Kurkar × Flint (Golan) | `ps_11_kurkar_x_flintgolan/` |

Each output folder contains:
- `possible_stone.obj` + `.mtl` — The deformed mesh
- `color.png` — Baked skin texture (from M6)
- `preview.png` — Cycles render (1920×1080, 3-point lighting)

Top-level: `contact_sheet.png` — Grid overview of all 11 results.

## Running

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background --python milestone_7/possible_stones.py
```

Already-processed stones are skipped automatically (checks for `preview.png`). Delete an output folder to regenerate it.

## Lineage

```
Scanned stones (M4/M5 photogrammetry)
    ↓
M6: Skin swap (body A + texture B via UV bake)
    ↓
M7: Combined noise deformation (geometry warps, texture stretches)
    ↓
"Possible Stones" — geological fiction
```

## Contact Sheet

![Contact Sheet](contact_sheet.png)
