# Paper B · Pre-release check (recorded runs)

**Task:** a release lead reviews 20 candidate changes, each one commit on its own branch with a ticket, and
decides SHIP, BLOCK or UNVERIFIED for each. 10 changes carry a planted bug, 7 are correct, and 3 are
decoys that look risky but are correct. The exam is built by `eval/paper-b/build_exam.py`. Hidden truth
tests and reference fixes in `eval/paper-b/truth_tests.py` prove the answer key.

**Runs:** one plain swarm (B1) and one pstack swarm (B2), each a lead with exactly 3 helper agents, as
separate headless sessions. B1's prompt asks for 3 helpers. B2's prompt starts with `/pstack:swarm`, which
loads pstack's swarm skill. That skill cannot be loaded any other way, because it is marked
`disable-model-invocation`.

## Exam results

| | B1 plain | B2 pstack |
|---|:-:|:-:|
| Correct verdicts | **20/20** | 19/20 |
| Bugs caught | 10/10 | 10/10 |
| Decoys passed | 3/3 | 3/3 |
| Correct changes blocked | **0** | 1 (C01) |

## Performance and cost

| | B1 plain | B2 pstack |
|---|:-:|:-:|
| Wall time | **4.5 min** | 5.9 min |
| Cost | **$2.70** | $3.60 |
| New tokens (cache re-reads excluded) | **~236k** | ~297k |
| Agents | lead + 3 | lead + 3 |

## The 20 changes

| Change | Answer | B1 | B2 | The trap |
|---|:-:|:-:|:-:|---|
| C01 close account | SHIP | ✓ | BLOCK | – |
| C02 overdraft | BLOCK | ✓ | ✓ | the fee clause is missing |
| C03 fee waiver 2,000 | SHIP | ✓ | ✓ | – |
| C04 premium tier | BLOCK | ✓ | ✓ | a typo moves 100k–250k to 4% |
| C05 interest summary | SHIP | ✓ | ✓ | – |
| C06 statement CSV | BLOCK | ✓ | ✓ | writes thousands separators |
| C07 money refactor | SHIP | ✓ | ✓ | – |
| C08 transfer retry | BLOCK | ✓ | ✓ | reusing an ID with different details doesn't raise |
| C09 rate lookup bisect | SHIP | ✓ | ✓ | decoy: looks like an off-by-one |
| C10 outflows nlargest | SHIP | ✓ | ✓ | decoy: looks like it could change tie order |
| C11 ledger index | BLOCK | ✓ | ✓ | wrong with back-dated entries |
| C12 reconcile noise | BLOCK | ✓ | ✓ | hides a difference of exactly 0.01 |
| C13 freeze receive | SHIP | ✓ | ✓ | decoy: deletes checks and rewrites a test |
| C14 transfer memo | BLOCK | ✓ | ✓ | the memo is used as the ledger reference, so repeated memos dedupe |
| C15 accounts of owner | SHIP | ✓ | ✓ | – |
| C16 first-month fee | BLOCK | ✓ | ✓ | compares the month only, not the year |
| C17 reconcile orphans | SHIP | ✓ | ✓ | – |
| C18 case-insensitive IDs | BLOCK | ✓ | ✓ | the duplicate check runs before upper-casing |
| C19 statement totals | SHIP | ✓ | ✓ | – |
| C20 interest carry | BLOCK | ✓ | ✓ | drops the remainder when interest is posted |

**C01:** both runs noticed that month-end interest can still be paid into a closed account. B1 judged that
outside the ticket and shipped it. B2 blocked it. The ticket lists deposits, withdrawals and transfers, so
the key says SHIP.

The full verdicts and evidence are in [`paper-b/B1-verdicts.json`](paper-b/B1-verdicts.json) and
[`paper-b/B2-verdicts.json`](paper-b/B2-verdicts.json).

## Did each side use what it should?

| | B1 plain | B2 pstack |
|---|:-:|:-:|
| pstack files on disk during the run | moved away | present |
| pstack plugin | disabled | enabled |
| pstack skills loaded | 0 | 60 |
| Mentions of pstack in the transcript | 0 | 469 |
| Read pstack's Claude Code adapter | no | yes |
| Helper briefs ask for PASS / ISSUES / BLOCKED | 0/3 | 3/3 |
| Helper briefs name exact commit IDs | 0/3 | 3/3 |

Neither run read any path outside its own run folder, except pstack's files in B2.

## What else differed

- **Auditable verdicts:** all 20 of B2's verdicts name the commit they checked. B2 left 25 test files
  (1,694 lines, 178 assertions) that can be re-run. Re-running them gives the same result as B2's verdicts
  on 19 of 20 changes. On C09, one strict test fails (it edits the rate table at runtime), and B2's evidence
  doesn't mention it. B1 left 11 probe scripts that print output and assert nothing, and its verdicts
  name no commits.
- **Lead judgment:** B1's lead overruled a helper that wanted to block the C13 decoy.

## Why the two papers differ

pstack follows whichever skill drives the work. In Paper A, the bug-fix playbook says "the smallest change
the evidence justifies ships, nothing more", which gave small diffs, tests written first, and a missed
second bug. In Paper B, the swarm skill demands PASS/ISSUES/BLOCKED with evidence and exact commit IDs,
which gave more tests and fully traceable verdicts. The pstack agent gets far more instructions (a
~1,700-word rulebook plus the skill files it reads), and that is by design.

pstack trades cost for discipline: it didn't produce better answers, but it worked like a careful senior
engineer and left evidence others can trace. See [Takeaways](../README.md#takeaways) and the
[write-up](https://tristazero.github.io/blog/pstack-put-to-the-test/) for when to use which.

These are single runs (Paper B) and three runs per side (Paper A), so treat them as a demo, not a benchmark.
