# pocket-grade-lab

Recipe-based color grading for DaVinci Resolve **free** (21.1+).

- **Engine (Python, outside Resolve):** `GradeRecipe` -> per-node `.cube` LUTs.
- **CopyCat:** reference image -> fitted `GradeRecipe` (editable, never a baked LUT).
- **Bridge (Lua, inside Resolve):** reads a manifest, calls `SetLUT` per node. No logic.

Principles: schema-first, immutable recipes, TDD, atomic commits.

## Code map

### 1. Modules and who imports whom
Solid arrow = real import today. Dashed = planned, not built yet.

```mermaid
flowchart LR
    subgraph pg["src/pocket_grade"]
        recipe["recipe.py<br/>GradeRecipe · Basic · HueShift<br/>CameraProfile · CopyCatRequest"]
        subgraph drx["drx/ (.drx PowerGrade codec)"]
            container["container.py<br/>DrxDocument"]
            body["body.py<br/>decode_body / encode_body"]
            wire["wire.py<br/>Field · parse / serialize"]
        end
        subgraph lut["lut/ (.cube fallback)"]
            cube["cube.py<br/>Lut3D · parse_cube / format_cube"]
        end
    end

    container --> body
    spike["spike/inspect_drx.py"] --> container
    spike --> wire

    recipe -.->|"planned: recipe -> PowerGrade"| container
    recipe -.->|"planned: recipe -> per-node LUT"| cube
```

- `recipe.py`, `lut/cube.py` and `drx/wire.py` have no project imports: you can read each alone.
- `drx/container.py` is the only module that imports another one (`body.py`).

### 2. How a `.drx` file is read (the 3 layers)
Each layer is lossless: going down and back up gives the same bytes.

```mermaid
flowchart TB
    file[".drx file (XML text)"]
    container["container.py<br/>DrxDocument.read / parse<br/>finds the hex bodies in the XML"]
    body["body.py<br/>decode_body: strip 0x81 + zstd"]
    wire["wire.py<br/>parse: raw bytes -> tuple of Field<br/>(schema-less protobuf)"]
    edit["edit one Field<br/>Field.with_float / with_message"]

    file --> container -->|"raw(i)"| body -->|raw bytes| wire --> edit
    edit -->|serialize| back["raw bytes"] -->|"with_raw(i, raw)<br/>(encode_body inside)"| out["DrxDocument.write -> new .drx"]
```

### 3. Suggested reading order
1. `recipe.py`: the data model; everything else will serve it.
2. `drx/container.py` -> `drx/body.py` -> `drx/wire.py`: top to bottom, same as diagram 2.
3. `lut/cube.py`: the fallback output (`.cube` LUTs).
4. `tests/`: mirrors `src/` one-to-one; read a test next to its module to see the expected behaviour.
5. `spike/inspect_drx.py`: a real use of the drx layers, end to end.

## Dev
Uses [Pixi](https://pixi.sh) (`brew install pixi`): it installs Python 3.12 for the project, so the macOS system Python 3.9 is never used.

```
pixi install
pixi run test
```

See `docs/HANDOFF.md` for decisions and next steps.
