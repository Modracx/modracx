"""Draw the README header, charts and project cards as SVG files.

    python3 scripts/generate_charts.py            fetch fresh data, then draw
    python3 scripts/generate_charts.py --offline  redraw from assets/charts/data.json

Every graphic is written twice, for GitHub's light and dark themes. Needs only
the standard library. A full run makes one GitHub API request per repository
plus one; without a token GitHub allows 60 an hour. With GITHUB_TOKEN set, it
also fetches star dates and adds the star growth chart to the README. If a
required request fails, the existing files are left untouched.
"""
import argparse
import base64
import json
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from html import escape
from pathlib import Path

USER = "Modracx"
PROFILE_REPO = "modracx"  # this repository: not a project, so not charted
FEATURED = ["Pascal", "admin-dev-tools", "frontend-dev-tools", "Invyte",
            "Dabiro", "Webadmin", "endpoint-load-tester", "iron-discipline"]
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "charts"
DATA = OUT / "data.json"
README = ROOT / "README.md"
STAR_MARKER = "<!-- star-growth: added by scripts/generate_charts.py once star dates are available -->"

# Colours follow modracx.com. "levels" runs from no contributions to most.
THEMES = {
    "light": {"ink": "#121212", "dim": "#52524c", "rule": "#d0d0ca", "accent": "#2433d1", "panel": "#e3e3de",
              "levels": ["#ebebe7", "#a3abf2", "#7680ea", "#4552de", "#1d2aa8"]},
    "dark": {"ink": "#e6e6e1", "dim": "#a6a69f", "rule": "#3a3a37", "accent": "#7f8af0", "panel": "#1c1c1b",
             "levels": ["#20242c", "#3d459c", "#5b66cf", "#7f8af0", "#b9bfff"]},
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WIDTH, HALF = 720, 350


# ---------- data ----------

def get(url, accept="application/vnd.github+json"):
    headers = {"User-Agent": "readme-charts", "Accept": accept if "api.github.com" in url else "text/html"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
        return response.read().decode()


def parse_contributions(html):
    """Read the public contribution calendar into [[date, count, level], ...]."""
    counts = {
        cell: int(number.replace(",", "")) if number != "No" else 0
        for cell, number in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*(No|[\d,]+) contributions?', html)
    }
    days = []
    for tag in re.findall(r"<td[^>]*\bdata-date=[^>]*>", html):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        days.append([attrs["data-date"], counts[attrs["id"]], int(attrs["data-level"])])
    if len(days) < 360:
        raise ValueError(f"Expected a year of contributions, found {len(days)} days")
    return sorted(days)


def build_data(repos, languages, days, star_dates=()):
    return {
        "updated": days[-1][0],
        "repos": [
            {
                "name": r["name"],
                "language": r["language"],
                "stars": r["stargazers_count"],
                "forks": r["forks_count"],
                "created": r["created_at"][:10],
                "pushed": r["pushed_at"][:10],
                "languages": languages[r["name"]],
            }
            for r in repos
        ],
        "contributions": days,
        "star_dates": sorted(star_dates),
    }


def fetch_star_dates(repos):
    """Dates of current stars. GitHub only shares these with a token, so this is optional."""
    if not os.environ.get("GITHUB_TOKEN"):
        return json.loads(DATA.read_text()).get("star_dates", []) if DATA.exists() else []
    dates = []
    for repo in repos:
        for page in range(1, repo["stargazers_count"] // 100 + 2):
            url = f"https://api.github.com/repos/{USER}/{repo['name']}/stargazers?per_page=100&page={page}"
            dates += [s["starred_at"][:10] for s in json.loads(get(url, "application/vnd.github.star+json"))]
    return dates


def fetch():
    api = "https://api.github.com"
    repos = []
    for page in range(1, 11):
        batch = json.loads(get(f"{api}/users/{USER}/repos?per_page=100&page={page}"))
        repos += [r for r in batch if not r["fork"] and r["name"] != PROFILE_REPO]
        if len(batch) < 100:
            break
    with ThreadPoolExecutor(6) as pool:
        found = pool.map(lambda r: json.loads(get(f"{api}/repos/{USER}/{r['name']}/languages")), repos)
        languages = dict(zip([r["name"] for r in repos], found))
    days = parse_contributions(get(f"https://github.com/users/{USER}/contributions"))
    try:
        star_dates = fetch_star_dates(repos)
    except (OSError, KeyError, TypeError) as error:
        print(f"Star dates unavailable, keeping the saved ones: {error}")
        star_dates = json.loads(DATA.read_text()).get("star_dates", []) if DATA.exists() else []
    return build_data(repos, languages, days, star_dates)


# ---------- drawing ----------

def font_face(family, filename, weight):
    encoded = base64.b64encode((ROOT / "assets" / "fonts" / filename).read_bytes()).decode()
    return f'@font-face{{font-family:"{family}";font-weight:{weight};src:url(data:font/woff2;base64,{encoded}) format("woff2")}}'


# Images in a README cannot load outside files, so each SVG carries its fonts.
STYLE = (font_face("Display", "archivo-display.woff2", 800) + font_face("Text", "archivo-text.woff2", 400)
         + "text{font-family:Text,Arial,sans-serif}.d{font-family:Display,'Arial Narrow',Arial,sans-serif;font-weight:800}")


def text(x, y, value, fill, size=13, anchor="start", display=False):
    kind = ' class="d"' if display else ""
    return (f'<text{kind} x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(str(value))}</text>')


def rule(x1, y1, x2, y2, color):
    return f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" stroke="{color}"/>'


def hbar(x, y, w, h, color):
    """Bar square at the left baseline, rounded at the data end."""
    r = min(4, w / 2)
    return (f'<path fill="{color}" d="M{x:g} {y:g}h{w - r:.1f}q{r:g} 0 {r:g} {r:g}v{h - 2 * r:g}'
            f'q0 {r:g} {-r:g} {r:g}h{-(w - r):.1f}z"/>')


def column(x, base, w, h, color):
    if h <= 0:
        return ""
    r = min(4, h, w / 2)
    return (f'<path fill="{color}" d="M{x:.1f} {base:g}v{-(h - r):.1f}q0 {-r:g} {r:g} {-r:g}h{w - 2 * r:g}'
            f'q{r:g} 0 {r:g} {r:g}v{h - r:.1f}z"/>')


def svg(width, height, title, body, extra_style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img">\n<title>{escape(title)}</title>\n'
            f"<style>{STYLE}{extra_style}</style>\n" + "\n".join(body) + "\n</svg>\n")


def chart(width, height, title, subtitle, body, t):
    top = [f'<path d="M0 1H{width}" stroke="{t["ink"]}" stroke-width="2"/>',
           text(0, 32, title, t["ink"], 23, display=True), text(0, 53, subtitle, t["dim"])]
    return svg(width, height, title, top + body)


def nice_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def weekly_totals(days):
    """Totals for Sunday-to-Saturday weeks, matching the calendar's columns."""
    weeks = {}
    for iso, count, _ in days:
        d = date.fromisoformat(iso)
        sunday = d - timedelta(days=(d.weekday() + 1) % 7)
        weeks[sunday] = weeks.get(sunday, 0) + count
    return [weeks[k] for k in sorted(weeks)]


def header(data, t):
    weeks = weekly_totals(data["contributions"])
    base, tall, left, right = 372, 78, 28, WIDTH - 28
    step = (right - left) / len(weeks)
    peak = max(weeks) or 1
    body = [
        f'<rect width="{WIDTH}" height="416" fill="{t["panel"]}"/>',
        text(left, 42, "Kenneth D\u2019Silva", t["ink"], 20, display=True),
        text(right, 41, "Magento 2 and Shopify developer", t["dim"], 14, "end"),
        text(left - 4, 134, "Commerce,", t["ink"], 96, display=True),
        text(left + 104, 208, "designed &", t["ink"], 96, display=True),
        text(left - 4, 282, "engineered.", t["ink"], 96, display=True),
        '<g class="grow">',
        *[column(left + i * step, base, step - 4, n / peak * tall, t["accent"]) for i, n in enumerate(weeks)],
        "</g>",
        rule(left, base + .5, right, base + .5, t["ink"]),
        text(left, base + 24, "My GitHub contributions, week by week, over the last year", t["dim"]),
        text(right, base + 24, "Ahmedabad, India", t["dim"], anchor="end"),
    ]
    motion = (f".grow{{transform-origin:0 {base}px;animation:grow 1s cubic-bezier(.22,.7,.15,1)}}"
              "@keyframes grow{from{transform:scaleY(0)}}"
              "@media (prefers-reduced-motion:reduce){.grow{animation:none}}")
    return svg(WIDTH, 416, "Kenneth D\u2019Silva, Magento 2 and Shopify developer", body, motion)


def longest_streak(days):
    best = run = 0
    for _, count, _ in days:
        run = run + 1 if count else 0
        best = max(best, run)
    return best


def overview(data, t):
    days, repos = data["contributions"], data["repos"]
    tiles = [
        ("Contributions", sum(d[1] for d in days)),
        ("Active days", sum(d[1] > 0 for d in days)),
        ("Longest streak, days", longest_streak(days)),
        ("Public projects", len(repos)),
        ("Stars", sum(r["stars"] for r in repos)),
        ("Forks", sum(r["forks"] for r in repos)),
    ]
    body = []
    for x, (label, value) in zip((0, 126, 236, 398, 526, 628), tiles):
        body += [text(x, 112, f"{value:,}", t["ink"], 48, display=True), text(x, 134, label, t["dim"])]
    return chart(WIDTH, 146, "At a glance",
                 f"Activity covers the last 12 months, to {nice_date(data['updated'])}", body, t)


def calendar(data, t):
    days = data["contributions"]
    first = date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7  # weeks start on Sunday
    left, top, step = 34, 92, 12.9
    body, labelled, last_x = [], None, -99
    for iso, count, level in days:
        d = date.fromisoformat(iso)
        week, weekday = divmod((d - first).days + offset, 7)
        x, y = left + week * step, top + weekday * step
        if weekday == 0 and d.month != labelled:
            if d.day <= 7 and x - last_x > 30:
                body.append(text(x, 82, MONTHS[d.month - 1], t["dim"], 12))
                last_x = x
            labelled = d.month
        body.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="10.9" height="10.9" fill="{t["levels"][level]}"/>')
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body.append(text(0, top + row * step + 10, name, t["dim"], 12))
    body.append(text(602, 206, "Less", t["dim"], 12, "end"))
    body += [f'<rect x="{610 + i * 14}" y="196" width="10.9" height="10.9" fill="{c}"/>'
             for i, c in enumerate(t["levels"])]
    body.append(text(WIDTH, 206, "More", t["dim"], 12, "end"))
    best = max(days, key=lambda d: d[1])
    return chart(WIDTH, 214, "Contributions by day", f"Busiest day: {nice_date(best[0])}, with {best[1]}", body, t)


def columns(width, title, subtitle, pairs, t):
    base, tall = 216, 124
    slot = width / len(pairs)
    peak = max(v for _, v in pairs) or 1
    body = [rule(0, base + .5, width, base + .5, t["rule"])]
    for i, (label, value) in enumerate(pairs):
        mid, h = slot * (i + .5), value / peak * tall
        body += [column(mid - 12, base, 24, h, t["accent"]),
                 text(mid, base - h - 7, f"{value:,}", t["ink"], 13, "middle"),
                 text(mid, base + 19, label, t["dim"], 13, "middle")]
    return chart(width, 244, title, subtitle, body, t)


def monthly(data, t):
    totals = {}
    for iso, count, _ in data["contributions"]:
        totals[iso[:7]] = totals.get(iso[:7], 0) + count
    keys = sorted(totals)[-12:]
    return columns(WIDTH, "Contributions by month",
                   f"{MONTHS[int(keys[0][5:]) - 1]} {keys[0][:4]} to {nice_date(data['updated'])}",
                   [(MONTHS[int(k[5:]) - 1], totals[k]) for k in keys], t)


def weekdays(data, t):
    totals = [0] * 7
    for iso, count, _ in data["contributions"]:
        totals[date.fromisoformat(iso).weekday()] += count
    return columns(HALF, "Contributions by weekday", "Last 12 months",
                   list(zip("Mon Tue Wed Thu Fri Sat Sun".split(), totals)), t)


def languages(data, t):
    totals = {}
    for repo in data["repos"]:
        for name, size in repo["languages"].items():
            totals[name] = totals.get(name, 0) + size
    ranked = sorted(totals.items(), key=lambda item: -item[1])
    whole = sum(totals.values())
    rows = ranked[:7]
    if ranked[7:]:
        rows.append(("Other", sum(size for _, size in ranked[7:])))
    peak = max(size for _, size in rows)
    body = [rule(80.5, 70, 80.5, 238, t["rule"])]
    for i, (name, size) in enumerate(rows):
        y, w = 74 + i * 21, max(2, size / peak * 220)
        share = size / whole * 100
        body += [text(0, y + 11, name, t["ink"]), hbar(81, y, w, 13, t["accent"]),
                 text(81 + w + 7, y + 11, f"{share:.0f}%" if share >= 1 else "<1%", t["dim"])]
    return chart(HALF, 244, "Languages", "Share of code by size, all public projects", body, t)


def timeline(data, t):
    repos = sorted(data["repos"], key=lambda r: r["pushed"], reverse=True)[:12]
    repos.sort(key=lambda r: r["created"])
    start = date.fromisoformat(repos[0]["created"]).replace(day=1)
    end = date.fromisoformat(data["updated"])
    left, right, top = 200, WIDTH - 8, 96
    bottom = top + len(repos) * 23
    scale = (right - left) / max(1, (end - start).days)

    def at(d):
        return left + (d - start).days * scale

    body = []
    months = (end.year - start.year) * 12 + end.month - start.month + 1
    for i in range(0, months, max(1, -(-months // 8))):
        month = start.month - 1 + i
        d = date(start.year + month // 12, month % 12 + 1, 1)
        if right - at(d) >= 30:
            body += [rule(at(d), top - 6, at(d), bottom, t["rule"]),
                     text(at(d), top - 13, f"{MONTHS[d.month - 1]} {d.year}", t["dim"], 12)]
    for i, repo in enumerate(repos):
        y = top + i * 23 + 11
        a, b = at(date.fromisoformat(repo["created"])), at(date.fromisoformat(repo["pushed"]))
        body.append(text(0, y + 5, repo["name"], t["ink"]))
        if b - a > 11:  # closer than this, the two dots would overlap
            body += [f'<path d="M{a + 4:.1f} {y}H{b:.1f}" stroke="{t["accent"]}" stroke-width="2"/>',
                     f'<circle cx="{a:.1f}" cy="{y}" r="4" fill="none" stroke="{t["accent"]}" stroke-width="2"/>']
        body.append(f'<circle cx="{b:.1f}" cy="{y}" r="5" fill="{t["accent"]}"/>')
    return chart(WIDTH, bottom + 6, "Project timeline",
                 "The 12 most recently updated. Hollow dot: created. Solid dot: latest push", body, t)


def star_growth(data, t):
    dates = [date.fromisoformat(d) for d in data["star_dates"]]
    start, end = dates[0], max(date.fromisoformat(data["updated"]), dates[-1])
    left, right, top, base = 0, WIDTH - 44, 76, 206
    span = max(1, (end - start).days)
    points, total = [f"M{left} {base}"], len(dates)
    for i, d in enumerate(dates, 1):
        x = left + (d - start).days / span * (right - left)
        points.append(f"H{x:.1f}V{base - i / total * (base - top):.1f}")
    path = "".join(points) + f"H{right}"
    body = [rule(0, base + .5, WIDTH, base + .5, t["rule"]),
            f'<path d="{path}V{base}Z" fill="{t["accent"]}" fill-opacity=".1"/>',
            f'<path d="{path}" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linejoin="round"/>',
            f'<circle cx="{right}" cy="{top}" r="4" fill="{t["accent"]}"/>',
            text(right + 12, top + 7, total, t["ink"], 20, display=True),
            text(left, base + 20, nice_date(start.isoformat()), t["dim"]),
            text(right, base + 20, nice_date(end.isoformat()), t["dim"], anchor="end")]
    return chart(WIDTH, 234, "Star growth", "Current stars on all public projects, by the date they were given", body, t)


def plural(count, noun):
    return f"{count} {noun}{'' if count == 1 else 's'}"


def card(repo, t):
    facts = ", ".join(filter(None, [repo["language"], plural(repo["stars"], "star"), plural(repo["forks"], "fork")]))
    body = [f'<rect width="{HALF}" height="92" fill="{t["panel"]}"/>',
            text(16, 42, repo["name"], t["ink"], 30, display=True),
            text(16, 74, facts, t["dim"]),
            text(HALF - 16, 74, f"Updated {nice_date(repo['pushed'])}", t["dim"], anchor="end")]
    return svg(HALF, 92, repo["name"], body)


def picture(name, alt, width="100%"):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/charts/{name}-dark.svg">'
            f'<img width="{width}" alt="{alt}" src="./assets/charts/{name}-light.svg"></picture>')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--offline", action="store_true", help="redraw from the saved data.json")
    data = json.loads(DATA.read_text()) if parser.parse_args().offline else fetch()

    charts = {
        "header": header,
        "overview": overview,
        "contributions-by-day": calendar,
        "contributions-by-month": monthly,
        "contributions-by-weekday": weekdays,
        "languages": languages,
        "project-timeline": timeline,
    }
    if data.get("star_dates"):
        charts["star-growth"] = star_growth
    by_name = {repo["name"]: repo for repo in data["repos"]}

    # Draw everything before writing, so a failure never leaves a half-updated set.
    files = {}
    for theme, t in THEMES.items():
        for name, draw in charts.items():
            files[f"{name}-{theme}.svg"] = draw(data, t)
        for name in FEATURED:
            files[f"repo-{name}-{theme}.svg"] = card(by_name[name], t)

    OUT.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    for name, content in files.items():
        (OUT / name).write_text(content)
    if "star-growth" in charts:
        readme = README.read_text()
        if STAR_MARKER in readme:
            README.write_text(readme.replace(STAR_MARKER, picture("star-growth", "Star growth across all public projects")))
    print(f"Wrote {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
