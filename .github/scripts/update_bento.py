#!/usr/bin/env python3
"""Generate Reukix Apple/Bento SVG tiles (Reloc flagship hero + compact siblings)."""

import json
import os
import urllib.request
from html import escape

USERNAME = os.environ.get("GITHUB_USER", "Reukix")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "assets", "bento")

DEFAULT_STATS = {
    "repos": 25,
    "stars": 2983,
    "commits": 885,
    "followers": 162,
    "streak": 28,
    "langs": [
        ("Swift", 70.7, "#F05138"),
        ("JS", 11.2, "#F1E05A"),
        ("TS", 9.4, "#3178C6"),
        ("ObjC++", 4.9, "#6866FB"),
        ("Other", 3.8, "#89E051"),
    ],
    "project_stars": {
        "Reukix/Reloc": 2824,
        "RegramDev/Regram-ios": 191,
        "RegramDev/Regram-macos": 28,
        "RegramDev/ReSieve": 3,
        "Reukix/img-up-bot": 99,
        "Reukix/ukix": 33,
    },
    "sparkline": [0.22, 0.35, 0.28, 0.45, 0.38, 0.62, 0.48, 0.55, 0.72, 0.60, 0.80, 0.68, 0.92, 0.76, 0.88, 1.0],
}

THEMES = {
    "dark": {
        "bg": "#11141b",
        "border": "#262c36",
        "ink": "#f0f4f8",
        "sub": "#9aa4b2",
        "muted": "#6e7887",
        "pill_bg": "#1c222d",
        "pill_border": "#2d3543",
        "accent": "#ff7b54",
        "accent2": "#6cb6ff",
        "green": "#3fb950",
        "tg_bg1": "#112233",
        "tg_bg2": "#0f1924",
        "tg_border": "#1f4263",
        "tg_accent": "#38bdf8",
        "reloc_bg1": "#1b161b",
        "reloc_bg2": "#11151f",
        "reloc_border": "#3c2c31",
        "dot_op": "0.08",
    },
    "light": {
        "bg": "#ffffff",
        "border": "#e2e6ec",
        "ink": "#16181d",
        "sub": "#57606a",
        "muted": "#828c99",
        "pill_bg": "#f3f5f8",
        "pill_border": "#e0e5ec",
        "accent": "#d95d39",
        "accent2": "#0969da",
        "green": "#1a7f37",
        "tg_bg1": "#eff8ff",
        "tg_bg2": "#e3f2fd",
        "tg_border": "#bae0fd",
        "tg_accent": "#0284c7",
        "reloc_bg1": "#fff7f4",
        "reloc_bg2": "#ffffff",
        "reloc_border": "#f0d4c8",
        "dot_op": "0.06",
    },
}

LANG_COLORS = {
    "Swift": "#F05138",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "Objective-C++": "#6866FB",
    "Objective-C": "#438EFF",
    "Rust": "#DEA584",
    "Shell": "#89E051",
    "Go": "#00ADD8",
    "Python": "#3572A5",
}

FONT_SANS = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Segoe UI", sans-serif'
FONT_MONO = 'ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace'


