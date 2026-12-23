# REPORT FELTM (23 Dec 2026): the free machines of a felt film. Branch desk/feltm-23dec
SECOND PIECE (23 Dec, 08:00 IST): ONE START SERVES SEVERAL ASKS. `freemotion.film(job)` -> .pictures(jobs), .edit(jobs), .clips(jobs), .close(); each answers {ok, usd, files, note}, never raises. K has it in the agent's job already; since then Film books each ask on the tab itself and prices a warm ask without a start: K copies cloud_*.py and freemotion.py anew.
| the scene machine, really run once, bill USD 0.137 (counted 0.205) | seconds | counted |
|---|---|---|
| first ask, two pictures | 63.6 | USD 0.111 |
| second ask, 12 s later, warm | 9.0 | 0.030, the wait in it |
SAVED by the second ask: 55 s, about USD 0.046 (a load of 0.063 less 0.017 of waiting). Edit (about 50 s, 0.055) and clip (100 s, 0.23) are only counted.
THE WAIT: a second of it costs what a second of loading costs, so waiting longer than the load loses even when the next ask comes: scene 50 s, edit 50, clip 100. Cell FREE_MOTION_WAIT_MIN (minutes, for all; K adds it; empty = these).
NONE STAYS UP: closed by close(), by the wait, by the job's end however it goes, by the film's money. Seen red first. Real: the client was killed hard; the machine ended itself within 34 s (wait set to 30); Modal noticed the lost client only 2.5 minutes later.
THE GUARDS stand in clips() itself, both roads, no switch: words, then a look at first and last picture; no answer = no clip. The agent's film asks filmtools.seen (Claude), the Short's road the picture eye (Gemini: about 8 more looks a film; the free proof now holds that key).
THE TAKES lie on the volume "felt-takes" in a folder of the run (`Film.run`); `freemotion.fetch(run, to)` brings them: done really. Nobody empties it yet.
REAL SOUNDS: whatifs/realsounds.py, 27 CC0 recordings (26 of FSD50K at one fixed commit, no key, checksums, and the breath shipped before), licence and maker checked per clip in the metadata by `python -m whatifs.realsounds`. man1-..., man2-... = one maker each; the four gasps may be four men. NO EAR HAS HEARD THEM. For K: DUET/FELTM_FOR_K.patch (the sound tool reads the shelf first); the description needs `realsounds.credit(realsounds.used(wd))`.
NOT PROVEN: warm edits and clips, two machines up at once, a machine Modal takes away: offline only.

FIRST PIECE. Two real starts, five orders came home, not forty.

