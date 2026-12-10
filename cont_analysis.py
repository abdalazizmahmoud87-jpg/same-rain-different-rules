"""H3 analysis of the 35-yr continuous run (1991-2025, STL hourly): FDC figure + metrics table."""
import numpy as np, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
q = dict(np.load("cont_flows.npz"))
YRS, DT = 35, 5 / 60
Q2 = 4.870
LAB = {"O_PRE": "Pre-development", "O_NONE": "No control", "O_EDW": "Edwardsville (rate-only)",
       "O_MAD": "Madison Co. (rate-only, wet AMC)", "O_MSD": "MSD 2027 (WQv + CPv + Qp)"}
rows = []
for k, x in q.items():
    hrs = lambda c: (x > c).sum() * DT / YRS
    # annual maxima (5-min) -> median = ~2-yr peak
    n_per_yr = len(x) // YRS
    am = np.array([x[i * n_per_yr:(i + 1) * n_per_yr].max() for i in range(YRS)])
    rows.append(dict(s=k, runoff_in=x.sum() * 300 / (5 * 43560) * 12 / YRS, wet_hr=hrs(0.01),
                     hr_low=((x > 0.01) & (x <= 0.1 * Q2)).sum() * DT / YRS,
                     h01=hrs(0.1 * Q2), h05=hrs(0.5 * Q2), q2_med=float(np.median(am)), qmax=float(am.max())))
m = json.load(open("cont_metrics.json"))
print(f"{'scenario':10s}{'runoff in/yr':>13s}{'flow hr/yr':>11s}{'hr 0.01-0.1Q2':>14s}{'hr>0.1Q2':>9s}{'hr>0.5Q2':>9s}"
      f"{'Ep0.1':>7s}{'Ep0.2':>7s}{'Ep0.5':>7s}{'med AMS':>9s}{'max':>7s}")
for r in rows:
    e = m[r["s"]]
    print(f"{r['s'][2:]:10s}{r['runoff_in']:13.2f}{r['wet_hr']:11.0f}{r['hr_low']:14.0f}{r['h01']:9.1f}{r['h05']:9.1f}"
          f"{e['Ep_0.1']:7.2f}{e['Ep_0.2']:7.2f}{e['Ep_0.5']:7.2f}{r['q2_med']:9.2f}{r['qmax']:7.1f}")
json.dump(rows, open("cont_table.json", "w"), indent=1)

# Figure: flow-duration curves
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
fig, ax = plt.subplots(figsize=(6.5, 4.2), dpi=300)
sty = {"O_PRE": ("#2b2b2b", "-", 2.0), "O_NONE": ("#9c9c9c", "--", 1.5), "O_EDW": ("#257de0", "-", 2.0),
       "O_MAD": ("#f47230", "-.", 2.0), "O_MSD": ("#00b894", "-", 2.0)}
for k in ["O_NONE", "O_MAD", "O_EDW", "O_MSD", "O_PRE"]:
    x = np.sort(q[k])[::-1]
    x = x[x > 0.001]
    hr = np.arange(1, len(x) + 1) * DT / YRS          # hours per year flow is equalled or exceeded
    c, ls, lw = sty[k]
    ax.plot(hr, x, color=c, ls=ls, lw=lw, label=LAB[k])
Q2S = json.load(open("cont_metrics_simQ2.json"))["Q2_sim"]
for f in (0.1, 0.5):
    ax.axhline(f * Q2S, color="#cfcfcf", lw=0.8, zorder=0)
    ax.text(1.9e3, f * Q2S * 1.08, f"{f}·Q$_{{2,pre}}$ (simulated)", color="#6b6b6b", fontsize=7.5, ha="right")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlim(0.1, 2e3); ax.set_ylim(0.01, 15)
ax.set_xlabel("Duration flow is equalled or exceeded (hours per year)")
ax.set_ylabel("Site discharge (cfs)")
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.grid(True, which="major", color="#ececec", lw=0.6)
ax.legend(frameon=False, fontsize=7.5, loc="lower left")
ax.set_title("Flow-duration curves, 5-ac commercial site, STL hourly rain 1991–2025", fontsize=9, loc="left")
fig.tight_layout(); fig.savefig("fig_fdc.png"); print("saved")
