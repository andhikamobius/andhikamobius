"""Builds the profile README and every SVG panel from profile.json + the user's public GitHub repos.

Run locally:  python scripts/generate.py
In Actions:   GITHUB_TOKEN is used automatically (higher API rate limit).
Only the standard library is used.
"""
import http.client
import json
import os
import shutil
import time
import textwrap
import urllib.request
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
DEEP, MID, CYAN, SKY, INK = "#0a1fb8", "#1460ff", "#2fe6ff", "#5ad0ff", "#05051a"
W = 1200

STYLE = """    <style>
      .t { font-family: 'Arial Black', 'Segoe UI Black', 'Helvetica Neue', Impact, sans-serif; font-weight: 900; font-style: italic; }
      .s { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-weight: 800; letter-spacing: 3px; }
      .n { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-weight: 600; }
      .b { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-weight: 400; }
    </style>"""


def esc(text):
    return escape(str(text))


def attr(text):
    return escape(str(text), {'"': "&quot;"})


def write(rel, content):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# ------------------------------------------------------------------ shared drawing helpers
def frame(w, h, label, body, stripe_x=None):
    sx = stripe_x if stripe_x is not None else w - 300
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{attr(label)}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{DEEP}"/>
      <stop offset="1" stop-color="{INK}"/>
    </linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{MID}"/>
      <stop offset="1" stop-color="{CYAN}"/>
    </linearGradient>
    <clipPath id="frame"><rect width="{w}" height="{h}" rx="18"/></clipPath>
{STYLE}
  </defs>
  <g clip-path="url(#frame)">
  <rect width="{w}" height="{h}" fill="url(#bg)"/>
  <polygon points="{sx + 40},0 {w},0 {w},{h} {sx - 120},{h}" fill="{MID}" opacity="0.18"/>
  <polygon points="{sx},0 {sx + 12},0 {sx - 148},{h} {sx - 160},{h}" fill="{CYAN}" opacity="0.35"/>
{body}
  </g>
