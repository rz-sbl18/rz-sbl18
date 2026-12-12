"""Generate a cyber-themed contribution activity graph (last 30 days) as SVG.

Uses the GitHub GraphQL API with the workflow's GITHUB_TOKEN.
Output: dist/github-activity-graph.svg
"""
import datetime as dt
import json
import os
import urllib.request

USER = "rz-sbl18"
DAYS = 30
OUT = "dist/github-activity-graph.svg"

now = dt.datetime.now(dt.timezone.utc)
start = (now - dt.timedelta(days=DAYS)).replace(hour=0, minute=0, second=0, microsecond=0)

query = """
query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$from, to:$to) {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""
payload = json.dumps({
    "query": query,
    "variables": {"login": USER, "from": start.isoformat(), "to": now.isoformat()},
}).encode()
req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=payload,
    headers={
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "Content-Type": "application/json",
        "User-Agent": "activity-graph-generator",
    },
)
with urllib.request.urlopen(req, timeout=30) as r:
    data = json.load(r)
if "errors" in data:
    raise SystemExit("GraphQL error: " + json.dumps(data["errors"]))

cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
days = sorted(
    (d["date"], d["contributionCount"])
    for w in cal["weeks"] for d in w["contributionDays"]
    if d["date"] >= start.date().isoformat()
)[-(DAYS + 1):]
total = sum(c for _, c in days)

W, H = 900, 260
L, R, T, B = 50, 24, 56, 40
pw, ph = W - L - R, H - T - B
ymax = max(max((c for _, c in days), default=0), 4)
n = max(len(days) - 1, 1)
pts = [(L + pw * i / n, T + ph * (1 - c / ymax)) for i, (_, c) in enumerate(days)]
line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
area = f"{L},{T + ph} " + line + f" {L + pw},{T + ph}"

grid = ""
for k in range(5):
    gy = T + ph * k / 4
    val = round(ymax * (1 - k / 4))
    grid += (f'<line x1="{L}" y1="{gy:.1f}" x2="{W - R}" y2="{gy:.1f}" stroke="#1e2a4a" stroke-width="1"/>'
             f'<text x="{L - 8}" y="{gy + 4:.1f}" text-anchor="end" fill="#64748b" font-size="11">{val}</text>')
xl = ""
for i in range(0, len(days), 5):
    x = L + pw * i / n
    xl += f'<text x="{x:.1f}" y="{H - 14}" text-anchor="middle" fill="#64748b" font-size="11">{days[i][0][5:]}</text>'
dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#ff2bd6"/>' for x, y in pts)

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="monospace">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0a0f1f"/><stop offset="1" stop-color="#130f2e"/></linearGradient>
<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8b5cf6" stop-opacity="0.55"/><stop offset="1" stop-color="#8b5cf6" stop-opacity="0"/></linearGradient>
<linearGradient id="stroke" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#00e5ff"/><stop offset="1" stop-color="#ff2bd6"/></linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="14" fill="url(#bg)" stroke="#8b5cf6" stroke-opacity="0.35"/>
<text x="{L}" y="32" fill="#00e5ff" font-size="15" font-weight="bold">$ git log --since="30 days" --author={USER}</text>
<text x="{W - R}" y="32" text-anchor="end" fill="#94a3b8" font-size="12">{total} contributions</text>
{grid}
<polygon points="{area}" fill="url(#fill)"/>
<polyline points="{line}" fill="none" stroke="url(#stroke)" stroke-width="2.5" stroke-linejoin="round"/>
{dots}
{xl}
</svg>'''

os.makedirs("dist", exist_ok=True)
with open(OUT, "w") as f:
    f.write(svg)
print(f"wrote {OUT}: {len(days)} days, {total} contributions")
