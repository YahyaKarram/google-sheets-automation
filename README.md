# google-sheets-automation

Keeps a Google Sheet of leads in sync with a fresh export: new companies get
appended, changed contact addresses get updated, unchanged rows are skipped. It
prints the full plan before it writes anything.

> **Demonstration project.** The sample sheet and export in `data/` are
> synthetic. The Google Sheets API path is implemented but needs your own
> credentials; the offline dry run needs nothing.

## Overview

- Reads the current sheet as a CSV snapshot and a new export
- Matches rows on the `domain` column
- Plans three actions: append, update, skip
- Default mode is a dry run that prints the plan and writes nothing
- `--apply` pushes the plan through the Google Sheets API v4
- `apps_script/Code.gs` shows the other direction: a small Apps Script webhook
  that appends rows posted as JSON

## Installation

```bash
git clone https://github.com/YahyaKarram/google-sheets-automation.git
cd google-sheets-automation
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

The API path needs a Google Cloud service account with the Sheets API enabled
and the sheet shared with the service account address:

1. Create a service account in Google Cloud, enable the Google Sheets API.
2. Download the JSON key as `credentials.json` next to the script (it is in
   `.gitignore`; never commit it).
3. Share the target spreadsheet with the service account email, as Editor.

## Usage

Dry run (works offline, no credentials):

```bash
python3 sync_sheet.py --sheet data/sheet_snapshot.csv --new data/new_leads.csv
```

Apply:

```bash
python3 sync_sheet.py --sheet data/sheet_snapshot.csv --new data/new_leads.csv \
    --apply --spreadsheet-id <spreadsheet-id> --worksheet Leads
```

## Example output

```
$ python3 sync_sheet.py --sheet data/sheet_snapshot.csv --new data/new_leads.csv
sheet rows: 4 | export rows: 5
would append: 2
  + Bergmann Umwelttechnik (bergmann-umwelt.ch)
  + Atlas Robotics (atlas-robotics.ma)
would update: 1
  ~ Kern Precision: email k.kern@example.de -> info@example.de
unchanged: 2

dry run, nothing written. Add --apply to push these changes.
```

## Dependencies

- Python 3.9+
- `google-api-python-client`, `google-auth` (only for `--apply`)

## License

MIT, see `LICENSE`.
