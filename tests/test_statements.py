from datetime import date
from decimal import Decimal

from bank.reconcile import unreconciled_accounts
from bank.statements import monthly_statement


def test_monthly_statement(bank):
    bank.deposit("CHK-1", date(2026, 3, 10), Decimal("250.00"))
    bank.withdraw("CHK-1", date(2026, 4, 2), Decimal("50.00"))
    statement = monthly_statement(bank, "CHK-1", 2026, 3)
    assert statement.opening_balance == Decimal("5000.00")
    assert statement.closing_balance == Decimal("5250.00")
    assert len(statement.entries) == 1
    assert "Closing balance" in statement.render()


def test_everything_reconciles(bank):
    bank.transfer("CHK-1", "SAV-1", date(2026, 3, 3), Decimal("100.00"))
    assert unreconciled_accounts(bank) == []
