#!/usr/bin/env bash
# Make a fresh run folder and print the prompt to paste into a NEW Claude Code session.
#
#   scripts/new_run.sh a plain  P1    Paper A (hard bug), plain agent   -> $RUNS_DIR/paper-a/P1
#   scripts/new_run.sh a pstack S1    Paper A (hard bug), pstack agent  -> $RUNS_DIR/paper-a/S1
#   scripts/new_run.sh b plain  B1    Paper B (pre-release check), plain swarm  -> $RUNS_DIR/paper-b/B1
#   scripts/new_run.sh b pstack B2    Paper B (pre-release check), pstack swarm -> $RUNS_DIR/paper-b/B2
#
# RUNS_DIR defaults to ~/pstack-bank-runs, outside this repo, so the agent never sits next to eval/.
# The prompt is also saved as <run-dir>.prompt.txt.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
paper=${1:-}; mode=${2:-}; name=${3:-}
case "$paper/$mode" in a/plain|a/pstack|b/plain|b/pstack) ;; *) sed -n '2,10p' "$0"; exit 1 ;; esac
[ -n "$name" ] || { echo "missing run name, e.g. P1" >&2; exit 1; }

runs=${RUNS_DIR:-$HOME/pstack-bank-runs}/paper-$paper
dir="$runs/$name"
[ -e "$dir" ] && { echo "already exists: $dir" >&2; exit 1; }
mkdir -p "$runs"
git -C "$root" rev-parse -q --verify challenge >/dev/null || git -C "$root" fetch -q origin challenge:challenge

if [ "$paper" = a ]; then
  # Clone only the challenge branch, cut the link back to this repo, tag the start for scoring.
  git clone -q --single-branch --branch challenge "$root" "$dir"
  git -C "$dir" remote remove origin
  git -C "$dir" tag -f start >/dev/null
else
  # Build the 20-change exam from the challenge code; the builder and answer key stay here.
  src=$(mktemp -d); trap 'rm -rf "$src"' EXIT
  git -C "$root" archive challenge | tar -x -C "$src"
  python3 "$root/eval/paper-b/build_exam.py" "$src" "$dir"
  git -C "$dir" checkout -q release-base
  mkdir -p "$dir/review"
fi

sed "s#{{RUN_DIR}}#$dir#g" "$root/prompts/paper-$paper-$mode.md" > "$dir.prompt.txt"
if [ -z "${QUIET:-}" ]; then
  echo "Created $dir"
  [ "$mode" = pstack ] && echo "pstack run: install and enable pstack first: claude plugin enable pstack@cursor-plugins" || echo "Plain run: disable pstack first: claude plugin disable pstack@cursor-plugins"
  echo "Start a NEW Claude Code session in that folder and paste:"; echo "-----"; cat "$dir.prompt.txt"
fi
