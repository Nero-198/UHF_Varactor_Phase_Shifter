import numpy as np, glob, sys
import os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..")); import rtps
Vs=[0,0.5,1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6,7,8,9,10,11,12,13]
def load(v):
    d=np.loadtxt(f"sp_{v:g}",skiprows=1); f=d[:,0]
    return f, d[:,1]+1j*d[:,2], d[:,3]+1j*d[:,4], d[:,5]+1j*d[:,6]
f,_,_,_=load(0)
S21=np.array([load(v)[2] for v in Vs]); S11=np.array([load(v)[1] for v in Vs])
p=dict(rtps.DEFAULT,L35=11e-9,L50=16e-9,Csh=13e-12,Ls=22e-9,Cpad=0.45e-12)
cs=lambda v: (8.36e-12/(1+v/7.95)**3.96+1.15e-12)
P21=np.array([rtps.two_stage(v,v,dict(p,cfun=cs)).s(f)[:,1,0] for v in Vs])
Pt=np.array([rtps.two_stage(v,v,p).s(f)[:,1,0] for v in Vs])   # C-V table model (published)
band=(f>=470e6)&(f<=550e6)
def summ(S,name):
    ph=np.degrees(np.unwrap(np.angle(S),axis=0)); r=(ph.max(0)-ph.min(0))[band]
    il=-20*np.log10(abs(S[:,band]))
    print(f"{name:28s} range min {r.min():6.1f} deg  max {r.max():6.1f}   IL {il.min():.2f}-{il.max():.2f} dB")
    return ph
a=summ(S21,"ngspice (SPICE varactor)"); b=summ(P21,"python (SPICE varactor)"); c=summ(Pt,"python (C-V table, report)")
d=(a-a[0])-(b-b[0]); print("max |phase diff| ngspice vs python same model: %.2f deg"%abs(d[:,band]).max())
print("max |S21 dB diff|: %.2f dB"%abs(20*np.log10(abs(S21[:,band]))-20*np.log10(abs(P21[:,band]))).max())
print("S11 worst (ngspice): %.1f dB"%(20*np.log10(abs(S11[:,band]))).max())
# C-V model check
tab=np.array([rtps.c_smv1234(v) for v in Vs]); sp=np.array([cs(v) for v in Vs])
print("C-V: SPICE formula vs datasheet table max err %.1f%%"%(100*abs(sp/tab-1).max()))
