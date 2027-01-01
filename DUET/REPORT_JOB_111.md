Read: origin/desk/update2-1jan at c29b2708 against origin/main dc5e1682. May it become main: YES as it ships (MOVERS = modal runs none of the new buying), but mend fault 1 first or nobody may set MOVERS.

STATE (this push): parts 1 (money) and 2 (film lost or posted twice) read line by line; parts 3 to 5 follow in the next push.
Read: every changed line of the 33 files under whatifs/, tools/, .github/ (mission_control/ has no change). Nothing changed on the branch. Proofs ran on a copy and were thrown away.

1. MONEY, SURE (proven by a small test): a film whose machine is passed over buys EVERY scene from Google at 7 times the price.
   whatifs/paintalive.py:1003-1004 with :1667. When MOVERS names a bought maker, _stopped() no longer holds a film whose machine brake fell (or whose machine key is gone),
   so order() runs with the machine "idle". If that maker's door is shut at that hour and the month's machine money is short, every scene falls to the old
   "spill" road and is bought from Google (clip_omni_wide_5s, Rs 44.5 a scene). Test (20-scene fake film, brake fallen, longcat door shut, month short):
   20 of 20 scenes bought from Google = Rs 890; on main the film is held and pays Rs 0; through longcat it would be Rs 129. Only the film's own stop ends it.
   Smallest mend (proven: 0 bought, and all 32 tests of test_movers_1jan.py still green):
   -            elif not short: break
   +            elif not short or idle: break      # a machine passed over buys no Google scene in its place: the next maker's door opens again

2. MONEY, SURE (proven): the month is planned at a maker's price while that maker cannot be asked.
   whatifs/movers.py:135 scene_inr() takes paid() (named, not gone, not braked), not able() (key here and door open). With the longcat door shut, test:
   scene_inr() = Rs 6.4 and able() = [], so bought_inr(4.3 dollars) plans Rs 719; the film then buys Google (Rs 44.5 a scene, about Rs 4,970 for the same scenes) or
   stays still. short_usd() (paintalive.py:192) and scenecut._bought_back() (scenecut.py:82) hand the Shorts the films' machine dollars on that Rs 719.
   Smallest mend:  -    names = paid(); return inr(names[0]) if names else None
                   +    names = able(None); return inr(names[0]) if names else None
   How sure: the numbers are proven; that a Short then took a film's dollars is read, not run.

3. MONEY, READ: may a film begin is asked at the CHEAPEST maker, but the scenes go to the FIRST one in the cell.
   movers.py:150 carries() uses min(map(inr, names)); paintalive.order hands scenes to next_ in the cell's order. Cell "modal,clip_mischief2_wide_5s,clip_mischief1_wide_5s":
   begun on Rs 5.9 a scene (95 scenes = Rs 561), bought at Rs 11.7 (Rs 1,112): the film runs out under its stop and ends part still. The cell's own example lists the cheapest first.
   Smallest mend:  -        return bool(names) and min(map(inr, names)) * scenes_least() ...
                   +        return bool(names) and inr(names[0]) * scenes_least() ...

4. MONEY, READ, small: what a bought maker billed and never brought is not counted beside the film.
   paintalive.py:1219 adds len(got) * price only for clips that came home, and only after the whole lot of 12. Up to 4 billed empty answers a maker (LOST_MOST), and a lot
   killed half way, are missing from p["beside_inr"], which governor.py:953 adds into the month. The film's own stop is safe (it reads the real bill through _had).
   Smallest mend: count each clip in keep_() as it is kept, and add PA.great_inr(kind) for each key great() puts into p["great_lost"].

5. FILM LOST / POSTED TWICE: nothing found that loses or doubles a film or a post. Checked and refuted:
   - a killed job in the next maker's buying: the sale is written before the seller is asked and each clip is stored as it comes (great(), keep_); an unjudged clip stays in the archive and is looked at next visit, not bought again.
   - day two's title (daytwo.py:416-423): the new "doing" note is written before YouTube is asked; a killed job puts the same title on again, never a third one.
   - Shorts of a film he took down (release.py:1489, :1495) and its Part 2 (longlearn.py:166): now skipped; a Decisions tab that cannot be read raises and is caught by the caller (longcold.py:449-452), so nothing is sent.
   - Reels he posted by hand (breakout.py:279-292) only count and tell; nothing is posted.
   - the suite's 18 parts now start longest first, at most 14 at once (.github/workflows/checks.yml:138-141); the tests that pin the list now sort it.
