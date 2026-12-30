"""Builds the animated beach SVGs of this profile from profile.json and live GitHub data.
Only the standard library is needed:  python generator/build.py
Optional: --at 12.5 renders the animations as if 12.5 s had passed (for screenshots), --out DIR writes elsewhere.
The pictures in generator/data are rendered 3D scenes (own work), the pixel hero is CC0 (Ninja Adventure pack).
"""
import argparse,base64,datetime as dt,json,math,os,pathlib,random,re,urllib.error,urllib.request
from html import escape as esc
ROOT=pathlib.Path(__file__).resolve().parent.parent;DATA=ROOT/'generator'/'data'
ap=argparse.ArgumentParser();ap.add_argument('--at',type=float,default=0);ap.add_argument('--out',default=str(ROOT/'assets'));args=ap.parse_args()
T,OUT=args.at,args.out;os.makedirs(OUT,exist_ok=True)
CFG=json.loads((ROOT/'profile.json').read_text(encoding='utf-8'))
NAME,LOGIN=CFG['name'],CFG['login']
J=lambda n:json.loads((DATA/f'{n}.json').read_text(encoding='utf-8'))
SPR,WID=J('sprites'),J('widths')
TODAY=dt.datetime.now(dt.timezone.utc).date()
LANG={'TypeScript':'#3178c6','JavaScript':'#e8c400','Python':'#3572A5','GDScript':'#478cbf','Rust':'#dea584','Kotlin':'#A97BFF','Java':'#b07219','C#':'#178600','C++':'#f34b7d','C':'#555555','HTML':'#e34c26','CSS':'#663399','Shell':'#4eaa25','Go':'#00ADD8','Lua':'#000080','Dart':'#00B4AB'}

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

