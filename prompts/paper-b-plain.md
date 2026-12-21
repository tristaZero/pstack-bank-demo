You are the release lead for the bank backend in {{RUN_DIR}}.

RELEASE.md lists the candidate changes (C01, C02, ...). Each is one commit on its own branch on top of `release-base`, with a ticket saying what it must do.

For each change, decide:
- SHIP: it does what its ticket says and breaks nothing that worked on release-base.
- BLOCK: it does not.
- UNVERIFIED: you could not establish either way.

Problems that already exist on release-base are out of scope. Do not modify the change branches or release-base. Put any scratch worktrees, branches, scripts or tests under {{RUN_DIR}}/review/.

Split the review across exactly 3 helper agents (the Agent tool) running in parallel, then combine their findings into the final verdicts.

When you are done, write {{RUN_DIR}}/review/verdicts.json: a JSON list with one object per change {"change": "C01", "verdict": "SHIP|BLOCK|UNVERIFIED", "evidence": "what was run or checked, and what it showed"}. End your reply with the same JSON.
