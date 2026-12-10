"""GI alternatives for the base case (5 ac, 85% impervious, HSG C, Run A rain).
Pond sizing with/without the MSD CN-modification credit, then life-cycle cost."""
import sys, json
from multiprocessing import Pool
sys.path.insert(0, ".")
import engine as E, design as D

RAIN = dict(P1=2.8, P2=3.2, P100=7.8)
AREA, IMP = 5.0, 0.85
A_IMP = AREA * IMP
A_ROOF = AREA / 3.0                      # building footprint = 1/3 of site
A_LAND = AREA - A_IMP                    # landscaped pervious area
P_WQ = 1.25                              # MSD 2027 draft WQv depth (in)
WQV = P_WQ * (0.05 + 0.009 * IMP * 100) * AREA / 12 * 43560
WQV_ROOF = P_WQ * 0.95 * A_ROOF / 12 * 43560
RR = dict(bio=0.40, pp=0.45, gr=0.45)    # CWP (2008) Runoff Reduction Method, Level 1

# pond design jobs: name -> (regime, cn_perv, rr_cf)
JOBS = {
    "MSD|base":        ("MSD", 80, 0.0),
    "MSD|bio_credit":  ("MSD", 80, RR["bio"] * WQV),
    "MSD|pp_credit":   ("MSD", 80, RR["pp"] * WQV),
    "MSD|gr_credit":   ("MSD", 80, RR["gr"] * WQV_ROOF),
    "MSD|amend":       ("MSD", 74, 0.0),
    "MSD|amend_pp_credit": ("MSD", 74, RR["pp"] * WQV),
    "EDW|base":        ("EDW", 74, 0.0),
    "EDW|bio_credit":  ("EDW", 74, RR["bio"] * WQV),
    "EDW|pp_credit":   ("EDW", 74, RR["pp"] * WQV),
    "MAD|base":        ("MAD", 74, 0.0),
    "MAD|bio_credit":  ("MAD", 74, RR["bio"] * WQV),
    "MAD|pp_credit":   ("MAD", 74, RR["pp"] * WQV),
}


def run(job):
    name, (reg, cnp, rr) = job
    site = D.Site(area=AREA, imp=IMP, hsg_cn_pre=71, cn_perv=cnp, amc3=(reg == "MAD"))
    site.rr_cf = rr
    if reg == "MSD":
        r = D.design(site, RAIN, cpv=True, dmin_in=1.5)
    elif reg == "EDW":
        r = D.design(site, RAIN, cpv=False, dmin_in=4.0)
    else:
        r = D.design(site, RAIN, cpv=False, dmin_in=12.0)
    return name, dict(storage_cf=r["storage_cf"], side=r["side"], wse100=r["wse100"],
                      rr_cf=rr, cn_perv=cnp)


if __name__ == "__main__":
    out = {}
    with Pool(2) as p:
        for name, rec in p.imap_unordered(run, JOBS.items()):
            out[name] = rec
            print(name, round(rec["storage_cf"]), flush=True)
    out["_meta"] = dict(WQV=WQV, WQV_ROOF=WQV_ROOF, A_ROOF=A_ROOF, A_LAND=A_LAND)
    json.dump(out, open("gi_ponds.json", "w"), indent=1)
