# COLD PATCH READ 4 (29 Dec) - base S/wtoc18 1f006da4
Line numbers = the file AFTER the named base patch. SURE = run or followed to the caller; SUSPECTED = read only.
Pytest NOT run here (only small snippets); the "passed" counts in the patch folders are the coders' own.

## VERDICTS
| patch | verdict | base |
|---|---|---|
| A click kept | JOIN WITH MENDS | res223/part-1 |
| B making-of | THROW AWAY (keep only the caption-3 hunk) | res224 |
| C hero's voice + first tries | JOIN WITH MENDS | res228/part-0 |
| D force band | JOIN WITH MENDS (as it is, no force band is ever drawn) | res226/part-0; NOT part-1 |

===========================================================================
## A. THE CLICK IS KEPT - res223/part-1
Why not part-0: its prompt rule names a "line marked click" that is never marked for the model (sham); its pick() lets a
late picture beat an early one.
Order: law, mark, cell, idea start seconds, pick order, click_s on the record = done. Lessons reading = missing.

A1 SURE, R-K8 broken. comicwrite.py:1974-1990. A remaining law-16 fault ends in `if F: raise NotReady` = the whole paper
goes back to the shelf; a Held in that mend call does the same. Viewer: no film. Money: paid paper thrown away.
  filmlaws.py, after _click_kept (:240):
    def click_faults(paper): return _click_kept(_Film(paper or {}, "long"))
  comicwrite.py:1974-1977:
    soft = set(FL.click_faults(judged(lines)))
    broken = [x for x in FL.faults(judged(lines), "long") if not (n and x in soft)] + sound_faults(lines) + tail_faults(lines) + told
    if not broken: break
    optional = all(": dare:" in x or x in soft for x in broken)
    was = lines, chapters
    try: lines, chapters = laws_step(lines, chapters, broken, purse, ask, book, "laws" + (str(n + 1) if n else ""), optional=optional)
    except Held:
        if not all(x in soft for x in broken): raise
        break
  comicwrite.py:1989:
    soft = FL.click_faults(judged(lines))      # a note, never a stop (R-K8)
    F = E + [x for x in counts(lines, estimate(lines), spine=spine) if not LS.is_warning(x)] + [x for x in FL.faults(judged(lines), "long") if x not in soft]
    if soft: log(f"comic writing: the click is not kept, a note: {soft[0][:120]}", "WARN", getattr(purse, "ep", None))
  (import log there as the neighbouring functions do.)
A2 SURE. loudcover.py:170 sorts only "by 10 s / later"; only the first FIRST=3 ideas are bought, so a 40 s idea can be
bought ahead of a 25 s one.
    out.sort(key=lambda x: 0 if x["at_s"] <= 10.0 + 1e-6 else 1 if x["at_s"] <= 30.0 + 1e-6 else 2)
A3 SURE. Lessons never see click_s: comicfilm.paper_of (:2232) hands on only clock, seconds. Order point missing.
  comicfilm.py:2232:
    return dict(d.get("script.json") or {}, **{k: d["comic.json"][k] for k in ("clock", "seconds", "click_s") if k in d["comic.json"]})
  lessons.py, in paper_features (:486), where `out` is filled:
    c = (paper or {}).get("click_s")
    if isinstance(c, (int, float)): out["click_kept_by_10"] = "yes" if c <= 10 else "no"
A note, SUSPECTED: the new law line makes waiting papers look "old law" (comicwrite._points, comicfilm._old_law): up to
3 waiting papers may get one more paid re-mend. Painted-stills fallback leaves click_s empty. Say both when joined.

===========================================================================
## B. MAKING-OF - THROW AWAY
B1 SURE, worst. scenecut.py:119-124 + 296-301: forwhom_plays writes a FAKE views=100 on five rows and replaces their
"line" with "For the friend who ...". No Instagram caption is changed at all. These rows feed ig_line_watch ->
line_verdict, live from breakout.py:237: invented numbers can switch the Instagram search line off for good.
B2 SURE, sham. makingof.py: run() (:124) has no caller; make() (:106) only builds a dict with invented ids and a
hard-coded "fault". No film, voice, upload, playlist or money. It stores views 0, which would block every later one.
B3 SURE. proof.py:912-923 changes the APPEAL film's caption 8 to YouTube (not ordered): the line saying AI tools are
used is gone and "We write, speak and paint our own" is claimed. False to YouTube, in the money appeal.
B4 SURE. proof.py:47-76 adds a word gate that raises RuntimeError in appeal() (callers lastday.py, cli.py) on plain
words ("code", "screen", "rules"): a new check that can stop the appeal film.
B5 SUSPECTED. The painted caption 5 is unreachable: the triplet loop in appeal() skips painted films first.
TAKE ONLY: proof.py:44 `CAP3 = "We write more than one version and keep the stronger one."` and at :794-795
`cap3 = CAP3`. Nothing else (not caption 8, not the gate, not the new cells); test_proof_27dec keeps the old caption 8.
Whole order pl124 except caption 3 = MISSING; tell him by name.

