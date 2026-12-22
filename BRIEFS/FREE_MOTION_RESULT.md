# Test: our stills into clips on Modal's free USD 30 (22 Dec 2026)
NEVER RUN: no account yet. Not a pipeline part. The six pictures (stills.json) go to Modal; nothing else of his.

## What the desk runs, in this order (one card at a time)
| Step | Does | My guess | Stops itself at |
|---|---|---|---|
| prep | 160 GB of models to a Modal disk, start checks | 0.1-0.4 | 0.50 a job |
| wan | 10 clips: 6 at 720x1280, 4 at 480x832 | 0.5-1.5 | 3.00 |
| cosmos | 11 clips: 6 at 480x832, 4 at 720x1280, 1 wide | 1-2.5 | 5.00 |
| report | month cost from measured times | 0 | - |

1 wide = the way out if upright fails: cut from a wide frame, 270x480 real pixels, blown up 4 times (720x1280: 1.5).
All runs together stop at USD 9 (own count, a little high). Real figure: the usage page. Then `compare.py`.
Only if Wan's faces melt: `wan_fp8` (1.50) shows if the squeezing is to blame.

## Pass rule (written before any result)
Judge look/full/*.mp4 full screen, letters only; open KEY.json after.
1. Upright film comes out; face, hands, clothes whole in 5 of 6.
2. Rows 1-3 have our own HeyGen clip: as real as HeyGen in 2 of 3. Better than the camera move in 5 of 6.
3. results.json, 1170 s: under USD 25 at 23 starts = PASS; only at 10 starts = PASS if Shorts are batched.

Both pass: the better looking. One: that one. None: stop, idea dead at this price.

## What it cannot prove
One take per still, one load per model. Cosmos gets our plain words, not NVIDIA's long prompt form. Its face-blurring filter is switched off by the library's own switch. Wan makes 16 pictures a second; compare.py fills up to 24 (`--no-smooth` shows it raw). No upscaler: sharpness shown is the lowest we would get.

## RESULT, run1, 22 Dec 2026 (MEASURED; judged by help desk 3 from frames, no session sees motion as he does)
| | Cosmos3-Super 4-step (B200) | Wan 2.2 LightWan (RTX PRO 6000) | our HeyGen clips |
|---|---|---|---|
| face, hands, clothes whole | 6 of 6 | 6 of 6 | 3 of 3 |
| change a step at 8 a second, s1 / s2 / s3 | 7.2 / 6.5 / 10.2 | 2.0 / 3.1 / 1.5 | 2.3 / 2.5 / 3.5 |
| first second, s1 / s2 / s3 | 4.1 / 3.5 / 2.7 | 2.7 / 3.6 / 1.9 | 1.7 / 1.5 / 1.6 |
| January, 1,170 s, 23 starts | USD 18.50 at 832x480; 25.25 at 1280x720 | 5.47; 10.60 | about Rs 4.10 a second bought |
Light at the clip's first frame: not darkened (s1 91-92 against 90; the HeyGen fault does not show here). Upright film comes out. All of it cost USD 1.48 by our own count (true figure: his usage page).
Pass rule: 1 yes. 2 needs his eye (MOTION_TEST_22DEC.mp4, key in out/run1/KEY_HIS_LOOK.txt). 3 yes at 480p; at 720p USD 0.25 over 25 at 23 starts, 18.04 when batched to 10.
PICK: Cosmos. Wan is whole but nearly still, and its runner smiles. Weak in Cosmos: dust can hide the man for a second; the car grows a second open door (s5).
