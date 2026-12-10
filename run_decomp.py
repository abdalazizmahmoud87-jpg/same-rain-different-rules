import sys, json; sys.path.insert(0,'.')
import design as D
ATL=dict(P1=2.8,P2=3.2,P100=7.8)
cases={'Rate-only, native soils (=Edwardsville, 1.5in min)':(dict(cn_perv=74),False,1.5),
       'Rate-only + MSD HSG-D soil rule':(dict(cn_perv=80),False,1.5),
       'Rate-only + CPv (native soils)':(dict(cn_perv=74),True,1.5),
       'Full MSD (HSG-D + CPv)':(dict(cn_perv=80),True,1.5),
       'Rate-only + wet AMC (=Madison, 1.5in min)':(dict(cn_perv=74,amc3=True),False,1.5)}
out={}
for n,(kw,cpv,dm) in cases.items():
    x=D.design(D.Site(**kw),ATL,cpv=cpv,dmin_in=dm); out[n]=x['storage_cf']
    print(f"{n:45s} {x['storage_cf']:7.0f} cf ({x['storage_cf']/43560:.2f} ac-ft)",flush=True)
json.dump(out,open('decomp.json','w'),indent=1)
