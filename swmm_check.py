"""Check 1: SWMM routing of the engine's 2-yr and 100-yr post hydrographs vs the engine's own routing.
Check 2: SWMM subcatchment hydrology vs SCS UH for the 2-yr Type II storm (pre and post peaks/volumes)."""
import sys, numpy as np, json
sys.path.insert(0, ".")
import engine as E, design as D, swmm_build as B
from pyswmm import Simulation, Nodes, Links

def run(inp, names, step=60):
    res = {n: [] for n in names}
    with Simulation(inp) as sim:
        sim.step_advance(step)
        nodes, links = Nodes(sim), Links(sim)
        for _ in sim:
            for n in names:
                if n.startswith("O_"):
                    res[n].append(nodes[n].total_inflow)
                elif n.startswith("P_"):
                    res[n].append(nodes[n].depth)
    return {k: np.array(v) for k, v in res.items()}

site = D.Site(area=5, imp=0.85, hsg_cn_pre=71, cn_perv=74)
for P in (3.2, 7.8):
    t, qin = site.post(P)
    m = t <= 48
    B.build_inp("chk.inp", direct_inflow=(t[m], qin[m]), start="01/01/2000", end="01/03/2000",
                report_step="00:01:00", route_step=5)
    s = run("chk.inp", ["O_EDW", "O_MAD", "O_MSD", "P_EDW", "P_MAD", "P_MSD"])
    for p, key in B.PONDS.items():
        r = B.BASE[key]
        b = E.Basin(r["side"], z=3, hmax=7); o = E.Outlet()
        for k, sz, z in r["parts"]: o.add(k, sz, z)
        qo, st = E.route(qin[m], 60.0, b, o)
        print(f"P={P} {p}: engine peak {qo.max():6.2f} cfs depth {st.max():5.2f} ft | "
              f"SWMM peak {s['O_'+p].max():6.2f} depth {s['P_'+p].max():5.2f}")

# check 2: SWMM hydrology on Type II 24-h storms at 6-min intervals
for P in (1.25, 3.2):
    dt = 0.1
    _, cum = E.type2_cumulative(P, dt, 24.0)
    inten = np.diff(cum) / dt
    series = [(f"01/01/2000 {int(i*dt):02d}:{int(round((i*dt % 1)*60)):02d}", x) for i, x in enumerate(inten)]
    series.append(("01/02/2000 00:00", 0.0))
    B.build_inp("chk2.inp", rain_series=series, interval="0:06", start="01/01/2000", end="01/04/2000",
                report_step="00:01:00", ponds=())
    s = run("chk2.inp", ["O_PRE", "O_NONE"])
    tpre, qpre = site.pre(P, 3.2); tpo, qpo = site.post(P)
    print(f"P={P}: PRE peak SCS {qpre.max():6.2f} vs SWMM {s['O_PRE'].max():6.2f} cfs; vol SCS {np.trapezoid(qpre,tpre*3600):8.0f} vs SWMM {s['O_PRE'].sum()*60:8.0f} cf")
    print(f"P={P}: POST peak SCS {qpo.max():6.2f} vs SWMM {s['O_NONE'].max():6.2f} cfs; vol SCS {np.trapezoid(qpo,tpo*3600):8.0f} vs SWMM {s['O_NONE'].sum()*60:8.0f} cf")
