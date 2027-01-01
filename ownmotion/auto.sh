#!/bin/bash
# auto.sh FOLDER NAME ... : paintings with their checked answers -> clips, one report each, one sheet of ten pictures a second each; nothing set by hand
D=$1; shift; mkdir -p out; T0=$(date +%s); TEXW=${TEXW:-3344} python ownmotion/cut.py $D "$@" > out/cut.log 2>&1; echo "cut $(( $(date +%s) - T0 )) s"; tail -n 3 out/cut.log
export NUMBA_NUM_THREADS=1 CVT=1 OMP_NUM_THREADS=1 TEXW=${TEXW:-3344} SIZE=${SIZE:-1920x1080} OUT=${OUT:-1920x1080} SRC=$D/layers/; T1=$(date +%s)
for n in "$@"; do python ownmotion/auto.py $D $n out/$n.mp4 > out/$n.log 2>&1 & done; wait; echo "drawn $(( $(date +%s) - T1 )) s"
for n in "$@"; do tail -n 2 out/$n.log; [ -f out/$n.mp4 ] && ffmpeg -v error -y -i out/$n.mp4 -vf "fps=10,scale=266:-1,tile=6x10" -frames:v 1 -q:v 4 out/${n}_sheet.jpg; done; cat out/*.report.json > out/reports.txt; ls -la out
