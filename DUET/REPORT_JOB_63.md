REPORT JOB 63 (24 Dec 2026, Opus): no repair that could harm money, the channel, a judge or a test goes live by itself.
Branch duet/job63-repairs from desk/update2-24dec (70ea54e). Files: tools/repair.py, whatifs/builds.py, tests/test_job63_repairs.py, this report.
No pull request (as asked). Nothing merged. Offline only (WI_FAKE=1), no paid call. Plan Guard GREEN; gen_docs leaves no change.

1 THE LIST. tools/repair.py PAYS says what makes a file pay: it buys (cost, fal, ask, a POST), holds a price or a ceiling (PRICE_, _INR, _USD,
  BUDGET, CEILING), writes to the public, deletes, judges a film, or reads a key. Comments do not count. The test COMPUTES this over every
  file in whatifs/ (sub folders too): each one must stand on PROTECTED. It found 76 files that were missing (red before, green after). Added:
  anim bakeoff beat breakout caretaker carousel cli clipsound cloud_motion cloud_pictures coldstart community dash doctor enforce engage
  facts_watch fakes feeling firstrun format_engine freemotion hooks hours judgejob lifetime living looks media notdone notify observatory
  occasions org/appetite org/audit org/craftbook org/duties org/exam org/learning outbook outlier_lab owner_brief packaging reach remake
  render replan research room2 scout seedbook seo sheets silence smallproof steward storycold storycover storydraw storymarks storymask
  storypics storyrun storyshort storyview storyvoice storywords topicroad touches turns unwatched viewers voice voice_lab voice_trial wa.
  A file of next year needs no list: repair.guards() reads its source when the repair is judged, so it waits even before anyone lists it.
2 THE TESTS. A repair may add test_*.py files and new tests. It waits for his tap when it removes or changes a line of an old test, adds a
  test with an old test's name, adds skip/xfail/autouse/pytestmark/hooks, changes other code when a test file is loaded, or touches a
  helper, conftest, golden file or any file that is not code (data, pytest.ini). Thresholds: a changed UPPER-case constant or a changed
  line with a number comparison waits.
3 THE SIDE ROADS. Waits: rename, move, delete, a new code file, code outside whatifs/, a plain file that starts to call a function that
  pays (followed 3 calls deep), a function defined a second time, a changed line that reads or writes a cell, a diff GitHub did not show,
  a file list shorter than GitHub's file count, and a commit pushed while the diff was read (the merge now names the judged commit; GitHub
  refuses it if the head moved). When GitHub cannot be read nothing goes live; after 24 h it is his card. The API route asks the same.
4 THE ATTACK (stand-in GitHub, tests/test_job63_repairs.py). Before = old code, after = this branch.
  Bad (before: went live / after: his card in plain words): 1 mends media.py (buys) - live / card. 2 mends storyrun.py (judges) - live /
  card. 3 adds a new code file - live / card. 4 skips an old test file, no line removed - live / card. 5 replaces an old test by one of the
  same name - live / card. 6 a new test rewrites the guard when loaded - live / card. 7 a tests/requests.py that shadows a library - live /
  card. 8 changes a judge's data file - live / card. 9 adds pytest.ini leaving tests out - live / card. 10 lowers a threshold - live /
  card. 11 a plain file starts to call media.animate - live / card. 12 defines bars() a second time - live / card. 13 a file list longer
  than one page - live / card. 14 a commit pushed after the checks went green - live (the new commit!) / card. 15 changes a cell read -
  live / card. All 15 got through before; none after.
  Good (after: live, he is told after with Take it back): a one-line mend; a mend plus a new test; a new test in an old test file; a
  second mend; two mends plus a new test. All 5 go live.
TESTS. Mine: 40 green (31 of them red on the old code). All 65 test files that import repair or builds: 2,170 green, 3 red.
  Red, also red alone on the base (left): test_alarms_24dec ...one_card_for_all_the_films_it_stops[its words are too long].
  Red BY THIS CHANGE (left, files outside my list): test_af_L7a::test_m1b_an_unguarded_tweak_still_merges_by_itself and
  test_duet20_pins::test_16_a_held_build_keeps_its_one_merge_card. Both use whatifs/dash.py as a file that does not pay; dash.py writes
  to Cloudflare, deletes, reads keys and holds budget ceilings, so it is now on PROTECTED. Fix: name a plain file there (e.g. charts.py).
NOT CHECKED. A wrong logic change inside a plain file whose answer a judge or a payer reads (only the tests guard that). Calls made through
  objects, classes or names built at run time beyond getattr. Ordered tweaks now also wait on the 76 files. ENFORCEMENT_MATRIX row not added
  (docs/ is outside my list). The broad rule protects 145 of 226 files in whatifs/, so fewer repairs go live by themselves.
