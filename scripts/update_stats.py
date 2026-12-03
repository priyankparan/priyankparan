#!/usr/bin/env python3
"""Fetch GitHub GraphQL stats for priyankparan and regenerate anime SVG cards."""

from collections import defaultdict
from datetime import datetime
import html
import json
import os
import urllib.request

USERNAME = os.environ.get("GH_USER", "priyankparan")
TOKEN = os.environ.get("STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        name
        stargazerCount
        isPrivate
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            weekday
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_stats():
    if not TOKEN:
        raise RuntimeError("Missing STATS_TOKEN or GITHUB_TOKEN environment variable.")
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "priyankparan-profile-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def compute_metrics(user):
    repos = user["repositories"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    pub_repos = sum(1 for r in repos if not r["isPrivate"])
    priv_repos = sum(1 for r in repos if r["isPrivate"])

    langs = defaultdict(int)
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    total_bytes = sum(langs.values()) or 1
    top_langs = sorted(langs.items(), key=lambda x: -x[1])

    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]

    by_wd = [0] * 7
    cur_streak = 0
    max_streak = 0
    peak_date, peak_count = "", 0
    for d in days:
        c = d["contributionCount"]
        by_wd[d["weekday"]] += c
        if c > 0:
            cur_streak += 1
            max_streak = max(max_streak, cur_streak)
            if c > peak_count:
                peak_date, peak_count = d["date"], c
        else:
            cur_streak = 0

    peak_label = "N/A"
    if peak_date:
        dt = datetime.strptime(peak_date, "%Y-%m-%d")
        peak_label = dt.strftime("%b %-d")

    return {
        "total_contribs": cal["totalContributions"],
        "pub_commits": cc["totalCommitContributions"],
        "priv_commits": cc["restrictedContributionsCount"],
        "total_repos": len(repos),
        "pub_repos": pub_repos,
        "priv_repos": priv_repos,
        "stars": stars,
        "cur_streak": cur_streak,
        "max_streak": max_streak,
        "peak_count": peak_count,
        "peak_label": peak_label,
        "by_wd": by_wd,
        "top_langs": top_langs,
        "total_bytes": total_bytes,
    }


def render_profile_card(m):
    safe_user = html.escape(USERNAME)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 220" width="100%">
  <defs>
    <linearGradient id="cardBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#09111e"/>
      <stop offset="55%" stop-color="#0f2336"/>
      <stop offset="100%" stop-color="#173547"/>
    </linearGradient>
    <linearGradient id="jadeBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#5eead4"/>
      <stop offset="50%" stop-color="#a78bfa"/>
      <stop offset="100%" stop-color="#f9a8d4"/>
    </linearGradient>
    <filter id="softGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <g id="petal">
      <circle cx="0" cy="-5" r="3" fill="#f9a8d4" opacity="0.9"/>
      <circle cx="4.8" cy="-1.5" r="3" fill="#fbcfe8" opacity="0.9"/>
      <circle cx="3" cy="4" r="3" fill="#f9a8d4" opacity="0.9"/>
      <circle cx="-3" cy="4" r="3" fill="#fbcfe8" opacity="0.9"/>
      <circle cx="-4.8" cy="-1.5" r="3" fill="#f9a8d4" opacity="0.9"/>
      <circle cx="0" cy="0" r="1.6" fill="#fde68a"/>
    </g>
  </defs>

  <rect width="820" height="220" rx="14" fill="url(#cardBg)" stroke="#5eead4" stroke-opacity="0.28" stroke-width="1.2"/>
  <path d="M14 34 V14 H34 M786 14 H806 V34 M14 186 V206 H34 M786 206 H806 V186" fill="none" stroke="#5eead4" stroke-opacity="0.55" stroke-width="1.6"/>

  <text x="32" y="42" fill="#5eead4" font-family="'Fira Code', monospace" font-size="11" letter-spacing="1.6">PROFILE DOSSIER // 実験記録</text>
  <text x="32" y="68" fill="#f8fafc" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="24" font-weight="700">Eli <tspan fill="#f9a8d4" font-size="16" font-weight="500">@{safe_user}</tspan></text>
  <rect x="32" y="82" width="756" height="1.5" fill="url(#jadeBar)" opacity="0.6"/>

  <!-- Class / Rank Seal + Rotating Blossom -->
  <g transform="translate(616, 26)">
    <rect width="108" height="36" rx="8" fill="#0b1726" stroke="#fde68a" stroke-opacity="0.45"/>
    <text x="54" y="15" text-anchor="middle" fill="#94a3b8" font-family="'Fira Code', monospace" font-size="9" letter-spacing="1.2">CLASSIFICATION</text>
    <text x="54" y="29" text-anchor="middle" fill="#fde68a" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="12" font-weight="700">特級 // S-RANK</text>
  </g>

  <g transform="translate(760, 44)">
    <circle r="21" fill="none" stroke="#5eead4" stroke-opacity="0.38" stroke-width="1.2" stroke-dasharray="5 4">
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="22s" repeatCount="indefinite"/>
    </circle>
    <circle r="13" fill="none" stroke="#f9a8d4" stroke-opacity="0.48" stroke-width="1" stroke-dasharray="3 3">
      <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="14s" repeatCount="indefinite"/>
    </circle>
    <use href="#petal" transform="scale(0.95)"/>
  </g>

  <g transform="translate(32, 104)">
    <rect width="174" height="90" rx="10" fill="#0b1726" stroke="#5eead4" stroke-opacity="0.32"/>
    <text x="16" y="25" fill="#94a3b8" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="11" font-weight="600">CONTRIBUTIONS <tspan fill="#5eead4" font-size="10">貢献</tspan></text>
    <text x="16" y="58" fill="#5eead4" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="28" font-weight="700" filter="url(#softGlow)">{m['total_contribs']}</text>
    <text x="16" y="76" fill="#64748b" font-family="'Fira Code', monospace" font-size="10">{m['pub_commits']} public · {m['priv_commits']} private</text>
  </g>

  <g transform="translate(226, 104)">
    <rect width="174" height="90" rx="10" fill="#0b1726" stroke="#f9a8d4" stroke-opacity="0.32"/>
    <text x="16" y="25" fill="#94a3b8" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="11" font-weight="600">REPOSITORIES <tspan fill="#f9a8d4" font-size="10">保管庫</tspan></text>
    <text x="16" y="58" fill="#f9a8d4" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="28" font-weight="700" filter="url(#softGlow)">{m['total_repos']}</text>
    <text x="16" y="76" fill="#64748b" font-family="'Fira Code', monospace" font-size="10">{m['pub_repos']} public · {m['priv_repos']} private</text>
  </g>

  <g transform="translate(420, 104)">
    <rect width="174" height="90" rx="10" fill="#0b1726" stroke="#a78bfa" stroke-opacity="0.32"/>
    <text x="16" y="25" fill="#94a3b8" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="11" font-weight="600">ACTIVE STREAK <tspan fill="#a78bfa" font-size="10">連続</tspan></text>
    <text x="16" y="58" fill="#a78bfa" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="28" font-weight="700" filter="url(#softGlow)">{m['cur_streak']} Days</text>
    <text x="16" y="76" fill="#64748b" font-family="'Fira Code', monospace" font-size="10">Best: {m['max_streak']} days</text>
  </g>

  <g transform="translate(614, 104)">
    <rect width="174" height="90" rx="10" fill="#0b1726" stroke="#fde68a" stroke-opacity="0.32"/>
    <text x="16" y="25" fill="#94a3b8" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="11" font-weight="600">PEAK OUTPUT <tspan fill="#fde68a" font-size="10">最高</tspan></text>
    <text x="16" y="58" fill="#fde68a" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="28" font-weight="700" filter="url(#softGlow)">{m['peak_count']}</text>
    <text x="16" y="76" fill="#64748b" font-family="'Fira Code', monospace" font-size="10">{m['stars']} star · {m['peak_label']} peak</text>
  </g>
</svg>
"""


def render_commit_days(m):
    order = [
        (1, "MON", "月"),
        (2, "TUE", "火"),
        (3, "WED", "水"),
        (4, "THU", "木"),
        (5, "FRI", "金"),
        (6, "SAT", "土"),
        (0, "SUN", "日"),
    ]
    counts = [m["by_wd"][idx] for idx, _, _ in order]
    max_val = max(counts) or 1
    peak_idx = counts.index(max(counts))
    peak_name = order[peak_idx][1].title()

    bars = []
    for i, (wd_idx, label, kanji) in enumerate(order):
        val = m["by_wd"][wd_idx]
        x = 88 + i * 100
        h = max(4, round(98 * val / max_val)) if val > 0 else 4
        y = 192 - h
        is_peak = (i == peak_idx and val > 0)
        fill = 'url(#barPeak)" filter="url(#glow2)' if is_peak else 'url(#barNormal)'
        val_color = "#fde68a" if is_peak else "#5eead4"
        lbl_color = "#f9a8d4" if is_peak else "#cbd5e1"
        crest = (
            f'    <use href="#peakPetal" x="23" y="{y - 24}">\n'
            f'      <animate attributeName="opacity" values="0.65;1;0.65" dur="2.6s" repeatCount="indefinite"/>\n'
            f'    </use>\n'
            if is_peak
            else ""
        )
        bars.append(
            f'  <g transform="translate({x}, 0)">\n'
            f'{crest}'
            f'    <rect x="0" y="{y}" width="46" height="{h}" rx="4" fill="{fill}">\n'
            f'      <animate attributeName="height" from="0" to="{h}" dur="0.9s" fill="freeze"/>\n'
            f'      <animate attributeName="y" from="192" to="{y}" dur="0.9s" fill="freeze"/>\n'
            f'    </rect>\n'
            f'    <text x="23" y="{y - 7}" text-anchor="middle" fill="{val_color}" font-family="\'Fira Code\', monospace" font-size="11" font-weight="700">{val}</text>\n'
            f'    <text x="23" y="212" text-anchor="middle" fill="{lbl_color}" font-family="\'Segoe UI\', Ubuntu, sans-serif" font-size="12" font-weight="600">{label}</text>\n'
            f'    <text x="23" y="229" text-anchor="middle" fill="#64748b" font-family="\'Segoe UI\', Ubuntu, sans-serif" font-size="10">{kanji}</text>\n'
            f'  </g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 250" width="100%">
  <defs>
    <linearGradient id="bg2" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#09111e"/>
      <stop offset="100%" stop-color="#142e40"/>
    </linearGradient>
    <linearGradient id="barNormal" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#134e4a"/>
      <stop offset="100%" stop-color="#5eead4"/>
    </linearGradient>
    <linearGradient id="barPeak" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#9d174d"/>
      <stop offset="55%" stop-color="#f9a8d4"/>
      <stop offset="100%" stop-color="#fde68a"/>
    </linearGradient>
    <filter id="glow2" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <g id="peakPetal">
      <circle cx="0" cy="-4.5" r="2.6" fill="#f9a8d4"/>
      <circle cx="4.3" cy="-1.4" r="2.6" fill="#fbcfe8"/>
      <circle cx="2.7" cy="3.6" r="2.6" fill="#f9a8d4"/>
      <circle cx="-2.7" cy="3.6" r="2.6" fill="#fbcfe8"/>
      <circle cx="-4.3" cy="-1.4" r="2.6" fill="#f9a8d4"/>
      <circle cx="0" cy="0" r="1.5" fill="#fde68a"/>
    </g>
  </defs>

  <rect width="820" height="250" rx="14" fill="url(#bg2)" stroke="#f9a8d4" stroke-opacity="0.28" stroke-width="1.2"/>
  <path d="M14 34 V14 H34 M786 14 H806 V34 M14 216 V236 H34 M786 236 H806 V216" fill="none" stroke="#f9a8d4" stroke-opacity="0.45" stroke-width="1.5"/>

  <text x="32" y="38" fill="#f9a8d4" font-family="'Fira Code', monospace" font-size="11" letter-spacing="1.5">WEEKLY COMMIT RHYTHM // 週次リズム</text>
  <text x="32" y="62" fill="#f8fafc" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="20" font-weight="700">Commit Days &amp; Activity Cadence</text>
  <text x="788" y="42" text-anchor="end" fill="#5eead4" font-family="'Fira Code', monospace" font-size="12">Most Active: {peak_name} ({counts[peak_idx]})</text>

  <g stroke="#5eead4" stroke-opacity="0.09" stroke-width="1">
    <line x1="52" y1="94" x2="778" y2="94"/>
    <line x1="52" y1="126" x2="778" y2="126"/>
    <line x1="52" y1="158" x2="778" y2="158"/>
    <line x1="52" y1="192" x2="778" y2="192"/>
  </g>

{chr(10).join(bars)}
</svg>
"""


def render_languages_card(m):
    top = m["top_langs"]
    total = m["total_bytes"]
    palette = ["#5eead4", "#f9a8d4", "#a78bfa", "#fde68a"]

    buckets = []
    for name, size in top[:3]:
        buckets.append((name, size * 100.0 / total))
    rest = sum(size for _, size in top[3:])
    if rest > 0:
        rest_names = " · ".join(n for n, _ in top[3:6])
        buckets.append((rest_names, rest * 100.0 / total))

    overview = []
    x_pos = 0
    for i, (_, pct) in enumerate(buckets):
        w = max(4, round(756 * pct / 100.0))
        if x_pos + w > 756:
            w = 756 - x_pos
        overview.append(f'    <rect x="{x_pos}" y="0" width="{w}" height="10" rx="2" fill="{palette[i]}"/>')
        x_pos += w + 2

    items = []
    coords = [(32, 112), (32, 156), (448, 112), (448, 156)]
    for i, (name, pct) in enumerate(buckets):
        cx, cy = coords[i]
        color = palette[i]
        bar_w = max(6, round(340 * pct / 100.0))
        safe_name = html.escape(name)
        items.append(
            f'  <g transform="translate({cx}, {cy})">\n'
            f'    <circle cx="8" cy="8" r="5" fill="{color}"/>\n'
            f'    <text x="22" y="12" fill="#f8fafc" font-family="\'Segoe UI\', Ubuntu, sans-serif" font-size="13" font-weight="600">{safe_name}</text>\n'
            f'    <text x="340" y="12" text-anchor="end" fill="{color}" font-family="\'Fira Code\', monospace" font-size="12">{pct:.1f}%</text>\n'
            f'    <rect x="0" y="20" width="340" height="5" rx="2.5" fill="#0b1726"/>\n'
            f'    <rect x="0" y="20" width="{bar_w}" height="5" rx="2.5" fill="{color}">\n'
            f'      <animate attributeName="width" from="0" to="{bar_w}" dur="1.0s" fill="freeze"/>\n'
            f'    </rect>\n'
            f'  </g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 210" width="100%">
  <defs>
    <linearGradient id="bg3" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#09111e"/>
      <stop offset="100%" stop-color="#142e40"/>
    </linearGradient>
  </defs>

  <rect width="820" height="210" rx="14" fill="url(#bg3)" stroke="#a78bfa" stroke-opacity="0.28" stroke-width="1.2"/>
  <path d="M14 34 V14 H34 M786 14 H806 V34 M14 176 V196 H34 M786 196 H806 V176" fill="none" stroke="#a78bfa" stroke-opacity="0.45" stroke-width="1.5"/>

  <text x="32" y="38" fill="#a78bfa" font-family="'Fira Code', monospace" font-size="11" letter-spacing="1.5">LANGUAGE MATRIX // 技術構成</text>
  <text x="32" y="62" fill="#f8fafc" font-family="'Segoe UI', Ubuntu, sans-serif" font-size="20" font-weight="700">Primary Code &amp; Hardware Stack</text>

  <g transform="translate(32, 78)">
    <rect width="756" height="10" rx="5" fill="#0b1726"/>
{chr(10).join(overview)}
  </g>

{chr(10).join(items)}
</svg>
"""


def main():
    user = fetch_stats()
    m = compute_metrics(user)
    os.makedirs(ASSETS, exist_ok=True)
    with open(os.path.join(ASSETS, "profile-card.svg"), "w", encoding="utf-8") as f:
        f.write(render_profile_card(m))
    with open(os.path.join(ASSETS, "commit-days.svg"), "w", encoding="utf-8") as f:
        f.write(render_commit_days(m))
    with open(os.path.join(ASSETS, "languages-card.svg"), "w", encoding="utf-8") as f:
        f.write(render_languages_card(m))
    print("Regenerated profile SVG cards.")


if __name__ == "__main__":
    main()
