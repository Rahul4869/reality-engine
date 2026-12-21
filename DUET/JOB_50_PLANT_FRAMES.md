DUET JOB 50 - OUR DESIGN PLANTS ARE CUT INTO FRAMES AT THE SHOT EDGES WE MADE, NOT RE-DETECTED. Read DUET/QUEUE_RULES.md first.
MODEL: Opus. STOP: USD 20. START: now. BRANCH: duet/job50-plantframes from origin/main.
FILES: whatifs/stillsproof.py (frames, _films only), tests/test_job50_plant_frames.py.
FACT (RAN, run 50795489913 on main 829b1331, 21 Dec): calibrate mode stills stopped at Rs 0 before any look: "one shot is no set"
(stillsproof.py:78). _films (~220) builds each design plant with filmjudge.design_plant (filmjudge.py:492: DESIGN_SHOTS 6 shots of
DESIGN_SHOT_S 1.2 s, 360 wide), then frames() RE-DETECTS its shots with filmjudge._cuts at SCENE_T 0.30. A plant whose shots show the
same figure (splice of two banked clips of one figure, or the 'hue' plant) gives under 2 detected cuts, so the proof can never run.
DONE (least change): frames(path, out_dir, edges=None): when edges are given, the middle frame of each [edges[k], edges[k+1]] is cut and
_cuts is not called; with edges None it behaves exactly as now (THEIR films and our real films keep the cut reader). _films passes
edges = [k * FJ.DESIGN_SHOT_S for k in range(FJ.DESIGN_SHOTS + 1)] for every plant. Nothing else changes: no money, cell, bound or
filmjudge.py line. version() of stillsproof moves only if the hashed body moves; say which in the PR.
Tests (no ffmpeg needed where the suite stubs it; else make a 6-shot plant of two solid colours of near-equal luma): a plant whose
shots _cuts cannot see still gives 6 frames; edges None keeps today's path (a 1-shot film still raises "one shot is no set").
Before the PR: run every checks.yml step locally (QUEUE_RULES). PR TITLE: "Our design plants are cut at the shot edges we made
(Duet job 50)". Then comment "ABOUT TO MERGE <head sha>". Do not merge. Do not start any workflow.
