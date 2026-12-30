"""Validate an outside-data pack against docs/EXT_CONTRACT.md.

    python -m lab.ext_check <pack> [<pack> ...]      (no argument = every pack)

Prints one line per series and exits 1 if any series breaks the contract.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "ext"

REQUIRED_MANIFEST = ["file", "description", "source_url", "freq", "availability_rule", "revisable"]


def check_file(path: Path) -> tuple[list[str], str]:
    errs: list[str] = []
    try:
        df = pd.read_parquet(path)
    except Exception as e:  # noqa: BLE001
        return [f"unreadable: {e!r}"], ""
    for col in ("ts", "available_at"):
        if col not in df.columns:
            errs.append(f"missing column {col}")
            return errs, ""
        if not isinstance(df[col].dtype, pd.DatetimeTZDtype) or str(df[col].dt.tz) != "UTC":
            errs.append(f"{col} is not tz-aware UTC ({df[col].dtype})")
            return errs, ""
    if len(df) == 0:
        return ["empty"], ""
    if not df["ts"].is_monotonic_increasing:
        errs.append("ts not sorted")
    if df["ts"].duplicated().any():
        errs.append(f"{int(df['ts'].duplicated().sum())} duplicate ts")
    early = int((df["available_at"] <= df["ts"]).sum())
    if early:
        errs.append(f"{early} rows with available_at <= ts")
    if not df["available_at"].is_monotonic_increasing:
        # allowed (late releases) but worth a note: the loader sorts on available_at anyway
        pass
    vals = [c for c in df.columns if c not in ("ts", "available_at")]
    if not vals:
        errs.append("no value columns")
    else:
        num = df[vals].select_dtypes("number")
        if len(num.columns) and num.isna().all(axis=1).any():
            errs.append(f"{int(num.isna().all(axis=1).sum())} all-NaN rows")
    lag = (df["available_at"] - df["ts"]).median()
    info = (f"{len(df):>8,} rows  {df['ts'].iloc[0]:%Y-%m-%d} -> {df['ts'].iloc[-1]:%Y-%m-%d %H:%M}"
            f"  median lag {lag}  cols={','.join(vals)[:70]}")
    return errs, info


def check_pack(pack: str) -> int:
    d = EXT / pack
    bad = 0
    if not d.is_dir():
        print(f"[{pack}] MISSING folder {d}")
        return 1
    man_path = d / "MANIFEST.json"
    manifest = {}
    if man_path.exists():
        try:
            manifest = json.loads(man_path.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"[{pack}] MANIFEST unreadable: {e!r}")
            bad += 1
    else:
        print(f"[{pack}] MANIFEST.json missing")
        bad += 1
    files = sorted(d.glob("*.parquet"))
    for f in files:
        errs, info = check_file(f)
        name = f.stem
        entry = manifest.get(name)
        if entry is None:
            errs.append("no MANIFEST entry")
        else:
            miss = [k for k in REQUIRED_MANIFEST if k not in entry]
            if miss:
                errs.append(f"MANIFEST lacks {miss}")
        flag = "OK  " if not errs else "FAIL"
        print(f"[{pack}] {flag} {name:<34} {info}" + (f"   !! {'; '.join(errs)}" if errs else ""))
        bad += bool(errs)
    for name in manifest:
        if isinstance(manifest[name], dict) and "file" in manifest[name] and not (d / manifest[name]["file"]).exists():
            print(f"[{pack}] FAIL {name}: MANIFEST names a file that does not exist")
            bad += 1
    print(f"[{pack}] {len(files)} series, {bad} problem(s)")
    return bad


def main() -> None:
    packs = sys.argv[1:] or sorted(p.name for p in EXT.iterdir() if p.is_dir())
    bad = sum(check_pack(p) for p in packs)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
