#!/usr/bin/env python3
"""A simple command-line expense tracker."""

import argparse
import csv
import os
import sqlite3
from datetime import date
from decimal import Decimal, InvalidOperation

DB_PATH = os.environ.get("EXPENSE_DB", "expenses.db")


def connect(path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount_kobo INTEGER NOT NULL,
            category TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            spent_on TEXT NOT NULL
        )"""
    )
    return conn


def parse_amount(text: str) -> int:
    """Convert '2500.50' to kobo, avoiding float rounding errors."""
    try:
        value = Decimal(text)
        if not value.is_finite() or value <= 0 or value.as_tuple().exponent < -2:
            raise ValueError
    except (InvalidOperation, ValueError):
        raise argparse.ArgumentTypeError(f"invalid amount: {text}")
    return int(value * 100)


def parse_date(text: str) -> str:
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(f"use YYYY-MM-DD, got: {text}")


def money(kobo: int) -> str:
    return f"₦{kobo // 100:,}.{kobo % 100:02d}"


def fetch(conn, month=None, year=None):
    query = "SELECT id, spent_on, category, amount_kobo, note FROM expenses"
    conditions = []
    params = []
    if month:
        conditions.append("CAST(strftime('%m', spent_on) AS INTEGER) = ?")
        params.append(month)
    if year:
        conditions.append("CAST(strftime('%Y', spent_on) AS INTEGER) = ?")
        params.append(year)
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    return conn.execute(query + " ORDER BY spent_on, id", params).fetchall()


def add(conn, args):
    with conn:
        cur = conn.execute(
            "INSERT INTO expenses (amount_kobo, category, note, spent_on) "
            "VALUES (?, ?, ?, ?)",
            (args.amount, args.category.lower(), args.note, args.date),
        )
    print(f"Added #{cur.lastrowid}: {money(args.amount)} ({args.category})")


def list_expenses(conn, args):
    rows = fetch(conn, args.month, args.year)
    if not rows:
        print("No expenses found.")
        return
    for id_, day, category, kobo, note in rows:
        print(f"{id_:>4}  {day}  {category:<12} {money(kobo):>14}  {note}")


def summary(conn, args):
    totals = {}
    for _, _, category, kobo, _ in fetch(conn, args.month, args.year):
        totals[category] = totals.get(category, 0) + kobo
    if not totals:
        print("No expenses found.")
        return
    for category, kobo in sorted(totals.items(), key=lambda t: -t[1]):
        print(f"{category:<12} {money(kobo):>14}")
    print(f"{'TOTAL':<12} {money(sum(totals.values())):>14}")


def delete(conn, args):
    with conn:
        cur = conn.execute("DELETE FROM expenses WHERE id = ?", (args.id,))
    print("Deleted." if cur.rowcount else f"No expense with id {args.id}.")


def export(conn, args):
    rows = fetch(conn)
    with open(args.file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "date", "category", "amount", "note"])
        for id_, day, category, kobo, note in rows:
            writer.writerow([id_, day, category, f"{kobo // 100}.{kobo % 100:02d}", note])
    print(f"Exported {len(rows)} expenses to {args.file}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="expense", description="Track your spending.")
    sub = parser.add_subparsers(required=True)

    p = sub.add_parser("add", help="add an expense")
    p.add_argument("amount", type=parse_amount)
    p.add_argument("--category", "-c", default="other")
    p.add_argument("--note", "-n", default="")
    p.add_argument("--date", type=parse_date, default=date.today().isoformat())
    p.set_defaults(func=add)

    for name, func in (("list", list_expenses), ("summary", summary)):
        p = sub.add_parser(name, help=f"{name} expenses")
        p.add_argument("--month", type=int, choices=range(1, 13), metavar="1-12")
        p.add_argument("--year", type=int)
        p.set_defaults(func=func)

    p = sub.add_parser("delete", help="delete an expense")
    p.add_argument("id", type=int)
    p.set_defaults(func=delete)

    p = sub.add_parser("export", help="export to CSV")
    p.add_argument("file")
    p.set_defaults(func=export)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    conn = connect()
    try:
        args.func(conn, args)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
