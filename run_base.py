"""Base case: 5-ac commercial prototype, 85% impervious, HSG C meadow pre-development.
Gray dry detention sized under each code regime. Run A = same rainfall for all
(Atlas 14 values adopted in the MSD 2027 draft); Run B = each code's own depths."""
import sys, json, time
sys.path.insert(0, ".")
import design as D

ATLAS14 = dict(P1=2.8, P2=3.2, P100=7.8)        # MSD 2027 draft (NOAA Atlas 14)
B71 = dict(P1=2.50, P2=3.1, P100=7.2)           # MSD 2018 (ISWS Bulletin 71)
B70 = dict(P1=2.71, P2=3.28, P100=8.21)         # IL ordinances (Bulletin 70, Sec. 08)

REGIMES = {
    # name: (site kwargs, cpv, dmin_in, low-outlet type, own rain, WQv P)
    "MSD 2018":            (dict(cn_perv=80), True, 1.5, "orifice", B71, 1.14),
    "MSD 2027 draft":      (dict(cn_perv=80), True, 1.5, "orifice", ATLAS14, 1.25),
    "Edwardsville":        (dict(cn_perv=74), False, 4.0, "orifice", B70, None),
    "Madison Co.":         (dict(cn_perv=74, amc3=True), False, 12.0, "orifice", B70, None),
}

out = {}
for run, rain_sel in [("A_same_rain", "same"), ("B_own_rain", "own")]:
    for name, (kw, cpv, dmin, low, own, wqp) in REGIMES.items():
        rain = ATLAS14 if rain_sel == "same" else own
        t0 = time.time()
        r = D.design(D.Site(**kw), rain, cpv=cpv, dmin_in=dmin, low=low)
        if wqp:
            rv = 0.05 + 0.009 * 85
            r["WQv_cf"] = wqp * rv * 5.0 / 12 * 43560
        out[f"{run}|{name}"] = r
        s = r.get("storage_cf")
        print(f"{run:12s} {name:22s} storage={s if s is None else round(s):>8} cf  "
              f"({time.time()-t0:.0f}s)", flush=True)

json.dump(out, open("base_results.json", "w"), indent=1, default=str)
