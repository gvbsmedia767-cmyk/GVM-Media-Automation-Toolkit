import re
import sys
from pathlib import Path


def verify(path, limit=None):
    blocks = re.split(
        r"\n[ \t]*\n+", Path(path).read_text(encoding="utf-8-sig").strip()
    )
    last = 0
    for i, b in enumerate(blocks, 1):
        lines = b.splitlines()
        if len(lines) < 3 or not lines[0].isdigit() or not "".join(lines[2:]).strip():
            raise ValueError(f"Bad cue {i}")

        def stamp(x):
            m = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})", x.strip())
            if not m:
                raise ValueError(f"Invalid timestamp {i}")
            h, m, s, ms = map(int, m.groups())
            return ((h * 60 + m) * 60 + s) * 1000 + ms

        a, z = map(stamp, lines[1].split("-->"))
        if a < last or z <= a or (limit is not None and z > round(limit * 1000)):
            raise ValueError(f"Overlap or invalid range {i}")
        last = z
    return len(blocks)


if __name__ == "__main__":
    try:
        print(verify(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else None))
    except ValueError as e:
        print(e)
        sys.exit(1)
