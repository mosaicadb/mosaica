import sys, random
F="Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
T,S,B,G,A="#1f2328","#57606a","#0969da","#8c959f","#d4a72c"
o=[];w=o.append;H=490
w(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {H}" role="img" font-family="{F}" aria-label="Masking commutes with the query. Answering over all rows and then keeping the viewer\'s visible rows gives the same result as answering over the visible rows alone, because each row\'s decision uses only that row\'s stored data, the query and the threshold. One answer can therefore serve every viewer, masked by each viewer\'s bitmap.">')
w(f'''  <defs>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="{T}"/>
    </marker>
  </defs>
  <rect width="1000" height="{H}" fill="#ffffff"/>''')
R,C=6,10
rnd=random.Random(7)
# matches: a blob; visible: a different shape
M={(r,c) for r in range(R) for c in range(C) if (r-1.8)**2/4+(c-6.5)**2/9<1.05}
V={(r,c) for r in range(R) for c in range(C) if (c<5 and r>0) or (r>=3 and c<8)} | {(1,6),(0,8),(2,7)}
def grid(x0,y0,kind,title):
    w(f'  <rect x="{x0-12}" y="{y0-12}" width="{(C-1)*18+24}" height="{(R-1)*18+24}" rx="6" fill="#ffffff" stroke="#d0d7de"/>')
    w(f'  <text x="{x0+(C-1)*9}" y="{y0-22}" font-size="12.5" fill="{T}" text-anchor="middle">{title}</text>')
    for r in range(R):
        for c in range(C):
            cx,cy=x0+c*18,y0+r*18
            vis = kind in("all","match") or (r,c) in V
            m = (r,c) in M and kind in("match","both")
            if not vis: w(f'  <circle cx="{cx}" cy="{cy}" r="5" fill="none" stroke="#d0d7de"/>')
            elif m: w(f'  <circle cx="{cx}" cy="{cy}" r="5.5" fill="{B}"/>')
            else: w(f'  <circle cx="{cx}" cy="{cy}" r="5" fill="{G}" fill-opacity="0.55"/>')
def arrow(x1,x2,y,lab):
    w(f'  <line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{T}" stroke-width="1.4" marker-end="url(#a)"/>')
    w(f'  <text x="{(x1+x2)/2}" y="{y-9}" font-size="12" fill="{S}" text-anchor="middle">{lab}</text>')
y1,y2=78,262
gx=[50,385,720]
grid(gx[0],y1,"all","all rows")
arrow(232,368,y1+45,"query q, threshold t")
grid(gx[1],y1,"match","the answer over all rows")
arrow(567,703,y1+45,"keep the viewer's rows")
grid(gx[2],y1,"both","then masked")
grid(gx[0],y2,"vis","the viewer's visible rows")
arrow(232,703,y2+45,"query q, threshold t, over the visible rows only")
grid(gx[2],y2,"both","answered directly")
w(f'  <text x="{gx[2]+81}" y="{(y1+y2)/2+52}" font-size="26" fill="{T}" text-anchor="middle">=</text>')
# legend
lx,ly=50,392
w(f'  <circle cx="{lx}" cy="{ly}" r="5.5" fill="{B}"/><text x="{lx+12}" y="{ly+4}" font-size="12" fill="{T}">match</text>')
w(f'  <circle cx="{lx+80}" cy="{ly}" r="5" fill="{G}" fill-opacity="0.55"/><text x="{lx+92}" y="{ly+4}" font-size="12" fill="{T}">row, no match</text>')
w(f'  <circle cx="{lx+202}" cy="{ly}" r="5" fill="none" stroke="#d0d7de"/><text x="{lx+214}" y="{ly+4}" font-size="12" fill="{T}">row the viewer may not see</text>')
w(f'  <line x1="20" y1="414" x2="980" y2="414" stroke="#d0d7de"/>')
w(f'  <text x="30" y="438" font-size="12.5" fill="{T}">The two paths agree because every decision about a row uses only that row\'s stored data, q and t, never another row\'s. One answer can serve every viewer,</text>')
w(f'  <text x="30" y="456" font-size="12.5" fill="{T}">masked by each one\'s bitmap. The error budget is spread over all rows, never a viewer\'s count, so it holds for every visible set. Beyond choosing</text>')
w(f'  <text x="30" y="474" font-size="12.5" fill="{T}">the rows, the visible set only saves work: clusters with no visible row are never opened, and a small set is scanned directly.</text>')
w('</svg>')
open(sys.argv[1],'w').write("\n".join(o)+"\n")
