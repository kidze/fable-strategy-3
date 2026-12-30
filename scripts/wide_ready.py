"""Mark the wide store as READY (built, audited, repaired): writes data/panels_wide/READY with the sha256 of
every file, so a later change of the store can be seen.

    python scripts/wide_ready.py            # write READY (refuses if it exists)
    python scripts/wide_ready.py --verify   # compare the files with the hashes in READY
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

STORE = Path(__file__).resolve().parents[1] / "data" / "panels_wide"
FILES = ["ts.npy", "open.npy", "high.npy", "low.npy", "close.npy", "volume.npy", "valid.npy", "funding.npy", "fundset.npy", "meta.json"]


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            b = f.read(1 << 24)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main() -> None:
    ready = STORE / "READY"
    now = {name: sha(STORE / name) for name in FILES}
    if "--verify" in sys.argv:
        was = json.loads(ready.read_text(encoding="utf-8"))["sha256"]
        bad = [n for n in FILES if was.get(n) != now[n]]
        print("unchanged" if not bad else "CHANGED: " + ", ".join(bad))
        sys.exit(1 if bad else 0)
    if ready.exists():
        sys.exit("READY exists already; the store must not change after it")
    note = " ".join(a for a in sys.argv[1:] if not a.startswith("--"))
    ready.write_text(json.dumps({"ready_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                 "note": note, "sha256": now}, indent=1), encoding="utf-8")
    print("READY written;", len(FILES), "files hashed")


if __name__ == "__main__":
    main()
