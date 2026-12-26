#!/bin/bash
# after the coder: the same stills with and without the light pass
cd whatifs/stage; O=$OLDPWD/out/stills; mkdir -p $O
for p in "street night" "kitchen night" "airport evening" "bus night" "square night" "office day"; do set -- $p; for k in 1 0; do node run.mjs scene=look place=$1 light=$2 view=front pass=$k w=1280 h=720 out=/tmp/s$k limit=200 2>&1 | grep -E 'frame|ERR' | cut -c1-200; for f in /tmp/s$k/*.jpg; do mv "$f" $O/$1_$2_pass$k.jpg; done; done; done
