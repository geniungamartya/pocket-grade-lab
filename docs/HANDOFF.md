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
- DJI: **D-Log or D-Log M**? Which camera/drone?
- Working space: DaVinci Intermediate/DWG vs ACEScct.

## 9. References
- Blackmagic forum: UIManager disabled in free 19.1
  https://forum.blackmagicdesign.com/viewtopic.php?t=213158
- X-Raym Resolve scripting API docs https://extremraym.com/cloud/resolve-scripting-doc/
- https://github.com/hahnec/color-matcher , https://github.com/dstein64/colortrans
- Resolve MCP servers (Studio): https://github.com/samuelgursky/davinci-resolve-mcp
