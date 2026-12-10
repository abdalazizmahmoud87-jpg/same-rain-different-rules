"""Parametric sweep (Run A: same rainfall for all codes, NOAA Atlas 14 values adopted
in the MSD 2027 draft). Applies each code's applicability threshold before sizing."""
import sys, json, itertools, time
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, ".")
import design as D

RAIN = dict(P1=2.8, P2=3.2, P100=7.8)
AREAS = [1.0, 2.0, 5.0, 10.0]
IMPS = [0.60, 0.75, 0.90]
HSG = {"B": (58, 61), "C": (71, 74), "D": (78, 80)}   # (meadow pre, open space good post)

# MSD Table 4-2: 15-yr, 20-min PI (cfs/ac) vs % impervious (60-80% interpolated)
PI_X = [5, 10, 20, 30, 40, 50, 90, 100]
PI_Y = [1.70, 1.79, 2.00, 2.19, 2.39, 2.58, 3.36, 3.54]


def msd_differential(area, imp):
    return area * (np.interp(imp * 100, PI_X, PI_Y) - np.interp(5, PI_X, PI_Y))


def one(job):
    area, imp, hsg, regime = job
    cn_pre, cn_os = HSG[hsg]
    rec = dict(area=area, imp=imp, hsg=hsg, regime=regime)
    if regime == "MSD":
        diff = msd_differential(area, imp)
        rec["msd_diff_cfs"] = diff
        rec["WQv_cf"] = 1.25 * (0.05 + 0.009 * imp * 100) * area / 12 * 43560
        if diff < 2.0:
            rec.update(required=False, storage_cf=0.0, note="differential < 2 cfs: no Qp, no CPv")
            return rec
        site = D.Site(area=area, imp=imp, hsg_cn_pre=cn_pre, cn_perv=80)   # HSG D rule
        r = D.design(site, RAIN, cpv=True, dmin_in=1.5)
    elif regime == "Edwardsville":
        site = D.Site(area=area, imp=imp, hsg_cn_pre=cn_pre, cn_perv=cn_os)
        r = D.design(site, RAIN, cpv=False, dmin_in=4.0)
    else:  # Madison
        if area <= 1.0:
            rec.update(required=False, storage_cf=0.0, note="disturbance <= 1 ac: exempt")
            return rec
        site = D.Site(area=area, imp=imp, hsg_cn_pre=cn_pre, cn_perv=cn_os, amc3=True)
        r = D.design(site, RAIN, cpv=False, dmin_in=12.0)
    if "error" in r:
        rec.update(required=True, error=r["error"])
        return rec
    rec.update(required=True, storage_cf=r["storage_cf"], footprint_sf=r["footprint_sf"],
               low_outlet=r["low_outlet"], Qpre2=r["Qpre2"], Qpre100=r["Qpre100"],
               side=r["side"], parts=r["parts"])
    return rec


if __name__ == "__main__":
    jobs = list(itertools.product(AREAS, IMPS, HSG, ["MSD", "Edwardsville", "Madison"]))
    t0 = time.time()
    out = []
    with Pool(2) as p:
        for i, rec in enumerate(p.imap_unordered(one, jobs)):
            out.append(rec)
            print(f"{i+1}/{len(jobs)} {rec['regime']:12s} A={rec['area']:4.1f} I={rec['imp']:.2f} "
                  f"{rec['hsg']} S={rec.get('storage_cf', float('nan')):8.0f} "
                  f"{rec.get('note', rec.get('error', ''))} [{time.time()-t0:.0f}s]", flush=True)
            json.dump(out, open("sweep_results.json", "w"), default=str)
