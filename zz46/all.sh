export WI_FAKE=1 PYTHONUTF8=1; mkdir -p out; T="python -m pytest -q -p no:cacheprovider --tb=short --show-capture=no"; pip install -q pytest-xdist onnxruntime >/dev/null 2>&1
git fetch -q --deepen 1 origin HEAD 2>/dev/null || git fetch -q --deepen 1; git worktree add -q --detach ../was HEAD~1 && echo "WAS $(git -C ../was log -1 --format=%s | cut -c1-60)"
echo "=== 0 a Short with the machine named alone, beside the code before"; for d in "$PWD" ../was; do cp zz46/goldshort.py $d/tests/test_zz_short.py; (cd $d && GOLD_OUT=/tmp/short_$(basename $d).txt $T tests/test_zz_short.py 2>&1 | tail -4 | cut -c1-300); rm $d/tests/test_zz_short.py; done; sha256sum /tmp/short_*.txt; cmp /tmp/short_$(basename "$PWD").txt /tmp/short_was.txt && echo SAME
echo "=== 1 my own"; $T -n 4 tests/test_beside_1jan.py tests/test_short_movers_1jan.py --durations=5 2>&1 | tail -70 | cut -c1-300
echo "=== 2 each rule taken out"; python zz46/mutate.py; python zz46/mutate17.py
echo "=== 3 the real enlarger"; python zz46/clean.py
echo "=== 4 neighbours"; N=""; for w in madegood k26_ k49_ lookfirst flowplan k20_second k31_flow k33_deed k30_ phonefill walk_30 moments k35_ k37_ guards_29 paintbuy paintcut read4 order31 skins_27 m0_ docs_current standards k27_reach alive_asks dead_ends firsttry onecount k36 k46 k52 movers; do N="$N $(ls tests/test_*$w*.py 2>/dev/null)"; done
timeout 2700 $T -n 4 --dist loadfile $(echo $N | tr ' ' '\n' | sort -u) > out/near.txt 2>&1; grep -E "^(FAILED|ERROR)|passed|failed" out/near.txt | cut -c1-240; grep -E "^E  " out/near.txt | head -60 | cut -c1-240
echo "=== 5 the same failures without my change"; F=$(grep -oE "^FAILED tests/[^ ]+" out/near.txt | cut -c8- | grep -v "test_beside\|test_short_movers" | head -40); [ -z "$F" ] || { (cd ../was && $T $F 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed" | cut -c1-200); }
echo "=== 6 guard"; mv zz46 /tmp/zz46; python tools/plan_guard.py 2>&1 | tail -8 | cut -c1-240
