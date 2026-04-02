# March 2026 export

Exported from production for the finance investigation.

- `accounts.csv`: every account, with its balance at the end of 28 February
  (after February's interest and fees were posted). Accrued interest was zero
  on 1 March.
- `transactions.csv`: every customer transaction in March, by business day.
  All of a day's transactions happen before that night's 23:55 job.
- The nightly job's log for March is in `ops/nightly-job-2026-03.log`.
