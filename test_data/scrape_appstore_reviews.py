#!/usr/bin/env python3
"""Scrape App Store reviews and export to user_feedback format (user_id, timestamp, text)."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import urllib.parse
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl import Workbook

APP_SEARCH_URL = "https://itunes.apple.com/search?term={term}&entity=software&country={country}&limit=10"
REVIEWS_URL = (
    "https://itunes.apple.com/{country}/rss/customerreviews/"
    "page={page}/id={app_id}/sortby={sortby}/json"
)


def http_get_json(url: str) -> dict:
    result = subprocess.run(
        ["curl", "-sL", url],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def search_app_id(app_name: str, country: str = "cn") -> tuple[int, str]:
    encoded = urllib.parse.quote(app_name)
    url = APP_SEARCH_URL.format(term=encoded, country=country)
    data = http_get_json(url)

    results = data.get("results") or []
    if not results:
        raise ValueError(f"No App Store results for: {app_name}")

    for item in results:
        if item.get("trackName") == app_name:
            return int(item["trackId"]), item["trackName"]

    first = results[0]
    return int(first["trackId"]), first["trackName"]


def fetch_reviews(
    app_id: int,
    *,
    country: str = "cn",
    sortby: str = "mostrecent",
    max_pages: int = 3,
) -> list[dict]:
    reviews: list[dict] = []
    for page in range(1, max_pages + 1):
        url = REVIEWS_URL.format(
            country=country, page=page, app_id=app_id, sortby=sortby
        )
        try:
            data = http_get_json(url)
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            break

        entries = (data.get("feed") or {}).get("entry") or []
        if not isinstance(entries, list):
            entries = [entries]

        if not entries:
            break

        for entry in entries:
            author_uri = ((entry.get("author") or {}).get("uri") or {}).get("label", "")
            reviewer_id_match = re.search(r"/id(\d+)$", author_uri)
            reviewer_id = reviewer_id_match.group(1) if reviewer_id_match else author_uri

            title = ((entry.get("title") or {}).get("label") or "").strip()
            content = ((entry.get("content") or {}).get("label") or "").strip()
            updated = ((entry.get("updated") or {}).get("label") or "").strip()

            if title and content and title != content:
                text = f"{title}。{content}"
            else:
                text = content or title

            reviews.append(
                {
                    "reviewer_id": reviewer_id,
                    "timestamp": updated,
                    "text": text,
                }
            )

    return reviews


def make_user_id(reviewer_id: str, index: int) -> str:
    digest = hashlib.md5(f"{reviewer_id}:{index}".encode()).hexdigest()
    letter = chr(ord("a") + (int(digest[:2], 16) % 26))
    digits = str(int(digest[2:8], 16) % 1_000_000).zfill(6)
    return f"{letter}{digits}"


def format_timestamp(raw: str) -> str:
    if not raw:
        return datetime.now().strftime("%Y-%m-%d")
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return raw[:10]


def export_xlsx(rows: list[tuple[str, str, str]], output_path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(["user_id", "timestamp", "text"])
    for row in rows:
        ws.append(list(row))
    wb.save(output_path)


def scrape(
    app_name: str,
    limit: int = 20,
    output_path: Path | None = None,
    country: str = "cn",
) -> Path:
    app_id, track_name = search_app_id(app_name, country=country)
    reviews = fetch_reviews(app_id, country=country)

    if len(reviews) < limit:
        raise ValueError(
            f"Only fetched {len(reviews)} reviews for {track_name} (requested {limit})"
        )

    selected = reviews[:limit]
    rows: list[tuple[str, str, str]] = []
    for idx, review in enumerate(selected):
        rows.append(
            (
                make_user_id(review["reviewer_id"], idx),
                format_timestamp(review["timestamp"]),
                review["text"],
            )
        )

    if output_path is None:
        safe_name = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", track_name)
        output_path = Path(__file__).parent / f"user_feedback_{safe_name}_{limit}.xlsx"

    export_xlsx(rows, output_path)
    print(f"App: {track_name} (id={app_id})")
    print(f"Saved {len(rows)} reviews to {output_path}")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape App Store reviews to xlsx")
    parser.add_argument("app_name", help="App name to search on App Store")
    parser.add_argument("-n", "--limit", type=int, default=20, help="Number of reviews")
    parser.add_argument("-o", "--output", type=Path, help="Output xlsx path")
    parser.add_argument("--country", default="cn", help="App Store country code")
    args = parser.parse_args()

    scrape(args.app_name, limit=args.limit, output_path=args.output, country=args.country)


if __name__ == "__main__":
    main()
