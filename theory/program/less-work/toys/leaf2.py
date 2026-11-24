import math, importlib.util, sys, io, contextlib
spec=importlib.util.spec_from_file_location("leaf","leaf.py")
m=importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(m)
N=1_000_000
bits2000=sum(math.log2(i) for i in range(1,2001))/2000
print("log2(2000!)/2000 = %.2f bits"%bits2000)
print("k=20, clusters of 2,000 rows, recall 0.9: rows touched relative to no positional information")
for thc in (0.30,0.45,0.60):
    b0=m.bleaf(N,10,0.9,thc); out=[]
    for name,b in (("16 cells (4 bits)",4),("64 cells (6 bits)",6),("all of position (%.2f bits)"%bits2000,bits2000),("position + 4 bits/row of summaries",bits2000+4),("position + 8 bits/row",bits2000+8)):
        p=1-2**(-2*b/20); out.append("%s: p=%.2f, %.1fx"%(name,p,b0/m.bleaf(N,10,0.9,thc+p*(1-thc))))
    print(" theta_c=%.2f: "%thc+"; ".join(out))
