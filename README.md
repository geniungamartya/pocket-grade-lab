# pocket-grade-lab

Recipe-based color grading for DaVinci Resolve **free** (21.1+).

- **Engine (Python, outside Resolve):** `GradeRecipe` -> per-node `.cube` LUTs.
- **CopyCat:** reference image -> fitted `GradeRecipe` (editable, never a baked LUT).
- **Bridge (Lua, inside Resolve):** reads a manifest, calls `SetLUT` per node. No logic.

Principles: schema-first, immutable recipes, TDD, atomic commits.

## Dev
Needs **Python 3.11+** (macOS system Python 3.9 is too old: `brew install python@3.12`).

```
python3.12 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
```

See `docs/HANDOFF.md` for decisions and next steps.