</svg>
'''


def title(text, sub=""):
    tw = len(text) * 40 + 10
    out = (f'  <text x="56" y="78" class="t" font-size="54" fill="#ffffff">{esc(text)}</text>\n'
           f'  <rect x="{66 + tw}" y="52" width="{W - 126 - tw}" height="4" fill="{CYAN}"/>')
    if sub:
        out += f'\n  <text x="{W - 60}" y="84" text-anchor="end" class="s" font-size="14" fill="{SKY}">{esc(sub)}</text>'
    return out


def tag(x, y, text, size=15, fill=CYAN, ink=INK, pad=16):
    w = len(text) * size * 0.92 + pad * 2
    return (f'  <g transform="translate({x} {y - size - 8}) skewX(-14)"><rect width="{w:.0f}" height="{size + 14}" fill="{fill}"/></g>\n'
            f'  <text x="{x + pad}" y="{y}" class="s" font-size="{size}" fill="{ink}">{esc(text)}</text>')


def wrap(text, width, max_lines):
    lines = textwrap.wrap(text, width)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: width - 1].rstrip(" ,.;:") + "…"
    return lines


# ------------------------------------------------------------------ banner
def banner(b):
    label = f"{b['first_name']} {b['last_name']} — {b['role']}. {b['tag']}.".title()
    tag_w = len(b["tag"]) * 14 + 24
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="340" viewBox="0 0 1200 340" role="img" aria-label="{attr(label)}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{INK}"/>
      <stop offset="0.5" stop-color="{DEEP}"/>
      <stop offset="1" stop-color="{MID}"/>
    </linearGradient>
    <linearGradient id="panel" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{MID}" stop-opacity="0.15"/>
      <stop offset="1" stop-color="{SKY}" stop-opacity="0.45"/>
    </linearGradient>
    <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0"/>
      <stop offset="0.5" stop-color="{CYAN}" stop-opacity="0.28"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="moon" cx="0.42" cy="0.4" r="0.6">
      <stop offset="0" stop-color="#ffffff"/>
      <stop offset="0.7" stop-color="#d9f6ff"/>
      <stop offset="1" stop-color="#9fe3ff"/>
    </radialGradient>
    <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.55"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="frame"><rect width="1200" height="340" rx="18"/></clipPath>
    <style>
      .t {{ font-family: 'Arial Black', 'Segoe UI Black', 'Helvetica Neue', Impact, sans-serif; font-weight: 900; font-style: italic; }}
      .s {{ font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-weight: 700; letter-spacing: 4px; }}
      .sweep {{ animation: sweep 7s linear infinite; }}
      .ripple {{ animation: ripple 9s ease-in-out infinite; transform-origin: 950px 170px; }}
      .ripple2 {{ animation: ripple 9s ease-in-out -4.5s infinite; transform-origin: 950px 170px; }}
      .moon {{ animation: pulse 5s ease-in-out infinite; transform-origin: 950px 150px; }}
      @keyframes sweep {{ from {{ transform: translateX(-700px); }} to {{ transform: translateX(1500px); }} }}
      @keyframes ripple {{ 0%, 100% {{ transform: scale(0.92); opacity: 0.25; }} 50% {{ transform: scale(1.08); opacity: 0.6; }} }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 0.85; }} 50% {{ opacity: 1; }} }}
    </style>
  </defs>
  <g clip-path="url(#frame)">
    <rect width="1200" height="340" fill="url(#bg)"/>
    <g fill="none" stroke="{SKY}" stroke-width="2">
      <ellipse class="ripple" cx="950" cy="170" rx="300" ry="120"/>
      <ellipse class="ripple2" cx="950" cy="170" rx="380" ry="160"/>
      <ellipse class="ripple" cx="950" cy="170" rx="460" ry="200" stroke-opacity="0.5"/>
    </g>
    <polygon points="760,0 1200,0 1200,340 640,340" fill="url(#panel)"/>
    <polygon points="700,0 724,0 604,340 580,340" fill="{CYAN}" opacity="0.85"/>
    <polygon points="738,0 746,0 626,340 618,340" fill="#ffffff" opacity="0.6"/>
    <circle cx="950" cy="150" r="130" fill="url(#glow)"/>
    <g class="moon">
      <circle cx="950" cy="150" r="74" fill="url(#moon)"/>
      <circle cx="925" cy="128" r="11" fill="#9fe3ff" opacity="0.5"/>
      <circle cx="978" cy="170" r="16" fill="#9fe3ff" opacity="0.4"/>
      <circle cx="948" cy="190" r="7" fill="#9fe3ff" opacity="0.45"/>
    </g>
    <text x="1180" y="330" text-anchor="end" class="t" font-size="120" fill="#ffffff" opacity="0.06">{esc(b['watermark'])}</text>
    <g transform="translate(60 52) skewX(-14)">
      <rect width="{tag_w}" height="34" fill="#ffffff"/>
      <rect x="{tag_w}" width="12" height="34" fill="{CYAN}"/>
    </g>
    <text x="78" y="75" class="s" font-size="16" fill="{INK}">{esc(b['tag'])}</text>
    <text x="52" y="178" class="t" font-size="92" fill="{INK}" opacity="0.45">{esc(b['first_name'])}</text>
    <text x="56" y="174" class="t" font-size="92" fill="#ffffff">{esc(b['first_name'])}</text>
    <text x="60" y="232" class="t" font-size="50" fill="{CYAN}">{esc(b['last_name'])}</text>
    <rect x="60" y="256" width="6" height="28" fill="{CYAN}"/>
    <text x="80" y="279" class="s" font-size="20" fill="#ffffff">{esc(b['role'])}</text>
    <text x="80" y="310" class="s" font-size="14" fill="{SKY}">{esc(b['location'])}</text>
    <g class="sweep"><polygon points="0,0 160,0 40,340 -120,340" fill="url(#shine)"/></g>
  </g>
</svg>
''', label


