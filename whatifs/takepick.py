"""The take pick: code throws out the takes of a felt shot that are broken, still, the wrong way, the wrong man or the wrong gear, and finds the second in which it happens. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

# ---- THE BARS (FELT_MACHINE ruling 2, "THE EXAM"). Typed 23 Dec 2026 BEFORE one take was measured and never moved after a result.
BARS = {"kept_out": 1 / 20,          # code throws out at most 1 kept take in 20
        "caught": 0.70,              # of the takes labelled with a fault of CATCH, this share is thrown out
        "shots": 20}                 # fewer examined shots than this = the exam is void, whatever it says
CATCH = ("still", "wrong_way", "wrong_man", "broken_body")      # the labels' own words for the ruling's "still, frozen, wrong way, wrong man, broken"
# Tuned on the odd shots, examined once on the even ones: the shots of the CLIPS sorted by name, the first = odd. A picture goes with the half of its shot (one shot never in both halves).
# "The second overlaps": two numbers, no bar in the ruling - any overlap at all, and at least half of the picked second inside used_from_s..used_to_s - each beside its chance (the same
# length laid at every place it could stand in that clip).
# The kept one first (a finding, no rule): shots with a kept take and 2 or more takes that pass; the measures are RANKERS, typed here before any was read.
RANKERS = ("amount", "peak", "contrast", "face_size", "sharp", "light", "zoom", "same_man")