## The worst first
1. THE MONTH'S STOP must be 25 (K has set it): the account's own meter stands at USD 18.14 and is asked before every start. Room for one film of 4.00 and part of a second in December.
2. A FILM AS K COUNTS IT PASSES ITS USD 3.60. An edit that reads TWO pictures (scene + man) takes 68 s, not 44. kinds.json counts 44 for all and asks 3 tries: 8 x 3 = about USD 2.1 counted for that start alone. My code stops an edit start at USD 1.60: every shot gets its first two tries, the third is lost. Way out, best first: one picture an edit (ICE_LESSONS says the same: 44 s, and the man stays); or 2 tries.
3. THE CLIP MODEL'S OWN SAFETY CHECKER IS OFF. It lives in a gated repository (nvidia/Cosmos-1.0-Guardrail) that asks to accept a licence; not accepted. In its place, before a clip: packaging.ad_risk on the words of every order (scene, edit, clip), and K's order of work, where clips are asked after the stills look. K's nine kinds' plain words all pass ad_risk. The owner can accept that licence if the desk wants the checker.
4. NOT PROVEN ON THE REAL MACHINE, only offline: a clip from a first to a last picture (the hand's ten.py did it; my code gives the same call), a clip with both a parent and a last picture (nobody has done it), remakes, orders over two jobs, the fetch of the weights (they lay there already).
5. NOBODY HERE HEARS. The heart and breath track is right in time and level by measurement; whether it is felt is for the owner's ear.
6. The proof wrote to a stand-in Sheet, so FREE_MOTION_PROOF on the real one is still empty and freemotion.on() stays no. K's calibrate mode must run `python -m whatifs.freemotion proof felt` once: about USD 0.50 on the bill, 0.7 to 0.95 counted.

## The real proof (23 Dec, 06:27 to 06:34 IST; one start of each machine; stop USD 0.80)
Bill by start, Modal's own report: scenes 0.073, edit 0.127, clips 0.296 = USD 0.50. Meter 17.04 before, 17.43 after. (It lags: 17.85 ten minutes after the end, then down.)
| what | seconds each | price each | one start costs besides |
|---|---|---|---|
| scene 1152 x 2048 (Ming) | 3.3 | USD 0.0043 | model in after 46 s: 0.06 |
| edit 928 x 1664, two pictures (Qwen) | 85 as the first of a start; 68 after it (ice film's log), 44 with one picture | 0.09; 0.074; 0.047 | after 30 s: 0.035 |
| clip 97 frames 720 x 1280 (Cosmos3) | 32.5 as the first; 15.5 after it (hand's log) | 0.076; 0.036 | after 80 s: 0.19 |
| the 57 frames that go on from it | 8.2 | 0.019 | same start |
The pictures were looked at: two clean scenes; the edit kept pose, framing, light and frost. The follower's first five frames are the parent's last five (0.4 to 0.5 grey steps of 255 apart). FAULT SEEN: the edit was given an EMPTY place as "the man" (my mistake: own3_plain.jpg), so it made a bearded man of its own. The proof now takes own2_face.jpg; "the same man" is therefore not proven by this code.
The clip start was at first refused at home (the counts of the first two were high and left too little of 0.80), with no machine asked; then started once.

## What is built
- cloud_pictures.py: scenes_it (H100) and edits_it (RTX PRO 6000), model, commit and licence beside each; the first try of every shot before the second of any; weights of another commit are fetched anew.
- cloud_motion.py `takes`: all clips of a film in one start; tries by seed; a chained clip waits for its parent's pick (takepick.code, laid beside the file when it is in the tree; without it nothing is thrown out); at most 4 remakes a start and 2 a shot; two breaks in a row end the start.
- freemotion.py: pictures(jobs, episode), clips(jobs, episode) as fixed; the old clips(ep, jobs, wd) works as before. All takes, the faulty ones by name too, stay in WORK/free_takes/<episode>/.
- THE MONEY: the row stands in the Sheet at its most before a machine is asked; refused when the film's stop, the month's stop or the account's own meter has no room for one try of each; the machine ends itself at its money; the time-out is made of the same money. A felt start now counts 15 s for what nobody sees (the bill shows 3), not 60: 1.2 to 1.3 times the bill instead of 2.
- THE BODY IN SOUND: whatifs/bodytrack.py, Rs 0. Heart 96 to 172 a minute, breath every 2.3 to 0.95 s, rising to the worst shot and back at the start's level at the end; both silent in the hush before a hit; in the held breath the heart alone. The breath is a real man's: seven breaths out of two CC0 recordings the ice film used (whatifs/data/breath/README.txt). No voice take need be bought. To hear it: `python -m whatifs.bodytrack out.wav`.

## What K changes
2. kinds.json "meter": edit.take_s 68.5 where two pictures are read, or one picture an edit. clip.load_s 140 is enough (212 is the older start's); scene.load_s 80.
3. The track, before AB.mix: `bed = bodytrack.lay(pl, tl.get("units"), bed, os.path.join(wd, "bed_body.wav"))` under FELT_BREATH_ON.
4. The artifact of a run: WORK/free_takes/ as well.
5. takepick.py must be in the tree with P's later rule (only dead files rejected).

## Tests
test_feltm_film 24 (each of the machine's clocks, the leash, the shared money and the look broken once: red), test_feltm_sounds 5, test_feltm_takes 22, test_feltm_body 7, test_job_imports 3, test_docs_current + test_v12_b0b 58: green. K's whole agent job ran green offline over these files in a scratch copy. Job 58's own: 57 green, 1 red, the same one on the base (test_a_rehearsal_never_reaches_the_real_machine: it sets HOME, which Python does not read on Windows). The whole suite was NOT run. Versions unmoved: filmjudge 6c6385c10ac3, topicgate fd6dc0647683, stillsproof 08c469298573. Job 58's machine tests now also run on Windows (the fake client no longer needs fork).