===========================================================================
## C. HERO'S VOICE + FIRST TRIES - res228/part-0 (part-1 is red)
C1 SURE, worst. comicfilm.py:680-703: the hero's voice is used only if a speaker is literally called "hero"/"you".
The writer names its heroes, so a heroine named Mira keeps whatever it wrote. No effect on a real film.
C2 SURE. A written "voice" beats hero_kind (order: hero_kind first). One mend for C1+C2:
  rename hero_voice -> hero_said; its last line `return "HE"` -> `return ""`; add
    def hero_voice(paper): return hero_said(paper) or "HE"
  comicfilm.py:679:  said = hero_said(paper) if isinstance(paper, dict) else ""
  in the `v =` line:  v = (said or explicit.get(key(n)) or ("HE" if n.lower() in ("hero", "you") else "")) if key(n) == "hero" else CAST_VOICE.get(n.lower())
  in the `own =` line: the same expression for own.
  last loop: pick((said or "HE") if key(w) == "hero" else CAST_VOICE.get(w.lower(), ""))
  The test line "an explicit one stays" must turn round when hero_kind is given.
C3 SURE. Silent in practice: it reads look/appearance/description and figure sheets; the writer's people have
name/want/habit/voice and sheets come after the voice. hero_kind is written by "another job": nothing in this base
writes it. In hero_said, after the look words (mend SUSPECTED for a want like "beat him"):
    if not sex and isinstance(hero, dict):
        m = re.search(r"\b(she|her|he|his|woman|man|girl|boy|mother|father)\b", f"{hero.get('want') or ''} {hero.get('habit') or ''}", re.I)
        if m: sex = "her" if m.group(1).lower() in ("she", "her", "woman", "girl", "mother") else "him"
  (age stays from look/hero_kind only: "save her child" would give CHILD.)
C4 SURE. comicfilm.py:620 _OLD: "a man of forty years old" -> OLDMAN. Before the two age searches:
    text = re.sub(r"\b[\w-]+[- ]years?[- ]old\b", " ", text)
C5 SURE. A half-voiced film changes voice mid-film: kept voice<k>.json pieces stay, later ones get the new cast.
  comicfilm.py, in speak() before :811:
    if not os.path.exists(os.path.join(wd, "voice0.json")): p["hero_new"] = 1
    paper = paper if p.get("hero_new") else None
  and :2832:  cast = _cast(lines, people, (q.get("paper") or {}) if p.get("hero_new") else None)
C6 SURE, half sham. firsttry.py:45-55: a sheet's second go is read only from Text_Batches "piclater|..|1", which exists
only with PICTURE_HALF_PRICE_ON (FALSE). Normally: no retry, Rs 0, "all right". The keys script_again, voice_again,
sound_again, *_again_inr, first_try_money, cover_again are written by no code.
  paintbuy.py, buy_sheet, after the money gate (~:205):
    if force:
        try:
            from whatifs import setplan as SPL
            SPL._row("sheetagain", f"{ep}|{sid}", None, json=SPL._js({"inr": sheet_inr()}))
        except Exception as e: log(f"second sheet not counted ({scrub(e)[:80]})", "WARN", ep)
  firsttry.count(): take retried/money from the "sheetagain" rows whose id starts fid+"|" (read as record() reads its
  own rows); in row_line leave out ", Rs N" when money is 0.
C7 SURE. A paper refused at the script is counted "all right" (total = 6 + sheets whatever was reached). Count only
steps the film's job rows reached; the step it was given up at is not right.
Order: voice = half until C1-C5; count = half; "why" = step names only; dash + weekly line = done.
If C6/C7 are not typed: join with FIRST_TRY_ON FALSE (voice only).

===========================================================================
## D. FORCE BAND
Which is the reference drawer (oc/band_ref.py)? part-1's paintband.py is a near-verbatim copy. part-0's is a rewrite.
BUT part-1 is unusable, SURE (rendered):
 - paintlive Force.paint multiplies the path by the PICTURE's size, not the frame's: a 1376x768 field on 960x540 puts
   [.92,.60] at [1.32,.85]. Its test passes only because picture and frame are the same size there.
 - width = width x path size (.3 -> 0.08 of the picture); "break" empties the band in the same frame, no pieces.
 - paintband is not in cloud_paint.PAINT_MODULES while paintlive imports it at the top: every painted segment on Modal
   would fail at import.
 - no alpha premultiply: green would be added round the edge (SUSPECTED, not seen at that width).
What part-0's drawer lost against the reference: head, lit glow, torn tongues (all need head/lit pictures, which NEITHER
wrapper passes: dead anyway), the flicker reduced to brightness, sway replaced by the breath cells, a tighter and fainter
shadow, 1 strip step for 3. Rendered side by side with my test texture: nearly the same picture. Keep part-0 whole.

