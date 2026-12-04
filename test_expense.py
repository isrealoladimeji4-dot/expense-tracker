import argparse

import pytest

from expense import connect, fetch, money, parse_amount


def test_parse_amount():
    assert parse_amount("2500.50") == 250050


@pytest.mark.parametrize("bad", ["-5", "0", "abc", "1.234"])
def test_parse_amount_rejects_bad_input(bad):
    with pytest.raises(argparse.ArgumentTypeError):
        parse_amount(bad)


def test_money():
    assert money(250050) == "₦2,500.50"


def test_year_filter():
    conn = connect(":memory:")
    conn.execute(
        "INSERT INTO expenses (amount_kobo, category, spent_on) "
        "VALUES (100, 'food', '2025-12-01'), (200, 'food', '2026-12-01')"
    )
    rows = fetch(conn, month=12, year=2026)
    assert [row[3] for row in rows] == [200]
    conn.close()
