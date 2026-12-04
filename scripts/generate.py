import datetime
import json
import os
import urllib.request
from xml.dom import minidom

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT_DIR = os.environ.get("OUT") or os.path.join(ROOT, "assets")
os.makedirs(OUT_DIR, exist_ok=True)

CFG = json.load(open(os.path.join(ROOT, "config", "profile.json"), encoding="utf-8"))
U = CFG["username"]
TOK = os.environ.get("GH_TOKEN", "")
STAMP = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def api(path, body=None):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "profile-gen"}
    if TOK:
        h["Authorization"] = "Bearer " + TOK
    rq = urllib.request.Request(
        "https://api.github.com" + path,
        data=json.dumps(body).encode() if body else None,
        headers=h,
    )
    return json.load(urllib.request.urlopen(rq, timeout=30))


def fetch():
    user = api("/users/" + U)
    repos = []
    pg = 1
    while True:
        r = api("/users/%s/repos?per_page=100&type=owner&page=%d" % (U, pg))
        repos += r
        pg += 1
        if len(r) < 100:
            break
    own = [r for r in repos if not r["fork"]]
    langs = {}
    for r in own:
        for k, v in api("/repos/%s/languages" % r["full_name"]).items():
            langs[k] = langs.get(k, 0) + v

    q = (
        "query($u:String!){user(login:$u){contributionsCollection{"
        "totalCommitContributions totalIssueContributions totalPullRequestContributions "
        "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"
    )
    cc = api("/graphql", {"query": q, "variables": {"u": U}})["data"]["user"]["contributionsCollection"]
    days = sorted(
        [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]],
        key=lambda d: d["date"],
    )
    raw = [0] * 7
    peak_c = 0
    for d in days:
        c = d["contributionCount"]
        raw[d["weekday"]] += c
        if c > peak_c:
            peak_c = c
    cur = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            cur += 1
        elif d is days[-1]:
            continue
        else:
            break
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        best = max(best, run)
    return dict(
        contributions=cc["contributionCalendar"]["totalContributions"],
        commits=cc["totalCommitContributions"],
        prs=cc["totalPullRequestContributions"],
        issues=cc["totalIssueContributions"],
        repos=user["public_repos"],
        stars=sum(r["stargazers_count"] for r in own),
        followers=user["followers"],
        wk=[raw[i] for i in (1, 2, 3, 4, 5, 6, 0)],
        cur=cur,
        longest=best,
        peak=peak_c,
        langs=langs,
        nrepos=len(own),
    )


SAMPLE = dict(
    contributions=412,
    commits=318,
    prs=21,
    issues=9,
    repos=18,
    stars=34,
    followers=12,
    wk=[40, 62, 58, 71, 66, 48, 67],
    cur=6,
    longest=19,
    peak=38,
    langs={"C": 52000, "Python": 41000, "Verilog": 23000, "Shell": 9000},
    nrepos=14,
)

try:
    D = fetch()
except Exception as e:
    if os.environ.get("ALLOW_SAMPLE"):
        print("USING SAMPLE DATA:", e)
        D = SAMPLE
    else:
        raise

# ================= TERMINAL LAYOUT =================
FONT = "'Fira Code','JetBrains Mono','SF Mono',Consolas,'DejaVu Sans Mono',monospace"
G_, PK, BL, TX, DM, GD, VL = "#5eead4", "#f9a8d4", "#7aa2f7", "#c9d1d9", "#8b949e", "#fde68a", "#a78bfa"
CW = 8.4
X0 = 28
W = 940

fm = lambda v: format(v, ",") if isinstance(v, int) else str(v)
esc = lambda t: str(t).replace("&", "&amp;").replace("<", "&lt;")

out = []
clips = []
row = [0]
t = [0.4]
Y = lambda r=None: 76 + (row[0] if r is None else r) * 20


def tx(x, y, s, fill=TX, extra=""):
    return f'<text x="{x:.1f}" y="{y}" font-family="{FONT}" font-size="13.5" fill="{fill}" {extra}>{esc(s)}</text>'


def show(inner, delay=0.06):
    out.append(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t[0]:.2f}s" fill="freeze"/>{inner}</g>')
    t[0] += delay