D1 SURE, worst. "force band" is not in paintbuy.SHEET_KINDS. The default road buys nothing and marks the sheet failed
(few sheets -> the film drops to the stage way); with PICTURE_HALF_PRICE_ON it pays, then refuses. And cut() rejects
every field because a band must touch left and right (run: "crosses its field edge"). No force band can reach a screen.
  paintbuy.py:9    SHEET_KINDS = ("figure", "faces", "place", "things", "move", "back", "force band")
  paintbuy.py:324 (painter's file :347, there `elif`):
    if min(edges[:2] if kind == "force band" else edges) < EDGES_MIN:
  (with both, cut ok True.)
D2 SURE. paintplan.py:2102-2106 strips the path's third number and "far": the band is one width everywhere on the live
road (the fault the order was written for).
  :2102  ... pts.append([float(p[0]), float(p[1])] + ([float(p[2])] if len(p) > 2 and _numv(p[2]) and p[2] > 0 else []))
  after :2104  kw["far"] = l.get("far", "first"); kw["speed"] = float(S("PAINT_FORCE_SPEED", float)); kw["breath"] = float(S("PAINT_FORCE_BREATH", float)); kw["hz"] = float(S("PAINT_FORCE_BREATH_HZ", float))
  paintshot.py:44  add "speed", "breath", "hz" to the copied keys.
  paintlive.py:267-269  read the layer first (core is NOT shipped to Modal, so there the cells are never read today):
    self.speed = max(.6, float(self.L["speed"] if "speed" in self.L else _force_cell("PAINT_FORCE_SPEED", .7, float)))
    (same form for amp/"breath" and hz/"hz")
  Also say in menu()/shots_system(): "a point may carry a third number: the band's width there (share of the picture)".
D3 SURE. Sheet not ready or not bought: info(field) raises, the whole shot becomes the safe shot - worse than today's
roar piece.
  :2111  if field and (files.get(field) or {}).get("pic"): layers.append(force_from_piece(l, field))
  before :2106:
    if not (files.get(field) or {}).get("pic"):
        layers.append(PS.piece("hit", at=pts[0][:2], t0=float(l.get("from", 0.0)))); continue
  (run after D1-D3: cut ok, sizes kept, tapered band grows and breaks, both not-ready cases give "hit".)
D4 SURE, R-K8. paintplan.py:665 fault + :1420 and :1525: still there after the re-ask, the model's shot is replaced by
the safe shot, although plan() mends it itself.
  :1420  bad = {int(m.group(1)) for f in faults if "force" not in f for m in [re.match(r"shot (\d+):", f)] if m}
  :1525  the same `if "force" not in f` after `for f in shot_faults(...)`.
  Then plan() must clamp, or paintshot.check raises -> safe shot. Before :2106:
    sec = float(shot.get("secs") or 3.0); lo, hi = _force_width_limits()
    pts = [[min(1.0, max(0.0, p[0])), min(1.0, max(0.0, p[1]))] + p[2:] for p in pts]
    kw["from"] = max(0.0, min(float(kw.get("from") or 0.0), sec - .2)); kw["to"] = max(kw["from"] + .2, min(float(kw.get("to") or sec), sec))
    kw["grow"] = max(0.0, float(kw.get("grow") or .5)); kw["end"] = kw["end"] if kw.get("end") in ("stay", "break") else "stay"
    w = min(hi, max(lo, float(l["width"]) if _numv(l.get("width")) else .3))      # pass width=w
D5 SURE. paintband.py:127: torn pieces start only after the band has wholly gone and no torn end while it breaks.
    for tt, vv in q.get("tail") or []:
        if float(vv) <= 0: tb = float(tt)
  :128 guard: `if tb is None or len(q.get("tail") or []) < 2: return out`
  :202 `back = ... if a > 0 or inside else 1.0` (tail tapers, as the reference).
D6 SUSPECTED. paintband.py:149 pieces render as specks: `(.16 + .14 * g.rand())` -> `(.45 + .35 * g.rand())`.
D7 SUSPECTED. paintband PICS/SHRUNK keep every texture for the life of the render. In pic():
    if len(PICS) > 24: PICS.clear(); SHRUNK.clear()
D8 SUSPECTED. 0.62 s per 1920x1080 frame here, thickest band (order: under 0.6; PAINT_FRAME_S .15): force shots cost
more machine time than priced. The reference measured 1.16 s. A break with "to" = the shot's end is never seen.
Order after D1-D5: plan rules, sheet kind, cells, grow, break, stay, paint runs, far/near = done; head picture = none
(not ordered). Live only while PAINTED_ON is TRUE (default FALSE). New _drawer_fp: half-drawn films redraw segments.

### COLLISIONS of D with S/proof/code/whatifs (dry run)
- paintplan.py: 8 of 22 hunks FAIL, both candidates: menu(), sheets_system() (the shape line), _acts(), _view_faults()
  (force faults), shots_system() (2 hunks), order() (ground for "force band"; the "Each field is ..." line). Re-type these
  by hand on the painter's file; without them nobody asks for a force band. The other 14 go in (offsets up to 185).
- paintcut.py: applies (offsets 18-29). core.py: applies (fuzz 1). paintbuy.py: D does not touch it, but D1 must, inside
  the painter's changed _checks (:347). A's and C's core.py/paintplan.py hunks apply clean on the painter's files;
  mends C6 and D1 both need paintbuy.py - add them after the painter is finished.
