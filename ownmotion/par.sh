#!/bin/bash
# par.sh STORY SRC TAG t0 t1 ... : several pieces side by side on one machine, each its own process
export STORY=$1 SRC=$2; T=$3; shift 3; mkdir -p out; export NUMBA_NUM_THREADS=1 CVT=1 OMP_NUM_THREADS=1 TEXW=${TEXW:-3344} SIZE=${SIZE:-1920x1080} OUT=${OUT:-1280x720} ENG=ownmotion
while [ $# -gt 1 ]; do python ownmotion/render.py video out/${T}_$1.mp4 $1 $2 > out/${T}_$1.log 2>&1 & shift 2; done; wait; tail -n 2 out/${T}_*.log