def graphql(query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "reukix-bento-profile",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(f"GraphQL error: {payload['errors']}")
    return payload["data"]


def fmt_k(n: int) -> str:
    if n >= 1000:
        return f"{n / 1000:.1f}k"
    return str(n)


def fetch_live_stats(login: str) -> dict:
    q = """
    query($login: String!, $cursor: String) {
      user(login: $login) {
        followers { totalCount }
        contributionsCollection {
          contributionYears
          contributionCalendar {
            weeks { contributionDays { contributionCount } }
          }
        }
        repositories(first: 100, ownerAffiliations: OWNER, after: $cursor) {
          totalCount
          nodes {
            nameWithOwner
            stargazerCount
            isFork
            languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name } }
            }
          }
          pageInfo { hasNextPage endCursor }
        }
      }
    }
    """
    stars = 0
    repos_total = 0
    followers = 0
    years = []
    weeks = []
    lang_bytes = {}
    project_stars = dict(DEFAULT_STATS["project_stars"])
    cursor = None

    while True:
        u = graphql(q, {"login": login, "cursor": cursor})["user"]
        followers = u["followers"]["totalCount"]
        years = u["contributionsCollection"]["contributionYears"]
        weeks = u["contributionsCollection"]["contributionCalendar"]["weeks"]
        r = u["repositories"]
        repos_total = r["totalCount"]
        for node in r["nodes"]:
            stars += node["stargazerCount"]
            if node["nameWithOwner"] in project_stars:
                project_stars[node["nameWithOwner"]] = node["stargazerCount"]
            if not node["isFork"]:
                for edge in node["languages"]["edges"]:
                    name = edge["node"]["name"]
                    lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]
        if not r["pageInfo"]["hasNextPage"]:
            break
        cursor = r["pageInfo"]["endCursor"]

    org_q = """
    query($owner: String!, $name: String!) {
      repository(owner: $owner, name: $name) { stargazerCount }
    }
    """
    for full in ["RegramDev/Regram-ios", "RegramDev/Regram-macos", "RegramDev/ReSieve"]:
        owner, name = full.split("/")
        try:
            d = graphql(org_q, {"owner": owner, "name": name})
            if d.get("repository"):
                project_stars[full] = d["repository"]["stargazerCount"]
        except Exception:
            pass

    commits_q = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          totalCommitContributions
          restrictedContributionsCount
        }
      }
    }
    """
    total_commits = 0
    for y in years:
        c = graphql(
            commits_q,
            {"login": login, "from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"},
        )["user"]["contributionsCollection"]
        total_commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]

    days = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    streak = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx] == 0:
        idx -= 1
    while idx >= 0 and days[idx] > 0:
        streak += 1
        idx -= 1

    last16 = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks[-16:]]
    peak = max(last16) if last16 and max(last16) > 0 else 1
    sparkline = [max(0.14, v / peak) for v in last16] if len(last16) == 16 else DEFAULT_STATS["sparkline"]

    short = {"JavaScript": "JS", "TypeScript": "TS", "Objective-C++": "ObjC++", "Objective-C": "ObjC"}
    total_l = sum(lang_bytes.values()) or 1
    top4 = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:4]
    used_pct = sum(v * 100 / total_l for _, v in top4)
    langs = [(short.get(k, k), round(v * 100 / total_l, 1), LANG_COLORS.get(k, "#8b949e")) for k, v in top4]
    if used_pct < 99.5:
        langs.append(("Other", round(100 - used_pct, 1), "#89E051"))

    return {
        "repos": repos_total,
        "stars": stars,
        "commits": total_commits,
        "followers": followers,
        "streak": streak or DEFAULT_STATS["streak"],
        "langs": langs or DEFAULT_STATS["langs"],
        "project_stars": project_stars,
        "sparkline": sparkline,
    }


def tile_glitch_greeting(t: dict) -> str:
    """DIYgod-inspired animated chromatic glitch wordmark (236 x 34, transparent)."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="236" height="34" viewBox="0 0 236 34" role="img" aria-label="Hi, I'm Reukix">
  <style>
    .txt {{
      font-family: ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 24px;
      font-weight: 700;
      letter-spacing: -0.4px;
    }}
    @keyframes glitch-a {{
      0%, 86%, 100% {{ transform: translate(0, 0); opacity: 0; }}
      88% {{ transform: translate(-2.2px, -0.8px); opacity: 0.75; }}
      90% {{ transform: translate(1.8px, 0.6px); opacity: 0.65; }}
      92% {{ transform: translate(-1px, 0); opacity: 0; }}
      95% {{ transform: translate(2px, -0.5px); opacity: 0.7; }}
      97% {{ transform: translate(0, 0); opacity: 0; }}
    }}
    @keyframes glitch-b {{
      0%, 86%, 100% {{ transform: translate(0, 0); opacity: 0; }}
      88% {{ transform: translate(2.2px, 0.8px); opacity: 0.75; }}
      90% {{ transform: translate(-1.8px, -0.6px); opacity: 0.65; }}
      92% {{ transform: translate(1px, 0); opacity: 0; }}
      95% {{ transform: translate(-2px, 0.5px); opacity: 0.7; }}
      97% {{ transform: translate(0, 0); opacity: 0; }}
    }}
    .ga {{ fill: {t['accent']}; animation: glitch-a 4.2s infinite; }}
    .gb {{ fill: {t['tg_accent']}; animation: glitch-b 4.2s infinite; }}
    .main {{ fill: {t['ink']}; }}
  </style>
  <text x="1" y="25" class="txt ga">Hi, I'm Reukix</text>
  <text x="1" y="25" class="txt gb">Hi, I'm Reukix</text>
  <text x="1" y="25" class="txt main">Hi, I'm Reukix<tspan fill="{t['accent']}">.</tspan></text>
