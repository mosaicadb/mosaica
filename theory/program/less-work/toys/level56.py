# First randomised level (24 code bytes = 192 bits), in the plain-rule model of chapter 3 / chapter 5:
# today: block 0 (96 positions) at 2 bits, blocks 1-3 uncoded (Cauchy-Schwarz term b_j each).
# proposed: the same 192 bits spent on the query's largest rotated coordinates of every block.
import numpy as np, math, itertools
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
nj=[96,128,256,288]; dj=[n-1 for n in nj]
c1,cs=6.931,7.963            # chapter 5 opening: one block coded / several
tq={1:0.571,2:0.133*1.157**2} # tan^2 of the scalar code: 1 bit; 2 bits with the nesting factor of chapter 5 (1.157 in tan)
def today(b):
    tan0=1.65*math.sqrt(1/15)   # built block 0 at 56 B: 1.65 x sphere bound (chapter 5, 5.1)
    return c1*b[0]*tan0/math.sqrt(dj[0])+sum(b[1:]), sum(b[1:])
def prop(b,m,bits):
    var=0.0; lin=0.0
    for j in range(4):
        if m[j]==0: lin+=b[j]; continue
        E=Lam(m[j]/nj[j]); t2=((1-E)+tq[bits[j]])/E
        var+=b[j]**2*t2/dj[j]
    return cs*math.sqrt(var)+lin
for s0,label in ((0.38,"block 0 holds 38% of the sum (the model)"),(0.48,"block 0 holds 48% (the dump's level-0 means)")):
    rest=np.array(nj[1:],float)**0.5; rest=rest/rest.sum()*(1-s0)
    b=[s0]+list(rest)
    h0,unc=today(b)
    best=(9,None)
    grid=range(0,193,8)
    for bits in itertools.product((1,2),repeat=4):
        for m0 in range(0,97,8):
            for m1 in range(0,129,8):
                for m2 in range(0,257,8):
                    used=m0*bits[0]+m1*bits[1]+m2*bits[2]
                    if used>192: break
                    m3=(192-used)//bits[3]; m3-=m3%8
                    if m3>288: continue
                    h=prop(b,(m0,m1,m2,m3),bits)
                    if h<best[0]: best=(h,(m0,m1,m2,m3),bits)
    print("%s: today h=%.3f (uncoded blocks %.0f%% of it) | query-chosen coordinates, same 192 bits: h=%.3f (%.0f%%), coordinates read per block %s at %s bits"%(
        label,h0,100*unc/h0,best[0],100*(best[0]/h0-1),best[1],best[2]))
    # the same bits on FIXED subsets (no query choice): best allocation
    def propfix(b,m,bits):
        var=0.0; lin=0.0
        for j in range(4):
            if m[j]==0: lin+=b[j]; continue
            E=m[j]/nj[j]; t2=((1-E)+tq[bits[j]])/E
            term=cs*b[j]*math.sqrt(t2/dj[j])
            if term>=b[j]: lin+=b[j]
            else: var+=b[j]**2*t2/dj[j]
        return cs*math.sqrt(var)+lin
    bf=min(propfix(b,(m0,m1,m2,(192-(m0+m1+m2)*2)//2),(2,2,2,2)) for m0 in range(0,97,8) for m1 in range(0,129,8) for m2 in range(0,257,8) if (m0+m1+m2)*2<=192)
    print("      fixed subsets at 2 bits, best allocation: h=%.3f (%.0f%%)"%(bf,100*(bf/h0-1)))
