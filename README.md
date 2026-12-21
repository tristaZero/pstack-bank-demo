# pstack bank demo

Can a folder of `SKILL.md` files give a coding agent a senior engineer's mindset? This repo puts
[pstack](https://github.com/cursor/plugins/tree/main/pstack) to the test: a plain Claude Code agent and the
same agent with pstack take the same exam on a small, made-up bank backend with planted bugs.

📝 **Write-up:** [Can SKILL.md Give Your Coding Agent a Senior Engineer's Mindset? I Put pstack to the Test](https://tristazero.github.io/blog/pstack-put-to-the-test/)

**Short version:** the plain agent scored as well as or better than pstack on both papers, and cost less.
pstack followed its process every single time: tests written first, and verdicts anyone can trace.

## What pstack is

A coding agent such as Claude Code or Cursor is two things: a model and a harness around it. pstack is a
plugin that lives in the harness. Under the hood it's a folder of markdown files that tells the agent how a
senior engineer works: **reproduce first, prove the cause, test first, verify.**

<p align="center"><img src="docs/img/fig1-coding-agent-layers.png" alt="pstack shapes how the agent works, not what it builds" width="655"></p>

| Part | What it is | Count |
|---|---|---|
| Rulebook | The entry skill `poteto-mode/SKILL.md`: rules, when to ask, the list of playbooks (about 1,700 words) | 1 |
| Playbook | A step plan for one kind of task, such as a bug fix or a feature | 22 |
| Principle | A short engineering rule, such as "fix root causes" or "attack the premise" | 24 |
| Technique | A reusable method, such as `tdd` (test first) or `why` (read the git history) | ~35 |
| Worker brief | The rules that every helper agent reads first | 1 |
| Adapter | Maps Cursor names to Claude Code names | 1 |
| Scripts | Small tools, such as a PR watcher | 3 |

<p align="center"><img src="docs/img/fig3-pstack-parts.png" alt="pstack's parts and how they connect" width="390"></p>

A **skill** is a `SKILL.md` file. The rulebook, principles and techniques are all skills. Playbooks are
plain step lists inside the rulebook's folder, so only the rulebook opens them. None of this is enforced by
hooks: the model reads the text and follows it.

**How a task runs.** pstack only kicks in when you type its command. The rulebook matches your task to one
of 22 playbooks (understand, fix, build, ship, long runs), and the agent works through its steps. The
bug-fix playbook, for example, says: reproduce, binary-search the cause, plan, commit the failing test
before the fix, verify, open a PR, and "the smallest change the evidence justifies ships, nothing more".

<p align="center"><img src="docs/img/fig5-how-a-task-runs.png" alt="How a task runs: one command, then the playbook steps loop until done" width="376"></p>

> **Juniors to seniors? Habits yes, project judgment no.** pstack writes down how seniors work and adds a
> few general thinking prompts, such as "attack the premise" and "model the domain". It can't know your
> project's logic: what the business rules are, or which edge cases matter.

## The exam

<p align="center"><img src="docs/img/fig6-exam-roles.png" alt="Exam roles: one exam, two test takers, one examiner" width="375"></p>

Both test takers run the same model with the same tools and the same task text. The only difference is
pstack: its command at the start of the prompt and its files on disk. Each test taker sees only its own
copy of the exam; the answers stay hidden.

| | Paper A · Hard bug | Paper B · Pre-release check |
|---|---|---|
| Question | March savings interest overpaid (5,725.78 vs. 5,557.27). Find the cause, fix it. | 20 changes with tickets: SHIP, BLOCK or UNVERIFIED each? |
| Traps | Rounding is a false lead; the real cause is the nightly job's outage catch-up. Plus a hidden month-end bug. | 10 planted bugs their own tests miss; 3 correct changes that look risky (decoys). |
| Test takers | Plain agent vs. `/pstack:poteto-mode`. 3 runs each. | Plain swarm vs. `/pstack:swarm`, each a lead + 3 helpers. 1 run each. |
| Examiner | Replays March, tests the hidden bug, checks for a failing test committed first. | A hidden test per change; each planted bug has a reference fix that passes it. |

## Results

**Paper A · one hard bug** ([details](results/paper-a.md))

| Measure | Plain | pstack |
|---|:-:|:-:|
| Finance figures right (20/20 accounts) | 3/3 | 3/3 |
| Rounding lead rejected | 3/3 | 3/3 |
| Hidden month-end bug found | **3/3** | 1/3 |
| Hidden month-end bug fixed | **2/3** | 0/3 |
| Failing test committed before the fix | 0/3 | **3/3** |
| New tests per run (average) | **2.3** | 0.7 |
| Time per run (average) | 163 s | **150 s** |
| Cost per run at list price (average) | **$0.82** | $0.90 |
| Tool calls per run (average) | **25** | 35 |

**Paper B · pre-release check** ([details](results/paper-b.md))

| Measure | Plain | pstack |
|---|:-:|:-:|
| Correct verdicts | **20/20** | 19/20 |
| Planted bugs caught | 10/10 | 10/10 |
| Decoys passed | 3/3 | 3/3 |
| Correct changes blocked | **0** | 1 |
| Verdicts that name the commit checked | 0/20 | **20/20** |
| Re-runnable checks left behind | 0 | **178 assertions in 25 test files** |
| Wall time | **4.5 min** | 5.9 min |
| Cost at list price | **$2.70** | $3.60 |
| New tokens (cache re-reads excluded) | **~236k** | ~297k |

**What the exam showed**

| | Plain agent | pstack agent |
|---|---|---|
| Exam results | **Better or equal.** A: found the hidden bug 3/3, fixed it 2/3. B: 20/20. | **Fewer found and fixed in A; equal in B.** A: found it 1/3, fixed it 0/3. B: 19/20, one false alarm. |
| Cost and time | **Usually cheaper.** | **Costs more:** ~10% in A (but ~8% faster), +33% cost and +30% time in B. |
| Process | **Follows the model's own habits.** Fixed and tested in one commit. | **More disciplined.** Failing test first in 3/3 runs; swarm briefs with a done rule and exact commit IDs. |
| What drives the work | **The model itself.** Thorough alone, but only as rigorous as its own brief when it delegates. | **The active skill.** The bug-fix playbook keeps changes small; the swarm skill demands proof. |
| Instructions | The task text only | **More, by design:** a ~1,700-word rulebook and 7–9 skill files per run. |

## Takeaways

pstack trades cost for discipline. In this test it made the agent work like a careful senior engineer,
writing tests first and leaving evidence others can trace, at 10–33% more cost. It did not produce better
answers, and that is by design: pstack encodes how to work, not what to build. On a cutting-edge model the
plain agent already does well, so pstack has little room to shine; on a smaller model its guardrails may
matter more.

- **Use a plain agent** when you want the best answer at the lowest cost.
- **Use pstack** when the process itself matters: tests written first, small diffs that are easy to review,
  or reviews someone else needs to audit.
- **Use pstack for a team with junior developers or non-developers** who could use senior engineering
  guardrails on every task.
- **Don't expect pstack to design your product.** Business rules, domain edge cases and feature design still
  come from people who know the project.

**Limits:** few runs (3 per side in Paper A, 1 in Paper B) on one ~340-line made-up codebase; one
cutting-edge Claude model; one pstack version (v0.15.51) and one cloud environment, run on 18–20 December
2026. Treat it as a demo, not a benchmark.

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
