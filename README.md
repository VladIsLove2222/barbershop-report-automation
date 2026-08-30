# Barbershop Reports Automation

Automates daily reporting for a barbershop: cuts shift close-out time from **~15 minutes to ~30 seconds**.

## What It Does

Closing a shift used to be a manual routine for the barbershop administrator: reviewing data in yclients, doing calculations, filling in several Excel files, composing a text report, and sending table screenshots to Telegram. The script does all of this automatically with a single run.

### Data Sources
- **yclients API** — revenue per stylist, appointments, add-on services, product sales, cash transactions
- **Local Excel files** — lateness log

### Output
- Plan vs. actual revenue, average check, lateness calculations
- Cash register update (accounting for expenses)
- Text shift report formatted for Telegram
- Table screenshots via Excel COM automation

## Tech Stack

- **Python 3.13**
- **requests** — yclients REST API
- **openpyxl** — Excel file handling
- **pywin32** — COM integration with MS Excel for screenshots
- **pyperclip / win32clipboard** — Windows clipboard
- **pytest** — unit tests
- **python-dotenv** — secrets management

## Architecture

```
barbershop_report/
├── config.py               # configuration: paths, mappings, templates
├── main.py                 # entry point
├── check_yclients.py       # API access check utility
├── src/
│   ├── data_models.py      # dataclasses (MasterStats, ShiftSummary)
│   ├── yclients_client.py  # yclients REST API client
│   ├── excel_writer.py     # writing to Excel files
│   ├── excel_screenshot.py # range screenshots via COM
│   └── report_formatter.py # text formatting for Telegram
└── tests/
    └── test_excel_writer.py
```

## Technical Decisions and Trade-offs

### Principle of least privilege
The API token requests read-only access to the required sections only (analytics, appointment log, inventory). No write access or transaction management rights.

### Name mapping
yclients and the internal Excel files use different name formats ("Last name First name" vs. "Short name"). The mapping lives in `config` for easy extension.

### Date handling in the log
Dates in one of the Excel files are stored in a non-standard text format (`12.апр`). A dedicated parser was built to support `datetime`, `date`, and the text format.

### Idempotency
The script can be run twice in the same day — monthly data is always pulled in full from the API, with no cumulative effects. Stylists with no appointments don't have their data overwritten.

## Installation

```bash
git clone https://github.com/VladIsLove2222/barbershop-report-automation.git
cd barbershop-report-automation
pip install -r requirements.txt
cp .env.example .env  # then fill in your tokens
```

In `config.py`, set:
- `BASE_DIR` — path to the folder with Excel files
- `MASTERS_PLAN` — per-employee plans
- `YCLIENTS_TO_EXCEL_NAMES` — name mapping

## Running

```bash
python check_yclients.py   # check API connectivity
python main.py              # close out the shift
pytest tests/               # unit tests
```

## Challenges

- The yclients API returns 403 with valid tokens if the system user isn't connected to the branch via the UI (undocumented behavior)
- The appointment status field `attendance` returns `1` for customers who showed up, not `2` as stated in the official documentation
- Encoding mismatches between Windows cmd (cp1251) and UTF-8 files
- Excel locks the file if it's open by a user — required handling `PermissionError`

## Testing

- Unit tests for `excel_writer` using temporary files and mocks via `pytest`
- Coverage: cash register updates, lateness calculation, date formatting
- Run with: `pytest tests/ -v`

## License

MIT
