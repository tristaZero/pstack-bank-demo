# Open issues

## March savings interest doesn't match the rate sheet (finance, high priority)

From: Finance

We reconciled March savings interest against the published rate sheet,
applied to each account's actual daily closing balances. The figures do not
match.

- Rate sheet says we should have paid **5,557.27** in total across the 20
  savings accounts. We actually paid **5,725.78**.
- Nearly every savings account was paid more than it should have been.
- One account, SAV-07, was paid **less** than it should have been. Nobody can
  explain that one.

Three examples (rate sheet figure vs. amount actually posted on 31 March):

| Account | Rate sheet | Paid  |
|---------|-----------:|------:|
| SAV-03  | 41.95      | 43.31 |
| SAV-11  | 35.29      | 37.70 |
| SAV-07  | 88.77      | 79.04 |

Our guess: interest rounding was changed to banker's rounding on 2 March
(see git history), right before this started. Can engineering confirm?

What we need:
1. The cause, fixed, so April is correct.
2. For each savings account, how much it was over- or under-paid in March,
   so we can decide on corrections. Do not post any corrections yourselves.

The March export is in `data/march_2026/` and the job log is in `ops/`.
