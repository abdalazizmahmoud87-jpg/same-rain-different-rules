"""Build SWMM 5.2 models for continuous simulation (H3: what reaches the stream).
Each pond is the exact design from base_results.json (Run A, same rain): its stage-area curve
and its full multi-stage stage-discharge rating are passed to SWMM as tabular curves, so SWMM
routes through exactly the structure the design engine sized."""
import sys, json
import numpy as np
sys.path.insert(0, ".")
import engine as E

BASE = json.load(open("base_results.json"))
PONDS = {"EDW": "A_same_rain|Edwardsville", "MAD": "A_same_rain|Madison Co.",
         "MSD": "A_same_rain|MSD 2027 draft"}
AREA, IMP = 5.0, 0.85
Z, HTOP = 3.0, 7.0          # side slope; storage depth (5 ft + freeboard + emergency)


def curves_for(key, dh=0.05):
    r = BASE[key]
    b = E.Basin(r["side"], z=Z, hmax=HTOP, dh=0.005)
    out = E.Outlet()
    for kind, size, z in r["parts"]:
        out.add(kind, size, z)
    h = np.round(np.arange(0, HTOP + 1e-9, dh), 4)
    area = b.area_at(h)
    q = out.q(h)
    return h, area, q


def _curve_lines(name, ctype, xs, ys):
    L = []
    for i, (x, y) in enumerate(zip(xs, ys)):
        L.append(f"{name:14s} {ctype if i == 0 else '':9s} {x:10.4f} {y:14.5f}")
    return L


def build_inp(path, rain_file=None, rain_series=None, start="01/01/1990", end="12/31/2019",
              interval="0:15", cn_post_perv=74, ponds=("EDW", "MAD", "MSD"), direct_inflow=None,
              report_step="00:05:00", wet_step="00:01:00", route_step=30, pre_width=None):
    """rain_file: SWMM user-format file (STA YYYY MM DD HH MM in); or rain_series: list of
    (datetime-str, intensity in/hr) for a TIMESERIES. direct_inflow: (times_hr, q_cfs) fed straight
    into each pond (routing-only check, no subcatchments)."""
    L = []
    L += ["[TITLE]", "Same Rain, Different Rules - continuous simulation", ""]
    L += ["[OPTIONS]", "FLOW_UNITS CFS", "INFILTRATION CURVE_NUMBER", "FLOW_ROUTING KINWAVE",
          f"START_DATE {start}", "START_TIME 00:00:00", f"REPORT_START_DATE {start}",
          "REPORT_START_TIME 00:00:00", f"END_DATE {end}", "END_TIME 23:59:00",
          "DRY_DAYS 0", f"REPORT_STEP {report_step}", f"WET_STEP {wet_step}", "DRY_STEP 01:00:00",
          f"ROUTING_STEP {route_step}", "ALLOW_PONDING NO", "SKIP_STEADY_STATE NO", ""]
    # evaporation: monthly pan-type values for St. Louis region (in/day) -- drives CN recovery only
    L += ["[EVAPORATION]", "MONTHLY 0.03 0.05 0.09 0.14 0.18 0.21 0.22 0.19 0.14 0.09 0.05 0.03",
          "DRY_ONLY NO", ""]
    subs, infil, sa = [], [], []
    if direct_inflow is None:
        if rain_file:
            L += ["[RAINGAGES]", f"RG1 VOLUME {interval} 1.0 FILE \"{rain_file}\" STL IN", ""]
        else:
            L += ["[RAINGAGES]", f"RG1 INTENSITY {interval} 1.0 TIMESERIES RAIN", ""]
        flow_pre = 1.3 * np.sqrt(AREA * 43560)            # same flow length as design.Site
        # PRE: meadow, CN 71, n = 0.24 (TR-55 sheet-flow grass), no imperviousness
        w_pre = pre_width if pre_width else AREA * 43560 / flow_pre
        subs.append(f"S_PRE RG1 O_PRE {AREA} 0 {w_pre:.1f} 2.0 0")
        sa.append("S_PRE 0.012 0.24 0.05 0.20 25 OUTLET")
        infil.append("S_PRE 71 0.5 7")
        # POST: identical copy per scenario, so every pond sees the same inflow
        flow_post = 300.0
        for s in ("NONE",) + tuple(ponds):
            tgt = "O_NONE" if s == "NONE" else f"P_{s}"
            subs.append(f"S_{s} RG1 {tgt} {AREA} {IMP * 100:.0f} {AREA * 43560 / flow_post:.1f} 1.0 0")
            sa.append(f"S_{s} 0.012 0.15 0.05 0.10 25 OUTLET")
            infil.append(f"S_{s} {cn_post_perv} 0.5 7")
        L += ["[SUBCATCHMENTS]", ";Name Rain Outlet Area %Imperv Width %Slope CurbLen"] + subs + [""]
        L += ["[SUBAREAS]", ";Sub N-Imperv N-Perv S-Imperv S-Perv PctZero RouteTo"] + sa + [""]
        L += ["[INFILTRATION]", ";Sub CurveNum Ksat(unused) DryTime(days)"] + infil + [""]
    L += ["[OUTFALLS]", "O_PRE 0 FREE NO", "O_NONE 0 FREE NO"] + [f"O_{p} 0 FREE NO" for p in ponds] + [""]
    st, outl, cur = [], [], []
    for p in ponds:
        h, area, q = curves_for(PONDS[p])
        st.append(f"P_{p} 10 {HTOP} 0 TABULAR A_{p} 0 0")
        outl.append(f"R_{p} P_{p} O_{p} 0 TABULAR/DEPTH Q_{p} NO")
        cur += _curve_lines(f"A_{p}", "STORAGE", h, area)
        cur += _curve_lines(f"Q_{p}", "RATING", h, q)
    # invert 10 ft keeps the storage above the outfalls (outfall invert 0)
    L += ["[STORAGE]", ";Name Elev MaxDepth InitDepth TABULAR Curve Apond Fevap"] + st + [""]
    L += ["[OUTLETS]", ";Name From To Offset Type Curve Gated"] + outl + [""]
    L += ["[CURVES]"] + cur + [""]
    if direct_inflow is not None:
        t, qin = direct_inflow
        L += ["[INFLOWS]"] + [f"P_{p} FLOW QIN FLOW 1.0 1.0" for p in ponds] + [""]
    ts = []
    if direct_inflow is not None:
        for ti, qi in zip(t, qin):
            hh, mm = int(ti), int(round((ti - int(ti)) * 60))
            if mm == 60:
                hh, mm = hh + 1, 0
            day = 1 + hh // 24
            ts.append(f"QIN 01/{day:02d}/2000 {hh % 24:02d}:{mm:02d} {qi:.5f}")
    if rain_series is not None:
        for d, i in rain_series:
            ts.append(f"RAIN {d} {i:.4f}")
    if ts:
        L += ["[TIMESERIES]"] + ts + [""]
    L += ["[REPORT]", "INPUT NO", "CONTROLS NO", "SUBCATCHMENTS NONE", "NODES ALL", "LINKS ALL", ""]
    open(path, "w").write("\n".join(L))
    return path
