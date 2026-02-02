from datetime import date
from decimal import Decimal

import pytest

from bank.errors import AccountFrozen, InsufficientFunds, UnknownAccount

D = date(2026, 1, 2)


def test_deposit_and_withdraw(bank):
    bank.withdraw("CHK-1", D, Decimal("1000.00"))
    assert bank.get("CHK-1").balance == Decimal("4000.00")


def test_transfer_moves_money(bank):
    bank.transfer("CHK-1", "SAV-1", D, Decimal("2500.00"))
    assert bank.get("CHK-1").balance == Decimal("2500.00")
    assert bank.get("SAV-1").balance == Decimal("2500.00")


@pytest.mark.parametrize("to_id, error", [("CHK-404", UnknownAccount), ("CHK-2", AccountFrozen)])
def test_failed_transfer_moves_no_money(bank, to_id, error):
    bank.freeze("CHK-2")
    with pytest.raises(error):
        bank.transfer("CHK-1", to_id, D, Decimal("500.00"))
    assert bank.get("CHK-1").balance == Decimal("5000.00")
    assert len(bank.ledger.entries) == 1


def test_insufficient_funds(bank):
    with pytest.raises(InsufficientFunds):
        bank.withdraw("CHK-1", D, Decimal("9999.00"))


def test_ledger_matches_balance(bank):
    bank.transfer("CHK-1", "SAV-1", D, Decimal("100.00"))
    for account_id, account in bank.accounts.items():
        assert bank.ledger.total_for(account_id) == account.balance


def test_balance_as_of(bank):
    bank.deposit("CHK-1", date(2026, 1, 5), Decimal("10.00"))
    assert bank.ledger.balance_as_of("CHK-1", date(2026, 1, 4)) == Decimal("5000.00")
    assert bank.ledger.balance_as_of("CHK-1", date(2026, 1, 5)) == Decimal("5010.00")


def test_posting_is_idempotent(bank):
    account = bank.get("SAV-1")
    assert bank.ledger.post(account, D, Decimal("1.00"), "interest", "INT-X") is True
    assert bank.ledger.post(account, D, Decimal("1.00"), "interest", "INT-X") is False
    assert account.balance == Decimal("1.00")
