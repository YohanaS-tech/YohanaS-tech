"""Refresh the GitHub numbers inside id-dashboard.svg with real, public data.

Only the part between <!--DATA:START--> and <!--DATA:END--> is rewritten.
If GitHub cannot be reached the file is left exactly as it was, so the last
genuine snapshot (with its date) stays on the profile. Standard library only.

    python scripts/update_dashboard.py            uses GITHUB_TOKEN if it is set
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "YohanaS-tech")
SVG = Path(__file__).resolve().parent.parent / "id-dashboard.svg"
START, END = "<!--DATA:START-->", "<!--DATA:END-->"
CREAM, GOLD, SAGE, SOFT = "#F5F0E6", "#E9C46A", "#9CAF88", "#e6e3d5"
SERIF = "'Palatino Linotype',Palatino,'Book Antiqua',Georgia,serif"
LEVELS = ["#1d3a2e", "#44714e", "#76a268", "#aecd8f", "#e6f3bd"]   # none, 1, 2, 3-4, 5+
WEEKS = 26

QUERY = """query($login:String!){user(login:$login){createdAt
repositories(privacy:PUBLIC,ownerAffiliations:OWNER){totalCount}
contributionsCollection{contributionCalendar{totalContributions
weeks{contributionDays{contributionCount date}}}}}}"""


def _get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-garden", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def from_graphql(payload):
    if payload.get("errors") or not (payload.get("data") or {}).get("user"):
        raise RuntimeError(f"GitHub API error: {payload.get('errors')}")
    u = payload["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    return {"repos": u["repositories"]["totalCount"], "joined": u["createdAt"][:10], "total": cal["totalContributions"],
            "days": {d["date"][:10]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}}


def from_public_pages(profile, html):
    ids = dict(re.findall(r'data-date="([\d-]+)"[^>]*?\bid="([^"]+)"', html))
    tips = {i: int(n.replace(",", "")) if n != "No" else 0
            for i, n in re.findall(r'<tool-tip[^>]*?\bfor="([^"]+)"[^>]*>\s*(No|[\d,]+) contribution', html)}
    days = {d: tips.get(i, 0) for d, i in ids.items()}
    if len(days) < 300 or not tips:
        raise RuntimeError("The public contribution calendar could not be read")
    return {"repos": profile["public_repos"], "joined": profile["created_at"][:10], "total": sum(days.values()), "days": days}


def fetch(token=None):
    if token:
        body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
        return from_graphql(json.loads(_get("https://api.github.com/graphql", body, {"Authorization": f"bearer {token}"})))
    return from_public_pages(json.loads(_get(f"https://api.github.com/users/{USER}")),
                             _get(f"https://github.com/users/{USER}/contributions"))


def level(n):
    return 0 if n < 1 else 1 if n == 1 else 2 if n == 2 else 3 if n < 5 else 4


def render(data, today):
    out = []

    def txt(s, x, y, size, fill=SOFT, anchor="start", extra=""):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')

    days = {dt.date.fromisoformat(d): n for d, n in data["days"].items()}
    joined = dt.date.fromisoformat(data["joined"])
    active = sum(1 for n in days.values() if n)
    tiles = [(f'{data["repos"]:,}', "public repos"), (f'{data["total"]:,}', "contributions"),
             (f"{active:,}", "active days"), (joined.strftime("%b %Y"), "joined GitHub")]
    for i, (value, label) in enumerate(tiles):
        x = 366 + i * 125
        out.append(f'<rect x="{x}" y="124" width="115" height="92" rx="16" fill="#0b1a14" fill-opacity=".7" stroke="{SAGE}" stroke-opacity=".35"/>')
        txt(value, x + 57.5, 172 if len(value) < 7 else 169, 38 if len(value) < 7 else 23, CREAM, "middle", f'style="font-family:{SERIF}"')
        txt(label, x + 57.5, 200, 15.5, SOFT, "middle")

    # calendar heatmap, weeks start on Sunday like GitHub's own
    last = max(d for d in days if d <= today)
    first = last - dt.timedelta(days=(last.weekday() + 1) % 7 + 7 * (WEEKS - 1))
    x0, y0, step, cell = 412, 338, 16.8, 14
    shown = None
    for w in range(WEEKS):
        sunday = first + dt.timedelta(days=7 * w)
        label_day = sunday + dt.timedelta(days=6)
        if label_day.month != shown:
            if w < WEEKS - 1 and (shown is not None or sunday.day <= 15):
                txt(label_day.strftime("%b"), x0 + w * step, y0 - 9, 15)
            shown = label_day.month
        for k in range(7):
            d = sunday + dt.timedelta(days=k)
            if d > last:
                continue
            n = days.get(d, 0)
            bloom = f' class="id-bloom" style="animation-delay:-{w * .31:.1f}s"' if n else ""
            out.append(f'<rect x="{x0 + w * step:.1f}" y="{y0 + k * step:.1f}" width="{cell}" height="{cell}" rx="4" fill="{LEVELS[level(n)]}"{bloom}/>')
    for k, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        txt(name, x0 - 8, y0 + k * step + 12, 13.5, SOFT, "end")
    ly = y0 + 7 * step + 15
    txt("per day", x0, ly + 11.5, 14.5)
    for i, name in enumerate(("0", "1", "2", "3–4", "5+")):
        x = x0 + 66 + i * 47 + (12 if i == 4 else 0)
        out.append(f'<rect x="{x}" y="{ly}" width="{cell}" height="{cell}" rx="4" fill="{LEVELS[i]}"/>')
        txt(name, x + 20, ly + 11.5, 14.5)

    stamp = f"{today.day} {today.strftime('%b %Y')}"
    txt(f"Real GitHub data, snapshot from {stamp}", 366, 552, 15.5, SAGE)
    txt("Contributions and active days cover the past year", 366, 531, 15.5, SOFT)
    return "".join(out)


def main():
    svg = SVG.read_text(encoding="utf-8")
    if svg.count(START) != 1 or svg.count(END) != 1:
        sys.exit("id-dashboard.svg is missing its DATA markers; nothing changed")
    data = fetch(os.environ.get("GITHUB_TOKEN"))
    head, rest = svg.split(START)
    tail = rest.split(END)[1]
    SVG.write_text(head + START + render(data, dt.datetime.now(dt.timezone.utc).date()) + END + tail, encoding="utf-8", newline="\n")
    print(f'{USER}: {data["repos"]} public repos, {data["total"]} contributions in the past year')


if __name__ == "__main__":
    main()