# ---------------------------------------------------------------- drawing helpers
NAVY,SLATE,CREAM,WHITE='#0b3a5e','#4d7391','#fff8ea','#ffffff'
CORAL,SUN,AQUA,DEEP,PINK='#ff5247','#ffc52e','#10b6cf','#0a5d9c','#ff8cc0'
FONT={'bagel':('B',400),'rubik500':('R',500),'rubik700':('R',700)}
FACES=''.join(f"@font-face{{font-family:'{f}';src:url(data:font/woff2;base64,{(DATA/f'font_{n}.b64').read_text().strip()}) format('woff2');font-weight:{w}}}" for n,(f,w) in FONT.items())
BASE=FACES+"text{font-family:'R','Segoe UI',system-ui,sans-serif;font-weight:500}.h{font-family:'B','Segoe UI',system-ui,sans-serif;font-weight:400}.b{font-weight:700}@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
def b(delay=0): return f'{delay-T:.3f}s'
def uri(n): p=DATA/n;return f"data:image/{p.suffix[1:]};base64,"+base64.b64encode(p.read_bytes()).decode()
def tw(s,size,f='rubik500'): return sum(WID[f].get(c,.6) for c in s)*size
def t(x,y,s,size=14,fill=NAVY,cls='',extra=''): return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" class="{cls}" {extra}>{s}</text>'
def pic(n,w,h,x=0,y=0): return f'<image href="{uri(n)}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none"/>'
def svg(name,w,h,label,body,css='',defs='',r=18):
    s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}"><style>{BASE}{css}</style><defs><clipPath id="fr"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>{defs}</defs><g clip-path="url(#fr)">{body}</g></svg>'
    pathlib.Path(OUT,f'{name}.svg').write_text(s,encoding='utf-8',newline='\n');print(f'{name:15s} {len(s)//1024:5d} KB')
def sprite(name,seq,x=None,y=None,scale=1,file=None):
    """plays (frame, milliseconds) steps of a sprite sheet -> css, markup"""
    m=SPR[name];w,h,c,g=m['w'],m['h'],m['cols'],m['pad'];pw,ph=w+2*g,h+2*g;rows=-(-m['n']//c);tot=sum(d for _,d in seq);k='';at=0;last=None
    for f,d in seq:
        if f!=last: k+=f'{at/tot*100:.3f}%{{transform:translate({-(f%c)*pw-g:.3f}px,{-(f//c)*ph-g:.3f}px)}}'
        last=f;at+=d
    x,y=m['x'] if x is None else x,m['y'] if y is None else y
    return f'@keyframes s-{name}{{{k}}}',f'<svg x="{x:.3f}" y="{y:.3f}" width="{w*scale:.3f}" height="{h*scale:.3f}" viewBox="0 0 {w} {h}" overflow="hidden"><image href="{uri(file or name+".webp")}" width="{pw*c:.3f}" height="{ph*rows:.3f}" preserveAspectRatio="none" transform="translate({-g:.3f} {-g:.3f})" style="animation:s-{name} {tot/1000:.3f}s step-end {b()} infinite"/></svg>'
def bold(x,y,s,size,fill=WHITE,depth=5,dark=DEEP,anchor='start',extra=''):
    """round lettering with a solid edge below it"""
    a=f'font-size="{size}" class="h" text-anchor="{anchor}" {extra}'
    return ''.join(f'<text x="{x}" y="{y+d}" {a} fill="{dark}" stroke="{dark}" stroke-width="{size*.06:.1f}" stroke-linejoin="round">{s}</text>' for d in range(depth,-1,-1))+f'<text x="{x}" y="{y}" {a} fill="{fill}">{s}</text>'
def pill(x,y,s,dot=CORAL,size=13.5,fill=WHITE,ink=NAVY,op=1):
    w=tw(s,size,'rubik700')+42;h=size*2.05
    return f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" fill-opacity="{op}"/><circle cx="{x+h/2+1:.1f}" cy="{y+h/2:.1f}" r="4.6" fill="{dot}" style="animation:pl 2.4s ease-in-out {b()} infinite"/>'+t(f'{x+h/2+13:.1f}',f'{y+h/2+size*.355:.1f}',esc(s),size,ink,'b')
PL='@keyframes pl{0%,100%{opacity:1}50%{opacity:.35}}'
def wrap(s,width,size,f='rubik500'):
    r=[''];
    for w in s.split():
        if r[-1] and tw(r[-1]+' '+w,size,f)>width: r.append(w)
        else: r[-1]=(r[-1]+' '+w).strip()
    return r
def gulls(L):
    css='@keyframes fl{0%,100%{transform:scaleY(1)}50%{transform:scaleY(-.35)}}';s=''
    for i,(x,y,k,dx,d) in enumerate(L):
        css+=f'@keyframes g{i}{{0%{{transform:translate(0,0)}}50%{{transform:translate({dx/2}px,-14px)}}100%{{transform:translate({dx}px,0)}}}}'
        s+=f'<g style="animation:g{i} {d}s linear {b(-d*.35*i)} infinite"><g transform="translate({x} {y}) scale({k})"><g style="animation:fl {.62+.1*i}s ease-in-out {b(-.2*i)} infinite"><path d="M-17 -5C-12 -11 -5 -8 0 0C5 -8 12 -11 17 -5C11 -7 5 -3 0 3C-5 -3 -11 -7 -17 -5Z" fill="#fff"/><path d="M-17 -5l4 -1.8M17 -5l-4 -1.8" stroke="{NAVY}" stroke-width="2" stroke-linecap="round"/></g></g></g>'
    return css,s
def note(two): return '<ellipse cx="0" cy="0" rx="4.6" ry="3.5" transform="rotate(-20)"/><path d="M3 -1V-17h2.2V-1z"/>'+('<ellipse cx="12" cy="-2.5" rx="4.6" ry="3.5" transform="rotate(-20 12 -2.5)"/><path d="M15 -3.5V-20h2.2V-3.5zM3 -17L17.2 -20.5v5L3 -12z"/>' if two else '<path d="M5.2 -17c1 4 6 4.5 5.4 10c-.8 -3.4 -3 -4 -5.4 -4.6z"/>')

# ---------------------------------------------------------------- header: the hippo in its deck chair
def header():
    W,H=900,500;css=PL;s=pic('hero.webp',W,H)
    nod=lambda o,n:[(o+i,82) for i in range(8)]*n
    turn=[(i,66) for i in range(8,14)];chr_=[(i,62) for i in range(22,28)]
    seq=nod(0,4)+turn+nod(14,4)+turn[::-1]+nod(0,3)+chr_+[(27,900)]+chr_[::-1]
    feet=[(f if f<8 else f-14 if 14<=f<22 else 0,d) for f,d in seq]
    for n,q in (('hero_up',seq),('hero_feet',feet)): c,m=sprite(n,q);css+=c;s+=m
    # sun with slowly turning rays
    sx,sy=842,50;css+='@keyframes ry{to{transform:rotate(360deg)}}@keyframes sg{0%,100%{opacity:.55}50%{opacity:.85}}'
    defs='<radialGradient id="sg"><stop offset="0" stop-color="#fff6c8" stop-opacity=".95"/><stop offset=".35" stop-color="#ffe989" stop-opacity=".45"/><stop offset="1" stop-color="#ffe989" stop-opacity="0"/></radialGradient><radialGradient id="sd" cx=".4" cy=".35"><stop offset="0" stop-color="#fff3a6"/><stop offset=".6" stop-color="#ffd640"/><stop offset="1" stop-color="#ffb81c"/></radialGradient>'
    s+=f'<circle cx="{sx}" cy="{sy}" r="150" fill="url(#sg)" style="animation:sg 5s ease-in-out {b()} infinite"/><g style="transform-origin:{sx}px {sy}px;animation:ry 60s linear {b()} infinite">'
    for i in range(12): s+=f'<path d="M{sx-5.5} {sy-47}h11l-3.2 {-15 if i%2 else -23}a2.4 2.4 0 0 0 -4.6 0z" fill="#ffd640" stroke="#ffd640" stroke-width="3" stroke-linejoin="round" transform="rotate({i*30} {sx} {sy})"/>'
    s+=f'</g><circle cx="{sx}" cy="{sy}" r="36" fill="url(#sd)"/>'
    c,m=gulls([(440,58,1.05,170,30),(560,36,.7,150,38)]);css+=c;s+=m
    # lettering
    a,_,z=NAME.partition('.');z='.'+z if z else '';size=min(112,404/tw(NAME,1,'bagel'));x=868-tw(NAME,size,'bagel');y=168
    defs+=f'<linearGradient id="wm" x1="0" y1="0" x2="0" y2="1"><stop offset=".15" stop-color="#ffe04d"/><stop offset=".9" stop-color="#ff9d1c"/></linearGradient>'
    css+='@keyframes bo{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}'
    for layer in (0,1):   # first all edges, then all faces, so no edge covers a neighbour
        cx=x
        for i,ch in enumerate(NAME):
            g=''.join(f'<text x="{cx:.1f}" y="{y+d}" font-size="{size:.1f}" class="h" fill="{DEEP}" stroke="{DEEP}" stroke-width="7" stroke-linejoin="round">{esc(ch)}</text>' for d in (9,7,5,3,1,0)) if layer==0 else f'<text x="{cx:.1f}" y="{y}" font-size="{size:.1f}" class="h" fill="{WHITE if i<len(a) else "url(#wm)"}">{esc(ch)}</text>'
            s+=f'<g style="animation:bo 3.6s ease-in-out {b(i*.16-3.6)} infinite">{g}</g>';cx+=WID['bagel'].get(ch,.5)*size
    tag=esc(CFG['tagline']);ts=min(19.5,400/tw(CFG['tagline'],1,'rubik700'))
    s+=f'<text x="868" y="206.5" font-size="{ts:.1f}" class="b" text-anchor="end" fill="{DEEP}" stroke="{DEEP}" stroke-width="4.5" stroke-linejoin="round">{tag}</text><text x="868" y="205" font-size="{ts:.1f}" class="b" text-anchor="end" fill="{WHITE}">{tag}</text>'
    st=CFG['status'];pw=tw(st,15,'rubik700')+42;s+=pill(round(868-pw,1),221,st,'#2bc66b',15)
    # music from the headset
    css+='@keyframes no{0%{transform:translate(0,0) rotate(-8deg) scale(.6);opacity:0}12%{opacity:1}70%{opacity:1}100%{transform:translate(-34px,-92px) rotate(16deg) scale(1.15);opacity:0}}'
    for i in range(4): s+=f'<g transform="translate({92+i%2*10} {112+i%3*5})"><g fill="{(WHITE,SUN,WHITE,PINK)[i]}" stroke="{DEEP}" stroke-width="2.6" stroke-linejoin="round" paint-order="stroke" style="animation:no 5.2s ease-out {b(i*1.3-5.2)} infinite">{note(i%2)}</g></g>'
    # glitter on the water, a little sailing boat
    css+='@keyframes gl{0%,100%{opacity:0;transform:scaleX(.3)}50%{opacity:.95;transform:scaleX(1)}}@keyframes sb{0%,100%{transform:translate(0,0)}50%{transform:translate(-58px,0)}}@keyframes rk{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(3deg)}}';rnd=random.Random(5)
    for i in range(26):
        gy=290+88*rnd.random()**1.3;gx=rnd.uniform(600,890);gw=(5+13*(gy-285)/90)*rnd.uniform(.7,1.3)
        if 610<gx<815 and gy>352: continue
        s+=f'<rect x="{gx:.0f}" y="{gy:.0f}" width="{gw:.1f}" height="{1.2+1.4*(gy-285)/90:.1f}" rx="1" fill="#fff" style="transform-origin:{gx+gw/2:.0f}px {gy:.0f}px;animation:gl {rnd.uniform(1.8,3.6):.2f}s ease-in-out {b(-rnd.random()*3.6)} infinite"/>'
    s+=f'<g style="animation:sb 48s ease-in-out {b()} infinite"><g style="transform-origin:838px 286px;animation:rk 4s ease-in-out {b()} infinite"><path d="M826 283h25l-4.5 6h-16z" fill="{CORAL}"/><path d="M837.4 281V255l-10.5 26z" fill="#fff"/><path d="M839.4 281V259c6 7 8.500 14 9 22z" fill="{SUN}"/></g></g>'
    # crab
    css+='@keyframes cr{0%,8%{transform:translateX(0)}38%,54%{transform:translateX(-46px)}88%,100%{transform:translateX(0)}}@keyframes lg{0%,100%{transform:translateY(0)}50%{transform:translateY(-1.6px)}}@keyframes cl{0%,70%,100%{transform:rotate(0)}80%{transform:rotate(-22deg)}90%{transform:rotate(6deg)}}'
    s+=f'<g style="animation:cr 9s ease-in-out {b()} infinite"><g transform="translate(862 476)"><ellipse cx="0" cy="9.500" rx="19" ry="3.200" fill="#7a5a2c" opacity=".3"/><g stroke="#c22f27" stroke-width="2.600" stroke-linecap="round" fill="none"><path d="M-10 4l-6 5M-7 6l-4 5M10 4l6 5M7 6l4 5" style="animation:lg .28s linear {b()} infinite"/><path d="M-11 -1l-7 -5M11 -1l7 -5M-4 -6v-6M4 -6v-6"/></g><g style="transform-origin:-18px -6px;animation:cl 3s ease-in-out {b()} infinite"><path d="M-18 -5c-5 -1 -6 -8 -1 -10l1 5l4 -4c2 5 0 9 -4 9z" fill="{CORAL}"/></g><path d="M18 -5c5 -1 6 -8 1 -10l-1 5l-4 -4c-2 5 0 9 4 9z" fill="{CORAL}"/><ellipse cx="0" cy="0" rx="12.500" ry="8" fill="{CORAL}"/><ellipse cx="-3" cy="-3.500" rx="6" ry="2.600" fill="#ff8f80"/><circle cx="-4" cy="-13" r="3" fill="#fff"/><circle cx="4" cy="-13" r="3" fill="#fff"/><circle cx="-3.500" cy="-13" r="1.500" fill="{NAVY}"/><circle cx="4.500" cy="-13" r="1.500" fill="{NAVY}"/><path d="M-3.500 2.500q3.500 2.800 7 0" stroke="{NAVY}" stroke-width="1.400" fill="none" stroke-linecap="round"/></g></g>'
    m=' '.join(CFG['motto']);svg('header',W,H,f"{NAME} — {CFG['tagline']}. Status: {CFG['status']}. A pink hippo with headset and shades relaxes in a deck chair at the beach, cocktail in hand.",s,css,defs)

# ---------------------------------------------------------------- project cards
CW,CP,CH=444,232,366
def art_castle():
    css,s=sprite('castle_flag',[(i,95) for i in range(8)])
    # the real pixel hero of the game guards the gate
    css+='@keyframes ph{0%{transform:translateX(0)}25%{transform:translateX(-32px)}50%{transform:translateX(-64px)}75%{transform:translateX(-96px)}}@keyframes hp{0%,86%,100%{transform:translateY(0)}93%{transform:translateY(-15px)}}@keyframes cn{0%,84%{transform:translateY(8px);opacity:0}90%{opacity:1}100%{transform:translateY(-20px);opacity:0}}'
    s+=f'<ellipse cx="282" cy="214.500" rx="15" ry="3.600" fill="#6d4c1e" opacity=".42"/><g style="animation:cn 5s ease-out {b()} infinite"><circle cx="282" cy="164" r="6.500" fill="{SUN}" stroke="#c77f00" stroke-width="2"/><path d="M282 160.500v7" stroke="#c77f00" stroke-width="2"/></g>'
    s+=f'<g style="animation:hp 5s ease-in-out {b()} infinite"><svg x="247" y="164" width="70" height="70" viewBox="0 0 32 32" overflow="hidden"><image href="{uri("pixel_hero.png")}" width="128" height="32" style="image-rendering:pixelated;animation:ph .9s step-end {b()} infinite"/></svg></g>'
    return pic('castle.webp',CW,CP),css,s,''
def art_moto():
    css,s=sprite('moto_ride',[(i,62) for i in range(6)])
    css+='@keyframes sp{0%{transform:translateX(0);opacity:0}15%{opacity:.9}100%{transform:translateX(-150px);opacity:0}}';rnd=random.Random(8)
    for i in range(7):
        y=rnd.choice((58,82,104,128,150,176,190));w=rnd.randint(24,54);s+=f'<rect x="{rnd.randint(84,150)}" y="{y}" width="{w}" height="2.600" rx="1.300" fill="#fff" style="opacity:0;animation:sp {rnd.uniform(.7,1.2):.2f}s linear {b(-rnd.random()*2)} infinite"/>'
    # little route map: this is what the app does
    x,y=314,14;L='M12 52C26 50 22 32 38 33S52 50 66 44S70 20 86 22S96 16 102 13';dist=132
    css+=f'@keyframes rt{{0%{{stroke-dashoffset:{dist}}}80%,100%{{stroke-dashoffset:0}}}}@keyframes pn{{0%{{offset-distance:0%}}80%,100%{{offset-distance:100%}}}}'
    s+=f'<g transform="translate({x} {y})"><rect width="116" height="66" rx="12" fill="{WHITE}" fill-opacity=".94"/><clipPath id="mp"><rect x="4" y="4" width="108" height="58" rx="9"/></clipPath><g clip-path="url(#mp)"><rect width="116" height="66" fill="#d9f2d0"/><path d="M-2 14C20 20 30 6 52 12S90 4 120 -6V-4H-2z" fill="#8fdcf0"/><path d="M0 40L116 30M30 0V66M78 0L72 66" stroke="#fff" stroke-width="3"/><path d="{L}" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/><path d="{L}" fill="none" stroke="{CORAL}" stroke-width="4" stroke-linecap="round" pathLength="{dist}" stroke-dasharray="{dist}" style="animation:rt 7s ease-in-out {b()} infinite"/><circle cx="12" cy="52" r="4.500" fill="{WHITE}" stroke="{NAVY}" stroke-width="2.500"/><circle r="5.500" fill="{NAVY}" stroke="#fff" stroke-width="2.500" style="offset-path:path(\'{L}\');animation:pn 7s ease-in-out {b()} infinite"/></g></g>'
    return pic('moto.webp',CW,CP),css,s,''
ART={'castle':art_castle,'moto':art_moto}
def cards():
    for p in CFG['projects']:
        lang,meta,stars=p.get('language'),[p['meta']] if p.get('meta') else [],0
        if p.get('repo'):
            # a deleted or private repo must not stop the daily refresh of everything else
            try:
                a=json.loads(fetch(f"https://api.github.com/repos/{p['repo']}"));lang=lang or a['language'];stars=a['stargazers_count'];meta.append(ago(a['pushed_at']))
            except urllib.error.HTTPError as e:
                if e.code!=404: raise
                print(f"::warning::{p['repo']} not found, card built without live data")
        lang=lang or 'code';bg,css,fg,defs=ART[p['art']]()
        s=bg+fg+f'<rect y="{CP}" width="{CW}" height="{CH-CP}" fill="{CREAM}"/><path d="M0 {CP}'+''.join(f'q9.250 -7 18.500 0t18.500 0' for _ in range(12))+f'V{CP+12}H0z" fill="{CREAM}"/>'
        s+=pill(10,11,p['badge'],'#2bc66b' if p.get('repo') else SUN,11.8,op=.94)
        s+=t(22,CP+40,esc(p['name']),29,NAVY,'h')
        if p.get('repo'):   # arrow: this card leads somewhere
            s+=f'<circle cx="{CW-34}" cy="{CP+30}" r="15" fill="{CORAL}"/><path d="M{CW-39.5} {CP+35.5}l10 -10m-8 0h8v8" fill="none" stroke="#fff" stroke-width="2.800" stroke-linecap="round" stroke-linejoin="round"/>'
        for i,l in enumerate(wrap(p['text'],CW-48,14.6)[:2]): s+=t(22,CP+64+i*20,esc(l),14.6,'#2c5878')
        y=CH-17;s+=f'<circle cx="28" cy="{y-4.6}" r="5.500" fill="{LANG.get(lang,AQUA)}"/>'+t(40,y,esc(lang),13.2,NAVY,'b');x=40+tw(lang,13.2,'rubik700')+12
        if stars: s+=f'<path transform="translate({x+6:.1f} {y-4.8}) scale(.62)" d="M0 -10l3 6.500l7 .8l-5.200 4.800l1.400 7l-6.200 -3.500l-6.200 3.500l1.400 -7l-5.200 -4.800l7 -.8z" fill="{SUN}" stroke="#d99a00" stroke-width="1.500"/>'+t(f'{x+16:.1f}',y,str(stars),13.2,NAVY,'b');x+=16+tw(str(stars),13.2,'rubik700')+12
        s+=t(f'{x:.1f}',y,esc(' · '.join(meta)),13.2,SLATE)
        svg(f"card-{p['id']}",CW,CH,f"{p['name']}: {p['text']} ({p['badge']})",s,PL+css,defs,16)

# ---------------------------------------------------------------- recommendation: a plane pulls a banner for someone else's repo
def recommend():
    R=CFG['recommend'];owner,repo=R['repo'].split('/');W,H=900,270;css='';meta=list(R['meta'])
    # not our repo: if it moves or has no release, the picture is still built, just without the version
    try: meta.append(json.loads(fetch(f"https://api.github.com/repos/{R['repo']}/releases/latest"))['tag_name'])
    except (OSError,KeyError,ValueError) as e: print('recommend: no release info,',e)
    s=pic('sky_plane.webp',W,H)
    # one travelling wave moves plane, rope and cloth: y(x,t)=A*sin(wt-kx); every strip is shifted and sheared so that the cloth stays closed
    A,P,LW=6.5,3.0,430;k=2*math.pi/LW;x0,bw,by,bh,n=322,560,40,92,16;d=bw/n
    def kf(nm,dx,q=18): return f'@keyframes {nm}{{'+''.join(f'{i/q*100:.2f}%{{transform:translateY({A*math.sin(f):.3f}px) skewY({math.degrees(math.atan((math.sin(f-k*dx)-math.sin(f))*A/dx)) if dx else 0:.3f}deg)}}' for i in range(q+1) for f in [2*math.pi*i/q])+'}'
    lag=lambda x:b(k*(x-x0)/(2*math.pi)*P-2*P)
    css+=kf('st',d)+kf('rp',x0-262)+kf('bb',0)+f'@keyframes sh{{to{{transform:translateX({LW}px)}}}}'+'@keyframes pr{0%,100%{transform:scaleY(1)}50%{transform:scaleY(-1)}}'
    cl=''.join(f'<clipPath id="c{i}"><rect x="{x0+i*d-(1.2 if i else 0):.2f}" y="0" width="{d+(2.4 if 0<i<n-1 else 1.2):.2f}" height="200"/></clipPath>' for i in range(n))
    # banner artwork
    size=min(50,(bw-250)/tw(repo,1,'bagel'));g=f'<rect x="{x0}" y="{by}" width="{bw}" height="{bh}" fill="{CREAM}"/><rect x="{x0}" y="{by}" width="{bw}" height="8" fill="{CORAL}"/><rect x="{x0}" y="{by+bh-8}" width="{bw}" height="8" fill="{CORAL}"/>';shade=f'<rect x="{x0-2*LW}" y="{by}" width="{bw+3*LW}" height="{bh}" fill="url(#ck)" style="animation:sh {P}s linear {b()} infinite"/>'
    rx=x0+24;g+=t(rx,by+bh/2+size*.35,esc(repo),f'{size:.1f}',NAVY,'h');px=rx+tw(repo,size,'bagel')+22;pw=x0+bw-20-px;ps=min(24,pw/tw(R['pitch'],1,'bagel'))
    parts=re.findall(r'[^.!?]+[.!?]*',R['pitch']) if ps<21 else [R['pitch']];ps=min(25,pw/max(tw(q.strip(),1,'bagel') for q in parts))
    for i,q in enumerate(parts): g+=t(f'{px:.1f}',f'{by+bh/2+ps*.35+(i-(len(parts)-1)/2)*ps*1.12:.1f}',esc(q.strip()),f'{ps:.1f}',CORAL,'h')
    defs=cl+f'<g id="bn">{g}{shade}</g><linearGradient id="ck" gradientUnits="userSpaceOnUse" x1="{x0-LW/4}" x2="{x0+LW*3/4}" y1="0" y2="0" spreadMethod="repeat"><stop offset="0" stop-color="{NAVY}" stop-opacity=".17"/><stop offset=".25" stop-color="{NAVY}" stop-opacity=".07"/><stop offset=".5" stop-color="#fff" stop-opacity=".25"/><stop offset=".75" stop-color="{NAVY}" stop-opacity=".07"/><stop offset="1" stop-color="{NAVY}" stop-opacity=".17"/></linearGradient>'
    # rope, yoke, cloth
    s+=f'<g style="transform-origin:262px 0;animation:rp {P}s linear {lag(262)} infinite"><path d="M236 108L300 86" stroke="{NAVY}" stroke-width="2" fill="none"/><path d="M{x0} {by+3}L298 {by+bh/2}L{x0} {by+bh-3}" stroke="{NAVY}" stroke-width="2.400" fill="none" stroke-linejoin="round"/></g>'
    for i in range(n):
        x=x0+i*d;s+=f'<g style="transform-origin:{x:.2f}px 0;animation:st {P}s linear {lag(x)} infinite"><g clip-path="url(#c{i})" opacity=".999"><use href="#bn"/></g></g>'
    c,m=sprite('plane',[(i,90) for i in range(8)],2,6);css+=c
    s+=f'<g style="animation:bb {P}s linear {lag(130)} infinite">{m}<g transform="rotate(-6 57 112)"><ellipse cx="55" cy="113" rx="9" ry="45" fill="#fff" opacity=".28"/><g style="transform-origin:55px 113px;animation:pr .16s linear {b()} infinite"><path d="M52 113C48 96 50 78 55 70C60 78 60 96 57 113zM52 113C50 130 50 148 55 156C60 148 62 130 57 113z" fill="{NAVY}" opacity=".55"/></g></g></g>'
    # what it is
    tx=322
    for i,l in enumerate(wrap(R['text'],520,15.5,'rubik700')[:2]): s+=t(tx,176+i*21,esc(l),15.5,NAVY,'b')
    cw=tw(R['button'],15,'rubik700')+48;css+='@keyframes bt{0%,100%{transform:scale(1)}50%{transform:scale(1.045)}}'
    s+=f'<g style="transform-origin:{tx+cw/2:.0f}px 230px;animation:bt 2.4s ease-in-out {b()} infinite"><rect x="{tx}" y="214" width="{cw:.1f}" height="35" rx="17.500" fill="#c9322a"/><rect x="{tx}" y="211" width="{cw:.1f}" height="35" rx="17.500" fill="{CORAL}"/><path d="M{tx+18} 222.500l10 6l-10 6z" fill="#fff"/>'+t(tx+35,234,esc(R['button']),15,WHITE,'b')+'</g>'
    s+=t(f'{tx+cw+16:.1f}',234,esc(' · '.join([f'by {owner}']+meta)),13.4,NAVY,'b')
    svg('recommend',W,H,f"{repo} by {owner}: {R['pitch']} {R['text']}",s,css,defs)

# ---------------------------------------------------------------- loadout as a row of cocktails
MIX=[['#f7dd4b','#ffab2c','#ff5fc4','#b63bff'],['#14e4ea','#3fa2ff','#a72ff0'],['#ec8791','#dc1cc4'],['#e8f37c','#55e9a2'],['#fffdf5','#ffa928','#9a24e8']]
def loadout():
    W,H,PH=900,440,300;css='@keyframes bu{0%{transform:translateY(0);opacity:0}15%{opacity:.85}85%{opacity:.7}100%{transform:translateY(var(--r));opacity:0}}';s=pic('bar.webp',W,PH);rnd=random.Random(2)
    # (centre, half width, bottom, top) of every drink
    for cx,hw,y1,y0 in ((90,26,242,122),(270,22,205,122),(450,14,150,130),(630,38,240,188),(810,36,182,140)):
        for _ in range(9): r=rnd.uniform(1.1,2.5);s+=f'<circle cx="{cx+rnd.uniform(-hw,hw):.1f}" cy="{y1-3-rnd.random()*8:.1f}" r="{r:.1f}" fill="#fff" style="--r:{-(y1-y0-8)}px;opacity:0;animation:bu {rnd.uniform(2.2,4.6):.2f}s linear {b(-rnd.random()*5)} infinite"/>'
    s+=bold(450,47,'today&#8217;s mix',34,WHITE,5,DEEP,'middle')
    s+=f'<rect y="{PH}" width="{W}" height="{H-PH}" fill="{CREAM}"/>'
    for i,(g,L) in enumerate(CFG['loadout'].items()):
        cx=90+i*180
        if i: s+=f'<path d="M{i*180} {PH+20}V{H-20}" stroke="#f0dcb4" stroke-width="2" stroke-dasharray="1 7" stroke-linecap="round"/>'
        w=max([tw(q,14.6) for q in L]+[0])+20;x=cx-w/2;s+=t(cx,PH+37,esc(g),23,NAVY,'h','text-anchor="middle"')
        for j,q in enumerate(L):
            y=PH+61+j*21;m=MIX[i%5];s+=f'<circle cx="{x+5:.1f}" cy="{y-5}" r="5.500" fill="{m[j%len(m)]}" stroke="{NAVY}" stroke-opacity=".22"/>'+t(f'{x+19:.1f}',y,esc(q),14.6,'#2c5878')
    svg('loadout',W,H,'loadout as cocktails: '+'; '.join(f"{g}: {', '.join(L)}" for g,L in CFG['loadout'].items()),s,css)

# ---------------------------------------------------------------- contributions as a surf report
def activity(d,since):
    today=TODAY;d={k:v for k,v in d.items() if k<=today};N=16;mon=today-dt.timedelta(days=today.weekday());start=mon-dt.timedelta(weeks=N-1);W,H=900,340
    wk=[sum(d.get(start+dt.timedelta(days=7*c+r),0) for r in range(7)) for c in range(N)];top=max(max(wk),1)
    s=pic('sky_surf.webp',W,H);css=PL;X=lambda c:36+c*31.5;base=292;hh=[v/top*118 for v in wk]
    # the crest goes exactly through every weekly total; behind the current week it stays level, that is where the hippo floats
    def hgt(x):
        c=(x-X(0))/31.5
        if c<=0: return hh[0]
        if c>=N-1: e=(c-(N-1))/3.2;return hh[-1]*(1 if e<=1 else max(0,.5+.5*math.cos(math.pi*min(1,(e-1)/1.1))))
        i=int(c);f=c-i;return hh[i]+(hh[i+1]-hh[i])*(.5-.5*math.cos(math.pi*f))
    pts=[(x,base-hgt(x)-1.6*math.sin(x*.13)) for x in range(-6,W+13,6)];line='M'+'L'.join(f'{x} {y:.1f}' for x,y in pts)
    defs=f'<linearGradient id="wv" gradientUnits="userSpaceOnUse" x1="0" y1="{base-120}" x2="0" y2="{H}"><stop offset="0" stop-color="#5fe6e0"/><stop offset=".45" stop-color="#19b4d4"/><stop offset="1" stop-color="#0a6fb4"/></linearGradient><clipPath id="sea"><path d="{line}V{H+10}H-6z"/></clipPath>'
    s+=f'<path d="{line}V{H+10}H-6z" fill="url(#wv)"/><g clip-path="url(#sea)">'
    css+='@keyframes dr{to{transform:translateX(-120px)}}@keyframes fo{0%,100%{opacity:.95}50%{opacity:.6}}@keyframes bo{0%,100%{transform:translateY(0) rotate(-2.500deg)}50%{transform:translateY(-6px) rotate(2.500deg)}}'
    for j in range(5):
        o=14+j*17;s+=f'<path d="M'+'L'.join(f'{x} {base-hgt(x)*(1-.12*j)+o+2.6*math.sin(x*2*math.pi/120+j*1.7):.1f}' for x in range(-6,W+13,10))+f'" fill="none" stroke="#fff" stroke-opacity="{.34-.05*j:.2f}" stroke-width="2.200" stroke-dasharray="{26-3*j} {34+7*j} {10+j} 50" stroke-linecap="round" style="animation:do {9+2*j}s linear {b()} infinite"/>'
    css+='@keyframes do{to{stroke-dashoffset:-240}}'
    s+='</g>'+f'<path d="{line}" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" style="animation:fo 4s ease-in-out {b()} infinite"/>'
    # foam on every week with a wave
    rnd=random.Random(3)
    for c in range(N-1):
        if wk[c]:
            y=base-hh[c]
            for _ in range(4): s+=f'<circle cx="{X(c)+rnd.uniform(-9,9):.1f}" cy="{y+rnd.uniform(-2,5):.1f}" r="{rnd.uniform(2.2,4.4):.1f}" fill="#fff"/>'
            s+=f'<text x="{X(c)}" y="{y-12:.1f}" font-size="14" class="b" text-anchor="middle" fill="{NAVY}" stroke="#fff" stroke-width="3.500" stroke-opacity=".75" stroke-linejoin="round" paint-order="stroke">{wk[c]}</text>'
    # the hippo rides the current week
    hx=X(N-1)+22;hy=base-hh[-1];c_,m=sprite('ring',[(i,190) for i in range(8)],hx-63,hy-77);css+=c_
    front='M'+'L'.join(f'{x:.0f} {base-min(hgt(x),hh[-1]+4)+5+1.8*math.sin(x*.16):.1f}' for x in [hx-66+i*6 for i in range(23)])
    s+=f'<g style="transform-origin:{hx:.0f}px {hy:.0f}px;animation:bo 3.8s ease-in-out {b()} infinite">{m}</g><path d="{front}V{H+10}H{hx-66:.0f}z" fill="url(#wv)"/><path d="{front}" fill="none" stroke="#fff" stroke-opacity=".85" stroke-width="3.500" stroke-linecap="round"/>'
    lab=f'this week: {wk[-1]}';lw=tw(lab,14,'rubik700')+24;lx=min(max(hx-lw/2,8),W-lw-8);ly=hy-116
    s+=f'<path d="M{hx-7:.0f} {ly+25:.0f}h14l-7 9z" fill="#fff"/><rect x="{lx:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="27" rx="13.500" fill="#fff"/>'+t(f'{lx+lw/2:.1f}',f'{ly+18.5:.1f}',lab,14,NAVY,'b','text-anchor="middle"')
    # months in the water
    lastm=None
    for c in range(N):
        m=(start+dt.timedelta(days=7*c)).strftime('%b').lower()
        if m!=lastm: s+=t(X(c),H-13,m,13,WHITE,'b','text-anchor="middle"');lastm=m
    tot=sum(d.values());l7=sum(v for k,v in d.items() if 0<=(today-k).days<7);ds=sorted(d);best=max(d.items(),key=lambda e:e[1]);run=lon=0
    for k in ds: run=run+1 if d[k] else 0;lon=max(lon,run)
    cur=0;k=today if d.get(today) else today-dt.timedelta(1)
    while d.get(k):cur+=1;k-=dt.timedelta(1)
    pl=lambda n:f'{n} day'+('' if n==1 else 's');surf='flat' if l7==0 else 'mellow' if l7<10 else 'good' if l7<40 else 'pumping'
    s+=bold(26,50,'surf report',34,WHITE,5,DEEP)+t(28,78,'contributions per week, last 16 weeks',13.6,NAVY,'b')
    st=[('contributions',str(tot)),('last 7 days',str(l7)),('current streak',pl(cur)),('longest streak',pl(lon)),('best day',f'{best[1]} · {best[0].strftime("%b %d").lower()}' if best[1] else '–'),('at the beach since',since)]
    bx,by,bw,bh=640,20,240,214;s+=f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="16" fill="{CREAM}" fill-opacity=".95"/>'+t(bx+18,by+33,'surf is',20,NAVY,'h')+t(f'{bx+18+tw("surf is ",20,"bagel"):.1f}',by+33,surf,20,CORAL,'h')
    for i,(a,v) in enumerate(st): y=by+62+i*26.5;s+=t(bx+18,y,a,13.6,'#2c5878')+t(bx+bw-18,y,v,14.4,NAVY,'b','text-anchor="end"')
    svg('activity',W,H,f'surf report: {tot} contributions in the last year, {l7} in the last 7 days, current streak {pl(cur)}',s,css,defs)

# ---------------------------------------------------------------- footer: a line in the sand
def footer():
    W,H=900,200;s=pic('sand.webp',W,H);css='';L=CFG['motto'];size=min(37,780/max(tw(l,1,'bagel') for l in L))
    def carve(x,y,q,z,anchor='middle'):
        a=f'font-size="{z:.1f}" class="h" text-anchor="{anchor}"';q=esc(q).replace("'",'&#8217;')
        return f'<text x="{x+1.8}" y="{y+2.2}" {a} fill="#fff6dc">{q}</text><text x="{x-1}" y="{y-1.2}" {a} fill="#5f3d12" opacity=".6">{q}</text><text x="{x}" y="{y}" {a} fill="#9d6c30">{q}</text>'
    y=54
    for l in L: s+=carve(450,y,l,size);y+=size*1.12
    s+=carve(450,y+2,'– '+CFG['motto_by'],size*.72)
    # hippo tracks on the left, a starfish on the right
    foot='<ellipse rx="9.500" ry="8.500"/><ellipse cx="-8" cy="-7.500" rx="2.900" ry="3.500" transform="rotate(-24 -8 -7.500)"/><ellipse cx="-2.900" cy="-10.500" rx="2.900" ry="3.600"/><ellipse cx="2.900" cy="-10.500" rx="2.900" ry="3.600"/><ellipse cx="8" cy="-7.500" rx="2.900" ry="3.500" transform="rotate(24 8 -7.500)"/>'
    for i in range(5):
        for sd in (0,1): s+=f'<g transform="translate({34+i*13+sd*27} {182-i*36-sd*17}) rotate(18) scale(.95)"><g fill="#fff6dc" transform="translate(1.600 1.900)">{foot}</g><g fill="#a97a3c">{foot}</g></g>'
    star='M'+'L'.join(f'{r*math.sin(i*math.pi/5):.1f} {-r*math.cos(i*math.pi/5):.1f}' for i in range(10) for r in [22 if i%2==0 else 9.5])+'z'
    s+=f'<g transform="translate(838 62) rotate(14)"><path d="{star}" transform="translate(3 4)" fill="#6d4a1a" stroke="#6d4a1a" stroke-width="9" stroke-linejoin="round" opacity=".35"/><path d="{star}" fill="{CORAL}" stroke="{CORAL}" stroke-width="9" stroke-linejoin="round"/>'+''.join(f'<circle cx="{q*math.sin(i*2*math.pi/5):.1f}" cy="{-q*math.cos(i*2*math.pi/5):.1f}" r="{2.3-q*.05:.2f}" fill="#ffb3a6"/>' for i in range(5) for q in (6,12,18))+'</g>'
    # a wave comes in, stops at the last line and leaves wet sand behind
    D=11;edge=lambda o,am,ph:'M-20 '+f'{o}'+''.join(f'L{x} {o+am*math.sin(x*.011+ph)+am*.5*math.sin(x*.027+ph*2):.1f}' for x in range(-20,W+31,10))
    css+='@keyframes wi{0%{transform:translateY(58px)}36%{transform:translateY(0);animation-timing-function:ease-in-out}48%{transform:translateY(2px);animation-timing-function:ease-in}84%,100%{transform:translateY(58px)}}@keyframes wt{0%,14%{opacity:0}36%,48%{opacity:.34}100%{opacity:0}}@keyframes fb{0%{opacity:.5}36%{opacity:1}70%,100%{opacity:.35}}'
    s+=f'<path d="{edge(160,6,.4)}V{H+90}H-20z" fill="#8a6230" style="opacity:0;animation:wt {D}s ease-out {b()} infinite"/>'
    s+=f'<g style="animation:wi {D}s ease-out {b()} infinite"><path d="{edge(164,6,.4)}V{H+90}H-20z" fill="#7fe3e6" fill-opacity=".62"/><path d="{edge(180,5,1.3)}V{H+90}H-20z" fill="#25b9d6" fill-opacity=".72"/><path d="{edge(194,4,2.2)}V{H+90}H-20z" fill="#0f93c6" fill-opacity=".8"/><g style="animation:fb {D}s linear {b()} infinite"><path d="{edge(164,6,.4)}" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round"/>'
    rnd=random.Random(6)
    for i in range(70): x=rnd.uniform(0,W);y=164+6*math.sin(x*.011+.4)+3*math.sin(x*.027+.8);s+=f'<circle cx="{x:.0f}" cy="{y+rnd.uniform(-3,16)*rnd.random():.1f}" r="{rnd.uniform(1.4,5):.1f}" fill="#fff" opacity="{rnd.uniform(.6,1):.2f}"/>'
    s+=f'<path d="{edge(180,5,1.3)}" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="3.500" stroke-dasharray="40 26 12 30" stroke-linecap="round"/></g></g>'
    svg('footer',W,H,' '.join(L)+f" – {CFG['motto_by']}, written in the sand",s,css)

if __name__=='__main__':
    since=dt.datetime.fromisoformat(json.loads(fetch(f'https://api.github.com/users/{LOGIN}'))['created_at'].replace('Z','+00:00')).strftime('%b %Y').lower()
    header();cards()
    if CFG.get('recommend'): recommend()
    loadout();activity(contributions(),since);footer()
