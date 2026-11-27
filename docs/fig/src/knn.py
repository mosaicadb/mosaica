import sys
F="Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
T,S,B,G,A="#1f2328","#57606a","#0969da","#8c959f","#d4a72c"
o=[];w=o.append;H=690
w(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {H}" role="img" font-family="{F}" aria-label="The two k-nearest-neighbour queries. Exact k-NN seeds a k-th best score tau-1 from a few rows, runs the threshold query at tau-1, then selects by the rows\' intervals: a row is dropped when at least k others lie wholly above it, certified when at most k minus 1 others can reach it, and the rest read their next level. Approximate k-NN reads clusters in order of an optimistic estimate of their best score and stops when none of the next 8 clusters can, by its estimate, reach the running k-th best.">')
w(f'''  <defs>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="{T}"/>
    </marker>
  </defs>
  <rect width="1000" height="{H}" fill="#ffffff"/>''')
# panel 1
w(f'  <text x="30" y="34" font-size="16" font-weight="600" fill="{T}">Exact k nearest (here k = 3)</text>')
steps=[("1","Seed. Read the 16-byte level of up to 2,000 visible","rows in the 64 clusters with the largest bound, and","score the best 2k + 8 of those exactly. Their k-th","best score is τ₁, so k rows score τ₁ or more."),
       ("2","Run the threshold query at τ₁. Every row that could","be among the k nearest is left with an interval."),
       ("3","Select. Drop a row when at least k others lie wholly","above it; certify one when at most k − 1 others can","reach it; read the next level of the rest. The answer","is exact with the same probability, 1 − ε.")]
y=66
for st in steps:
    w(f'  <text x="30" y="{y}" font-size="13" font-weight="600" fill="{T}">{st[0]}</text>')
    for i,l in enumerate(st[1:]):
        w(f'  <text x="48" y="{y+i*17}" font-size="12.5" fill="{T}">{l}</text>')
    y+=17*(len(st)-1)+12
def sy(s): return 280-(s-0.25)/0.7*200
w(f'  <line x1="500" y1="290" x2="500" y2="60" stroke="{T}" stroke-width="1.2" marker-end="url(#a)"/>')
w(f'  <text x="486" y="175" font-size="12.5" fill="{T}" text-anchor="middle" transform="rotate(-90 486 175)">score q · x</text>')
tau=0.45
w(f'  <line x1="500" y1="{sy(tau):.1f}" x2="960" y2="{sy(tau):.1f}" stroke="{T}" stroke-width="1.4" stroke-dasharray="6 4"/>')
w(f'  <text x="966" y="{sy(tau)+5:.1f}" font-size="14" font-style="italic" fill="{T}">τ₁</text>')
items=[("A",.82,.92,B),("B",.74,.86,A),("C",.60,.78,A),("D",.55,.75,A),("E",.40,.58,G),("F",.30,.50,G),("G",.28,.42,None)]
for i,(n,lo,hi,c) in enumerate(items):
    x=560+i*58
    if c: w(f'  <rect x="{x-5}" y="{sy(hi):.1f}" width="10" height="{sy(lo)-sy(hi):.1f}" fill="{c}"/>')
    else: w(f'  <rect x="{x-5}" y="{sy(hi):.1f}" width="10" height="{sy(lo)-sy(hi):.1f}" fill="#ffffff" stroke="{G}" stroke-dasharray="3 2"/>')
    ly = sy(lo)+17 if n=="G" else sy(hi)-8
    w(f'  <text x="{x}" y="{ly:.1f}" font-size="12" font-weight="600" fill="{T}" text-anchor="middle">{n}</text>')
def br(x1,x2,yy,lab,col,lab2=None):
    w(f'  <path d="M{x1} {yy} v6 h{x2-x1} v-6" fill="none" stroke="{S}"/>')
    w(f'  <text x="{(x1+x2)/2}" y="{yy+22}" font-size="12.5" fill="{col}" text-anchor="middle">{lab}</text>')
    if lab2: w(f'  <text x="{(x1+x2)/2}" y="{yy+38}" font-size="12.5" fill="{col}" text-anchor="middle">{lab2}</text>')
