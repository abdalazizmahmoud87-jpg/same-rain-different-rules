import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
OUT="figures/"
plt.rcParams.update({"font.family":"Liberation Sans","pdf.fonttype":42,"mathtext.fontset":"custom","mathtext.rm":"Liberation Sans","mathtext.it":"Liberation Sans:italic","mathtext.default":"regular","font.size":8,"axes.linewidth":0.6,"xtick.major.width":0.6,"ytick.major.width":0.6})
MM=1/25.4; W=174*MM
COL={"MSD":"#00b894","EDW":"#257de0","MAD":"#f47230","PRE":"#2b2b2b"}
NAME={"MSD":"MSD (volume-based)","EDW":"Edwardsville (rate-only)","MAD":"Madison Co. (rate-only, wet AMC)"}
CFS=0.0283168; CF=0.0283168
def save(fig,n):
    fig.savefig(OUT+f"Fig{n}.png",dpi=600); fig.savefig(OUT+f"Fig{n}.tif",dpi=600,pil_kwargs={"compression":"tiff_lzw"}); plt.close(fig)

# Fig 1 workflow
fig,ax=plt.subplots(figsize=(W,92*MM)); ax.axis("off"); ax.set_xlim(0,100); ax.set_ylim(0,64)
fig.subplots_adjust(0.005,0.005,0.995,0.995)
def box(x,y,w,h,title,body,fc="#ffffff",hc="#e6e6e6"):
    ax.add_patch(plt.Rectangle((x,y),w,h,fc=fc,ec="#333",lw=0.7))
    ax.add_patch(plt.Rectangle((x,y+h-4.2),w,4.2,fc=hc,ec="#333",lw=0.7))
    ax.text(x+w/2,y+h-2.1,title,ha="center",va="center",fontsize=7.5,fontweight="bold")
    ax.text(x+w/2,y+(h-4.2)/2,body,ha="center",va="center",fontsize=7,linespacing=1.35)
def arr(x1,y1,x2,y2): ax.annotate("",xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle="-|>",lw=0.8,color="#333",shrinkA=0,shrinkB=0,mutation_scale=8))
cols=[(0.5,"(a) Inputs"),(26.5,"(b) Compliance design"),(52.5,"(c) Performance evaluation"),(78.5,"(d) Outcome metrics")]
for x,t in cols: ax.text(x+10.5,62.2,t,ha="center",va="center",fontsize=8,fontweight="bold")
C1,C2,C3="#dbe9f6","#e4f2ea","#fbeadb"
box(0.5,41,21,18,"Stormwater codes","MSD: volume-based\n(WQv, CPv, Qp)\nEdwardsville: rate-only\nMadison County: rate-only\n(wet antecedent moisture)")
box(0.5,20.5,21,18,"Prototype site","Commercial land use\nBase case: 2.02 ha\nSweep (n = 27): 0.4–4.05 ha,\n60–90% impervious,\nHSG B, C and D")
box(0.5,1,21,17,"Design rainfall","NRCS Type II, 24 h\nNOAA Atlas 14 (MSD)\nISWS Bulletin 70 (Illinois)\n1-, 2- and 100-yr events")
box(26.5,1,21,58,"Design engine","SCS curve number runoff\n\nSCS unit hydrograph\n\nStorage-indication routing\n\nMulti-stage outlet sizing\n\nLeast-cost compliant basin\nfor each code and site\n\nVerified against HydroCAD\n\nOutput: stage–storage–\ndischarge relation,\nstorage and footprint",hc=C1)
box(52.5,31,21,28,"Continuous simulation","EPA SWMM 5.2.4 (pyswmm)\nHourly rainfall, 1991–2025\nSt. Louis Lambert Airport\nPre-development, gray and\nporous-pavement scenarios",hc=C2)
box(52.5,1,21,28,"Life-cycle costing","Capital, O&M and land\n30-yr horizon, 3% discount\nUnit costs escalated (ENR)\nand regionalized to\nSt. Louis (RSMeans CCI)",hc=C3)
box(78.5,31,21,28,"Hydrologic metrics","Mean annual runoff volume\nFlow-duration curves\nErosion potential (Ep)\n\nAll compared with\npre-development conditions",hc=C2)
box(78.5,1,21,28,"Economic metrics","Required storage\nBasin footprint\nLife-cycle cost\nGreen infrastructure\nbreak-even thresholds",hc=C3)
for y in (50,29.5,9.5): arr(21.5,y,26.5,y)
arr(47.5,45,52.5,45); arr(47.5,15,52.5,15); arr(73.5,45,78.5,45); arr(73.5,15,78.5,15)
save(fig,2)

