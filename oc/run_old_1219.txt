#!/bin/bash
# one free coding model, one job, on this machine: bash oc/run.sh MODEL JOB MINUTES "tests"
M=$1; J=$2; T=$3; shift 3
mkdir -p out ~/.config/opencode; echo '{"permission":{"external_directory":"allow"}}' > ~/.config/opencode/opencode.json; npm i -g opencode-ai >/dev/null 2>&1; opencode --version; opencode models 2>/dev/null | grep -i free > out/models.txt; cat out/models.txt
git config user.name t; git config user.email t@example.org; echo out/ >> .git/info/exclude; git add -A; git commit -qm base
# the free service answers "Unexpected server error" now and then: tried again (five times, a minute between), so is a try that changed nothing, and what is half done is gone on with
for n in 1 2 3 4 5; do
  K="$(cat $J)"; [ $n -gt 1 ] && [ -n "$(git status --porcelain)" ] && K="$K

NOTE: an earlier try of this job was cut off by the network. What it left is in the working tree (git status, git diff): go on from there."
  date -u +%H:%M; timeout $((T*60)) opencode run -m "opencode/$M" "$K" > out/say$n.txt 2>&1; E=$?; echo "agent ended $E (try $n)"; date -u +%H:%M; cp out/say$n.txt out/say.txt
  tail -c 600 out/say$n.txt | grep -q -i "server error\|UnknownError\|overloaded\|rate limit" || [ -z "$(git status --porcelain)" ] || break; sleep 60
done
git add -A; git diff --cached HEAD > out/patch.diff; git diff --cached --stat HEAD; tail -c 2500 out/say.txt
timeout 1500 python -m pytest -q -x --maxfail=30 "$@" 2>&1 | tail -40 | tee out/tests.txt
