# (1) exact error law for query-selected exact coordinates, full Haar rotations.
import numpy as np, math
rng = np.random.default_rng(7)
def haar(n):
    A=rng.standard_normal((n,n)); Q,Rr=np.linalg.qr(A); return Q*np.sign(np.diag(Rr))
n=64; trials=30000; d=n-1
y=rng.standard_normal(n)*np.linspace(2,0.2,n); D=rng.standard_normal(n)*np.linspace(0.3,1.5,n)
# make the row partly aligned with the query, as a neighbour would be
y = y + 1.5*np.linalg.norm(y)*D/np.linalg.norm(D)
Dh=D/np.linalg.norm(D); v=Dh@y; rho=np.linalg.norm(y-v*Dh)
print("cos angle(Delta,y) = %.3f"%(v/np.linalg.norm(y)))
ref=rng.standard_normal((400000,d)); ref=ref[:,0]/np.linalg.norm(ref,axis=1)*math.sqrt(d)
W={0.125:[],0.25:[],0.5:[]}; ES={k:[] for k in W}; Wfix={k:[] for k in W}
for k in range(trials):
    R=haar(n); z=R@y; u=R@Dh; order=np.argsort(-np.abs(u))
    for f in W:
        m=int(f*n); S=order[:m]; E=(u[S]**2).sum()
        W[f].append(((u[S]@z[S])/E-v)/(rho*math.sqrt((1-E)/E))); ES[f].append(E)
        S0=np.arange(m); E0=(u[S0]**2).sum()   # fixed subset (the first m), ADSampling-like
        Wfix[f].append(((u[S0]@z[S0])/E0-v)/(rho*math.sqrt((1-E0)/E0)))
for f in W:
    w=np.array(W[f])*math.sqrt(d); e=np.array(ES[f]); w0=np.array(Wfix[f])*math.sqrt(d)
    q=[(np.abs(w)>c).mean() for c in (1,2,3)]; qr=[(np.abs(ref)>c).mean() for c in (1,2,3)]; q0=[(np.abs(w0)>c).mean() for c in (1,2,3)]
    print("f=%.3f top-|u|: E_S=%.3f var=%.4f tails(1,2,3)=%.4f %.4f %.5f | fixed set: var=%.4f tails=%.4f %.4f %.5f | law: var=1 tails=%.4f %.4f %.5f | corr(W^2,E_S)=%.3f"%(
        f,e.mean(),w.var(),q[0],q[1],q[2],w0.var(),q0[0],q0[1],q0[2],qr[0],qr[1],qr[2],np.corrcoef(w*w,e)[0,1]))
    print("        tan^2 phi_S: top-|u| %.3f   fixed subset %.3f   ratio %.1f"%(((1-e)/e).mean(),(1-f)/f,((1-f)/f)/((1-e)/e).mean()))