br(546,574,296,"certified",B)
br(604,748,296,"next level",T)
br(778,864,296,"dropped",S)
br(894,922,296,"out at τ₁",S)
w(f'  <line x1="20" y1="356" x2="980" y2="356" stroke="#d0d7de"/>')
# panel 2
w(f'  <text x="30" y="388" font-size="16" font-weight="600" fill="{T}">Approximate k nearest: read clusters best first, stop when the next ones cannot compete</text>')
def py(s): return 590-(s-0.4)/0.6*170
w(f'  <line x1="90" y1="600" x2="90" y2="410" stroke="{T}" stroke-width="1.2" marker-end="url(#a)"/>')
w(f'  <text x="76" y="505" font-size="12.5" fill="{T}" text-anchor="middle" transform="rotate(-90 76 505)">score</text>')
caps=[.95,.92,.90,.88,.86,.84,.82,.745,.74,.73,.735,.72,.71,.70,.69,.68,.67]
mus=[c-0.17-0.01*(i%3) for i,c in enumerate(caps)]
x0,dx=130,44
w(f'  <rect x="{x0+7*dx-18}" y="410" width="{8*dx-8}" height="190" fill="#f6f8fa"/>')
for i,(c,m) in enumerate(zip(caps,mus)):
    x=x0+i*dx
    col = T if i<7 else (S if i<15 else "#d0d7de")
    w(f'  <line x1="{x}" y1="{py(m):.1f}" x2="{x}" y2="{py(c):.1f}" stroke="{col}" stroke-width="2"/>')
    w(f'  <line x1="{x-6}" y1="{py(c):.1f}" x2="{x+6}" y2="{py(c):.1f}" stroke="{col}" stroke-width="2"/>')
    w(f'  <circle cx="{x}" cy="{py(m):.1f}" r="4" fill="{col}"/>')
kth=[.62,.70,.74,.76,.76,.77,.77]
d=f"M{x0} 600 V{py(kth[0]):.1f}"
for i,k in enumerate(kth):
    d+=f" H{x0+i*dx+dx/2} V{py(kth[i+1]) if i+1<len(kth) else py(k):.1f}"
d+=f" H{x0+16*dx+20}"
w(f'  <path d="{d}" fill="none" stroke="{B}" stroke-width="1.8"/>')
w(f'  <text x="{x0+16*dx+26}" y="{py(.77)+4:.1f}" font-size="12.5" fill="{B}">running</text>')
w(f'  <text x="{x0+16*dx+26}" y="{py(.77)+19:.1f}" font-size="12.5" fill="{B}">k-th best</text>')
w(f'  <line x1="90" y1="600" x2="{x0+16*dx+20}" y2="600" stroke="{T}" stroke-width="1.2"/>')
def br2(x1,x2,lab):
    w(f'  <path d="M{x1} 608 v6 h{x2-x1} v-6" fill="none" stroke="{S}"/>')
    w(f'  <text x="{(x1+x2)/2}" y="630" font-size="12.5" fill="{T}" text-anchor="middle">{lab}</text>')
br2(x0-10,x0+6*dx+10,"read, in order")
br2(x0+7*dx-10,x0+14*dx+10,"the next 8: none can reach the k-th best, so stop")
br2(x0+15*dx-10,x0+16*dx+10,"not priced")
w(f'  <g font-size="12" fill="{S}">')
w(f'    <circle cx="830" cy="424" r="4" fill="{S}"/><text x="842" y="428">centre score μ</text>')
w(f'    <line x1="824" y1="446" x2="836" y2="446" stroke="{S}" stroke-width="2"/><text x="842" y="450">μ + (δ + ψρ)σ</text>')
w(f'  </g>')
w(f'  <text x="30" y="660" font-size="12" fill="{S}">Clusters are read in order of μ + (δ + 3ρ)σ, σ the spread of the cluster\'s scores along q and δ, ρ how the visible rows sit in their clusters. ψ (4.5 by default)</text>')
w(f'  <text x="30" y="677" font-size="12" fill="{S}">moves only the stop, and ψ = ∞ is the exact query. The stop is a heuristic: a cluster not yet priced may still reach the k-th best. Schematic values.</text>')
w('</svg>')
open(sys.argv[1],'w').write("\n".join(o)+"\n")
