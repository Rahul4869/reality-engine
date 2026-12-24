rm -f .github/workflows/try.yml
for f in codex1_24dec row22_24dec sound_anew_24dec livesim_watched_24dec ships_24dec stage1_frame0 story_pics; do echo "LEAK? $f"; python -m pytest -q -p no:cacheprovider --tb=line tests/test_$f.py "tests/test_docs_current.py::test_system_md_is_generated_from_the_code_and_matches_it" 2>&1 | grep -E '^(FAILED|E )|passed|failed|Error' | cut -c1-220; done
