#!/bin/bash
# one free coding model, one job, on this machine: bash oc/run.sh MODEL JOB MINUTES "tests"
M=$1; J=$2; T=$3; shift 3
mkdir -p out ~/.config/opencode; echo '{"permission":{"external_directory":"allow"}}' > ~/.config/opencode/opencode.json; npm i -g opencode-ai >/dev/null 2>&1; opencode --version; opencode models 2>/dev/null | grep -i free > out/models.txt; cat out/models.txt
git config user.name t; git config user.email t@example.org; echo out/ >> .git/info/exclude; git add -A; git commit -qm base
# the free service answers "Unexpected server error" now and then: tried again (five times, a minute between), so is a try that changed nothing, and what is half done is gone on with
# a model that is silent twice is left for the next one (28 Dec 2026: muse-ember silent five times, an hour lost)
T0=$(date +%s); BAD=0; NEXT="deepseek-v4.1-flash-free flint-v1.1-free"; [ "$M" = deepseek-v4.1-flash-free ] && NEXT="flint-v1.1-free muse-ember-1.1-free"
for n in 1 2 3 4 5; do
  # 28 Dec 2026: the machine is taken away after 90 minutes: no new try after 60, the tests need the rest
  R=$((4200-$(date +%s)+T0)); [ $R -lt 600 ] && { echo "no time for another try"; break; }; [ $R -lt $((T*60)) ] && W=$R || W=$((T*60))
  [ $BAD -ge 2 ] && { M=${NEXT%% *}; NEXT=${NEXT#* }; BAD=0; echo "now $M"; }
  K="$(cat $J)"; [ $n -gt 1 ] && [ -n "$(git status --porcelain)" ] && K="$K

NOTE: an earlier try of this job was cut off by the network. What it left is in the working tree (git status, git diff): go on from there."
  date -u +%H:%M; timeout $W opencode run -m "opencode/$M" "$K" > out/say$n.txt 2>&1 & P=$!
  # a helper that says nothing is hung (27 Dec 2026: 88 minutes lost): no word at all for 6 minutes at the start, or for 16 later = ended and asked again
  Z=0; Q=0; while kill -0 $P 2>/dev/null; do sleep 30; git add -A -N . 2>/dev/null; git diff > out/patch_now.diff 2>/dev/null; C=$(stat -c %s out/say$n.txt 2>/dev/null || echo 0); if [ "$C" = "$Z" ]; then Q=$((Q+1)); else Q=0; Z=$C; fi
    L=20; [ "$C" -lt 400 ] && L=12; [ $Q -ge $L ] && { echo "silent for $((Q/2)) minutes at $C bytes: ended"; echo "Unexpected server error (silent helper)" >> out/say$n.txt; kill $P; pkill -f "opencode run" ; }; done
  wait $P; E=$?; echo "agent ended $E (try $n)"; date -u +%H:%M; cp out/say$n.txt out/say.txt
  tail -c 600 out/say$n.txt | grep -q -i "server error\|UnknownError\|overloaded\|rate limit" || [ -z "$(git status --porcelain)" ] || break; BAD=$((BAD+1)); grep -q "silent helper" out/say$n.txt && [ -z "$(git status --porcelain)" ] && BAD=2; sleep 20      # silent with nothing written: the next model at once (28 Dec 2026: two jobs lost)
done
git add -A; git diff --cached HEAD > out/patch.diff; git diff --cached --stat HEAD; tail -c 2500 out/say.txt
timeout 1500 python -m pytest -q -x --maxfail=30 "$@" 2>&1 | tail -40 | tee out/tests.txt
