JOB 22 PART 2: RUNNING on 58eb445 (not a verdict yet): suite 0 of 6 parts green so far, steps green, 0 of 19 rehearsals ok so far, no red yet

Written 21:06 UTC 13 Dec. Part 2 head 58eb44543c1c (week-10dec-cand); part 1 head 7ba2f83. CREDIT: USD 302 of 500 used (the last reading I was
given; the stop is USD 450).

Setup: Linux, Python 3.11.18, ffmpeg, the pip set of checks.yml, none of the pipeline's keys in the env (this machine's own git and cloud
tokens are taken out of each run's env), fonts/Anton-Regular.ttf and fonts/Inter-Bold.ttf as checks.yml fetches them (rehearsals only;
the unit suite runs with no fonts folder, as on GitHub, where the font step comes after it).

## Reds

None so far.


## Step 1: the unit suite, six parts as checks.yml splits them (RE_SHARD=i/6, WI_NO_SKIPS=1, python -m pytest tests -q)

| part | state | red |
|---|---|---|
| 1 | running, 0 tests so far, 0 failed so far | 0 |
| 2 | running, 0 tests so far, 0 failed so far | 0 |
| 3 | running, 0 tests so far, 0 failed so far | 0 |
| 4 | running, 59 tests so far, 0 failed so far | 0 |
| 5 | running, 0 tests so far, 0 failed so far | 0 |
| 6 | running, 95 tests so far, 0 failed so far | 0 |

Watched by name, tests/test_patch2_whole.py::test_the_atmosphere_timing_tool_makes_its_video: not reached yet

## Step 2: the steps outside pytest

- Restore from Word copies: restored 0 files
- Dashboard node tests: # pass 17
- Plan Guard: PLAN GUARD: GREEN
- L1 trial: L1 TRIAL: winner own (the candidate is not available (ImportError: libEGL.so.1: cannot open shared object file: No such file or directory))
- L1 trial again with libEGL installed, so the candidate loads as on GitHub: L1 TRIAL: winner skia (available, the same bytes twice, error 0.101 <= 0.8 x 0.244, at most 1.5 x own's time)

## Step 3: the free rehearsal at the 19 minutes GitHub may draw (0 done, 0 ok; 0 Short(s) on the designed fallback, no Kept line)

| id | mode | result | each Short: format, status, bed, sounds, kept title line | finding |
|---|---|---|---|---|
| EP202612140030 | rehearsal | running | | |
| EP202612140035 | rehearsal | running | | |
| EP202612140040 | rehearsal | not started | | |
| EP202612140045 | rehearsal | not started | | |
| EP202612140050 | rehearsal | not started | | |
| EP202612140055 | rehearsal | not started | | |
| EP202612140100 | rehearsal | not started | | |
| EP202612140105 | rehearsal | not started | | |
| EP202612140110 | rehearsal | not started | | |
| EP202612140115 | rehearsal | not started | | |
| EP202612140120 | rehearsal | not started | | |
| EP202612140125 | rehearsal | not started | | |
| EP202612140130 | rehearsal | not started | | |
| EP202612140135 | rehearsal | not started | | |
| EP202612140140 | rehearsal | not started | | |
| EP202612140145 | rehearsal | not started | | |
| EP202612140150 | rehearsal | not started | | |
| EP202612140155 | rehearsal | not started | | |
| EP202612140200 | rehearsal | not started | | |
| EP202612140050 | rehearsal | not started | | |
| EP202612140100 | rehearsal | not started | | |
| EP202612140110 | rehearsal | not started | | |
| EP202612140120 | rehearsal | not started | | |
| EP202612140130 | rehearsal | not started | | |
| EP202612140140 | rehearsal | not started | | |

## Step 4: what is left of part 1, on 58eb445

| id | mode | result | each Short | finding |
|---|---|---|---|---|
| EP202612131513 | rehearsal | not started | | |
| EP202612131534 | rehearsal | not started | | |
| EP202612131546 | rehearsal | not started | | |
| EP209901010900 | short | not started | | |
| EP209901010903 | short | not started | | |
| EP209901010906 | short | not started | | |
| EP209901010909 | short | not started | | |
| EP209901010912 | short | not started | | |
| EP209901010915 | short | not started | | |
| EP209901010918 | short | not started | | |
| EP209901010921 | short | not started | | |
| EP209901010924 | short | not started | | |
| EP209901010927 | short | not started | | |
| EP209901010930 | short | not started | | |
| EP209901010933 | short | not started | | |
| EP209901010936 | short | not started | | |
| EP209901010939 | short | not started | | |
| EP209901010942 | short | not started | | |
| EP209901010945 | short | not started | | |
| EP209901010948 | short | not started | | |
| EP209901010951 | short | not started | | |
| EP209901010954 | short | not started | | |
| EP209901010957 | short | not started | | |

## Part 1 runs on 7ba2f83 (before part 2 was named; all ok)

| id | mode | head | result | each Short | finding |
|---|---|---|---|---|---|
| EP202612131553 | rehearsal | 7ba2f83 | rc=0 ok (846 s) | SH202612131553 A POSTED, bed 16.6 dB on its stems, clip_sound 5 / hero_clip 5; SHB202612131553 B POSTED, bed 16.7 dB on its stems, clip_sound 5 / hero_clip 5; SHC202612131553 C POSTED, bed 16.7 dB on the file, clip_sound 5 / hero_clip 5 | none |
| EP202612131522 | rehearsal | 7ba2f83 | rc=0 ok (843 s) | SH202612131522 B POSTED, bed 16.5 dB on its stems, clip_sound 5 / hero_clip 5; SHB202612131522 A POSTED, bed 16.9 dB on its stems, clip_sound 5 / hero_clip 5; SHC202612131522 C POSTED, bed 16.4 dB on the file, clip_sound 5 / hero_clip 5 | none |
| EP202612131531 | rehearsal | 7ba2f83 | rc=0 ok (850 s) | SH202612131531 B POSTED, bed 16.5 dB on its stems, clip_sound 5 / hero_clip 5; SHB202612131531 A POSTED, bed 16.9 dB on its stems, clip_sound 5 / hero_clip 5; SHC202612131531 C POSTED, bed 15.7 dB on the file, clip_sound 5 / hero_clip 5 | none |
| EP202612131513 | rehearsal | 7ba2f83 | rc=0 ok (901 s) | SH202612131513 B POSTED, bed 16.6 dB on its stems, clip_sound 5 / hero_clip 5; SHB202612131513 A POSTED, bed 16.9 dB on its stems, clip_sound 5 / hero_clip 5; SHC202612131513 C POSTED, bed 17.5 dB on the file, clip_sound 5 / hero_clip 5 | none |
| EP202612131534 | rehearsal | 7ba2f83 | rc=0 ok (838 s) | SH202612131534 A POSTED, bed 16.6 dB on its stems, clip_sound 5 / hero_clip 5; SHB202612131534 B POSTED, bed 16.7 dB on its stems, clip_sound 5 / hero_clip 5; SHC202612131534 C POSTED, bed 16.6 dB on the file, clip_sound 5 / hero_clip 5 | none |
| EP202612131546 | rehearsal | 7ba2f83 | rc=0 ok (840 s) | SH202612131546 B POSTED, bed 16.5 dB on its stems, clip_sound 5 / hero_clip 5; SHB202612131546 A POSTED, bed 16.9 dB on its stems, clip_sound 5 / hero_clip 5; SHC202612131546 C POSTED, bed 16.6 dB on the file, clip_sound 5 / hero_clip 5 | none |
