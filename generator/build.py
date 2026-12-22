"""Builds the animated SVGs of this profile from profile.json and live GitHub data.
Only the standard library is needed:  python generator/build.py
Optional: --at 12.5 renders the animations as if 12.5 s had passed (for screenshots), --out DIR writes elsewhere.
"""
import argparse,datetime as dt,json,math,os,pathlib,random,re,urllib.request
from html import escape as esc
ROOT=pathlib.Path(__file__).resolve().parent.parent;DATA=ROOT/'generator'/'data'
ap=argparse.ArgumentParser();ap.add_argument('--at',type=float,default=0);ap.add_argument('--out',default=str(ROOT/'assets'));args=ap.parse_args()
T,OUT=args.at,args.out;os.makedirs(OUT,exist_ok=True)
CFG=json.loads((ROOT/'profile.json').read_text(encoding='utf-8'))
NAME,USER,LOGIN=CFG['name'],CFG['user'],CFG['login']
J=lambda n:json.loads((DATA/f'{n}.json').read_text(encoding='utf-8'))
TODAY=dt.datetime.now(dt.timezone.utc).date()
LANG={'TypeScript':'#3178c6','JavaScript':'#f1e05a','Python':'#3572A5','GDScript':'#355570','Rust':'#dea584','Kotlin':'#A97BFF','Java':'#b07219','C#':'#178600','C++':'#f34b7d','C':'#555555','HTML':'#e34c26','CSS':'#663399','Shell':'#89e051','Go':'#00ADD8','Lua':'#000080'}

# ---------------------------------------------------------------- live data
def fetch(url,body=None):
    h={'User-Agent':'profile-generator','Accept':'application/vnd.github+json'};tok=os.environ.get('GITHUB_TOKEN')
    if tok and url.startswith('https://api.github.com/'): h['Authorization']=f'Bearer {tok}'
    q=urllib.request.Request(url,data=json.dumps(body).encode() if body else None,headers=h)
    with urllib.request.urlopen(q,timeout=30) as f: return f.read().decode('utf-8')
def contributions():
    """{date: count} for the last year; GraphQL with a token, the public calendar page without one"""
    if os.environ.get('GITHUB_TOKEN'):
        a=json.loads(fetch('https://api.github.com/graphql',{'query':'query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}','variables':{'l':LOGIN}}))
        if a.get('errors'): raise SystemExit(f"GraphQL: {a['errors']}")
        d={x['date']:x['contributionCount'] for w in a['data']['user']['contributionsCollection']['contributionCalendar']['weeks'] for x in w['contributionDays']}
    else:
        s=fetch(f'https://github.com/users/{LOGIN}/contributions');ids={}
        for m in re.finditer(r'<td[^>]*data-date="([^"]+)"[^>]*id="([^"]+)"',s): ids[m[2]]=m[1]
        d={ids[m[1]]:int((re.match(r'[\d,]+',m[2].strip()) or ['0'])[0].replace(',','')) for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)<',s) if m[1] in ids}
    if len(d)<300: raise SystemExit(f'contribution calendar looks incomplete ({len(d)} days)')
    return {dt.date.fromisoformat(k):v for k,v in d.items()}
def ago(iso):
    n=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(iso.replace('Z','+00:00'))).days
    return 'updated today' if n<1 else f'updated {n}d ago' if n<60 else f'updated {n//30}mo ago'

# ---------------------------------------------------------------- shared svg parts
FR,FB=[(DATA/f'font_{n}.b64').read_text().strip() for n in 'rb']
BG,PAN,INK,GREY,DIM,LINE='#050308','#0a0710','#efeaf9','#9a91ad','#5d5470','#221a30'
V,VH,VD,VX='#a855f7','#cf9bff','#6d28d9','#3b1670'
def b(delay=0): return f'{delay-T:.3f}s'
CSS=f"""@font-face{{font-family:'J';src:url(data:font/woff2;base64,{FR}) format('woff2');font-display:swap;font-weight:400}}@font-face{{font-family:'J';src:url(data:font/woff2;base64,{FB}) format('woff2');font-display:swap;font-weight:700}}
text{{font-family:'J',Consolas,Menlo,monospace;white-space:pre}}.b{{font-weight:700}}
@keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}@keyframes run{{to{{stroke-dashoffset:-1000}}}}"""
def panel(w,h,cut=16):
    return f'M{cut} .5H{w-.5}V{h-cut}L{w-cut} {h-.5}H.5V{cut}Z'
