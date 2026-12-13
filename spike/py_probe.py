# Probe: does Python still run from Workspace > Scripts on this Resolve FREE version?
# If you see "PY_PROBE OK" in Workspace > Console (Py3 tab), Python works.
# If nothing happens or you get a "needs Studio" prompt, Python is blocked.
import os, sys, tempfile
p = os.path.join(tempfile.gettempdir(), "pocket_spike", "py_probe.txt")
os.makedirs(os.path.dirname(p), exist_ok=True)
with open(p, "w") as f:
    f.write(f"PY_PROBE OK python={sys.version.split()[0]}\n")
print("PY_PROBE OK ->", p)
