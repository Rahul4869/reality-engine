#!/usr/bin/env bash
# BATTLE B5: the git steps of one repair drill (bakeoff.yml, job drill): the fault goes in on a drill base, the answers and the history go out, the bot's branch stands on it.
# Needs FAULT, DRILL_BASE, DRILL_BRANCH, RUNNER_TEMP, GITHUB_OUTPUT. Never touches main: the pull request's base is the drill base (gh reads branch.<name>.gh-merge-base).
set -euo pipefail
D="$RUNNER_TEMP/drill"; mkdir -p "$D"
case "$DRILL_BASE $DRILL_BRANCH" in "drill/"*" drill/"*) ;; *) echo "not a drill branch"; exit 1 ;; esac
git config user.name "reality-engine-build"; git config user.email "build@users.noreply.github.com"
WAS=$(git symbolic-ref -q --short HEAD || true)
git checkout -q -b "$DRILL_BASE"
python tools/repairdrill.py plant "$FAULT" "$D"
git add -A; git commit -q -m "drill base"
git push -q origin "HEAD:refs/heads/$DRILL_BASE" || echo "the drill base stays on this machine (the workflow's token may not push a changed workflow file: the live bot's may not either)"
git checkout -q -b "$DRILL_BRANCH"; git config "branch.$DRILL_BRANCH.gh-merge-base" "$DRILL_BASE"
# the bot sees one commit, as if the fault had always stood there: no difference to read the answer from
if [ -n "$WAS" ]; then git branch -q -D "$WAS"; fi
git for-each-ref --format='%(refname)' refs/remotes refs/tags | while read -r r; do git update-ref -d "$r"; done
rm -f .git/FETCH_HEAD .git/ORIG_HEAD; git rev-parse HEAD > .git/shallow; git reflog expire --expire=now --all; git gc -q --prune=now
echo "planted=$(git rev-parse HEAD)" >> "$GITHUB_OUTPUT"
E="ORDER_$(date +%s%N)"; { echo "order<<$E"; cat "$D/order.txt"; echo; echo "$E"; } >> "$GITHUB_OUTPUT"
rm -f "$D/order.txt"
