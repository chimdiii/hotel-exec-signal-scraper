"""
Hotel Executive Signal Scraper
------------------------------
Finds public news mentions of hotel executives (GMs, MDs, owners) at
independent Nigerian/West African hotels and normalizes them into
enrichment-ready records.

Why this exists:
Standard GTM data tools (Clearbit, Apollo, ZoomInfo, etc.) assume decent
public data coverage. Independent hotels in Nigeria mostly don't have that:
no press pages, thin LinkedIn presence, no funding announcements. But local
news outlets do cover hospitality-sector people occasionally (openings,
awards, hotel association events, interviews). This script turns that thin,
scattered signal into a structured feed that can trigger outreach.

Usage:
    python scraper.py --input data/targets.csv --output data/signals.csv

Requires:
    NEWSAPI_KEY environment variable (https://newsapi.org - free tier works
    for this volume). Swap `fetch_mentions` for any other news API without
    touching the rest of the pipeline.
"""

import argparse
import csv
import os
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

import requests

NEWSAPI_URL = "https://newsapi.org/v2/everything"
LOOKBACK_DAYS = 30
REQUEST_PAUSE_SECONDS = 1.2  # stay under free-tier rate limits


@dataclass
class Target:
    hotel_name: str
    executive_name: str
    role: str  # e.g. "GM", "MD", "Owner"


@dataclass
class Signal:
    hotel_name: str
    executive_name: str
    role: str
    article_title: str
    article_url: str
    published_at: str
    source: str


def load_targets(path: str) -> list[Target]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [
            Target(
                hotel_name=row["hotel_name"].strip(),
                executive_name=row["executive_name"].strip(),
                role=row.get("role", "").strip(),
            )
            for row in reader
        ]


def fetch_mentions(target: Target, api_key: str) -> list[dict]:
    """Query the news API for recent mentions of one executive."""
    since = (datetime.utcnow() - timedelta(days=LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    params = {
        "q": f'"{target.executive_name}"',
        "from": since,
        "language": "en",
        "sortBy": "publishedAt",
        "apiKey": api_key,
    }
    resp = requests.get(NEWSAPI_URL, params=params, timeout=15)
    resp.raise_for_status()
    return resp.json().get("articles", [])


def is_relevant(article: dict, target: Target) -> bool:
    """Cheap relevance filter: hotel name or a hospitality keyword should
    appear alongside the executive's name so we don't pull unrelated
    namesakes into the pipeline."""
    text = f"{article.get('title', '')} {article.get('description', '')}".lower()
    hospitality_terms = ["hotel", "hospitality", "resort", "guest", "tourism"]
    return target.hotel_name.lower() in text or any(t in text for t in hospitality_terms)


def run(input_path: str, output_path: str) -> None:
    api_key = os.environ.get("NEWSAPI_KEY")
    if not api_key:
        raise SystemExit("Set NEWSAPI_KEY in your environment before running.")

    targets = load_targets(input_path)
    signals: list[Signal] = []

    for target in targets:
        try:
            articles = fetch_mentions(target, api_key)
        except requests.RequestException as e:
            print(f"[skip] {target.executive_name}: {e}")
            continue

        for article in articles:
            if not is_relevant(article, target):
                continue
            signals.append(
                Signal(
                    hotel_name=target.hotel_name,
                    executive_name=target.executive_name,
                    role=target.role,
                    article_title=article.get("title", ""),
                    article_url=article.get("url", ""),
                    published_at=article.get("publishedAt", ""),
                    source=article.get("source", {}).get("name", ""),
                )
            )

        time.sleep(REQUEST_PAUSE_SECONDS)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(signals[0]).keys()) if signals else
                                 ["hotel_name", "executive_name", "role", "article_title",
                                  "article_url", "published_at", "source"])
        writer.writeheader()
        for s in signals:
            writer.writerow(asdict(s))

    print(f"Found {len(signals)} signal(s) across {len(targets)} target(s). Written to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/targets.csv")
    parser.add_argument("--output", default="data/signals.csv")
    args = parser.parse_args()
    run(args.input, args.output)
