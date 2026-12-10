"""Continuous simulation for H3. Usage:
    python3 swmm_run.py <rain.dat> <start MM/DD/YYYY> <end MM/DD/YYYY> [interval H:MM]
rain.dat is SWMM user format: STA YYYY MM DD HH MM depth_in (one line per wet interval; see rain_convert.py)."""
import sys, json
import numpy as np
sys.path.insert(0, ".")
import swmm_build as B
from pyswmm import Simulation
from swmm.toolkit import output, shared_enum

SCEN = ["O_PRE", "O_NONE", "O_EDW", "O_MAD", "O_MSD"]
import json as _j; Q2PRE = _j.load(open("base_results.json"))["A_same_rain|Edwardsville"]["Qpre2"]
DT_MIN = 5


def run(rain, start, end, interval="1:00", inp="cont.inp"):
    w = float(open("pre_width.txt").read())
    B.build_inp(inp, rain_file=rain, start=start, end=end, interval=interval,
                report_step=f"00:{DT_MIN:02d}:00", pre_width=w)
    with Simulation(inp) as sim:
        for _ in sim:
            pass
    h = output.init()
    output.open(h, inp.replace(".inp", ".out"))
    n = output.get_times(h, shared_enum.Time.NUM_PERIODS)
    names = [output.get_elem_name(h, shared_enum.ElementType.NODE, i)
             for i in range(output.get_proj_size(h)[1])]
    q = {}
    for s in SCEN:
        q[s] = np.array(output.get_node_series(h, names.index(s), shared_enum.NodeAttribute.TOTAL_INFLOW, 0, n - 1))
    output.close(h)
    return q


def metrics(q, years):
    dt_s = DT_MIN * 60.0
    res = {}
    for s, x in q.items():
        r = dict(vol_in_yr=x.sum() * dt_s / (5 * 43560) * 12 / years)
        for f in (0.1, 0.2, 0.5):
            qc = f * Q2PRE
            ex = np.clip(x - qc, 0, None)
            r[f"hr_above_{f}"] = (x > qc).sum() * DT_MIN / 60 / years
            r[f"Ework_{f}"] = (ex ** 1.5).sum() * dt_s / years
            above = x > qc
            r[f"events_above_{f}"] = int(np.sum(above[1:] & ~above[:-1])) / years
        res[s] = r
    for s in res:                       # erosion-potential ratio vs pre-development (Ep)
        for f in (0.1, 0.2, 0.5):
            pre = res["O_PRE"][f"Ework_{f}"]
            res[s][f"Ep_{f}"] = res[s][f"Ework_{f}"] / pre if pre > 0 else np.nan
    return res


def fdc(x, probs=np.logspace(-4, 0, 60)):
    xs = np.sort(x)[::-1]
    return probs, np.quantile(xs, 1 - probs)


if __name__ == "__main__":
    rain, start, end = sys.argv[1:4]
    interval = sys.argv[4] if len(sys.argv) > 4 else "1:00"
    years = (int(end[-4:]) - int(start[-4:]) + 1)
    q = run(rain, start, end, interval)
    m = metrics(q, years)
    np.savez_compressed("cont_flows.npz", **q)
    json.dump(m, open("cont_metrics.json", "w"), indent=1)
    hdr = f"{'scenario':8s}{'runoff in/yr':>13s}" + "".join(
        f"{'hr>' + str(f) + 'Q2':>10s}{'Ep' + str(f):>8s}" for f in (0.1, 0.2, 0.5))
    print(hdr)
    for s in SCEN:
        r = m[s]
        print(f"{s[2:]:8s}{r['vol_in_yr']:13.2f}" + "".join(
            f"{r[f'hr_above_{f}']:10.1f}{r[f'Ep_{f}']:8.2f}" for f in (0.1, 0.2, 0.5)))
