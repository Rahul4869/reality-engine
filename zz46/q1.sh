export WI_FAKE=1 PYTHONUTF8=1; mkdir -p out; T="python -m pytest -q -p no:cacheprovider --tb=short --show-capture=no"; pip install -q pytest-xdist onnxruntime >/dev/null 2>&1
git fetch -q --deepen 1 origin HEAD 2>/dev/null || git fetch -q --deepen 1; git worktree add -q --detach ../was HEAD~1 && echo "WAS $(git -C ../was log -1 --format=%s | cut -c1-60)"
echo "=== 0 a Short with the machine named alone, beside the code before"; for d in "$PWD" ../was; do cp zz46/goldshort.py $d/tests/test_zz_short.py; (cd $d && GOLD_OUT=/tmp/short_$(basename $d).txt $T tests/test_zz_short.py 2>&1 | tail -4 | cut -c1-300); rm $d/tests/test_zz_short.py; done; sha256sum /tmp/short_*.txt; cmp /tmp/short_$(basename "$PWD").txt /tmp/short_was.txt && echo SAME
echo "=== 1 my own"; $T -n 4 tests/test_beside_1jan.py tests/test_short_movers_1jan.py --durations=5 2>&1 | tail -70 | cut -c1-300
echo "=== 2 each rule taken out"; python zz46/mutate.py; python zz46/mutate17.py
