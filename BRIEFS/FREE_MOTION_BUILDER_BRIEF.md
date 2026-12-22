# BUILDER BRIEF: free motion on Modal (help desk 3, 22 Dec 2026). Rules: 00_ONLINE_RULES.md.
WHY: the owner compared our HeyGen clips with NVIDIA Cosmos3-Super-Image2Video-4Step, makers hidden, and picked Cosmos in 3 of 3 pairs; two more clips "good". It moves 2-3 times more, starts sooner, and a January of 1,170 s costs about USD 18.50 of Modal's USD 30 free credit a month. HeyGen costs about Rs 4.10 a second of his budget.
BASE: branch desk/freemotion-22dec, cut from origin/desk/motion-22dec (every shot starting before second 9 is a clip there; read its report and P1_RULING.md first).
READ: FREE_MOTION_RESULT.md (measured), FREE_MOTION_TEST.py (it RAN and works: pins, images, load, call, meter - reuse its parts), P1_MOTION.md where you need prices.

## WHAT MUST BE TRUE
1. ONE PLACE: Cosmos is one more maker of a still-to-clip, chosen where today's makers are chosen, with the same checks after it (length, dead clip, the eye on the clip, light of the first frame). Shots, words and order are planned exactly as before.
2. BACKUP: no key, no credit, a busy machine, a time-out, a bad clip twice: that shot goes to today's maker inside today's money stops. Free motion never holds, delays past 20 minutes, or fails a Short.
3. MONEY: Rs 0 of the month's rupees while the credit pays. A month's own count in USD in the Sheet, written before and after each run, a stop at cell FREE_MOTION_USD_MONTH (default 18), counted high, never low, and it survives a crashed job (see Meter in the test). Every GPU second after his credit would be his card: so the stop is checked BEFORE a machine starts and again inside it, and Modal's own function time-out is set from it. All other money stops unchanged.
4. ONE START A SHORT: loading takes about 3.5 minutes, so all clips of a Short go in one call, one machine, closed at once after it. Clips come back as files; nothing of ours stays on Modal but the model's weights.
5. SIZE: 832x480 is what he approved. The first 9 seconds may be 1280x720 (sharper) only if January at 23 Shorts stays under USD 22 with it: show the sum.
6. THE FREED MONEY is not spent by this change. State what January's month would then have over, at file:line, and stop there.
7. PUBLIC LOGS: the repository and its Actions logs are PUBLIC, and Modal's client prints a run link that contains the owner's workspace name. That line, and any workspace name, must never reach a log: silence the client's output (a test holds it). Keys only as GitHub secrets MODAL_TOKEN_ID and MODAL_TOKEN_SECRET, named in the workflow, never printed.
8. SWITCH: cell FREE_MOTION_ON, default FALSE. It is switched on only after one real proof from GitHub: build that as its own hand-started step (three stills we own in the repository, own stop USD 1.50), which writes pass or fail and the USD. Do not start it.
9. ITS OWN TROUBLE is told once in plain words, at most one line a month, and leaves the screen when it is over.
## ORDER
A. First commit, within your first hour: DUET/DESIGN_FREE_MOTION.md, one page: the places at file:line, the money sum for December and January, what could break. Push it, then go on; help desk 3 reads it meanwhile.
B. Then build, tests red first with a fake Modal: chosen, refused by the stop, busy, dead clip twice, crash in the middle, no key, silent logs.
C. DUET/REPORT_FREEMOTION.md: what works with its live caller at file:line, what is not proven, what he has to do.
No pull request, no workflow started, no paid call, no new monthly cost.
