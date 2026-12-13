JOB 22 PART 1: 3 of 12 rehearsals ok, 0 of 20 Shorts ok

Head 7ba2f83 (branch week-10dec-cand). Written 20:52 UTC 13 Dec. Finished so far: 3 of 12 rehearsals, 0 of 20 Shorts.

CREDIT: USD 302 of 500 used (the last reading the coordinator gave; the stop is USD 450).

Setup: Linux, Python 3.11.18, ffmpeg, the pip set of checks.yml, no key in the env (ANTHROPIC_API_KEY unset), fonts/Anton-Regular.ttf and
fonts/Inter-Bold.ttf as checks.yml fetches them. Command per id, from the head's repo root:
python tools/sweep.py --one <id> --work /tmp/p1w<lane> --mode <rehearsal|short>; three ids at a time on three copies of the head.
Each line below reads the two places you named: the grep of the log and the run's local_sheet.json (Specials, Feature_Ledger short_bed,
Cost_Log items clip_sound and hero_clip). A Short counted here is one with its own short_bed row in that run.

## Findings

None so far.


## Every run

| id | mode | result | each Short: id, format, status, bed, sounds | finding |
|---|---|---|---|---|
| EP202612131553 | rehearsal | rc=0 ok (846 s) | SH202612131553 A POSTED, bed 16.6 dB on its stems, clip_sound 5 = hero_clip 5; SHB202612131553 B POSTED, bed 16.7 dB on its stems, clip_sound 5 = hero_clip 5; SHC202612131553 C POSTED, bed 16.7 dB on the file, clip_sound 5 = hero_clip 5 | none |
| EP202612131522 | rehearsal | rc=0 ok (843 s) | SH202612131522 B POSTED, bed 16.5 dB on its stems, clip_sound 5 = hero_clip 5; SHB202612131522 A POSTED, bed 16.9 dB on its stems, clip_sound 5 = hero_clip 5; SHC202612131522 C POSTED, bed 16.4 dB on the file, clip_sound 5 = hero_clip 5 | none |
| EP202612131531 | rehearsal | rc=0 ok (850 s) | SH202612131531 B POSTED, bed 16.5 dB on its stems, clip_sound 5 = hero_clip 5; SHB202612131531 A POSTED, bed 16.9 dB on its stems, clip_sound 5 = hero_clip 5; SHC202612131531 C POSTED, bed 15.7 dB on the file, clip_sound 5 = hero_clip 5 | none |
| EP202612131513 | rehearsal | running | | |
| EP202612131534 | rehearsal | running | | |
| EP202612131546 | rehearsal | running | | |
| EP202612140050 | rehearsal | not started | | |
| EP202612140100 | rehearsal | not started | | |
| EP202612140110 | rehearsal | not started | | |
| EP202612140120 | rehearsal | not started | | |
| EP202612140130 | rehearsal | not started | | |
| EP202612140140 | rehearsal | not started | | |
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