# ------------------------------------------------------------------ about
def about(a):
    body = [title("ABOUT", "PLAYER PROFILE")]
    y = 140
    for ln in textwrap.wrap(a["bio"], 78):
        body.append(f'  <text x="60" y="{y}" class="b" font-size="24" fill="#ffffff">{esc(ln)}</text>')
        y += 36
    y += 30
    for i, row in enumerate(a["timeline"]):
        body.append(f'  <rect x="40" y="{y - 30}" width="{W - 80}" height="46" fill="#ffffff" opacity="{0.07 if i % 2 == 0 else 0.03}"/>')
        body.append(tag(60, y, row["key"], 14))
        body.append(f'  <text x="190" y="{y}" class="n" font-size="22" fill="#ffffff">{esc(row["text"])}</text>')
        if row.get("date"):
            body.append(f'  <text x="{W - 60}" y="{y}" text-anchor="end" class="t" font-size="18" fill="{SKY}">{esc(row["date"])}</text>')
        y += 52
    if a.get("notice"):
        y += 20
        body.append(f'  <rect x="40" y="{y - 32}" width="{W - 80}" height="52" fill="{CYAN}"/>')
        body.append(f'  <rect x="40" y="{y - 32}" width="10" height="52" fill="#ffffff"/>')
        body.append(f'  <text x="70" y="{y}" class="s" font-size="17" fill="{INK}">{esc(a["notice"])}</text>')
        y += 50
    else:
        y += 10
    label = "About: " + a["bio"] + " " + " ".join(
        f"{r['text']}{', ' + r['date'] if r.get('date') else ''}." for r in a["timeline"]) + (
        " " + a["notice"].capitalize() + "." if a.get("notice") else "")
    return frame(W, y, label, "\n".join(body)), label


# ------------------------------------------------------------------ status (skills)
def status(skills):
    bar_x, bar_w, bar_h = 600, 540, 16
    body = [title("STATUS", "SKILL LEVEL · MAX 99")]
    y, cat = 120, None
    for i, s in enumerate(skills):
        if s["cat"] != cat:
            cat = s["cat"]
            y += 14
            body.append(tag(60, y - 2, cat, 15))
            y += 40
        lv = max(1, min(99, int(s["lv"])))
        body.append(f'''  <rect x="40" y="{y - 26}" width="{W - 80}" height="38" fill="#ffffff" opacity="{0.06 if i % 2 == 0 else 0.02}"/>
  <text x="74" y="{y}" class="n" font-size="21" fill="#ffffff">{esc(s["name"])}</text>
  <text x="{bar_x - 30}" y="{y}" text-anchor="end" class="t" font-size="15" fill="{SKY}">Lv<tspan class="t" font-size="24" fill="#ffffff"> {lv}</tspan></text>
  <g transform="translate({bar_x} {y - 15}) skewX(-20)">
    <rect width="{bar_w}" height="{bar_h}" fill="{INK}" opacity="0.7"/>
    <rect width="{round(bar_w * lv / 99)}" height="{bar_h}" fill="url(#bar)"/>
  </g>''')
        y += 44
    label = "Status, skill levels out of 99: " + ", ".join(f"{s['name']} {s['lv']}" for s in skills) + "."
    return frame(W, y + 10, label, "\n".join(body)), label


# ------------------------------------------------------------------ tech stack
def tech_stack(tech):
    groups = tech["groups"]
    body = [title(tech.get("title", "TECH STACK"), tech.get("subtitle", ""))]
    y = 150
    for g in groups:
        body.append(tag(60, y, g["cat"], 15))
        y += 64
        x = 60
        for it in g["items"]:
            cw = len(it) * 12.5 + 44
            if x + cw > W - 60:
                x, y = 60, y + 56
            body.append(f'  <g transform="translate({x} {y - 30}) skewX(-14)"><rect width="{cw:.0f}" height="42" fill="{MID}" opacity="0.55"/>'
                        f'<rect width="5" height="42" fill="{CYAN}"/></g>')
            body.append(f'  <text x="{x + 22}" y="{y - 2}" class="n" font-size="20" fill="#ffffff">{esc(it)}</text>')
            x += cw + 14
        y += 70
    label = tech.get("title", "TECH STACK").title() + ". " + " ".join(f"{g['cat'].title()}: {', '.join(g['items'])}." for g in groups)
    return frame(W, y - 10, label, "\n".join(body)), label


