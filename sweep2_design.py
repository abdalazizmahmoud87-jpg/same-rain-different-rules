"""MSD pond redesign with the porous-asphalt CN credit for every swept site (areas >= 2 ac)."""
import sys, json, itertools
from multiprocessing import Pool
sys.path.insert(0, ".")
import design as D
RAIN = dict(P1=2.8, P2=3.2, P100=7.8)
HSG = {"B": (58, 61), "C": (71, 74), "D": (78, 80)}
def one(job):
    area, imp, hsg = job
    wqv = 1.25 * (0.05 + 0.009 * imp * 100) * area / 12 * 43560
    s = D.Site(area=area, imp=imp, hsg_cn_pre=HSG[hsg][0], cn_perv=80); s.rr_cf = 0.45 * wqv
    r = D.design(s, RAIN, cpv=True, dmin_in=1.5)
    return dict(area=area, imp=imp, hsg=hsg, regime="MSD_PP", WQv_cf=wqv, rr_cf=s.rr_cf,
                storage_cf=r["storage_cf"], footprint_sf=r["footprint_sf"], side=r["side"],
                parts=[[k, float(a), float(b)] for k, a, b in r["parts"]], Qpre2=r["Qpre2"])
if __name__ == "__main__":
    jobs = list(itertools.product([2.0, 5.0, 10.0], [0.60, 0.75, 0.90], ["B", "C", "D"]))
    out = []
    with Pool(2) as p:
        for rec in p.imap_unordered(one, jobs):
            out.append(rec); print(rec["area"], rec["imp"], rec["hsg"], round(rec["storage_cf"]), flush=True)
    json.dump(out, open("sweep2_msdpp.json", "w"), indent=1)
