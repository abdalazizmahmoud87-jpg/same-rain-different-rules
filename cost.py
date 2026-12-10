"""Life-cycle cost of gray vs GI alternatives for the base case (Run A rain).
Unit costs from published sources, escalated to July 2026 with ENR CCI."""
import sys, json
import numpy as np
sys.path.insert(0, ".")
import engine as E, design as D

P = json.load(open("gi_ponds.json"))
M = P.pop("_meta")
WQV, WQV_ROOF, A_ROOF = M["WQV"], M["WQV_ROOF"], M["A_ROOF"]
AREA, IMP = 5.0, 0.85
A_IMP = AREA * IMP
A_PARK = A_IMP - A_ROOF
A_LAND = AREA - A_IMP

# ---- ENR CCI (20-city). verified: 1997, 1999, Jun-2010, Jul-2026; TO VERIFY: 2012, 2014
CCI = dict(y1997=5826, y1999=6059, jun2010=8805, y2012=9308, y2014=9806, jul2026=14307.59)
esc = lambda base: CCI["jul2026"] / CCI[base]

# ---- capital, $/ft3 of storage, 2010$ (EPA Region 1 Opti-Tool memo, 2016; incl. 35% design/contingency, no land)
OPTI = dict(dry_pond=5.88, bio=13.37, pp_asphalt=4.60)
# ---- regionalization to St. Louis (RSMeans City Cost Index, Q1 2025, total: St. Louis 0.976, Boston 1.124)
# Opti-Tool and Houle costs are New England (Boston-area) costs; national-basis sources are scaled by the St. Louis CCI.
CCI_STL, CCI_BOS = 0.976, 1.124
R_NE = CCI_STL / CCI_BOS        # New England -> St. Louis (0.868); cf. EPA NSC BLS index 205.3/232.4 = 0.883
R_NAT = CCI_STL                 # national -> St. Louis
LAND_BASE = 150_000             # $/ac: Edwardsville commercial land listings average (~$149.5k/ac, LandSearch 2026)
UC = {k: v * esc("jun2010") * R_NE for k, v in OPTI.items()}
# hydrodynamic separator, $/cfs, 1999$ (EPA 832-F-99-017); installation ~2x unit cost (EPA 2021 inlet BMP fact sheet)
HDS_PER_CFS = dict(low=2300, mid=4750, high=7200)
HDS_INSTALL = dict(low=1.0, mid=1.0, high=2.0)
GR_SF = 10.0 * R_NAT            # extensive green roof, $/sf, EPA heat-island page ("starts at $10/sf"), not escalated
AMEND_SF = (0.49 - 0.25) * esc("y1997") * R_NAT   # compost-amended vs seeded turf, $/sf, 1997$ (UW)

# ---- O&M, $/impervious acre treated/yr, 2012$ (Houle et al. 2013, UNHSC)
OM = {k: v * esc("y2012") * R_NE for k, v in dict(pond=2380, bio=1890, pp=1080).items()}
HDS_CLEAN = 4000 * esc("y2014") * R_NAT           # $/cleanout (Kim 2014 via EPA 2021); 1 cleanout/yr base
GR_OM_SF = 1.125 * R_NAT                          # $/sf/yr, midpoint of EPA $0.75-1.50
PVF = (1 - 1.03 ** -30) / 0.03            # 30 yr, 3% real

BIO_DEPTH = 1.775                         # ft of storage per ft2 (0.75 ponding + 2.5 media x 0.25 + 1.0 stone x 0.40)
BUFFER = 10.0
Z = 3.0


def pond_land_sf(rec):
    top = rec["side"] + 2 * Z * (rec["wse100"] + D.FREEBOARD)
    return (top + 2 * BUFFER) ** 2


def wq_peak(cn_perv, area_frac=1.0):
    """Peak flow (cfs) of the post-development site for the WQ storm (P = 1.25 in)."""
    a = AREA * area_frac
    _, q = E.hydrograph([(a * IMP, 98.0, 0.1), (a * (1 - IMP), cn_perv, 0.1)], 1.25, D.DT_HR)
    return float(q.max())


Q_WQ = {80: wq_peak(80), 74: wq_peak(74)}
# green roof treats the roof; device sized for the remainder of the site
_, qrest = E.hydrograph([(A_IMP - A_ROOF, 98.0, 0.1), (A_LAND, 80, 0.1)], 1.25, D.DT_HR)
Q_WQ["rest80"] = float(qrest.max())


def hds_cost(q, lvl):
    return q * HDS_PER_CFS[lvl] * HDS_INSTALL[lvl] * esc("y1999") * R_NAT


