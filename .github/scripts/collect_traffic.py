"""Archive aggregate GitHub repository traffic; never collect Skill user data."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
STATS = Path(os.environ.get("STATS_DIR", str(ROOT / "stats")))


def api(repo, path, token):
    req = Request(
        f"https://api.github.com/repos/{repo}{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2026-03-10",
            "User-Agent": "repository-traffic-statistics",
        },
    )
    try:
        with urlopen(req, timeout=30) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"GitHub API {path}: HTTP {error.code}") from None


def read_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def merge_daily(history, kind, response, today):
    """Replace overlapping UTC days, never sum overlapping rolling windows."""
    rows = response[kind]
    for row in rows:
        day = row["timestamp"][:10]
        # Keep completed UTC days only; the current day is still changing.
        if day >= today:
            continue
        count = int(row["count"])
        uniques = int(row["uniques"])
        if count < 0 or not 0 <= uniques <= count:
            raise ValueError(f"Invalid {kind} counts for {day}")
        history.setdefault(day, {})[kind] = {"count": count, "daily_uniques": uniques}


def badge(kind, history, sampled):
    label = {"clones": "Clones (recorded)", "views": "Views (recorded)"}[kind]
    total = sum(row[kind]["count"] for row in history.values() if kind in row)
    return {"schemaVersion": 1, "label": label,
            "message": str(total) if sampled else "pending",
            "color": "blue" if kind == "clones" else "blueviolet"}


def collect():
    repo = os.environ["GITHUB_REPOSITORY"]
    traffic_token = os.environ.get("TRAFFIC_TOKEN", "")
    if not traffic_token:
        raise SystemExit("Configure the repository Actions secret TRAFFIC_TOKEN first.")
    token = os.environ["GITHUB_TOKEN"]
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    history = read_json(STATS / "traffic-daily.json", {})
    snapshots = read_json(STATS / "repository-daily.json", {})
    # Fetch both endpoints before writing, so failure cannot publish invented zeros.
    traffic = {kind: api(repo, f"/traffic/{kind}?per=day", traffic_token)
               for kind in ("clones", "views")}
    metadata = api(repo, "", token)
    assets = {}
    page = 1
    while True:
        releases = api(repo, f"/releases?per_page=100&page={page}", token)
        for release in releases:
            if release.get("draft"):
                continue
            for asset in release.get("assets", []):
                assets[str(asset["id"])] = {"tag": release["tag_name"],
                    "name": asset["name"], "downloads": int(asset["download_count"])}
        if len(releases) < 100:
            break
        page += 1
    for kind, response in traffic.items():
        merge_daily(history, kind, response, today)
    snapshots[today] = {
        "captured_at_utc": now.isoformat(timespec="seconds"),
        "stars": int(metadata["stargazers_count"]),
        "forks": int(metadata["forks_count"]),
        "release_downloads_current_assets": sum(a["downloads"] for a in assets.values()),
        "release_assets": assets,
        "rolling_14_day": {kind: {"count": int(response["count"]),
                                  "uniques": int(response["uniques"])}
                           for kind, response in traffic.items()},
    }
    STATS.mkdir(exist_ok=True)
    write_json(STATS / "traffic-daily.json", history)
    write_json(STATS / "repository-daily.json", snapshots)
    for kind in traffic:
        write_json(STATS / f"{kind}-badge.json", badge(kind, history, True))
    print("Saved aggregate repository statistics; no personal data collected.")


if __name__ == "__main__":
    collect()
