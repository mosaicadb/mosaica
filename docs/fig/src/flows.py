import sys, html
F="Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
T,S,B,G,A="#1f2328","#57606a","#0969da","#8c959f","#d4a72c"
W,H=1000,563
def e(s): return html.escape(s, quote=False)
def slide(path,title,sub,inp,stages,result,foot,group=None,loops=(),labels=None,aria=""):
    o=[];w=o.append
    w(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" font-family="{F}" aria-label="{html.escape(aria)}">')
    w(f'''  <defs>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{T}"/></marker>
    <marker id="ab" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{B}"/></marker>
    <marker id="ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{G}"/></marker>
  </defs>
  <rect width="{W}" height="{H}" fill="#ffffff"/>''')
    w(f'  <text x="30" y="44" font-size="21" font-weight="600" fill="{T}">{e(title)}</text>')
    for i,s in enumerate(sub): w(f'  <text x="30" y="{72+i*19}" font-size="13.5" fill="{S}">{e(s)}</text>')
    y0,h=170,150
    gap=30; n=len(stages); x0=160; bw=(970-x0-gap*(n-1))/n
    xs=[x0+i*(bw+gap) for i in range(n)]
    if group:
        i,j,lab=group
        gx=xs[i]-12; gw=xs[j]+bw+12-gx
        w(f'  <rect x="{gx:.1f}" y="{y0-44}" width="{gw:.1f}" height="{h+56}" rx="8" fill="#f6f8fa" stroke="#d0d7de"/>')
        w(f'  <text x="{gx+10:.1f}" y="{y0-24}" font-size="12.5" fill="{S}">{e(lab)}</text>')
    w(f'  <rect x="30" y="{y0}" width="100" height="{h}" rx="6" fill="#ffffff" stroke="{T}"/>')
    for i,s in enumerate(inp): w(f'  <text x="80" y="{y0+h/2-(len(inp)-1)*10+i*20+4:.1f}" font-size="13" fill="{T}" text-anchor="middle">{e(s)}</text>')
    for i,(name,lines,outs) in enumerate(stages):
        x=xs[i]
        w(f'  <rect x="{x:.1f}" y="{y0}" width="{bw:.1f}" height="{h}" rx="6" fill="#ffffff" stroke="{T}"/>')
        w(f'  <text x="{x+10:.1f}" y="{y0+24}" font-size="13.5" font-weight="600" fill="{T}">{e(name)}</text>')
        for k,l in enumerate(lines): w(f'  <text x="{x+10:.1f}" y="{y0+48+k*17}" font-size="12" fill="{T}">{e(l)}</text>')
        cx=x+bw/2
        for kind,lab in outs:
            if kind=="in":
                ax=cx-18 if any(k=="out" for k,_ in outs) else cx
                w(f'  <line x1="{ax:.1f}" y1="{y0+h}" x2="{ax:.1f}" y2="{y0+h+78}" stroke="{B}" stroke-width="1.6" marker-end="url(#ab)"/>')
                both=any(k=="out" for k,_ in outs)
                w(f'  <text x="{ax-6 if both else ax+6:.1f}" y="{y0+h+40}" font-size="11.5" font-weight="600" fill="{B}" text-anchor="{"end" if both else "start"}">{e(lab)}</text>')
            else:
                ax=cx+22
                w(f'  <line x1="{ax:.1f}" y1="{y0+h}" x2="{ax:.1f}" y2="{y0+h+36}" stroke="{G}" stroke-width="1.4" marker-end="url(#ag)"/>')
                w(f'  <text x="{ax:.1f}" y="{y0+h+52}" font-size="11.5" fill="{S}" text-anchor="middle">{e(lab)}</text>')
    pts=[130]+[x for x in xs]
    ends=[130]+[x+bw for x in xs]
    for i in range(n):
        a=ends[i]; b=xs[i]
        w(f'  <line x1="{a:.1f}" y1="{y0+h/2}" x2="{b-2:.1f}" y2="{y0+h/2}" stroke="{T}" stroke-width="1.4" marker-end="url(#a)"/>')
        if labels and labels[i]:
            w(f'  <text x="{xs[i]+10:.1f}" y="{y0+h-12}" font-size="12" font-weight="600" fill="{S}">{e(labels[i])}</text>')
    for (i,j,lab) in loops:
        a=xs[i]+bw*0.7; b=xs[j]+bw*0.3; top=y0-30
        if i==j: a,b=xs[i]+bw*0.75,xs[i]+bw*0.3
        w(f'  <path d="M{a:.1f} {y0} C{a:.1f} {top}, {b:.1f} {top}, {b:.1f} {y0-2}" fill="none" stroke="{T}" stroke-width="1.2" marker-end="url(#a)"/>')
        w(f'  <text x="{(a+b)/2:.1f}" y="{top+4}" font-size="11.5" fill="{S}" text-anchor="middle">{e(lab)}</text>')
    ry=y0+h+80
    w(f'  <rect x="{x0}" y="{ry}" width="{970-x0}" height="38" rx="6" fill="#ddf4ff" stroke="{B}"/>')
    w(f'  <text x="{x0+(970-x0)/2}" y="{ry+24}" font-size="13.5" fill="{T}" text-anchor="middle">{e(result)}</text>')
    for i,s in enumerate(foot): w(f'  <text x="30" y="{H-46+i*18}" font-size="12" fill="{S}">{e(s)}</text>')
    w('</svg>')
    open(path,'w').write("\n".join(o)+"\n")

D=sys.argv[1]
slide(f"{D}/flow-threshold.svg","Exact threshold query",
 ["Every visible row with q · x ≥ t, exact with probability 1 − ε over the index's random rotations."],
 ["query q","threshold t","visible set"],
 [("Planner",["few visible rows:","score them all","from their vectors"],[("in","scan")]),
  ("Clusters",["support table:","whole clusters","taken in or","skipped, unread"],[("in","in"),("out","out")]),
  ("Sorted range",["the key decides","both ends; one","range is left in","each cluster"],[("in","in"),("out","out")]),
  ("16 and 32 B",["bounds that","always hold, in","integers, 32 rows","at a time"],[("in","in"),("out","out")]),
  ("56 to 256 B",["bounds that hold","with probability","1 − ε, a level","at a time"],[("in","in"),("out","out")]),
  ("Full vector",["exact score of","the few rows","still undecided"],[("in","in"),("out","out")])],
 "result: the matching rows' entity ids, as a Roaring bitmap",
 ["Grey figures: share of rows that reach each stage undecided, image queries on 1M BioCLIP-2 at a 1% answer. Each arrow carries only",
  "undecided rows, and every decision uses only that row's stored data, q and t."],
 loops=[(4,4,"next level")], labels=["","100% of rows","","21% reach it","6.7% reach it","0.23% reach it"],
 aria="The exact threshold query: a planner that scans a small visible set, then the cluster cut, the sorted range, the deterministic levels at 16 and 32 bytes, the randomised levels at 56 to 256 bytes and the full vectors. Each stage sends rows it decides in to the result and drops those it decides out; 21% of rows reach the levels, 6.7% the randomised levels and 0.23% their full vectors for image queries at a 1% answer.")
slide(f"{D}/flow-knn.svg","Exact k nearest neighbours",
 ["The k visible rows with the largest q · x, exact with probability 1 − ε."],
 ["query q","k","visible set"],
 [("Planner",["few visible rows:","score them all","and keep the","k best"],[("in","scan")]),
  ("Seed",["16 B of up to","2,000 rows in the","64 best-bounded","clusters; the best","2k + 8 scored","exactly give τ₁"],[]),
  ("Clusters, range",["the threshold","query's cut and","sorted range","at τ₁"],[("out","below τ₁")]),
  ("Levels",["out below τ₁;","drop a row ≥ k","others beat; keep","one ≤ k − 1 others","can reach"],[("in","certified"),("out","dropped")]),
  ("Full vector",["exact scores","settle the","rest"],[("in","in"),("out","out")])],
 "result: the k nearest visible rows' entity ids, with their exact scores",
 ["τ₁ is a k-th best of real scores, so at least k rows score τ₁ or more and none of the k nearest is cut. The planner can also",
  "choose a scan after the seed, once τ₁ is known."],
 group=(2,4,"the threshold query at τ₁"), loops=[(3,3,"next level")],
 aria="Exact k-NN: a planner that scans a small visible set; a seed that scores a few rows exactly to give a k-th best score tau-1; then the threshold query at tau-1, whose levels also drop rows that k others beat and certify rows that at most k minus 1 others can reach, refining the rest a level at a time and finishing with full vectors.")
slide(f"{D}/flow-approx-knn.svg","Approximate k nearest neighbours",
 ["k visible rows with their exact scores, read from the clusters most likely to hold the nearest; no guarantee of recall."],
 ["query q","k, ψ","visible set"],
 [("Planner",["ψ = ∞, or a","sparse visible set:","the exact k-NN","query"],[("in","exact")]),
  ("Order",["clusters by","μ + (δ + 3ρ)σ;","the next 8 get","their σ"],[]),
  ("Read the best",["from its vectors,","or its 16 and 32 B","levels and then","vectors, whichever","costs less"],[]),
  ("Update",["the running","k-th best; δ and ρ","from the rows","read directly"],[]),
  ("Stop?",["none of the next 8","has μ + (δ + ψρ)σ","above the running","k-th best"],[("in","stop")])],
 "result: k entity ids with exact scores, which may miss some of the true k nearest",
 ["ψ (4.5 by default) moves only the stop, never the order. The rows a cluster's levels leave go through the randomised levels only",
  "when the vectors they would spare cost more. The stop is a heuristic: a cluster not yet priced may still reach the k-th best."],
 loops=[(4,1,"not yet: next cluster")],
 aria="Approximate k-NN: a planner that hands psi infinity or a sparse visible set to the exact query; otherwise clusters are ordered by mu plus (delta plus 3 rho) sigma, the best is read directly or through its levels, whichever costs less, the running k-th best and the corrections delta and rho are updated, and the query stops when none of the next 8 clusters can, by mu plus (delta plus psi rho) sigma, reach the k-th best.")
slide(f"{D}/flow-approx-threshold.svg","Approximate threshold query",
 ["Visible rows with q · x ≥ t from the clusters likely to hold them: every row returned matches, and some matches may be missed."],
 ["query q","threshold t, ψ","visible set"],
 [("Planner",["the exact query","would scan this","visible set first:","run it instead"],[("in","exact")]),
  ("Clusters",["support table:","whole clusters","taken in or","skipped, unread"],[("in","in"),("out","out")]),
  ("Cluster key",["read if μ + ψσ ≥ t;","σ bounded by the","cluster's spread,","computed only if","the bounds cannot tell"],[("out","skipped")]),
  ("Read exactly",["as the exact","query reads it:","sorted range,","levels, full","vectors"],[("in","in"),("out","out")])],
 "result: a subset of the exact answer, as a Roaring bitmap; all of it when ψ = ∞",
 ["ψ is 4.5 by default. The query also hands over to a scan or to the exact query when either costs no more than the reads it would make;",
  "the answer is then exact."],
 aria="The approximate threshold query: a planner that hands a visible set the exact query would scan to that query; the support table takes in or skips whole clusters; a cluster is read only if mu plus psi sigma reaches t, with sigma bounded first and computed only when the bounds cannot decide; each cluster read is read exactly as the exact query reads it.")