def alt(name, pond_key, gi=None, device_q=None, hds="mid", land_val=LAND_BASE, extra_cap=0.0,
        extra_om=0.0, extra_land_sf=0.0):
    rec = P[pond_key]
    cap = rec["storage_cf"] * UC["dry_pond"] + extra_cap
    om = OM["pond"] * A_IMP + extra_om
    land_sf = pond_land_sf(rec) + extra_land_sf
    if device_q is not None:
        cap += hds_cost(device_q, hds)
        om += HDS_CLEAN
    land = land_sf / 43560 * land_val
    return dict(name=name, pond_cf=rec["storage_cf"], cap=cap, om_yr=om, om_pv=om * PVF,
                land_sf=land_sf, land=land, lcc=cap + om * PVF + land)


def gi_parts(kind):
    """capital, O&M/yr, land sf for the GI element itself"""
    if kind == "bio":
        return WQV * UC["bio"], OM["bio"] * A_IMP, WQV / BIO_DEPTH
    if kind == "pp":
        return WQV * UC["pp_asphalt"], OM["pp"] * A_IMP, 0.0
    if kind == "gr":
        sf = A_ROOF * 43560
        return sf * GR_SF, sf * GR_OM_SF, 0.0
    if kind == "amend":
        return A_LAND * 43560 * AMEND_SF, 0.0, 0.0
    raise ValueError(kind)


def msd_set(credit=True, hds="mid", land_val=LAND_BASE, micropool=True):
    """MSD alternatives. Row 0 is the gray reference.
    micropool=True: gray reference is a micropool ED pond (BMP Group 1) that treats WQv in its
    extended-detention stage, so no device is needed; residual WQv in M4/M5 also goes to the pond.
    micropool=False: gray reference is a dry ED pond + hydrodynamic separator (Group 5)."""
    dq = (lambda q: None) if micropool else (lambda q: q)
    out = []
    out.append(alt("G1 micropool ED pond (WQv in ED)" if micropool else "G2 dry ED pond + device",
                   "MSD|base", device_q=dq(Q_WQ[80]), hds=hds, land_val=land_val))
    for kind, key, label in [("bio", "bio", "M2 bioretention (WQv)"), ("pp", "pp", "M3 porous asphalt (WQv)")]:
        c, o, l = gi_parts(kind)
        out.append(alt(label, f"MSD|{key}_credit" if credit else "MSD|base", land_val=land_val,
                       extra_cap=c, extra_om=o, extra_land_sf=l))
    c, o, l = gi_parts("gr")
    out.append(alt("M4 green roof (+ pond/device for rest)", "MSD|gr_credit" if credit else "MSD|base",
                   device_q=dq(Q_WQ["rest80"]), hds=hds, land_val=land_val, extra_cap=c, extra_om=o))
    c, o, l = gi_parts("amend")
    out.append(alt("M5 amended soils (+ pond/device)", "MSD|amend", device_q=dq(Q_WQ[74]), hds=hds,
                   land_val=land_val, extra_cap=c, extra_om=o))
    c2, o2, _ = gi_parts("pp")
    out.append(alt("M6 amended soils + porous asphalt", "MSD|amend_pp_credit" if credit else "MSD|amend",
                   land_val=land_val, extra_cap=c + c2, extra_om=o + o2))
    return out


def il_set(reg, credit=True, land_val=LAND_BASE):
    out = [alt(f"{reg} gray: dry pond", f"{reg}|base", land_val=land_val)]
    for kind, label in [("bio", "bioretention (WQv)"), ("pp", "porous asphalt (WQv)")]:
        c, o, l = gi_parts(kind)
        out.append(alt(f"{reg} + {label}", f"{reg}|{kind}_credit" if credit else f"{reg}|base",
                       land_val=land_val, extra_cap=c, extra_om=o, extra_land_sf=l))
    return out


def fmt(rows, title):
    s = [f"\n{title}", f"{'alternative':38s}{'pond cf':>9s}{'capital':>11s}{'O&M PV':>11s}"
         f"{'land sf':>9s}{'land $':>10s}{'LCC':>12s}{'vs gray':>10s}"]
    g = rows[0]["lcc"]
    for r in rows:
        s.append(f"{r['name']:38s}{r['pond_cf']:9,.0f}{r['cap']:11,.0f}{r['om_pv']:11,.0f}"
                 f"{r['land_sf']:9,.0f}{r['land']:10,.0f}{r['lcc']:12,.0f}{(r['lcc'] / g - 1) * 100:+9.1f}%")
    best = min(rows, key=lambda r: r["lcc"])
    s.append(f"  least cost: {best['name']}")
    return "\n".join(s)


