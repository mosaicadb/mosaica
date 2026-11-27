import sys
F="Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
T,S,B,G,A="#1f2328","#57606a","#0969da","#8c959f","#d4a72c"
o=[]
w=o.append
H=512
w(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {H}" role="img" font-family="{F}" aria-label="The cluster stage of a threshold query. Each cluster holding a visible row gets a bound on all its rows\' scores from the support table: a cluster wholly below the threshold t is skipped unread, one wholly above is taken in unread, and only the clusters that straddle t are opened. Inside an opened cluster the rows are sorted by a key that bounds each row\'s score, so the rows it decides lie at the two ends and the undecided ones form one contiguous range, found by binary search.">')
w(f'''  <defs>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="{T}"/>
    </marker>
  </defs>
  <rect width="1000" height="{H}" fill="#ffffff"/>''')
# panel 1
w(f'  <text x="30" y="34" font-size="16" font-weight="600" fill="{T}">1  Each cluster\'s bound, from the support table</text>')
w(f'  <text x="30" y="56" font-size="12.5" fill="{S}">With p̂ the anchor nearest q, β = q · p̂ and ρ the norm of the rest of q, every row x of a cluster has q · x within</text>')
w(f'  <text x="30" y="74" font-size="12.5" fill="{S}">β · [least, largest p̂ · x in the cluster] ± ρ · (largest row norm). Only clusters holding a visible row are considered.</text>')
t=590
rows=[(170,380,G,"skipped unread"),(240,470,G,"skipped unread"),(300,540,G,"skipped unread"),(420,660,A,"opened"),(520,720,A,"opened"),(640,800,B,"taken in unread")]
w(f'  <line x1="{t}" y1="96" x2="{t}" y2="270" stroke="{T}" stroke-width="1.4" stroke-dasharray="6 4"/>')
w(f'  <text x="{t+8}" y="106" font-size="14" font-style="italic" fill="{T}">t</text>')
for i,(a,b,c,lab) in enumerate(rows):
    y=110+i*26
    w(f'  <rect x="{a}" y="{y}" width="{b-a}" height="14" fill="{c}"/>')
    w(f'  <text x="140" y="{y+11.5}" font-size="12" fill="{T}" text-anchor="end">cluster {i+1}</text>')
    w(f'  <text x="836" y="{y+11.5}" font-size="12.5" fill="{c if c!=A else T}">{lab}</text>')
w(f'  <line x1="150" y1="270" x2="814" y2="270" stroke="{T}" stroke-width="1.2" marker-end="url(#a)"/>')
w(f'  <text x="812" y="288" font-size="12.5" fill="{T}" text-anchor="end">score q · x</text>')
w(f'  <line x1="30" y1="306" x2="970" y2="306" stroke="#d0d7de"/>')
# panel 2
w(f'  <text x="30" y="336" font-size="16" font-weight="600" fill="{T}">2  In an opened cluster, the key leaves one range to read</text>')
w(f'  <text x="30" y="358" font-size="12.5" fill="{S}">Rows are stored sorted by a key, x · m̂ for the cluster\'s centre m. The key bounds each row\'s score, and the rows it decides lie at the two ends.</text>')
w(f'  <line x1="150" y1="384" x2="812" y2="384" stroke="{T}" stroke-width="1.2" marker-end="url(#a)"/>')
w(f'  <text x="150" y="377" font-size="12" fill="{S}">rows in key order</text>')
for i in range(30):
    c=G if i<9 else (A if i<21 else B)
    w(f'  <rect x="{150+i*22}" y="394" width="18" height="18" fill="{c}"/>')
def br(x1,x2,y):
    w(f'  <path d="M{x1} {y} v6 h{x2-x1} v-6" fill="none" stroke="{S}"/>')
br(150,346,420); br(348,610,420); br(612,808,420)
w(f'  <g font-size="12.5" text-anchor="middle">')
w(f'    <text x="248" y="444" fill="{S}">out, from the key alone</text>')
w(f'    <text x="479" y="444" fill="{T}">undecided: one range, found by binary search;</text>')
w(f'    <text x="479" y="460" fill="{T}">its visible rows go on to the byte levels</text>')
w(f'    <text x="710" y="444" fill="{B}">in, from the key alone</text>')
w(f'  </g>')
w(f'  <text x="30" y="494" font-size="12" fill="{S}">At a 1% answer on 1M BioCLIP-2 rows the two steps leave 21% of rows for image queries and 96% for text prompts, whose scores lie closer together.</text>')
w('</svg>')
open(sys.argv[1],'w').write("\n".join(o)+"\n")
