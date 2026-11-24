import numpy as np
print("n_quant = 2 ln K / ln(1/(1 - share)) from the (cells, share) points of CLAIMS A1.7 item 1  [computed]")
pts = {"yahoo": [(64,.28),(339,.42),(1356,.48),(5424,.53),(21696,.58)],
       "LAION text": [(64,.28),(500,.45),(2000,.51),(8000,.55),(32000,.59)],
       "glove": [(64,.20),(592,.36),(2368,.41),(9472,.45),(37888,.49)]}
for k,v in pts.items():
    print(" ", k, " ".join("K=%d: %.1f" % (K, 2*np.log(K)/np.log(1/(1-f))) for K,f in v))
    # two-parameter fit 1 - share = floor + (1-floor) K^(-2/n): scan floor
    best=None
    for fl in np.arange(0,0.5,0.01):
        y=np.array([np.log((1-f-fl)/(1-fl)) for K,f in v if 1-f-fl>0]); x=np.array([np.log(K) for K,f in v if 1-f-fl>0])
        if len(y)<len(v): continue
        s=(x*y).sum()/(x*x).sum(); res=((y-s*x)**2).sum()
        if best is None or res<best[0]: best=(res,fl,-2/s)
    print("     best fit with a floor: unexplained floor %.2f, n = %.1f (rms log residual %.3f); with no floor n = %.1f"
          % (best[1],best[2],np.sqrt(best[0]/len(v)), -2/((np.array([np.log(K) for K,f in v])*np.array([np.log(1-f) for K,f in v])).sum()/(np.array([np.log(K) for K,f in v])**2).sum())))
print()
print("leaves study, image queries, 0.96M to 9.65M: time slopes 0.42 (fixed 2,000 rows) and 0.55 (today's rule)")
for s_fixed, s_today in ((0.15,0.05),(0.20,0.07),(0.25,0.10)):
    v=(0.42-s_fixed)/(1-s_fixed)
    # today's rule: nbar 2000 -> 8000 over the range: d ln nbar / d ln N = ln 4 / ln(9.65/0.96)
    e=np.log(4)/np.log(9.65/0.96)
    u=((0.55 - s_today*(1-e))/(1-s_today) - v)/e
    print("  mean routing share %.2f (fixed) and %.2f (today's): v = %.2f, u = %.2f, u+v = %.2f, share of routing at the best cell size u/(1+u) = %.2f, exponent of the best flat index (u+v)/(1+u) = %.2f"
          % (s_fixed, s_today, v, u, u+v, u/(1+u), (u+v)/(1+u)))
print("d ln nbar / d ln N under today's rule over the range: %.2f" % (np.log(4)/np.log(9.65/0.96)))
print()
print("flat-index exponent at the best cell size, (u+v)/(1+u):")
for u,v in ((0.54,0.39),(0.41,0.52),(0.62,0.29),(0.45,0.44),(0.59,0.11)):
    print("  u=%.2f v=%.2f: K* ~ N^%.2f, nbar* ~ N^%.2f, routing share %.2f" % (u,v,(u+v)/(1+u),1-(u+v)/(1+u),u/(1+u)))
print()
print("depth-L beam on the planted instance: exponent 1 - rho2 L/(L + rho2)")
for r2 in (0.3,0.5,0.7):
    print("  rho^2=%.1f: " % r2 + " ".join("L=%d: %.3f" % (L, 1-r2*L/(L+r2)) for L in (1,2,3,4)) + "  limit %.3f" % (1-r2))
