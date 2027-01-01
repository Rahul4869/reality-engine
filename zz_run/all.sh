export WI_FAKE=1 PYTHONUTF8=1; T="python -m pytest -q -p no:cacheprovider --tb=short --show-capture=no"; R=$PWD; pip install -q pytest-xdist >/dev/null 2>&1
git fetch -q --depth 1 "https://github.com/$GITHUB_REPOSITORY" 13b76f304b5f17cb7ed1280c48887acb0b1ab2b3 && git worktree add -q --detach ../base FETCH_HEAD && cp tests/test_movers_1jan.py ../base/tests/ && echo "BASE $(git -C ../base rev-parse --short HEAD)"
echo "=== 1 the machine named alone, letter for letter beside 92"
cp zz_run/gold.py tests/test_zz_gold.py; cp zz_run/gold.py ../base/tests/test_zz_gold.py
GOLD_OUT=$R/out/mine.txt $T -s tests/test_zz_gold.py -k test_print 2>&1 | grep -E "GOLD|passed|failed"; (cd ../base && GOLD_OUT=$R/out/base.txt $T -s tests/test_zz_gold.py -k test_print 2>&1 | grep -E "GOLD|passed|failed")
sha256sum out/mine.txt out/base.txt; wc -c out/mine.txt; cmp out/mine.txt out/base.txt && echo SAME; rm tests/test_zz_gold.py
echo "=== 2 my own tests"; $T -n 4 tests/test_movers_1jan.py 2>&1 | grep -v "moov\|ERROR:0" | tail -60
echo "=== 3 each rule taken out"; python zz_run/mutate.py
echo "=== 4 the neighbours"
N="tests/test_read4_31dec.py tests/test_motion_purse_1jan.py"; for w in alive lookfirst great_30 dead_ends k30_still mend92 k23_ k26_ k38 paintalive flowplan free_takes freemotion scenecut comicfilm unwatched m0_ s1d_ docs_current standards jobk22 job66 switch_on decided stage1 papermend oneorder smooth killed clip_ makers scout filmmodels; do N="$N $(ls tests/test_*$w*.py 2>/dev/null)"; done; N=$(echo $N | tr ' ' '\n' | sort -u); echo $N | wc -w
timeout 2400 $T -n 4 --dist loadfile $N 2>&1 | grep -v "moov\|ERROR:0" > out/near.txt; grep -E "^(FAILED|ERROR)|passed|failed" out/near.txt | cut -c1-240
echo "=== 5 the same failures on 92?"; F=$(grep -oE "^FAILED tests/[^ ]+" out/near.txt | cut -c8- | grep -v test_movers | head -40); [ -z "$F" ] || (cd ../base && $T $F 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed" | cut -c1-200)
echo "=== 6 guard and rehearsal"; rm -rf zz_keep; cp -r zz_run /tmp/zz_run; rm -rf zz_run; python tools/plan_guard.py 2>&1 | tail -8 | cut -c1-240
echo "=== 7 the killed-job patch on top"; git worktree add -q --detach ../k HEAD && cd ../k && rm -rf zz_run && git apply /tmp/zz_run/killed.patch && timeout 1200 $T -n 4 tests/test_killed*.py tests/test_mend92*.py tests/test_movers_1jan.py tests/test_dead_ends_1jan.py tests/test_alive_asks_1jan.py 2>&1 | grep -v "moov\|ERROR:0" | grep -E "^(FAILED|ERROR|E  )|passed|failed" | cut -c1-260
