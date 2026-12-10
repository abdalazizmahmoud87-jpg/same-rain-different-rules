import sys, json, numpy as np
sys.path.insert(0, ".")
import swmm_build2 as B2, swmm_build as B
from pyswmm import Simulation
from swmm.toolkit import output, shared_enum
msd_pp = json.load(open("pond_msd_pp.json")); w = float(open("pre_width.txt").read())
Q2s = json.load(open("cont2_metrics.json"))["Q2_sim"]; YRS, DT = 35, 5/60
base = dict(np.load("cont2_flows.npz"))
W0 = {f: (np.clip(base["O_PRE"] - f*Q2s, 0, None)**1.5).sum() for f in (0.1, 0.5)}
out = {}
for seep in (0.0, 0.05, 0.1, 0.3):
    pp = B2.pp_lid(seep_inhr=seep)
    SC = {"MSD_PP": {"pond": {"side": msd_pp["side"], "parts": msd_pp["parts"]}, "lid": pp},
          "EDW_PP": {"pond": B2.pond_from_base(B.PONDS["EDW"]), "lid": pp}}
    inp = B2.build("seep.inp", "rain/stl_1991_2025.dat", "01/01/1991", "12/31/2025", SC, pre_width=w)
    with Simulation(inp) as sim:
        for _ in sim: pass
    h = output.init(); output.open(h, "seep.out"); n = output.get_times(h, shared_enum.Time.NUM_PERIODS)
    names = [output.get_elem_name(h, shared_enum.ElementType.NODE, i) for i in range(output.get_proj_size(h)[1])]
    for k in SC:
        x = np.array(output.get_node_series(h, names.index(f"O_{k}"), shared_enum.NodeAttribute.TOTAL_INFLOW, 0, n-1))
        r = dict(runoff=x.sum()*300/(5*43560)*12/YRS, flow_hr=(x > 0.01).sum()*DT/YRS,
                 Ep01=(np.clip(x-0.1*Q2s,0,None)**1.5).sum()/W0[0.1], Ep05=(np.clip(x-0.5*Q2s,0,None)**1.5).sum()/W0[0.5])
        out[f"{k}|seep{seep}"] = r
        print(f"{k:7s} seep {seep:4.2f} in/hr: runoff {r['runoff']:5.1f} in/yr, flow {r['flow_hr']:5.0f} hr/yr, Ep0.1 {r['Ep01']:.2f}, Ep0.5 {r['Ep05']:.2f}", flush=True)
    output.close(h)
json.dump(out, open("cont2_seep.json", "w"), indent=1)
