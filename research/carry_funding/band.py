import sys
sys.path.insert(0, r"C:\fable-strategy-3\research\carry_funding")
import sweep_carry as s
v = []
for coins, name in [(None, "all7"), (["btc", "eth"], "btc_eth")]:
    for band in [0.0, 0.05, 0.10, 0.20, 0.35, 0.60]:
        kw = dict(days=1, enter=-9.0, exit_=-99.0, band=band)
        if coins: kw["coins"] = coins
        v.append((f"{name}_band{int(band*100)}", kw))
s.run("carry_band_v4", "always-on pair, re-target only after the coin moved by band since its last order", v)


