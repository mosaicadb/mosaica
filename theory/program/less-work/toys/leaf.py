# (8) Ceiling of positional structure: Theorem 6.20.2's leaf floor B_leaf(r) = K_D * P(A > theta_r),
# with the share theta explained by everything read before a row is touched.
# Position inside a cluster of n_c rows is worth at most log2(n_c!)/n_c bits per row; in a k-dimensional Gaussian model that explains
# at most 1 - (n_c!)^(-2/(k n_c)) of the within-cluster variance.
import numpy as np, math
def Phibar(x): return 0.5*math.erfc(x/math.sqrt(2))
def Phibar_v(x): return 0.5*np.vectorize(math.erfc)(x/math.sqrt(2))
def invPhibar(p):
    lo,hi=-10,10
    for _ in range(100):
        mid=(lo+hi)/2
        if Phibar(mid)>p: lo=mid
        else: hi=mid
    return (lo+hi)/2
def bleaf(N,k,r,th):
    T=invPhibar(k/N)
    a=np.linspace(-8,8,160001)*math.sqrt(th); da=a[1]-a[0]
    dens=np.exp(-a*a/(2*th))/math.sqrt(2*math.pi*th)
    p=Phibar_v((T-a)/math.sqrt(1-th))
    joint=np.cumsum((dens*p)[::-1])[::-1]*da      # P(A>a, U>=T)
    target=r*k/N
    i=np.searchsorted(-joint,-target)             # joint decreasing in a
    return N*Phibar(a[i]/math.sqrt(th))
N=1_000_000; kk=10
print("free bits per row from position: log2(n_c!)/n_c")
for nc in (250,1000,4000,16000):
    bits=sum(math.log2(i) for i in range(1,nc+1))/nc
    print("  n_c=%5d: %.2f bits; ceiling on explained within-cluster share: k=10: %.3f  k=20: %.3f  k=40: %.3f  k=55: %.3f"%(nc,bits,*(1-2**(-2*bits/k) for k in (10,20,40,55))))
print("\nleaf floor (rows that must be touched), N=1e6, k=10 targets; cluster level explains theta_c; positional structure adds share p of the rest")
print(" theta_c  recall | no positional | p=0.25 (16 sub-clusters, measured K^-0.106) | p=0.445 (ceiling k=20,n_c=1000) | ratios")
for thc in (0.30,0.45,0.60,0.75):
    for r in (0.9,0.95):
        b0=bleaf(N,kk,r,thc); b1=bleaf(N,kk,r,thc+0.25*(1-thc)); b2=bleaf(N,kk,r,thc+0.445*(1-thc))
        print("  %.2f    %.2f   | %9.0f     | %9.0f                                  | %9.0f                      | %.1fx  %.1fx"%(thc,r,b0,b1,b2,b0/b1,b0/b2))
print("\nceiling by effective dimension k (n_c=1000, position worth 8.53 bits a row; 16 sub-clusters worth 4 bits), recall 0.9")
bits=sum(math.log2(i) for i in range(1,1001))/1000
print(" k    theta_c | rows: none | 16 sub-clusters (4 bits) | whole positional budget (8.53 bits) | + 8 bits/row of node summaries (16.5 bits)")
for k in (20,40,55,89):
    for thc in (0.45,0.60):
        ps=[1-2**(-2*b/k) for b in (4,bits,bits+8)]
        b0=bleaf(N,kk,0.9,thc); bs=[bleaf(N,kk,0.9,thc+p*(1-thc)) for p in ps]
        print(" %2d   %.2f    | %7.0f    | %7.0f (%.1fx)           | %7.0f (%.1fx)                      | %7.0f (%.1fx)"%(k,thc,b0,bs[0],b0/bs[0],bs[1],b0/bs[1],bs[2],b0/bs[2]))
