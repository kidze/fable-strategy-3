"""A sweep logged with curves gets its walk-forward pick and the average of all variants."""
import json

import numpy as np
import pandas as pd

from lab import config as cfg
from lab import score


def test_log_sweep_with_curves(tmp_path, monkeypatch):
    monkeypatch.setattr(score, "LEDGER", tmp_path / "ledger.jsonl")
    monkeypatch.setattr(cfg, "ROOT", tmp_path)
    monkeypatch.setattr(cfg, "RESULTS", tmp_path / "results")
    idx = pd.date_range("2020-10-01", "2025-12-25", freq="1D", tz="UTC")
    rng = np.random.default_rng(3)
    curves, rows = {}, []
    for k, drift in (("good", 0.0015), ("flat", 0.0), ("bad", -0.001)):
        r = drift + 0.01 * rng.standard_normal(len(idx))
        curves[k] = pd.Series(100_000 * np.cumprod(1 + r), index=idx)
        rows.append({"variant": k, "cagr": drift * 365, "mdd": -0.3, "calmar": drift * 365 / 0.3, "sharpe": drift / 0.01 * 19.1})
    line = score.log_sweep("famx", "s1", pd.DataFrame(rows), what="three drifts", curves=curves)
    assert line["n_variants"] == 3 and abs(line["share_positive"] - 1 / 3) < 1e-9
    wf = line["wf"]
    assert set(wf["picks"]) == {2022, 2023, 2024, 2025}          # needs a year of past before the first pick
    assert set(wf["picks"].values()) == {"good"}
    assert wf["stats"]["cagr"] > wf["average_of_all"]["cagr"]
    saved = json.loads((tmp_path / "ledger.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert saved["kind"] == "sweep" and saved["wf"]["picks"]["2022"] == "good"
    assert (tmp_path / "research" / "famx" / "sweeps").exists()
