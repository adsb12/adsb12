"""Turn daily snapshots of the profile views badge into a seven-day chart."""
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

COUNTER = "https://komarev.com/ghpvc/?username=adsb12&label=Profile%20views&color=238636&style=flat-square"
HISTORY = Path("traffic/profile-views.json")
CHART = Path("assets/profile-views.svg")
GREEN = "#3fb950"


def read_counter():
    request = Request(COUNTER, headers={"User-Agent": "adsb12-profile-views/1.0"})
    with urlopen(request, timeout=25) as response:
        badge = ElementTree.fromstring(response.read(65536))
    for element in reversed(list(badge.iter())):
        if element.tag.rsplit("}", 1)[-1] != "text":
            continue
        label = "".join(element.itertext()).strip()
        if re.fullmatch(r"[0-9][0-9, .\u00a0]*", label):
            return int(re.sub(r"[^0-9]", "", label))
    raise ValueError("The profile badge did not contain a numeric counter.")


def daily_points(history, today):
    points = []
    for days_ago in range(6, -1, -1):
        day = today - timedelta(days=days_ago)
        first = history.get((day - timedelta(days=1)).isoformat())
        last = history.get(day.isoformat())
        # Fetching the badge can itself register a hit, so discount one per interval.
        value = max(0, last - first - 1) if first is not None and last is not None and last >= first else None
        points.append((day.strftime("%m/%d"), value))
    return points


def render(points):
    width, height = 680, 220
    left, right, top, bottom = 66, 622, 52, 168
    values = [value for _, value in points if value is not None]
    scale = max(4, ((max(values, default=0) + 3) // 4) * 4)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">최근 7일 프로필 조회수 추정</title>',
        '<desc id="desc">' + ", ".join(f"{day}: {value if value is not None else '집계 대기'}" for day, value in points) + '</desc>',
        '<rect x="1" y="1" width="678" height="218" rx="15" fill="#0d1117" stroke="#30363d"/>',
        '<g font-family="system-ui, sans-serif">',
        '<text x="28" y="30" fill="#e6edf3" font-size="16" font-weight="600">일일 프로필 조회수 (추정)</text>',
    ]
    for tick in range(5):
        y = bottom - tick * (bottom - top) / 4
        svg.append(f'<path d="M {left} {y:g} H {right}" stroke="#30363d"/>')
        svg.append(f'<text x="51" y="{y+4:g}" fill="#9da7b3" font-size="11" text-anchor="end">{tick * scale // 4}</text>')
    previous = None
    for index, (label, value) in enumerate(points):
        x = left + index * (right - left) / 6
        svg.append(f'<text x="{x:g}" y="193" fill="#9da7b3" font-size="11" text-anchor="middle">{label}</text>')
        if value is None:
            previous = None
            continue
        y = bottom - (bottom - top) * value / scale
        if previous is not None:
            x0, y0 = previous
            svg.append(f'<path d="M {x0:g} {y0:g} L {x:g} {y:g}" fill="none" stroke="{GREEN}" stroke-width="2.5"/>')
        svg.append(f'<circle cx="{x:g}" cy="{y:g}" r="4" fill="{GREEN}"><title>{label}: {value}회</title></circle>')
        previous = (x, y)
    if not values:
        svg.append('<text x="340" y="112" fill="#c9d1d9" font-size="13" text-anchor="middle">첫 비교값을 수집 중입니다</text>')
    return "\n".join(svg + ["</g>", "</svg>", ""])


def main():
    today = datetime.now(UTC).date()
    history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else {}
    day = today.isoformat()
    if day not in history:
        history[day] = read_counter()
        HISTORY.write_text(json.dumps(history, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    CHART.write_text(render(daily_points(history, today)), encoding="utf-8")


if __name__ == "__main__":
    main()