def prompt(cmd=None):
    y = Y()
    p = (
        f'<text x="{X0}" y="{y}" font-family="{FONT}" font-size="13.5">'
        f'<tspan fill="{G_}" font-weight="700">{esc(U)}@arch</tspan>'
        f'<tspan fill="{TX}">:</tspan>'
        f'<tspan fill="{BL}">~</tspan>'
        f'<tspan fill="{PK}">$</tspan></text>'
    )
    cx = X0 + (len(U) + 5) * CW + 8
    if cmd is None:
        p += (
            f'<rect x="{cx:.1f}" y="{y-12}" width="8" height="15" fill="{G_}">'
            f'<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>'
        )
        show(p, 0.25)
    else:
        cid = f"c{row[0]}"
        n = len(cmd)
        d = max(0.25, n * 0.035)
        clips.append(
            f'<clipPath id="{cid}"><rect x="{cx:.1f}" y="{y-14}" width="0" height="20">'
            f'<animate attributeName="width" from="0" to="{n*CW+10:.0f}" dur="{d:.2f}s" begin="{t[0]+0.08:.2f}s" fill="freeze"/></rect></clipPath>'
        )
        p += f'<g clip-path="url(#{cid})">' + tx(cx, y, cmd, TX) + "</g>"
        show(p, d + 0.18)
    row[0] += 1


def line(inner, delay=0.05):
    show(inner, delay)
    row[0] += 1


def blank():
    row[0] += 1


def ruan_mei_portrait(px, py):
    """Stylized celadon/plum-blossom Ruan Mei bust portrait inside neofetch."""
    return f"""<g transform="translate({px},{py})">
  <rect x="0" y="0" width="184" height="236" rx="10" fill="#09131f" stroke="#5eead4" stroke-opacity="0.32"/>
  <!-- Soft aura -->
  <circle cx="92" cy="108" r="68" fill="#5eead4" opacity="0.08"/>
  <circle cx="92" cy="108" r="52" fill="#f9a8d4" opacity="0.06"/>
  <!-- Back hair (deep teal-black) -->
  <path d="M48 86 C42 130, 44 180, 56 226 L128 226 C140 180, 142 130, 136 86 C132 48, 114 34, 92 34 C70 34, 52 48, 48 86 Z" fill="#122636" stroke="#2dd4bf" stroke-opacity="0.35" stroke-width="1.2"/>
  <!-- Hair strands & side locks -->
  <path d="M56 76 C50 116, 52 162, 60 198 C66 164, 66 122, 68 86 Z" fill="#183448"/>
  <path d="M128 76 C134 116, 132 162, 124 198 C118 164, 118 122, 116 86 Z" fill="#183448"/>
  <!-- Neck & Collar (Chinese-inspired celadon/cream qipao collar) -->
  <rect x="83" y="136" width="18" height="22" rx="6" fill="#f5e6dc"/>
  <path d="M44 226 C48 178, 66 158, 92 158 C118 158, 136 178, 140 226 Z" fill="#134e4a" stroke="#5eead4" stroke-opacity="0.6" stroke-width="1.2"/>
  <path d="M74 158 L92 178 L110 158" fill="none" stroke="#fde68a" stroke-width="1.6"/>
  <path d="M62 184 Q92 198 122 184" fill="none" stroke="#5eead4" stroke-opacity="0.45" stroke-width="1.2"/>
  <!-- Gold brooch -->
  <circle cx="92" cy="180" r="4" fill="#fde68a"/>
  <!-- Face -->
  <path d="M66 78 C66 56, 118 56, 118 78 C118 106, 108 138, 92 142 C76 138, 66 106, 66 78 Z" fill="#faece4"/>
  <!-- Bangs -->
  <path d="M62 82 C66 52, 84 44, 96 46 C112 48, 124 62, 122 86 C114 70, 104 64, 96 76 C90 64, 78 66, 62 82 Z" fill="#152c3d"/>
  <!-- Eyes (celadon teal) -->
  <ellipse cx="80" cy="100" rx="5.2" ry="4.2" fill="#0f766e"/>
  <ellipse cx="104" cy="100" rx="5.2" ry="4.2" fill="#0f766e"/>
  <circle cx="81.5" cy="98.8" r="1.6" fill="#ecfeff"/>
  <circle cx="105.5" cy="98.8" r="1.6" fill="#ecfeff"/>
  <path d="M73 95 Q80 91 86 95 M98 95 Q104 91 111 95" fill="none" stroke="#152c3d" stroke-width="1.5" stroke-linecap="round"/>
  <!-- Soft blush & gentle expression -->
  <ellipse cx="74" cy="110" rx="4.5" ry="2" fill="#f9a8d4" opacity="0.45"/>
  <ellipse cx="110" cy="110" rx="4.5" ry="2" fill="#f9a8d4" opacity="0.45"/>
  <path d="M87 124 Q92 127 97 124" fill="none" stroke="#c08497" stroke-width="1.4" stroke-linecap="round"/>
  <!-- Plum Blossom Hairpin -->
  <g transform="translate(120, 64)">
    <line x1="-14" y1="8" x2="12" y2="-10" stroke="#fde68a" stroke-width="1.8" stroke-linecap="round"/>
    <circle cx="0" cy="-5.5" r="3.4" fill="#f9a8d4"/>
    <circle cx="5.2" cy="-1.7" r="3.4" fill="#fbcfe8"/>
    <circle cx="3.2" cy="4.4" r="3.4" fill="#f9a8d4"/>
    <circle cx="-3.2" cy="4.4" r="3.4" fill="#fbcfe8"/>
    <circle cx="-5.2" cy="-1.7" r="3.4" fill="#f9a8d4"/>
    <circle cx="0" cy="0" r="1.9" fill="#fde68a"/>
  </g>
  <!-- Drifting miniature petals -->
  <circle cx="30" cy="42" r="2.2" fill="#f9a8d4" opacity="0.75">
    <animate attributeName="cy" values="38;52;38" dur="4.2s" repeatCount="indefinite"/>
  </circle>
  <circle cx="156" cy="150" r="2" fill="#5eead4" opacity="0.7">
    <animate attributeName="cy" values="146;162;146" dur="3.6s" repeatCount="indefinite"/>
  </circle>
  <text x="92" y="218" text-anchor="middle" fill="#5eead4" font-family="{FONT}" font-size="10.5" font-weight="700" letter-spacing="1.2">RUAN MEI // 阮梅</text>
</g>"""


