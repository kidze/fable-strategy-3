"""Outside data through the context: nothing before its publication, the newest period wins, late rows never do."""
import pandas as pd
import pytest

from lab import config as cfg
from lab import data as D


def _ts(s):
    return pd.Timestamp(s, tz="UTC")


@pytest.fixture()
def pack(tmp_path, monkeypatch):
    d = tmp_path / "ext" / "p"
    d.mkdir(parents=True)
    rows = [  # period (ts), published (available_at), value
        ("2024-01-01", "2024-01-02 12:00", 1.0),
        ("2024-01-02", "2024-01-03 12:00", 2.0),
        ("2024-01-03", "2024-01-20 12:00", 3.0),      # completed 16 days late
        ("2024-01-04", "2024-01-05 12:00", 4.0),
        ("2024-01-05", "2024-01-06 12:00", 5.0),
        ("2024-01-05", "2024-01-25 12:00", 5.5),      # the same period restated later
        ("2024-01-06", "2024-01-25 12:00", 6.0),      # published in the same batch as the restatement
        ("2026-06-01", "2026-06-02 12:00", 99.0),     # inside the sealed year
    ]
    df = pd.DataFrame({"ts": [_ts(a) for a, _, _ in rows], "available_at": [_ts(b) for _, b, _ in rows],
                       "v": [c for _, _, c in rows], "flow_in_ex_usd": 7.0})
    df.to_parquet(d / "s.parquet")
    monkeypatch.setattr(cfg, "EXT", tmp_path / "ext")
    monkeypatch.setitem(D.BLOCKED_COLUMNS, ("p", "s"), ["flow_in_ex_usd"])
    return d


def test_nothing_before_publication_and_newest_period_wins(pack):
    ctx = D.Ctx()
    t = pd.DatetimeIndex([_ts(x) for x in (
        "2024-01-02 11:59",   # nothing published yet
        "2024-01-02 12:00",   # period 1
        "2024-01-04 00:00",   # period 2 (period 3 is late)
        "2024-01-05 12:00",   # period 4
        "2024-01-10 00:00",   # period 5
        "2024-01-21 00:00",   # period 3 has arrived, but period 5 is newer: still 5
        "2024-01-25 12:00",   # restated 5 and new 6 in one batch: the newest period, 6
        "2025-06-01 00:00",
    )])
    got = ctx.ext_on("p", "s", t, "v")
    assert pd.isna(got.iloc[0])
    assert list(got.iloc[1:]) == [1.0, 2.0, 4.0, 5.0, 5.0, 6.0, 6.0]


def test_restated_value_replaces_from_its_own_publication(pack):
    ctx = D.Ctx(cut="2024-01-25 12:00")
    df = ctx.ext("p", "s")
    assert df.index.max() == _ts("2024-01-25 12:00")
    ctx2 = D.Ctx(cut="2024-01-25 11:55")
    assert ctx2.ext_on("p", "s", pd.DatetimeIndex([_ts("2024-01-25 11:55")]), "v").iloc[0] == 5.0


def test_sealed_year_and_blocked_columns_are_hidden(pack):
    ctx = D.Ctx()
    df = ctx.ext("p", "s")
    assert (df.index <= ctx.H).all() and 99.0 not in set(df["v"])
    assert "flow_in_ex_usd" not in df.columns


def test_max_age_blanks_stale_values(pack):
    ctx = D.Ctx()
    t = pd.DatetimeIndex([_ts("2024-01-10 00:00"), _ts("2024-03-01 00:00")])
    got = ctx.ext_on("p", "s", t, "v", max_age="10D")
    assert got.iloc[0] == 5.0 and pd.isna(got.iloc[1])
