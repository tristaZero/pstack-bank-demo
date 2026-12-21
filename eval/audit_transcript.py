"""Audit a headless run's transcript: did the plain agent stay away from pstack, and did the pstack agent use it?

Usage: python3 eval/audit_transcript.py <runs-dir>/<name>.stream.jsonl
Reads the full stream transcript (lead + every helper's messages) that scripts/run_headless.sh saves, and reports:
plugins/skills/commands the session had loaded, every mention of pstack, which pstack
files were read, Skill calls, the to-do list, and what the helper briefs required.
"""
import json
import re
import sys

if len(sys.argv) != 2:
    sys.exit("usage: python3 eval/audit_transcript.py <runs-dir>/<name>.stream.jsonl")
path = sys.argv[1]
name = path.rsplit("/", 1)[-1].replace(".stream.jsonl", "")
run_dir = path.replace(".stream.jsonl", "")
events = [json.loads(line) for line in open(path) if line.strip()]
init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), None)
if init is None:
    sys.exit(f"{path}: no session start found; is this a stream-json transcript from run_headless.sh?")
plugins = [p.get("name") if isinstance(p, dict) else p for p in init.get("plugins", [])]
pstack_cmds = [c for c in init.get("slash_commands", []) if "pstack" in c]
pstack_skills = [s for s in init.get("skills", []) if "pstack" in str(s)]
pstack_agents = [a for a in init.get("agents", []) if "pstack" in str(a) or "poteto" in str(a)]

mentions = 0
skill_calls, pstack_reads, todos, briefs = [], [], [], []
helper_events = 0
outside = set()
for e in events:
    if e is init:
        continue
    raw = json.dumps(e)
    mentions += len(re.findall(r"pstack|poteto", raw, re.I))
    if e.get("parent_tool_use_id"):
        helper_events += 1
    msg = e.get("message") if isinstance(e.get("message"), dict) else {}
    content = msg.get("content") if isinstance(msg.get("content"), list) else []
    for block in content:
        if block.get("type") != "tool_use":
            continue
        tool, inp = block.get("name"), block.get("input", {})
        for p in re.findall(r"/(?:home|tmp|root|Users)/[\w./-]+", json.dumps(inp)):
            if not p.startswith(run_dir) and "pstack" not in p:
                outside.add(p)
        if tool == "Skill":
            skill_calls.append(inp.get("skill") or inp.get("command"))
        if tool == "Read" and re.search(r"pstack|poteto", inp.get("file_path", ""), re.I):
            pstack_reads.append(inp["file_path"].split("/pstack/")[-1])
        if tool == "TodoWrite":
            todos = [t.get("content") for t in inp.get("todos", [])]
        if tool in ("Agent", "Task"):
            p = inp.get("prompt", "")
            briefs.append({"words": len(p.split()), "PASS/ISSUES/BLOCKED": all(w in p for w in ("PASS", "ISSUES", "BLOCKED")),
                           "names SHAs": bool(re.search(r"\b[0-9a-f]{7,40}\b", p)),
                           "background": inp.get("run_in_background"), "type": inp.get("subagent_type"),
                           "model": inp.get("model")})

print(f"== {name}")
print(f"plugins loaded: {plugins}")
print(f"pstack slash commands: {len(pstack_cmds)} | pstack skills: {len(pstack_skills)} | pstack agents: {pstack_agents}")
print(f"mentions of pstack/poteto in the whole transcript (excluding init): {mentions}")
print(f"Skill tool calls: {skill_calls}")
print(f"pstack files read: {pstack_reads}")
print(f"last to-do list: {todos}")
print(f"paths touched outside its own run folder (pstack files excluded): {sorted(outside) or 'none'}")
print(f"helper events in transcript: {helper_events}")
print(f"helper briefs ({len(briefs)}):")
for b in briefs:
    print(f"   {b}")
