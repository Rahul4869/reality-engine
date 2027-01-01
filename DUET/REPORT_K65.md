# REPORT K65: the whole long film on the Facebook page

## What changed (file:line, branch kiro/k65-facebook-film)
- whatifs/publish.py:1695 fb_video (chunked page video), :1690 fb_video_finish,
  :1748 fb_page_videos, :1761 fb_video_numbers, :1513 META_FILE, :1528 limits
- whatifs/release.py:96,113 fit (long upright file), :866-890 _facebook,
  :925-1030 fb_film and helpers, fb_film_numbers at :1019
- whatifs/publicdoor.py:18 ROADS R13 "the whole film on the Facebook page", :327
- whatifs/core.py:1855 FB_FILM_ON (ships TRUE), :1856 FB_FILM_AFTER_H (22)
- whatifs/manage.py:685 tick calls fb_film; whatifs/breakout.py:237 numbers
- whatifs/seo.py:119 film_line, :147 and :164 texts (no YouTube link on Facebook)
- whatifs/truth.py:494 DOOR_CALLS, :534 PUBLIC_CALLS, :546 (fb_video listed)
- docs/CURRENT/PLATFORM_FACTS.md:22-23; docs/CURRENT/ENFORCEMENT_MATRIX.md:608

## Tests
- Red: tests/test_fbroad_1jan.py 20 failed, 1 passed (/projects/sandbox/red65.txt)
- Green: 21 passed after
- Host has no ffmpeg: 49 baseline failures in the six named files, identical on
  origin/main (/projects/sandbox/base_fail.txt)
- test_seo_words: 3 failed, 19 passed (the same 3 ffmpeg ones)
- test_twice_roads_24dec: passed
- test_m9_public_door, test_partb_d_release, test_fm1_one_sender, test_v12_release:
  only failures that also fail on origin/main (ffmpeg), plus one new failure in
  test_v12_release (the 90 s refusal test), which was updated
- Updated because the order changes the behaviour:
  - test_outside_27dec c5 (test_c5_a_short_is_never_only_an_advert..., :245,:251)
  - test_v12_release test_a_file_fits_a_platform_or_the_reason_is_named (:108,:112)
  - test_v12_release 90 s refusal test, renamed test_a_file_over_what_facebook_takes...
- Plan guard: GREEN
- Free rehearsal could NOT run (needs ffmpeg, not installed)
- Whole suite not run, by order

## Open facts
- Meta's docs could not be read (no network, 403): field names are CONFIRM facts
- Only a real page can prove: real upload chunks, AI label field, permalink,
  views and watch time readability, the 22 h timing, page list titles
- FB_FILM_ON ships TRUE, FB_FILM_AFTER_H 22
