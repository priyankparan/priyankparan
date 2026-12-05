import os, json, datetime, urllib.request
from xml.dom import minidom
from PIL import Image
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
O=os.environ.get('OUT') or os.path.join(ROOT,'assets')
os.makedirs(O,exist_ok=True)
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




# ================= RETRO PROFILE =================
FONT="'Fira Code','JetBrains Mono','SF Mono',Consolas,'DejaVu Sans Mono',monospace"
G_,PK,TX,DM,BG='#5eead4','#f9a8d4','#d7e3e6','#6b8189','#090e11'
esc=lambda t: str(t).replace('&','&amp;').replace('<','&lt;')
fm=lambda v: format(v,',') if isinstance(v,int) else str(v)
W,H=900,476
def txt(x,y,s,fill=TX,size=13,extra=''): return f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{fill}" {extra}>{esc(s)}</text>'

def portrait(x0,y0,cols=84,rows=56,pitch=5):
    p=os.path.join(ROOT,CFG.get('portrait','assets/portrait.png'))
    if not os.path.exists(p): return txt(x0+150,y0+150,'NO SIGNAL',DM,16)
    im=Image.open(p).convert('RGB')
    if CFG.get('portrait_crop'): im=im.crop(tuple(CFG['portrait_crop']))
    w,h=im.size; ar=cols/rows
    if w/h>ar: nw=int(h*ar); im=im.crop(((w-nw)//2,0,(w-nw)//2+nw,h))
    else: nh=int(w/ar); im=im.crop((0,(h-nh)//2,w,(h-nh)//2+nh))
    data=im.resize((cols,rows),Image.BOX).tobytes(); px=[(data[i],data[i+1],data[i+2]) for i in range(0,len(data),3)]
    lum=[(.2126*r+.7152*g+.0722*b)/255 for r,g,b in px]
    sl=sorted(lum); lo=sl[int(len(sl)*.08)]; hi=max(sl[int(len(sl)*.97)],lo+.05)
    out=[]
    for i,(r,g,b) in enumerate(px):
        L=max(0,min(1,(lum[i]-lo)/(hi-lo)))**1.3
        if L<.12: continue
        k=min(1.8,255/(max(r,g,b) or 1))
        col='#%02x%02x%02x'%tuple(min(255,int(v*k)) for v in (r,g,b))
        out.append(f'<circle cx="{x0+(i%cols)*pitch+pitch/2:.1f}" cy="{y0+(i//cols)*pitch+pitch/2:.1f}" r="{pitch*(.11+.29*L**.8):.2f}" fill="{col}" fill-opacity="{.5+.5*L:.2f}"/>')
    return ''.join(out)

s=[f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/><rect x=".5" y=".5" width="{W-1}" height="{H-2}" rx="10" fill="none" stroke="#1d2a2f"/>']
for (px,py,dx,dy) in ((14,14,1,1),(W-14,14,-1,1),(14,H-14,1,-1),(W-14,H-14,-1,-1)): s.append(f'<path d="M{px} {py+dy*14} V{py} H{px+dx*14}" fill="none" stroke="{G_}" stroke-opacity=".55"/>')
# portrait panel
s.append('<rect x="24" y="24" width="444" height="304" rx="14" fill="#0d1519" stroke="#1d2a2f"/>')
s.append(f'<g>{portrait(36,36)}</g>')
s.append(txt(36,356,'> portrait.png // dot-matrix',DM,11))
s.append(txt(36,380,'FAVORITE',PK,12,'font-weight="700"')+txt(112,380,'Ruan Mei',TX,12))
nb=round((D['contributions']%25)/25*10)
s.append(txt(36,404,f'LV.{LV}',G_,12,'font-weight="700"')+''.join(f'<rect x="{92+i*11}" y="394" width="9" height="11" fill="{PK if i<nb else "#17252b"}"/>' for i in range(10)))
# right column
X=496
s.append(txt(X,56,'priyankparan',G_,24,'font-weight="800" letter-spacing="1" filter="url(#glow)"'))
s.append(txt(X,78,'// ECE · SILICON · SECURITY',PK,11,'letter-spacing="3"'))
s.append(f'<line x1="{X}" x2="{W-24}" y1="94" y2="94" stroke="{G_}" stroke-opacity=".35" stroke-dasharray="2 4"/>')
rows=[('OS','Arch Linux x86_64 (Hyprland)'),('CLASS',CFG['class']),('FOCUS','Analog · RTL · PCB · RF · Linux'),('STACK','C · Python · SystemVerilog · Bash'),('EDITOR','neovim (btw)'),('COMMITS',f"{fm(D['contributions'])} / 365d"),('REPOS',f"{D['repos']} · {D['stars']} stars · {D['followers']} followers"),('STREAK',f"{D['cur']}d now · {D['longest']}d best"),('STATUS',CFG['status'])]
for i,(k,v) in enumerate(rows):
    y=120+i*21; s.append(txt(X,y,k,PK,12,'font-weight="700"')+txt(X+84,y,v))
s.append(f'<rect x="{X+84+len(CFG["status"])*7.8+4:.0f}" y="{120+(len(rows)-1)*21-12}" width="8" height="14" fill="{G_}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
s.append(txt(X,322,'ABILITY',G_,12,'font-weight="700" letter-spacing="3"')+f'<line x1="{X+86}" x2="{W-24}" y1="318" y2="318" stroke="{G_}" stroke-opacity=".25" stroke-dasharray="2 4"/>')
s.append('<g shape-rendering="crispEdges">')
for j,(k,p) in enumerate(CFG['abilities'].items()):
    y=344+j*20; n=round(p/5)
    s.append(txt(X,y,k.lower().replace(' / ','/'),TX,12)+''.join(f'<rect x="{X+84+i*9}" y="{y-10}" width="7" height="11" fill="{G_ if i<n else "#17252b"}"/>' for i in range(20))+txt(X+84+20*9+8,y,f'{p}%',DM,12))
s.append('</g>')
s.append(txt(W-24,H-16,f'SYNC {STAMP}',DM,10,'text-anchor="end"'))
s.append(f'<rect width="{W}" height="{H}" rx="10" fill="url(#scan)"/><rect width="{W}" height="{H}" rx="10" fill="url(#vig)"/>')
defs=('<filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
 '<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" opacity=".28"/></pattern>'
 '<radialGradient id="vig" cx="50%" cy="50%" r="75%"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>')
x=f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Retro dot-matrix profile card for {U}"><defs>{defs}</defs>{"".join(s)}</svg>'
minidom.parseString(x.encode()); open(os.path.join(O,'profile.svg'),'w',encoding='utf-8').write(x); print('ok',STAMP)
