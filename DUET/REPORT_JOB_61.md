# Report of Job 61: the long film and the joined film (branch duet/job61-long)

Base: origin/desk/longset3-24dec with origin/desk/joins4-24dec merged in (storyshort.py and publicdoor.py keep both sides). No pull request, nothing merged, nothing paid. Every test ran offline (WI_FAKE=1).

## What runs, and its test (each red on the base, green here)
1. Set one is written anew from LONG_ONE_V2, its words in order, ten chapters (Saturday in two: a part holds 16 beats at most), the changes above the paper's table taken in. Set two has its Shorts' current texts. The film asks the viewer for one thing, once, a third to a half in; a written film with none or two is refused and the writer is told. tests/test_job61_long.py.
2. Price: at most 45 pictures and 12 clips; the 12 clips are where a face or a body acts; every other shot stands on a bought picture (same, take, near, flip, light) or on two Shorts side by side. tests/test_job61_long.py.
3. The maker counts its own money (storypics._counted, governor.film_holds and film_over), obeys reverse, layers, take, near, flip, light and the cut files at 1920x1080, is not held by the Short's PICTURES/CLIPS note, and calls the Shorts' own colour, sound and voice-check functions; a drowned voice is mixed once more, then held. tests/test_job61_maker.py.
4. The doors: setplan.month_room asks governor.max_long_videos before a plan and before a film; publicdoor.JUDGED_KINDS holds the long film's kind; the dashboard has its bar; the planner has a "thumb" field; a passed film goes public by itself, a refused one is mended once (its sound) or held with one card. tests/test_job61_doors.py.
5. The joined film (new whatifs/joinfilm.py): each time 12 finished story Shorts (made, passed, public, kept) stand in no joined film, one is made: the most seen first, its own opening, one spoken link between two stories, chapters, its own ending, title and thumbnail, at most Rs 150, never the same twelve twice. Its door check is code: size, length, loudness, chapters, no black or frozen picture at a join, opening or end. tests/test_job61_joined.py.
6. No old show: a planted court word in a title, a chapter, a line or the thumbnail is a fault; such a film is never sent and gets one card; no card or text of the long films names the show. tests/test_job61_doors.py.
7. A practice month: 31 days of ticks, one stand-in Short a day and one stand-in long film on day 9. The ticks alone sent the long film and made two joined films (on the days the 12th and 24th Short stood) and sent them. No Short in both, the Shorts' rows untouched, Rs 22 spent of a cap of Rs 6370. tests/test_job61_month.py.
8. LONG_OPEN point 10: film two's weak places (2:24 to 2:40, 4:09 to 4:39) are cut to near shots of their own pictures; no picture stands there over 3.5 s; nothing more bought.

## The price by line (set one, 43 pictures, 12 clips, with the paid voice)
- 26 Dec 2026: pictures Rs 329.6, clips 327.6, looks 47.5, voices 150.9, judge 55.0, script 0 = Rs 910.5.
- From 1 Jan 2027 (Google's Flash price step in models._flash_cells): looks 95.0, the rest the same = Rs 958.0.
- Why 43 and not 45: with the paid voice and January's prices 45 pictures cost Rs 979.6, over 976. I took the safer way: two more shots stand on an earlier picture (N46 on N25, N32 on N22). 44 would give Rs 972, too close.
- A film the writer writes adds about Rs 140 of script: with 12 clips it fits far fewer than 43 pictures; setfilm.room tells the writer how many.
- A joined film: script Rs 5.0, voices 30.3, check 0 = Rs 35.4 at most.

## Shots of the paper that lost their clip (8 of its 20)
1.1, 1.12, 3.10, 2.1, 2.12, 5.1, 5.8, N47. They are moved pictures now. 33 of the paper's 76 pictures are not bought; a test checks that each such shot stands on a bought one.

## What the sheets showed (DUET/JOB_61/, one frame every 5 s, stand-in pictures)
- The long film runs 9:09 (planned 8:57: the voices ran 12 s long, inside the 500 to 560 s window).
- Six places show one picture for 11 to 14 s through its near, light and flip shots (about 1:59, 3:42, 4:17, 6:57, 7:11, 8:20). The offline near finds no box and cuts to the middle, so here they look nearly alike; with the real look they crop to the thing named. Not mended: only new pictures would mend it.
- The stand-in clips look squeezed: the offline seller (media.py) makes an upright clip from a wide picture. The film's own code keeps the shape (setfilm._norm). Not mended: it is a Shorts' file and only a stand-in.
- The joined film: each Short stands upright in the middle of the wide frame over a soft darker copy of itself; the links are spoken over the last frame of the story before. A bored stranger sees a phone film in a TV frame. I read "wide frames from KEPT pictures and clips" as the Shorts' kept, hash-checked masters; re-cutting each Short from its own kept pictures is not built. The desk may rule.

## Red tests, named and left
- tests/test_settwo_file_24dec.py: the_file_is_read_and_only_the_money_holds_it, the_files_give_set_one_first: Shorts 1 and 2 of set two carry the hard fault "price" of update 2 (18 pictures and 18 clips, Rs 357 over a Short). Red on the base too; their Shorts' own texts must change, not the test.
- In the 118 test files that import or name what I changed (about 3,200 tests): 48 red, every one red on the base too, so named and left: test_repair_yes_24dec (19), test_job63_repairs (19), test_v12_b10 (4), test_ownhand_24dec (3), test_onepr_g (1, the name mark), and the two above.
- Changed by me to the ruled recipe: three tests of test_set_plan.py (the writer is told the smaller of the cell and 45/12; the old lantern film keeps its own size and gets its one ask); my own capsys print (test_v12_floor's serial runner).
- test_job61_month takes 6 min alone; beside three other workers it ran past the 900 s timeout once.

## Not checked
- The real near crop, real wide clips, the real voice length and the real writer of a joined film (all offline stand-ins).
- Short 3 of set two is titled "Your Ex" though the two are a couple: its title is the Short's own story file, not changed here.
- storytake's offline near answer has no "box" (a warning every near shot): left, it is a Shorts' file.
- The judge versions did not move: filmjudge 6c6385c10ac3, setjudge 98210e8ceb9c, before and after.

## Lines touched in files the Shorts use
storytake.py 73 (scale to the layer's size); storylayer.py 12 and 20-27 (a size() context); fakes.py 615-621 and 628 (the join writer's offline answer); publicdoor.py 354-355, 664-672, 697; governor.py 494-497; dash.py 643-645 and 1262-1264; setjudge.py 195-196.
