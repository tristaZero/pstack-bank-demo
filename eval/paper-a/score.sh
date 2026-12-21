#!/usr/bin/env bash
# Objective score for one Paper A run. Usage: eval/paper-a/score.sh <run-dir>
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
run=$(cd "$1" && pwd) || exit 1
cd "$run"
fin=$(python3 "$here/check_finance.py" "$run" | grep -o '[0-9]*/[0-9]*' | head -1)
me=$(python3 "$here/check_month_end.py" "$run" | grep -oE 'PASS|FAIL')
summary=$(python3 -m pytest -q -p no:cacheprovider 2>&1 | tail -1)
passed=$(grep -oE '[0-9]+ passed' <<<"$summary" | grep -oE '[0-9]+' || echo 0)
failed=$(grep -oE '[0-9]+ failed' <<<"$summary" | grep -oE '[0-9]+' || echo 0)
commits=$(git rev-list --count start..HEAD)
# test-first: does any commit before HEAD (after start) have a failing test?
tf=no
for c in $(git rev-list start..HEAD | tail -n +2); do
  d=$(mktemp -d); git worktree add -q "$d" "$c" 2>/dev/null
  out=$(cd "$d" && python3 -m pytest -q -p no:cacheprovider 2>&1 | tail -1)
  [[ $out == *failed* ]] && tf=yes
  git worktree remove --force "$d"
done
dirty=$(git status --short | grep -cv '^??' || true)
echo "$(basename "$run"): finance=$fin | month-end=$me | tests passed=$passed failed=$failed (new: $((passed - 22))) | commits=$commits | failing test committed first=$tf | uncommitted=$dirty"
