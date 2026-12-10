import numpy as np, json, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
q = dict(np.load("cont2_flows.npz")); Q2S = json.load(open("cont2_metrics.json"))["Q2_sim"]; YRS, DT = 35, 5/60
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
fig, axs = plt.subplots(1, 3, figsize=(7.5, 3.4), dpi=300, sharey=True)
col = {"EDW": "#257de0", "MAD": "#f47230", "MSD": "#00b894"}
ttl = {"EDW": "Edwardsville", "MAD": "Madison Co.", "MSD": "MSD 2027"}
def fdc(x):
    x = np.sort(x)[::-1]; x = x[x > 0.001]; return np.arange(1, len(x)+1)*DT/YRS, x
for ax, c in zip(axs, ["EDW", "MAD", "MSD"]):
    ax.plot(*fdc(q["O_PRE"]), color="#2b2b2b", lw=1.8, label="Pre-development")
    ax.plot(*fdc(q[f"O_{c}"]), color=col[c], lw=1.8, label="Least-cost gray")
    ax.plot(*fdc(q[f"O_{c}_PP"]), color=col[c], lw=1.8, ls="--", label="Gray + porous asphalt (WQv)")
    for f in (0.1, 0.5): ax.axhline(f*Q2S, color="#cfcfcf", lw=0.7, zorder=0)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.1, 2.5e3); ax.set_ylim(0.01, 15)
    ax.set_title(ttl[c], fontsize=9, loc="left")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.grid(True, which="major", color="#ececec", lw=0.6)
axs[0].set_ylabel("Site discharge (cfs)")
axs[1].set_xlabel("Duration flow is equalled or exceeded (hours per year)")
axs[2].text(2.3e3, 0.5*Q2S*1.1, "0.5·Q$_{2,pre}$", fontsize=6.5, color="#6b6b6b", ha="right")
axs[2].text(2.3e3, 0.1*Q2S*1.1, "0.1·Q$_{2,pre}$", fontsize=6.5, color="#6b6b6b", ha="right")
h, l = axs[0].get_legend_handles_labels()
fig.legend([h[0], h[1], h[2]], ["Pre-development", "Least-cost gray (code colour)", "Pond + porous asphalt sized to WQv (MSD pond downsized by CN credit)"], frameon=False, fontsize=7, ncol=3, loc="upper center")
fig.tight_layout(rect=(0, 0, 1, 0.92)); fig.savefig("fig_fdc_gi.png")
