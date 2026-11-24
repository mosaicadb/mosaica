# Checks for direction 1: query-chosen coordinates of a Haar-rotated block.
import numpy as np, math
rng = np.random.default_rng(1)
SQ2PI = math.sqrt(2*math.pi)
def phi(z): return math.exp(-z*z/2)/SQ2PI
def Phibar(z): return 0.5*math.erfc(z/math.sqrt(2))
def zq(f):  # z with 2*Phibar(z)=f
    lo,hi=0.0,10.0
    for _ in range(80):
        mid=(lo+hi)/2
        if 2*Phibar(mid)>f: lo=mid
        else: hi=mid
    return (lo+hi)/2
def Lam(f):
    if f>=1: return 1.0
    z=zq(f); return 2*(z*phi(z)+Phibar(z))

print("== (2) Lorenz law Lambda(f): share of ||u||^2 in the top fraction f of coordinates by |u_i|")
for n in (96,128,256,288,768):
    U = rng.standard_normal((4000,n)); U/=np.linalg.norm(U,axis=1,keepdims=True)
    E = np.sort(U*U,axis=1)[:,::-1].cumsum(axis=1)
    row=[]
    for f in (0.1,0.25,1/3,0.5,2/3,0.75):
        m=int(round(f*n)); row.append("%.3f(sd %.3f)|lim %.3f"%(E[:,m-1].mean(),E[:,m-1].std(),Lam(m/n)))
    print("n=%4d "%n," ".join(row))

print("\n== (1) exact error law for query-selected exact coordinates")
# y fixed row block, Delta fixed query block, R Haar. z=Ry, u=R Delta/|Delta|. S=top m of |u|.
# claim: T=<u_S,z_S>/E_S ; T - Dhat.y = |P_perp y| * sqrt((1-E_S)/E_S) * U, U one coord of uniform unit vector in R^(n-1)
def haar(n):
    A=rng.standard_normal((n,n)); Q,Rr=np.linalg.qr(A); return Q*np.sign(np.diag(Rr))
n=64; trials=20000
y=rng.standard_normal(n)*np.linspace(2,0.2,n); D=rng.standard_normal(n)*np.linspace(0.3,1.5,n)
Dh=D/np.linalg.norm(D); v=Dh@y; rho=np.linalg.norm(y-v*Dh)
for f in (0.25,0.5):
    m=int(f*n); W=np.empty(trials); Es=np.empty(trials)
    for k in range(trials):
        # a Haar image of the pair (y,Dh): enough to rotate both by the same Haar R
        R=haar(n) if k<1500 else None
        if R is None: break
        z=R@y; u=R@Dh
        S=np.argsort(-np.abs(u))[:m]; ES=(u[S]**2).sum()
        T=(u[S]@z[S])/ES
        W[k]=(T-v)/(rho*math.sqrt((1-ES)/ES)); Es[k]=ES
    W=W[:k]; Es=Es[:k]
    d=n-1
    # U coordinate of uniform vector in R^d: var 1/d, kurtosis 3-6/(d+2)
    print("f=%.2f  E_S mean %.3f  var(W)*d = %.3f (law 1)  kurt = %.3f (law %.3f)  P(|W|sqrt(d)>2)=%.4f (law %.4f)"%(
        f,Es.mean(),W.var()*d,(W**4).mean()/W.var()**2,3-6/(d+2),(np.abs(W)*math.sqrt(d)>2).mean(),
        float((np.abs(rng.standard_normal((200000,d))[:,0]/np.linalg.norm(rng.standard_normal((200000,d)),axis=1))*math.sqrt(d)>2).mean()) if False else float('nan')))
    # corr of W with E_S (independence check)
    print("        corr(W^2,E_S) = %.3f"%np.corrcoef(W**2,Es)[0,1])
