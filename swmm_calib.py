"""Calibrate the PRE subcatchment width so SWMM's 2-yr Type II peak equals the SCS/TR-55 pre peak
(4.87 cfs) that every code uses as its release target."""
import sys, numpy as np
sys.path.insert(0, ".")
import engine as E, swmm_build as B
from pyswmm import Simulation, Nodes

def series(P, dt=0.1):
    _, cum = E.type2_cumulative(P, dt, 24.0)
    inten = np.diff(cum) / dt
    s = [(f"01/01/2000 {int(i*dt):02d}:{int(round((i*dt % 1)*60)):02d}", float(x)) for i, x in enumerate(inten)]
    return s + [("01/02/2000 00:00", 0.0)]

def peak(width, P):
    B.build_inp("cal.inp", rain_series=series(P), interval="0:06", start="01/01/2000", end="01/03/2000",
                report_step="00:01:00", ponds=(), pre_width=width)
    q = []
    with Simulation("cal.inp") as sim:
        sim.step_advance(60); n = Nodes(sim)
        for _ in sim: q.append(n["O_PRE"].total_inflow)
    return max(q)

import json as _j; target = _j.load(open("base_results.json"))["A_same_rain|Edwardsville"]["Qpre2"]
lo, hi = 100.0, 20000.0
for _ in range(25):
    mid = (lo * hi) ** 0.5
    if peak(mid, 3.2) < target: lo = mid
    else: hi = mid
w = (lo * hi) ** 0.5
print(f"calibrated PRE width {w:.0f} ft -> 2-yr peak {peak(w, 3.2):.2f} cfs (target {target}); "
      f"100-yr peak {peak(w, 7.8):.2f} (SCS 26.34); 1-yr(2.8) {peak(w, 2.8):.2f}")
open("pre_width.txt", "w").write(f"{w:.1f}")
