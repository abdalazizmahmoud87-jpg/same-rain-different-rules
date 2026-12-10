import json, itertools, statistics as st
R = json.load(open("sweep_results.json"))
idx = {(r["area"], r["imp"], r["hsg"], r["regime"]): r for r in R}
AREAS, IMPS, HSGS = [1.0, 2.0, 5.0, 10.0], [0.60, 0.75, 0.90], ["B", "C", "D"]
af = lambda r: r.get("storage_cf", float("nan")) / 43560

print("Storage (ac-ft), HSG C  |  MSD / Edw / Mad  |  MSD:Edw  Mad:Edw")
for a, i in itertools.product(AREAS, IMPS):
    m, e, d = (idx[(a, i, "C", g)] for g in ["MSD", "Edwardsville", "Madison"])
    re = af(m) / af(e) if af(e) else float("nan")
    rd = af(d) / af(e) if af(e) else float("nan")
    print(f"A={a:4.1f} I={i:.2f}: {af(m):5.2f} {af(e):5.2f} {af(d):5.2f} | {re:4.2f} {rd:4.2f}"
          f"  {m.get('note','')} {d.get('note','')}")

print("\nRatio by HSG (all sites where both required)")
for h in HSGS:
    rm = [af(idx[(a, i, h, 'MSD')]) / af(idx[(a, i, h, 'Edwardsville')]) for a, i in
          itertools.product(AREAS, IMPS) if idx[(a, i, h, 'MSD')].get('required')]
    rd = [af(idx[(a, i, h, 'Madison')]) / af(idx[(a, i, h, 'Edwardsville')]) for a, i in
          itertools.product(AREAS, IMPS) if idx[(a, i, h, 'Madison')].get('required')]
    print(f"HSG {h}: MSD:Edw median {st.median(rm):.2f} (range {min(rm):.2f}-{max(rm):.2f}); "
          f"Mad:Edw median {st.median(rd):.2f} (range {min(rd):.2f}-{max(rd):.2f})")

print("\nStorage per impervious acre (cf/imp-ac), required sites")
for g in ["MSD", "Edwardsville", "Madison"]:
    v = [r["storage_cf"] / (r["area"] * r["imp"]) for r in R if r["regime"] == g and r.get("required")]
    print(f"{g:12s} median {st.median(v):6.0f}  range {min(v):6.0f}-{max(v):6.0f}")

print("\nFootprint % of site (required)")
for g in ["MSD", "Edwardsville", "Madison"]:
    v = [100 * r["footprint_sf"] / (r["area"] * 43560) for r in R if r["regime"] == g and r.get("required")]
    print(f"{g:12s} {min(v):.1f}-{max(v):.1f}%  median {st.median(v):.1f}%")

print("\nMadison low-outlet type (weir => 12-in orifice minimum could not be used)")
for r in R:
    if r["regime"] == "Madison" and r.get("required"):
        k = r["low_outlet"][0]
        if k != "orifice":
            print(f"  A={r['area']} I={r['imp']} {r['hsg']}: {k} {r['low_outlet'][1]}")
print("errors:", [(r['regime'], r['area'], r['imp'], r['hsg'], r['error']) for r in R if 'error' in r])
print("MSD differential (cfs) at 1 ac:", sorted({round(r['msd_diff_cfs'], 2) for r in R
                                                 if r['regime'] == 'MSD' and r['area'] == 1.0}))
