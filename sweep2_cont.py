"""35-yr continuous simulation for every swept site (areas 2/5/10 ac x imp 60/75/90% x HSG B/C/D).
Scenarios per site: PRE, NONE, EDW, MAD, MSD (least-cost gray) and EDW_PP, MAD_PP, MSD_PP
(porous asphalt on parking sized to WQv; MSD pond downsized by CN credit). Same rain for all."""
import sys, os, json, itertools
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, ".")
import engine as E
import swmm_build as B
import swmm_build2 as B2
from pyswmm import Simulation, Nodes
from swmm.toolkit import output, shared_enum

RAIN = os.path.abspath("rain/stl_1991_2025.dat")
HSG = {"B": (58, 61), "C": (71, 74), "D": (78, 80)}
SEEP = {"B": 0.30, "C": 0.10, "D": 0.02}          # in/hr below the PP reservoir, by HSG
YRS, DT = 35, 5 / 60
SW = json.load(open("sweep_results.json"))
SWPP = json.load(open("sweep2_msdpp.json"))


def rec(area, imp, hsg, regime, src=SW):
    return next(r for r in src if r["area"] == area and r["imp"] == imp and r["hsg"] == hsg and r["regime"] == regime)


def build(path, area, imp, hsg, scen, rain, start, end, interval="1:00", pre_width=None, ponds_only=False):
    A_roof = area / 3.0
    A_park = area * imp - A_roof
    cn_pre, cn_perv = HSG[hsg]
    L = ["[TITLE]", f"Same Rain sweep site {area} ac {imp:.2f} {hsg}", "", "[OPTIONS]", "FLOW_UNITS CFS",
         "INFILTRATION CURVE_NUMBER", "FLOW_ROUTING KINWAVE", f"START_DATE {start}", "START_TIME 00:00:00",
         f"REPORT_START_DATE {start}", "REPORT_START_TIME 00:00:00", f"END_DATE {end}", "END_TIME 23:59:00",
         "DRY_DAYS 0", "REPORT_STEP 00:05:00", "WET_STEP 00:01:00", "DRY_STEP 01:00:00", "ROUTING_STEP 30",
         "ALLOW_PONDING NO", "", "[EVAPORATION]",
         "MONTHLY 0.03 0.05 0.09 0.14 0.18 0.21 0.22 0.19 0.14 0.09 0.05 0.03", "DRY_ONLY NO", ""]
    if isinstance(rain, str):
        L += ["[RAINGAGES]", f"RG1 VOLUME {interval} 1.0 FILE \"{rain}\" STL IN", ""]
    else:
        L += ["[RAINGAGES]", f"RG1 INTENSITY {interval} 1.0 TIMESERIES RAIN", ""]
    w_pre = pre_width or area * 43560 / (1.3 * np.sqrt(area * 43560))
    subs = [f"S_PRE RG1 O_PRE {area} 0 {w_pre:.1f} 2.0 0"]
    sa = ["S_PRE 0.012 0.24 0.05 0.20 25 OUTLET"]
    inf = [f"S_PRE {cn_pre} 0.5 7"]
    outf, st, outl, cur, lidu = ["O_PRE 0 FREE NO"], [], [], [], []
    wpost = area * 43560 / 300.0
    pp = B2.pp_lid(storage_cf=1.25 * (0.05 + 0.009 * imp * 100) * area / 12 * 43560,
                   area_sf=A_park * 43560, seep_inhr=SEEP[hsg])
    for name, sp in scen.items():
        tgt = f"P_{name}" if sp.get("pond") else f"O_{name}"
        if sp.get("lid"):
            rem = area - A_park
            subs.append(f"S_{name} RG1 {tgt} {area} {A_roof / rem * 100:.2f} {wpost:.1f} 1.0 0")
            lidu.append(f"S_{name} PP 1 {A_park * 43560:.0f} 0 0 100 0 * * 0")
        else:
            subs.append(f"S_{name} RG1 {tgt} {area} {imp * 100:.1f} {wpost:.1f} 1.0 0")
        sa.append(f"S_{name} 0.012 0.15 0.05 0.10 25 OUTLET")
        inf.append(f"S_{name} {cn_perv} 0.5 7")
        outf.append(f"O_{name} 0 FREE NO")
        if sp.get("pond"):
            h, a, q = B2.pond_tables(sp["pond"]["side"], sp["pond"]["parts"])
            st.append(f"P_{name} 10 {B2.HTOP} 0 TABULAR A_{name} 0 0")
            outl.append(f"R_{name} P_{name} O_{name} 0 TABULAR/DEPTH Q_{name} NO")
            cur += B._curve_lines(f"A_{name}", "STORAGE", h, a) + B._curve_lines(f"Q_{name}", "RATING", h, q)
    L += ["[SUBCATCHMENTS]"] + subs + ["", "[SUBAREAS]"] + sa + ["", "[INFILTRATION]"] + inf + [""]
    if lidu:
        L += ["[LID_CONTROLS]"] + pp["lines"] + ["", "[LID_USAGE]"] + lidu + [""]
    L += ["[OUTFALLS]"] + outf + [""]
    if st:
        L += ["[STORAGE]"] + st + ["", "[OUTLETS]"] + outl + ["", "[CURVES]"] + cur + [""]
    if not isinstance(rain, str):
        L += ["[TIMESERIES]"] + [f"RAIN {d} {i:.4f}" for d, i in rain] + [""]
    L += ["[REPORT]", "INPUT NO", "SUBCATCHMENTS NONE", "NODES NONE", "LINKS NONE", ""]
    # report only the outfalls to keep the .out small
    L[-1:-1] = ["NODES " + " ".join(o.split()[0] for o in outf)]
    open(path, "w").write("\n".join(L))


