"""Draw the last year of GitHub contributions as red tomoe (assets/tomoe-chart.svg).

Standard library only. Usage: python scripts/brew.py [username]
"""
import datetime as dt
import pathlib
import re
import sys
import urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "XAFKTHECODER"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "tomoe-chart.svg"
SHADES = ["#34181d", "#8a1526", "#c41a2f", "#ff4d3d", "#ffb3a3"]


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
    marks, months, last_month_x = [], [], -99
    for i, (day, count, level) in enumerate(days):
        col, row = divmod(i + offset, 7)
        x, y = 36 + col * 15, 100 + row * 15
        if day.day <= 7 and row == 0 and x - last_month_x > 40:
            months.append(f'<text x="{x - 5}" y="82">{day:%b}</text>')
            last_month_x = x
        if not count:
            marks.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{SHADES[0]}"/>')
            continue
        marks.append(
            f'<g transform="translate({x} {y}) rotate({(i * 47) % 360})"><g class="b" style="animation-delay:{col * .05:.2f}s">'
            f'<g fill="{SHADES[level]}"><circle cy="1.5" r="5"/><path d="M5 1.5C5-6-1-9-8-6.5C-4-6-4.5-2-5 1.5Z"/></g>'
            '<circle cy="1.5" r="1.5" fill="#12080a"/></g></g>')
    counts = [c for _, c, _ in days]
    stats = [(sum(counts), "contributions"), (sum(c > 0 for c in counts), "active days"),
             (longest_streak(days), "longest streak"), (max(counts), "best day")]
    foot = "".join(
        f'<text x="{32 + i * 206}" y="258" font-size="34" font-weight="700" fill="#f3e6e0">{n}</text>'
        f'<text x="{32 + i * 206}" y="284" font-size="18" fill="#c9b0ab">{label}</text>'
        for i, (n, label) in enumerate(stats))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 310" width="860" height="310" role="img" aria-label="{stats[0][0]} contributions in the last year, {stats[1][0]} active days" font-family="ui-monospace,'Cascadia Code',Consolas,Menlo,'DejaVu Sans Mono',monospace">
<style>.b{{animation:drop .7s cubic-bezier(.2,.8,.2,1) backwards,glow 4s 3.5s ease-in-out infinite}}
@keyframes drop{{from{{transform:translateY(-70px);opacity:0}}}}
@keyframes glow{{50%{{opacity:.6}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect width="860" height="310" rx="14" fill="#12080a"/>
<text x="32" y="46" font-size="21" fill="#ff8d7c">One tomoe for every active day</text>
<g font-size="15" fill="#b3938e">{"".join(months)}</g>
{"".join(marks)}
{foot}
</svg>
'''


if __name__ == "__main__":
    data = parse(fetch(USER))
    OUT.write_text(render(data), encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {sum(c for _, c, _ in data)} contributions")
