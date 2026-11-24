# (3) Query-chosen coordinates of a Haar-rotated block with b-bit Lloyd-Max scalar codes: simulated normalised error
# d * E(T - Dhat.y)^2 / |y|^2  (the paper 2610.24890's "normalized risk"; 1/(4^R-1) is the query-independent optimum).
# Pair law used: u uniform on the sphere; z = R y = |y| (c u + sqrt(1-c^2) xi), xi uniform on the sphere of u-perp (exact, see law.py).
import numpy as np, math
rng=np.random.default_rng(11)
SQ=math.sqrt
def Phibar(z): return 0.5*math.erfc(z/SQ(2))
def phi(z): return math.exp(-z*z/2)/SQ(2*math.pi)
# Lloyd-Max for N(0,1): thresholds and levels, 1..4 bits (computed by Lloyd iterations)
def lloyd(bits,it=400):
    L=2**bits; lev=np.linspace(-2,2,L)
    xs=np.linspace(-8,8,200001); w=np.exp(-xs*xs/2)
    for _ in range(it):
        thr=(lev[1:]+lev[:-1])/2; idx=np.searchsorted(thr,xs)
        lev=np.array([ (w[idx==k]*xs[idx==k]).sum()/w[idx==k].sum() for k in range(L)])
    thr=(lev[1:]+lev[:-1])/2; idx=np.searchsorted(thr,xs)
    D=(w*(xs-lev[idx])**2).sum()/w.sum()
    return thr,lev,D
LM={b:lloyd(b) for b in (1,2,3,4)}
print("Lloyd-Max MSE:",{b:round(LM[b][2],4) for b in LM})
def run(d,f,b,c,select,trials=4000):
    m=int(round(f*d)); thr,lev,D=LM[b]; err=np.empty(trials)
    for k in range(trials):
        u=rng.standard_normal(d); u/=np.linalg.norm(u)
        xi=rng.standard_normal(d); xi-=(xi@u)*u; xi/=np.linalg.norm(xi)
        z=(c*u+SQ(1-c*c)*xi)*SQ(d)          # |y|=1, coordinates of unit variance
        S=np.argsort(-np.abs(u))[:m] if select else np.arange(m)
        code=lev[np.searchsorted(thr,z[S])]
        E=(u[S]**2).sum()
        T=(u[S]@code)/((1-D)*E)/SQ(d)      # linear (Bussgang) estimator of c
        err[k]=T-c
    return d*(err**2).mean(), d*err.mean()**2
d=256
print("\n read rate R | scheme                          | normalised error at cos(Delta,y)=0 / 0.1 / 0.3 | model [(1-E_S)+tan^2 phi_b]/E_S | query-independent optimum 1/(4^R-1)")
def model(f,b,select):
    from math import erfc
    def zq(f):
        lo,hi=0.0,10.0
        for _ in range(80):
            mid=(lo+hi)/2
            if 2*Phibar(mid)>f: lo=mid
            else: hi=mid
        return (lo+hi)/2
    E=1.0 if f>=1 else (2*(zq(f)*phi(zq(f))+Phibar(zq(f))) if select else f)
    D=LM[b][2]; return ((1-E)+D/(1-D))/E
for R,schemes in ((0.25,[(0.25,1,False),(0.25,1,True),(0.125,2,True)]),
                  (0.5,[(0.5,1,False),(0.5,1,True),(0.25,2,True)]),
                  (1.0,[(1.0,1,False),(0.5,2,True),(1/3,3,True)]),
                  (2.0,[(1.0,2,False),(2/3,3,True),(0.5,4,True)])):
    for f,b,sel in schemes:
        res=[run(d,f,b,c,sel)[0] for c in (0.0,0.1,0.3)]
        name=("top %.3f of coords by |u_i| at %d bit"%(f,b)) if sel else ("fixed %.3f of coords at %d bit"%(f,b))
        print("   %.2f      | %-31s |  %.3f / %.3f / %.3f                         | %.3f                           | %.3f"%(R,name,res[0],res[1],res[2],model(f,b,sel),1/(4**R-1)))
