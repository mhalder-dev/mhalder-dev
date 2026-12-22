"""Draw the last year of GitHub contributions as a city skyline, one building per week.

Usage: GITHUB_TOKEN=... python scripts/skyline.py <login> <output folder>
"""
import json
import math
import os
import random
import sys
import urllib.request

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { firstDay contributionDays { contributionCount } } } } } }"""
STEP, SIZE, FLOORS, SKY = 16, 13, 9, 3
THEMES = {
    "light": {"wall": "#24292f", "lit": "#8c959f", "ground": "#d1d9e0", "sky": "#dfe4ea", "text": "#59636e"},
    "dark": {"wall": "#3d444d", "lit": "#ffd866", "ground": "#2a313c", "sky": "#e6edf3", "text": "#9198a1"},
}


def fetch(login):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", body, {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(payload["errors"])
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def draw(calendar, theme):
    colors = THEMES[theme]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in calendar["weeks"]]
    width, base = len(weeks) * STEP - 3, (FLOORS + SKY) * STEP
    peak = max(max(weeks), 1)
    rng = random.Random(7)
    out = []
    if theme == "dark":
        for _ in range(26):
            x, y = rng.randrange(width), rng.randrange(5, base // 2)
            out.append(f'<circle fill="{colors["sky"]}" opacity=".5" cx="{x}" cy="{y}" r="1.1"/>')
        out.append(f'<path fill="{colors["sky"]}" d="M86 20a20 20 0 1 0 20 27a16 16 0 0 1-20-27z"/>')
    else:
        out.append(f'<circle fill="{colors["sky"]}" cx="88" cy="38" r="19"/>')
    for col, count in enumerate(weeks):
        floors = math.ceil(FLOORS * math.sqrt(count / peak)) if count else 0
        for floor in range(floors):
            lit = rng.random() < 0.3
            blink = f' class="w" style="animation-delay:{rng.randrange(90) / 10}s"' if lit else ""
            y = base - (floor + 1) * STEP
            out.append(f'<rect{blink} fill="{colors["lit" if lit else "wall"]}" x="{col * STEP}" y="{y}" width="{SIZE}" height="{SIZE}" rx="2"/>')
        out.append(f'<rect fill="{colors["ground"]}" x="{col * STEP}" y="{base}" width="{SIZE}" height="5" rx="2"/>')
    label = f'{calendar["totalContributions"]} contributions in the last year'
    style = (
        f'.w{{animation:w 9s ease-in-out infinite}}@keyframes w{{0%,86%,100%{{fill:{colors["lit"]}}}92%{{fill:{colors["wall"]}}}}}'
        "@media(prefers-reduced-motion:reduce){.w{animation:none}}"
    )
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {base + 34}" role="img"><title>{label}, one building per week</title>'
        f'<style>{style}</style>{"".join(out)}'
        f'<text x="0" y="{base + 28}" fill="{colors["text"]}" font-family="{font}" font-size="15">{label}</text>'
        f'<text x="{width}" y="{base + 28}" text-anchor="end" fill="{colors["text"]}" font-family="{font}" font-size="15">One building per week</text></svg>'
    )


if __name__ == "__main__":
    login, folder = sys.argv[1:3]
    os.makedirs(folder, exist_ok=True)
    data = fetch(login)
    for name in THEMES:
        with open(os.path.join(folder, f"skyline-{name}.svg"), "w", encoding="utf-8", newline="") as f:
            f.write(draw(data, name))
