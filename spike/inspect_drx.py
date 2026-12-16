"""Throwaway probe: list nodes (in order) and every text value in a .drx.

Read-only. Use it to see what input space a PowerGrade expects, e.g. a CST
node's input gamut/gamma, or a LUT path in the first node.

    python spike/inspect_drx.py "$DRX_SAMPLES_DIR"/CinePrint35*.drx > drx_dump.txt

Never commit the output if it comes from a paid PowerGrade.
"""

from __future__ import annotations

import sys
from pathlib import Path

from pocket_grade.drx.container import DrxDocument
from pocket_grade.drx.wire import LEN, WireError, parse

NODE_FIELD, LABEL_FIELD = 7, 6


def _text(b: bytes) -> str | None:
    """b as text if it looks like a human string, else None."""
    if len(b) < 2:
        return None
    try:
        s = b.decode("utf-8")
    except UnicodeDecodeError:
        return None
    printable = sum(ch.isprintable() for ch in s)
    return s if printable == len(s) else None


def _strings(buf: bytes, path: str = "", depth: int = 0) -> list[tuple[str, str]]:
    """All (field path, text) pairs nested anywhere in buf."""
    out: list[tuple[str, str]] = []
    try:
        fields = parse(buf)
    except WireError:
        return out
    for f in fields:
        if f.wire_type != LEN:
            continue
        p = f"{path}.{f.number}" if path else str(f.number)
        s = _text(f.value)
        if s is not None:
            out.append((p, s))
        elif depth < 32:
            out += _strings(f.value, p, depth + 1)
    return out


def dump(path: Path) -> None:
    doc = DrxDocument.read(path)
    print(f"=== {path.name}  (DbAppVer={doc.app_version}, bodies={doc.body_count})")
    for i in range(doc.body_count):
        raw = doc.raw(i)
        nodes = [f for f in parse(raw) if f.number == NODE_FIELD and f.wire_type == LEN]
        print(f"--- body {i}: {len(nodes)} nodes")
        for n, node in enumerate(nodes):
            strs = _strings(node.value)
            label = next((s for p, s in strs if p == str(LABEL_FIELD)), "?")
            print(f"  [{n:02d}] {label}")
            for p, s in strs:
                if p != str(LABEL_FIELD):
                    print(f"        {p}: {s!r}")
        top = [(p, s) for p, s in _strings(raw) if not p.startswith(f"{NODE_FIELD}")]
        for p, s in top:
            print(f"  (top) {p}: {s!r}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for arg in sys.argv[1:]:
        dump(Path(arg))
