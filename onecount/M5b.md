# M5b: the "seen and left" list, on top of M5.patch (apply M5.patch, then M5b.patch). Nothing pushed, no key.
Tests: tests/test_coldread_m5b.py, 12 tests: all red on the M5 state, all green now. Pictures: out/M5b_{1,2,4,7}_{before,after}.png.
72 ordinary frames (ground, water, night; poses, stride, standing, bust) are byte-identical to M5.

## What is where
1 paintseat.py follow, _looks, _flashes: the figure's light follows a place that changes (change layer, sky piece) from the first
  light to the last, smoothed; a force's hit lights the figures drawn after it, one rise and one fall. Frames are by the second only.
2 paintseat.py _footing, _footing_track: shadow and water line go only while the feet hop or a pose stands over 10-14% above the
  lowest one, or the line leaves the frame; faded over about 6 frames. Legs are dry in the air. Flying paths and busts: as before.
3 paintfilm.py:1383: the fingerprint now holds paintseat, paintmove and skyfx to skyfx5 too. masters.py draws nothing.
4 paintlive.py:440: a sky with no other piece in the plan gets horizon 1.15, so no black below. A city or ground piece keeps 0.8.
5 paintlive.py _sized: PAINT_FORCE_WIDTH_MIN/MAX limit the force, PAINT_FORCE_BREATH and _HZ make it (and its word) breathe.
6 requirements.txt and every workflow: opencv-python-headless>=4.13.0.92,<=4.13.0.92, the hired image's version.
  4.13 against 4.14, 28 frames: 21 identical, the rest differ by at most 3 of 255 in a few pixels.
7 paintplan.py:3066 _stir_crowd: a crowd or giant sheet, over 2 s, nobody acting: the front row sways, 0.17 a second, about 8 px.
8 Found while testing, mended: paintlive.py:376, the hit's glow returned float64 and a water line drawn after it raised.

## You will see these change
The force now breathes 5% by default. GitHub moves from OpenCV 4.14 to 4.13. All kept painted segments are drawn again.
Upright shorts turn the crowd's sideways sway into up and down (paintcut's own rule for pulls).
Tests changed because they stated an old rule: test_paintseat_29dec (a hop had no shadow at all), test_pr10_machine_time and
test_v12_b0b (the old OpenCV bounds).

## Cost at 1920x1080 (8 cores)
Worst case tried (day to night, 8 poses hopping in water): stage 0.47 to 1.05 s, peak memory 491 to 627 MB. Crowd: 0.012 to 0.054 s a frame.

## Tests run
129 files (paint modules, workflows, requirements, the named four), then the 19 that read pip lines again. No red left.
One skip: test_job62_size's whole film (asks FILMSIZE=1). The whole suite was not run.
The five browser tests red in M5 (stagefilm, long_road, seams) were not run again and stay unproven.

## Left, one line each
A crowd is known by words in its sheet's id, "of" or look; one described otherwise gets no movement. Plans already written get none.
A change of the force cells or PAINT_CONTACT_ON mid-film does not rename kept segments (settings, not drawer code).
paintseat.py _prep_water_sub raises for a degenerate tiny painting (old); that figure then has no water line.
