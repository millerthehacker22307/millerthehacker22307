#!/usr/bin/env python3
"""Generate the Contribution Radar: a polar (radar-style) map of the last
365 days of GitHub contributions for millerthehacker22307.

Angle  = week of the year (52-53 spokes)
Radius = day of the week (7 rings, Sunday innermost)
Colour = contribution intensity (GitHub's 0-4 level)

Stdlib only. Fetches the public contributions page, writes
assets/contribution-radar.svg next to the repo root.
"""
import math
import re
import urllib.request
from datetime import date, timedelta
from pathlib import Path

USERNAME = "millerthehacker22307"
URL = f"https://github.com/users/{USERNAME}/contributions"

# Intelligence Lab palette
BG = "#07130F"
RING = "#1E3A2C"
GRID = "#14301F"
C0 = "#132A1D"   # no contributions
C1 = "#1E5C3F"
C2 = "#2A8A5C"
C3 = "#3FBF82"
C4 = "#55DDA0"
TEXT = "#B4D2C1"
DIM = "#6F9A82"
ACCENT = "#55DDA0"

LEVEL_COLORS = {0: C0, 1: C1, 2: C2, 3: C3, 4: C4}


def fetch_page():
    req = urllib.request.Request(URL, headers={"User-Agent": "contribution-radar/1.0"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")


def parse_days(html):
    days = []
    for tag in re.findall(r'<td[^>]*>', html):
        d = re.search(r'data-date="([0-9-]+)"', tag)
        l = re.search(r'data-level="(\d)"', tag)
        if d and l:
            y, m, dd = map(int, d.group(1).split("-"))
            days.append((date(y, m, dd), int(l.group(1))))
    days.sort()
    return days


def main():
    html = fetch_page()
    days = parse_days(html)
    if len(days) < 300:
        raise SystemExit(f"unexpected day count: {len(days)}")

    total = None
    m = re.search(r">\s*([\d,]+)\s+contributions\s+in the last year", html)
    if m:
        total = int(m.group(1).replace(",", ""))

    by_date = {d: lvl for d, lvl in days}
    today = date.today()
    streak = 0
    cur = today
    while by_date.get(cur, 0) > 0:
        streak += 1
        cur -= timedelta(days=1)

    start = days[0][0]
    # align start to the Sunday on/before the first day
    start -= timedelta(days=(start.weekday() + 1) % 7)
    n_weeks = math.ceil((days[-1][0] - start).days / 7) + 1

    cx, cy = 360.0, 350.0
    r0, step = 88.0, 27.0
    max_r = r0 + 6 * step  # 250

    parts = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="700" viewBox="0 0 720 700">'
    )
    parts.append(f'<rect width="720" height="700" rx="18" fill="{BG}"/>')
    # faint sweep wedge (static, radar feel)
    parts.append(
        f'<path d="M {cx} {cy} L {cx + max_r + 40} {cy - 60} '
        f'A {max_r + 40} {max_r + 40} 0 0 1 {cx + max_r - 30} {cy + max_r - 30} Z" '
        f'fill="{ACCENT}" fill-opacity="0.04"/>'
    )
    # title
    parts.append(
        f'<text x="36" y="46" fill="{ACCENT}" font-family="monospace" font-size="13" letter-spacing="3">'
        f'CONTRIBUTION RADAR // 365-DAY SIGNAL MAP</text>'
    )
    parts.append(
        f'<text x="684" y="46" text-anchor="end" fill="{DIM}" font-family="monospace" font-size="12">'
        f'{USERNAME.upper()}</text>'
    )
    # ring guides + weekday labels
    dow_names = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    for dow in range(7):
        r = r0 + dow * step
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="none" stroke="{RING}" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{cx + r + 6:.1f}" y="{cy + 4:.1f}" fill="{DIM}" font-family="monospace" font-size="10">'
            f'{dow_names[dow]}</text>'
        )
    # spokes (one per month boundary is enough; keep all weeks faint)
    for w in range(n_weeks):
        ang = math.radians(-90 + w * 360.0 / n_weeks)
        x2 = cx + (max_r + 14) * math.cos(ang)
        y2 = cy + (max_r + 14) * math.sin(ang)
        parts.append(
            f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{GRID}" stroke-width="1" opacity="0.5"/>'
        )
    # month labels
    seen_months = set()
    for d, _ in days:
        key = (d.year, d.month)
        if key in seen_months:
            continue
        seen_months.add(key)
        week = (d - start).days // 7
        ang = math.radians(-90 + week * 360.0 / n_weeks)
        lx = cx + (max_r + 34) * math.cos(ang)
        ly = cy + (max_r + 34) * math.sin(ang)
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" fill="{TEXT}" '
            f'font-family="monospace" font-size="11">{d.strftime("%b").upper()}</text>'
        )
    # day dots
    for d, lvl in days:
        week = (d - start).days // 7
        dow = (d.weekday() + 1) % 7  # Sunday = 0
        ang = math.radians(-90 + week * 360.0 / n_weeks)
        r = r0 + dow * step
        x = cx + r * math.cos(ang)
        y = cy + r * math.sin(ang)
        rad = 4.2 + lvl * 0.9
        col = LEVEL_COLORS[lvl]
        if d == today:
            parts.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad + 3.5:.1f}" fill="none" stroke="{ACCENT}" stroke-width="1.5"/>'
            )
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}" fill="{col}">'
            f'<title>{d.isoformat()} — level {lvl}</title></circle>'
        )
    # centre readout
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="58" fill="{BG}" stroke="{ACCENT}" stroke-width="1.5"/>')
    total_txt = str(total) if total is not None else "—"
    parts.append(
        f'<text x="{cx}" y="{cy - 8}" text-anchor="middle" fill="#F0FFF6" '
        f'font-family="Arial, sans-serif" font-size="30" font-weight="700">{total_txt}</text>'
    )
    parts.append(
        f'<text x="{cx}" y="{cy + 14}" text-anchor="middle" fill="{TEXT}" font-family="monospace" font-size="10">'
        f'CONTRIBUTIONS</text>'
    )
    parts.append(
        f'<text x="{cx}" y="{cy + 32}" text-anchor="middle" fill="{DIM}" font-family="monospace" font-size="10">'
        f'STREAK {streak} DAYS</text>'
    )
    # legend
    lx = 36
    parts.append(
        f'<text x="{lx}" y="668" fill="{DIM}" font-family="monospace" font-size="11">LESS</text>'
    )
    for i, col in enumerate([C0, C1, C2, C3, C4]):
        parts.append(
            f'<rect x="{lx + 48 + i * 20}" y="658" width="14" height="14" rx="3" fill="{col}"/>'
        )
    parts.append(
        f'<text x="{lx + 158}" y="668" fill="{DIM}" font-family="monospace" font-size="11">MORE</text>'
    )
    parts.append(
        f'<text x="684" y="668" text-anchor="end" fill="{DIM}" font-family="monospace" font-size="11">'
        f'EACH DOT = ONE DAY · AUTO-UPDATED DAILY</text>'
    )
    parts.append("</svg>")

    out = Path(__file__).resolve().parent.parent.parent / "assets" / "contribution-radar.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {out} ({len(days)} days, total={total}, streak={streak})")


if __name__ == "__main__":
    main()
