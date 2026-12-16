# Handoff (from the first cloud session, Dec 2026)

## 1. Goal
Build our own version of the **grading** part of Filmmaker Sotoi's
"Pocket Grade" for **Resolve 21.1+ free**:
- **Sliders** -> a grade (exposure, temp, tint, contrast, highlight, shadow,
  saturation, density, skin tone, hue "shifter").
- **CopyCat** -> pick a reference JPEG/PNG + camera profile + strength ->
  an **editable recipe** -> **real Color-page nodes**.
- Color first. Grain/glow/halation/NR later.
- Cameras v1: **Rec.709** and **DJI D-Log** (open: D-Log or D-Log M?).

## 2. What Pocket Grade does (from 6 TikTok demos)
- Resolve panel (needs Studio 20+), v2.0.x. Sliders + Looks + LUT section.
- Saves state per clip ("Resumed the … grade (read from this clip)").
- CopyCat (beta): reference image, camera brand + log profile, match strength
  70-95 %, "separate facial skin", "protect skin tones" -> ~30-40 s ->
  builds a labelled node tree (HIGHLIGHT, TEMP, BALANCE, SAT, HUE VS, CURVE,
  NR, GLOW, GRAIN). Output is editable params, not a baked LUT.

## 3. Key findings
### Resolve free limits
- UIManager (custom panels) disabled in free since **19.1**: official
  Blackmagic forum staff post. So no panel inside Resolve.
- Python scripting reportedly removed from free in **21.1**; Lua (no UI) may
  still work. **Not verified**: run `spike/`.
- DCTL and external scripting are Studio only.
- `.cube` LUTs and PowerGrades (`.drx`) work in free.

### The .drx format (reverse engineered, works on 66 real files)
```
.drx = XML (Gallery::GyStill …), header comment DbAppVer="18.6.6.0007"
  <Body>hex</Body>  x2 per file
     = 0x81 + one zstd frame (content size set, no checksum)
         = protobuf (no schema). Nodes = top-level field 7 messages:
             field 6 = node label ("con", "Exp", "WB", "Saturation", …)
             params = {1: <param id>, 2: {1: <fixed32 float>}}
             LUT paths and OFX params (e.g. CST inputGamma) as strings
```
- Example: node `con` param id `2248147137` = **contrast** (1.2), sibling
  float 0.428 is probably pivot (to confirm).
- Our codec round-trips all 66 CinePrint35 files **byte-identically** at
  every nesting level.
- Format seen is from 18.6. The owner runs 21.1, so calibration is needed.

## 4. Architecture (agreed)
```
Sliders ─┐
         ├─► GradeRecipe (immutable, single source of truth)
CopyCat ─┘        │
                  ├─► DRX writer  -> PowerGrade with real node values  (MAIN)
                  └─► LUT writer  -> per-node .cube (+ Lua apply)       (FALLBACK)
```
- External app (Python engine + local **web UI**), not a Resolve panel.
- CopyCat = optimization: `θ* = argmin loss(render(θ, frame), ref)` in Oklab
  (v1: mean+std per channel, v2: sliced Wasserstein), downsampled ~256 px,
  scipy. Strength: `θ = θ0 + s·(θ* − θ0)`. Skin mask v1 = YCbCr rules.
  Baselines / oracles: `hahnec/color-matcher` (MKL, Reinhard),
  `dstein64/colortrans`, Resolve's built-in Shot Match.
- Color math: `colour-science` (camera log curves). Working space proposal:
  DaVinci Intermediate / DWG (not decided).

## 5. Repo state (main)
- Recipe schema: done, tested.
- DRX codec (container/body/wire): done, tested (+ local real-file test).
- `docs/drx_calibration.md`: export checklist for the owner.
- `spike/pocket_spike.lua`, `spike/py_probe.py`: not run yet.
- `spike/inspect_drx.py`: read-only DRX probe (node labels + text values).
  In CinePrint files nodes sit under body field 1 -> field 7 ("(top) 1.7.6").
- **Route A, whole-job LUTs for CapCut: done** (`src/pocket_grade/lut/`), see 5b.

## 5b. Route A: whole-job `.cube` LUTs (Dec 2026)
Goal: DJI Osmo Pocket 4P footage -> CinePrint35 look -> Rec.709, one cube per
(stock x profile), for editors like CapCut.

