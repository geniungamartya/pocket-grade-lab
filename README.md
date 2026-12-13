# pocket-grade-lab

Recipe-based color grading for DaVinci Resolve **free** (21.1+).

- **Engine (Python, outside Resolve):** `GradeRecipe` -> per-node `.cube` LUTs.
- **CopyCat:** reference image -> fitted `GradeRecipe` (editable, never a baked LUT).
- **Bridge (Lua, inside Resolve):** reads a manifest, calls `SetLUT` per node. No logic.

Principles: schema-first, immutable recipes, TDD, atomic commits.

## Dev
```
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
```
