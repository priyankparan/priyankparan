import math, os, random, json, datetime, urllib.request
from xml.dom import minidom
random.seed(11)
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
O=os.environ.get('OUT') or os.path.join(ROOT,'assets')
os.makedirs(O,exist_ok=True)
F="'Fira Code','JetBrains Mono',Consolas,monospace"
J="'Noto Sans JP','Hiragino Sans','Yu Gothic',Meiryo,sans-serif"
T,M,P,V,B,G='#5eead4','#99f6e4','#f9a8d4','#a78bfa','#7aa2f7','#fde68a'
PAL={'teal':('#b6fff3','#2dd4bf','#0f766e'),'pink':('#fde2f0','#f9a8d4','#b4527f'),'violet':('#e4dcff','#a78bfa','#5b45a8'),'blue':('#cfe0ff','#7aa2f7','#3b5bb0'),'mint':('#d6fff6','#5eead4','#0b8f84'),'gold':('#fff3c4','#fde68a','#a8842a')}
def mix(a,b,t):
    a=[int(a[i:i+2],16) for i in (1,3,5)];b=[int(b[i:i+2],16) for i in (1,3,5)]
    return '#%02x%02x%02x'%tuple(round(a[i]+(b[i]-a[i])*t) for i in range(3))
def pj(x,y,z,cx,cy,u): return (cx+(x-y)*0.866*u, cy+(x+y)*0.5*u-z*u)
def poly(pp,fill,ex=''): return '<polygon points="%s" fill="%s" %s/>'%(' '.join('%.1f,%.1f'%p for p in pp),fill,ex)
def cube(x,y,z0,w,d,h,cx,cy,u,pal):
    t,l,r=PAL[pal]; z1=z0+h; Q=lambda a,b,c: pj(a,b,c,cx,cy,u)
    st='stroke="rgba(255,255,255,.3)" stroke-width="0.8" stroke-linejoin="round"'; i=.28
    return (poly([Q(x,y+d,z0),Q(x+w,y+d,z0),Q(x+w,y+d,z1),Q(x,y+d,z1)],l,st)+poly([Q(x+w,y,z0),Q(x+w,y+d,z0),Q(x+w,y+d,z1),Q(x+w,y,z1)],r,st)+
            poly([Q(x,y,z1),Q(x+w,y,z1),Q(x+w,y+d,z1),Q(x,y+d,z1)],t,st)+poly([Q(x+i,y+i,z1),Q(x+w-i,y+i,z1),Q(x+w-i,y+d-i,z1),Q(x+i,y+d-i,z1)],'#ffffff','opacity=".35"'))
def bob(inner,dur=4,begin=0,amp=6):
    return '<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -%s;0 0" keyTimes="0;.5;1" dur="%ss" begin="%ss" repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .6 1;.4 0 .6 1"/>%s</g>'%(amp,dur,begin,inner)
def save(name,w,h,body,defs=''):
    x='<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img"><defs>%s</defs>%s</svg>'%(w,h,w,h,defs,body)
    minidom.parseString(x.encode()); open(os.path.join(O,name),'w',encoding='utf-8').write(x)
def sparkle(x,y,s=1,col=G,dur=3,begin=0):
    return f'<path transform="translate({x} {y}) scale({s})" d="M0-7 L1.6-1.6 L7 0 L1.6 1.6 L0 7 L-1.6 1.6 L-7 0 L-1.6-1.6Z" fill="{col}"><animate attributeName="opacity" values=".1;1;.1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></path>'
def butterfly(x,y,s=1,dx=34,dy=-14,dur=12,begin=0):
    wing='<path d="M0 0 C-12 -18 -28 -10 -20 4 C-17 10 -6 7 0 0Z"/><path d="M0 1 C-9 5 -16 15 -9 18 C-4 19 -1 10 0 1Z"/>'
    return (f'<g transform="translate({x} {y}) scale({s})"><g><animateTransform attributeName="transform" type="translate" values="0 0;{dx} {dy};{2*dx} 0;{dx} {-dy};0 0" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
            f'<g><animateTransform attributeName="transform" type="scale" values="1 1;.3 1;1 1" dur=".75s" repeatCount="indefinite"/><g fill="url(#wing)" opacity=".92">{wing}<g transform="scale(-1 1)">{wing}</g></g><line y1="-5" y2="9" stroke="#e6fffb" stroke-width="1.5" stroke-linecap="round"/></g></g></g>')
