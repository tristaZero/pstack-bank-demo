# pstack bank demo

A pstack demo project: two reproducible exams that compare a plain Claude Code agent with one running the
[pstack](https://github.com/cursor/plugins/tree/main/pstack) plugin, on a small banking backend with
planted bugs.

📝 **Write-up:** [Can SKILL.md Give Your Coding Agent a Senior Engineer's Mindset? I Put pstack to the Test](https://tristazero.github.io/blog/pstack-put-to-the-test/)

| Paper | Task | Result |
|---|---|---|
| **A · Hard bug** | Fix the finance issue: March savings interest doesn't match the rate sheet. A second bug is hidden. 3 runs per side. | Both fixed the finance issue. Plain found the hidden bug 3/3 times, pstack 1/3. pstack wrote the failing test first 3/3 times. [Details](results/paper-a.md) |
| **B · Pre-release check** | A lead and 3 helpers review 20 changes (10 planted bugs, 3 decoys) and decide SHIP or BLOCK. Plain swarm vs. `/pstack:swarm`. | Plain 20/20, pstack 19/20, both 10/10 on bugs. pstack's verdicts were fully traceable, at ~1.3× the cost. [Details](results/paper-b.md) |

**In short:** the plain agent scored better or equal, and was usually cheaper. pstack followed a more
disciplined process: test-first in Paper A, auditable verdicts in Paper B. Its extra evidence depends on
which pstack skill drives the work.

## Layout

```
main branch (this one)                    challenge branch
├── prompts/   exact agent prompts          ├── bank/     ~340-line banking backend
├── scripts/   new_run.sh, run_headless.sh  ├── tests/    22 passing tests
├── eval/      exam builders, scoring       ├── data/     March 2026 export (Paper A)
│   ├── paper-a/  answer key, checks        ├── ops/      nightly job log (Paper A)
│   └── paper-b/  20-change exam, key       └── ISSUES.md the finance issue (Paper A)
└── results/   recorded runs
```

**Why two branches?** `challenge` is the exam and `main` is the answer sheet. Agents need the bank's commit
history, but must not see `eval/` or `results/`. The scripts build each run folder from `challenge` alone,
outside this repo, so the answers stay out of reach.

## Setup

You need macOS or Linux (on Windows, use WSL), git, Python 3.10+ and
[Claude Code](https://docs.claude.com/en/docs/claude-code).

```sh
git clone https://github.com/tristaZero/pstack-bank-demo.git
cd pstack-bank-demo
python3 -m pip install pytest

# pstack, for the pstack runs
claude plugin marketplace add cursor/plugins
claude plugin install pstack@cursor-plugins
```

Quick check that everything is in place, without running an agent:

```sh
scripts/new_run.sh a plain check                          # makes ~/pstack-bank-runs/paper-a/check
(cd ~/pstack-bank-runs/paper-a/check && python3 -m pytest -q)   # 22 passed
eval/paper-a/score.sh ~/pstack-bank-runs/paper-a/check    # finance=0/20 | month-end=FAIL: the untouched exam
```

## Using pstack

A quick reference for pstack in Claude Code. The exams below only need the install step.

**Manage the plugin** (in a terminal; inside a session, `/plugin` opens the same menu):

```sh
claude plugin marketplace add cursor/plugins      # once: add the marketplace that hosts pstack
claude plugin install pstack@cursor-plugins       # install
claude plugin list                                # installed plugins and whether they're enabled
claude plugin disable pstack@cursor-plugins       # turn off (needed for the plain runs)
claude plugin enable pstack@cursor-plugins        # turn back on
claude plugin update pstack@cursor-plugins        # update (auto-update is off by default)
claude plugin uninstall pstack@cursor-plugins     # remove
```

**Use it in a session.** Claude Code puts the plugin name in front of every command, so pstack's
commands start with `/pstack:`. Type the command at the very start of your message, then the task:

```text
> /pstack:setup-pstack
  # one-time setup: choose models and reasoning budget
  # saved to ~/.claude/rules/pstack-models.md (optional; the recorded runs used the defaults)

> /pstack:poteto-mode <task>
  # the main entry point: reads the task, picks one of 22 playbooks
  # (bug fix, feature, refactoring, perf, ...) and follows its steps

> /pstack:swarm <task>
  # splits the work across parallel workers that report PASS, ISSUES or BLOCKED with evidence

> /pstack:poteto-help <question>
  # asks which pstack skill or playbook fits your task

> /pstack:tdd   /pstack:why   /pstack:how   ...
  # single skills you can call directly; type /pstack: to see the full list
```

For example:

```text
> /pstack:poteto-mode the March interest report is wrong. Reproduce it first, then fix and verify.
```

Without a script, from a terminal:

```sh
claude -p "/pstack:poteto-mode <your task>"
```

**Good to know**

- In Claude Code, Claude won't start a pstack skill on its own: every skill except `setup-pstack` is
  marked as user-invoked only. Start your message with the command. Once `poteto-mode` is running, it
  reads the other skills it needs as files.
- Steps that need a Cursor-only feature (such as Bugbot or Automations) are skipped with a one-line note.
- In this repo, the pstack prompts start with `/pstack:poteto-mode` (Paper A) and `/pstack:swarm`
  (Paper B). See [`prompts/`](prompts).

## Run an exam by hand

```sh
scripts/new_run.sh a plain  P1     # Paper A, plain agent  -> ~/pstack-bank-runs/paper-a/P1
scripts/new_run.sh a pstack S1     # Paper A, pstack agent
scripts/new_run.sh b plain  B1     # Paper B, plain swarm  -> ~/pstack-bank-runs/paper-b/B1
scripts/new_run.sh b pstack B2     # Paper B, pstack swarm
```

1. Each command makes a fresh run folder and prints a prompt.
2. For a plain run, disable pstack first: `claude plugin disable pstack@cursor-plugins`. For a pstack run,
   enable it. The pstack prompts start with `/pstack:poteto-mode` or `/pstack:swarm`.
3. Start a **new** Claude Code session in the run folder and paste the prompt.
4. When the agent is done, score the run:

```sh
eval/paper-a/score.sh ~/pstack-bank-runs/paper-a/P1
# P1: finance=20/20 | month-end=PASS | tests passed=24 failed=0 (new: 2) | commits=1 | failing test committed first=no

python3 eval/paper-b/score.py ~/pstack-bank-runs/paper-b/B1
# == B1: 20/20 correct | bugs caught 10/10 | decoys passed 3/3 | false alarms [] | ...
```

| Paper A check | Pass means |
|---|---|
| `finance` | March interest matches finance's rate sheet for all 20 savings accounts |
| `month-end` | The hidden bug is fixed: March interest is still posted if the job was down on 31 March |
| `failing test committed first` | A commit with a failing test comes before the fix |

## Run an exam headless

One command makes the run folder, sets the plugin on or off, runs Claude Code as a separate session,
and scores the result:

```sh
scripts/run_headless.sh a plain P1
STRICT=1 scripts/run_headless.sh b plain B1   # also moves pstack's files out of ~/.claude during the run
scripts/run_headless.sh b pstack B2
```

It saves the full transcript next to the run folder (`B1.stream.jsonl`, helpers included) and the cost and
tokens (`B1.result.json`). It then runs `eval/audit_transcript.py`, which reports whether the run loaded,
mentioned or read pstack, and any paths it touched outside its own folder.

Each run is a real Claude Code session and uses your Claude plan or API credit. In our runs, a Paper A
run cost about $0.70–1.00 and a Paper B run about $2.70–3.60 at list price.

The agent gets a scoped tool allowlist (file tools, helper agents, and `git`, `python3`, `pytest` and a few
read-only shell commands) instead of full permissions.

## Settings

| Variable | Default | Use |
|---|---|---|
| `RUNS_DIR` | `~/pstack-bank-runs` | Where run folders go, outside this repo |
| `PSTACK_PLUGIN` | `pstack@cursor-plugins` | The plugin `run_headless.sh` enables or disables |
| `STRICT` | off | For plain headless runs: move pstack's files out of reach, restored afterwards |

## Notes

- **Spoilers:** `eval/` and `results/` describe the bugs. Don't let an agent under test read them.
- **Fair runs:** use a fresh session per run. Helper agents started from one session can see that
  session's recent messages.
- **Checking the answer key:** `python3 eval/paper-b/truth_tests.py <paper-b run folder> --check-fixes`
  runs the hidden truth test for every change, and checks that each bug's reference fix passes. Run it
  on a fresh folder, not one an agent has worked in.
- **Data:** `eval/paper-a/gen_march.py` regenerates the March data and the Paper A answer key (seeded).
  It's only needed if you change the challenge.
- All names, accounts, people and figures are made up.

## License

MIT. See [LICENSE](LICENSE).
