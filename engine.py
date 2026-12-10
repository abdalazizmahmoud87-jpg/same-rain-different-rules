"""Design-storm engine: SCS CN runoff, SCS curvilinear unit hydrograph,
NRCS Type II 24-hr storm, level-pool (storage-indication) routing,
multi-stage outlets. Units: ft, s, cfs, inches, acres.
"""
import numpy as np

G = 32.174

# NRCS Type II 24-hr cumulative fraction (TR-20 table, 0.5-hr + 11.75 hr point)
_T2_T = np.array([0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5,
                  9, 9.5, 10, 10.5, 11, 11.5, 11.75, 12, 12.5, 13, 13.5, 14, 14.5, 15,
                  15.5, 16, 16.5, 17, 17.5, 18, 18.5, 19, 19.5, 20, 20.5, 21, 21.5, 22,
                  22.5, 23, 23.5, 24])
_T2_F = np.array([0, .005, .011, .016, .022, .028, .035, .041, .048, .056, .063, .071,
                  .080, .089, .098, .109, .120, .133, .147, .163, .181, .204, .235, .283,
                  .357, .663, .735, .772, .799, .820, .835, .850, .865, .880, .889, .898,
                  .907, .916, .925, .934, .943, .952, .958, .964, .970, .976, .982, .988,
                  .994, 1.0])

# SCS dimensionless curvilinear unit hydrograph (t/Tp, q/qp)
_UH_T = np.array([0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5,
                  1.6, 1.7, 1.8, 1.9, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8,
                  4.0, 4.5, 5.0])
_UH_Q = np.array([0, .03, .10, .19, .31, .47, .66, .82, .93, .99, 1.0, .99, .93, .86, .78,
                  .68, .56, .46, .39, .33, .28, .207, .147, .107, .077, .055, .04, .029,
                  .021, .015, .011, .005, 0])


def amc3(cn):
    """AMC II -> AMC III (NEH-4 approximation)."""
    return min(99.0, 23.0 * cn / (10.0 + 0.13 * cn))


def runoff_depth(P, CN):
    """SCS CN runoff depth (in) for cumulative rainfall P (in); vectorized."""
    S = 1000.0 / CN - 10.0
    Ia = 0.2 * S
    P = np.asarray(P, dtype=float)
    return np.where(P > Ia, (P - Ia) ** 2 / (P + 0.8 * S), 0.0)


# v2: NRCS Type II at 0.05-hr resolution as tabulated by HydroCAD 10.20 (replaces the 0.5-hr TR-55 table,
# which spread the 11.75-12.0 hr burst and under-predicted peaks for short-Tc catchments by ~14%)
import json as _json, os as _os
_p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "type2_hydrocad.json")
if _os.path.exists(_p):
    _d = _json.load(open(_p))
    _T2_T, _T2_F = np.array(_d["t"]), np.array(_d["frac"])
    _T2_F[-1] = 1.0


def type2_cumulative(P, dt_hr, dur_hr):
    t = np.arange(0, dur_hr + 1e-9, dt_hr)
    frac = np.interp(np.minimum(t, 24.0), _T2_T, _T2_F)
    return t, P * frac


def unit_hydrograph(area_ac, tc_hr, dt_hr):
    """Ordinates (cfs per inch of runoff) at dt spacing, volume-normalized."""
    tp = dt_hr / 2.0 + 0.6 * tc_hr
    tt = np.arange(0, 5.0 * tp + dt_hr, dt_hr)
    shape = np.interp(tt / tp, _UH_T, _UH_Q)
    vol_target = area_ac * 43560.0 / 12.0          # ft3 for 1 inch
    shape *= vol_target / (shape.sum() * dt_hr * 3600.0)
    return shape


