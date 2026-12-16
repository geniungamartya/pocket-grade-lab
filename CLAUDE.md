# pocket-grade-lab

Recipe-based color grading + "CopyCat" (match a reference image) for
**DaVinci Resolve 21.1+ FREE**. Inspired by Filmmaker Sotoi's Pocket Grade,
but our own design. Read `docs/HANDOFF.md` first: it has all decisions,
findings and the next steps.

## How to work with me (owner's rules)
- **Don't jump to code.** For new work: ask about requirements, show options
  with trade-offs and a recommendation, list test cases/behaviours first.
  Code only after I agree.
- **TDD:** red -> green -> refactor. Show the failing run before implementing.
- **Atomic commits:** one behaviour per commit, conventional prefixes
  (`feat(scope):`, `fix:`, `docs:`, `chore:`, `test:`). Work on a branch,
  merge to `main` when green.
- **Incremental steps**, small and verifiable.
- **Schema-first, immutable data:** Pydantic v2 `frozen=True`, `extra="forbid"`;
  changes return new objects (`with_` / `with_basic`).
- **Communication:** concise, casual, simple English, bullet points,
  step-by-step when explaining. Be direct, no apologies.

## Hard constraints
- Target is Resolve **free** 21.1+: no UIManager panels, probably no Python
  scripting inside Resolve, no DCTL, no external scripting. See HANDOFF.
- Main output route = **generated `.drx` PowerGrades** (imported by hand in
  the Gallery). Fallback = per-node `.cube` LUTs (+ tiny Lua apply script).
- Python never runs inside Resolve. Lua bridge, if used, stays dumb (no logic).
- **Never commit third-party PowerGrades/LUTs** (e.g. CinePrint35 is a paid
  product). Real-file tests read them from `DRX_SAMPLES_DIR`, locally only.
- DRX edits must target a node **by label**: the same param ID appears in
  many nodes (contrast ID is in `con`, `PRE`, `CineonPre`, `Linear Con`).

## Commands
```bash
pixi install                                             # Python 3.12 env (conda-forge) + editable package + pytest
pixi run test                                            # unit tests
DRX_SAMPLES_DIR=/path/to/drx/folder pixi run test-real   # local real-file tests
```

## Layout
- `src/pocket_grade/recipe.py`: `GradeRecipe`, `Basic`, `HueShift`,
  `CameraProfile` (Rec.709, DJI D-Log), `CopyCatRequest`, JSON + versioning +
  `content_hash()`.
- `src/pocket_grade/drx/`: `.drx` codec in 3 layers:
  `container.py` (XML text <-> hex bodies, byte-identical),
  `body.py` (0x81 + zstd <-> raw bytes),
  `wire.py` (lossless schema-less protobuf).
- `src/pocket_grade/lut/`: whole-job LUTs (route A, CapCut):
  `cube.py` (`Lut3D`, .cube I/O, trilinear `apply`), `curves.py`,
  `gamut.py`, `bake.py` (camera -> LogC3/AWG3 -> look), `cli.py`, `preview.py`.
- `spike/`: throwaway Resolve capability probes (Lua + Python).
- `misc/` (gitignored): local sample clips; `out/` (gitignored): baked cubes.
- `docs/`: `HANDOFF.md`, `drx_calibration.md`.
