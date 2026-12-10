"""Size a gray dry detention basin for one prototype site under each code regime."""
import sys
import numpy as np
sys.path.insert(0, ".")
import engine as E

DT_HR = 1 / 60
DT_S = 60.0
HMAX = 5.0          # max 100-yr ponding depth (ft)
FREEBOARD = 1.0


def bisect_max(f_ok, lo, hi, it=22):
    """Largest x in [lo, hi] with f_ok(x) True, assuming monotone True->False.
    Returns None if f_ok(lo) is False."""
    if not f_ok(lo):
        return None
    if f_ok(hi):
        return hi
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        if f_ok(mid):
            lo = mid
        else:
            hi = mid
    return lo


class Site:
    def __init__(self, area=5.0, imp=0.85, hsg_cn_pre=71, cn_perv=74, slope=0.02,
                 n_pre=0.24, amc3=False):
        self.area, self.imp = area, imp
        self.cn_pre, self.cn_perv = hsg_cn_pre, cn_perv
        self.cn_imp = 98.0
        if amc3:
            self.cn_pre, self.cn_perv, self.cn_imp = (E.amc3(hsg_cn_pre), E.amc3(cn_perv),
                                                      E.amc3(98.0))
        self.slope, self.n_pre = slope, n_pre
        self.flow_len = 1.3 * np.sqrt(area * 43560.0)

    def tc_pre(self, P2):
        return E.tc_tr55(100, self.n_pre, P2, self.slope, self.flow_len - 100)

    def pre(self, P, P2):
        return E.hydrograph([(self.area, self.cn_pre, self.tc_pre(P2))], P, DT_HR)

    rr_cf = 0.0     # runoff-reduction volume credited toward detention (CN modification)

    def cn_imp_for(self, P):
        """MSD CN-modification logic: lower the impervious CN so that its runoff depth
        for this storm drops by the credited runoff-reduction volume."""
        a_imp = self.area * self.imp
        if self.rr_cf <= 0:
            return self.cn_imp
        q0 = float(E.runoff_depth(P, self.cn_imp))
        target = max(q0 - self.rr_cf / (a_imp * 43560.0) * 12.0, 1e-4)
        lo, hi = 30.0, self.cn_imp
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            if float(E.runoff_depth(P, mid)) > target:
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)

    def post(self, P):
        a_imp = self.area * self.imp
        return E.hydrograph([(a_imp, self.cn_imp_for(P), 0.1),
                             (self.area - a_imp, self.cn_perv, 0.1)], P, DT_HR)


