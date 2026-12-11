#!/usr/bin/env bash
# Commit whatever the job wrote into docs/ and push, retrying if another job pushed first.
set -euo pipefail
git config user.name "chump-growth-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add docs
if git diff --cached --quiet; then echo "nothing new"; exit 0; fi
git commit -m "🤖 $1 ($(date -u +%Y-%m-%d))"
for i in 1 2 3 4 5; do
  if git push; then exit 0; fi
  echo "push failed, rebasing (try $i)"; sleep $((i * 5))
  git pull --rebase -X theirs || { git rebase --abort || true; git pull --no-rebase -X ours --no-edit; }
done
exit 1
