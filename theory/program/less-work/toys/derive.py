import numpy as np
# hier.py, section A, clusters, k = 10: share of rows (%) to mean recall .8/.9/.95
N = dict(glove=1183514, yahoo=677305, laion=1000448); K = dict(glove=592, yahoo=339, laion=500)
ex = dict(glove=(2.26,5.86,11.66), yahoo=(0.88,1.82,3.71), laion=(1.32,2.67,5.17))
sp = dict(glove=(2.25,6.51,12.56), yahoo=(1.06,2.49,4.27), laion=(1.77,4.06,7.45))
cv = dict(glove=(0.72,1.07,1.33), yahoo=(0.63,1.06,1.45), laion=(0.58,0.85,1.11))
ex100 = dict(glove=(3.31,8.54,15.94), yahoo=(1.35,2.96,5.41), laion=(1.73,4.12,7.94))
cv100 = dict(glove=(2.10,4.17,6.15), yahoo=(1.16,2.19,3.48), laion=(1.29,2.51,3.90))
a16e = dict(glove=(0.74,2.05,4.78), yahoo=(0.19,0.48,1.14), laion=(0.35,0.93,1.74))
a16c = dict(glove=(0.08,0.10,0.12), yahoo=(0.09,0.13,0.16), laion=(0.08,0.10,0.12))
a64e = dict(glove=(0.45,1.15,2.82), yahoo=(0.10,0.22,0.48), laion=(0.14,0.36,0.85))
a64c = dict(glove=(0.03,0.03,0.04), yahoo=(0.03,0.04,0.05), laion=(0.03,0.04,0.04))
for d in N:
    nb = N[d]/K[d]
    print(d, "rows/cluster %.0f" % nb)
    for i, r in enumerate((0.8,0.9,0.95)):
        print(f"  r {r}: exact-sigma rows {ex[d][i]/100*N[d]:,.0f} ({ex[d][i]/100*N[d]/nb:.1f} cl), spread {sp[d][i]/100*N[d]:,.0f}, clairv {cv[d][i]/100*N[d]:,.0f} ({cv[d][i]/100*N[d]/nb:.1f} cl); exact/clairv {ex[d][i]/cv[d][i]:.1f}, spread/clairv {sp[d][i]/cv[d][i]:.1f}; k100 exact/clairv {ex100[d][i]/cv100[d][i]:.2f}; a16 exact/clairv {a16e[d][i]/a16c[d][i]:.1f} rows a16 clairv {a16c[d][i]/100*N[d]:,.0f}; a64 {a64e[d][i]/a64c[d][i]:.1f} rows {a64c[d][i]/100*N[d]:,.0f}; cluster exact / a16 exact {ex[d][i]/a16e[d][i]:.1f}; cluster-clairv / a16 exact {cv[d][i]/a16e[d][i]:.2f}")
# built reader (b87f151 logs, my interpolation) against clairvoyant rows
built = dict(glove=(77897,163082), yahoo=(12883,24119), laion=(29395,54337))
for d in N:
    for i, r in enumerate((0.9,0.95)):
        c = cv[d][i+1]/100*N[d]
        print(d, r, "built/clairvoyant rows %.1f" % (built[d][i]/c), "built/exact-sigma fixed-count %.2f" % (built[d][i]/(ex[d][i+1]/100*N[d])))
# the law: growth 1M -> 1B under the build rule, and at fixed leaf
uv = {"0.9": dict(glove=(0.47,0.41), yahoo=(0.69,0.20), laion=(0.62,0.30), sift=(0.50,0.40)),
      "0.95": dict(glove=(0.41,0.52), yahoo=(0.62,0.29), laion=(0.54,0.39), sift=(0.45,0.44)),
      "0.99": dict(glove=(0.29,0.70), yahoo=(0.47,0.50), laion=(0.40,0.60), sift=(0.39,0.52))}
for r, dd in uv.items():
    for d, (u, v) in dd.items():
        e = u/2+v; ec = v-(1-u)/2
        print(f"r {r} {d}: rows exp {e:.2f} x{1000**e:,.0f} (100M x{100**e:,.0f}); clusters exp {ec:.3f} x{1000**ec:.1f}; fixed leaf x{1000**v:,.0f}; share of corpus x{1000**(e-1):.3f}; leaves gain at 1B (32 leaves) {32**u:.1f}, at 100M (8) {8**u:.1f}")
# byte arithmetic for the reader's stages
for d, n in (("glove",128),("yahoo",384),("laion",512),("bioclip",768),("inat",2048)):
    print(d, "vector B", 2*n, "ratio vector/16B-row %.0f" % (2*n/18.5), "group setup MB %.3f" % (n*n/1e6), "sigma B", 16*n, "centres/row at 2000 %.2f B" % (n/2000))
