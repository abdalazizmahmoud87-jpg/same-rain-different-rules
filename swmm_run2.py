"""35-yr run: code scenarios + GI scenarios, one model, same rain."""
import sys, json, numpy as np
sys.path.insert(0, ".")
import swmm_build2 as B2, swmm_build as B
from pyswmm import Simulation
from swmm.toolkit import output, shared_enum
pp = B2.pp_lid()
msd_pp = json.load(open("pond_msd_pp.json"))
SC = {
  "NONE": {}, "EDW": {"pond": B2.pond_from_base(B.PONDS["EDW"])}, "MAD": {"pond": B2.pond_from_base(B.PONDS["MAD"])},
  "MSD": {"pond": B2.pond_from_base(B.PONDS["MSD"])},
  "MSD_PP": {"pond": {"side": msd_pp["side"], "parts": msd_pp["parts"]}, "lid": pp},   # M3 with CN credit
  "EDW_PP": {"pond": B2.pond_from_base(B.PONDS["EDW"]), "lid": pp},                  # GI add-on, no credit
  "PP_ONLY": {"lid": pp},
}
w = float(open("pre_width.txt").read())
inp = B2.build("cont2.inp", "rain/stl_1991_2025.dat", "01/01/1991", "12/31/2025", SC, pre_width=w)
print(f"PP storage {pp['thick_in']:.2f} in stone over {pp['area_sf']:,.0f} sf, drain C {pp['coeff']:.4f}")
with Simulation(inp) as sim:
    for _ in sim: pass
h = output.init(); output.open(h, "cont2.out")
n = output.get_times(h, shared_enum.Time.NUM_PERIODS)
names = [output.get_elem_name(h, shared_enum.ElementType.NODE, i) for i in range(output.get_proj_size(h)[1])]
q = {k: np.array(output.get_node_series(h, names.index(k), shared_enum.NodeAttribute.TOTAL_INFLOW, 0, n - 1))
     for k in ["O_PRE"] + [f"O_{s}" for s in SC]}
output.close(h)
np.savez_compressed("cont2_flows.npz", **q)
YRS, DT = 35, 5 / 60
npy = len(q["O_PRE"]) // YRS
Q2s = float(np.median([q["O_PRE"][i*npy:(i+1)*npy].max() for i in range(YRS)]))
res = {}
for f in (0.1, 0.5):
    W = {k: (np.clip(x - f*Q2s, 0, None) ** 1.5).sum() for k, x in q.items()}
    for k, x in q.items():
        r = res.setdefault(k, {"runoff_in": x.sum()*300/(5*43560)*12/YRS, "flow_hr": (x > 0.01).sum()*DT/YRS})
        r[f"hr>{f}"] = (x > f*Q2s).sum()*DT/YRS; r[f"Ep{f}"] = W[k]/W["O_PRE"]
json.dump(dict(Q2_sim=Q2s, res=res), open("cont2_metrics.json", "w"), indent=1)
print(f"Q2_sim {Q2s:.2f}")
print(f"{'scenario':9s}{'runoff in/yr':>13s}{'flow hr/yr':>11s}{'hr>0.1Q2':>9s}{'Ep0.1':>7s}{'hr>0.5Q2':>9s}{'Ep0.5':>7s}")
for k, r in res.items():
    print(f"{k[2:]:9s}{r['runoff_in']:13.2f}{r['flow_hr']:11.0f}{r['hr>0.1']:9.1f}{r['Ep0.1']:7.2f}{r['hr>0.5']:9.1f}{r['Ep0.5']:7.2f}")
