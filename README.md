# Expense Tracker

A command-line expense tracker built with Python and SQLite.

## Features

- Add, list, delete and summarize expenses
- Filter by month and year
- Export to CSV

## Usage

```bash
python expense.py add 2500 -c food -n "lunch"
python expense.py list --month 12 --year 2026
python expense.py summary
python expense.py delete 1
python expense.py export report.csv
```

## Tests

```bash
pip install pytest
python -m pytest -v
```
