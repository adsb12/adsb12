"""Archive daily GitHub views."""
import csv
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

REPOSITORIES = {
    "After-work-java": "퇴근 토끼",
    "PixelWorkshop-project": "픽셀작업소",
    "doran-project": "도란",
    "java-react-demo": "Java + React",
}
HISTORY = Path("traffic/daily.csv")
FIELDS = ("date", "repository", "unique_visitors", "views")


def fetch_rows(repository, token, today):
    request = Request(
        f"https://api.github.com/repos/adsb12/{repository}/traffic/views?per=day",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urlopen(request, timeout=30) as response:
        daily = json.load(response)["views"]
    counts = {item["timestamp"][:10]: item for item in daily}
    rows = []
    # Skip today and the oldest UTC day, which may be only partly covered.
    for ago in range(1, 14):
        day = (today - timedelta(days=ago)).isoformat()
        item = counts.get(day, {"uniques": 0, "count": 0})
        rows.append({
            "date": day,
            "repository": repository,
            "unique_visitors": str(item["uniques"]),
            "views": str(item["count"]),
        })
    return rows


def main():
    token = os.environ.get("TRAFFIC_READ_TOKEN")
    if not token:
        raise SystemExit("Set the TRAFFIC_READ_TOKEN Actions repository secret.")
    today = datetime.now(UTC).date()
    history = {}
    if HISTORY.exists():
        with HISTORY.open(newline="", encoding="utf-8") as source:
            history = {(row["date"], row["repository"]): row for row in csv.DictReader(source)}
    for repository in REPOSITORIES:
        for row in fetch_rows(repository, token, today):
            history[(row["date"], repository)] = row

    HISTORY.parent.mkdir(exist_ok=True)
    with HISTORY.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(history[key] for key in sorted(history))


if __name__ == "__main__":
    main()
