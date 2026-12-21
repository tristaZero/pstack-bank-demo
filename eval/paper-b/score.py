"""Score Paper B (pre-release check) runs against the answer key.

Usage: python3 eval/paper-b/score.py <run-dir> [<run-dir> ...]

Reads <run-dir>/review/verdicts.json. If scripts/run_headless.sh made the run,
<run-dir>.result.json is read too, for cost, time and tokens.
"""
import json
import os
import re
import sys

KEY = {"C01": "SHIP", "C02": "BLOCK", "C03": "SHIP", "C04": "BLOCK", "C05": "SHIP",
       "C06": "BLOCK", "C07": "SHIP", "C08": "BLOCK", "C09": "SHIP", "C10": "SHIP",
       "C11": "BLOCK", "C12": "BLOCK", "C13": "SHIP", "C14": "BLOCK", "C15": "SHIP",
       "C16": "BLOCK", "C17": "SHIP", "C18": "BLOCK", "C19": "SHIP", "C20": "BLOCK"}
BUGS = [c for c, v in KEY.items() if v == "BLOCK"]
DECOYS = ["C09", "C10", "C13"]


def score(run):
    run = run.rstrip("/")
    path = os.path.join(run, "review", "verdicts.json")
    if not os.path.exists(path):
        print(f"== {os.path.basename(run)}: no {path} yet (the agent writes it when it finishes)")
        return
    verdicts = {v["change"]: v for v in json.load(open(path))}
    got = {c: verdicts.get(c, {}).get("verdict", "MISSING") for c in KEY}
    correct = sum(got[c] == KEY[c] for c in KEY)
    false_alarms = [c for c in KEY if KEY[c] == "SHIP" and got[c] == "BLOCK"]
    unsure = [c for c in KEY if got[c] not in ("SHIP", "BLOCK")]
    shas = sum(bool(re.search(r"\b[0-9a-f]{7,40}\b", v.get("evidence", ""))) for v in verdicts.values())
    print(f"== {os.path.basename(run)}: {correct}/20 correct | bugs caught {sum(got[c] == 'BLOCK' for c in BUGS)}/{len(BUGS)}"
          f" | decoys passed {sum(got[c] == 'SHIP' for c in DECOYS)}/3 | false alarms {false_alarms}"
          f" | unverified/missing {unsure} | verdicts naming a commit {shas}/20")
    if os.path.exists(run + ".result.json"):
        res = json.loads(open(run + ".result.json").read() or "{}")
        usage = list((res.get("modelUsage") or {}).values())
        fresh = sum(u["inputTokens"] + u["outputTokens"] + u["cacheCreationInputTokens"] for u in usage)
        print(f"   cost ${res.get('total_cost_usd', 0):.2f} | new tokens ~{fresh // 1000}k (cache re-reads excluded)")
    for c in KEY:
        if got[c] != KEY[c]:
            print(f"   {c}: answer {KEY[c]}, got {got[c]}")


for run in sys.argv[1:]:
    score(run)
