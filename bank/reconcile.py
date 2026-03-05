from decimal import Decimal

from bank.bank import Bank


def unreconciled_accounts(bank: Bank) -> list[tuple[str, Decimal, Decimal]]:
    """Accounts whose stored balance differs from the sum of their ledger entries."""
    problems = []
    for account_id, account in bank.accounts.items():
        ledger_total = bank.ledger.total_for(account_id)
        if ledger_total != account.balance:
            problems.append((account_id, account.balance, ledger_total))
    return problems
