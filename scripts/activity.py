"""Render 12 calendar months of public GitHub activity as a standalone SVG."""
import json
import math
import os
import time
from collections import Counter
from datetime import date
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from calendar_data import load_calendar


def public_commits(start, end):
    """Count indexed public commits separately from the profile contribution calendar."""
    params = urlencode({
        "q": f"author:sunshine-code8 is:public author-date:{start}..{end}",
        "per_page": 1,
    })
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "sunshine-code8-profile"}
    if token := os.getenv("COMMIT_SEARCH_TOKEN"):
        headers["Authorization"] = "Bearer " + token
    request = Request("https://api.github.com/search/commits?" + params, headers=headers)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=25) as response:
                data = json.load(response)
            if data["incomplete_results"] or type(data["total_count"]) is not int or data["total_count"] < 0:
                raise ValueError("Invalid public commit search result")
            return data["total_count"]
        except (OSError, ValueError, HTTPException):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def period(calendar):
    end = max(calendar)
    start = date(end.year - (end.month != 12), end.month % 12 + 1, 1)
    # In a leap year the first available date can be one day into the window.
    return max(min(calendar), start), end


def label(x, y, value, size, color, weight=500, anchor="start", spacing=0):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" letter-spacing="{spacing}">{value}</text>')


def tower(x, count, peak, recent):
    # Scale all towers linearly, keeping the end caps and the zero markers the same size.
    h = round(184 * count / peak, 2)
    accent = "#ffcb67" if recent else "#4ff4dd"
    left, right = ("amber", "#df791f") if recent else ("sea", "#098ba1")
    top = "#ffeba4" if recent else "#8cfff0"
    parts = [f'<g transform="translate({x} 310)">',
             '<path d="M-37 0 0-12 37 0 0 12Z" stroke="#367296" fill="#113855"/>']
    if count:
        parts.extend([
            f'<path d="M-29 0V-{h}l29 9V9Z" fill="url(#{left})"/>',
            f'<path d="M29 0V-{h}l-29 9V9Z" fill="{right}"/>',
        ])
        # Horizontal seams divide the column into equal amounts.
        step = max(1, math.ceil(peak / 12))
        for j in range(step, count, step):
            parts.append(f'<path d="M-29 -{h*j/count:.2f}l29 9 29-9" stroke="#082843" stroke-width="2" opacity=".7"/>')
        parts.extend([
            f'<g transform="translate(0 -{h})">',
            f'<ellipse rx="57" ry="26" fill="url(#{"sun" if recent else "glow"})" class="halo"/>',
            f'<path d="M-29 0 0-9 29 0 0 9Z" fill="{top}" stroke="{accent}" stroke-width="1.5"/>',
            f'<path class="ring" style="animation-delay:{(x-500)//83*.45:.2f}s" d="M-29 0 0-9 29 0 0 9Z" '
            f'fill="none" stroke="{top}" stroke-width="2.5" opacity="0"/>',
            '</g>',
        ])
    parts.append(label(0, -h - 24, count, 25, accent if recent else "#e0ecff", 600, "middle"))
    return "".join(parts) + "</g>"


def render(calendar, commits):
    start, end = period(calendar)
    months = Counter()
    active_days = 0
    for day, count in sorted(calendar.items()):
        if start <= day <= end:
            months[day.strftime("%b")] += count
            active_days += int(count > 0)
    if len(months) != 12:
        raise ValueError("Expected twelve consecutive calendar months")
    total = sum(months.values())
    dates = f"{start:%d %b %Y} – {end:%d %b %Y}"
    breakdown = ", ".join(f"{m} {v}" for m, v in months.items())
    out = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1512" height="396" viewBox="0 0 1512 396" role="img" aria-labelledby="title desc">
