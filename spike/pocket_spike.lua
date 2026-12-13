--[[
Spike v2 (Lua): what does DaVinci Resolve 21 FREE allow from a script with NO UI?
THROWAWAY CODE. Run once, send the report, delete.

How to run
----------
1. Open a TEST project, 1 clip on the timeline, Color page, playhead on the clip.
   Give the clip 2 serial nodes (Alt/Opt+S). The script WILL change its grade.
2. Copy this file (and py_probe.py) into:
     macOS:   ~/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Scripts/Utility/
     Windows: %APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\
     Linux:   ~/.local/share/DaVinciResolve/Fusion/Scripts/Utility/
3. Optional: export a PowerGrade (Gallery > right-click still > Export > .drx), set DRX_PATH below.
4. Workspace > Scripts > pocket_spike
5. When it ends, look at the FINAL image (decision table in the console), then send me the report file.
]]

local DRX_PATH = ""   -- optional absolute path to a .drx
local LUT_SIZE = 17

local sep = package.config:sub(1, 1)
local tmp = os.getenv("TMPDIR") or os.getenv("TEMP") or "/tmp"
local OUT = tmp .. sep .. "pocket_spike"
if sep == "\\" then os.execute('mkdir "' .. OUT .. '" 2>nul') else os.execute('mkdir -p "' .. OUT .. '"') end

local results = {}
local function record(id, name, status, detail)
  local line = string.format("[%s] %s %s: %s", status, id, name, tostring(detail or ""))
  print(line)
  table.insert(results, line)
end

-- run fn safely; fn returns (detail) or ("SKIP", reason)
local function check(id, name, fn)
  local ok, a, b = pcall(fn)
  if not ok then record(id, name, "FAIL", a); return nil end
  if a == "SKIP" then record(id, name, "SKIP", b); return nil end
  record(id, name, "PASS", a)
  return true
end

local function write_cube(path, gr, gg, gb)
  local f = assert(io.open(path, "w"))
  f:write('TITLE "pocket_spike"\n', "LUT_3D_SIZE ", LUT_SIZE, "\n")
  local n = LUT_SIZE - 1
  for b = 0, n do for g = 0, n do for r = 0, n do
    f:write(string.format("%.6f %.6f %.6f\n",
      math.min(r / n * gr, 1), math.min(g / n * gg, 1), math.min(b / n * gb, 1)))
  end end end
  f:close()
  return path
end

-- ---------- context ----------
local resolve, proj, tl, item, graph

check("01", "Lua runs + Resolve handle", function()
  resolve = (Resolve and Resolve()) or (bmd and bmd.scriptapp("Resolve"))
  assert(resolve, "no Resolve handle")
  return resolve:GetProductName() .. " " .. resolve:GetVersionString()
end)
if not resolve then return end

check("02", "Project / timeline / clip", function()
  proj = resolve:GetProjectManager():GetCurrentProject()
  tl = assert(proj:GetCurrentTimeline(), "no timeline")
  item = assert(tl:GetCurrentVideoItem(), "no clip under playhead")
  return "clip='" .. item:GetName() .. "'"
end)
if not item then return end

check("03", "Source file path", function()
  return item:GetMediaPoolItem():GetClipProperty("File Path")
end)