def svg(name,w,h,label,body,css='',defs='',frame=True,dur=9):
    p=panel(w,h)
    fr=f'<path d="{p}" fill="none" stroke="{LINE}"/><path d="{p}" fill="none" stroke="{V}" stroke-width="1.6" pathLength="1000" stroke-dasharray="70 930" style="animation:run {dur}s linear {b()} infinite"/>' if frame else ''
    bg=f'<path d="{p}" fill="{BG}"/>' if frame else ''
    s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}"><title>{esc(label)}</title><style>{CSS}{css}</style><defs><clipPath id="pc"><path d="{p}"/></clipPath>{defs}</defs>{bg}<g clip-path="url(#pc)">{body}</g>{fr}</svg>'
    open(f'{OUT}/{name}.svg','w',encoding='utf-8').write(s);print(name,len(s)//1024,'KB')
def t(x,y,s,size=13,fill=INK,cls='',extra=''): return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" class="{cls}" {extra}>{s}</text>'
def prompt(x,y,cmd,size=14): return t(x,y,f'<tspan fill="{V}">root@{USER}</tspan><tspan fill="{DIM}">:~#</tspan> {esc(cmd)}',size,INK,'b')
def typed(cid,x,y,h,n,adv,start,end,cycle,cps=22):
    """clip that reveals n chars between start and end of the cycle; fully open if nothing animates"""
    ks,vs=[0],[0]
    for i in range(1,n+1): ks.append((start+i/cps)/cycle);vs.append(round(i*adv+2,1))
    ks.append(end/cycle);vs.append(0)
    return f'<clipPath id="{cid}"><rect x="{x}" y="{y}" height="{h}" width="{n*adv+4:.1f}"><animate attributeName="width" calcMode="discrete" dur="{cycle}s" begin="{b()}" repeatCount="indefinite" keyTimes="{";".join(f"{k:.4f}" for k in ks)}" values="{";".join(map(str,vs))}"/></rect></clipPath>'
def window(a,z,cycle,default): 
    v=f'<animate attributeName="visibility" calcMode="discrete" dur="{cycle}s" begin="{b()}" repeatCount="indefinite" '
    if a<=0: return v+f'keyTimes="0;{z/cycle:.4f}" values="visible;hidden"/>'
    return v+f'keyTimes="0;{a/cycle:.4f};{min(z/cycle,.9999):.4f}" values="hidden;visible;hidden"/>'

# ---------------------------------------------------------------- header
def header():
    W,H=900,372;op=J('robot');fs=8.05;adv=fs*.6;lh=8.9;ox,oy=8,12
    seq=[(9,2.6)]+[(i,.075) for i in range(8,0,-1)]+[(0,1.3)]+[(i,.075) for i in range(1,19)]+[(19,1.3)]+[(i,.075) for i in range(18,9,-1)]
    tot=sum(d for _,d in seq);win={};c=0
    for f,d in seq: win.setdefault(f,[]).append((c,c+d));c+=d
    css='';g=''
    col={'d':'#7a3fe0','g':'#8b81a6','v':'#b265ff','w':INK,'e':'#fff'}
    for i,f in enumerate(op['frames']):
        k=[(0,'visible' if win[i][0][0]==0 else 'hidden')]
        for a,z in win[i]:
            if a>0:k.append((a/tot*100,'visible'))
            if z<tot-1e-6:k.append((z/tot*100,'hidden'))
        css+=f'@keyframes f{i}{{'+''.join(f'{p:.3f}%{{visibility:{v}}}' for p,v in k)+'}'
        s=''
        glow=''
        if f['visor']:
            P=[(ox+px*adv,oy+py*lh) for px,py in f['visor']];xs=[q[0] for q in P];ysv=[q[1] for q in P]
            cx=(min(xs)+max(xs))/2;cyy=sum(ysv)/len(ysv);hw=(max(xs)-min(xs))/2
            s+=f'<ellipse cx="{cx:.1f}" cy="{cyy:.1f}" rx="{hw+38:.1f}" ry="30" fill="url(#eg)" class="eye"/>'
            dd='M'+'L'.join(f'{q[0]:.1f} {q[1]:.1f}' for q in P)+'Z'
            glow+=f'<path d="{dd}" fill="{V}" stroke="{V}" stroke-opacity=".35" stroke-width="7" stroke-linejoin="round" class="eye"/><path d="{dd}" fill="#e2c4ff"/>'
        if f.get('core'):
            kx,ky=ox+f['core'][0]*adv,oy+f['core'][1]*lh
            s+=f'<circle cx="{kx:.1f}" cy="{ky:.1f}" r="30" fill="url(#eg)" class="core"/>'
            glow+=f'<path d="M{kx:.1f} {ky-10:.1f}l9 10l-9 10l-9 -10z" fill="#e2c4ff" stroke="{V}" stroke-width="3"/>'
        for L in 'dgvwe':
            rows=f['l'][L];txt=''.join(f'<tspan x="{ox}" y="{oy+(y+1)*lh:.1f}">{esc(r)}</tspan>' for y,r in enumerate(rows) if r)
            if txt: s+=f'<text font-size="{fs}" fill="{col[L]}" class="{"b" if L in "wev" else ""}">{txt}</text>'
        s+=glow
        vis='visible' if i==9 else 'hidden'
        g+=f'<g style="visibility:{vis};animation:f{i} {tot:.2f}s step-end {b()} infinite">{s}</g>'
    # rain
    rnd=random.Random(8);rain=''
    for lay,(n,dur,o) in enumerate(((34,1.5,.20),(22,.95,.30))):
        d=''.join(f'M{x:.0f} {y:.0f}l{-l*.12:.1f} {l:.0f}' for x,y,l in ((rnd.uniform(0,960),rnd.uniform(0,H),rnd.uniform(10,26)) for _ in range(n)))
        rain+=f'<g style="animation:rn {dur}s linear {b()} infinite" stroke="#8b6cc4" stroke-opacity="{o}" stroke-width="1" fill="none"><path d="{d}"/><path d="{d}" transform="translate({H*.12:.1f} {-H})"/></g>'
    css+=f'@keyframes rn{{to{{transform:translate({-H*.12:.1f}px,{H}px)}}}}@keyframes eye{{0%,100%{{opacity:.95}}38%{{opacity:.6}}42%{{opacity:1}}70%{{opacity:.72}}}}.eye{{animation:eye 4.2s ease-in-out {b()} infinite}}@keyframes core{{0%,100%{{opacity:.45}}50%{{opacity:1}}}}.core{{animation:core 1.9s ease-in-out {b()} infinite}}@keyframes scan{{0%{{transform:translateY(-60px)}}55%,100%{{transform:translateY({H+20}px)}}}}'
    # wordmark
    w=J('wordmark')[NAME];x=430;y=152;gl='';pos=''
    dot=NAME.index('.')
    base=''.join(f'<path d="{p}" fill="{V if i>=dot else INK}"/>' for i,p in enumerate(w['glyphs']))
    mono=''.join(f'<path d="{p}"/>' for p in w['glyphs'])
    css+="""@keyframes g1{0%,91%,100%{opacity:0;transform:none}92%{opacity:.9;transform:translate(-9px,0)}93.5%{opacity:.9;transform:translate(7px,0)}95%{opacity:0}97%{opacity:.8;transform:translate(-4px,0)}98%{opacity:0}}
@keyframes g2{0%,91.5%,100%{opacity:0;transform:none}92.5%{opacity:1;transform:translate(12px,0)}94%{opacity:1;transform:translate(-8px,0)}96%{opacity:0}}"""
    word=f'<g transform="translate({x} {y})">{base}<g clip-path="url(#s1)"><g fill="{V}" style="opacity:0;animation:g1 7s step-end {b()} infinite">{mono}</g></g><g clip-path="url(#s2)"><g fill="{VH}" style="opacity:0;animation:g2 7s step-end {b()} infinite">{mono}</g></g></g>'
    C=26;A2=14;adv14=8.4;X=x+2
    defs=f'<radialGradient id="eg"><stop offset="0" stop-color="{VH}" stop-opacity=".85"/><stop offset=".28" stop-color="{V}" stop-opacity=".42"/><stop offset="1" stop-color="{VD}" stop-opacity="0"/></radialGradient><radialGradient id="fog"><stop offset="0" stop-color="{VD}" stop-opacity=".42"/><stop offset=".6" stop-color="{VX}" stop-opacity=".2"/><stop offset="1" stop-color="{VX}" stop-opacity="0"/></radialGradient><linearGradient id="sc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{V}" stop-opacity="0"/><stop offset=".95" stop-color="{V}" stop-opacity=".20"/><stop offset="1" stop-color="{VH}" stop-opacity=".7"/></linearGradient><clipPath id="s1"><rect x="-20" y="-72" width="460" height="17"/><rect x="-20" y="-28" width="460" height="9"/></clipPath><clipPath id="s2"><rect x="-20" y="-50" width="460" height="12"/><rect x="-20" y="-12" width="460" height="14"/></clipPath>'
    defs+=typed('c1',X+108,196,24,6,adv14,.4,A2,C,12)
    rowsA=[(CFG['tagline'],None)]+[(v,k) for k,v in CFG['whoami']]
    ga=prompt(X,212,'',14)+f'<g clip-path="url(#c1)">{t(X+109.2,212,"whoami",14,INK,"b")}</g>'
    # first line of the answer, then key/value rows
    st=1.3
    for i,(txt,key) in enumerate(rowsA):
        yy=244+i*26;n=len(txt)+(9 if key else 0);cid=f'a{i}';defs+=typed(cid,X,yy-16,24,n,8.1,st,A2,C,34);st+=n/34+.25
        body=(f'<tspan fill="{V}">{key:<9}</tspan>' if key else '')+esc(txt)
        ga+=f'<g clip-path="url(#{cid})">{t(X,yy,body,13.5,INK if key else "#d9cff0","" if key else "b")}</g>'
    q=CFG['motto']
    defs+=typed('c2',X+108,196,24,16,adv14,A2+.4,C,C,16)
    gb=prompt(X,212,'',14)+f'<g clip-path="url(#c2)">{t(X+109.2,212,"cat motto.txt",14,INK,"b")}</g>'
    st=A2+1.7
    for i,l in enumerate(q):
        defs+=typed(f'q{i}',X,232+i*31,34,len(l),12.6,st,C,C,20);st+=len(l)/20+.5
        gb+=f'<g clip-path="url(#q{i})">{t(X,256+i*31,esc(l),21,INK if i==0 else VH,"b")}</g>'
    by='— '+CFG['motto_by'];defs+=typed('q2',X,302,24,len(by),8,st,C,C,14);gb+=f'<g clip-path="url(#q2)">{t(X,318,by,13,GREY)}</g>'
    cur=f'<rect x="{X}" y="334" width="9" height="16" fill="{V}" style="animation:blink 1.1s step-end {b()} infinite"/>'
    body=f'<rect width="{W}" height="{H}" fill="{BG}"/><ellipse cx="205" cy="170" rx="330" ry="260" fill="url(#fog)"/>{rain}{g}<rect x="0" y="0" width="395" height="60" fill="url(#sc)" style="animation:scan 8s linear {b()} infinite"/>{word}<g>{ga}{window(0,A2,C,1)}</g><g visibility="hidden">{gb}{window(A2,C,C,0)}</g>{cur}'
    svg('header',W,H,f"{NAME} — {CFG['tagline']}. "+'. '.join(f'{k}: {v}' for k,v in CFG['whoami'])+'. '+' '.join(q),body,css,defs,dur=11)

# ---------------------------------------------------------------- cards
def wrap(s,n):
    out=[''];
    for w in s.split():
        if len(out[-1])+len(w)+1>n: out.append(w)
        else: out[-1]=(out[-1]+' '+w).strip()
    return out
def card(name,title,badge,desc,meta,lang,art,css='',defs='',phase=0):
    W,H=444,204
    bw=len(badge)*6.7+18
    s=t(22,40,f'<tspan fill="{DIM}">./</tspan>{esc(title)}',19,INK,'b')
    s+=f'<path d="M22 54h{bw:.0f}v13l-6 6H22z" fill="{VX}" fill-opacity=".55"/>'+t(30,67.5,esc(badge),11,VH)
    for i,l in enumerate(wrap(desc,33)): s+=t(22,98+i*19,esc(l),12.6,'#cfc6e2')
    s+=f'<circle cx="27" cy="179" r="4.5" fill="{lang[1]}"/>'+t(38,183,f'{lang[0]}<tspan fill="{DIM}"> · </tspan><tspan fill="{GREY}">{esc(meta)}</tspan>',11.5,INK)
    svg('card-'+name,W,H,f'{title} — {desc}',s+art,css,defs,dur=8)
def art_zero():
    Z=J('zero');n=len(Z);css='';art='';fs=8;ox,oy=300,16;D=2.7
    for i,(ring,sl) in enumerate(Z):
        a,z=i/n*100,(i+1)/n*100
        css+=f'@keyframes z{i}{{0%{{visibility:{"visible" if i==0 else "hidden"}}}'+(f'{a:.3f}%{{visibility:visible}}' if i else '')+(f'{z:.3f}%{{visibility:hidden}}' if i<n-1 else '')+'}'
        f=lambda rows,c:f'<text font-size="{fs}" fill="{c}" class="b">'+''.join(f'<tspan x="{ox}" y="{oy+(k+1)*8.6:.1f}">{esc(r)}</tspan>' for k,r in enumerate(rows) if r)+'</text>'
        art+=f'<g style="visibility:{"visible" if i==2 else "hidden"};animation:z{i} {D}s step-end {b()} infinite">{f(ring,"#d8cfee")}{f(sl,V)}</g>'
    return art,css,''
def art_dungeon():
    m=["####### ########","#.....# #......#","#.....###...$..#","#..k....+......#","#.....###......#","###+### ###.####","  #.#     #.#   ","###.#######.### ","#....+.......>#","#..~.#.......s#","##############"]
    m=[r.ljust(16) for r in m];cw,ch,ox,oy=7.7,12.4,300,24
    path=[(2,2),(3,3),(4,3),(5,3),(6,3),(7,3),(8,3),(9,3),(10,3),(11,3),(11,4),(11,5),(11,6),(11,7),(11,8),(10,8),(9,8),(8,8),(7,8),(6,8),(5,8),(4,8),(3,8),(3,7),(3,6),(3,5),(3,4),(3,3)]
    D=len(path)*.3
    X=[f'{ox+(a+.5)*cw:.1f}' for a,_ in path];Y=[f'{oy+(c+.65)*ch:.1f}' for _,c in path]
    an=lambda at,v:f'<animate attributeName="{at}" calcMode="discrete" dur="{D:.1f}s" begin="{b()}" repeatCount="indefinite" values="{";".join(v)}"/>'
    rows=lambda f,c:f'<text font-size="12.6" fill="{c}" class="b">'+''.join(f'<tspan x="{ox}" y="{oy+(k+1)*ch:.1f}">{esc("".join(q if f(q) else " " for q in r).rstrip()) or " "}</tspan>' for k,r in enumerate(m))+'</text>'
    wall=lambda q:q in '#+';it=lambda q:q in '$k~s>';fl=lambda q:q=='.'
    defs=f'<radialGradient id="to"><stop offset="0" stop-color="#fff"/><stop offset=".45" stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient><mask id="tm"><circle r="46" cx="{X[7]}" cy="{Y[7]}" fill="url(#to)">{an("cx",X)}{an("cy",Y)}</circle></mask>'
    art=f'<g opacity=".55">{rows(wall,"#3a2c55")}</g><g mask="url(#tm)">{rows(wall,"#b9a6e6")}{rows(fl,"#7d6ba8")}{rows(it,VH)}</g>'
    art+=f'<text class="b" font-size="13.5" fill="#fff" text-anchor="middle" x="{X[7]}" y="{float(Y[7])+4.3:.1f}">@{an("x",X)}{an("y",[f"{float(v)+4.3:.1f}" for v in Y])}</text>'
    return art,'',defs
ART={'zero':art_zero,'dungeon':art_dungeon}
def cards():
    for p in CFG['projects']:
        lang,meta=p.get('language'),[p['meta']] if p.get('meta') else []
        if p.get('repo'):
            a=json.loads(fetch(f"https://api.github.com/repos/{p['repo']}"));lang=lang or a['language'] or 'code'
            if a['stargazers_count']: meta.append(f"★ {a['stargazers_count']}")
            meta.append(ago(a['pushed_at']))
        art,css,defs=ART[p['art']]() if p.get('art') else ('','','')
        card(p['id'],p['name'],p['badge'],p['text'],' · '.join(meta),(lang,LANG.get(lang,V)),art,css,defs)

# ---------------------------------------------------------------- loadout as an arrangement
def loadout():
    W=900;rows=list(CFG['loadout'].items())
    x0,y0,rh,bar=138,70,38,36.6;H=y0+rh*len(rows)+30;nb=20;D=10
    s=prompt(24,38,'ls ~/loadout');css=''
    for i in range(nb+1): s+=f'<path d="M{x0+i*bar:.1f} {y0-6}V{y0+rh*len(rows)}" stroke="{LINE}" stroke-opacity="{1 if i%4==0 else .45}"/>'
    for i in range(0,nb,4): s+=t(round(x0+i*bar+4,1),y0-10,str(i//4+1),10,DIM)
    k=0;rnd=random.Random(5)
    for r,(lab,cl) in enumerate(rows):
        y=y0+r*rh
        s+=f'<path d="M24 {y+rh-.5}H{W-24}" stroke="{LINE}"/>'+t(24,y+23,lab+f'<tspan fill="{DIM}">/</tspan>',13.5,V,'b')
        for name,a,l in cl:
            x=x0+a*bar+1;w=l*bar-3;p0,p1=a/nb*100,(a+l)/nb*100
            css+=f'@keyframes k{k}{{0%{{opacity:{1 if p0==0 else 0}}}'+(f'{max(p0-.01,0):.2f}%{{opacity:0}}{p0:.2f}%{{opacity:1}}' if p0 else '')+f'{p1:.2f}%{{opacity:.9}}{min(p1+7,99.9):.2f}%,100%{{opacity:0}}}}'
            deco='';
            if lab=='sound':
                deco='<path d="'+''.join(f'M{x+10+q*4:.1f} {y+rh-6-h_:.1f}v{h_*2-0:.1f}' for q in range(int((w-16)/4)) for h_ in [ (1+5*abs(math.sin(q*.55+a))*rnd.uniform(.4,1))*.5])+f'" stroke="{V}" stroke-opacity=".55" stroke-width="1.6"/>'
            else:
                deco='<path d="'+''.join(f'M{x+10+q*13:.1f} {y+rh-5-rnd.choice((0,2.5,5)):.1f}h{rnd.choice((5,9)):d}' for q in range(int((w-20)/13)))+f'" stroke="{V}" stroke-opacity=".5" stroke-width="1.6"/>'
            box=f'<path d="M{x:.1f} {y+4}h{w:.1f}v{rh-14}l-5 5h{-(w-5):.1f}z" '
            s+=box+f'fill="#1a1128" stroke="#3a2660"/>'+deco+box+f'fill="{VD}" fill-opacity=".75" stroke="{VH}" style="opacity:0;animation:k{k} {D}s linear {b()} infinite"/>'+t(round(x+10,1),y+20,esc(name),12.6,INK,'b');k+=1
    e=x0+nb*bar
    css+=f'@keyframes ph{{from{{transform:translateX(0)}}to{{transform:translateX({nb*bar:.1f}px)}}}}'
    s+=f'<g style="animation:ph {D}s linear {b()} infinite"><rect x="{x0-34}" y="{y0-6}" width="34" height="{rh*len(rows)+6}" fill="url(#tr)"/><path d="M{x0} {y0-6}V{y0+rh*len(rows)}" stroke="{VH}" stroke-width="1.5"/><path d="M{x0-5} {y0-12}h10l-5 7z" fill="{VH}"/></g>'
    svg('loadout',W,H,'loadout: '+'; '.join(f'{l}: '+', '.join(c[0] for c in cl) for l,cl in rows),s,css,f'<linearGradient id="tr"><stop offset="0" stop-color="{V}" stop-opacity="0"/><stop offset="1" stop-color="{V}" stop-opacity=".28"/></linearGradient>',dur=12)

# ---------------------------------------------------------------- activity as a step sequencer
def activity(d,since):
    today=TODAY;d={k:v for k,v in d.items() if k<=today}
    N=16;mon=today-dt.timedelta(days=today.weekday());start=mon-dt.timedelta(weeks=N-1)
    W,H=900,312;sx,sy,cw,ch=94,72,26,20;D=8;css='';s=prompt(24,38,'play activity.flp --last 16-weeks')
    X=lambda c:sx+c*31+(c//4)*8
    days=['mon','tue','wed','thu','fri','sat','sun'];lastm=None
    lv=lambda n:0 if n==0 else 1 if n<=1 else 2 if n<=4 else 3 if n<=9 else 4
    fills={1:'#5b21b6',2:'#7c3aed',3:'#a855f7',4:'#d8b4fe'}
    for r in range(7):
        y=sy+r*28;hits=[c for c in range(N) if d.get(start+dt.timedelta(days=7*c+r),0)]
        s+=t(24,y+14.5,days[r],12.5,GREY)
        led=f'<circle cx="68" cy="{y+10}" r="3.6" fill="#2a1f40"/>'
        for c in hits: led+=f'<circle cx="68" cy="{y+10}" r="3.8" fill="{VH}" style="opacity:0;animation:hit {D}s linear {b(c*D/N)} infinite"/>'
        s+=led
        for c in range(N):
            day=start+dt.timedelta(days=7*c+r);n=d.get(day,0)
            if day>today: s+=f'<rect x="{X(c)}" y="{y}" width="{cw}" height="{ch}" rx="3" fill="none" stroke="{LINE}" stroke-dasharray="2 3"/>';continue
            base='#1d1629' if (c//4)%2==0 else '#2b213c'
            s+=f'<rect x="{X(c)}" y="{y}" width="{cw}" height="{ch}" rx="3" fill="{fills[lv(n)] if n else base}"/><path d="M{X(c)+3} {y+1.5}h{cw-6}" stroke="#fff" stroke-opacity="{.35 if n else .06}"/>'
            if n: s+=t(X(c)+cw/2,y+14.5,str(n),11.5,'#fff','b','text-anchor="middle"')+f'<rect x="{X(c)-1.5}" y="{y-1.5}" width="{cw+3}" height="{ch+3}" rx="4" fill="#f3e2ff" style="opacity:0;animation:hit {D}s linear {b(c*D/N)} infinite"/>'
            if day==today: s+=f'<rect x="{X(c)-2.5}" y="{y-2.5}" width="{cw+5}" height="{ch+5}" rx="5" fill="none" stroke="{INK}" stroke-opacity=".7"/>'
    for c in range(N):
        m=(start+dt.timedelta(days=7*c)).strftime('%b').lower()
        if m!=lastm: s+=t(X(c),sy+7*28+11,m,11,DIM);lastm=m
    css+='@keyframes hit{0%{opacity:.95}7%{opacity:0}100%{opacity:0}}@keyframes stp{'+''.join(f'{c/N*100:.3f}%{{transform:translateX({X(c)-X(0)}px)}}' for c in range(N))+'}'
    s+=f'<g style="animation:stp {D}s step-end {b()} infinite"><rect x="{X(0)-3}" y="{sy-6}" width="{cw+6}" height="{7*28+4}" rx="4" fill="{V}" fill-opacity=".13"/><rect x="{X(0)}" y="{sy-11}" width="{cw}" height="3" fill="{VH}"/></g>'
    tot=sum(d.values());l7=sum(v for k,v in d.items() if 0<=(today-k).days<7)
    ds=sorted(k for k in d if k<=today);best=max(d.items(),key=lambda e:e[1]);run=lon=0
    for k in ds: run=run+1 if d[k] else 0;lon=max(lon,run)
    cur=0;k=today if d.get(today) else today-dt.timedelta(1)
    while d.get(k):cur+=1;k-=dt.timedelta(1)
    pl=lambda n:f'{n} day'+('' if n==1 else 's')
    st=[('contributions',str(tot)),('last 7 days',str(l7)),('current streak',pl(cur)),('longest streak',pl(lon)),('best day',f'{best[1]} · {best[0].strftime("%b %d").lower()}'),('online since',since)]
    s+=f'<path d="M634.5 {sy-4}V{sy+7*28-6}" stroke="{LINE}"/>'
    for i,(a,v) in enumerate(st):
        y=sy+13+i*32;s+=t(656,y,a,12.8,GREY)+t(872,y,v,14 if i else 19,VH if i==0 else INK,'b','text-anchor="end"')
    s+=t(24,H-16,'last 365 days · auto-refreshed daily',10.5,DIM)
    svg('activity',W,H,f'activity: {tot} contributions in the last 365 days',s,css,dur=10)

def footer():
    W,H=900,64;rnd=random.Random(3);s='';css='@keyframes wv{0%,100%{transform:scaleY(.35)}50%{transform:scaleY(1)}}'
    for side in (0,1):
        for i in range(46):
            x=24+i*7 if side==0 else W-24-i*7;e=math.sin(math.pi*(i+1)/47)**.7;h=4+22*e*rnd.uniform(.25,1);p=i/46
            s+=f'<rect x="{x-1.25:.1f}" y="{32-h/2:.1f}" width="2.5" height="{h:.1f}" fill="{V if p>.62 else VD if p>.3 else "#3a2c55"}" style="transform-origin:{x}px 32px;animation:wv {rnd.uniform(.7,1.5):.2f}s ease-in-out {b(-rnd.random()*2)} infinite"/>'
    s+=f'<text x="450" y="37" font-size="14" text-anchor="middle" class="b" fill="{INK}"><tspan fill="{DIM}">[ </tspan>{esc(NAME.partition(".")[0])}<tspan fill="{V}">{esc("".join(NAME.partition(".")[1:]))}</tspan><tspan fill="{DIM}"> ]</tspan> saved.</text>'
    svg('footer',W,H,f'{NAME} saved.',s,css,frame=False)
since=dt.datetime.fromisoformat(json.loads(fetch(f'https://api.github.com/users/{LOGIN}'))['created_at'].replace('Z','+00:00')).strftime('%b %Y').lower()
header();cards();loadout();activity(contributions(),since);footer()