def bar(label, pct, col, x_start=X0 + 16):
    y = Y()
    bx = x_start + 135
    bw = 210
    fill_w = max(4, round(bw * pct / 100))
    pct_str = f"{pct:.0f}%" if pct >= 10 else f"{pct:.1f}%"
    return (
        tx(x_start, y, label, PK)
        + f'<line x1="{bx}" x2="{bx+bw}" y1="{y-4}" y2="{y-4}" stroke="#21262d" stroke-width="9" stroke-dasharray="8 2"/>'
        + f'<line x1="{bx}" x2="{bx+fill_w}" y1="{y-4}" y2="{y-4}" stroke="{col}" stroke-width="9" stroke-dasharray="8 2"/>'
        + tx(bx + bw + 14, y, pct_str, DM)
    )


# 1. Login banner
line(tx(X0, Y(), f"Last login: {STAMP} on tty1 (Hyprland)", DM), 0.15)

# 2. neofetch with Ruan Mei portrait
prompt("neofetch --theme ruan-mei")
neo_y = Y() - 8
show(ruan_mei_portrait(X0, neo_y), 0.15)

info = [
    ("", f"{U}@arch", 1),
    ("", "-" * (len(U) + 5), 0),
    ("OS", "Arch Linux x86_64 (Hyprland)", 0),
    ("Class", CFG["class"], 0),
    ("Focus", "Analog · RTL · PCB · RF · Linux", 0),
    ("Editor", "neovim (btw)", 0),
    ("Commits", f"{fm(D['contributions'])} contributions (last 365d)", 0),
    ("Repos", f"{D['repos']} public · {D['stars']} stars · {D['followers']} followers", 0),
    ("Streak", f"{D['cur']}d active · {D['longest']}d best · {D['peak']} peak/day", 0),
    ("Status", CFG["status"], 0),
    ("Favorite", "Ruan Mei (Genius Society #81)", 0),
]

ix = X0 + 206
for k, v, hd in info:
    y = Y()
    if hd:
        s = tx(ix, y, v, G_, extra='font-weight="700"')
    elif k:
        s = tx(ix, y, k + ":", PK, extra='font-weight="700"') + tx(ix + len(k + ":") * CW + 10, y, v, TX)
    else:
        s = tx(ix, y, v, DM)
    line(s, 0.05)

# Color swatches row under neofetch info
sy = Y()
swatches = ["#09111e", "#134e4a", "#5eead4", "#f9a8d4", "#a78bfa", "#7aa2f7", "#fde68a", "#f8fafc"]
sw_svg = "".join(
    f'<rect x="{ix + i*24}" y="{sy-10}" width="18" height="12" rx="2" fill="{c}"/>'
    for i, c in enumerate(swatches)
)
line(sw_svg, 0.08)
row[0] += 1  # pad below portrait

