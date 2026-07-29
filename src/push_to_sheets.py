"""
Push signals into a Google Sheet.

Appends each row from the signals CSV (produced by scraper.py) to a target
Google Sheet, one row per hotel-executive mention. From there the sheet can
feed a Clay table via Clay's native Google Sheets source, or just be worked
directly for outreach.

Auth:
    Uses a Google Cloud service account. Steps:
    1. Create a project at console.cloud.google.com, enable the
       "Google Sheets API".
    2. Create a service account, generate a JSON key, save it locally
       (e.g. service_account.json). Do not commit this file.
    3. Open your target Google Sheet and share it with the service
       account's email address (found in the JSON key as "client_email"),
       giving it Editor access.
    4. Set GOOGLE_SERVICE_ACCOUNT_FILE and SHEET_ID env vars (see below).

Usage:
    python push_to_sheets.py --input data/signals.csv
"""

import argparse
import csv
import os

import gspread
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
WORKSHEET_NAME = "signals"


def get_worksheet(service_account_file: str, sheet_id: str):
    creds = Credentials.from_service_account_file(service_account_file, scopes=SCOPES)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(sheet_id)
    try:
        return sheet.worksheet(WORKSHEET_NAME)
    except gspread.WorksheetNotFound:
        return sheet.add_worksheet(title=WORKSHEET_NAME, rows=1000, cols=10)


def push(input_path: str, service_account_file: str, sheet_id: str) -> None:
    with open(input_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("No signals to push.")
        return

    worksheet = get_worksheet(service_account_file, sheet_id)

    # Write header only if the sheet is currently empty.
    if not worksheet.get_all_values():
        worksheet.append_row(list(rows[0].keys()))

    for row in rows:
        worksheet.append_row(list(row.values()))

    print(f"Pushed {len(rows)} row(s) to Google Sheet.")


if __name__ == "__main__":
    service_account_file = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE")
    sheet_id = os.environ.get("SHEET_ID")
    if not service_account_file or not sheet_id:
        raise SystemExit(
            "Set GOOGLE_SERVICE_ACCOUNT_FILE and SHEET_ID in your environment before running."
        )

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/signals.csv")
    args = parser.parse_args()
    push(args.input, service_account_file, sheet_id)
