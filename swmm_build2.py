"""Generalised SWMM builder: any set of post-development scenarios, each = (pond or none) + (LID or none).
Ponds are passed as exact stage-area / stage-discharge tables from the design engine."""
import sys, json
import numpy as np
sys.path.insert(0, ".")
import engine as E
import swmm_build as B

AREA, IMP = 5.0, 0.85
A_ROOF = AREA / 3.0
A_PARK = AREA * IMP - A_ROOF
Z, HTOP = 3.0, 7.0
WQV = 1.25 * (0.05 + 0.009 * 85) * AREA / 12 * 43560


def pond_tables(side, parts, dh=0.05):
    b = E.Basin(side, z=Z, hmax=HTOP, dh=0.005)
    o = E.Outlet()
    for k, sz, z in parts:
        o.add(k, sz, z)
    h = np.round(np.arange(0, HTOP + 1e-9, dh), 4)
    return h, b.area_at(h), o.q(h)


def pond_from_base(key):
    r = B.BASE[key]
    return dict(side=r["side"], parts=r["parts"])


def pp_lid(storage_cf=WQV, area_sf=A_PARK * 43560, seep_inhr=0.1, drain_hr=48.0):
    """Porous asphalt over a stone reservoir sized to hold `storage_cf` (40% voids), underdrained (HSG C)."""
    thick_in = storage_cf / (area_sf * 0.40) * 12.0
    coeff = 2.0 * np.sqrt(thick_in) / drain_hr          # n = 0.5 drain empties full layer in drain_hr
    lines = ["PP PP",
             "PP SURFACE 0.0 0.0 0.015 1.0 5",
             "PP PAVEMENT 4.0 0.16 0 100 0",
             f"PP STORAGE {thick_in:.3f} 0.667 {seep_inhr} 0",
             f"PP DRAIN {coeff:.4f} 0.5 0 6"]
    return dict(lines=lines, area_sf=area_sf, thick_in=thick_in, coeff=coeff)


def build(path, rain_file, start, end, scen, interval="1:00", cn_post_perv=74, pre_width=None,
          report_step="00:05:00"):
    """scen: dict name -> dict(pond=None|{side,parts}, lid=None|pp_lid())"""
    L = ["[TITLE]", "Same Rain, Different Rules - continuous simulation (GI scenarios)", "",
         "[OPTIONS]", "FLOW_UNITS CFS", "INFILTRATION CURVE_NUMBER", "FLOW_ROUTING KINWAVE",
         f"START_DATE {start}", "START_TIME 00:00:00", f"REPORT_START_DATE {start}", "REPORT_START_TIME 00:00:00",
         f"END_DATE {end}", "END_TIME 23:59:00", "DRY_DAYS 0", f"REPORT_STEP {report_step}",
         "WET_STEP 00:01:00", "DRY_STEP 01:00:00", "ROUTING_STEP 30", "ALLOW_PONDING NO", "",
         "[EVAPORATION]", "MONTHLY 0.03 0.05 0.09 0.14 0.18 0.21 0.22 0.19 0.14 0.09 0.05 0.03", "DRY_ONLY NO", "",
         "[RAINGAGES]", f"RG1 VOLUME {interval} 1.0 FILE \"{rain_file}\" STL IN", ""]
    flow_pre = 1.3 * np.sqrt(AREA * 43560)
    w_pre = pre_width or AREA * 43560 / flow_pre
    subs = [f"S_PRE RG1 O_PRE {AREA} 0 {w_pre:.1f} 2.0 0"]
    sa = ["S_PRE 0.012 0.24 0.05 0.20 25 OUTLET"]
    inf = ["S_PRE 71 0.5 7"]
    lidc, lidu, st, outl, cur, outf = [], [], [], [], [], ["O_PRE 0 FREE NO"]
    lid_written = False
    for name, sp in scen.items():
        tgt = f"P_{name}" if sp.get("pond") else f"O_{name}"
        lid = sp.get("lid")
        if lid:
            # LID unit occupies the parking area; remaining area = roof + landscape; all roof runoff -> LID
            rem_ac = AREA - lid["area_sf"] / 43560
            imp_rem = A_ROOF / rem_ac * 100
            subs.append(f"S_{name} RG1 {tgt} {AREA} {imp_rem:.2f} {AREA * 43560 / 300:.1f} 1.0 0")
            lidu.append(f"S_{name} PP 1 {lid['area_sf']:.0f} 0 0 100 0 * * 0")
            if not lid_written:
                lidc += lid["lines"]; lid_written = True
        else:
            subs.append(f"S_{name} RG1 {tgt} {AREA} {IMP * 100:.0f} {AREA * 43560 / 300:.1f} 1.0 0")
        sa.append(f"S_{name} 0.012 0.15 0.05 0.10 25 OUTLET")
        inf.append(f"S_{name} {cn_post_perv} 0.5 7")
        outf.append(f"O_{name} 0 FREE NO")
        if sp.get("pond"):
            h, a, q = pond_tables(sp["pond"]["side"], sp["pond"]["parts"])
            st.append(f"P_{name} 10 {HTOP} 0 TABULAR A_{name} 0 0")
            outl.append(f"R_{name} P_{name} O_{name} 0 TABULAR/DEPTH Q_{name} NO")
            cur += B._curve_lines(f"A_{name}", "STORAGE", h, a) + B._curve_lines(f"Q_{name}", "RATING", h, q)
    L += ["[SUBCATCHMENTS]"] + subs + ["", "[SUBAREAS]"] + sa + ["", "[INFILTRATION]"] + inf + [""]
    if lidc:
        L += ["[LID_CONTROLS]"] + lidc + ["", "[LID_USAGE]"] + lidu + [""]
    L += ["[OUTFALLS]"] + outf + [""]
    if st:
        L += ["[STORAGE]"] + st + ["", "[OUTLETS]"] + outl + ["", "[CURVES]"] + cur + [""]
    L += ["[REPORT]", "INPUT NO", "SUBCATCHMENTS ALL", "NODES ALL", "LINKS ALL", ""]
    open(path, "w").write("\n".join(L))
    return path