def type2_series(P, dt=0.1):
    _, cum = E.type2_cumulative(P, dt, 24.0)
    inten = np.diff(cum) / dt
    s = [(f"01/01/2000 {int(i * dt):02d}:{int(round((i * dt % 1) * 60)):02d}", float(x)) for i, x in enumerate(inten)]
    return s + [("01/02/2000 00:00", 0.0)]


def calibrate(area, imp, hsg, target, tag):
    ser = type2_series(3.2)
    def peak(w):
        p = f"cal_{tag}.inp"
        build(p, area, imp, hsg, {}, ser, "01/01/2000", "01/03/2000", interval="0:06", pre_width=w)
        q = []
        with Simulation(p) as sim:
            sim.step_advance(60); n = Nodes(sim)
            for _ in sim:
                q.append(n["O_PRE"].total_inflow)
        return max(q)
    lo, hi = 20.0, 60000.0
    for _ in range(22):
        mid = (lo * hi) ** 0.5
        lo, hi = (mid, hi) if peak(mid) < target else (lo, mid)
    return (lo * hi) ** 0.5


def one(job):
    area, imp, hsg = job
    tag = f"{area:g}_{imp:.2f}_{hsg}"
    edw, mad, msd = (rec(area, imp, hsg, r) for r in ("Edwardsville", "Madison", "MSD"))
    msdpp = rec(area, imp, hsg, "MSD_PP", SWPP)
    w = calibrate(area, imp, hsg, edw["Qpre2"], tag)
    P = lambda r: {"side": r["side"], "parts": r["parts"]}
    scen = {"NONE": {}, "EDW": {"pond": P(edw)}, "MAD": {"pond": P(mad)}, "MSD": {"pond": P(msd)},
            "EDW_PP": {"pond": P(edw), "lid": 1}, "MAD_PP": {"pond": P(mad), "lid": 1},
            "MSD_PP": {"pond": P(msdpp), "lid": 1}}
    inp = f"sw_{tag}.inp"
    build(inp, area, imp, hsg, scen, RAIN, "01/01/1991", "12/31/2025", pre_width=w)
    with Simulation(inp) as sim:
        for _ in sim:
            pass
    h = output.init(); output.open(h, inp.replace(".inp", ".out"))
    n = output.get_times(h, shared_enum.Time.NUM_PERIODS)
    names = [output.get_elem_name(h, shared_enum.ElementType.NODE, i) for i in range(output.get_proj_size(h)[1])]
    q = {k: np.array(output.get_node_series(h, names.index(k), shared_enum.NodeAttribute.TOTAL_INFLOW, 0, n - 1))
         for k in ["O_PRE"] + [f"O_{s}" for s in scen]}
    output.close(h)
    os.remove(inp.replace(".inp", ".out"))
    npy = len(q["O_PRE"]) // YRS
    q2s = float(np.median([q["O_PRE"][i * npy:(i + 1) * npy].max() for i in range(YRS)]))
    res = dict(area=area, imp=imp, hsg=hsg, pre_width=w, Q2_design=edw["Qpre2"], Q2_sim=q2s, s={})
    W = {f: (np.clip(q["O_PRE"] - f * q2s, 0, None) ** 1.5).sum() for f in (0.1, 0.5)}
    for k, x in q.items():
        res["s"][k[2:]] = dict(runoff_in=x.sum() * 300 / (area * 43560) * 12 / YRS,
                               flow_hr=(x > 0.01 * area / 5).sum() * DT / YRS,
                               Ep01=(np.clip(x - 0.1 * q2s, 0, None) ** 1.5).sum() / W[0.1],
                               Ep05=(np.clip(x - 0.5 * q2s, 0, None) ** 1.5).sum() / W[0.5])
    return res


if __name__ == "__main__":
    jobs = list(itertools.product([2.0, 5.0, 10.0], [0.60, 0.75, 0.90], ["B", "C", "D"]))
    out = []
    with Pool(2) as p:
        for r in p.imap_unordered(one, jobs):
            out.append(r)
            s = r["s"]
            print(f"{r['area']:4g} {r['imp']:.2f} {r['hsg']} Q2 {r['Q2_sim']:.2f}/{r['Q2_design']:.2f} | "
                  + " ".join(f"{k}:{v['runoff_in']:.1f}in/{v['flow_hr']:.0f}h/Ep{v['Ep05']:.2f}" for k, v in s.items()),
                  flush=True)
            json.dump(out, open("sweep2_cont.json", "w"), indent=1)
