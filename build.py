"""Draws the two pictures in the README that change: the year of work and the timeline.

Run with a GitHub token in GH_TOKEN. The workflow does this every Monday.
"""
import datetime
import json
import os
import pathlib
import urllib.request

LOGIN = "TemaDeveloper"
OUT = pathlib.Path(__file__).parent / "assets"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
THEMES = {
    "light": {"card": "#f5f5f7", "ink": "#1d1d1f", "soft": "#66666b", "blue": "#0071e3", "off": "#d2d2d7"},
    "dark": {"card": "#151b23", "ink": "#f5f5f7", "soft": "#a1a1a6", "blue": "#2997ff", "off": "#3a414b"},
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

# Name, first month, last month (None means it goes on), planned end.
ROWS = [
    ("Granularity", (2026, 6), None, None),
    ("Landfield", (2026, 4), None, None),
    ("Wuzzals", (2026, 5), (2026, 10), None),
    ("AI Financial", (2025, 9), (2025, 12), None),
    ("SparkEyes", (2025, 1), (2025, 10), None),
    ("Freelance", (2024, 2), (2024, 12), None),
    ("Seneca", (2024, 12), None, (2027, 4)),
]


def calendar():
    query = "query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"login": LOGIN}}).encode(),
        {"Authorization": f"bearer {os.environ['GH_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as reply:
        return json.load(reply)["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def text(x, y, words, size, colour, weight=400, anchor="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{colour}" text-anchor="{anchor}">{words}</text>'


def dots(points, colour, width, extra=""):
    path = "".join(f"M{x:.1f} {y:.1f}h.01" for x, y in points)
    return f'<path d="{path}" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" fill="none"{extra}/>' if path else ""


def page(width, height, theme, title, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" font-family="{FONT}">
<title>{title}</title>
<style>
.rise{{animation:rise .7s cubic-bezier(.2,.8,.2,1) both}}
.fade{{animation:fade .8s ease-out both}}
.now{{animation:now 2.4s ease-in-out infinite}}
@keyframes rise{{from{{opacity:.4;transform:translateY(10px)}}}}
@keyframes fade{{from{{opacity:.4}}}}
@keyframes now{{50%{{opacity:.35}}}}
@media (prefers-reduced-motion:reduce){{.rise,.fade,.now{{animation:none}}}}
</style>
<rect width="{width}" height="{height}" rx="24" fill="{theme['card']}"/>
{body}
</svg>
"""


def hero(data, theme, phone):
    days = [d for w in data["weeks"] for d in w["contributionDays"]]
    weeks = data["weeks"][-53:]
    totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    active = sum(1 for d in days if d["contributionCount"])
    best = run = 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        best = max(best, run)

    width, height, edge = (400, 420, 22) if phone else (850, 372, 32)
    pitch, across = (6, 1) if phone else (5, 2)
    floor = height - (112 if phone else 82)
    unit = next(u for u in (1, 2, 5, 10, 20, 50, 100, 200) if max(totals) / u / across <= 26)
    step = (width - edge * 2 - pitch * (across - 1)) / (len(weeks) - 1 + 0.4)

    out = []
    for i, total in enumerate(totals):
        x = edge + pitch / 2 + i * step
        count = -(-total // unit)
        points = [(x + (n % across) * pitch, floor - (n // across) * pitch) for n in range(count)]
        if points:
            out.append(dots(points, theme["blue"], pitch * 0.76, f' class="rise" style="animation-delay:{0.2 + i * 0.018:.2f}s"'))
        else:
            out.append(dots([(x + n * pitch, floor) for n in range(across)], theme["off"], pitch * 0.76))
    last = -100
    for i, week in enumerate(weeks):
        first = next((d["date"] for d in week["contributionDays"] if d["date"][8:] == "01"), None)
        x = edge + i * step
        if first and x - last > (56 if phone else 40) and x < width - edge - 24:
            out.append(text(x, floor + 24, MONTHS[int(first[5:7]) - 1], 13, theme["soft"]))
            last = x

    def stat(x, y, number, words, anchor="start"):
        return (f'<text x="{x}" y="{y}" font-size="15" fill="{theme["soft"]}" text-anchor="{anchor}">'
                f'<tspan font-weight="700" fill="{theme["ink"]}">{number:,}</tspan> {words}</text>')

    if phone:
        out += [text(edge, 58, "Artemii Fridriksen", 36, theme["ink"], 700), text(edge, 88, "Software engineer, AI and full-stack", 17, theme["soft"]),
                text(edge, 118, f"One column is a week, one dot is {unit}", 13, theme["soft"])]
        out += [stat(edge, height - 48, data["totalContributions"], "contributions in the last year"),
                stat(edge, height - 23, active, "active days"), stat(width - edge, height - 23, best, "days in a row", "end")]
    else:
        out += [text(edge - 2, 76, "Artemii Fridriksen", 52, theme["ink"], 700), text(edge, 110, "Software engineer in Toronto, AI and full-stack", 20, theme["soft"]),
                text(width - edge, 110, f"One column is a week, one dot is {unit}", 13, theme["soft"], anchor="end")]
        out += [stat(edge, height - 25, data["totalContributions"], "contributions in the last year"),
                stat(width / 2 + 24, height - 25, active, "active days", "middle"), stat(width - edge, height - 25, best, "days in a row at best", "end")]
    return page(width, height, theme, f"Artemii Fridriksen. {data['totalContributions']:,} contributions in the last year. One dot is up to {unit}.", "\n".join(out))


def timeline(today, theme, phone):
    index = lambda m: m[0] * 12 + m[1] - 1
    now = index((today.year, today.month))
    start = index((2024, 2))
    end = max(now, index((2027, 4)))
    months = end - start + 1

    width, edge = (400, 22) if phone else (850, 32)
    top, line = (112, 46) if phone else (112, 33)
    left, right = (edge, width - edge) if phone else (158, width - 158)
    step = (right - left) / months
    size = min(9.4, step * 0.72)
    height = top + len(ROWS) * line + (22 if phone else 14)

    out = [text(edge, 50, "Work and school, month by month", 21 if phone else 24, theme["ink"], 700)]
    for year in range(2024, end // 12 + 1):
        at = max(index((year, 1)), start)
        if end - at >= 2:
            out.append(text(left + (at - start) * step, 84, str(year), 13, theme["soft"]))
    for n, (name, first, last, planned) in enumerate(ROWS):
        y = top + n * line + (22 if phone else 8)
        a, b = index(first), index(last) if last else now
        stop = index(planned) if planned else b
        b = min(b, stop)
        place = lambda m: (left + (m - start + 0.5) * step, y)
        going = b == now and not last
        out.append(dots([place(m) for m in range(start, end + 1) if not a <= m <= stop], theme["off"], round(size * 0.42, 1)))
        done = range(a, b if going else b + 1)
        row = "".join(f'<circle cx="{x:.1f}" cy="{y}" r="{size / 2:.1f}"/>' for x, y in map(place, done))
        out.append(f'<g class="fade" style="animation-delay:{0.15 + n * 0.08:.2f}s" fill="{theme["blue"] if going else theme["ink"]}">{row}</g>')
        if going:
            out.append(dots([place(b)], theme["blue"], round(size, 1), ' class="now"'))
        for m in range(b + 1, stop + 1):
            x, _ = place(m)
            out.append(f'<circle cx="{x:.1f}" cy="{y}" r="{size / 2 - 0.8:.1f}" fill="none" stroke="{theme["blue"]}" stroke-width="1.6"/>')
        long = f"{b - a + 1} of {stop - a + 1} months" if planned else f"{b - a + 1} months"
        words = y - 14 if phone else y + 5
        out.append(text(edge, words, name, 15, theme["ink"], 600))
        out.append(text(width - edge, words, long, 14, theme["soft"], anchor="end"))
    return page(width, height, theme, "One dot is one month: " + ", ".join(r[0] for r in ROWS) + ".", "\n".join(out))


if __name__ == "__main__":
    data = calendar()
    for name, theme in THEMES.items():
        for phone in (False, True):
            tail = f"{'phone-' if phone else ''}{name}.svg"
            (OUT / f"year-{tail}").write_text(hero(data, theme, phone))
            (OUT / f"timeline-{tail}").write_text(timeline(datetime.date.today(), theme, phone))
