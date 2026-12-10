"""Summarize base-case designs + 1-yr storm behaviour (channel-protection teaser)
+ hand checks (TR-55 storage estimate, wet-basin pool volume)."""
import sys, json
import numpy as np
sys.path.insert(0, ".")
import engine as E, design as D
from run_base import ATLAS14, B71, B70, REGIMES

r = json.load(open("base_results.json"))
SITE_SF = 5 * 43560
rows = []
for key, v in r.items():
    run, name = key.split("|")
    kw, cpv, dmin, low, own, wqp = REGIMES[name]
    rain = ATLAS14 if run.startswith("A") else own
    site = D.Site(**kw)
    t, in1 = site.post(rain["P1"])
    _, pre1 = site.pre(rain["P1"], rain["P2"])
    _, pre2 = site.pre(rain["P2"], rain["P2"])
    b = E.Basin(v["side"])
    o = E.Outlet(); o.parts = [tuple(p) for p in v["parts"]]
    out1, s1 = E.route(in1, D.DT_S, b, o)
    qcrit = 0.5 * pre2.max()                       # erosive-flow proxy: 0.5 x pre 2-yr peak
    hrs_above = lambda q: (q > qcrit).sum() * D.DT_HR
    # TR-55 Fig 6-1 storage check for 100-yr (Type II)
    a = v["q100_out"] / v["Qin100"]
    vs_vr = 0.682 - 1.43 * a + 1.64 * a ** 2 - 0.804 * a ** 3
    tr55_vs = vs_vr * v["Vin100_cf"]
    # wet-basin permanent pool alternative (IL): 2-yr runoff volume
    _, in2 = site.post(rain["P2"])
    pool = in2.sum() * D.DT_S
    rows.append(dict(run=run, regime=name, storage_cf=v["storage_cf"],
                     storage_acft=v["storage_cf"] / 43560,
                     footprint_pct=100 * v["footprint_sf"] / SITE_SF,
                     tr55_check_cf=tr55_vs, Qpre2=v["Qpre2"], Qpre100=v["Qpre100"],
                     WQv_cf=v.get("WQv_cf"), pool_2yr_cf=pool,
                     pre1_peak=pre1.max(), post1_peak_out=out1.max(),
                     pre1_hrs_above=hrs_above(pre1), post1_hrs_above=hrs_above(out1),
                     qcrit=qcrit))

for x in rows:
    print(f"{x['run'][:1]} {x['regime']:15s} S={x['storage_cf']:7.0f} cf ({x['storage_acft']:.2f} ac-ft) "
          f"fp={x['footprint_pct']:.1f}%  TR55chk={x['tr55_check_cf']:6.0f}  "
          f"Qpre2={x['Qpre2']:.1f} Qpre100={x['Qpre100']:.1f}  WQv={x['WQv_cf'] or 0:6.0f} "
          f"pool2yr={x['pool_2yr_cf']:6.0f} | 1-yr: pre pk {x['pre1_peak']:.2f}, out pk "
          f"{x['post1_peak_out']:.2f}, hrs>{x['qcrit']:.2f}cfs pre {x['pre1_hrs_above']:.1f} "
          f"post {x['post1_hrs_above']:.1f}")
json.dump(rows, open("base_summary.json", "w"), indent=1)