check("04", "Node graph count + labels", function()
  graph = item:GetNodeGraph()
  assert(graph, "GetNodeGraph returned nil")
  local n = graph:GetNumNodes()
  local labels = {}
  for i = 1, n do labels[#labels + 1] = tostring(graph:GetNodeLabel(i)) end
  return n .. " nodes, labels={" .. table.concat(labels, ",") .. "}"
end)

local function set_lut(i, p)
  if graph then return graph:SetLUT(i, p) end
  return item:SetLUT(i, p)
end

-- ---------- LUT behaviour (the core of the design) ----------
check("05a", "SetLUT node 1, absolute path", function()
  local p = write_cube(OUT .. sep .. "red.cube", 1.0, 0.6, 0.6)
  proj:RefreshLUTList()
  assert(set_lut(1, p), "SetLUT returned false")
  return "ok (API accepted)"
end)

check("05b", "SetLUT node 2", function()
  if (graph and graph:GetNumNodes() or item:GetNumNodes()) < 2 then
    return "SKIP", "add a 2nd serial node and re-run"
  end
  local p = write_cube(OUT .. sep .. "green_n2.cube", 0.8, 1.0, 0.8)
  assert(set_lut(2, p), "SetLUT(2) returned false")
  return "ok (node 2 = GREEN tint LUT)"
end)

-- KEY TEST for option A: same file name, content changes. Does Resolve reload it?
local fixed = OUT .. sep .. "fixed_name.cube"
check("05c", "Same filename, overwrite + RefreshLUTList + SetLUT again", function()
  write_cube(fixed, 1.0, 1.0, 1.0)              -- identity
  proj:RefreshLUTList()
  assert(set_lut(1, fixed), "SetLUT returned false (1st)")
  write_cube(fixed, 0.6, 0.6, 1.0)              -- now blue, SAME name
  proj:RefreshLUTList()
  assert(set_lut(1, fixed), "SetLUT returned false (2nd)")
  return "ok (node 1 file now BLUE, re-set with same name)"
end)

check("05d", "Overwrite only, NO SetLUT call (pure file watch?)", function()
  write_cube(fixed, 1.0, 1.0, 0.5)              -- yellow, no API call
  proj:RefreshLUTList()
  return "ok (node 1 file now YELLOW, refresh only, no SetLUT)"
end)

-- ---------- other API ----------
check("06", "SetCDL node 1", function()
  local ok = item:SetCDL({ NodeIndex = "1", Slope = "1.1 1.0 0.9", Offset = "0 0 0",
                           Power = "1 1 1", Saturation = "0.8" })
  assert(ok, "SetCDL returned false")
  return "LOOK: where do the values show? (Primaries? Log? nowhere?)"
end)

check("07", "Per-clip metadata round-trip", function()
  local mpi = item:GetMediaPoolItem()
  local v = '{"recipe":"spike","exposure":0.5}'
  assert(mpi:SetThirdPartyMetadata("pocket_recipe", v), "set returned false")
  local back = mpi:GetThirdPartyMetadata("pocket_recipe")
  assert(back == v, "read back: " .. tostring(back))
  return "ok"
end)

check("08", "ApplyGradeFromDRX", function()
  if DRX_PATH == "" then return "SKIP", "set DRX_PATH" end
  local ok = graph and graph:ApplyGradeFromDRX(DRX_PATH, 0) or tl:ApplyGradeFromDRX(DRX_PATH, 0, { item })
  assert(ok, "returned false")
  return "ok"
end)

check("09", "Export current frame as still", function()
  local p = OUT .. sep .. "frame.png"
  assert(proj:ExportCurrentFrameAsStill(p), "returned false")
  local f = io.open(p, "r"); local exists = f ~= nil; if f then f:close() end
  return p .. " exists=" .. tostring(exists)
end)

-- ---------- report ----------
local report = OUT .. sep .. "spike_report.txt"
local f = io.open(report, "w")
f:write(table.concat(results, "\n"), "\n")
f:close()
print("Report written to: " .. report)
print([[
LOOK AT THE FINAL IMAGE NOW (node 1 + node 2 together):
  yellow + green  -> RefreshLUTList alone reloads changed files   (best for option A)
  blue + green    -> reload needs SetLUT again with same name     (ok, Lua 'Apply' needed)
  only green      -> Resolve caches by file name                  (use content-hash names)
  no tint at all  -> SetLUT does not work on free                 (option A manual only)
Tip: right-click node 1 > LUT to see which file it points to.]])
print("Also run Workspace > Scripts > py_probe to see if Python still runs on your version.")
