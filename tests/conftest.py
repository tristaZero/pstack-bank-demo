from datetime import date
from decimal import Decimal

import pytest

from bank.bank import Bank
from bank.models import CHECKING, SAVINGS


@pytest.fixture
def bank():
    b = Bank()
    b.open_account("CHK-1", "Alice", CHECKING)
    b.open_account("SAV-1", "Alice", SAVINGS)
    b.open_account("CHK-2", "Bob", CHECKING)
    b.deposit("CHK-1", date(2026, 1, 1), Decimal("5000.00"))
    return b
