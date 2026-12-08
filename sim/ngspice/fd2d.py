"""Quasi-static 2D FD solver for GCPW cross-section: Z0, eeff."""
import numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl
def solve(w,s,h,er,t=0.035,sm=0.0,ersm=3.8,dx=0.005,W=3.0,H=1.2):
    nx=int(W/dx)+1; ny=int(H/dx)+1
    x=np.arange(nx)*dx-W/2; y=np.arange(ny)*dx
    def build(eps_on):
        eps=np.ones((ny,nx))
        if eps_on:
            eps[y<h, :]=er
            if sm>0: # soldermask conformal approx: layer above top copper/gap region
                eps[(y>=h)&(y<h+t+sm),:]=np.where(eps[(y>=h)&(y<h+t+sm),:]==1,ersm,ersm)
        V=np.full((ny,nx),np.nan)
        V[0,:]=0  # bottom ground plane (In1)
        top=(y>=h)&(y<=h+t)
        sig=np.abs(x)<=w/2; gnd=np.abs(x)>=w/2+s
        for j in np.where(top)[0]:
            V[j,sig]=1; V[j,gnd]=0
        return eps,V
    def cap(eps_on):
        eps,V=build(eps_on)
        idx=-np.ones((ny,nx),int); free=np.isnan(V); free[-1,:]=True
        idx[free]=np.arange(free.sum())
        n=free.sum(); rows=[];cols=[];vals=[];b=np.zeros(n)
        for j,i in zip(*np.where(free)):
            k=idx[j,i]; diag=0
            for dj,di in ((1,0),(-1,0),(0,1),(0,-1)):
                jj,ii=j+dj,i+di
                if jj<0 or jj>=ny or ii<0 or ii>=nx: continue  # Neumann at outer box
                e=0.5*(eps[j,i]+eps[jj,ii]); diag+=e
                if np.isnan(V[jj,ii]) or (jj==ny-1): rows.append(k);cols.append(idx[jj,ii]);vals.append(-e)
                else: b[k]+=e*V[jj,ii]
            rows.append(k);cols.append(k);vals.append(diag)
        A=sp.csr_matrix((vals,(rows,cols)),shape=(n,n))
        sol=spl.spsolve(A,b); Vf=V.copy(); Vf[free]=sol
        # energy: C = eps0 * sum eps |grad V|^2
        gx=np.diff(Vf,axis=1); gy=np.diff(Vf,axis=0)
        ex=0.5*(eps[:,1:]+eps[:,:-1]); ey=0.5*(eps[1:,:]+eps[:-1,:])
        return 8.854e-12*(np.sum(ex*gx**2)+np.sum(ey*gy**2))
    C=cap(True); C0=cap(False)
    eeff=C/C0; z=1/(3e8*np.sqrt(C*C0))
    return z,eeff
if __name__=="__main__":
    import sys
    for w,s in [(0.30,0.15),(0.32,0.15),(0.34,0.15),(0.30,0.2),(0.34,0.2),(0.36,0.2),(0.38,0.25),(0.36,0.25)]:
        z,e=solve(w,s,0.2104,4.4,dx=0.01)
        print(w,s,round(z,1),round(e,2))
