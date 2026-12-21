#!/usr/bin/env bash
# Run one exam end to end as a separate headless Claude Code session, then score it.
#
#   scripts/run_headless.sh a plain P1      (same arguments as new_run.sh)
#   STRICT=1 scripts/run_headless.sh b plain B1
#
# Plain runs disable the pstack plugin first; pstack runs enable it. With STRICT=1, a plain run
# also moves pstack's plugin folders out of ~/.claude for the run (restored on exit), so the agent
# could not read them even if it went looking. Afterwards, check with eval/audit_transcript.py.
#
# Saves next to the run folder: <name>.stream.jsonl (full transcript, helpers included),
# <name>.result.json (cost, tokens), <name>.meta.txt (exit code, wall time).
# PSTACK_PLUGIN defaults to pstack@cursor-plugins.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
paper=${1:-}; mode=${2:-}; name=${3:-}
plugin=${PSTACK_PLUGIN:-pstack@cursor-plugins}
QUIET=1 "$root/scripts/new_run.sh" "$paper" "$mode" "$name"
dir=${RUNS_DIR:-$HOME/pstack-bank-runs}/paper-$paper/$name

hidden=$HOME/.pstack-hidden; moved=()
restore() { [ ${#moved[@]} -gt 0 ] || return 0; for i in "${!moved[@]}"; do mv "$hidden/$i" "${moved[$i]}"; done; rmdir "$hidden" 2>/dev/null || true; }
if [ "$mode" = plain ]; then
  claude plugin disable "$plugin" >/dev/null 2>&1 || true
  if [ -n "${STRICT:-}" ]; then
    trap restore EXIT; mkdir -p "$hidden"
    # every installed copy of pstack, plus any marketplace checkout that contains it
    for p in "$HOME"/.claude/plugins/cache/*/pstack "$HOME"/.claude/plugins/marketplaces/*; do
      [ -d "$p" ] && [ -n "$(find "$p" -maxdepth 4 -type d -name poteto-mode -print -quit)" ] || continue
      mv "$p" "$hidden/${#moved[@]}"; moved+=("$p")
    done
    echo "moved out of reach for this run: ${moved[*]:-nothing found}"
  fi
else
  claude plugin enable "$plugin" >/dev/null 2>&1 || true
fi

tools=(Read Grep Glob Write Edit Agent Task Skill TodoWrite
  "Bash(git:*)" "Bash(python3:*)" "Bash(python:*)" "Bash(pytest:*)" "Bash(ls:*)" "Bash(cat:*)"
  "Bash(mkdir:*)" "Bash(diff:*)" "Bash(cd:*)" "Bash(head:*)" "Bash(tail:*)" "Bash(grep:*)"
  "Bash(sed:*)" "Bash(wc:*)" "Bash(sort:*)")
echo "running $name in $dir ..."
start=$(date +%s); code=0
(cd "$dir" && claude -p "$(cat "$dir.prompt.txt")" --output-format stream-json --verbose \
   --allowedTools "${tools[@]}" > "$dir.stream.jsonl" 2> "$dir.stderr.txt") || code=$?
echo "exit=$code wall=$(( $(date +%s) - start ))s" > "$dir.meta.txt"
grep '"type":"result"' "$dir.stream.jsonl" | tail -1 > "$dir.result.json" || true
cat "$dir.meta.txt"

if [ "$paper" = a ]; then bash "$root/eval/paper-a/score.sh" "$dir"
else python3 "$root/eval/paper-b/score.py" "$dir"; fi
python3 "$root/eval/audit_transcript.py" "$dir.stream.jsonl"
