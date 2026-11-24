# (7) Is data-adaptive choice of the next coordinate worth anything in the Gaussian model?
# Row score s = sum_i X_i, X_i ~ N(0,w_i) independent (query-weighted coordinates). Reading coordinate i costs c_i.
# A reader may at any time DROP the row (pays lam * P(s>=t | read so far)) or read one more coordinate of its choice
# (the choice may depend on everything read). After all coordinates are read the row is decided exactly at no further cost.
# Exact DP over (set read, posterior mean) on a grid; Gauss-Hermite for the expectation.
import numpy as np, math, itertools
def Phibar(x): 
    return 0.5*np.vectorize(math.erfc)(x/math.sqrt(2))
gh_x,gh_w=np.polynomial.hermite_e.hermegauss(41); gh_w=gh_w/gh_w.sum()
def solve(w,c,t,lam,restrict=None,M=np.linspace(-6,8,1401)):
    n=len(w); V=sum(w); full=(1<<n)-1; val={}; arg={}
    val[full]=np.zeros_like(M)
    for size in range(n-1,-1,-1):
        for S in [s for s in range(1<<n) if bin(s).count("1")==size]:
            T=sum(w[i] for i in range(n) if S>>i&1); rem=V-T
            drop=lam*Phibar((t-M)/math.sqrt(rem))
            best=None; besti=None
            cand=[i for i in range(n) if not S>>i&1]
            if restrict is not None:   # forced order: read the first unread coordinate of the given order
                cand=[[i for i in restrict if not S>>i&1][0]]
            conts=[]
            for i in cand:
                nxt=val[S|1<<i]
                ev=sum(gw*np.interp(M+math.sqrt(w[i])*gx,M,nxt) for gx,gw in zip(gh_x,gh_w))
                conts.append(c[i]+ev)
            conts=np.array(conts); k=conts.argmin(axis=0); cont=conts.min(axis=0)
            val[S]=np.minimum(drop,cont); arg[S]=(np.array(cand)[k],cont<drop,conts)
    return val,arg,M
def report(name,w,c,t,lam):
    n=len(w)
    val,arg,M=solve(w,c,t,lam)
    order=sorted(range(n),key=lambda i:-w[i]/c[i])
    val_s,_,_=solve(w,c,t,lam,restrict=order)
    worst=sorted(range(n),key=lambda i:w[i]/c[i])
    val_w,_,_=solve(w,c,t,lam,restrict=worst)
    i0=np.searchsorted(M,0.0)
    # states (S,m) in the continuation region where the optimal next coordinate is not the best remaining ratio
    viol=0; tot=0; maxgain=0.0
    for S,(k,cont,conts) in arg.items():
        cand=[i for i in range(n) if not S>>i&1]
        if len(cand)<2: continue
        best=max(cand,key=lambda i:w[i]/c[i]); jb=cand.index(best)
        inside=cont&(np.abs(M)<5)
        tot+=inside.sum(); bad=inside&(k!=best)
        # only count if strictly better by more than numerical tolerance
        gain=(conts[jb]-conts.min(axis=0))[inside]
        viol+=(gain>1e-6).sum(); maxgain=max(maxgain,gain.max() if gain.size else 0)
    print("%-28s cost at start: adaptive optimum %.5f | sorted by w/c %.5f | reverse order %.5f | states where another coordinate is strictly better: %d of %d (largest gain %.2e)"%(
        name,val[0][i0],val_s[0][i0],val_w[0][i0],viol,tot,maxgain))
w=[0.40,0.25,0.15,0.10,0.06,0.04]
report("equal costs, t=2.5, lam=200",w,[1]*6,2.5,200.0)
report("equal costs, t=3.5, lam=2000",w,[1]*6,3.5,2000.0)
report("equal costs, t=1.0, lam=20",w,[1]*6,1.0,20.0)
w2=[0.2]*5
report("flat weights",w2,[1]*5,2.5,200.0)
report("unequal costs",[0.40,0.25,0.15,0.10,0.06,0.04],[3,1,1,2,1,1],2.5,200.0)
report("unequal costs 2",[0.45,0.30,0.25],[4,2,1],2.0,60.0)
print("\n-- settings where reading is optimal at the start (drop cost at start = lam*Phibar(t)) --")
w=[0.40,0.25,0.15,0.10,0.06,0.04]
report("equal costs, t=2.5, lam=5000",w,[1]*6,2.5,5000.0)
report("equal costs, t=3.0, lam=2e4",w,[1]*6,3.0,2e4)
report("equal costs, t=2.0, lam=300",w,[1]*6,2.0,300.0)
report("8 coords, t=2.5, lam=5000",[0.3,0.2,0.15,0.12,0.09,0.07,0.04,0.03],[1]*8,2.5,5000.0)
report("unequal costs, lam=5000",w,[3,1,1,2,1,1],2.5,5000.0)
