"""Render the profile card from public data. Run from the repository root."""

import json
from collections import Counter
from datetime import date, timedelta
from html import escape
from pathlib import Path
from urllib.request import urlopen


def fetch(url):
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def languages():
    counts = Counter()
    page = 1
    while True:
        repos = fetch(f"https://api.github.com/users/Adamouization/repos?per_page=100&page={page}")
        counts.update(r["language"] for r in repos if r["language"] and not r["fork"])
        if len(repos) < 100:
            break
        page += 1
    return "  ·  ".join(f"{name} {count}" for name, count in counts.most_common(4))


def render(days, languages):
    end = date.fromisoformat(days[-1]["date"])
    if len(days) != 364 or any(
        day["date"] != (end - timedelta(days=i)).isoformat()
        for i, day in enumerate(reversed(days))
    ):
        raise ValueError("Expected 52 consecutive weeks of contribution data")

    counts = [day["count"] for day in days]
    streak = best = 0
    for count in counts:
        streak = streak + 1 if count else 0
        best = max(best, streak)

    weeks = [sum(counts[i:i + 7]) for i in range(0, 364, 7)]
    peak = max(weeks) or 1
    bars = []
    for i, count in enumerate(weeks):
        height = max(2, round(68 * count / peak))
        bars.append(f'<rect x="{24 + i * 13}" y="{164 - height}" width="10" '
                    f'height="{height}" rx="2"><title>{count} contributions</title></rect>')

    chart = "\n      ".join(bars)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="720" height="264" viewBox="0 0 720 264">
  <title>52 weeks ending {end}: {sum(counts)} contributions, current streak {streak}d, best streak {best}d</title>
  <rect width="720" height="264" rx="14" fill="#0d1117"/>
  <g font-family="monospace" font-size="18" fill="#b6c6ce">
    <text x="24" y="35">Contributions</text>
    <text x="264" y="35">Current streak</text>
    <text x="504" y="35">Best streak</text>
    <g font-size="30" fill="#43e399" font-weight="bold">
      <text x="24" y="73">{sum(counts):,}</text>
      <text x="264" y="73">{streak}d</text>
      <text x="504" y="73">{best}d</text>
    </g>
    <g fill="#32c78a">
      {chart}
    </g>
    <text x="24" y="190">52 weeks</text>
    <text x="696" y="190" text-anchor="end">through {end}</text>
    <path d="M24 207H696" stroke="#30363d"/>
    <text x="24" y="240">Repos: <tspan fill="#43e399">{escape(languages)}</tspan></text>
  </g>
</svg>
"""


if __name__ == "__main__":
    calendar = fetch("https://github-contributions-api.jogruber.de/v4/Adamouization?y=last")
    card = render(calendar["contributions"][-364:], languages())
    target = Path("assets/generated/activity.svg")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(card, encoding="utf-8")
