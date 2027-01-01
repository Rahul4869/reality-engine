export WI_FAKE=1 PYTHONUTF8=1; T="python -m pytest -q -p no:cacheprovider --tb=short --show-capture=no"; R=$PWD; pip install -q pytest-xdist >/dev/null 2>&1
git fetch -q --depth 1 "https://github.com/$GITHUB_REPOSITORY" d7f2bd83f5c3fa72c727fec158ccdec1d57a25b5 && git worktree add -q --detach ../base FETCH_HEAD && cp tests/test_movers_1jan.py ../base/tests/ && echo "BASE $(git -C ../base rev-parse --short HEAD)"
echo "=== 6 guard and rehearsal"; rm -rf zz_keep; cp -r zz_run /tmp/zz_run; rm -rf zz_run; python tools/plan_guard.py 2>&1 | tail -8 | cut -c1-240
echo "=== 7 the killed-job patch on top"; git worktree add -q --detach ../k HEAD && cd ../k && rm -rf zz_run && git apply /tmp/zz_run/killed.patch && timeout 1200 $T -n 4 tests/test_killed*.py tests/test_mend92*.py tests/test_movers_1jan.py tests/test_dead_ends_1jan.py tests/test_alive_asks_1jan.py 2>&1 | grep -v "moov\|ERROR:0" | grep -E "^(FAILED|ERROR|E  )|passed|failed" | cut -c1-260

