"""Draw the last year of GitHub contributions as coffee beans (assets/brew.svg).

Standard library only. Usage: python scripts/brew.py [username]
"""
import datetime as dt
import pathlib
import re
import sys
import urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "XAFKTHECODER"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "brew.svg"
ROAST = ["#2b1f18", "#7a4d2a", "#ab6d33", "#dc9c4f", "#ffd596"]


def fetch(user):
    req = urllib.request.Request(
        f"https://github.com/users/{user}/contributions",
        headers={"User-Agent": "profile-readme"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read().decode("utf-8")


def parse(html):
    """Return [(date, count, level)] sorted by date."""
    counts = {}
    for target, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)', html):
        hit = re.match(r"\s*([\d,]+) contribution", text)
        counts[target] = int(hit[1].replace(",", "")) if hit else 0
    days = []
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", html):
        attr = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        days.append((dt.date.fromisoformat(attr["data-date"]),
                     counts.get(attr["id"], 0), int(attr["data-level"])))
    if len(days) < 300:
        # Never overwrite a good chart with a broken one.
        raise SystemExit(f"Only {len(days)} days found; GitHub's markup may have changed.")
    return sorted(days)


def longest_streak(days):
    best = run = 0
    for _, count, _ in days:
        run = run + 1 if count else 0
        best = max(best, run)
    return best


def render(days):
    first = days[0][0]
    offset = (first.weekday() + 1) % 7  # weeks start on Sunday
    beans, months, last_month_x = [], [], -99
    for i, (day, count, level) in enumerate(days):
        col, row = divmod(i + offset, 7)
        x, y = 36 + col * 15, 100 + row * 15
        if day.day <= 7 and row == 0 and x - last_month_x > 40:
            months.append(f'<text x="{x - 5}" y="82">{day:%b}</text>')
            last_month_x = x
        if not count:
            beans.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{ROAST[0]}"/>')
            continue
        beans.append(
            f'<g transform="translate({x} {y}) rotate(35)"><g class="b" style="animation-delay:{col * .05:.2f}s">'
            f'<ellipse rx="5.4" ry="7" fill="{ROAST[level]}"/>'
            '<path d="M0-6Q2.6-2 0 0T0 6" fill="none" stroke="#17110e" stroke-width="1.4"/></g></g>')
    counts = [c for _, c, _ in days]
    stats = [(sum(counts), "contributions"), (sum(c > 0 for c in counts), "active days"),
             (longest_streak(days), "longest streak"), (max(counts), "best day")]
    foot = "".join(
        f'<text x="{32 + i * 206}" y="258" font-size="34" font-weight="700" fill="#f7ecdc">{n}</text>'
        f'<text x="{32 + i * 206}" y="284" font-size="18" fill="#cdb9a4">{label}</text>'
        for i, (n, label) in enumerate(stats))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 310" width="860" height="310" role="img" aria-label="{stats[0][0]} contributions in the last year, {stats[1][0]} active days" font-family="ui-monospace,'Cascadia Code',Consolas,Menlo,'DejaVu Sans Mono',monospace">
<style>.b{{animation:drop .7s cubic-bezier(.2,.8,.2,1) backwards,glow 4s 3.5s ease-in-out infinite}}
@keyframes drop{{from{{transform:translateY(-70px);opacity:0}}}}
@keyframes glow{{50%{{opacity:.6}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect width="860" height="310" rx="14" fill="#17110e"/>
<text x="32" y="46" font-size="21" fill="#e8b878">One bean for every active day</text>
<g font-size="15" fill="#a08c7a">{"".join(months)}</g>
{"".join(beans)}
{foot}
</svg>
'''


if __name__ == "__main__":
    data = parse(fetch(USER))
    OUT.write_text(render(data), encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {sum(c for _, c, _ in data)} contributions")
