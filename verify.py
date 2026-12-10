"""Verify the UH engine against the TR-55 graphical peak method (Type II)."""
import sys
import numpy as np
sys.path.insert(0, ".")
import engine as E

# TR-55 Table F-1 coefficients, Type II: Ia/P -> (C0, C1, C2)
COEF = {0.10: (2.55323, -0.61512, -0.16403), 0.30: (2.46532, -0.62257, -0.11657),
        0.35: (2.41896, -0.61594, -0.08820), 0.40: (2.36409, -0.59857, -0.05621),
        0.45: (2.29238, -0.57005, -0.02281), 0.50: (2.20282, -0.51599, -0.01259)}


def tr55_graphical(area_ac, cn, P, tc):
    S = 1000 / cn - 10
    ia = 0.2 * S
    r = max(0.10, min(0.50, ia / P))
    keys = sorted(COEF)
    # linear interpolation of log qu between bracketing Ia/P rows
    lo = max(k for k in keys if k <= r)
    hi = min(k for k in keys if k >= r)
    tc = max(0.1, min(10, tc))
    lt = np.log10(tc)

    def lq(k):
        c0, c1, c2 = COEF[k]
        return c0 + c1 * lt + c2 * lt ** 2
    logq = lq(lo) if lo == hi else lq(lo) + (lq(hi) - lq(lo)) * (r - lo) / (hi - lo)
    qu = 10 ** logq
    Q = float(E.runoff_depth(P, cn))
    return qu * (area_ac / 640) * Q


area = 5.0
side = np.sqrt(area * 43560)
flow_len = 1.3 * side                       # approx longest flow path
for P2, P in [(3.2, 3.2), (3.2, 7.8)]:
    tc = E.tc_tr55(100, 0.24, P2, 0.02, flow_len - 100)
    t, Q = E.hydrograph([(area, 71, tc)], P)
    print(f"Pre-dev meadow CN71, Tc={tc*60:.1f} min, P={P}: UH peak={Q.max():.2f} cfs, "
          f"TR-55 graphical={tr55_graphical(area, 71, P, tc):.2f} cfs, "
          f"vol={Q.sum()*60/43560:.3f} ac-ft vs {float(E.runoff_depth(P,71))*area/12:.3f}")

# post-development: impervious + pervious, Tc = 6 min
for P in [3.2, 7.8]:
    t, Q = E.hydrograph([(4.25, 98, 0.1), (0.75, 74, 0.1)], P)
    qg = tr55_graphical(4.25, 98, P, 0.1) + tr55_graphical(0.75, 74, P, 0.1)
    print(f"Post (85% imp), P={P}: UH peak={Q.max():.2f} cfs, TR-55 graphical sum={qg:.2f} cfs")
