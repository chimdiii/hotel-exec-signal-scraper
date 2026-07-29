# Hotel Executive Signal Scraper

A small pipeline that turns thin, scattered news coverage of hotel executives
into structured, enrichment-ready leads for Clay. Built to solve a real gap
in prospecting into independent hotels across Nigeria and West Africa for
[StayOS](https://github.com), a QR-based guest experience platform.

## The problem

Most GTM tooling (Clearbit, Apollo, ZoomInfo, LinkedIn Sales Nav) assumes a
baseline level of public data: company pages, press releases, funding news,
active LinkedIn profiles. Independent hotels in Nigeria mostly don't have
that. A 60-150 room hotel owned by a family or a small group often has no
website worth scraping, no press page, and a GM or MD who isn't posting
publicly. Standard enrichment waterfalls return empty on this segment, not
because the leads don't matter, but because the data tools were built for a
different market.

What *does* exist: local news outlets, hospitality trade press, and event
coverage occasionally mention hotel executives, usually around openings,
awards, hospitality association events, or short interviews. That signal is
real but scattered across sources with no structure, no timestamps you can
act on, and no way to route it into a sales workflow.

## The approach

1. **Seed a target list** — hotel name + known executive name + role,
   sourced manually or from an earlier enrichment pass.
2. **Scrape recent mentions** (`scraper.py`) — query a news API for each
   executive by name, filter out namesake noise by checking for hospitality
   context in the article, and normalize hits into a flat CSV: hotel,
   executive, role, article title, url, date, source.
3. **Push into Google Sheets** (`push_to_sheets.py`) — append each row to a
   Google Sheet via a service account. From there, the sheet feeds a Clay
   table through Clay's native Google Sheets source, so a "this person was
   mentioned in the news" event becomes a live row Clay's enrichment
   waterfall can run against (email finder, LinkedIn match, phone lookup)
   and a trigger for outreach sequencing.

This is the second stage of a two stage enrichment pipeline: stage one is
manual/seed research on which hotels and people to target, stage two is this
scraper keeping those records fresh and surfacing a natural reason to reach
out ("saw you were mentioned in [outlet] re: [event]") instead of a cold,
context free email.

## Architecture

```
targets.csv → scraper.py → signals.csv → push_to_sheets.py → Google Sheet → Clay (Sheets source) → outreach sequence
                  │
                  └─ news API (swappable; NewsAPI.org used here)
```

## Setup

```bash
pip install -r requirements.txt
export NEWSAPI_KEY=your_key_here
export GOOGLE_SERVICE_ACCOUNT_FILE=service_account.json
export SHEET_ID=your_google_sheet_id_here
```

Google Sheets auth, one-time setup:

1. Create a project in Google Cloud Console, enable the "Google Sheets API".
2. Create a service account, generate a JSON key, save it as
   `service_account.json` (already in `.gitignore`, never commit it).
3. Open your target Google Sheet, share it with the service account's
   email (the `client_email` field in the JSON key) with Editor access.
4. Copy the Sheet ID from the sheet's URL
   (`https://docs.google.com/spreadsheets/d/<SHEET_ID>/edit`).

## Run

```bash
python src/scraper.py --input examples/targets.csv --output data/signals.csv
python src/push_to_sheets.py --input data/signals.csv
```

## Notes and limitations

- Relevance filtering is intentionally simple (keyword match) rather than
  ML based. At this volume, a human still reviews signals before outreach,
  so precision matters less than not missing anything.
- News API free tiers cap request volume and lookback window, which is why
  the script paces requests and defaults to a 30 day window.
- This is a workaround for a data sparse market, not a replacement for
  proper enrichment tooling once one exists for this segment. The goal was
  to get a working signal source live quickly, not to build the most
  sophisticated version possible.
- Executive names and hotels in `examples/targets.csv` are placeholders,
  not real leads.

## Why this matters for GTM engineering

The core GTM engineering skill this demonstrates isn't the scraping itself,
it's recognizing that a standard tool (Clay's enrichment waterfall) fails
silently on an entire market segment, diagnosing *why* it fails (data
sparsity, not tool misconfiguration), and building the smallest piece of
custom infrastructure that unblocks the workflow without over-engineering
a solution the segment doesn't need yet.
