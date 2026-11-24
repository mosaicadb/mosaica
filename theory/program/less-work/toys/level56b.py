# Same model as level56.py, with the PROVED form of the half-width: exact law for the selection part (Lemma 1.1),
# Cauchy-Schwarz with a stored norm for the coding error of the coordinates read:
#   h = c*sqrt(sum_j b_j^2 tan^2(phi_S_j)/d_j) + sum_j b_j sin(phi_b)/sqrt(E_S_j)   (+ b_j for a block not read)
import math, itertools
def Phibar(z): return 0.5*math.erfc(z/math.sqrt(2))
def phi(z): return math.exp(-z*z/2)/math.sqrt(2*math.pi)
def Lam(f):
    if f<=0: return 0.0
    if f>=1: return 1.0
    lo,hi=0.0,10.0
    for _ in range(60):
        mid=(lo+hi)/2
        if 2*Phibar(mid)>f: lo=mid
        else: hi=mid
    z=(lo+hi)/2; return 2*(z*phi(z)+Phibar(z))
nj=[96,128,256,288]; dj=[n-1 for n in nj]; c1,cs=6.931,7.963
D={1:0.3634,2:0.1175,3:0.03454,4:0.009497}
def today(b): return c1*b[0]*1.65*math.sqrt(1/15)/math.sqrt(dj[0])+sum(b[1:])
def proved(b,m,bits):
    var=0.0; lin=0.0
    for j in range(4):
        if m[j]==0: lin+=b[j]; continue
        E=Lam(m[j]/nj[j]); var+=b[j]**2*((1-E)/E)/dj[j]; lin+=b[j]*math.sqrt(D[bits[j]])/math.sqrt(E)
    return cs*math.sqrt(var)+lin
for s0 in (0.38,0.48):
    rest=[x**0.5 for x in nj[1:]]; tot=sum(rest); b=[s0]+[x/tot*(1-s0) for x in rest]
    h0=today(b)
    for budget in (192,384):
        best=(9,None,None)
        for bits in itertools.product((2,3,4),repeat=4):
            for m0 in range(0,97,8):
                for m1 in range(0,129,8):
                    for m2 in range(0,257,8):
                        used=m0*bits[0]+m1*bits[1]+m2*bits[2]
                        if used>budget: break
                        m3=min(288,(budget-used)//bits[3]); m3-=m3%8
                        h=proved(b,(m0,m1,m2,m3),bits)
                        if h<best[0]: best=(h,(m0,m1,m2,m3),bits)
        print("block 0 share %.2f, %d bits read: today (192 bits) h=%.3f | proved form h=%.3f (%.0f%%) coords %s bits %s"%(s0,budget,h0,best[0],100*(best[0]/h0-1),best[1],best[2]))
