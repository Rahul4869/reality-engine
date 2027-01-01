export WI_FAKE=1 PYTHONUTF8=1; T="python -m pytest -q -p no:cacheprovider --tb=short --show-capture=no"; R=$PWD; pip install -q pytest-xdist >/dev/null 2>&1
git fetch -q --depth 1 "https://github.com/$GITHUB_REPOSITORY" d7f2bd83f5c3fa72c727fec158ccdec1d57a25b5 && git worktree add -q --detach ../base FETCH_HEAD && cp tests/test_movers_1jan.py ../base/tests/ && echo "BASE $(git -C ../base rev-parse --short HEAD)"
echo "=== 1 the machine named alone, letter for letter beside 92"
cp zz_run/gold.py tests/test_zz_gold.py; cp zz_run/gold.py ../base/tests/test_zz_gold.py
GOLD_OUT=$R/out/mine.txt $T -s tests/test_zz_gold.py -k test_print 2>&1 | grep -E "GOLD|passed|failed"; (cd ../base && GOLD_OUT=$R/out/base.txt $T -s tests/test_zz_gold.py -k test_print 2>&1 | grep -E "GOLD|passed|failed")
sha256sum out/mine.txt out/base.txt; wc -c out/mine.txt; cmp out/mine.txt out/base.txt && echo SAME; rm tests/test_zz_gold.py
echo "=== 2 my own tests"; $T -n 4 tests/test_movers_1jan.py 2>&1 | grep -v "moov\|ERROR:0" | tail -60
echo "=== 3 each rule taken out"; python zz_run/mutate.py