Chain (per 33-pt grid point):
```
D-Log  : D-Log decode -> lin D-Gamut -> matrix -> lin AWG3 -> LogC3 EI800 -> Alexa {stock} OSM.cube
Normal : Rec709 g2.4 decode -> lin Rec709 -> matrix -> AWG3 -> LogC3 EI800 -> Alexa {stock} OSM.cube
```
- CinePrint35 working space = ARRI LogC3 EI800 / AWG3. The zip's "On Set
  Monitoring" LUTs (`OSM - Arri Alexa LogC3/Alexa {160T,250D,500T} OSM.cube`)
  are LogC3 -> look -> Rec.709, plain 33-pt 3D (no shaper).
- Grain/halation/gate weave can't live in a LUT: 16mm vs 35mm = same cube.
- Gamut matrices are derived from primaries (published DJI/ARRI matrices are
  rounded: white drifts ~2e-4, no exact inverse).
- Input clamped to [0,1] before lookup: saturated D-Log corners land far
  outside AWG3 (LogC3 down to -7.6).

Commands (outputs are derived from a paid product: `out/`, `misc/` are gitignored):
```bash
pixi run python -m pocket_grade.lut.cli --osm-dir "<...>/OSM - Arri Alexa LogC3" --out out
pixi run python -m pocket_grade.lut.preview --clips misc --luts out --out misc/preview
```
Preview = ffmpeg `lut3d` (trilinear), one PNG per clip: before | 160T | 250D | 500T.
Profile comes from the DJI tag `com.dji.camera.ColorGammaSxS`
(`D-Log` / `Rec.709`); no tag (iPhone SDR) = Normal.

Status / known gaps:
- **D-Log**: looks right on real clips (mid grey lands on CinePrint's grey).
- **Normal**: darker, highlights cap at ~0.75. CinePrint's own Rec709
  PowerGrade `ToLogC` CST has **Inverse OOTF on** and `satMax 1.2`; we don't
  model that. Owner decided: **leave it**, fix by hand in the editor / lower
  LUT strength. Exact fix if ever needed: export a 33-pt LUT of that CST from
  Resolve (Generate LUT) and use it as the Normal -> LogC3 stage.
- **D-Log 2**: skipped (no public curve; option: port DJI's D-Log2 DCTL).
- **Not verified**: CapCut's range handling (video vs full) and interpolation.
  ffmpeg/Resolve scale video range to 0..1 before the LUT; D-Log previews
  suggest that's right.

## 6. Waiting on the owner (Mac, Resolve 21.1 free)
1. **Import test** of `TEST_A_reencoded.drx` (only re-compressed) and
   `TEST_B_contrast_1.5.drx` (`con` contrast 1.2 -> 1.5; `PRE` must stay
   0.750). These were made from CinePrint35 and are **not** in the repo.
   - A ✅ B ✅ -> DRX route confirmed.
   - A ❌ -> match Resolve's zstd params / prefix.
   - A ✅ B ❌ -> value lives elsewhere or there is a checksum.
2. **Calibration exports**: `docs/drx_calibration.md` (15 files).
3. **Spike**: `pocket_spike.lua` final image colour + `spike_report.txt`
   (`open "$TMPDIR/pocket_spike"`), and whether `py_probe` prints
   `PY_PROBE OK`.

## 7. Next steps (in order)
5. **Node editor**: find node by label, set a control by name
   (`set(node="con", control="contrast", value=1.5)`), using the calibration
   map. Tests first: only the target node changes; others byte-identical.
6. **Engine**: `render(recipe, pixels)` for Rec.709 + DJI D-Log; per-node ops.
7. **Recipe -> DRX** via our own template node tree (built in Resolve by the
   owner, exported, committed: it is ours, not CinePrint).
8. **CopyCat v1** -> recipe -> DRX.
9. **Web UI** (sliders + CopyCat + preview).
Later: MCP wrapper so an AI agent can grade (DRX route works on free).

## 8. Open questions
- DJI: answered: **Osmo Pocket 4P**, profiles Normal, D-Log (D-Log 2 later).
- Working space: DaVinci Intermediate/DWG vs ACEScct.

## 9. References
- Blackmagic forum: UIManager disabled in free 19.1
  https://forum.blackmagicdesign.com/viewtopic.php?t=213158
- X-Raym Resolve scripting API docs https://extremraym.com/cloud/resolve-scripting-doc/
- https://github.com/hahnec/color-matcher , https://github.com/dstein64/colortrans
- Resolve MCP servers (Studio): https://github.com/samuelgursky/davinci-resolve-mcp
