import pickle,numpy as np,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
res=pickle.load(open("sweep.pkl","rb")); res7=[r for r in res if r["tag"].endswith("_7628")]; res=[r for r in res if not r["tag"].endswith("_7628")]; VB=np.round(np.arange(0,13.01,0.25),3)
nom={r["band"]:r for r in res7}
for b,r in nom.items():
    ph=r['_ph']
    for vmax in (10.5,11.5,12.0,13.0):
        k=int(vmax/0.25); print(b,vmax,"range_min",round(float(np.abs(ph[k]-ph[0]).min()),1))
# figures
fig,ax=plt.subplots(1,3,figsize=(14,4))
for b,r in nom.items():
    ph=r['_ph']; ph=ph-ph[0]; fc=len(r['_fr'])//2
    ax[0].plot(VB,-ph[:,fc],label=f"{b} {r['_fr'][fc]/1e6:.0f} MHz")
    ax[1].plot(VB[:-1]+0.125,np.abs(np.diff(ph[:,fc]))/0.25,label=b)
    ax[2].plot(r['_fr']/1e6,np.abs(ph[-1]-ph[0]),label=b)
ax[0].set(xlabel="varactor bias V",ylabel="relative phase delay (deg)",title="2-stage phase vs bias (band center)")
ax[1].set(xlabel="varactor bias V",ylabel="deg/V",title="sensitivity dφ/dV (band center)")
ax[2].axhline(360,color='k',ls='--'); ax[2].set(xlabel="MHz",ylabel="deg",title="phase range 0–13 V vs freq")
for a in ax: a.grid(alpha=.3); a.legend()
plt.tight_layout(); plt.savefig("val_phase_curve.png",dpi=110)
# parasitic sweep bar
fig,ax=plt.subplots(figsize=(10,4))
tags=[r['tag'].split('_',1)[1] for r in res if r['band']=='LOW']
x=np.arange(len(tags))
for i,b in enumerate(("LOW","MID","HIGH")):
    ax.bar(x+(i-1)*0.27,[r['range_min'] for r in res if r['band']==b],0.27,label=b)
ax.axhline(360,color='k',ls='--'); ax.set_xticks(x,tags,rotation=20); ax.set_ylabel("min phase range in band (deg)")
ax.set_ylim(300,430); ax.legend(); ax.set_title("Layout parasitic / inductor-Q sensitivity (ngspice)"); ax.grid(axis='y',alpha=.3)
plt.tight_layout(); plt.savefig("val_parasitic.png",dpi=110)
# bias step
a=np.loadtxt("step.txt",skiprows=1) if open("step.txt").readline().strip()[0].isalpha() else np.loadtxt("step.txt")
print(a.shape)
# bias step figure
a=np.loadtxt("step.txt")
t=a[:,0]; fig,ax=plt.subplots(figsize=(7,3.6))
ax.plot(t*1e3,a[:,1],label="CTRL (DAC)"); ax.plot(t*1e3,a[:,2],label="op-amp + input (after 10k/1µF)")
ax.plot(t*1e3,a[:,4],label="varactor bias (×4, after 1k/100nF)")
ax.set(xlim=(0,120),xlabel="ms",ylabel="V",title="LM358 bias driver step 0→3.3 V (ngspice)"); ax.grid(alpha=.3); ax.legend()
plt.tight_layout(); plt.savefig("val_bias_step.png",dpi=110)