# 3. cat about.md
prompt("cat about.md")
line(tx(X0 + 16, Y(), "ECE student building things from the transistor up: analog front-ends,", TX), 0.04)
line(tx(X0 + 16, Y(), "SystemVerilog RTL, KiCad PCBs, and the low-level software that drives them.", TX), 0.04)
line(tx(X0 + 16, Y(), "I like breaking embedded and RF systems to understand how they work.", TX), 0.04)
blank()

# 4. ls focus/ && ls tools/
prompt("ls focus/ && ls tools/")
line(tx(X0 + 16, Y(), "circuits/   rtl/   pcb/   rf-security/   embedded/   linux/", G_), 0.05)
line(tx(X0 + 16, Y(), "KiCad   SystemVerilog   ESP32   GNU-Octave   LaTeX/CircuiTikZ   C   Python   Bash", BL), 0.05)
blank()

# 5. cat skills.txt (2-column compact or clean single list)
prompt("cat skills.txt")
for k, p in CFG["abilities"].items():
    line(bar(k.lower().replace(" / ", "/").replace(" ", "_"), p, G_), 0.05)
blank()

# 6. langs --top 4
prompt("langs --top 4")
L = sorted(D["langs"].items(), key=lambda kv: -kv[1])[:4] or [("n/a", 1)]
tot = sum(D["langs"].values()) or 1
lang_cols = [G_, PK, BL, GD]
for idx, (n_, v) in enumerate(L):
    line(bar(n_.lower(), 100 * v / tot, lang_cols[idx % len(lang_cols)]), 0.05)
blank()

# 7. commits --weekly
prompt("commits --weekly")
wd_names = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
wk_vals = D["wk"]
wk_max = max(wk_vals) or 1
wy = Y() + 4
wk_svg = []
for i, (dn, dv) in enumerate(zip(wd_names, wk_vals)):
    bx = X0 + 16 + i * 74
    col = PK if dv == wk_max and dv > 0 else G_
    bw_len = max(4, round(46 * dv / wk_max)) if dv > 0 else 4
    wk_svg.append(
        tx(bx, wy, dn, DM)
        + f'<rect x="{bx}" y="{wy+6}" width="46" height="6" rx="3" fill="#21262d"/>'
        + f'<rect x="{bx}" y="{wy+6}" width="{bw_len}" height="6" rx="3" fill="{col}"/>'
        + tx(bx, wy + 25, str(dv), col)
    )
show("".join(wk_svg), 0.1)
row[0] += 2
blank()

# 8. Final blinking cursor + footer line
prompt()
H = Y(row[0] - 1) + 42

body = (
    f'<rect width="{W}" height="{H}" rx="12" fill="#0d1117" stroke="#30363d"/>'
    f'<path d="M0 12 a12 12 0 0 1 12 -12 H{W-12} a12 12 0 0 1 12 12 V36 H0Z" fill="#161b22"/>'
    f'<line x1="0" x2="{W}" y1="36" y2="36" stroke="#30363d"/>'
    '<circle cx="22" cy="18" r="6" fill="#ff5f56"/><circle cx="42" cy="18" r="6" fill="#ffbd2e"/><circle cx="62" cy="18" r="6" fill="#27c93f"/>'
    f'<text x="{W/2}" y="23" text-anchor="middle" font-family="{FONT}" font-size="12" fill="{DM}">{esc(U)}@arch: ~  //  neofetch (ruan mei)</text>'
    + "".join(out)
    + f'<text x="{W/2}" y="{H-14}" text-anchor="middle" font-family="{FONT}" font-size="11" fill="#6e7681">auto-updated every 6 hours via GitHub Actions · {STAMP}</text>'
)

xml_str = (
    f'<?xml version="1.0" encoding="UTF-8"?>\n'
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
    f'role="img" aria-label="Single terminal profile for {esc(U)} featuring Ruan Mei in neofetch">{""}'
    f'<defs>{"".join(clips)}</defs>{body}</svg>'
)

minidom.parseString(xml_str.encode("utf-8"))
with open(os.path.join(OUT_DIR, "terminal.svg"), "w", encoding="utf-8") as f:
    f.write(xml_str)
print("ok", STAMP)
