import sys, math
F="Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
T,S,B,G,A="#1f2328","#57606a","#0969da","#8c959f","#d4a72c"
o=[];w=o.append;H=440
w(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {H}" role="img" font-family="{F}" aria-label="The two kinds of bound. At 16 and 32 bytes a row\'s score lies within the estimate plus or minus the query\'s weight norm times the stored norm of what the codes leave out, by Cauchy–Schwarz, for every row and query. From 56 to 256 bytes a random rotation drawn at build makes each block\'s error a stored scale times a uniformly random direction, so the half-width c times sd fails on the side a decision relies on with probability at most delta, 2.4 times 10 to the minus 16 at 1M rows; the union bound over every row and level gives 1 minus 10 to the minus 9 for the whole answer.">')
w(f'  <rect width="1000" height="{H}" fill="#ffffff"/>')
w(f'  <line x1="500" y1="20" x2="500" y2="330" stroke="#d0d7de"/>')
# left
w(f'  <rect x="20" y="16" width="470" height="40" fill="#f6f8fa"/>')
w(f'  <text x="36" y="34" font-size="15" font-weight="600" fill="{T}">16 and 32 B: bounds that always hold</text>')
w(f'  <text x="36" y="50" font-size="12" fill="{S}">decided in integers, 32 rows at a time</text>')
ax=210
w(f'  <line x1="50" y1="{ax}" x2="470" y2="{ax}" stroke="{T}" stroke-width="1.2"/>')
w(f'  <text x="470" y="{ax+18}" font-size="12" fill="{T}" text-anchor="end">score q · x</text>')
c,hw=260,110
w(f'  <rect x="{c-hw}" y="150" width="{2*hw}" height="16" fill="#eef1f4" stroke="{T}"/>')
w(f'  <line x1="{c}" y1="144" x2="{c}" y2="{ax}" stroke="{T}" stroke-width="1.4"/>')
w(f'  <text x="{c}" y="{ax+18}" font-size="12" fill="{T}" text-anchor="middle">estimate from the codes read</text>')
w(f'  <path d="M{c} 136 v-6 h{hw} v6" fill="none" stroke="{S}"/>')
w(f'  <text x="{c+hw/2}" y="124" font-size="13" font-style="italic" fill="{T}" text-anchor="middle">w</text>')
w(f'  <circle cx="{c+64}" cy="158" r="5" fill="{B}"/>')
w(f'  <text x="{c+64}" y="100" font-size="12" fill="{B}" text-anchor="middle">true score: always inside</text>')
w(f'  <line x1="{c+64}" y1="105" x2="{c+64}" y2="150" stroke="{B}" stroke-dasharray="2 2"/>')
for i,s in enumerate(["w = (the query's weight norm) × e, where e is the weighted norm",
                      "of what the codes read so far leave out, stored for each row",
                      "and rounded up. By Cauchy–Schwarz the bound holds for every",
                      "row and every query: no probability is involved."]):
    w(f'  <text x="36" y="{256+i*18}" font-size="12.5" fill="{T}">{s}</text>')
# right
w(f'  <rect x="510" y="16" width="470" height="40" fill="#eef1f4"/>')
w(f'  <text x="526" y="34" font-size="15" font-weight="600" fill="{T}">56 to 256 B: bounds that hold with probability 1 − ε</text>')
w(f'  <text x="526" y="50" font-size="12" fill="{S}">for the rows still undecided after 32 B</text>')
w(f'  <line x1="540" y1="{ax}" x2="960" y2="{ax}" stroke="{T}" stroke-width="1.2"/>')
w(f'  <text x="960" y="{ax+18}" font-size="12" fill="{T}" text-anchor="end">score q · x</text>')
c,sd,k=750,38,2.2
hw=sd*k
def y(x): return ax-1-95*math.exp(-0.5*((x-c)/sd)**2)
pts=" ".join(f"L{x:.1f} {y(x):.1f}" for x in [c-200+i*2 for i in range(201)])
w(f'  <path d="M{c-200} {ax-1} {pts} L{c+200} {ax-1}" fill="#f6f8fa" stroke="{S}" stroke-width="1.2"/>')
for lo,hi in [(c-200,c-hw),(c+hw,c+200)]:
    tp=" ".join(f"L{x:.1f} {y(x):.1f}" for x in [lo+i*(hi-lo)/40 for i in range(41)])
    w(f'  <path d="M{lo} {ax-1} {tp} L{hi} {ax-1} z" fill="{A}"/>')
w(f'  <rect x="{c-hw:.1f}" y="222" width="{2*hw:.1f}" height="12" fill="#eef1f4" stroke="{T}"/>')
w(f'  <line x1="{c}" y1="{y(c):.1f}" x2="{c}" y2="238" stroke="{T}" stroke-width="1.4"/>')
w(f'  <text x="{c}" y="252" font-size="12" fill="{T}" text-anchor="middle">estimate ± c · sd</text>')
w(f'  <text x="{c+46}" y="104" font-size="12" fill="{S}">where the true score lies,</text>')
w(f'  <text x="{c+46}" y="119" font-size="12" fill="{S}">over the draw of the rotations</text>')
w(f'  <line x1="{c-hw-24}" y1="168" x2="{c-hw-6}" y2="203" stroke="{T}"/>')
w(f'  <text x="{c-hw-24}" y="160" font-size="12" fill="{T}" text-anchor="middle">each tail ≤ δ</text>')
for i,s in enumerate(["A random rotation per block, drawn at build from the seed ω,",
                      "makes the error a stored scale times a uniformly random",
                      "direction, whatever the data. c = 7.96 at 1M rows (8.48 for a",
                      "sub-Gaussian bound); δ = ε / (N · L) = 2.4 × 10⁻¹⁶ a row and level."]):
    w(f'  <text x="526" y="{274+i*18}" font-size="12.5" fill="{T}">{s}</text>')
w(f'  <line x1="20" y1="352" x2="980" y2="352" stroke="#d0d7de"/>')
w(f'  <text x="30" y="378" font-size="12.5" fill="{T}">A decision relies on one side of the bound: a match is lost only if an upper bound fails, a non-match let in only if a lower one does. Over N = 2²⁰</text>')
w(f'  <text x="30" y="396" font-size="12.5" fill="{T}">rows and L = 4 randomised levels the union bound gives ε = 10⁻⁹ for the whole answer. The probability is over the rotations alone, so it holds</text>')
w(f'  <text x="30" y="414" font-size="12.5" fill="{T}">for every query, threshold and visible set chosen without knowledge of ω. The widths are schematic.</text>')
w('</svg>')
open(sys.argv[1],'w').write("\n".join(o)+"\n")
