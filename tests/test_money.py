from decimal import Decimal

from bank.money import parse_money, to_cents


def test_to_cents_rounds_to_two_places():
    assert to_cents(Decimal("10.004")) == Decimal("10.00")
    assert to_cents(Decimal("10.006")) == Decimal("10.01")


def test_parse_money():
    assert parse_money("12.5") == Decimal("12.50")
