#!/usr/bin/env python3
"""Keep a Google Sheet of leads in sync with a fresh export.

Two modes:
  dry run (default)  works offline: compares the local sheet snapshot with the
                     new export and prints exactly what it would change.
  --apply            pushes the changes through the Google Sheets API. Needs
                     credentials, see README.

Demonstration project for portfolio purposes. Sample data is synthetic.

Usage:
    python3 sync_sheet.py --sheet data/sheet_snapshot.csv --new data/new_leads.csv
    python3 sync_sheet.py --sheet data/sheet_snapshot.csv --new data/new_leads.csv \
        --apply --spreadsheet-id <id> --worksheet Leads
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

KEY_COLUMN = "domain"
COLUMNS = ["company", "domain", "country", "contact_email", "status", "owner", "last_touch"]


def read_csv(path: str) -> list[dict]:
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def index_by_key(rows: list[dict]) -> dict[str, dict]:
    return {row[KEY_COLUMN].strip().lower(): row for row in rows if row.get(KEY_COLUMN)}


def plan_changes(sheet_rows: list[dict], new_rows: list[dict]) -> dict:
    existing = index_by_key(sheet_rows)
    to_append: list[dict] = []
    to_update: list[tuple[dict, dict]] = []
    skipped: list[dict] = []

    for row in new_rows:
        key = (row.get(KEY_COLUMN) or "").strip().lower()
        if not key:
            skipped.append(row)
            continue
        if key not in existing:
            to_append.append({**row, "status": row.get("status") or "new"})
            continue
        current = existing[key]
        if (current.get("contact_email") or "").lower() == (row.get("contact_email") or "").lower():
            skipped.append(row)
        else:
            to_update.append((current, row))

    return {"append": to_append, "update": to_update, "skip": skipped}


def apply_changes(spreadsheet_id: str, worksheet: str, plan: dict) -> None:
    """Push the plan through the Sheets API. Imported lazily on purpose."""
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build

    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_file("credentials.json", scopes=scopes)
    service = build("sheets", "v4", credentials=creds)
    values = service.spreadsheets().values()

    if plan["append"]:
        values.append(
            spreadsheetId=spreadsheet_id,
            range=f"{worksheet}!A1",
            valueInputOption="USER_ENTERED",
            body={"values": [[row.get(col, "") for col in COLUMNS] for row in plan["append"]]},
        ).execute()

    if plan["update"]:
        current = values.get(spreadsheetId=spreadsheet_id, range=f"{worksheet}!A1:G10000").execute()
        rows = current.get("values", [])
        header = rows[0] if rows else COLUMNS
        key_index = header.index(KEY_COLUMN)
        for existing, incoming in plan["update"]:
            for offset, line in enumerate(rows[1:], start=2):
                if line[key_index].strip().lower() == existing[KEY_COLUMN].strip().lower():
                    body = {"values": [[incoming.get(col, existing.get(col, "")) for col in COLUMNS]]}
                    values.update(
                        spreadsheetId=spreadsheet_id,
                        range=f"{worksheet}!A{offset}:G{offset}",
                        valueInputOption="USER_ENTERED",
                        body=body,
                    ).execute()
                    break


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync a lead sheet with a new export.")
    parser.add_argument("--sheet", default="data/sheet_snapshot.csv")
    parser.add_argument("--new", default="data/new_leads.csv")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--spreadsheet-id")
    parser.add_argument("--worksheet", default="Leads")
    args = parser.parse_args()

    sheet_rows = read_csv(args.sheet)
    new_rows = read_csv(args.new)
    plan = plan_changes(sheet_rows, new_rows)

    print(f"sheet rows: {len(sheet_rows)} | export rows: {len(new_rows)}")
    print(f"would append: {len(plan['append'])}")
    for row in plan["append"]:
        print(f"  + {row['company']} ({row['domain']})")
    print(f"would update: {len(plan['update'])}")
    for existing, incoming in plan["update"]:
        print(f"  ~ {existing['company']}: email {existing.get('contact_email') or '-'} -> {incoming['contact_email']}")
    print(f"unchanged: {len(plan['skip'])}")

    if not args.apply:
        print("\ndry run, nothing written. Add --apply to push these changes.")
        return 0

    if not args.spreadsheet_id:
        print("\n--apply needs --spreadsheet-id", file=sys.stderr)
        return 1
    apply_changes(args.spreadsheet_id, args.worksheet, plan)
    print("\napplied to Google Sheets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
