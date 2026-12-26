#!/bin/bash
# one free coding model, one job, on this machine: bash oc/run.sh MODEL JOB MINUTES "tests"
M=$1; J=$2; T=$3; shift 3
mkdir -p out ~/.config/opencode; echo '{"permission":{"external_directory":"allow"}}' > ~/.config/opencode/opencode.json; npm i -g opencode-ai >/dev/null 2>&1; opencode --version; opencode models 2>/dev/null | grep -i free > out/models.txt; cat out/models.txt
git config user.name t; git config user.email t@example.org; echo out/ >> .git/info/exclude; git add -A; git commit -qm base
date -u +%H:%M; timeout $((T*60)) opencode run -m "opencode/$M" "$(cat $J)" > out/say.txt 2>&1; echo "agent ended $?"; date -u +%H:%M
git add -A; git diff --cached HEAD > out/patch.diff; git diff --cached --stat HEAD; tail -c 2500 out/say.txt
timeout 1500 python -m pytest -q -x --maxfail=30 "$@" 2>&1 | tail -40 | tee out/tests.txt