<title id="title">Guo Fan · Public GitHub activity · {dates}</title>
<desc id="desc">{commits} public commits, {total} contributions, {active_days} active days. Monthly contributions by date, {breakdown}.</desc>
<defs>
<style>
text {{font-family:'Segoe UI',Arial,sans-serif;font-variant-numeric:tabular-nums}}
@media (prefers-reduced-motion: no-preference) {{
  .halo {{animation:glow 4s ease-in-out infinite}}
  .ring {{animation:ripple 6.4s ease-out infinite}}
  .pulse {{animation:glow 1.8s ease-in-out infinite}}
}}
@keyframes glow {{0%,100%{{opacity:.45}}50%{{opacity:1}}}}
@keyframes ripple {{0%{{opacity:.95;transform:scale(1)}} 15%,100%{{opacity:0;transform:scale(1.65)}}}}
</style>
<linearGradient id="sky" x2="1" y2=".65">
  <stop stop-color="#0d2342"/><stop offset=".5" stop-color="#08172e"/><stop offset="1" stop-color="#091e38"/>
</linearGradient>
<linearGradient id="sea" x2="0" y2="1">
  <stop stop-color="#40ebcc"/><stop offset="1" stop-color="#1082bb"/>
</linearGradient>
<linearGradient id="amber" x2="0" y2="1">
  <stop stop-color="#ffda65"/><stop offset="1" stop-color="#fa9332"/>
</linearGradient>
<radialGradient id="glow"><stop stop-color="#46f9e6" stop-opacity=".8"/><stop offset="1" stop-color="#32f7e8" stop-opacity="0"/></radialGradient>
<radialGradient id="sun"><stop stop-color="#ffcc6d" stop-opacity=".8"/><stop offset="1" stop-color="#ffb658" stop-opacity="0"/></radialGradient>
<clipPath id="plot"><rect x="447" y="92" width="1030" height="242" rx="16"/></clipPath>
</defs>
<rect x="1" y="1" width="1510" height="394" rx="26" fill="url(#sky)" stroke="#254767" stroke-width="2"/>
<path d="M416 44V352" stroke="#26455f" stroke-width="2"/>
<g transform="translate(55 42)" stroke="#45f2d3" fill="none" stroke-width="3.8">
  <circle cx="3" cy="2" r="5"/><circle cx="3" cy="30" r="5"/><circle cx="27" cy="3" r="5"/>
  <path d="M3 7V25M27 8Q27 20 16 20Q3 20 3 26"/>
</g>"""]
    out.append(label(108, 67, "PUBLIC ACTIVITY", 24, "#46ecd3", 700, spacing=2.5))
    out.append(label(462, 67, "Monthly contributions", 29, "#f2f7ff", 600))
    out.append(label(865, 67, dates, 22, "#b3c9e3", 500))
    out.append('<rect x="1250" y="27" width="204" height="55" rx="27" fill="#123750" stroke="#337580"/>'
               '<circle class="pulse" cx="1276" cy="55" r="6" fill="#4ff4dd"/>'
               '<path d="M1411 64l17-17m-16 0h16v16" fill="none" stroke="#65f4dc" stroke-width="3"/>')
    out.append(label(1295, 63, "Live view", 23, "#64f5db", 600))
    metrics = [(commits, "Public commits"), (total, "Contributions"), (active_days, "Active days")]
    for i, (number, name) in enumerate(metrics):
        y = 162 + 89 * i
        size = min(60, 166 // len(str(number)))
        out.append(label(48, y, number, size, "#f4faff", 700))
        out.append(label(171, y - 8, name, 26, "#c7daef"))
    out.append('<g clip-path="url(#plot)" stroke="#305678" stroke-width="1.5">')
    for j in range(5):
        y = 310 - 46 * j
        out.append(f'<path d="M449 {y}h1030" stroke-dasharray="4 9" opacity=".52"/>')
    for j in range(26):
        x = 425 + 41 * j
        out.append(f'<path d="M{x} 334l82-48m-82 0 82 48" opacity=".38"/>')
    out.append('</g>')
    peak = max(1, max(months.values()))
    for i, (month, count) in enumerate(months.items()):
        x = 500 + 83 * i
        out.append(tower(x, count, peak, i == 11))
        out.append(label(x, 364, month, 23, "#ffce77" if i == 11 else "#bbcee9", 500, "middle"))
    return "\n".join(out) + "\n</svg>"


if __name__ == "__main__":
    calendar = load_calendar()
    print(render(calendar, public_commits(*period(calendar))))