COM=('<filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
'<filter id="au" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="38"/></filter>'
'<linearGradient id="face" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#12394a"/><stop offset="1" stop-color="#081722"/></linearGradient>'
'<linearGradient id="bord" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5eead4"/><stop offset=".55" stop-color="#a78bfa"/><stop offset="1" stop-color="#f9a8d4"/></linearGradient>'
'<linearGradient id="hdr" x1="0" x2="1"><stop offset="0" stop-color="#5eead4" stop-opacity=".24"/><stop offset="1" stop-color="#f9a8d4" stop-opacity=".08"/></linearGradient>'
'<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".10"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
'<linearGradient id="wing" x1="0" x2="1"><stop offset="0" stop-color="#5eead4"/><stop offset="1" stop-color="#f9a8d4"/></linearGradient>'
'<radialGradient id="shd"><stop offset="0" stop-color="#5eead4" stop-opacity=".20"/><stop offset="1" stop-color="#5eead4" stop-opacity="0"/></radialGradient>'
'<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#5eead4" opacity=".16"/></pattern>')
def card(w,h,title,jp,right):
    c=['<ellipse cx="%d" cy="%d" rx="%d" ry="22" fill="url(#shd)"/>'%(40+w//2,h+66,w*45//100)]
    for i in range(6,0,-1): c.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" rx="16" fill="%s" stroke="#1b4a5c" stroke-opacity=".45"/>'%(40+i*2.4,36+i*2.6,w,h,mix('#0d2a38','#040a10',i/6)))
    c.append(f'<rect x="40" y="36" width="{w}" height="{h}" rx="16" fill="url(#face)"/><g clip-path="url(#cc)"><rect x="40" y="36" width="{w}" height="{h}" fill="url(#dots)"/><rect x="40" y="36" width="{w}" height="44" fill="url(#hdr)"/><rect x="-160" y="30" width="110" height="{h+20}" fill="url(#shine)" transform="skewX(-18)"><animate attributeName="x" values="-160;{w+260}" dur="7s" repeatCount="indefinite"/></rect></g>')
    c.append(f'<rect x="40" y="36" width="{w}" height="{h}" rx="16" fill="none" stroke="url(#bord)" stroke-width="1.4"/><line x1="40" x2="{40+w}" y1="80" y2="80" stroke="{T}" stroke-opacity=".18"/>')
    for k,col in enumerate((P,V,T)): c.append(f'<circle cx="{64+k*16}" cy="58" r="4.5" fill="{col}"/>')
    tx=124+len(title)*12.6+18
    c.append(f'<text x="124" y="63" font-family="{F}" font-size="14" font-weight="700" letter-spacing="4" fill="{T}">{title}</text><text x="{tx:.0f}" y="63" font-family="{J}" font-size="13" fill="{P}">{jp}</text><text x="{40+w-24}" y="63" text-anchor="end" font-family="{F}" font-size="11" letter-spacing="2" fill="{M}" opacity=".8">{right}</text>')
    c.append(sparkle(40+w-26,36+h-24,1.1,G,3)+sparkle(62,36+h-22,.8,P,4,1))
    return c, f'<clipPath id="cc"><rect x="40" y="36" width="{w}" height="{h}" rx="16"/></clipPath>'
fm=lambda v: format(v,',') if isinstance(v,int) else str(v)

# ---------- LIVE DATA ----------
CFG=json.load(open(os.path.join(ROOT,'config','profile.json'),encoding='utf-8'))
U=CFG['username'];TOK=os.environ.get('GH_TOKEN','')
STAMP=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
def api(path,body=None):
    h={'Accept':'application/vnd.github+json','User-Agent':'profile-gen'}
    if TOK: h['Authorization']='Bearer '+TOK
    rq=urllib.request.Request('https://api.github.com'+path,data=json.dumps(body).encode() if body else None,headers=h)
    return json.load(urllib.request.urlopen(rq,timeout=30))
def fetch():
    user=api('/users/'+U); repos=[]; pg=1
    while True:
        r=api('/users/%s/repos?per_page=100&type=owner&page=%d'%(U,pg)); repos+=r; pg+=1
        if len(r)<100: break
    own=[r for r in repos if not r['fork']]; langs={}
    for r in own:
        for k,v in api('/repos/%s/languages'%r['full_name']).items(): langs[k]=langs.get(k,0)+v
    q='query($u:String!){user(login:$u){contributionsCollection{totalCommitContributions totalIssueContributions totalPullRequestContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}'
    cc=api('/graphql',{'query':q,'variables':{'u':U}})['data']['user']['contributionsCollection']
    days=sorted([d for w in cc['contributionCalendar']['weeks'] for d in w['contributionDays']],key=lambda d:d['date'])
    raw=[0]*7
    for d in days: raw[d['weekday']]+=d['contributionCount']
    cur=0
    for d in reversed(days):
        if d['contributionCount']>0: cur+=1
        elif d is days[-1]: continue
        else: break
    best=run=0
    for d in days:
        run=run+1 if d['contributionCount']>0 else 0; best=max(best,run)
    return dict(contributions=cc['contributionCalendar']['totalContributions'],commits=cc['totalCommitContributions'],prs=cc['totalPullRequestContributions'],issues=cc['totalIssueContributions'],repos=user['public_repos'],stars=sum(r['stargazers_count'] for r in own),followers=user['followers'],wk=[raw[i] for i in (1,2,3,4,5,6,0)],cur=cur,longest=best,langs=langs,nrepos=len(own))
SAMPLE=dict(contributions=412,commits=318,prs=21,issues=9,repos=18,stars=34,followers=12,wk=[40,62,58,71,66,48,67],cur=6,longest=19,langs={'C':52000,'Python':41000,'Verilog':23000,'Shell':9000,'C++':8000,'Tcl':3000,'Makefile':1500},nrepos=14)
try: D=fetch()
except Exception as e:
    if os.environ.get('ALLOW_SAMPLE'): print('USING SAMPLE DATA:',e); D=SAMPLE
    else: raise
LV=1+D['contributions']//25; nb=round((D['contributions']%25)/25*10); EXPBAR='▮'*nb+'▯'*(10-nb)


# ================= BANNER =================
W,H,HZ=1200,340,226
d=COM+f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#060e19"/><stop offset="1" stop-color="#0d2a37"/></linearGradient><linearGradient id="tg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{T}"/><stop offset=".6" stop-color="#e6fffb"/><stop offset="1" stop-color="{P}"/></linearGradient><linearGradient id="ul" x1="0" x2="1"><stop offset="0" stop-color="{T}"/><stop offset="1" stop-color="{P}" stop-opacity="0"/></linearGradient><radialGradient id="vig" cx="50%" cy="50%" r="75%"><stop offset=".55" stop-color="#050a12" stop-opacity="0"/><stop offset="1" stop-color="#050a12" stop-opacity=".75"/></radialGradient><clipPath id="cf"><rect x="0" y="{HZ}" width="1200" height="{H-HZ}"/></clipPath><clipPath id="ch"><rect x="660" y="88" width="500" height="84"/></clipPath>'
s=['<rect width="1200" height="340" fill="url(#bg)"/>']
s.append(f'<g filter="url(#au)"><ellipse cx="930" cy="110" rx="270" ry="90" fill="{T}" opacity=".30"><animate attributeName="cx" values="930;860;930" dur="14s" repeatCount="indefinite"/></ellipse><ellipse cx="520" cy="40" rx="320" ry="60" fill="{V}" opacity=".22"><animate attributeName="cx" values="520;640;520" dur="18s" repeatCount="indefinite"/></ellipse><ellipse cx="160" cy="270" rx="240" ry="80" fill="{P}" opacity=".18"/></g>')
s.append(f'<text x="300" y="282" font-family="{J}" font-size="250" font-weight="900" fill="{T}" opacity=".035">電脳</text>')
for _ in range(46):
    x=random.uniform(10,1190);y=random.uniform(8,214);r=random.uniform(.6,1.8);c=random.choice((T,P,'#ffffff',G));dd=random.uniform(2,6)
    s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{c}"><animate attributeName="opacity" values=".15;.95;.15" dur="{dd:.1f}s" begin="-{random.uniform(0,dd):.1f}s" repeatCount="indefinite"/></circle>')
g=['<g clip-path="url(#cf)">']
for i in range(-12,13): g.append(f'<line x1="700" y1="{HZ}" x2="{700+i*110}" y2="{H}" stroke="{T}" stroke-opacity=".16"/>')
for k in range(6):
    a=f'dur="4.8s" begin="{-k*0.8}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;1" keySplines=".6 0 1 .7"'
    g.append(f'<line x1="0" x2="1200" y1="{HZ}" y2="{HZ}" stroke="{T}" stroke-width="1.2"><animate attributeName="y1" values="{HZ};{H}" {a}/><animate attributeName="y2" values="{HZ};{H}" {a}/><animate attributeName="opacity" values="0;.5;.2" keyTimes="0;.25;1" dur="4.8s" begin="{-k*0.8}s" repeatCount="indefinite"/></line>')
g.append(f'</g><line x1="0" y1="{HZ}" x2="1200" y2="{HZ}" stroke="{T}" stroke-width="1.4" filter="url(#glow)" opacity=".7"/>'); s+=g
for k,(rx,ry,dash,col) in enumerate(((170,34,'4 10',T),(120,24,'14 8',P),(70,14,'2 6',M))):
    s.append(f'<ellipse cx="905" cy="290" rx="{rx}" ry="{ry}" fill="none" stroke="{col}" stroke-opacity=".6" stroke-dasharray="{dash}" filter="url(#glow)"><animate attributeName="stroke-dashoffset" values="0;{(-1)**k*84}" dur="{8+k*3}s" repeatCount="indefinite"/></ellipse>')
Pd=120;A=28;cy=128;h=['<g clip-path="url(#ch)"><g><animateTransform attributeName="transform" type="translate" from="660 0" to="540 0" dur="6s" repeatCount="indefinite"/>']
for x in range(0,641,10):
    th=2*math.pi*x/Pd; z=abs(math.cos(th))
    h.append(f'<line x1="{x}" y1="{cy+A*math.sin(th):.1f}" x2="{x}" y2="{cy-A*math.sin(th):.1f}" stroke="{M}" stroke-opacity="{.12+.25*(1-z):.2f}" stroke-width="1.2"/>')
for off,col in ((0,T),(math.pi,P)):
    for x in range(0,640,4):
        t0=2*math.pi*x/Pd+off;t1=2*math.pi*(x+4)/Pd+off;z=(math.cos(t0)+1)/2
        h.append(f'<line x1="{x}" y1="{cy+A*math.sin(t0):.1f}" x2="{x+4}" y2="{cy+A*math.sin(t1):.1f}" stroke="{col}" stroke-width="{1.8+2.4*z:.1f}" stroke-opacity="{.3+.7*z:.2f}" stroke-linecap="round"/>')
    for x in range(0,641,20):
        t0=2*math.pi*x/Pd+off;z=(math.cos(t0)+1)/2
        h.append(f'<circle cx="{x}" cy="{cy+A*math.sin(t0):.1f}" r="{1.8+2.6*z:.1f}" fill="{col}" opacity="{.4+.6*z:.2f}"/>')
h.append('</g></g>'); s+=h
for (x,y,h_,w,dd,pal,dur,bg_) in ((0,0,2.2,2,2,'teal',4.2,-1),(2.8,.2,1.2,1.5,1.5,'pink',3.4,-2),(-1,2.8,1.5,1.4,1.4,'violet',5,-.5)):
    bx,by=pj(x+w/2,y+dd/2,0,905,270,24)
    s.append(f'<ellipse cx="{bx:.0f}" cy="{by+3:.0f}" rx="{w*24}" ry="10" fill="url(#shd)"/>')
    s.append(bob(cube(x,y,0,w,dd,h_,905,270,24,pal),dur,bg_,7))
for i in range(12,0,-1): s.append(f'<text x="{70+i*.9:.1f}" y="{158+i*.9:.1f}" font-family="{F}" font-size="66" font-weight="800" letter-spacing="2" fill="{mix("#0a3a40","#137d76",1-i/12)}">priyankparan</text>')
s.append(f'<text x="70" y="158" font-family="{F}" font-size="66" font-weight="800" letter-spacing="2" fill="{T}" opacity=".45" filter="url(#glow)">priyankparan</text>')
s.append(f'<text x="70" y="158" font-family="{F}" font-size="66" font-weight="800" letter-spacing="2" fill="url(#tg)" stroke="#e6fffb" stroke-opacity=".35" stroke-width=".8">priyankparan</text>')
s.append(f'<text x="72" y="96" font-family="{F}" font-size="13" letter-spacing="5" fill="{P}">// ECE · SILICON · SECURITY</text><rect x="72" y="176" width="480" height="2" rx="1" fill="url(#ul)"/>'+sparkle(566,177,1.2,G,2.5))
s.append(f'<text x="72" y="206" font-family="{J}" font-size="20" letter-spacing="6" fill="{M}">電子 · 回路 · シリコン</text>')
s.append(butterfly(520,52,1.1,40,-16,13,0)+butterfly(1090,214,.9,-46,-12,10,-3))
for k in range(12):
    x0=random.uniform(0,1100);dd=random.uniform(11,18);sc=random.uniform(.7,1.3)
    s.append(f'<g><animateTransform attributeName="transform" type="translate" values="{x0:.0f} -12;{x0+90:.0f} 352" dur="{dd:.1f}s" begin="-{random.uniform(0,dd):.1f}s" repeatCount="indefinite"/><path transform="scale({sc:.2f})" d="M0 0 C3 -5 8 -3 7 3 C6 8 1 8 0 0Z" fill="{P}" opacity=".65"><animateTransform attributeName="transform" type="rotate" values="0;360" dur="6s" repeatCount="indefinite" additive="sum"/></path></g>')
s.append('<rect width="1200" height="340" fill="url(#vig)"/>')
for (px,py,dx,dy) in ((20,20,1,1),(1180,20,-1,1),(20,320,1,-1),(1180,320,-1,-1)): s.append(f'<path d="M{px} {py+dy*26} V{py} H{px+dx*26}" fill="none" stroke="{T}" stroke-opacity=".6" stroke-width="1.5"/>')
s.append(f'<circle cx="1036" cy="36" r="4" fill="{T}"><animate attributeName="opacity" values="1;.2;1" dur="1.6s" repeatCount="indefinite"/></circle><text x="1160" y="40" text-anchor="end" font-family="{F}" font-size="12" letter-spacing="3" fill="{T}">SYS // ONLINE</text><text x="1160" y="60" text-anchor="end" font-family="{F}" font-size="11" letter-spacing="2" fill="{M}" opacity=".85">{fm(D["contributions"])} CONTRIBUTIONS / 365D</text><text x="1160" y="76" text-anchor="end" font-family="{F}" font-size="10" letter-spacing="2" fill="{M}" opacity=".5">SYNC {STAMP}</text><text x="44" y="306" font-family="{J}" font-size="12" letter-spacing="3" fill="{P}" opacity=".85">EP.01 // 電子の世界</text>')
save('banner.svg',W,H,''.join(s),d)

# ================= DIVIDER =================
d=COM+f'<linearGradient id="lg" x1="0" x2="1"><stop offset="0" stop-color="{T}" stop-opacity="0"/><stop offset=".5" stop-color="{T}"/><stop offset="1" stop-color="{P}" stop-opacity="0"/></linearGradient>'
wv='M0 22 '+' '.join('L%d %.1f'%(x,22+7*math.sin(x/18)) for x in range(6,1201,6))
s=[f'<path d="{wv}" fill="none" stroke="url(#lg)" stroke-width="1.6" stroke-dasharray="3 9"><animate attributeName="stroke-dashoffset" values="0;-24" dur="1.6s" repeatCount="indefinite"/></path><rect x="40" y="21" width="1120" height="2" fill="url(#lg)" opacity=".5"/>',
 '<g filter="url(#glow)">'+bob(cube(0,0,0,1,1,1,600,16,12,'teal'),3,0,2)+'</g>',
 sparkle(540,22,1,G,2.4)+sparkle(660,22,1,P,3,1)+sparkle(480,22,.7,T,3.4,.5)+sparkle(720,22,.7,T,2.8,1.2)]
save('waveform-divider.svg',1200,44,''.join(s),d)

# ================= CHARACTER SHEET =================
c,cp=card(820,290,'CHARACTER SHEET','キャラクター','ID: '+U)
rows=(('NAME',U),('CLASS',CFG['class']),('AFFILIATION','Arch Linux (btw)'),('ELEMENT','Silicon · Signal · Life'),('WEAPONS','KiCad · SV · C · Octave'),('STATUS',CFG['status']))
for i,(k,v) in enumerate(rows):
    y=122+i*28
    c.append(f'<text x="70" y="{y}" font-family="{F}" font-size="11" letter-spacing="2" fill="{T}" opacity=".75">{k}</text><text x="196" y="{y}" font-family="{F}" font-size="15" fill="#e6fffb">{v}</text><line x1="70" x2="500" y1="{y+9}" y2="{y+9}" stroke="{T}" stroke-opacity=".10"/>')
c.append(f'<rect x="{196+len(CFG["status"])*9+4}" y="{122+5*28-13}" width="8" height="16" fill="{P}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
c.append(f'<line x1="520" x2="520" y1="96" y2="296" stroke="{T}" stroke-opacity=".2"/><text x="550" y="108" font-family="{F}" font-size="12" letter-spacing="3" fill="{P}">ABILITY</text><text x="{550+7*10+14}" y="108" font-family="{J}" font-size="12" fill="{M}">能力値</text>')
dfs=f'<linearGradient id="bar" gradientUnits="userSpaceOnUse" x1="630" x2="800" y1="0" y2="0"><stop offset="0" stop-color="{T}"/><stop offset=".55" stop-color="{V}"/><stop offset="1" stop-color="{P}"/></linearGradient>'
for j,(k,p) in enumerate(tuple(CFG['abilities'].items())):
    y=134+j*27
    dfs+=f'<clipPath id="cb{j}"><rect x="630" y="{y-7}" width="0" height="14"><animate attributeName="width" from="0" to="{170*p//100}" dur="1.1s" begin="{.3+.15*j:.2f}s" fill="freeze"/></rect></clipPath>'
    c.append(f'<text x="550" y="{y+4}" font-family="{F}" font-size="12" letter-spacing="1" fill="#cfeee9">{k}</text><line x1="630" x2="800" y1="{y}" y2="{y}" stroke="#13384a" stroke-width="9" stroke-dasharray="12 3"/><line x1="630" x2="800" y1="{y}" y2="{y}" stroke="url(#bar)" stroke-width="9" stroke-dasharray="12 3" clip-path="url(#cb{j})"/><text x="840" y="{y+4}" text-anchor="end" font-family="{F}" font-size="12" fill="{M}">{p}</text>')
c.append(f'<line x1="70" x2="500" y1="290" y2="290" stroke="{T}" stroke-opacity=".15"/><text x="70" y="313" font-family="{F}" font-size="12" font-weight="700" letter-spacing="2" fill="{G}">LV.{LV}</text><text x="140" y="313" font-family="{F}" font-size="11" letter-spacing="2" fill="{P}">EXP</text><line x1="184" x2="344" y1="309" y2="309" stroke="#13384a" stroke-width="7" stroke-dasharray="10 3"/><line x1="184" x2="{184+160*nb/10:.0f}" y1="309" y2="309" stroke="{P}" stroke-width="7" stroke-dasharray="10 3"/>')
c.append(butterfly(480,300,.7,22,-8,9,0))
save('character-sheet.svg',900,380,bob(''.join(c),5,0,4),COM+cp+dfs)

# ================= PROFILE CARD =================
tiles=[('CONTRIBUTIONS',D['contributions'],'teal'),('COMMITS',D['commits'],'blue'),('PULL REQUESTS',D['prs'],'violet'),('ISSUES',D['issues'],'pink'),('REPOSITORIES',D['repos'],'mint'),('STARS EARNED',D['stars'],'pink'),('FOLLOWERS',D['followers'],'blue'),('STREAK NOW / BEST',f"{D['cur']}d / {D['longest']}d",'teal')]
c,cp=card(820,214,'TELEMETRY','統計','LAST 365 DAYS // SYNC '+STAMP)
for i,(k,v,pal) in enumerate(tiles):
    x0=48+(i%4)*206;y0=98+(i//4)*72;col=PAL[pal][1]
    c.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".5s" begin="{i*.12:.2f}s" fill="freeze"/><rect x="{x0}" y="{y0}" width="188" height="60" rx="11" fill="#0c2230" fill-opacity=".85" stroke="{col}" stroke-opacity=".35"/><rect x="{x0+12}" y="{y0}" width="40" height="2.5" rx="1.2" fill="{col}"/><text x="{x0+14}" y="{y0+22}" font-family="{F}" font-size="10" letter-spacing="2" fill="{PAL[pal][0]}" opacity=".85">{k}</text><text x="{x0+14}" y="{y0+48}" font-family="{F}" font-size="24" font-weight="700" fill="#e6fffb">{fm(v)}</text>{cube(0,0,0,1,1,1,x0+160,y0+32,9,pal)}</g>')
save('profile-card.svg',900,300,''.join(c),COM+cp)

# ================= COMMIT DAYS =================
wk=D['wk'];mx=max(max(wk),1);base=274;hm=128;dx,dy=18,-12;names=['MON','TUE','WED','THU','FRI','SAT','SUN']
c,cp=card(820,290,'COMMIT RHYTHM','曜日別','BY WEEKDAY // 365D')
dfs=''
for nm,(t,l,r) in (('teal',PAL['teal']),('pink',PAL['pink'])):
    dfs+=f'<linearGradient id="f-{nm}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mix(l,"#ffffff",.25)}"/><stop offset="1" stop-color="{mix(l,r,.55)}"/></linearGradient><linearGradient id="r-{nm}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{mix(r,l,.3)}"/><stop offset="1" stop-color="{mix(r,"#000000",.4)}"/></linearGradient>'
for f_ in (.25,.5,.75,1):
    yy=base-f_*hm; c.append(f'<line x1="86" x2="846" y1="{yy:.0f}" y2="{yy:.0f}" stroke="#ffffff" stroke-opacity=".07" stroke-dasharray="3 6"/><text x="76" y="{yy+4:.0f}" text-anchor="end" font-family="{F}" font-size="9" fill="{M}" opacity=".55">{round(f_*mx)}</text>')
c.append(f'<polygon points="70,{base} 840,{base} 858,{base+dy} 88,{base+dy}" fill="#0b1f2b" stroke="{T}" stroke-opacity=".35"/>')
pk=wk.index(max(wk)); px=120+pk*105+30
c.append(f'<ellipse cx="{px+9}" cy="{base-4}" rx="70" ry="12" fill="{P}" opacity=".22" filter="url(#glow)"/>')
for i,v in enumerate(wk):
    x=120+i*105;w=60;h=max(6,v/mx*hm);nm='pink' if i==pk else 'teal';t,l,r=PAL[nm]
    bar=f'<polygon points="{x+w},0 {x+w+dx},0 {x+w+dx},{dy-h} {x+w},{-h}" fill="url(#r-{nm})"/><polygon points="{x},{-h} {x+dx},{dy-h} {x+w+dx},{dy-h} {x+w},{-h}" fill="{t}"/><rect x="{x}" y="{-h:.1f}" width="{w}" height="{h:.1f}" fill="url(#f-{nm})" stroke="rgba(255,255,255,.28)"/><rect x="{x+5}" y="{-h+4:.1f}" width="5" height="{max(h-8,2):.1f}" rx="2.5" fill="#fff" opacity=".22"/>'
    c.append(f'<g transform="translate(0,{base})"><g><animateTransform attributeName="transform" type="scale" values="1 0;1 1" keyTimes="0;1" dur=".9s" begin="{.1+i*.1:.2f}s" fill="freeze" calcMode="spline" keySplines=".2 .8 .2 1"/>{bar}</g></g>')
    lx=x+w/2+dx/2;ly=base-h+dy-12
    c.append(f'<rect x="{lx-19:.0f}" y="{ly-12:.0f}" width="38" height="18" rx="9" fill="#0c2230" stroke="{l}" stroke-opacity=".6"/><text x="{lx:.0f}" y="{ly+1:.0f}" text-anchor="middle" font-family="{F}" font-size="12" font-weight="700" fill="{t}">{v}</text><text x="{x+w/2:.0f}" y="{base+22}" text-anchor="middle" font-family="{F}" font-size="11" letter-spacing="2" fill="{M}" opacity=".85">{names[i]}</text>')
save('commit-days.svg',900,380,''.join(c),COM+cp+dfs)

# ================= LANGUAGES =================
L=sorted(D['langs'].items(),key=lambda kv:-kv[1]) or [('n/a',1)];tot=sum(v for _,v in L);top=L[:6];oth=tot-sum(v for _,v in top)
if oth>0: top.append(('Other',oth))
LC=[PAL[k] for k in ('teal','pink','violet','blue','gold','mint')]+[('#cbd5e1','#64748b','#334155')]
col_of=lambda i,n_: LC[-1] if n_=='Other' else LC[i%6]
c,cp=card(820,290,'LANGUAGE MATRIX','言語','TOP LANGUAGES // BY BYTES')
bx,by,bw,bh=70,186,400,60;seg=[];x=bx
c.append(f'<ellipse cx="{bx+bw//2+10}" cy="{by+bh+16}" rx="230" ry="14" fill="url(#shd)"/>')
for i,(n_,v) in enumerate(top):
    w=bw*v/tot;t,l,r=col_of(i,n_)
    seg.append(f'<rect x="{x:.1f}" y="{by}" width="{w:.1f}" height="{bh}" fill="{l}"/><polygon points="{x:.1f},{by} {x+w:.1f},{by} {x+w+18:.1f},{by-12} {x+18:.1f},{by-12}" fill="{t}"/><line x1="{x+w:.1f}" x2="{x+w:.1f}" y1="{by}" y2="{by+bh}" stroke="#07101c" stroke-opacity=".6"/>');x+=w
seg.append(f'<polygon points="{bx+bw},{by} {bx+bw+18},{by-12} {bx+bw+18},{by+bh-12} {bx+bw},{by+bh}" fill="{col_of(len(top)-1,top[-1][0])[2]}"/><rect x="{bx}" y="{by}" width="{bw}" height="{bh//2}" fill="url(#sheen)"/>')
dfs=f'<linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><clipPath id="lr"><rect x="60" y="150" width="0" height="140"><animate attributeName="width" from="0" to="480" dur="1.2s" fill="freeze"/></rect></clipPath>'
c.append('<g clip-path="url(#lr)">'+''.join(seg)+'</g>')
c.append(f'<text x="{bx}" y="{by+bh+48}" font-family="{F}" font-size="11" letter-spacing="2" fill="{M}" opacity=".8">{fm(tot)} BYTES · {D["nrepos"]} REPOS (NON-FORK)</text>')
for i,(n_,v) in enumerate(top):
    y=114+i*28;col=col_of(i,n_);p=100*v/tot
    c.append(f'<circle cx="540" cy="{y-4}" r="6" fill="{col[1]}"/><text x="556" y="{y}" font-family="{F}" font-size="13" fill="#e6fffb">{n_}</text><rect x="660" y="{y-8}" width="110" height="8" rx="4" fill="#13384a"/><rect x="660" y="{y-8}" width="{max(3,1.1*p):.1f}" height="8" rx="4" fill="{col[1]}"/><text x="838" y="{y}" text-anchor="end" font-family="{F}" font-size="12" fill="{M}">{p:.1f}%</text>')
save('languages-card.svg',900,380,''.join(c),COM+cp+dfs)

# ================= STACK BOARD (isometric) =================
cx,cy,u=410,84,30;Q=lambda a,b,c_=0: pj(a,b,c_,cx,cy,u);tk=.5
d=COM+'<linearGradient id="pt" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#17485d"/><stop offset="1" stop-color="#0b2230"/></linearGradient>'
s=['<ellipse cx="450" cy="322" rx="340" ry="30" fill="url(#shd)"/>',
 poly([Q(0,5,0),Q(9,5,0),Q(9,5,-tk),Q(0,5,-tk)],'#0a1c28',f'stroke="{T}" stroke-opacity=".35"'),poly([Q(9,0,0),Q(9,5,0),Q(9,5,-tk),Q(9,0,-tk)],'#06141d',f'stroke="{T}" stroke-opacity=".35"'),
 poly([Q(0,0),Q(9,0),Q(9,5),Q(0,5)],'url(#pt)','stroke="url(#bord)" stroke-width="1.4"')]
for i in range(1,9): s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-opacity=".10"/>'%(*Q(i,0),*Q(i,5),T))
for i in range(1,5): s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-opacity=".10"/>'%(*Q(0,i),*Q(9,i),T))
tr=[[(0,1.35),(1,1.35)],[(2.3,1.35),(4,1.35)],[(5.3,1.35),(7,1.35)],[(8.3,1.35),(9,1.35)],[(1.65,2),(1.65,3.4)],[(4.65,2),(4.65,3.4)],[(7.65,2),(7.65,3.4)],[(0,4.05),(1,4.05)],[(2.3,4.05),(4,4.05)],[(5.3,4.05),(7,4.05)],[(8.3,4.05),(9,4.05)]]
for k,p in enumerate(tr):
    pp=' '.join('%.1f,%.1f'%Q(*q) for q in p)
    s.append(f'<polyline points="{pp}" fill="none" stroke="{T}" stroke-opacity=".25" stroke-width="2"/><polyline points="{pp}" fill="none" stroke="{P if k%2 else T}" stroke-width="2" stroke-dasharray="6 30" filter="url(#glow)"><animate attributeName="stroke-dashoffset" values="0;-36" dur="1.8s" begin="{-k*.25:.2f}s" repeatCount="indefinite"/></polyline>')
cubes=[(1,.7,1.3,1.3,2.2,'violet','SystemVerilog'),(4,.7,1.3,1.3,1.6,'pink','ESP32'),(7,.7,1.3,1.3,1.2,'blue','KiCad'),(1,3.4,1.3,1.3,.8,'teal','C / Python'),(4,3.4,1.3,1.3,1.0,'mint','Arch Linux'),(7,3.4,1.3,1.3,.7,'violet','Octave / DSP')]
for i in sorted(range(6),key=lambda i:cubes[i][0]+cubes[i][1]+(cubes[i][2]+cubes[i][3])/2):
    x,y,w,dd,h,pal,nm=cubes[i];tx,ty=pj(x+w/2,y+dd/2,h,cx,cy,u);cl=PAL[pal]
    bg_=f'<circle cx="{tx:.1f}" cy="{ty-26:.1f}" r="11" fill="#0b1b27" stroke="{cl[1]}" stroke-width="1.5"/><text x="{tx:.1f}" y="{ty-22:.1f}" text-anchor="middle" font-family="{F}" font-size="12" font-weight="700" fill="{cl[0]}">{i+1}</text>'
    s.append(bob(cube(x,y,0,w,dd,h,cx,cy,u,pal)+bg_,3.2+i*.4,-i*.6,5))
s.append(f'<text x="30" y="34" font-family="{F}" font-size="12" letter-spacing="4" fill="{P}">TECH BOARD // 武装</text>'+sparkle(240,30,1,G,3)+butterfly(110,110,.9,30,-10,12,0))
for i,(x,y,w,dd,h,pal,nm) in enumerate(cubes):
    px=16+i*146;cl=PAL[pal][1]
    s.append(f'<rect x="{px}" y="338" width="138" height="30" rx="15" fill="#0d2230" stroke="{cl}" stroke-opacity=".7"/><circle cx="{px+17}" cy="353" r="9" fill="{cl}"/><text x="{px+17}" y="357" text-anchor="middle" font-family="{F}" font-size="11" font-weight="700" fill="#07101c">{i+1}</text><text x="{px+32}" y="357" font-family="{F}" font-size="12" fill="#e6fffb">{nm}</text>')
save('stack-board.svg',900,380,''.join(s),d)
print('ok',STAMP)
