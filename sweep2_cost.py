"""LCC across the sweep: least-cost gray vs gray + porous asphalt (WQv) per code; MSD pond downsized by CN credit."""
import sys, json, numpy as np
sys.path.insert(0, ".")
import cost as C
SW = json.load(open("sweep_results.json")); SWPP = json.load(open("sweep2_msdpp.json"))
def rec(src, a, i, h, reg): return next(r for r in src if r["area"] == a and r["imp"] == i and r["hsg"] == h and r["regime"] == reg)
def lcc(area, imp, pond, pp, land_val=250_000):
    a_imp = area * imp; wqv = 1.25 * (0.05 + 0.009 * imp * 100) * area / 12 * 43560
    land_sf = (np.sqrt(pond["footprint_sf"]) + 2 * C.BUFFER) ** 2 if pond["storage_cf"] > 0 else 0.0
    cap = pond["storage_cf"] * C.UC["dry_pond"]
    om = C.OM["pond"] * a_imp if pond["storage_cf"] > 0 else 0.0
    if pp:
        cap += wqv * C.UC["pp_asphalt"]; om += C.OM["pp"] * a_imp
    return cap + om * C.PVF + land_sf / 43560 * land_val
rows = []
for a in (2.0, 5.0, 10.0):
    for i in (0.60, 0.75, 0.90):
        for h in "BCD":
            e, m, s, spp = rec(SW, a, i, h, "Edwardsville"), rec(SW, a, i, h, "Madison"), rec(SW, a, i, h, "MSD"), rec(SWPP, a, i, h, "MSD_PP")
            r = dict(area=a, imp=i, hsg=h, EDW=lcc(a, i, e, False), EDW_PP=lcc(a, i, e, True), MAD=lcc(a, i, m, False),
                     MAD_PP=lcc(a, i, m, True), MSD=lcc(a, i, s, False), MSD_PP=lcc(a, i, spp, True))
            rows.append(r)
json.dump(rows, open("sweep2_cost.json", "w"), indent=1)
print(f"{'site':14s}{'MSD gray':>10s}{'MSD+PP':>8s}{'EDW gray':>10s}{'EDW+PP':>8s}{'MAD gray':>10s}{'MAD+PP':>8s}   (LCC $k; +PP as % vs own gray)")
for r in rows:
    f = lambda k: f"{(r[k+'_PP']/r[k]-1)*100:+7.0f}%"
    print(f"{r['area']:4g}ac {r['imp']:.2f} {r['hsg']}  {r['MSD']/1e3:8.0f}{f('MSD')}{r['EDW']/1e3:10.0f}{f('EDW')}{r['MAD']/1e3:10.0f}{f('MAD')}"
          f"   EDW+PP vs MSD gray {(r['EDW_PP']/r['MSD']-1)*100:+5.0f}%  MAD+PP vs MSD gray {(r['MAD_PP']/r['MSD']-1)*100:+5.0f}%")
