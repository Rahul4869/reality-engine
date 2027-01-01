Read: origin/desk/update2-1jan at c29b2708 against origin/main dc5e1682. May it become main: YES as it ships (MOVERS = modal runs none of the new buying); mend 1 before anybody sets MOVERS, and 2 soon (it is live as it ships).

STATE: all five parts read line by line (first push 05:52 UTC after parts 1 and 2; this is the end).
Read: every changed line of the 33 files under whatifs/, tools/, .github/ (mission_control/ has no change). Nothing changed on the branch. Proofs ran on a copy and were thrown away.
Its own 10 new test files pass here: 118 passed (test_movers, takepick, truecolour, deedlook, k69_1 to 4, readers, no_missing_module). The rest of its suite was not run.
1. MONEY, SURE (proven by a small test): a film whose machine is passed over buys EVERY scene from Google at 7 times the price.
   whatifs/paintalive.py:1003-1004 with :1667. When MOVERS names a bought maker, _stopped() no longer holds a film whose machine brake fell (or whose machine key is gone),
   so order() runs with the machine "idle". If that maker's door is shut at that hour and the month's machine money is short, every scene falls to the old
   "spill" road and is bought from Google (clip_omni_wide_5s, Rs 44.5 a scene). Test (20-scene fake film, brake fallen, longcat door shut, month short):
   20 of 20 scenes bought from Google = Rs 890; on main the film is held and pays Rs 0; through longcat it would be Rs 129. Only the film's own stop ends it.
   Smallest mend (proven: 0 bought, and all 32 tests of test_movers_1jan.py still green):
   -            elif not short: break
   +            elif not short or idle: break      # a machine passed over buys no Google scene in its place: the next maker's door opens again
2. WHAT A VIEWER SEES, READ (the words proven): after a refusal that names standing up, the next order forbids standing up, also where standing up IS the deed.
   whatifs/paintalive.py:496 (new line in seen_of). seen_of("the king stands up and his crown vanishes", 1) now ends "Whoever sits stays seated to the last picture.";
   flowplan.other_way and lookfirst.words put it into the second order of that scene. A scene whose deed is "the king rises from his throne" is then told to stay seated:
   the deed is not done, and the judge's "ok" passes it (his word on the deed is not used, see 5). How sure: the sentence is proven; what the machine then makes is not.
   Smallest mend: give seen_of the scene's own words and add the line only when they do not send anybody up (takepick.UP, as the sorter does):
   -    if re.search(r"\bst(?:ands?|ood|anding) up\b", w, re.I): out.append(...)
   +    if re.search(r"\bst(?:ands?|ood|anding) up\b", w, re.I) and not TP.UP.search(told): out.append(...)      # told = the scene's deed, passed by its two callers
3. MONEY, SURE (proven): the month is planned at a maker's price while that maker cannot be asked.
   whatifs/movers.py:135 scene_inr() takes paid() (named, not gone, not braked), not able() (key here and door open). With the longcat door shut, test:
   scene_inr() = Rs 6.4 and able() = [], so bought_inr(4.3 dollars) plans Rs 719; the film then buys Google (Rs 44.5 a scene, about Rs 4,970 for the same scenes) or
   stays still. short_usd() (paintalive.py:192) and scenecut._bought_back() (scenecut.py:82) hand the Shorts the films' machine dollars on that Rs 719.
   Smallest mend:  -    names = paid(); return inr(names[0]) if names else None
                   +    names = able(None); return inr(names[0]) if names else None
   Sure: the numbers are proven; that a Short then took a film's dollars is read, not run.
4. MONEY, READ: may a film begin is asked at the CHEAPEST maker, but the scenes go to the FIRST one in the cell.
   movers.py:150 carries() uses min(map(inr, names)); paintalive.order hands scenes to next_ in the cell's order. Cell "modal,clip_mischief2_wide_5s,clip_mischief1_wide_5s":
   begun on Rs 5.9 a scene (95 scenes = Rs 561), bought at Rs 11.7 (Rs 1,112): the film runs out under its stop and ends part still. The cell's own example lists the cheapest first.
   Smallest mend:  -        return bool(names) and min(map(inr, names)) * scenes_least() ...
                   +        return bool(names) and inr(names[0]) * scenes_least() ...