# ------------------------------------------------------------------ quests
def github_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-generator"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except (OSError, http.client.HTTPException):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def pretty_name(repo_name):
    words = repo_name.replace("-", " ").replace("_", " ").split()
    # all-lowercase names ("warung-dika-mobile") get capitalised; names with their own casing are kept
    return " ".join(w.capitalize() if w.islower() else w for w in words)


def collect_quests(user, q):
    exclude = {name.lower() for name in q.get("exclude", [])} | {user.lower()}
    repos = [r for r in github_json(f"https://api.github.com/users/{user}/repos?per_page=100&type=owner")
             if not r["fork"] and not r["archived"] and r["name"].lower() not in exclude]
    items = {}
    for r in repos:
        ov = q.get("overrides", {}).get(r["name"], {})
        stack = ov.get("stack")
        if not stack:
            build_noise = {"CMake", "Makefile", "Batchfile", "Shell", "PowerShell", "Dockerfile", "Procfile", "Nix"}
            langs = [l for l in github_json(r["languages_url"]) if l not in build_noise]
            if "Dart" in langs:  # Flutter projects also contain C++/Swift/Kotlin platform runners
                langs = ["Flutter", "Dart"]
            stack = " · ".join(langs[:3]).upper() or "CODE"
        items[r["name"].lower()] = {
            "id": r["name"],
            "title": ov.get("title") or pretty_name(r["name"]),
            "stack": stack,
            "desc": ov.get("desc") or r.get("description") or "A new quest has begun. Description coming soon.",
            "link": r["html_url"],
            "kind": ov.get("kind", "REPO"),
            "pushed": r.get("pushed_at") or "",
        }
    for e in q.get("extra", []):
        items[e["id"].lower()] = {**{"kind": "LINK", "pushed": ""}, **e}
    ordered = [items.pop(i.lower()) for i in q.get("order", []) if i.lower() in items]
    ordered += sorted(items.values(), key=lambda it: it["pushed"], reverse=True)
    featured = (q.get("featured") or "").lower()
    ordered.sort(key=lambda it: it["id"].lower() != featured)  # stable: featured first, rest keep order
    return ordered, bool(featured) and ordered and ordered[0]["id"].lower() == featured


def quest_card(n, it, featured):
    cw, ch = (1200, 260) if featured else (590, 290)
    max_title_w = cw - 80
    base = 40 if featured else 31
    fits = lambda size: int(max_title_w / (size * 0.72))  # characters per line at this size
    t_size = max(24, min(base, int(max_title_w / (len(it["title"]) * 0.72))))
    t_lines = wrap(it["title"], fits(t_size), 2)
    body = [f'  <text x="{cw - 30}" y="{ch - 24}" text-anchor="end" class="t" font-size="{150 if featured else 130}" fill="#ffffff" opacity="0.07">{n:02d}</text>',
            tag(40, 58, "MAIN QUEST" if featured else f"QUEST {n:02d}", 13, fill="#ffffff")]
    yy = 118 if featured else 116
    for i, ln in enumerate(t_lines):
        if i:
            yy += t_size + 4
        body.append(f'  <text x="40" y="{yy}" class="t" font-size="{t_size}" fill="#ffffff">{esc(ln)}</text>')
    yy += 34 if featured else 32
    body.append(f'  <text x="40" y="{yy}" class="s" font-size="14" fill="{CYAN}">{esc(it["stack"])}</text>')
    yy += 38
    for ln in wrap(it["desc"], 92 if featured else 50, 3 if len(t_lines) == 1 else 2):
        body.append(f'  <text x="40" y="{yy}" class="b" font-size="19" fill="#d9f6ff">{esc(ln)}</text>')
        yy += 28
    body.append(f'  <rect x="0" y="{ch - 6}" width="{cw}" height="6" fill="{CYAN}"/>')
    body.append(f'  <text x="{cw - 40}" y="58" text-anchor="end" class="s" font-size="13" fill="{SKY}">▸ {esc(it["kind"])}</text>')
    label = f"{'Main quest' if featured else f'Quest {n:02d}'}: {it['title']} ({it['stack']}). {it['desc']}"
    return frame(cw, ch, label, "\n".join(body), stripe_x=cw - (260 if featured else 150)), label


