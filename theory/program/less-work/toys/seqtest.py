# Direction 3 check: in the calibrated Gaussian model, how far is "drop when estimate + psi*spread < bar" with ONE psi
# from the optimal sequential one-sided test (posterior threshold per level from the dynamic programme)?
# A row's height z ~ N(0,1) in its cluster; bar at zeta; level l explains share th[l] of the variance; bytes per level b[l].
import numpy as np, math
_erfc=np.vectorize(math.erfc)
def Phibar(x): return 0.5*_erfc(np.asarray(x,float)/math.sqrt(2))
M=np.linspace(-6,8,1121); dM=M[1]-M[0]
_KC={}
def kernel(var):
    var=round(var,9)
    if var in _KC: return _KC[var]
    k=np.exp(-(M[:,None]-M[None,:])**2/(2*var))/math.sqrt(2*math.pi*var)*dM   # k[i,j]: from M[j] to M[i]
    _KC[var]=k
    return k
def forward(th,b,zeta,keep):   # keep[l]: boolean mask over M at level l (after reading level l)
    dens=np.zeros_like(M); 
    # level 0: after the first read
    dens=np.exp(-M*M/(2*th[0]))/math.sqrt(2*math.pi*th[0])
    bytes_=b[0]; miss=0.0
    for l in range(len(th)):
        if th[l]>=1: break
        p=Phibar((zeta-M)/math.sqrt(1-th[l]))
        miss+=(dens*(~keep[l])*p).sum()*dM
        dens=dens*keep[l]
        bytes_+=b[l+1]*dens.sum()*dM
        if th[l+1]<1:
            dens=kernel(th[l+1]-th[l])@dens
    return bytes_,miss
def const_psi(th,b,zeta,psi):
    keep=[M+psi*math.sqrt(max(1-t,0))>=zeta for t in th]
    return forward(th,b,zeta,keep)
def optimal(th,b,zeta,lam):
    L=len(th); V=[None]*L; keep=[None]*L
    V[L-1]=np.zeros_like(M)
    for l in range(L-2,-1,-1):
        drop=lam*Phibar((zeta-M)/math.sqrt(1-th[l]))
        if th[l+1]<1: ev=kernel(th[l+1]-th[l]).T@V[l+1]
        else: ev=np.zeros_like(M)
        cont=b[l+1]+ev
        keep[l]=cont<drop; V[l]=np.minimum(drop,cont)
    keep[L-1]=np.ones_like(M,bool)
    return forward(th,b,zeta,keep),keep
def psi_of_keep(th,zeta,keep):
    out=[]
    for l,k in enumerate(keep[:-1]):
        if k.any() and not k.all(): out.append((zeta-M[k.argmax()])/math.sqrt(1-th[l]))
        else: out.append(float('nan'))
    return out
# stream of chapter 0: key (2 B), deterministic levels ending at 4,8,12,16,24,32 B, randomised at 56,96,160,256 B, then the f16 vector (2n = 1536 B)
b=[2,4,4,4,4,8,8,24,40,64,96,1536]
for name,th in (("schedule A (16 B level explains 0.78)",[0.10,0.35,0.55,0.68,0.78,0.86,0.90,0.95,0.975,0.99,0.997,1.0]),
                ("schedule B (16 B level explains 0.84, key 0.05)",[0.05,0.45,0.65,0.77,0.84,0.90,0.93,0.965,0.985,0.994,0.998,1.0])):
    print(name)
    for zeta in (3.0,4.0):
        pn=float(Phibar(zeta))
        for psi in (3.0,4.0):
            by,mi=const_psi(th,b,zeta,psi)
            # match the miss probability with the optimal rule by bisection on lam
            lo,hi=1e2,1e12
            for _ in range(34):
                lam=math.sqrt(lo*hi); (bo,mo),keep=optimal(th,b,zeta,lam)
                if mo>mi: lo=lam
                else: hi=lam
            ps=psi_of_keep(th,zeta,keep)
            print("  bar %.1f, psi=%.1f: one psi reads %.2f B/row, misses %.2f%% of rows above the bar | optimal test at the same misses reads %.2f B/row (%.1f%% fewer); its psi by level: %s"%(
                zeta,psi,by,100*mi/pn,bo,100*(1-bo/by)," ".join("%.1f"%x for x in ps)))