5. WHAT A VIEWER SEES, READ: a question is paid for and its answer thrown away, not even written down.
   paintalive.py:40 DEED_BELIEVED = False, :618 adds ASK_DEED and the deed lines to every question that holds a large clip; :625-629 keep the answers only when DEED_BELIEVED.
   So the judge is asked, for the first scene and the great scene of every film and every scene of its Short, how the deed is seen, where it strikes and which neighbour fits;
   nothing of it is kept (each clip says "unjudged"), so no later proof can be made from real films either. Cost small (the large looks: Rs 4 to 8 a film, with the pictures).
   Smallest mend (ask it only when used):  -  (ASK_DEED + "\n".join(deeds) if deeds else "")   +  (ASK_DEED + "\n".join(deeds) if deeds and DEED_BELIEVED else "")
6. MONEY, READ, small: what a bought maker billed and never brought is not counted beside the film.
   paintalive.py:1219 adds len(got) * price only for clips that came home, and only after the whole lot of 12. Up to 4 billed empty answers a maker (LOST_MOST), and a lot
   killed half way, are missing from p["beside_inr"], which governor.py:953 adds into the month. The film's own stop is safe (it reads the real bill through _had).
   Mend: count each clip in keep_() as it is kept, and each key great() puts into p["great_lost"].
7. MONEY / VIEWER, READ, low: a bought clip of the next maker is thrown away by code alone, against the line's own words.
   paintalive.py:1091 paid = name starts with "great_" or the key is in own; a next maker's file is named "moved_clip_..." (:1214, movers.make), so the sorter's "no" (letters,
   somebody stands up) refuses a clip that was paid (Rs 5.9 to 11.7) and it is bought again in another way. The sorter's "no" was right 0 wrong in 57 on real takes, so this
   may be the better rule; then mend the comment. Else:  -  .startswith("great_") or key in own   +  .startswith(("great_", "moved_")) or key in own
8. ALONE FOR YEARS, READ: DEED_BELIEVED (paintalive.py:40) is a word in the code, not a cell: the deed, the blow's second (paintfilm._on_strike) and the neighbour that fits
   (paintalive.cover) stay switched off until a coder edits the file; no alarm, no date, no count tells anybody when enough was seen. With 5, nothing is being gathered meanwhile.
   Smallest mend: a cell (default FALSE) read where DEED_BELIEVED is read, and the answers written down beside "unjudged".
9. DAY TWO, READ, low: a title YouTube refused is tried again unchanged every later day. daytwo.py:416-423: "doing" is saved before YouTube is asked and kept when it refuses;
    the next day the same title comes back as "again" and skips the list of titles already tried. Harmless for a film that is not public yet (the wanted case); for a title
    YouTube itself refuses it is asked again each day of the window (about 7) and then again at the second change. Smallest mend, on a refusal drop it:
    +        (on that refusal, before return) rec = {k: v for k, v in rec.items() if k != "doing"}; _save(fid, rec, now)
10. FILM LOST / POSTED TWICE: nothing found that loses or doubles a film or a post. Checked and refuted:
   - a killed job in the next maker's buying: the sale is written before the seller is asked and each clip is stored as it comes (great(), keep_); an unjudged clip stays in the archive and is looked at next visit, not bought again.
   - day two's title (daytwo.py:416-423): the new "doing" note is written before YouTube is asked; a killed job puts the same title on again, never a third one.
   - Shorts of a film he took down (release.py:1489, :1495) and its Part 2 (longlearn.py:166): now skipped; a Decisions tab that cannot be read raises and is caught by the caller (longcold.py:449-452), so nothing is sent.
   - Reels he posted by hand (breakout.py:279-292) only count and tell; nothing is posted.
   - the suite's 18 parts start longest first, at most 14 at once (.github/workflows/checks.yml:138-141); the tests that pin the list sort it.
REFUTED IN PARTS 3 TO 5 (looked for, not found):
- colours: a red 200,40,30 painting through truecolour.lead + CODED comes back 200,39,28 (PNG) and 197,38,27 (JPEG), tagged bt709; OpenCV reads of old untagged clips stay as they were.
- the sorter costs 0.27 s a 5-second clip here; large looks are counted in looks_inr; a bought maker: room asked before each lot, two sales a scene at most, time asked first.
- SECRETS: no key, name, address, sheet id or story text in the 57 changed files (searched every added line); logs of MOVERS print 40 scrubbed letters of the cell.
- a film begun under the old code: its machine clips mark its first lot passed; a next maker's clips never do (step, "by"); a machine brake written before still holds.
