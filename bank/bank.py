from datetime import date
from decimal import Decimal
from itertools import count

from bank.errors import AccountFrozen, BankError, InsufficientFunds, UnknownAccount
from bank.ledger import Ledger
from bank.models import CHECKING, SAVINGS, Account


class Bank:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.ledger = Ledger()
        self._refs = count(1)

    def open_account(self, account_id: str, owner: str, kind: str) -> Account:
        if kind not in (CHECKING, SAVINGS):
            raise BankError(f"unknown account kind {kind!r}")
        if account_id in self.accounts:
            raise BankError(f"account {account_id} already exists")
        account = Account(account_id, owner, kind)
        self.accounts[account_id] = account
        return account

    def get(self, account_id: str) -> Account:
        try:
            return self.accounts[account_id]
        except KeyError:
            raise UnknownAccount(account_id) from None

    def accounts_of_kind(self, kind: str) -> list[Account]:
        return [a for a in self.accounts.values() if a.kind == kind]

    def deposit(self, account_id: str, day: date, amount: Decimal) -> None:
        self._require_positive(amount)
        account = self.get(account_id)
        self._require_active(account)
        self.ledger.post(account, day, amount, "deposit", f"DEP-{next(self._refs)}")

    def withdraw(self, account_id: str, day: date, amount: Decimal) -> None:
        self._require_positive(amount)
        account = self.get(account_id)
        self._require_active(account)
        self._require_funds(account, amount)
        self.ledger.post(account, day, -amount, "withdrawal", f"WDR-{next(self._refs)}")

    def transfer(self, from_id: str, to_id: str, day: date, amount: Decimal) -> None:
        self._require_positive(amount)
        source = self.get(from_id)
        destination = self.get(to_id)
        self._require_active(source)
        self._require_active(destination)
        self._require_funds(source, amount)
        ref = next(self._refs)
        self.ledger.post(source, day, -amount, "transfer", f"TRF-{ref}-OUT")
        self.ledger.post(destination, day, amount, "transfer", f"TRF-{ref}-IN")

    def freeze(self, account_id: str) -> None:
        self.get(account_id).frozen = True

    @staticmethod
    def _require_positive(amount: Decimal) -> None:
        if amount <= 0:
            raise ValueError("amount must be positive")

    @staticmethod
    def _require_active(account: Account) -> None:
        if account.frozen:
            raise AccountFrozen(account.account_id)

    @staticmethod
    def _require_funds(account: Account, amount: Decimal) -> None:
        if account.balance < amount:
            raise InsufficientFunds(f"{account.account_id} has {account.balance}")