def breakeven_land(make, i_alt):
    """Land value ($/ac) at which alternative i_alt ties the gray option (None if never in 0-2M)."""
    def gap(v):
        rows = make(v)
        return rows[i_alt]["lcc"] - rows[0]["lcc"]
    lo, hi = 0.0, 2_000_000.0
    if gap(lo) <= 0:
        return 0.0
    if gap(hi) > 0:
        return None
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if gap(mid) > 0:
            lo = mid
        else:
            hi = mid
    return hi


def breakeven_unit(kind, pond_key_gi, gray_rows, land_val=LAND_BASE):
    """GI unit cost ($/ft3, 2026$) at which GI ties gray (all else at base)."""
    g = gray_rows[0]["lcc"]
    c, o, l = gi_parts(kind)
    r = alt("x", pond_key_gi, land_val=land_val, extra_cap=0.0, extra_om=o, extra_land_sf=l)
    return (g - r["lcc"]) / WQV


if __name__ == "__main__":
    log = []
    log.append("Escalation to Jul-2026 (ENR CCI 14,307.59): " + ", ".join(
        f"{k} x{esc(k):.3f}" for k in ["y1997", "y1999", "jun2010", "y2012", "y2014"]))
    log.append("Unit costs 2026$: " + ", ".join(f"{k} {v:.2f}/cf" for k, v in UC.items())
               + f", amend {AMEND_SF:.3f}/sf, GR {GR_SF:.2f}/sf")
    log.append("O&M 2026$/imp-ac/yr: " + ", ".join(f"{k} {v:,.0f}" for k, v in OM.items())
               + f"; HDS cleanout {HDS_CLEAN:,.0f}/yr; PV factor {PVF:.3f}")
    log.append(f"WQv {WQV:,.0f} cf; roof WQv {WQV_ROOF:,.0f} cf; Q_wq (CNperv 80) {Q_WQ[80]:.2f} cfs, "
               f"(74) {Q_WQ[74]:.2f}, rest-of-site {Q_WQ['rest80']:.2f}")
    res = {}
    for credit in (True, False):
        rows = msd_set(credit)
        res[f"MSD_credit={credit}"] = rows
        log.append(fmt(rows, f"MSD 2027 draft, CN-modification credit {'ALLOWED' if credit else 'NOT allowed'}"
                             f" (HDS mid, land $150k/ac)"))
    for reg in ("EDW", "MAD"):
        for credit in (True, False):
            rows = il_set(reg, credit)
            res[f"{reg}_credit={credit}"] = rows
            log.append(fmt(rows, f"{reg}, volume credit {'ALLOWED (hypothetical)' if credit else 'NOT allowed'}"))

    # sensitivity: gray reference = dry ED pond + device (if the micropool route were not used)
    for hds in ("low", "mid", "high"):
        rows = msd_set(True, hds=hds, micropool=False)
        res[f"MSD_device_{hds}"] = rows
        log.append(fmt(rows, f"MSD, credit allowed, WQv by device instead of micropool (HDS {hds})"))

    # what if WQv had to be met by Group 3 volume-reduction practices (no pond/device for WQv)?
    rows = msd_set(True)
    g1 = rows[0]["lcc"]
    gi_only = [r for r in rows if r["name"].startswith(("M2", "M3", "M6"))]
    b = min(gi_only, key=lambda r: r["lcc"])
    log.append(f"\nGI mandate (WQv by Group 3 only, credit allowed): least-cost = {b['name']} "
               f"LCC {b['lcc']:,.0f} = {(b['lcc'] / g1 - 1) * 100:+.1f}% vs G1")

    # land-value sensitivity and break-even
    log.append("\nLand value sweep (MSD, credit allowed, HDS mid): least-cost option")
    for v in (0, 113_000, 150_000, 350_000, 1_000_000):
        rows = msd_set(True, land_val=v)
        best = min(rows, key=lambda r: r["lcc"])
        log.append(f"  ${v:>9,}/ac: {best['name']:38s} gray {rows[0]['lcc']:,.0f}  M3 {rows[2]['lcc']:,.0f}"
                   f"  M6 {rows[5]['lcc']:,.0f}")
    log.append("\nBreak-even land value ($/ac) at which each GI option ties gray:")
    for credit in (True, False):
        for i in range(1, 6):
            be = breakeven_land(lambda v: msd_set(credit, land_val=v), i)
            nm = msd_set(credit)[i]["name"]
            log.append(f"  MSD credit={credit!s:5s} {nm:38s} "
                       + ("never (< $2M/ac)" if be is None else f"${be:,.0f}/ac"))
    for reg in ("EDW", "MAD"):
        for i in (1, 2):
            be = breakeven_land(lambda v: il_set(reg, True, land_val=v), i)
            nm = il_set(reg, True)[i]["name"]
            log.append(f"  {reg} credit=True  {nm:38s} "
                       + ("never (< $2M/ac)" if be is None else f"${be:,.0f}/ac"))

    log.append("\nBreak-even GI unit cost (2026$/ft3 of WQv storage) to tie gray, land $150k/ac:")
    gm = msd_set(True)
    for kind, key in (("bio", "MSD|bio_credit"), ("pp", "MSD|pp_credit")):
        log.append(f"  MSD credit  {kind:4s}: {breakeven_unit(kind, key, gm):6.2f}  (published {UC['bio' if kind == 'bio' else 'pp_asphalt']:.2f})")
    gmn = msd_set(False)
    for kind in ("bio", "pp"):
        log.append(f"  MSD nocred  {kind:4s}: {breakeven_unit(kind, 'MSD|base', gmn):6.2f}")
    for reg in ("EDW", "MAD"):
        g = il_set(reg, True)
        for kind in ("bio", "pp"):
            log.append(f"  {reg} credit  {kind:4s}: {breakeven_unit(kind, f'{reg}|{kind}_credit', g):6.2f}")

    # tipping point on credited volume: pond volume vs rr (MSD), and the rr at which porous asphalt ties G1
    pts = sorted([(0.0, P["MSD|base"]["storage_cf"])] +
                 [(P[k]["rr_cf"], P[k]["storage_cf"]) for k in P if k.startswith("MSD|rr")] +
                 [(P["MSD|pp_credit"]["rr_cf"], P["MSD|pp_credit"]["storage_cf"]),
                  (P["MSD|bio_credit"]["rr_cf"], P["MSD|bio_credit"]["storage_cf"])])
    log.append("\nMSD pond volume vs credited runoff-reduction volume (CN modification):")
    for rr, v in pts:
        log.append(f"  rr {rr:8,.0f} cf ({rr / WQV:4.2f} WQv) -> pond {v:8,.0f} cf "
                   f"(-{(1 - v / pts[0][1]) * 100:4.1f}%; {((pts[0][1] - v) / rr if rr else 0):.2f} cf pond per cf credit)")
    rr_a = np.array([p[0] for p in pts]); v_a = np.array([p[1] for p in pts])
    base_rec = P["MSD|base"]
    g1 = msd_set(True)[0]["lcc"]

    def gi_lcc(kind, S, f, land_val=LAND_BASE):
        """GI storage S (cf, >= WQv), credit = f*S toward detention; pond interpolated."""
        rr = f * S
        v = float(np.interp(rr, rr_a, v_a))
        side = base_rec["side"] * np.sqrt(v / base_rec["storage_cf"])   # approx. footprint scaling
        land_sf = (side + 2 * Z * (base_rec["wse100"] + D.FREEBOARD) + 2 * BUFFER) ** 2
        ucap = UC["pp_asphalt"] if kind == "pp" else UC["bio"]
        om = OM["pp"] if kind == "pp" else OM["bio"]
        gi_land = 0.0 if kind == "pp" else S / BIO_DEPTH
        return (v * UC["dry_pond"] + S * ucap + (OM["pond"] + om) * A_IMP * PVF
                + (land_sf + gi_land) / 43560 * land_val)

    log.append(f"\nTipping point: GI sized S >= WQv, credit = f x S (G1 = {g1:,.0f})")
    for kind, fs in (("pp", (0.45, 0.75, 1.0)), ("bio", (0.40, 0.80, 1.0))):
        for f in fs:
            S_grid = np.linspace(WQV, rr_a.max() / f, 300)
            l = [gi_lcc(kind, S, f) for S in S_grid]
            i = int(np.argmin(l))
            tie = next((S for S, x in zip(S_grid, l) if x <= g1), None)
            log.append(f"  {kind:3s} f={f:.2f}: min LCC {l[i]:,.0f} at S={S_grid[i] / WQV:.2f} WQv "
                       f"({(l[i] / g1 - 1) * 100:+.1f}% vs G1); ties G1 at "
                       + ("never" if tie is None else f"S={tie / WQV:.2f} WQv"))

    # G1 O&M sensitivity: micropool ED pond maintained like a retention (wet) pond
    om_wet = 3060 * esc("y2012") * A_IMP * PVF
    g1w = g1 - OM["pond"] * A_IMP * PVF + om_wet
    log.append(f"\nG1 with retention-pond O&M (Houle $3,060/imp-ac 2012$): LCC {g1w:,.0f}; "
               f"M3 {msd_set(True)[2]['lcc']:,.0f} ({(msd_set(True)[2]['lcc'] / g1w - 1) * 100:+.1f}%), "
               f"M5 {msd_set(True)[4]['lcc'] - OM['pond'] * A_IMP * PVF + om_wet:,.0f}")

    txt = "\n".join(log)
    print(txt)
    open("cost.log", "w").write(txt)
    json.dump({k: v for k, v in res.items()}, open("cost_results.json", "w"), indent=1)
