"""Parasitic / band sweep on the ngspice deck generated from the KiCad netlist."""
import re,subprocess,os,json,sys,numpy as np
BASE=open('rtps.cir').read()
BANDS={"LOW":(470e6,550e6,dict(L35="1.1e-08",L50="1.6e-08",Ls="2.2e-08",Csh="13p")),
       "MID":(548e6,626e6,dict(L35="8.7e-09",L50="1.2e-08",Ls="1.5e-08",Csh="12p")),
       "HIGH":(626e6,710e6,dict(L35="8.7e-09",L50="1.2e-08",Ls="1.8e-08",Csh="10p"))}
VB=np.round(np.arange(0,13.01,0.25),3)
def deck(band,cpad="0.45p",ql=45,ltr=0.0,cpv="0.3p"):
    d=BASE; v=BANDS[band][2]
    out=[]
    for ln in d.splitlines():
        t=ln.split()
        if t and t[0].startswith("LL"):
            val={"1.1e-08":v["L35"],"1.6e-08":v["L50"],"2.2e-08":v["Ls"]}[t[3]]
            L=float(val); out.append(f"{t[0]} {t[1]} {t[2]} {val}"); continue
        if t and t[0].startswith("RL"):
            # series loss of the inductor above
            Lname="L"+t[0][1:]; L=float([x for x in out if x.startswith(Lname+" ")][0].split()[3])
            out.append(f"{t[0]} {t[1]} {t[2]} {2*np.pi*600e6*L/ql:.4g}"); continue
        if t and t[0].startswith("CC") and t[3]=="13p": out.append(f"{t[0]} {t[1]} {t[2]} {v['Csh']}"); continue
        if t and t[0].startswith("Cpad_"): out.append(f"{t[0]} {t[1]} {t[2]} {cpad}"); continue
        if t and t[0].startswith("Cpv_"): out.append(f"{t[0]} {t[1]} {t[2]} {cpv}"); continue
        if t and t[0].startswith("LD") and t[0].endswith("p"): out.append(f"{t[0]} {t[1]} {t[2]} {0.7e-9+ltr:.4g}"); continue
        out.append(ln)
    return "\n".join(out)
def run(tag,band,**kw):
    f0,f1,_=BANDS[band]; wd=f"sw/{tag}"; os.makedirs(wd,exist_ok=True)
    open(f"{wd}/d.cir","w").write(deck(band,**kw))
    vs=" ".join(str(x) for x in VB)
    open(f"{wd}/r.cir","w").write(f""".include d.cir
.control
set wr_singlescale
foreach v {vs}
 alterparam vb = $v
 reset
 sp lin 41 {f0-10e6} {f1+10e6} 0
 wrdata o_$v S_1_1 S_2_1
end
.endc
.end""")
    subprocess.run(["ngspice","-b","r.cir"],cwd=wd,capture_output=True)
    S21=[];S11=[]
    for x in VB:
        a=np.loadtxt(f"{wd}/o_{x}"); fr=a[:,0]
        S11.append(a[:,1]+1j*a[:,2]); S21.append(a[:,3]+1j*a[:,4])
    S21=np.array(S21); S11=np.array(S11)
    m=(fr>=f0-1)&(fr<=f1+1)
    ph=np.degrees(np.unwrap(np.angle(S21),axis=0))
    rng=np.abs(ph[-1]-ph[0])[m]
    il=-20*np.log10(np.abs(S21[:,m])); rl=20*np.log10(np.abs(S11[:,m]))
    dphi=np.abs(np.diff(ph,axis=0))/0.25    # deg/V
    return dict(tag=tag,band=band,**kw,range_min=float(rng.min()),il_min=float(il.min()),il_max=float(il.max()),
                s11_worst=float(rl.max()),dphidv_max=float(dphi[:,m].max()),
                _ph=ph[:,m],_il=il,_fr=fr[m])
if __name__=="__main__":
    res=[]
    for b in BANDS:
        res.append(run(f"{b}_nom",b))
        for c in ("0.2p","0.8p","1.2p"): res.append(run(f"{b}_cpad{c}",b,cpad=c))
        for l in (0.5e-9,1.0e-9): res.append(run(f"{b}_ltr{l}",b,ltr=l))
        for q in (30,70): res.append(run(f"{b}_q{q}",b,ql=q))
        res.append(run(f"{b}_worst",b,cpad="1.2p",ltr=1.0e-9,ql=30))
    import pickle; pickle.dump(res,open("sweep.pkl","wb"))
    for r in res: print(f"{r['tag']:18s} range_min {r['range_min']:6.1f}  IL {r['il_min']:.2f}-{r['il_max']:.2f}  S11 {r['s11_worst']:6.1f}  dphi/dV max {r['dphidv_max']:6.1f}")