# Fig 2 storage per impervious hectare and footprint across sweep
s=json.load(open("sweep_results.json"))
reg={"MSD":"MSD","EDW":"Edwardsville","MAD":"Madison"}
fig,axs=plt.subplots(1,2,figsize=(W,70*MM))
for j,(metric,lab) in enumerate([("st","Required storage (m³ per impervious ha)"),("fp","Basin footprint (% of site)")]):
    ax=axs[j]
    for i,c in enumerate(["EDW","MAD","MSD"]):
        for k,h in enumerate("BCD"):
            v=[ (r['storage_cf']*CF/(r['area']*r['imp']*0.40469)) if metric=="st" else r['footprint_sf']/(r['area']*43560)*100
               for r in s if r['regime']==reg[c] and r['area']>=2 and r['hsg']==h]
            x=i*4+k+np.random.default_rng(k).uniform(-0.18,0.18,len(v))
            ax.scatter(x,v,s=9,color=COL[c],alpha=[0.45,0.7,1.0][k],edgecolors="none",zorder=3)
            ax.plot([i*4+k-0.3,i*4+k+0.3],[np.median(v)]*2,color="#222",lw=1.0,zorder=4)
    ax.set_xticks([i*4+k for i in range(3) for k in range(3)]); ax.set_xticklabels(["B","C","D"]*3)
    for i,c in enumerate(["EDW","MAD","MSD"]): ax.text(i*4+1,-0.14,["Edwardsville","Madison Co.","MSD"][i],transform=ax.get_xaxis_transform(),ha="center",fontsize=7.5)
    ax.set_ylabel(lab); ax.grid(axis="y",color="#ececec",lw=0.5); [ax.spines[x].set_visible(False) for x in ("top","right")]
    ax.text(-0.12,1.02,"ab"[j],transform=ax.transAxes,fontweight="bold",fontsize=9)
fig.tight_layout(rect=(0,0.04,1,1)); save(fig,3)

# Fig 3 LCC stacked bars base case
c=json.load(open("cost_results.json"))
rows=[("MSD","G1","MSD_credit=True",0,"MSD gray\n(micropool ED)"),("MSD","PP","MSD_credit=True",2,"MSD +\nporous asphalt"),("MSD","BIO","MSD_credit=True",1,"MSD +\nbioretention"),
      ("EDW","G","EDW_credit=False",0,"Edwardsville\ngray"),("EDW","PP","EDW_credit=False",2,"Edwardsville +\nporous asphalt"),
      ("MAD","G","MAD_credit=False",0,"Madison\ngray"),("MAD","PP","MAD_credit=False",2,"Madison +\nporous asphalt")]
fig,ax=plt.subplots(figsize=(W,72*MM))
comp=[("cap","Capital","#5b5b5b",None),("om_pv","O&M (30-yr present value)","#9a9a9a","///"),("land","Land","#d0d0d0","..")]
xs=[0,1,2,3.5,4.5,6,7]
for x,(code,_,key,i,lab) in zip(xs,rows):
    a=c[key][i]; b=0
    for k,l,fc,h in comp:
        ax.bar(x,a[k]/1e6,bottom=b,color=fc,hatch=h,edgecolor="white",lw=0.6,width=0.7,label=l if x==0 else None); b+=a[k]/1e6
    ax.text(x,b+0.02,f"{b:.2f}",ha="center",fontsize=7)
    ax.plot([x-0.35,x+0.35],[-0.035,-0.035],color=COL[code],lw=3,clip_on=False)
ax.set_xticks(xs); ax.set_xticklabels([r[4] for r in rows],fontsize=7)
ax.set_ylabel("Life-cycle cost (million 2026 US$)"); ax.set_ylim(0,1.6)
ax.legend(frameon=False,fontsize=7,loc="upper right"); [ax.spines[x].set_visible(False) for x in ("top","right")]; ax.grid(axis="y",color="#ececec",lw=0.5); ax.set_axisbelow(True)
fig.tight_layout(); save(fig,4)

# Fig 4 FDC codes, Fig 5 GI panels (SI)
q=dict(np.load("cont2_flows.npz")); Q2S=json.load(open("cont2_metrics.json"))["Q2_sim"]; YRS,DT=35,5/60
def fdc(x):
    x=np.sort(x)[::-1]; x=x[x>0.001]; return np.arange(1,len(x)+1)*DT/YRS, x*CFS
