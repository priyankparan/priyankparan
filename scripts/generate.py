import os, json, datetime, urllib.request
from xml.dom import minidom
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



# ================= TERMINAL =================
FONT="'Fira Code','JetBrains Mono','SF Mono',Consolas,'DejaVu Sans Mono',monospace"
G_,PK,BL,TX,DM,GD='#5eead4','#f9a8d4','#7aa2f7','#c9d1d9','#8b949e','#fde68a'
CW=8.4; X0=28; W=900; fm=lambda v: format(v,',') if isinstance(v,int) else str(v)
esc=lambda t: str(t).replace('&','&amp;').replace('<','&lt;')
out=[]; clips=[]; row=[0]; t=[0.5]
Y=lambda r=None: 84+(row[0] if r is None else r)*20
def tx(x,y,s,fill=TX,extra=''): return f'<text x="{x:.1f}" y="{y}" font-family="{FONT}" font-size="14" fill="{fill}" {extra}>{esc(s)}</text>'
def show(inner,delay):
    out.append(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t[0]:.2f}s" fill="freeze"/>{inner}</g>'); t[0]+=delay
def prompt(cmd=None):
    y=Y(); p=f'<text x="{X0}" y="{y}" font-family="{FONT}" font-size="14"><tspan fill="{G_}" font-weight="700">priyankparan@arch</tspan><tspan fill="{TX}">:</tspan><tspan fill="{BL}">~</tspan><tspan fill="{PK}">$</tspan></text>'
    cx=X0+177
    if cmd is None:
        p+=f'<rect x="{cx}" y="{y-12}" width="8" height="16" fill="{G_}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>'; show(p,.3)
    else:
        cid=f'c{row[0]}'; n=len(cmd); d=n*.045
        clips.append(f'<clipPath id="{cid}"><rect x="{cx}" y="{y-14}" width="0" height="20"><animate attributeName="width" from="0" to="{n*CW+8:.0f}" dur="{d:.2f}s" begin="{t[0]+.1:.2f}s" fill="freeze"/></rect></clipPath>')
        p+=f'<g clip-path="url(#{cid})">'+tx(cx,y,cmd,TX)+'</g>'; show(p,d+.3)
    row[0]+=1
def line(inner,delay=.08):
    show(inner,delay); row[0]+=1
def blank(): row[0]+=1
def bar(label,pct,col):
    y=Y(); bx=X0+120; bw=170
    return (tx(X0+16,y,label,PK)+f'<line x1="{bx}" x2="{bx+bw}" y1="{y-4}" y2="{y-4}" stroke="#21262d" stroke-width="10" stroke-dasharray="7 2"/><line x1="{bx}" x2="{bx+bw*pct/100:.0f}" y1="{y-4}" y2="{y-4}" stroke="{col}" stroke-width="10" stroke-dasharray="7 2"/>'+tx(bx+bw+14,y,f'{pct:.0f}%' if pct>=10 else f'{pct:.1f}%',DM))

line(tx(X0,Y(),f'Last login: {STAMP} on ttyS0',DM),.2)
prompt('neofetch')
logo=['      /\\','     /  \\','    /    \\','   /      \\','  /   ,,   \\',' /   |  |   \\','/_-\'\'    \'\'-_\\']
cfg=CFG
info=[('',f'{U}@arch',1),('','-'*(len(U)+5),0),('OS','Arch Linux (btw)',0),('Class',cfg['class'],0),('Focus','Analog · RTL · PCB · RF',0),('Stack','C · Python · Bash · SystemVerilog',0),('Editor','neovim',0),
 ('Commits',f"{fm(D['contributions'])} contributions / 365d",0),('Repos',f"{D['repos']} repos · {D['stars']} stars · {D['followers']} followers",0),('Streak',f"{D['cur']}d now · {D['longest']}d best",0),('Status',cfg['status'],0)]
for i,(k,v,hd) in enumerate(info):
    y=Y(); s=''
    if i<len(logo): s+=tx(X0,y,logo[i],G_,extra='xml:space="preserve"')
    ix=X0+190
    if hd: s+=tx(ix,y,v,G_,extra='font-weight="700"')
    elif k: s+=tx(ix,y,k+':',PK,extra='font-weight="700"')+tx(ix+len(k+':')*CW+8,y,v,TX)
    else: s+=tx(ix,y,v,DM)
    line(s,.07)
blank()
prompt('cat skills.txt')
for k,p in cfg['abilities'].items(): line(bar(k.lower().replace(' / ','/').replace(' ','_'),p,G_),.08)
blank()
prompt('langs --top 4')
L=sorted(D['langs'].items(),key=lambda kv:-kv[1])[:4] or [('n/a',1)]; tot=sum(D['langs'].values()) or 1
for n_,v in L: line(bar(n_.lower(),100*v/tot,BL),.08)
blank()
prompt()
H=Y(row[0]-1)+34
body=(f'<rect width="{W}" height="{H}" rx="12" fill="#0d1117" stroke="#30363d"/><path d="M0 12 a12 12 0 0 1 12 -12 H{W-12} a12 12 0 0 1 12 12 V36 H0Z" fill="#161b22"/><line x1="0" x2="{W}" y1="36" y2="36" stroke="#30363d"/>'
 '<circle cx="22" cy="18" r="6" fill="#ff5f56"/><circle cx="42" cy="18" r="6" fill="#ffbd2e"/><circle cx="62" cy="18" r="6" fill="#27c93f"/>'
 f'<text x="{W/2}" y="23" text-anchor="middle" font-family="{FONT}" font-size="12" fill="{DM}">{U}@arch: ~</text>'+''.join(out))
x=f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Terminal showing neofetch, skills and top languages for {U}"><defs>{"".join(clips)}</defs>{body}</svg>'
minidom.parseString(x.encode()); open(os.path.join(O,'terminal.svg'),'w',encoding='utf-8').write(x); print('ok',STAMP)
