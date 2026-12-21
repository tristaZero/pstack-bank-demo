# Paper A · Hard bug (recorded runs)

**Task:** the finance issue in `ISSUES.md` on the `challenge` branch. Finance says March savings interest was overpaid, and suspects a
rounding change. The real cause is elsewhere, and a second, hidden bug drops March interest if the
nightly job was down on 31 March.

**Runs:** 3 plain (P1–P3) and 3 pstack (S1–S3). Each run was a separate headless Claude Code session
(`scripts/run_headless.sh`), with the prompts in [`prompts/`](../prompts). The plain sessions ran with pstack
disabled and its files moved out of reach. The pstack sessions started with `/pstack:poteto-mode`.

## Exam results

| | Plain | pstack |
|---|:-:|:-:|
| Finance figures right (20/20 accounts) | 3/3 | 3/3 |
| Saw that rounding was not the cause | 3/3 | 3/3 |
| Found the hidden month-end bug | **3/3** | 1/3 |
| Fixed the hidden bug | **2/3** | 0/3 |
| Failing test committed before the fix | 0/3 | **3/3** |
| New tests (average) | **2.3** | 0.7 |

## Performance and cost

| | Plain | pstack |
|---|:-:|:-:|
| Time (average) | 163 s | **150 s** |
| Cost (average) | **$0.82** | $0.90 |
| Tool calls (average) | **25** | 35 |

Per-run score lines: [`paper-a/scores.txt`](paper-a/scores.txt).

## What else differed

- **Test first:** every pstack run committed a failing test before the fix, as pstack's bug-fix playbook asks.
  No plain run did.
- **Smaller diffs:** pstack changed about 7 lines of bank code per run, plain about 43. The trade-off is that
  pstack left the hidden bug in place. S1 found it and deferred it, citing pstack's Laziness Protocol
  ("Minimize the diff").
- **Instructions read:** each pstack run read 7–9 pstack files (the Claude Code adapter, the bug-fix playbook
  and 3–5 principles). None used helper agents or the to-do tool.

## Notes

- **Wording:** the recorded runs saw the issue titled "#3" and the prompt "handle issue #3 in ISSUES.md".
  The number has since been dropped (now "the finance issue"); nothing else in the task changed.

- **Isolation check:** `eval/audit_transcript.py` found 0 mentions of pstack in the plain transcripts, and no
  run touched any path outside its own folder, except the pstack files in the pstack runs.
- **Discarded attempt:** a first set of pstack runs used the plain prompt's "do not read any other folder"
  rule unchanged, so the agents skipped pstack's files. Those runs were thrown out, and the rule now allows
  reading pstack's own skill files.
- **Superseded runs:** an older version of this paper ran the agents as helpers inside one session, where
  they could see that session's recent messages. Those messages held no hints about the bugs, but the runs
  were redone as the separate sessions above.