def slug(text):
    return "".join(c if c.isalnum() else "-" for c in text.lower()).strip("-")


# ------------------------------------------------------------------ social
def social_button(s):
    sw, sh = 420, 90
    body = "\n".join([
        f'  <text x="36" y="38" class="s" font-size="13" fill="{SKY}">SOCIAL LINK</text>',
        f'  <text x="36" y="72" class="t" font-size="30" fill="#ffffff">{esc(s["label"])}</text>',
        f'  <text x="{sw - 36}" y="70" text-anchor="end" class="t" font-size="34" fill="{CYAN}">▸</text>',
        f'  <rect x="0" y="{sh - 5}" width="{sw}" height="5" fill="{CYAN}"/>'])
    label = f"Social link: {s['label'].title()}"
    return frame(sw, sh, label, body, stripe_x=sw - 90), label


# ------------------------------------------------------------------ main
def main():
    with open(os.path.join(ROOT, "profile.json"), encoding="utf-8") as f:
        cfg = json.load(f)

    # fetch everything from GitHub first, so a network failure never leaves half-deleted assets
    quests, has_featured = collect_quests(cfg["github_user"], cfg.get("quests", {}))
    shutil.rmtree(ASSETS, ignore_errors=True)
    md = []

    svg, label = banner(cfg["banner"])
    write("assets/banner.svg", svg)
    md.append(f'<p align="center">\n  <img src="assets/banner.svg" width="100%" alt="{attr(label)}">\n</p>')

    for name, (svg, label) in (("about", about(cfg["about"])),
                               ("status", status(cfg["skills"])),
                               ("tech-stack", tech_stack(cfg["tech_stack"]))):
        write(f"assets/{name}.svg", svg)
        md.append(f'<p align="center">\n  <img src="assets/{name}.svg" width="100%" alt="{attr(label)}">\n</p>')

    cards = []
    for n, it in enumerate(quests, 1):
        featured = has_featured and n == 1
        svg, label = quest_card(n, it, featured)
        path = f"assets/quests/{n:02d}-{slug(it['id'])}.svg"
        write(path, svg)
        cards.append((featured, f'<a href="{attr(it["link"])}"><img src="{path}" width="{"100%" if featured else "49%"}" alt="{attr(label)}"></a>'))
    if cards and cards[0][0]:
        md.append(f'<p align="center">\n  {cards.pop(0)[1]}\n</p>')
    for i in range(0, len(cards), 2):
        md.append('<p align="center">\n  ' + "\n  ".join(c for _, c in cards[i:i + 2]) + "\n</p>")

    buttons = []
    for s in cfg.get("social", []):
        svg, label = social_button(s)
        path = f"assets/social-{slug(s['label'])}.svg"
        write(path, svg)
        buttons.append(f'<a href="{attr(s["url"])}"><img src="{path}" width="320" alt="{attr(label)}"></a>')
    if buttons:
        md.append('<p align="center">\n  ' + "\n  ".join(buttons) + "\n</p>")

    if cfg.get("footer"):
        md.append(f'<p align="center"><sub><i>{esc(cfg["footer"])}</i></sub></p>')

    readme = ("<!-- Generated by scripts/generate.py from profile.json. Edit profile.json, not this file. -->\n\n"
              + "\n\n".join(md) + "\n")
    # Daily update: the once-a-day run adds or removes one blank line at the end of README.md.
    # Other runs keep whatever the file currently has, so they only commit when real content changes.
    path = os.path.join(ROOT, "README.md")
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    blank_line = old.endswith("\n\n")
    if os.environ.get("DAILY_TOGGLE") == "1":
        blank_line = not blank_line
    write("README.md", readme + ("\n" if blank_line else ""))
    print(f"Generated README with {len(quests)} quest cards.")


if __name__ == "__main__":
    main()