</svg>
"""


def tile_reloc_hero(t: dict, stars: int) -> str:
    """Main wide flagship hero tile (442 x 214, 52% width)."""
    star_lbl = f"★ {fmt_k(stars)}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="214" viewBox="0 0 442 214" role="img" aria-label="Reloc Flagship">
  <defs>
    <clipPath id="c"><rect x="0.5" y="0.5" width="441" height="213" rx="20" /></clipPath>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['reloc_bg1']}" />
      <stop offset="100%" stop-color="{t['reloc_bg2']}" />
    </linearGradient>
    <radialGradient id="radar" cx="80%" cy="38%" r="58%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.28" />
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0" />
    </radialGradient>
    <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="0.9" fill="{t['ink']}" fill-opacity="{t['dot_op']}" />
    </pattern>
    <style>
      @keyframes ring {{ 0%, 100% {{ opacity: 0.45; }} 50% {{ opacity: 0.16; }} }}
      .ping {{ animation: ring 3.2s ease-in-out infinite; }}
    </style>
  </defs>
  <g clip-path="url(#c)">
    <rect width="442" height="214" fill="url(#bg)" />
    <rect width="442" height="214" fill="url(#radar)" />
    <rect x="230" y="0" width="212" height="214" fill="url(#dots)" />

    <!-- Right-side GPS radar & NMEA coordinate HUD -->
    <g transform="translate(348, 86)" fill="none" stroke="{t['accent']}">
      <circle r="86" stroke-opacity="0.09" stroke-width="1" />
      <circle r="60" stroke-opacity="0.16" stroke-width="1" stroke-dasharray="4 4" />
      <circle r="35" stroke-opacity="0.30" stroke-width="1.2" class="ping" />
      <circle r="16" stroke-opacity="0.45" stroke-width="1" />
      <circle r="4.5" fill="{t['accent']}" stroke="none" />
      <line x1="-22" y1="0" x2="22" y2="0" stroke-opacity="0.32" stroke-width="1" />
      <line x1="0" y1="-22" x2="0" y2="22" stroke-opacity="0.32" stroke-width="1" />
      <!-- Subtle coordinate ticks -->
      <line x1="0" y1="-64" x2="0" y2="-56" stroke-opacity="0.45" stroke-width="1.2" />
      <line x1="64" y1="0" x2="56" y2="0" stroke-opacity="0.45" stroke-width="1.2" />
    </g>

    <!-- Subtle NMEA telemetry tag bottom-right -->
    <text x="418" y="188" text-anchor="end" font-family='{FONT_MONO}' font-size="10" fill="{t['muted']}" opacity="0.85">$GPGGA · LOOPBACK</text>

    <!-- Top pills: FLAGSHIP + Star count -->
    <rect x="24" y="22" width="76" height="23" rx="11.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
    <text x="62" y="37" text-anchor="middle" font-family='{FONT_MONO}' font-size="10" font-weight="600" letter-spacing="0.8" fill="{t['sub']}">FLAGSHIP</text>

    <rect x="108" y="22" width="68" height="23" rx="11.5" fill="{t['accent']}" fill-opacity="0.16" stroke="{t['accent']}" stroke-opacity="0.45" stroke-width="1" />
    <text x="142" y="37" text-anchor="middle" font-family='{FONT_MONO}' font-size="11.2" font-weight="700" fill="{t['accent']}">{escape(star_lbl)}</text>

    <!-- Title -->
    <text x="24" y="96" font-family='{FONT_SANS}' font-size="36" font-weight="700" letter-spacing="-1" fill="{t['ink']}">Reloc</text>
    <text x="128" y="92" font-family='{FONT_SANS}' font-size="20" fill="{t['muted']}">↗</text>

    <!-- Description -->
    <text x="24" y="126" font-family='{FONT_SANS}' font-size="13.5" fill="{t['sub']}">iOS Accessory-Level GPS Simulator</text>
    <text x="24" y="148" font-family='{FONT_MONO}' font-size="11.2" fill="{t['muted']}">iAP2 · MFi-v3 · NMEA-0183 · No Jailbreak</text>

    <!-- Tech pills -->
    <rect x="24" y="168" width="52" height="23" rx="6.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
    <text x="50" y="183.5" text-anchor="middle" font-family='{FONT_MONO}' font-size="10.8" fill="{t['sub']}">Swift</text>

    <rect x="83" y="168" width="58" height="23" rx="6.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
    <text x="112" y="183.5" text-anchor="middle" font-family='{FONT_MONO}' font-size="10.8" fill="{t['sub']}">ObjC++</text>
  </g>
  <rect x="0.5" y="0.5" width="441" height="213" rx="20" fill="none" stroke="{t['reloc_border']}" stroke-width="1" />
</svg>
"""


