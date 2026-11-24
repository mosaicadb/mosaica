# (4) adaptive reverse water-filling on the query's realised energies g_i^2 (chi^2_1), ideal D(b)=4^-b.
import numpy as np, math
rng=np.random.default_rng(3)
g2=rng.standard_normal(4_000_000)**2
def curve(theta):
    R=0.5*np.log2(np.maximum(g2/theta,1.0)).mean(); D=np.minimum(g2,theta).mean(); return R,D
print("GM/AM of chi^2_1 = exp(E ln g^2) = %.4f ; e^-gamma/2 = %.4f"%(math.exp(np.log(g2).mean()),math.exp(-0.5772156649)/2))
print("ideal Gaussian codes, flat profile. R = bits read per coordinate.")
print("   R    D_fixed=4^-R   D_adaptive   var ratio  width ratio  bits saved/coord")
ths=np.exp(np.linspace(math.log(3.0),math.log(1e-4),400)); RD=np.array([curve(t) for t in ths])
for R in (0.25,0.5,1,1.5,2,3,4):
    D=np.interp(R,RD[:,0],RD[:,1]); Df=4.0**-R
    # bits the fixed order needs for the same D: R_eq = -0.5 log2 D
    print(" %4.2f   %8.5f     %8.5f    %6.3f    %6.3f     %6.3f"%(R,Df,D,D/Df,math.sqrt(D/Df),-0.5*math.log2(D)-R))

# (4b) practical: integer depths b in {0..bmax}, Lloyd-Max MSE table; choose depths by greedy marginal gain on u_i^2
LM=[1.0,0.3634,0.1175,0.03454,0.009497,0.002499]
print("\ninteger depths, Lloyd-Max distortions; statistical variance of the level error, relative to an uncoded block")
print(" read bits/coord | all coords same depth | query-chosen depths (greedy), stored depth<=3 | <=4 | <=5")
n=288
def greedy(u2,budget,bmax):
    b=np.zeros(len(u2),int); D=u2.copy()
    gains=[u2*(LM[k]-LM[k+1]) for k in range(bmax)]
    # greedy on marginal gain per bit (LM gains are decreasing in k, so greedy is optimal for this separable concave problem)
    allg=np.concatenate(gains); idx=np.argsort(-allg)[:budget]
    return u2.sum()-allg[idx].sum()
for R in (0.5,1,2,3):
    out=[]
    for bmax in (3,4,5):
        vals=[]
        for _ in range(300):
            u=rng.standard_normal(n); u2=u*u/ (u@u)
            vals.append(greedy(u2,int(R*n),bmax))
        out.append(np.mean(vals))
    fixed = LM[int(R)] if float(R).is_integer() else 0.5*(1+LM[1])  # R=0.5: half the coordinates at 1 bit, fixed set
    print("   %.1f           %.4f                 %.4f   %.4f   %.4f     width ratio (<=4): %.3f"%(R,fixed,out[0],out[1],out[2],math.sqrt(out[1]/fixed)))

# (5) unit granularity: energy of a unit = sum of k squared Gaussians. Share of energy in the top half / top quarter of units.
print("\nunit granularity: share of query energy in the top fraction of units, unit = k coordinates (chi^2_k)")
for k in (1,2,4,8,16,32):
    e=(rng.standard_normal((200000,k))**2).sum(axis=1); e=np.sort(e)[::-1]; c=e.cumsum()/e.sum()
    print(" k=%2d  top 1/4: %.3f  top 1/2: %.3f  top 3/4: %.3f   GM/AM=%.3f (bits/unit-coordinate saved at high rate %.3f)"%(k,c[len(e)//4],c[len(e)//2],c[3*len(e)//4],math.exp(np.log(e).mean())/e.mean(),-0.5*math.log2(math.exp(np.log(e).mean())/e.mean())))

# (6) non-flat profile: a_i^2 ~ i^-alpha (expected energy per coordinate, in build order); realised w_i=a_i^2 g_i^2
print("\nnon-flat profile a_i^2 ~ i^-alpha, n=256 coded coordinates: share of realised energy captured by the first m read")
n=256
for alpha in (0.0,0.5,1.0,1.5):
    a2=np.arange(1,n+1)**-alpha
    W=a2*rng.standard_normal((20000,n))**2; tot=W.sum(axis=1)
    fixed=W.cumsum(axis=1)/tot[:,None]; ad=np.sort(W,axis=1)[:,::-1].cumsum(axis=1)/tot[:,None]
    s=" alpha=%.1f "%alpha
    for m in (32,64,128):
        s+=" m=%3d: build order %.3f, query order %.3f (unread energy ratio %.2f);"%(m,fixed[:,m-1].mean(),ad[:,m-1].mean(),(1-ad[:,m-1].mean())/(1-fixed[:,m-1].mean()))
    print(s)
