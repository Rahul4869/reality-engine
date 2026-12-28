#!/bin/bash
# the new sets as pictures: bash oc/plstills.sh NAME NAME
O=$PWD/out/stills; mkdir -p $O; cd whatifs/stage; [ -d node_modules/three ] || npm ci --ignore-scripts --no-audit --no-fund > /dev/null 2>&1
for p in "$@"; do for l in day evening night; do for v in front left right; do [ $l != day ] && [ $v != front ] && continue; node run.mjs scene=look place=$p light=$l view=$v pass=1 w=960 h=540 out=/tmp/s_$p limit=200 2>&1 | grep -E 'ERR|rror' | cut -c1-200; for f in /tmp/s_$p/*.jpg; do [ -e "$f" ] && mv "$f" $O/${p}_${l}_$v.jpg; done; done; done; done; ls $O | wc -l