def hydrograph(subareas, P, dt_hr=1 / 60, dur_hr=120.0):
    """subareas: list of (area_ac, CN, tc_hr). Returns t (hr), Q (cfs)."""
    t, Pc = type2_cumulative(P, dt_hr, dur_hr)
    Q = np.zeros_like(t)
    for area, cn, tc in subareas:
        Rc = runoff_depth(Pc, cn)
        dR = np.diff(Rc, prepend=0.0)
        uh = unit_hydrograph(area, tc, dt_hr)
        Q += np.convolve(dR, uh)[: len(t)]
    return t, Q


def tc_tr55(sheet_len, n_sheet, P2, slope, shallow_len, paved=False, extra_min=0.0):
    """TR-55 travel time (hr): sheet flow + shallow concentrated flow."""
    tt_sheet = 0.007 * (n_sheet * sheet_len) ** 0.8 / (P2 ** 0.5 * slope ** 0.4)
    v = (20.3282 if paved else 16.1345) * slope ** 0.5
    tt_sc = shallow_len / v / 3600.0
    return tt_sheet + tt_sc + extra_min / 60.0


# ---------------- basin + outlets ----------------
class Basin:
    """Square-bottom basin with side slope z:1; h measured from bottom."""

    def __init__(self, side, z=3.0, hmax=12.0, dh=0.005):
        self.side, self.z = side, z
        self.h = np.arange(0, hmax + dh, dh)
        s, h = side, self.h
        self.V = s * s * h + 2 * z * s * h ** 2 + (4.0 / 3.0) * z * z * h ** 3

    def area_at(self, h):
        return (self.side + 2 * self.z * h) ** 2

    def vol_at(self, h):
        return np.interp(h, self.h, self.V)


def q_orifice(h, d, z):
    """Circular orifice, diameter d (ft), invert z (ft)."""
    h = np.asarray(h, dtype=float)
    a = np.pi * d * d / 4.0
    full = 0.6 * a * np.sqrt(2 * G * np.maximum(h - (z + d / 2.0), 0.0))
    part = 0.6 * a * np.sqrt(2 * G * d / 2.0) * np.clip((h - z) / d, 0, None) ** 1.5
    return np.where(h <= z, 0.0, np.where(h >= z + d, full, part))


def q_weir(h, L, z, c=3.33):
    h = np.asarray(h, dtype=float)
    return c * L * np.maximum(h - z, 0.0) ** 1.5


def q_vnotch(h, theta_deg, z):
    h = np.asarray(h, dtype=float)
    return 2.5 * np.tan(np.radians(theta_deg) / 2) * np.maximum(h - z, 0.0) ** 2.5


class Outlet:
    def __init__(self):
        self.parts = []   # (kind, size, invert)

    def add(self, kind, size, z):
        self.parts.append((kind, size, z))
        return self

    def q(self, h):
        tot = np.zeros_like(np.asarray(h, dtype=float))
        for kind, size, z in self.parts:
            if kind == "orifice":
                tot = tot + q_orifice(h, size, z)
            elif kind == "weir":
                tot = tot + q_weir(h, size, z)
            elif kind == "vnotch":
                tot = tot + q_vnotch(h, size, z)
        return tot


def route(inflow, dt_s, basin, outlet):
    """Storage-indication routing. Returns outflow (cfs), stage (ft)."""
    Qh = outlet.q(basin.h)
    SI = 2 * basin.V / dt_s + Qh            # monotonic in h
    n = len(inflow)
    out = np.zeros(n)
    stage = np.zeros(n)
    h1, o1, v1 = 0.0, 0.0, 0.0
    for i in range(1, n):
        si2 = inflow[i - 1] + inflow[i] + (2 * v1 / dt_s - o1)
        h2 = np.interp(si2, SI, basin.h)
        o2 = np.interp(h2, basin.h, Qh)
        v2 = np.interp(h2, basin.h, basin.V)
        out[i], stage[i] = o2, h2
        h1, o1, v1 = h2, o2, v2
    return out, stage


def centroid(t, q):
    return float((t * q).sum() / q.sum()) if q.sum() > 0 else np.nan