fig,ax=plt.subplots(figsize=(W*0.62,78*MM))
st={"O_NONE":("#9c9c9c","--","No control"),"O_MAD":(COL["MAD"],"-.",NAME["MAD"]),"O_EDW":(COL["EDW"],"-",NAME["EDW"]),"O_MSD":(COL["MSD"],"-",NAME["MSD"]),"O_PRE":(COL["PRE"],"-","Pre-development")}
for k,(cc,ls,l) in st.items(): ax.plot(*fdc(q[k]),color=cc,ls=ls,lw=1.4,label=l)
for f in (0.1,0.5): ax.axhline(f*Q2S*CFS,color="#cfcfcf",lw=0.6,zorder=0); ax.text(2.2e3,f*Q2S*CFS*1.1,f"{f}·Q$_{{2,pre}}$",fontsize=7,ha="right",color="#666")
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.1,2.5e3); ax.set_ylim(3e-4,0.4)
ax.set_xlabel("Duration flow is equalled or exceeded (h yr$^{-1}$)"); ax.set_ylabel("Site discharge (m³ s$^{-1}$)")
ax.legend(frameon=False,fontsize=7,loc="lower left"); ax.grid(True,which="major",color="#ececec",lw=0.5); [ax.spines[x].set_visible(False) for x in ("top","right")]
fig.tight_layout(); save(fig,5)
fig,axs=plt.subplots(1,3,figsize=(W,68*MM),sharey=True)
for j,(ax,cc) in enumerate(zip(axs,["EDW","MAD","MSD"])):
    ax.plot(*fdc(q["O_PRE"]),color=COL["PRE"],lw=1.3,label="Pre-development")
    ax.plot(*fdc(q[f"O_{cc}"]),color=COL[cc],lw=1.3,label="Least-cost gray")
    ax.plot(*fdc(q[f"O_{cc}_PP"]),color=COL[cc],lw=1.3,ls="--",label="Gray + porous asphalt")
    for f in (0.1,0.5): ax.axhline(f*Q2S*CFS,color="#cfcfcf",lw=0.6,zorder=0)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.1,2.5e3); ax.set_ylim(3e-4,0.4)
    ax.set_title(["Edwardsville","Madison Co.","MSD"][j],fontsize=8,loc="left"); ax.grid(True,which="major",color="#ececec",lw=0.5); [ax.spines[x].set_visible(False) for x in ("top","right")]
    ax.text(-0.08 if j else -0.25,1.05,"abc"[j],transform=ax.transAxes,fontweight="bold",fontsize=9)
axs[0].set_ylabel("Site discharge (m³ s$^{-1}$)"); axs[1].set_xlabel("Duration flow is equalled or exceeded (h yr$^{-1}$)")
h,l=axs[0].get_legend_handles_labels(); fig.legend(h,["Pre-development","Least-cost gray design","Same code + porous asphalt (WQv)"],frameon=False,fontsize=7,ncol=3,loc="upper center")
fig.tight_layout(rect=(0,0,1,0.9)); save(fig,6)

# Fig 6 sweep: cost vs hydrologic outcome (27 sites)
C=json.load(open("sweep2_cont.json")); K={(r['area'],r['imp'],r['hsg']):r for r in json.load(open("sweep2_cost.json"))}
fig,axs=plt.subplots(1,2,figsize=(W,72*MM))
mk={"":"o","_PP":"^"}
for sc,cc in [("EDW","EDW"),("MAD","MAD"),("MSD","MSD")]:
    for suf in ("","_PP"):
        lcc=[K[(r['area'],r['imp'],r['hsg'])][sc+suf]/K[(r['area'],r['imp'],r['hsg'])]["MSD"] for r in C]
        vol=[r['s'][sc+suf]['runoff_in']*25.4 for r in C]; dur=[r['s'][sc+suf]['flow_hr']/r['s']['PRE']['flow_hr'] for r in C]
        lab=f"{['Edwardsville','Madison Co.','MSD'][['EDW','MAD','MSD'].index(sc)]}{' + PA' if suf else ' gray'}"
        axs[0].scatter(lcc,vol,s=12,marker=mk[suf],facecolor=COL[cc] if not suf else "white",edgecolor=COL[cc],lw=0.8,label=lab)
        axs[1].scatter(lcc,dur,s=12,marker=mk[suf],facecolor=COL[cc] if not suf else "white",edgecolor=COL[cc],lw=0.8)
pre=np.median([r['s']['PRE']['runoff_in']*25.4 for r in C])
axs[0].axhline(pre,color="#2b2b2b",lw=0.7,ls=":"); axs[0].text(0.62,pre+15,"pre-development (median)",fontsize=7)
axs[1].axhline(1,color="#2b2b2b",lw=0.7,ls=":")
axs[0].set_ylabel("Mean annual runoff (mm yr$^{-1}$)"); axs[1].set_ylabel("Flow duration / pre-development (–)"); axs[1].set_yscale("log")
for j,ax in enumerate(axs):
    ax.set_xlabel("Life-cycle cost relative to MSD gray design (–)"); ax.axvline(1,color="#bbb",lw=0.6); ax.grid(color="#ececec",lw=0.5); [ax.spines[x].set_visible(False) for x in ("top","right")]
    ax.text(-0.14,1.02,"ab"[j],transform=ax.transAxes,fontweight="bold",fontsize=9)
h,l=axs[0].get_legend_handles_labels(); fig.legend(h,l,frameon=False,fontsize=7,ncol=6,loc="upper center",handletextpad=0.2,columnspacing=0.8)
fig.tight_layout(rect=(0,0,1,0.92)); save(fig,7)
print("ok")
