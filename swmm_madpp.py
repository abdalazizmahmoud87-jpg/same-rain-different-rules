import sys, json, numpy as np
sys.path.insert(0, ".")
import swmm_build2 as B2, swmm_build as B
from pyswmm import Simulation
from swmm.toolkit import output, shared_enum
w = float(open("pre_width.txt").read()); YRS, DT = 35, 5/60
SC = {"MAD_PP": {"pond": B2.pond_from_base(B.PONDS["MAD"]), "lid": B2.pp_lid()}}
inp = B2.build("madpp.inp", "rain/stl_1991_2025.dat", "01/01/1991", "12/31/2025", SC, pre_width=w)
with Simulation(inp) as sim:
    for _ in sim: pass
h = output.init(); output.open(h, "madpp.out"); n = output.get_times(h, shared_enum.Time.NUM_PERIODS)
names = [output.get_elem_name(h, shared_enum.ElementType.NODE, i) for i in range(output.get_proj_size(h)[1])]
x = np.array(output.get_node_series(h, names.index("O_MAD_PP"), shared_enum.NodeAttribute.TOTAL_INFLOW, 0, n-1))
q = dict(np.load("cont2_flows.npz")); q["O_MAD_PP"] = x; np.savez_compressed("cont2_flows.npz", **q)
m = json.load(open("cont2_metrics.json")); Q2s = m["Q2_sim"]
r = {"runoff_in": x.sum()*300/(5*43560)*12/YRS, "flow_hr": (x > 0.01).sum()*DT/YRS}
for f in (0.1, 0.5):
    r[f"hr>{f}"] = (x > f*Q2s).sum()*DT/YRS
    r[f"Ep{f}"] = (np.clip(x-f*Q2s,0,None)**1.5).sum()/(np.clip(q["O_PRE"]-f*Q2s,0,None)**1.5).sum()
m["res"]["O_MAD_PP"] = r; json.dump(m, open("cont2_metrics.json", "w"), indent=1); print(r)
