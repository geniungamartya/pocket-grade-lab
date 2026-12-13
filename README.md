# pocket-grade-lab

Recipe-based color grading for DaVinci Resolve **free** (21.1+).

- **Engine (Python, outside Resolve):** `GradeRecipe` -> per-node `.cube` LUTs.
- **CopyCat:** reference image -> fitted `GradeRecipe` (editable, never a baked LUT).
- **Bridge (Lua, inside Resolve):** reads a manifest, calls `SetLUT` per node. No logic.

Principles: schema-first, immutable recipes, TDD, atomic commits.

## Dev
Uses [Pixi](https://pixi.sh) (`brew install pixi`): it installs Python 3.12 for the project, so the macOS system Python 3.9 is never used.

```
pixi install
pixi run test
```

See `docs/HANDOFF.md` for decisions and next steps.