def tile_regram_compact(t: dict, ios_stars: int, mac_stars: int) -> str:
    """Compact vertical Regram tile (191 x 214, 22.5% width)."""
    total = ios_stars + mac_stars
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="191" height="214" viewBox="0 0 191 214" role="img" aria-label="Regram">
  <defs>
    <clipPath id="c"><rect x="0.5" y="0.5" width="190" height="213" rx="20" /></clipPath>
    <radialGradient id="g" cx="85%" cy="10%" r="72%">
      <stop offset="0%" stop-color="{t['accent2']}" stop-opacity="0.20" />
      <stop offset="100%" stop-color="{t['accent2']}" stop-opacity="0" />
    </radialGradient>
  </defs>
  <g clip-path="url(#c)">
    <rect width="191" height="214" fill="{t['bg']}" />
    <rect width="191" height="214" fill="url(#g)" />

    <!-- Dual-device icon -->
    <g transform="translate(20, 22)" fill="none" stroke="{t['accent2']}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
      <rect x="0" y="2" width="22" height="16" rx="3" />
      <line x1="6" y1="22" x2="16" y2="22" />
      <rect x="17" y="8" width="10" height="16" rx="2.5" fill="{t['bg']}" />
    </g>
    <text x="171" y="36" text-anchor="end" font-family='{FONT_MONO}' font-size="11" font-weight="600" fill="{t['accent2']}">★ {total}</text>

    <text x="20" y="96" font-family='{FONT_SANS}' font-size="22" font-weight="700" letter-spacing="-0.5" fill="{t['ink']}">Regram <tspan font-size="15" font-weight="400" fill="{t['muted']}">↗</tspan></text>
    <text x="20" y="122" font-family='{FONT_SANS}' font-size="12.5" fill="{t['sub']}">Native Telegram Client</text>
    <text x="20" y="142" font-family='{FONT_SANS}' font-size="11.5" fill="{t['muted']}">Filters · Translate · UI</text>

    <rect x="20" y="168" width="52" height="22" rx="6" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
    <text x="46" y="183" text-anchor="middle" font-family='{FONT_MONO}' font-size="10.4" fill="{t['sub']}">macOS</text>
    <rect x="78" y="168" width="38" height="22" rx="6" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
    <text x="97" y="183" text-anchor="middle" font-family='{FONT_MONO}' font-size="10.4" fill="{t['sub']}">iOS</text>
  </g>
  <rect x="0.5" y="0.5" width="190" height="213" rx="20" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def tile_more_compact(t: dict, ps: dict) -> str:
    """Compact vertical More Repos tile (191 x 214, 22.5% width)."""
    items = [
        ("img-up-bot", "TG Image Host Bot", ps["Reukix/img-up-bot"]),
        ("ukix", "Proxy Rules & Scripts", ps["Reukix/ukix"]),
        ("ReSieve", "Core ML Text Filter", ps["RegramDev/ReSieve"]),
    ]
    rows = []
    for i, (name, desc, st) in enumerate(items):
        y = 68 + i * 50
        sep = f'<line x1="20" y1="{y - 20}" x2="171" y2="{y - 20}" stroke="{t["border"]}" stroke-width="1" opacity="0.65" />' if i > 0 else ""
        rows.append(
            f"""{sep}
    <text x="20" y="{y}" font-family='{FONT_SANS}' font-size="13.5" font-weight="600" fill="{t['ink']}">{escape(name)}</text>
    <text x="171" y="{y}" text-anchor="end" font-family='{FONT_MONO}' font-size="10.5" fill="{t['muted']}">★ {st}</text>
    <text x="20" y="{y + 17}" font-family='{FONT_SANS}' font-size="11.5" fill="{t['sub']}">{escape(desc)}</text>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="191" height="214" viewBox="0 0 191 214" role="img" aria-label="More Repos">
  <defs>
    <clipPath id="c"><rect x="0.5" y="0.5" width="190" height="213" rx="20" /></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="191" height="214" fill="{t['bg']}" />
    <text x="20" y="34" font-family='{FONT_MONO}' font-size="10.2" font-weight="600" letter-spacing="0.9" fill="{t['muted']}">MORE REPOS</text>
    <text x="171" y="34" text-anchor="end" font-family='{FONT_SANS}' font-size="13" fill="{t['muted']}">↗</text>
    {''.join(rows)}
  </g>
  <rect x="0.5" y="0.5" width="190" height="213" rx="20" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def tile_metrics_row2(t: dict, stats: dict) -> str:
    """GitHub Metrics & Language bar tile (286 x 148, 34% width)."""
    bar_w = 242.0
    x_pos = 0.0
    rects = []
    for _, pct, color in stats["langs"]:
        w = max(4.0, bar_w * pct / 100.0)
        rects.append(f'<rect x="{x_pos:.1f}" y="0" width="{w:.1f}" height="6.5" fill="{color}" />')
        x_pos += w

    legend = []
    lx = 22
    for name, pct, color in stats["langs"][:3]:
        legend.append(f'<circle cx="{lx}" cy="128" r="3" fill="{color}" />')
        legend.append(
            f'<text x="{lx + 7}" y="131.5" font-family=\'{FONT_MONO}\' font-size="10" fill="{t["muted"]}">{escape(name)} {pct:.0f}%</text>'
        )
        lx += 82

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="286" height="148" viewBox="0 0 286 148" role="img" aria-label="GitHub Metrics">
  <defs>
    <clipPath id="c"><rect x="0.5" y="0.5" width="285" height="147" rx="20" /></clipPath>
    <clipPath id="bar"><rect x="0" y="0" width="242" height="6.5" rx="3.25" /></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="286" height="148" fill="{t['bg']}" />
    <text x="22" y="30" font-family='{FONT_MONO}' font-size="10.2" font-weight="600" letter-spacing="1" fill="{t['muted']}">GITHUB METRICS</text>

    <text x="22" y="66" font-family='{FONT_SANS}' font-size="30" font-weight="700" letter-spacing="-0.8" fill="{t['ink']}">{stats['stars']:,}</text>
    <text x="114" y="64" font-family='{FONT_MONO}' font-size="11.2" fill="{t['accent']}">★ stars</text>

    <text x="22" y="91" font-family='{FONT_MONO}' font-size="11.2" fill="{t['sub']}"><tspan font-weight="700" fill="{t['ink']}">{stats['commits']:,}</tspan> commits</text>
    <text x="134" y="91" font-family='{FONT_MONO}' font-size="11.2" fill="{t['sub']}"><tspan font-weight="700" fill="{t['ink']}">{stats['followers']:,}</tspan> followers</text>

    <g transform="translate(22, 107)" clip-path="url(#bar)">
      {''.join(rects)}
    </g>
    {''.join(legend)}
  </g>
  <rect x="0.5" y="0.5" width="285" height="147" rx="20" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def tile_activity_row2(t: dict, stats: dict) -> str:
    """16-Week Activity & Streak tile (342 x 148, 40.6% width)."""
    bars = []
    vals = stats["sparkline"]
    for i, v in enumerate(vals):
        h = max(8.0, 56.0 * v)
        x = 24 + i * 18.8
        y = 128 - h
        op = 0.28 + 0.72 * v
        bars.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="11.5" height="{h:.1f}" rx="4" fill="{t["accent"]}" fill-opacity="{op:.2f}" />')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="342" height="148" viewBox="0 0 342 148" role="img" aria-label="Activity">
  <defs>
    <clipPath id="c"><rect x="0.5" y="0.5" width="341" height="147" rx="20" /></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="342" height="148" fill="{t['bg']}" />
    <text x="24" y="30" font-family='{FONT_MONO}' font-size="10.2" font-weight="600" letter-spacing="1" fill="{t['muted']}">ACTIVITY · 16 WEEKS</text>
    <text x="318" y="30" text-anchor="end" font-family='{FONT_MONO}' font-size="10.5" fill="{t['muted']}">code · music · photos</text>

    <text x="24" y="60" font-family='{FONT_SANS}' font-size="22" font-weight="700" letter-spacing="-0.4" fill="{t['ink']}">{stats['streak']}d <tspan font-size="13" font-weight="500" fill="{t['sub']}">active streak</tspan></text>

    {''.join(bars)}
  </g>
  <rect x="0.5" y="0.5" width="341" height="147" rx="20" fill="none" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def tile_telegram_row2(t: dict) -> str:
    """Compact Telegram Connect tile (188 x 148, 22.4% width)."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="188" height="148" viewBox="0 0 188 148" role="img" aria-label="Telegram">
  <defs>
    <clipPath id="c"><rect x="0.5" y="0.5" width="187" height="147" rx="20" /></clipPath>
    <linearGradient id="tg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['tg_bg1']}" />
      <stop offset="100%" stop-color="{t['tg_bg2']}" />
    </linearGradient>
  </defs>
  <g clip-path="url(#c)">
    <rect width="188" height="148" fill="url(#tg)" />
    <g transform="translate(20, 18)">
      <circle cx="19" cy="19" r="18" fill="{t['tg_accent']}" fill-opacity="0.15" />
      <path d="M11.5 19.6l13.8-5.5c.6-.2 1.2.2 1.1.9l-2.3 11.1c-.1.7-.9 1-1.5.6l-4.1-3-2.1 1.9c-.3.3-.7.2-.8-.2l-.5-3.9 7.9-7-9.6 5.8-1.9-.7c-.7-.2-.7-1.2 0-1.5z" fill="{t['tg_accent']}" />
    </g>
    <text x="168" y="34" text-anchor="end" font-family='{FONT_SANS}' font-size="16" fill="{t['tg_accent']}">↗</text>

    <text x="20" y="96" font-family='{FONT_SANS}' font-size="20" font-weight="700" letter-spacing="-0.4" fill="{t['ink']}">Telegram</text>
    <text x="20" y="118" font-family='{FONT_MONO}' font-size="11.5" fill="{t['sub']}">t.me/Reukix</text>
  </g>
  <rect x="0.5" y="0.5" width="187" height="147" rx="20" fill="none" stroke="{t['tg_border']}" stroke-width="1" />
</svg>
"""


def main() -> None:
    stats = fetch_live_stats(USERNAME) if TOKEN else DEFAULT_STATS
    os.makedirs(OUT_DIR, exist_ok=True)
    ps = stats["project_stars"]

    for mode, theme in THEMES.items():
        tiles = {
            f"glitch-{mode}.svg": tile_glitch_greeting(theme),
            f"reloc-{mode}.svg": tile_reloc_hero(theme, ps["Reukix/Reloc"]),
            f"regram-{mode}.svg": tile_regram_compact(theme, ps["RegramDev/Regram-ios"], ps["RegramDev/Regram-macos"]),
            f"more-{mode}.svg": tile_more_compact(theme, ps),
            f"stats-{mode}.svg": tile_metrics_row2(theme, stats),
            f"activity-{mode}.svg": tile_activity_row2(theme, stats),
            f"telegram-{mode}.svg": tile_telegram_row2(theme),
        }
        for name, svg in tiles.items():
            with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as f:
                f.write(svg)

    # Remove superseded tiles
    for old in ["hero-dark.svg", "hero-light.svg", "masthead-dark.svg", "masthead-light.svg"]:
        p = os.path.join(OUT_DIR, old)
        if os.path.exists(p):
            os.remove(p)

    print(f"Generated 14 Bento SVG tiles ({'live' if TOKEN else 'default'} stats)")


if __name__ == "__main__":
    main()