def design(site, rain, cpv=False, dmin_in=0.0, low="orifice"):
    """rain: dict with P1, P2, P100. Returns dict of design results or None."""
    t, q2_pre = site.pre(rain["P2"], rain["P2"])
    _, q100_pre = site.pre(rain["P100"], rain["P2"])
    _, in2 = site.post(rain["P2"])
    _, in100 = site.post(rain["P100"])
    nt = int(40 / DT_HR) + 1          # peaks occur well before 40 hr
    in2, in100 = in2[:nt], in100[:nt]
    Qp2, Qp100 = q2_pre.max(), q100_pre.max()
    in1 = None
    if cpv:
        _, in1 = site.post(rain["P1"])
    dmin = dmin_in / 12.0

    def trial(side):
        b = E.Basin(side)
        out = E.Outlet()
        z_next = 0.0
        res = {"side": side}
        if cpv:
            def lag_ok(d):
                o, s = E.route(in1, DT_S, b, E.Outlet().add("orifice", d, 0.0))
                return E.centroid(t, o) - E.centroid(t, in1) >= 24.0
            d0 = bisect_max(lag_ok, max(dmin, 1.5 / 12), 2.0)
            if d0 is None:
                d0 = max(dmin, 1.5 / 12)
                res["cpv_flag"] = "min orifice cannot give 24-hr lag"
            out.add("orifice", d0, 0.0)
            o1, s1 = E.route(in1, DT_S, b, out)
            res["d_cpv_in"] = d0 * 12
            res["lag_hr"] = E.centroid(t, o1) - E.centroid(t, in1)
            z_next = s1.max()
        # 2-yr stage: joint search. Each candidate 2-yr element must keep the 2-yr peak
        # at or below pre-development; the 100-yr weir (crest at the 2-yr WSE) is then
        # sized to the largest length meeting the 100-yr limit. Keep the candidate that
        # gives the lowest 100-yr WSE.
        base_parts = list(out.parts)
        lo_size = max(dmin, 1.5 / 12)
        cands = [(None, 0.0)] if cpv else []
        cands += [(low, d / 12) for d in np.geomspace(lo_size * 12, 36, 10)]
        if not cpv and dmin >= 12 / 12:
            # small-basin alternative allowed by Madison Co. Sec. 114.023(I): rectangular weir
            cands += [("weir", L) for L in np.geomspace(0.05, 6, 8)]
        best = None

        def refine_list(best_kind, best_size):
            same = sorted(sz for k, sz in cands if k == best_kind)
            if best_kind is None or best_size not in same:
                return []
            i = same.index(best_size)
            lo_ = same[max(i - 1, 0)]
            hi_ = same[min(i + 1, len(same) - 1)]
            return [(best_kind, x) for x in np.linspace(lo_, hi_, 9)]

        for pass_ in range(2):
          todo = cands if pass_ == 0 else refine_list(*best["_cand"]) if best else []
          for kind, size in todo:
            parts = base_parts + ([(kind, size, z_next)] if kind else [])
            oo = E.Outlet(); oo.parts = parts
            o2, s2 = E.route(in2, DT_S, b, oo)
            if o2.max() > Qp2 * 1.0001:
                continue
            z2 = s2.max()

            def ok100(L, parts=parts, z2=z2):
                o3 = E.Outlet(); o3.parts = parts + [("weir", L, z2)]
                o, _ = E.route(in100, DT_S, b, o3)
                return o.max() <= Qp100 * 1.0001
            L = bisect_max(ok100, 0.05, 60.0, it=14)
            if L is None:
                continue
            o3 = E.Outlet(); o3.parts = parts + [("weir", L, z2)]
            o100, s100 = E.route(in100, DT_S, b, o3)
            if best is None or s100.max() < best["wse100"]:
                best = dict(parts=parts + [("weir", L, z2)],
                            low_outlet=(kind, size * 12 if kind == "orifice" else size, z_next),
                            weir_L=L, weir_z=z2, wse2=z2, wse100=s100.max(),
                            q2_out=o2.max(), q100_out=o100.max(), _s100=s100,
                            _cand=(kind, size))
        if best is None:
            return None, "no outlet meets both 2-yr and 100-yr limits"
        s100 = best.pop("_s100")
        best.pop("_cand", None)
        res.update(best)
        res.update(storage_cf=b.vol_at(s100.max()),
                   footprint_sf=b.area_at(s100.max() + FREEBOARD))
        # drawdown: hours from 100-yr peak stage until stage < 0.1 ft
        ipk = int(np.argmax(s100))
        below = np.where(s100[ipk:] < 0.1)[0]
        res["drain_hr"] = below[0] * DT_HR if len(below) else np.inf
        return res, None

    # smallest bottom side meeting WSE100 <= HMAX
    def feasible(side):
        r, _ = trial(side)
        return r is not None and r["wse100"] <= HMAX
    lo, hi = 5.0, 600.0
    if not feasible(hi):
        r, why = trial(hi)
        return {"error": why or "needs > HMAX even at max size"}
    for _ in range(13):
        mid = 0.5 * (lo + hi)
        if feasible(mid):
            hi = mid
        else:
            lo = mid
    r, _ = trial(hi)
    r.update(Qpre2=Qp2, Qpre100=Qp100, Qin2=in2.max(), Qin100=in100.max(),
             Vin100_cf=in100.sum() * DT_S, Vpre100_cf=q100_pre.sum() * DT_S,
             tc_pre_min=site.tc_pre(rain["P2"]) * 60)
    return r
