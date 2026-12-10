import sys, json
sys.path.insert(0, ".")
import design as D, gi
RAIN = gi.RAIN
s = D.Site(area=5, imp=0.85, hsg_cn_pre=71, cn_perv=80); s.rr_cf = gi.RR["pp"] * gi.WQV
r = D.design(s, RAIN, cpv=True, dmin_in=1.5)
json.dump({k: r[k] for k in ("side", "parts", "storage_cf", "wse100")}, open("pond_msd_pp.json", "w"))
print(r["side"], r["storage_cf"], r["parts"])
