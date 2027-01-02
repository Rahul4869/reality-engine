"""THE STORY ROAD, one story made into a Short: what is due, its money, its voices, its pictures and clips, the film, its checks and the hand-over. See docs/CURRENT/SYSTEM.md."""
# shorts2.run comes here while the cell STORY_ON is TRUE, after the questions every paid start is asked (the door, the voice cells, the upload check). Everything round the film is the Shorts' own: the cadence, a
# winner's follow-up, the money door, the record, Drive, the ladder, his card, Publishing. New here: what a story costs, its plan and its film, and which of the old checks it is asked. Only a broken film is held.
from __future__ import annotations
import copy, datetime as dt, json, os, re, shutil, subprocess, tempfile
from whatifs.core import cost_rows, DISK_FULL, S, WORK, disk_full, iso, log, now_utc, parse_iso, quiet, scrub, store
from whatifs import direction as DIR, handback as HB, stagefilm as SF, storycover as COVER, storylift as LIFT, storyshort as ST, storysound as SS

FORM = "D"                              # a story is a KIND of form D (its film judge is the proven one); its row says so in the column slate (storyshort.told)
MEAN = {"pictures": 8, "clips": 7, "people": 2, "seconds": 38.0}      # the size rule (storyshort.PICTURES, CLIPS): what a story is priced at before it is written
AGAIN = 0.3                             # an ASSUMPTION until films are made: so many of its pictures and clips are made a second time
DIRECT_TOK = (13000, 9000)              # the director, one call: the form, its book and the story in (12,000 to 15,000 by their letters), every beat again (4,000) and the thinking out (an estimate, 24 Dec 2026); a mend is asked for only when its film can pay it (storydirect._mend_fits)
SECOND_TOK, PICK_TOK = (3500, 2500), (4000, 2000)          # the second versions of the weakest lines, and the reader who picks: the film in, the lines and the thinking out (an estimate, 24 Dec 2026)
WRITE_TOK, JUDGE_TOK, READ_TOK, RETELL_TOK, DRAW_TOK, VIEW_TOK, IDEA_TOK, SAME_TOK, SIDE_TOK = (22000, 24000), (16500, 2600), (12000, 2600), (3000, 1500), (2600, 1300), (1200, 120), (500, 400), (550, 150), (4500, 2000)      # two drafts, the one judge, the second reader and the cheap retelling of the pictures: tokens in and out (the book, the moods and the forms measured by their letters; the answers' lengths are an estimate)
_D = DIR.tokens()      # V1: the direction at the head of each of these questions is paid too (two writer's calls)
WRITE_TOK, JUDGE_TOK, READ_TOK, DRAW_TOK, IDEA_TOK = [(a + n * _D, b) for (a, b), n in ((WRITE_TOK, 2), (JUDGE_TOK, 1), (READ_TOK, 1), (DRAW_TOK, 1), (IDEA_TOK, 1))]
SECOND_TOK, PICK_TOK = (SECOND_TOK[0] + _D, SECOND_TOK[1]), (PICK_TOK[0] + _D, PICK_TOK[1])
LOOK_TOK = (6010, 3540)                 # MEASURED on 33 looks of the first painted film (30 Dec 2026), their mean on the bill, the thinking with it (300 were counted until 1 Jan 2027, a third of the price); at Flash's price of the day (look_inr)
STILL_MOST, STILL_GOOD = 25.0, 10.0     # per cent of the film in which nothing at all moves (filmjudge.still_time), its ordered stillness left out: over the first it is refused, over the second its row says so. MEASURED 23 and 25 Dec 2026: 40 films of the niche
#                                         with a million views and more 0 to 8, one of 878,000 views 10, our own made by hand 0 to 8.5, our first one by this road 21.7. Films that failed read 0 to 9 too: standing still explains no failure below ten
STANDS_MOST = 60.0                      # ... in which nothing moves by itself, whatever the camera does (storycam.stands): over it the film is a row of standing pictures. Our films 0 to 25, pictures that only come nearer 100
SOFTEST_LUFS = -22.0                    # softer than this a finished film is hardly heard on a phone: held
QUIET_DB = 12.0                         # a silence of the story lies at least so far under its voices
SHIFT_S = 0.15                          # a spoken line found further than this from its place in the stem counts as missing
HEARD_MIN = 0.25                        # least normalised correlation for a voice line to be found in the finished file under bed and limiter
BED_MIN = 0.18                          # ... and for a non-silent bed (lower than a voice: music sits under speech)
BED_SILENT_DB = -60.0                   # a bed softer than this is treated as silent and not searched for in the finished file
OPEN_S, TOPIC_MOST = 2.2, 8      # so long the large words of the opening stand over the first picture; so many words at most they and the small line of the film's own topic words have
MAKE_MIN = 55                           # the least time its pictures, clips, film and checks need. THE SUM: about 35 pictures at 44 to 68 s and 26 clips at 16 s on one machine each, the waits for them, 6 minutes for the film and its looks
SLOT_AHEAD_H = 1.0                      # his card stands at least this long before its slot


# ------------------------------------------------------------------ the money
def look_inr():
    from whatifs import models as MDL
    i, o = MDL._flash_cells(); return round((LOOK_TOK[0] * i + LOOK_TOK[1] * o) / 1e6 * S("USD_INR", float), 2)

def look_usual():
    """The same look as a plan reckons it: some are answered at half price (models.look_share)."""
    from whatifs import models as MDL
    return look_inr() * MDL.look_share()

PAGE_TOK = {"grid": (7540, 5001), "six": (11047, 7479)}      # MEASURED on film one's 33 page looks (1 Jan 2027): thirty at a page of four and three at a page of six, the thinking with it. A page's look asks more than any other: the people's sheets lie beside it
PAGE_HALF = 0.12                       # so many of them were answered at half price (4 of those 33): a plan that is too cheap is a film that stops half way; raised only by what the bills say

def page_look_inr(sheet=None, usual=False):
    """The look at one painted page (sheet = the page, None = one of four); usual = as a plan reckons it, some at half price."""
    from whatifs import models as MDL, paintpage as PG
    i, o = MDL._flash_cells(); t = PAGE_TOK["six" if isinstance(sheet, dict) and sheet.get("layout") not in (None, "", PG.SIZES[4]) and sheet.get("layout") in PG.SIZES.values() else "grid"]
    return round((t[0] * i + t[1] * o) / 1e6 * S("USD_INR", float) * (1.0 - (1.0 - MDL.FLEX_DISCOUNT) * PAGE_HALF if usual and S("FLEX_LOOKS_ON", bool) else 1.0), 2)

def _new(shots): return sum(1 for s in shots if s["src"] == "picture" and "picture" not in s.get("had", ())), sum(1 for s in shots if s["type"] != "still" and "clip" not in s.get("had", ()))      # the pictures and the clips that are still to be bought

def _once(shots):
    """The rupees of what is still missing, each piece once; the makers' door (governor.makers_shut) stays open for the last order, so that one is not in it."""
    from whatifs import looks as LK, sellers as SL
    p, c = _new(shots); each = [LK.plan_usd()] * p + [SL.usd("clip_heygen_768_5s")] * c; return sum(each[:-1]) * S("USD_INR", float)

def writer_prices():
    """The price row of the model the route gives the story writer (a route that is no Claude family: Opus)."""
    from whatifs import models as MDL
    fam = MDL.route("story_writer")[0]; return MDL.prices(fam if fam in MDL.CLAUDE_FAMILIES else "opus")

def lines(base, shots=None, seconds=None):
    """What a story costs, as lines of the one cost model: its writing, its voices, its pictures and clips - free for as many whole films as this month's free machine dollars hold (storypics.makers), bought for the rest -, the looks at them, and of the
    form's own lines those that are paid for it too. shots = its real plan; None = the mean of the first five stories, for the month's plan."""
    from whatifs import costguard as CG, filmjudge as FJ, freemotion as FM, leavelook as LL, looks as LK, models as MDL, sellers as SL, shorts2 as SH, storymarks as MK, stranger as STRG
    u = S("USD_INR", float); ln = CG._line
    pics, clips = _new(shots) if shots else (MEAN["pictures"], MEAN["clips"])
    loose, laid = (sum(s.get("pieces") or 0 for s in shots), sum("stage" in s for s in shots)) if shots else (0, 0)      # drawings of loose pieces, and the shots that are laid from them (stagefilm)
    if not shots and (m := SF.mean()): pics, clips, loose, laid = min(pics, m["pictures"]), min(clips, m["clips"]), m["pieces"], m["shots"]
    sec = float(seconds or MEAN["seconds"]); most_p = round((pics + MEAN["people"]) * (1 + AGAIN)); most_c = round(clips * (1 + AGAIN)); usd = FM._film_usd()
    left = 1 if shots else max(1, max(1, S("SHORTS_PER_MONTH", int)) - SH.made_this_month()); free = 0.0; cash = 0.0
    if FM.on():
        try: said = [s["free"] for s in shots or [] if "free" in s]; room = max(0.0, FM.credit_left() if shots else FM.stop_usd() - FM.used_usd()); free = float(all(said)) if said else min(left, int(room / usd + 1e-9)) / left; cash = max(0.0, FM.used_usd() + usd * left * free - max(FM.free_usd(), FM.used_usd())) / left
        except Exception as e: log(f"story road: the free machines' month was not read ({scrub(e)[:100]}): every picture and clip is counted as bought", "WARN")
    from whatifs import filmmodels as FMD
    n_p, n_c = round(most_p * (1 - free) + loose * (1 + AGAIN), 1), round(most_c * (1 - free), 1); mk = FMD.clip_maker(); own = SL.SECONDS[mk]      # JOB 66 part 3 (d): the maker that will really be asked
    w, h, s = writer_prices(), MDL.prices("haiku"), MDL.prices("sonnet"); p = lambda tok, i, o: (tok[0] * float(i) + tok[1] * float(o)) / 1e6 * u
    L = [ln("hero_clips", "the clips of the shots in which a person is seen, bought where the free machine's month does not reach", round(n_c * own, 1), SL.usd(mk) / own * u, "visuals", "s", "hero_clip", {f"sell:{mk}": n_c}, most=most_c * own),
         ln("pictures", "the picture of each shot and the sheet of each new person, bought where the free machine's month does not reach", n_p, LK.plan_usd() * u, "visuals", "", "image", {"sell:pic_google": n_p}, most=most_p + round(loose * (1 + AGAIN))),
         ln("writing", "the story found and written, and one rewrite", 1, p(WRITE_TOK, w["in"], w["out"]), "ai_writing", "", None, {"text:story_writer": 2}),
         *([ln("story_director", "the written story is directed once more, movement alone", 1, p(SF.TOK if SF.on() else DIRECT_TOK, w["in"], w["out"]), "ai_writing", "", None, {"text:story_director": 1})] if S("STORY_DIRECT_ON", bool) else []),
         *([ln("second_words", "a second version of the story's weakest lines, and a reader who picks old or new side by side, the old ones he keeps once more the other way round", 1, p(SECOND_TOK, w["in"], w["out"]) + 2 * p(PICK_TOK, s["in"], s["out"]), "ai_writing", "", None, {"text:story_writer": 1, "text:story_words": 2})] if S("STORY_SECOND_WORDS_ON", bool) else []),
         *([ln("second_reader", "a second reader of another maker reads the rewrite before a picture is paid", 1, p(READ_TOK, s["in"], s["out"]), "ai_writing", "", None, {"text:story_reader": 1})] if S("STORY_SECOND_READER_ON", bool) else []),
         *([ln("story_draw", "can each new picture be drawn at the first try, and a simpler one where not", 1, p(DRAW_TOK, s["in"], s["out"]), "ai_writing", "", None, {"text:story_draw": 1})] if S("STORY_DRAW_ON", bool) else []),
         *([ln("story_view", "is the finished film understood: a stranger's answer set beside the story's own four lines", 1, p(VIEW_TOK, s["in"], s["out"]), "ai_writing", "", None, {"text:story_view": 1})] if S("STORY_VIEW_ON", bool) else []),
         *([ln("ugly_film", "a new story as coloured shapes, looked at once before a picture is paid, and one or two pictures told anew where it was not understood", 1, look_inr() + p(VIEW_TOK, s["in"], s["out"]) + p(DRAW_TOK, s["in"], s["out"]), "ai_writing", "", None, {"vision": 1, "text:story_view": 1, "text:story_draw": 1})] if S("STORY_UGLY_ON", bool) else []),
         *([ln("film_marks", "the finished film marked from its own stills, a note", 1, MK.film_inr(), "ai_writing", "", None, {"vision": 1})] if MK.on() else []),
         ln("story_retell", "a stranger tells the new story back from its pictures alone, before one is paid", 1 if S("STORY_RETELL_ON", bool) else 0, p(RETELL_TOK, h["in"], h["out"]), "ai_writing", "", None, {"text:story_retell": 1}),
         *([ln("story_idea", "two questions about a new story's bare idea, before anything else of it is paid", 1, p(IDEA_TOK, s["in"], s["out"]), "ai_writing", "", None, {"text:story_reader": 1})] if S("STORY_IDEA_ON", bool) else []),
         ln("story_judge", "one judge reads the story and its five openings", *((len(ST.SIDES), p(SIDE_TOK, S("PRICE_GEM_PRO_IN", float), S("PRICE_GEM_PRO_OUT", float))) if S("STORY_JUDGE_SPLIT_ON", bool) else (1, p(JUDGE_TOK, S("PRICE_GEM_PRO_IN", float), S("PRICE_GEM_PRO_OUT", float)))), "ai_writing", "", None, None),
         CG._voice_line(FORM, sec),
         ln("first_same", "did a stranger see in the first picture what is odd there, in other words than the story's: asked where code finds no match, for at most two pictures", 2, p(SAME_TOK, s["in"], s["out"]), "ai_writing", "", None, {"text:story_view": 2}),
         *([ln("first_clip", "does a stranger understand the first clip: five of its pictures and one short question, for at most two clips", 2, look_inr() + p(SAME_TOK, s["in"], s["out"]), "ai_writing", "", None, {"vision": 2, "text:story_view": 2})] if S("STORY_FIRST_CLIP_ON", bool) else []),
         ln("story_looks", "one look at every picture and at every clip before it goes into the film, and a stranger's at the first picture, at most two; what their second tries leave of it finds where the thing of each shot lies", most_p + most_c + 2 + SF.looks(loose, laid) + sum(bool(s.get("near")) + int(s.get("lifted") or 0) for s in shots or ()), look_inr(), "ai_writing", "", None, None)]
    if n := sum(s.get("cover") or 0 for s in shots) if shots else 1: L.append(ln("cover", "the film's own cover, after it passed its check: the pictures bought for it, a look at each", n, LK.plan_usd() * u + look_inr(), "visuals", "", None, None))
    if cash > 0: L.append(ln("rented_machine", "the rented machines past the month's free credit", 1, cash * u, "visuals", "", "rented_machine", None))
    if LL.on(): L.append(ln(LL.LINE, "one cheap look at the finished film after the judge's pass: where would a bored stranger swipe away, a note", 1, LL.inr(sec), "ai_writing", "", None, {"video:gem_flash": 1}))
    if SF.on(): L.append(ln(SF.LINE, "the finished film asked bluntly what is broken in it, once more after it was mended by numbers, and a second eye before anything is paid for it", 1, SF.asked_inr(), "ai_writing", "", None, {"video:gem_pro": 2, "text:story_view": 2, "vision": 1}))
    if S("STORY_FRAMES_ON", bool) and S("REPEAT_JUDGES_ON", bool): L.append(ln("four_frames", "one cheap look at four stills of the finished film, no sound, no title: what is it about", 1, STRG.frames_inr(), "ai_writing", "", None, {"vision": 1}))
    if S("SHORT_ANSWERS_ON", bool):
        from whatifs import community as COM
        L.append(ln("answers", "answers to viewers in its first two days: one call a pass", COM.ANSWER_H // COM.ANSWER_GAP_H, COM.answer_inr(), "ai_writing", "", None, {"text:viewer_answer": 1}))
    n = FJ.LIVE_LOOKS + FJ.LIVE_THIRD
    return L + [x for x in base if x["key"] in ("short_localize", "stranger")] + [ln("film_judge", f"the film judge before the finished Short may go public: at most {n} looks at it, none beside other films", n, FJ._look_inr(), "ai_writing", "", None, {"video:gem_pro": n})]


BEFORE = ("writing", "story_idea", "first_same", "first_clip", "story_director", "second_words", "second_reader", "story_draw", "story_retell", "story_judge", "voice", "ugly_film", "answers", "story_looks")      # the cost lines a film pays beside its pictures and clips before it is whole; what is paid after that: governor.TRIAL_AFTER. A new line stands in one of the two (tests/test_rules_24dec.py)
WRITTEN = ("writing", "story_idea", "second_words", "second_reader", "story_draw", "story_retell", "story_judge")      # those of BEFORE that are paid when a story is written: a story of the list or of the shelf, or one that is written for another day, does not pay them out of the ceiling of its film (25 Dec 2026)

def carried(written=False):
    """The rupees that the ceiling of one film (STORY_FILM_MAX_INR) leaves for its new pictures and its clips, each counted once at its price: what _run asks for them before the first is paid holds their second tries and the sheets of its people
    too. None = no ceiling. The writer is told: a story past it is written and spoken, and then not begun. written = its writing is no cost of its film (WRITTEN)."""
    from whatifs import looks as LK
    have = _leaves(written); return None if have is None else max(0.0, have / (1 + AGAIN) - MEAN["people"] * LK.plan_usd() * S("USD_INR", float))

def _leaves(written=False):
    from whatifs import governor as G
    most = S("STORY_FILM_MAX_INR", float); return None if most <= 0 else most - G.TRIAL_END_INR - G.TRIAL_ORDER_INR - G._after_inr() - sum(x["inr"] for x in lines([]) if x["key"] in BEFORE and not (written and x["key"] in WRITTEN))

def dear(p, c, written=False):
    """By how many rupees p new pictures and c clips are past what the ceiling of one film leaves for them, by the sum _run makes before the first is paid; 0 = they fit, or no ceiling stands. Asked before a word is spoken:
    a practice life paid Rs 86 to 96 for the words and voices of each story that was then too dear (24 Dec 2026)."""
    have = _leaves(written)
    if have is None: return 0.0
    shots = [{"src": "picture" if i < p else "", "type": "clip" if i < c else "still"} for i in range(max(p, c))]
    return max(0.0, sum(x["inr"] for x in lines([], shots=shots) if x["stage"] == "visuals") - max(0.0, have))


# ------------------------------------------------------------------ the plan and the film
def topic_line(st):
    """The film's own question in at most eight words, for the small line in the picture: the title, else its other_title, else one of the two without its "What if you were" (the other one first); "" when none of them says
    every topic word that title says. Never a list, never another subject: only words of one of this film's titles in their own order."""
    if 0 < len(str(st.get("first_frame") or "").split()) <= TOPIC_MOST: return st["first_frame"]      # the paper's own
    t, o = (" ".join(str(st.get(k) or "").split()) for k in ("title", "other_title")); two = [o, t] if ST.says(st["topic_words"], o) else [t]
    for x, cut in [(x, "") for x in two[::-1]] + [(x, c) for x in two for c in (r"what if ", r"what if (you|your|the) ((were|are|had|have|got|could) )?", r"what if \w+ \w+ ")]:
        s = re.sub("(?i)^" + cut, "", x)
        if 2 <= len(s.split()) <= TOPIC_MOST and all(ST.says([w], s) for w in st["topic_words"] if ST.says([w], x)): return s[:1].upper() + s[1:]
    return ""

def plan(st, v):
    """The Short's plan as every reader of it knows it (the footage, the learning's line map, the captions): one shot a cut of the voices' own clock, the words of the opening above it until the first cut."""
    from whatifs import formats as FMT
    own, must, f = set(ST.pictures(st)), set(ST.filmed(st)), FMT.SHORTS[FORM]
    shots = [{"i": i, "beat": c["beat"] - 1, "start": c["start"], "end": c["end"], "slow": 1.0, "src": "picture" if i + 1 in own else "same", "type": "kling" if i + 1 in must else "still", "picture": x["start"], **({"near": True} if x.get("near") else {}), **({"move": x["move"]} if x.get("move") else {}), **({"lifted": n} if (n := LIFT.looks(x)) else {}), **({"cover": n} if i == 0 and (n := COVER.pictures(st)) else {}), **SF.planned(st, i + 1)}
             for i, (x, c) in enumerate(zip(ST.shots(st), v["clock"]))]
    return {"format": FORM, "story": True, "seconds": v["seconds"], "loop_at": v["seconds"], "scenes": [], "shots": shots, "promise": {"text": st.get("first_frame") or st["screen"] or topic_line(st)},
            "topic": {"text": topic_line(st), "at": []}, "top_s": OPEN_S, "premise": st["title"],
            "captions": {"on": True, "margin": float(f.get("caption_margin") or S("REEL_CAPTION_MARGIN_PCT", float)), "words": int(f.get("caption_words") or 1)}}

def _line_map(rec, units, pl, ep):
    try:
        from whatifs.org import learning as LRN; rec["line_map"] = json.dumps(LRN.line_map(units, SF.pictured(pl["shots"])), separators=(",", ":"))
    except Exception as x: log(f"line map skipped for {ep}: {scrub(x)}", "WARN")

def _tight(st, v, pl, got, rec, ep, wd):
    """What stands still when its deed is done is taken out of the film (storycut.tight), and its record follows."""
    from whatifs import storycut as CUT
    mine = SF.laid(st)
    for k, s in enumerate(pl["shots"], 1):      # L23: where the deed is heard in the clip as it is shown, whatever second its paper planned
        s.pop("deed", None)
        if k in (got.get("heard") or {}) and got["heard"][k] < s["end"] - s["start"]: s["deed"] = got["heard"][k]
        elif k in mine and (t := SF.deed(st, k, s["end"] - s["start"])) is not None and 0 < t < s["end"] - s["start"]: s["deed"] = t      # one that is laid from pieces: where its strongest move happens
    if CUT.tight(st, v, pl, got, ep, wd): rec["sec"] = pl["seconds"]; _line_map(rec, v["timeline"]["units"], pl, ep)

def _long(path): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60).stdout.strip() or 0)

def swell(times, w, h, most=0.012, least_gap=0.35):
    """The picture that swells with the heart: a filter that makes the whole frame about one per cent larger on each heartbeat the story lets us hear from inside a body; "" when it has none. No person in it is bent."""
    ts = []
    for t in sorted(times):
        if not ts or t - ts[-1] >= least_gap: ts.append(t)
    if not ts: return ""
    e = "+".join(f"exp(-pow((t-{t:.3f}-0.05)/0.09\\,2))" for t in ts[:80])
    return f"scale=w='2*trunc({w}*(1+{most}*({e}))/2)':h='2*trunc({h}*(1+{most}*({e}))/2)':eval=frame,crop={w}:{h}"

def cover_of(st):
    """(the shot whose picture is the cover, the word its paper paints into that picture): the paper's own, else ONE moment with one near face, from the first half so that it gives nothing of the end away. Code prints no word on it (24 Dec 2026)."""
    if t := st.get("thumb"): return ST.base(st, t["shot"]), t["words"] if len(t["words"].split()) <= COVER.WORDS else ""
    k, best = 0, (0, 1); own = set(ST.pictures(st))
    for i, b in enumerate(st["beats"], 1):
        for x in b["shots"]:
            k += 1; cam = x["camera"].lower(); near = 2 * ("very close" in cam) + ("close" in cam) + bool(re.search(r"\b(face|eyes)\b", x["start"].lower()))
            if k in own and len(x["figures"]) == 1 and 2 * i <= len(st["beats"]) and max(near, 0.5) > best[0]: best = (max(near, 0.5), k)
    return best[1], ""

def cover_file(st, got, ep, wd):
    """The film's cover as code cuts it, before its check: from the picture of its moment (cover_of) and the place in it that its paper names, else once more from the film's own frame there (the middle of that shot's clip: no caption lies on
    it). "" = neither could be read."""
    from whatifs import shorts2 as SH
    k, _word = cover_of(st); out = os.path.join(wd, "cover.jpg")
    def frame():
        p = os.path.join(wd, "cover_frame.png"); c = got["clips"][k - 1]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{_long(c) / 2:.2f}", "-i", c, "-frames:v", "1", p], check=True, timeout=120); return p
    for what, src in (("its picture", lambda: got["pictures"][k - 1]), ("the film's own frame", frame)):
        try: return SH.cover(COVER.cropped(src(), COVER.area(st), wd), "", out)
        except Exception as e: log(f"the cover of Short {ep} was not drawn from {what} ({scrub(e)[:100]})", "WARN", ep)
    return ""

def film(st, v, pl, got, ep, wd, under=0.0):
    """The finished file from its clips, its voices and its own sound, by code: {path, seconds, clips, pictures, loop_diff, cover, sound, score, stems, master}. under = so many dB further below the voices than ever lies the rest (_mended)."""
    from whatifs import shorts2 as SH, shortab as AB, specials as SP, storycam as CAM, storyclear as CLEAR, storycut as CUT, storylife as LIFE, storyplace as WORDS
    W, H = SP._vsize(); total, units = pl["seconds"], v["timeline"]["units"]; p = lambda n: os.path.join(wd, n)
    t = SS.track(CUT.sounds(st, pl), v["clock"], total, ep, p("bed.wav"), music=lambda mood, n: SS.piece(mood, n, ep, st.get("id") or ""), voice=v["wav"]); snd = AB.mix(t["path"], v["wav"], p("mix.wav"), under_db=SS.UNDER_DB + under, spans=units); g, soft, twin = None, [], ""
    try: g, soft, twin = SS.softer(snd, units)
    except Exception as e: log(f"Short {ep}: whether a line is drowned was not measured before its film was put together ({scrub(e)[:120]})", "WARN", ep)
    SS.loud(snd, twin); mst = AB.master(snd, units, [twin] if twin else None)
    try: twin and SS.laid(snd, g, twin)      # before the pictures are joined to it: they are encoded once, with the sound that stays
    except Exception as e: soft = []; log(f"Short {ep}: its softer mix was not laid in ({scrub(e)[:120]}): its sound stays as it was mixed first", "WARN", ep)
    SS.tracks(t, snd, wd, g if soft else None)
    for s, c in zip(pl["shots"], got["clips"]): s["slow"] = round(max(1.0, (s["end"] - s["start"]) / max(0.1, _long(c))), 4); s["clip"] = os.path.basename(c)
    CLEAR.where(st, pl, got["clips"], wd, ep); hits = t["score"].get("hits") or []; shown = LIFE.mended(st, pl, got["clips"], CAM.over(st, pl, got["clips"], hits, wd, ep), hits, units, wd, ep, t["score"].get("silences") or [])      # the archive keeps the bare ones; who stands in a picture breathes and starts, a film that stands still too long is mended further, then judged (seen)
    covered = CLEAR.lies(pl, ep)
    WORDS.place(pl, shown, *AB.story_words(units, pl, W, H)); ass, fd = AB.ass(v["timeline"], p("captions.ass"), pl, W, H), AB.fonts_dir()
    if os.name == "nt": ass, fd = ("'" + x.replace("\\", "/").replace(":", "\\:") + "'" for x in (ass, fd))      # a drive colon breaks ffmpeg's filter arguments (shorts2.make)
    out = SH._assemble(pl["shots"], shown, snd, ass, fd, p(f"{ep}.mp4"), total, swell=swell(t["score"]["pulses"], W, H))
    cov = cover_file(st, got, ep, wd)
    from whatifs import storyfind as FIND
    return {"path": out, "find": FIND.seen(out, got.get("find"), pl["shots"], ep), "still": CAM.still(st, pl), "covered": covered, "clear": CLEAR.told(pl, covered), "seconds": round(total, 2), "clips": len(pl["shots"]) - len(got["by_code"]), "pictures": len(ST.pictures(st)), "loop_diff": SH._loop_diff(out), "cover": cov, "sound": t["kind"], "score": t["score"], "stems": AB.stem_paths(snd), "master": mst, "left_out": t["left_out"], "softer": soft}


# ------------------------------------------------------------------ the checks: a story's own rows, in the ledger where every Short's stand
def gate(ep, stage, said):
    """[(check, what is broken or "", what was found, what it promises)] as one gate's answer, written to the ledger as contract.run writes it."""
    from whatifs import contract as CON
    from whatifs import badrule as BR, storylayer as LAY
    rows = [{"ts": iso(), "episode_id": ep, "stage": stage, "feature": n, "status": CON.FAIL if bad else CON.PASS, "evidence": str(bad or found)[:300], "promise": what} for n, bad, found, what in said]
    try: store().append("Feature_Ledger", rows)
    except Exception as e: log(f"ledger not written: {scrub(e)}", "WARN", ep)
    failed = [(r["feature"], r["evidence"]) for r in rows if r["status"] == CON.FAIL]
    for f, e in failed: log(f"Short {ep}: {f}: {e}", "WARN", ep)
    BR.counted("film", ep, dict(failed), [r["feature"] for r in rows if r["status"] == CON.PASS], stage == "short_file", {"story_film": seen, "story_sound": heard, "story_layers": LAY.missing})
    return {"ok": not failed, "failed": failed, "rows": rows}

def seen(made, script, ep):
    """(what is broken in the finished picture track, what was found): its length, a fade to dark at its end, nothing moving in most of it. Its cuts and its pace are written on its row and hold nothing."""
    from whatifs import filmjudge as FJ, shorts2 as SH, storycam as CAM
    try: m = FJ.measures(made["path"], script); calm = made.get("still") or []; m["still_pct"] = FJ.still_time(made["path"], calm) if calm else FJ.still_time(made["path"])
    except Exception as e: log(f"Short {ep}: its picture could not be measured ({scrub(e)[:120]})", "WARN", ep); return f"the finished file could not be measured ({scrub(e)[:120]})", ""
    SH._STEPS_SEEN.setdefault(str(ep), {})["film"] = {k: m.get(k) for k in (*FJ.RECORD_ONLY, "still_pct")}
    bad = [f"it is {m['length_s']:g} s long ({ST.HOLD_S[0]:g} to {FJ.GATES['length_s'][1]:g})" if k == "length_s" else "it ends in a fade to dark, or its end could not be read" for k in FJ.held_gates(m) if ST.held(k, m)]
    bad += [f"it is {m['length_s']:g} s long: {ST.LEN_S[1]:g} s is the most for a story"] if ST.LEN_S[1] + 0.05 < m["length_s"] <= FJ.GATES["length_s"][1] else []
    rest = m["still_pct"]
    try: own = CAM.stands(made["path"], calm)
    except Exception as e: own = None; log(f"Short {ep}: NOT CHECKED: how much of it moves by itself could not be measured ({scrub(e)[:120]})", "WARN", ep)
    bad += [f"nothing moves in {rest:g} per cent of it"] if rest > STILL_MOST else [f"it is a row of standing pictures: nothing moves by itself in {own:g} per cent of it"] if own is not None and own > STANDS_MOST else []
    if STILL_GOOD < rest <= STILL_MOST: log(f"Short {ep}: it stands still in {rest:g} per cent of it; the niche's best stand in {STILL_GOOD:g} at most", "WARN", ep)
    if bad:
        from whatifs import firsttry as FT
        FT.refused("join", bad[0], ep, "fallback")
    return "; ".join(bad), f"{m['length_s']:g} s, {m['cuts']} cuts, usual shot {m['median_shot_s']:g} s, still {rest:g} per cent" + (f", nothing moves by itself in {own:g}" if own is not None else ", what moves by itself NOT CHECKED")

def heard(made, units):
    """(what is broken in its sound, what was found): every line is heard over what lies under it and sits in the finished file at its time, the bed is there too, a silence is silent, and the film can be heard at all.
    Its loudness outside the Shorts' own band is written down and holds nothing, as at every other Short (contract.p_short_sound)."""
    import numpy as np, soundfile as sf
    from whatifs.shortab import LUFS_BAND, loudness
    try:
        wav = made["path"] + ".wav"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", made["path"], "-vn", wav], check=True, timeout=120); lu = loudness(made["path"])[0]
        def track(p): x, r = sf.read(p, dtype="float64"); return (x.mean(1) if x.ndim > 1 else x), r
        (v, r1), (bed, r2), (all_, r3) = track(made["stems"]["voice"]), track(made["stems"]["bed"]), track(wav)
        db, over = SS.db, SS.over(v, r1, bed, r2, units); level = float(np.median([db(all_, r3, u["start"], u["end"]) for u in units]))
        quiet_ = [level - db(all_, r3, a + 0.1, b - 0.1) for a, b in made["score"]["silences"] + SS.closed(made["score"], units) if b - a > 0.3]
        sr = min(8000, r1, r2, r3); w = int(round(SHIFT_S * sr))
        def res(x, r):
            if r == sr or not len(x): return x
            k = int(r // sr)
            if k * sr == r and k > 1: return x[:len(x) // k * k].reshape(-1, k).mean(1)      # integer block mean avoids aliasing at zero phase shift
            m = max(1, int(round(len(x) * sr / r))); return np.fft.irfft(np.fft.rfft(x)[:m // 2 + 1] * (m / len(x)), m)
        def at(x, a, b):
            out = np.zeros(max(0, b - a), np.float64); lo, hi = max(0, a), min(len(x), b)
            if hi > lo: out[lo - a:hi - a] = x[lo:hi]
            return out
        def xcorr(s, m, lag_w):
            if len(s) < 2 or len(m) < len(s): return 0.0, 0
            s = s - s.mean(); m = m - m.mean(); es = float(np.dot(s, s))
            if es < 1e-12: return 0.0, 0
            nfft = 1 << (len(m) + len(s) - 1).bit_length(); c = np.fft.irfft(np.fft.rfft(m, nfft) * np.conj(np.fft.rfft(s, nfft)), nfft)[:len(m) - len(s) + 1]
            cs = np.concatenate(([0.0], np.cumsum(m ** 2))); em = cs[len(s):] - cs[:-len(s)]
            r = np.where(em > 1e-12, c / np.sqrt(es * np.maximum(em, 1e-12)), 0.0); k = int(np.argmax(r)); return float(r[k]), k - lag_w
        vs, bs, ms = res(v, r1), res(bed, r2), res(all_, r3)
        found = [(*xcorr(vs[max(0, int(u["start"] * sr)):min(len(vs), int(u["end"] * sr))], at(ms, max(0, int(u["start"] * sr)) - w, min(len(vs), int(u["end"] * sr)) + w), w), u["text"]) for u in units]
        bed_c = None
        if len(bs) and 20 * np.log10(np.sqrt(np.mean(bs ** 2)) + 1e-12) >= BED_SILENT_DB:
            good_lags = [lag for c, lag, _t in found if c >= HEARD_MIN]; lag = int(round(float(np.median(good_lags)))) if good_lags else 0
            n = min(len(ms), len(bs)); va = at(vs, -lag, n - lag); ev = float(np.dot(va, va)); a = max(0.0, float(np.dot(ms[:n], va)) / ev) if ev > 1e-12 else 0.0
            rm = ms[:n] - a * va                                # project out the aligned voice so a quiet bed under loud speech still shows
            if np.sqrt(np.mean(rm ** 2)) < 1e-4 * (np.sqrt(np.mean(ms[:n] ** 2)) + 1e-12): bed_c = 0.0
            else:
                step = min(n, 2 * sr); spans = [(i, min(n, i + step)) for i in range(0, n, step) if min(n, i + step) - i >= min(n, sr // 2)]
                rms = [float(np.sqrt(np.mean(bs[i:j] ** 2))) for i, j in spans]; top = max(rms, default=0.0)
                cs = [xcorr(bs[i:j], at(rm, i - w, j + w), w)[0] for (i, j), rv in zip(spans, rms) if rv >= 0.25 * top]      # active 2 s chunks keep a single loud effect from hiding the whole bed
                bed_c = float(np.percentile(cs, 75)) if cs else 0.0
    except Exception as e: log(f"a Short's sound could not be measured ({scrub(e)[:120]})", "WARN"); return f"its sound could not be measured ({scrub(e)[:120]})", ""
    key = lambda i, t: i in (0, len(units) - 1) or len(t.split()) <= 3      # the first line, the last one and every line of up to three words carry the film: not one of them may be lost
    lost = [t for d, t in over if d < 0]; main = [t for i, (d, t) in enumerate(over) if d < 0 and key(i, t)]; bad = [f"{len(lost)} of its {len(over)} lines are drowned: '{(main or lost)[0][:60]}'" + (", also after its sound was mixed again" if made.get("softer") else "")] if len(lost) > len(over) // 8 or main else []
    miss = [t for c, _lag, t in found if c < HEARD_MIN]; main = [t for i, (c, _lag, t) in enumerate(found) if c < HEARD_MIN and key(i, t)]
    if len(miss) > len(found) // 8 or main: bad.append(f"{len(miss)} of its {len(found)} lines are missing from the finished file: '{(main or miss)[0][:60]}'")
    if bed_c is not None and bed_c < BED_MIN: bad.append("its music bed is missing from the finished file")
    bad += [f"a silence of the story is not silent ({min(quiet_):.0f} dB under the voices)"] if quiet_ and min(quiet_) < QUIET_DB else []
    if lu is None or lu < SOFTEST_LUFS: bad.append("nothing is heard in it" if lu is None else f"it is {lu:.1f} LUFS loud: hardly to be heard")
    heard_line = ""
    try:
        from whatifs import voiceheard as VH
        chk = VH.check_file(made["path"], made["stems"]["voice"], units)      # the finished file itself, listened to against the script (27 Dec 2026)
        if chk:
            heard_line = "; " + chk["line"]
            if chk["fail"]: bad.append(chk["bad_text"] + (", also after its sound was mixed again" if made.get("softer") else ""))
    except Exception as e: log(f"a Short's finished file could not be listened to ({scrub(e)[:120]})", "WARN")
    return "; ".join(bad), f"{lu or 0:.1f} LUFS{'' if lu and LUFS_BAND[0] <= lu <= LUFS_BAND[1] else f' (outside {LUFS_BAND[0]:g} to {LUFS_BAND[1]:g})'}, the softest line {min([d for d, _t in over] or [0]):.0f} dB over what lies under it, {len(miss)} of {len(found)} missing, {len(quiet_)} silences{heard_line}" + (f"; mixed again, what lies under it made softer, for the line {', '.join(repr(str(t)[:40]) for t in made['softer'])}" if made.get("softer") else "") + (f"; left out, no recording of {', '.join(made['left_out'])}" if made.get("left_out") else "")

def file_gate(made, v, rec, ep):
    """What code measures in the finished file: its picture track and its sound. No model is asked."""
    from whatifs import storyclear as CLEAR
    clear = made.get("clear") or (CLEAR.told({}, made["covered"]) if made.get("covered") else "")
    return gate(ep, "short_file", [("story_film", *seen(made, rec["script"], ep), "a finished film that is whole: its length, its end, and it moves"), ("story_sound", *heard(made, v["timeline"]["units"]), "its voices are heard, its silences are silent"),
                                   *([("story_clear", "", clear, "what a shot is about stands clear of the app's own text")] if clear else [])])      # told alone: it never holds a film

def judged(made, st, v, pl, rec, ep, wd):
    """The finished file's gate of a story: its picture track, its sound, and the stranger who saw nothing but the film (stranger.look asks a story less: storyshort.told)."""
    from whatifs import contract as CON, storymarks as MK, storyview as VIEW, stranger as STRG
    g = file_gate(made, v, rec, ep)
    if not g["ok"]: return g                                    # it is held already: no look is paid for
    sg = VIEW.seen(st, made["path"], STRG.look(made["path"], st["title"], st["title"], ep, wd), ep, wd); rec["stranger"] = STRG.record(rec.get("stranger"), "eye", sg); rec["stranger"] = STRG.frames(rec["stranger"], made["path"], st["topic_words"], ep); rec["stranger"] = MK.film(rec["stranger"], made["path"], st, v["timeline"]["units"], ep)      # notes, no gate
    x = CON.run("short_file", {"ep": ep, "short_file": {"path": made["path"], "units": v["timeline"]["units"], "sound": made["sound"], "format": FORM, "plan": pl}, "stranger": sg}, ep, only=[CON.p_short_stranger])
    seen = sg.get("answer") if isinstance(sg.get("answer"), dict) else {}      # V1: the one viewer's two lines; they hold nothing
    return {"ok": g["ok"] and x["ok"], "failed": g["failed"] + x["failed"], "rows": g["rows"] + x["rows"], "lost": sg if sg.get("lost") else None, "eye": "" if x["ok"] else str(sg.get("why") or ""), "viewer": seen}


# ------------------------------------------------------------------ the next posting slot
def slot(now=None, hit=False, whose=""):
    """The next hour of the cell STORY_SLOTS_ET (hours of the day in New York, where most of our viewers are) that is at least SLOT_AHEAD_H away and PUBLIC_GAP_H from every other film of ours (release.gap_to; hit = it follows a hit and stands beside the film of the day), out or promised on an open card (release keeps them
    apart at the door: a second film of the same hour went out in the night). None = the cell is empty or unreadable, or no hour is free: his card waits as long as any Short's."""
    from zoneinfo import ZoneInfo
    from whatifs import release as REL
    now = now or now_utc(); ny = ZoneInfo("America/New_York")
    try: hours = sorted({int(x) % 24 for x in str(S("STORY_SLOTS_ET") or "").split(",") if x.strip()})
    except ValueError: return None
    from whatifs import reachhelps as REACH      # whose = the Short the hour is for: its minute is moved off the quarter mark BEFORE the hour is held against the other films
    here = now.astimezone(ny); all_ = [REACH.planned(dt.datetime(d.year, d.month, d.day, h, tzinfo=ny), whose) for k in (0, 1, 2) for d in [here.date() + dt.timedelta(days=k)] for h in hours]
    try: gap = REL.gap_to(hit); taken = [(t, gap(i)) for i, t in [*REL.outs(), *((str(r.get("episode_id") or ""), parse_iso(r.get("expires_at"))) for r in store().rows("Owner_Actions") if r.get("kind") == "special_ready" and r.get("status") == "OPEN")] if t]
    except Exception as e: log(f"the hours of our other films were not read ({scrub(e)[:120]}): the next hour is taken", "WARN"); taken = []
    return next((t.astimezone(dt.timezone.utc) for t in all_ if t >= now + dt.timedelta(hours=SLOT_AHEAD_H) and all(abs((t - x).total_seconds()) >= apart * 3600 for x, apart in taken)), None)

def slot_h(now=None, hit=False, whose=""):
    """Hours until the next slot, or None."""
    from whatifs import reachhelps as REACH
    now = now or now_utc(); t = slot(now, hit, whose)
    if t is not None and whose: REACH.noted(whose, t, now)
    return None if t is None else round((t - now).total_seconds() / 3600, 2)


# ------------------------------------------------------------------ one story, from the question what is due to his card
_AT = [0]          # how many faults of the code were kept (core.FAULTS) when this film began
LOST = {      # what stopped a film where no mistake of ours did
    "story": "its story did not pass its own check, before the film was made", "time": "the job that makes it ran out of time", "money": "its pictures and clips cost more than there is room for",
    "voice": "its voices could not be had", "outside": "a service it needs did not answer or said no, or the machine broke off"}

def _broke(ep):
    """GREEN DOES NOT MEAN MADE (24 Dec 2026): when a mistake of our own code lost this film (core.code_lost), its record is left where the job looks for it: the job turns red and the Repair Bot reads it, once a fault (tools/repair.py)."""
    from whatifs import core
    said = core.code_lost(_AT[0])
    if said: core._swallowed(said); log(f"Short {ep}: a fault of our own code lost it: {said.strip().splitlines()[-1][:160]}", "WARN", ep)
    return bool(said)

def _lost(ep, what, brk=False, more=""):
    """One line to him about a film that something outside stopped: one a matter, however many films it stops; it leaves by itself when a Short is made again (_over). Never raises."""
    try:
        from whatifs import notify as NT
        NT.send("slot_skipped", f"A new Short was stopped: {LOST[what]}. Nothing was posted. " + more + ("The follow-up of that winner is still open and is tried again by itself." if brk else "The next Short is tried by itself, and the place of this one is still owed this month.") + " Nothing for you to do.",
                episode=ep, dedupe_key=f"special|lost|{what}")
    except Exception as x: log(f"the line about the stopped Short {ep} was not sent: {scrub(x)[:120]}", "WARN", ep)

AWAY_TOLD_H = 20                        # the weather is told once it has stopped films for so long: at the fifth try (1 + 3 + 6 + 12 hours)
def _away(ep, now, brk):
    """The weather stopped this film too. Once it lasts about a day: one line to him. A key that is refused at two tries in a row (401, 403) is no weather that passes: that needs him, and is said at once. Never raises."""
    try:
        from whatifs import drift as DR, notify as NT, shorts2 as SH
        run = SH.away_run(); said = [re.search(r"\[(.*?)[\]:]", str(r.get("status"))) for r in run]; said = [m[1] if m else "" for m in said]; since = parse_iso(run[0].get("ts")) if run else None; who = DR.whose(said[-1]) if said else ""
        if len(run) > 1 and all(re.search(r"\b40[13]\b", x) for x in said[-2:]):
            NT.send("pipeline_stop", f"{who} refuses our key or our account ({said[-1]}): no new Short can be made until that is put right. Look at the account of {who} and at its key in GitHub's secrets. What is paid is kept, films that are finished go out, and the next Short is tried by itself.",
                    tier="now", default="it is tried again by itself every few hours", dedupe_key="special|lost|key")
        elif since and (now - since).total_seconds() >= AWAY_TOLD_H * 3600:
            _lost(ep, "outside", brk, f"{who[0].upper() + who[1:]} has stopped every new Short since {NT.his_time(since)}. What is paid is kept, and it is tried again at least every {SH.AWAY_WAIT_H[-1]} hours. ")
    except Exception as x: log(f"the line about the provider that is away was not sent: {scrub(x)[:120]}", "WARN", ep)

def _shelve(ep):
    """A story its writer was paid for and the weather stopped before anything else of it was paid (storypics.save keeps the others): it lies ready for the next try, so that nobody writes it again."""
    try:
        r = next((x for x in reversed(ST.rows()) if str(x.get("short_id")) == str(ep)), None)
        if r and str(r["id"]) not in {x["id"] for x in ST.first_list() + ST.shelf()} and not ST.is_proof(r["id"]): store().append(ST.TAB, [dict(r, kind="ahead", short_id="")])
    except Exception as x: log(f"the story of {ep} was not laid ready for its next try ({scrub(x)[:120]})", "WARN", ep)

def _ends(ep, key, now, why, rec=None, status="", out=None, tell=None, err=None):
    """A story that goes no further here: its row, the winner's order it was for, one line in the log. tell = what says it to him; not asked when a mistake of our own code stopped it: that is the Repair Bot's (_broke), nor when a provider's weather did (_away)."""
    from whatifs import ladder as LAD, shorts2 as SH
    ours = rec is not None and _broke(ep); was = why
    if rec is not None and status == "FAILED" and not ours: why = SH.away_why(why, err)
    try:
        if rec is not None: SH._put(dict(rec, status=f"{status} ({why})"[:120]))
        if key: LAD.order_tried(key, why, now)
    finally:
        if why != was: _shelve(ep)
        if tell and not ours: tell() if why == was else _away(ep, now, SH._followup({"id": ep}))
    log(f"Short {ep}: {why}", "WARN", ep); return dict({"ok": False, "id": ep, "why": why}, **(out or {}))

def _voice_cell():
    """Why a story cannot be spoken with the cells as they are, "" = it can: of the form's cells (looks.ready) it uses the voice alone."""
    from whatifs import looks as LK
    k, name = LK.voice_pick(); return "" if k in LK.VOICE_KINDS and name else f"SHORT_VOICE_D is {str(S('SHORT_VOICE_D') or '')!r} (it is '<voice kind>|<voice name>')"

def _pays(ep, est, now):
    from whatifs import governor as G, push as PU, shorts2 as SH
    return G.extras_allowed(est, kind=PU.kind(ep)) if SH._followup({"id": ep}) else SH._budget_ok(est, now)

def price_now(key, other, now):
    """What this Short may still cost: a whole one; long films first: a begun one its rest. key = the hit it follows, other = its story is chosen another way (by hand, a retry, a trial)."""
    from whatifs import governor as G, shorts2 as SH
    est = SH.est_inr(FORM)
    try: half = None if key or other or not G.long_first() else G.begun_next(now)
    except Exception as e: log(f"what a begun Short still costs was not read, it is asked as a whole one: {scrub(e)[:100]}", "WARN"); half = None
    return min(est, half[2]) if half else est

def rest(ep, need):
    """May the bought makers make what the free machine did not bring of a film that was let in as free? Asked once, before the first bought thing (storypics.StandIn): the month as for any film, in a trial its own stop too. (ok, why)"""
    from whatifs import governor as G, shorts2 as SH
    ok, why = _pays(ep, need, now_utc()); have = G.trial_left_inr(making=True) if ok else None
    return (False, f"{'the trial' if ep in SH._TRIAL else 'the film'}'s own stop leaves Rs {have:.0f}") if have is not None and need > have else (ok, why)

def opened_by(rec, st):
    """How this Short opens, on its row, for what our reels teach about openings (breakout.opening_stats). Nothing but words already written."""
    from whatifs import breakout as BR
    rec["turns"] = BR.turns_with_open_kind(rec.get("turns"), BR.open_kind((ST.shots(st) or [{}])[0].get("start"), (ST.spoken(st) or [{}])[0]))


def run(force=False, publish=True, now=None, episode_id=None, skip_wait=False, rehearse=False, own=0.0):
    """shorts2.run for a story, under its own ceiling (governor.film_starts). Returns its record, or {"ok": False, "skipped" or "held" ...}."""
    from whatifs import governor as G
    if not S("STORY_3D_ON", bool): return {"ok": False, "skipped": "no 3D", "why": "no story is made in 3D pictures any more: a Short is a scene of a long film of the stage (cell STORY_3D_ON)"}
    try: return _run(force, publish, now, episode_id, skip_wait, rehearse, own)
    finally: G.film_over()

def stopped_tries(name, ep):
    """The tries of this story that were stopped before a film was there: what of their pictures and clips is taken over counts into this film's ceiling (past_inr). A film that was MADE and refused is paid and over: the next one is another film
    with a ceiling of its own (two simulated lives of 14 days, 24 Dec 2026: each second try stopped at what the first had cost, and its story was lost). FIRST_TRIES bounds the films of one story."""
    made = {str(r.get("id")) for r in store().rows("Specials") if r.get("made")}
    return {str(r.get("short_id")) for r in ST.rows() if str(r.get("id")) == name} - made - {ep, ""}

def taken_inr(shots):
    """What the pictures and clips this film takes over from a stopped try (their "had") cost, each once at its price."""
    from whatifs import looks as LK, sellers as SL
    u = S("USD_INR", float); return sum("picture" in s.get("had", ()) for s in shots) * LK.plan_usd() * u + sum("clip" in s.get("had", ()) for s in shots) * SL.usd("clip_heygen_768_5s") * u

def past_inr(name, ep, taken=0.0):
    """What the earlier tries of this story count into this film's ceiling (Job 67, 25 Dec 2026: a second try was told "the film's own ceiling leaves Rs 174" because ALL its stopped try had paid counted, and the story was lost). Of a try
    stopped before its film was there only what is really taken over: `taken` (taken_inr), never more than those tries paid for pictures and clips. What was paid and is of no use here (words spoken anew, looks, pictures that were lost) counts
    in the month alone. And no story costs more than two ceilings in all its tries: what they cost together past one ceiling counts too. 0 = no ceiling."""
    from whatifs import costguard as CG, governor as G
    most = S("STORY_FILM_MAX_INR", float)
    if most <= 0: return 0.0
    tries, stopped = {str(r.get("short_id")) for r in ST.rows() if str(r.get("id")) == name} - {ep, ""}, stopped_tries(name, ep); inr = lambda r: float(r.get("inr") or 0)
    rows = [r for r in cost_rows(store().rows("Cost_Log")) if r.get("basis") != "summary" and G._film_of(r) in tries]
    seen = sum(inr(r) for r in rows if G._film_of(r) in stopped and CG.stage_of(r.get("item"), r.get("provider")) == "visuals")
    return round(max(min(float(taken), seen), sum(map(inr, rows)) - most, 0.0), 2)

def _count_past(name, ep, taken=0.0, had=0.0):
    """past_inr into this job's ceiling (governor.film_starts), as far as it is not counted yet (had); what is counted now."""
    from whatifs import governor as G
    x = past_inr(name, ep, taken)
    with G._FILM_LOCK:
        if "film" not in G._TRIAL: return had
        G._TRIAL["past"] += max(0.0, x - had)
    return max(had, x)

def _run(force, publish, now, episode_id, skip_wait, rehearse, own=0.0):
    from whatifs import governor as G, ladder as LAD, preflight as PF, publicdoor as DOOR, push as PU, shorts2 as SH, voice as VO
    from whatifs import release as REL
    from whatifs.core import FAULTS
    _AT[0] = len(FAULTS); now = now or now_utc(); wait = None if episode_id or own else SH.voice_waiting(now, slate=rehearse); no_way = "" if rehearse or wait else REL.no_way_up(now)
    if no_way: log(f"Shorts: {no_way}", "WARN"); return {"ok": False, "skipped": "uploads", "why": no_way}
    order = {} if wait or rehearse else (SH.order_due(now) if episode_id else SH.extra_due(now)) or {}
    if not wait and not order and not force and not SH.cadence(now, skip_wait)[0] and not SH.hit_ahead(now): return {"ok": False, "skipped": "not due", "why": SH.cadence(now, skip_wait)[1]}
    hit = None if wait or order or episode_id or rehearse else SH.planned_follow(now); brk = bool(order)
    try:
        draft = json.loads(wait["draft"]) if wait else {}
        if wait and not (isinstance(draft["topic"], dict) and isinstance(draft["sc"]["story"], dict)):
            raise ValueError("invalid voice draft")
    except (ValueError, TypeError, KeyError):
        sid = str(wait["id"])
        return _ends(sid, "", now, "unreadable voice draft", wait, "FAILED", tell=lambda: _lost(sid, "voice"))
    ep = str(wait["id"]) if wait else str(episode_id or f"{(PU.EP_PREFIX if order.get('push') else 'BRK') if brk else 'SH'}{now:%Y%m%d%H%M}")
    key = str(draft["topic"].get("follow_of") or "") if wait else str((order or hit or {}).get("video_key") or "")
    if wait: quiet(draft, wait.get("title"))
    for why, word in ((_voice_cell(), "form_d"), ("" if PF.drive_room() else "his Google Drive is full", "drive")):
        if why: log(f"Shorts: a story is not started, nothing spent ({why})", "WARN"); return {"ok": False, "skipped": word, "why": why}
    ok_j, why_j = DOOR.may_start("short", now, form=FORM, follow=bool(key))
    if not ok_j: return {"ok": False, "skipped": DOOR.skipped(why_j), "why": why_j}
    est = price_now(key, bool(episode_id or own or rehearse), now); ok, why = _pays(ep, est, now)
    if not ok:
        if wait: SH._put(dict(wait, status=("FAILED (set aside: no money for its voice again - " + str(why)[:70] + ")")[:120]))
        if key and brk: LAD.order_tried(key, f"no money ({str(why)[:100]})", now)
        log(f"Shorts: paused ({why})", "WARN"); return {"ok": False, "skipped": "budget", "why": why}
    rec = {"ts": iso(now), "id": ep, "kind": "short", "title": "", "format": FORM, "ask": "", "yt_id": "", "ig": "", "fb": "", "status": "MADE", "views_7d": "", "file": "", "premise": "", "hook": "", "script": "", "sec": "", "slate": ST.MARK + "new", **({"follow_of": key} if key else {})}
    if rehearse:
        SH._TRIAL.add(ep)
        if G.trial_starts(own) <= 0: log(f"Shorts: the trial's Rs {G.trial_most():.0f} are used by an earlier try: not started", "WARN"); return {"ok": False, "skipped": "trial_money"}
    G.film_starts({ep})
    if not rehearse and not G.film_holds(ep, est): log("Shorts: another job holds the last of this month's money: not started, nothing spent", "WARN"); return {"ok": False, "skipped": "budget", "why": "another job holds the last of this month's money"}
    if wait: rec.update({k: wait.get(k) or "" for k in ("title", "script", "premise", "hook", "slate", "ask")}, voice_tries=SH._voice_tries(wait) + 1)
    try: (SH._put if wait else (lambda x: store().append("Specials", [x])))(dict(rec, status=SH.MAKING))      # on record BEFORE the first paid call: a job its time limit cuts off leaves this row
    except Exception as e: log(f"Short {ep}: its record could not be written ({scrub(e)[:100]}) - not started, nothing spent", "WARN", ep); return {"ok": False, "skipped": "record"}
    if key: LAD.order_tried(key, "a follow-up Short was started; nothing after this line means its job was cut off before the Short was finished", now)
    sc = draft.get("sc"); topic = {}; say = lambda what: (lambda: _lost(ep, what, brk)) if publish else None
    try:
        wd = os.path.join(WORK, ep); os.makedirs(wd, exist_ok=True)
        try: sc = sc or ST.story(ep, {"after": key, "title": _title(key)} if key else None, now, **({"own": True} if own else {}))
        except ST.Unjudged as e: return _ends(ep, key, now, str(e), rec, "HELD", {"held": True})
        except ST.Held as e: return _ends(ep, key, now, f"held: {scrub(e)[:200]}", rec, "FAILED" if isinstance(e, ST.Unwritten) else "HELD", {"held": True}, say("outside" if isinstance(e, ST.Unwritten) else "story"), err=e)
        st = sc["story"]; topic = {"premise": st["title"], "origin": "story", "new_subject": True, **({"follow_of": key} if key else {})}; rec["slate"] = ST.MARK + ST._name(st, ep)
        name = ST._name(st, ep); counted = _count_past(name, ep)      # before its pictures are known: what all its tries cost past one ceiling
        if not wait:      # one that waited for its voice has its line already
            from whatifs import storycold as COLD
            rec["ask"], st = COLD.asked(st, rec["slate"]); sc = dict(ST.script(st), story_notes=sc.get("story_notes"))
        rec.update(title=st["title"], premise=st["title"], hook="story", script=ST.text(st))
        notes = sc.get("story_notes") or []; SH.step(ep, "text", "m" if notes else "1"); SH._note_missed(ep, notes)
        if any("nobody judged it" in x for x in notes):
            return _ends(ep, key, now, f"{ST.UNJUDGED}: nothing is paid while the judge is away", rec, "HELD", {"held": True}, (lambda: __import__("whatifs.notify", fromlist=["send"]).send("slot_skipped", "The story judge (Gemini) is not answering, so no new Short was started. Nothing was paid, and it is tried again by itself. Nothing for you to do.", episode=ep, dedupe_key="special|lost|judge")) if publish else None)
        from whatifs import storylayer as LAY
        bad = LAY.missing(st); checks = [("story_script", "", ("aims missed, none holds it: " + "; ".join(notes)) if notes else "every aim met", "a story of ours that is whole, safe and new")]
        if bad: checks.append(("story_layers", bad, "", "every layer and cut file of the story is there and readable"))
        g = gate(ep, "short", checks)
        if not g["ok"]: return _ends(ep, key, now, f"held: {bad}", rec, "HELD", {"held": True})
        from whatifs import storypics as PICS, stranger as STRG
        from whatifs.manage import paused
        def shut(after):
            """The three doors before a picture: the job's time, his pause, and that what is paid can be kept. None = open."""
            left = SH.time_left_min()
            if left is not None and left < MAKE_MIN: return _ends(ep, key, now, f"the job's time ran out before its pictures: {left:.0f} minutes were left, {MAKE_MIN} are needed; no {after}picture paid", rec, "FAILED", {"skipped": "time"}, say("time"))
            if ep not in SH._TRIAL and paused(): return _ends(ep, key, now, f"the engine was paused while it was written: no {after}picture paid", rec, "FAILED", {"skipped": "paused"})
            if not PICS.keeps(ep, wd): return _ends(ep, key, now, f"{DISK_FULL if PICS.unkept(ep) == DISK_FULL else 'nothing can be kept in Drive right now'}: no {after}picture paid", rec, "FAILED", {"skipped": "unkept"}, say("outside"), PICS.unkept(ep))
        def stopped(status, why):
            SH.step(ep, "stills", "h"); return _ends(ep, key, now, f"held: {why}", rec, status, {"held": True}, (lambda: _told(ep, why, brk)) if publish else None)
        if PICS.back(st, wd) is False: return _ends(ep, key, now, "its paid pictures could not be read from Drive: nothing is bought twice", rec, "FAILED", {"skipped": "paid_unread"}, say("outside"))      # what an earlier try of this story had paid for
        if not sc.get("frame_zero"):      # a story that waited for its voice was shown to him before it waited
            if out := shut(""): return out
            if not os.path.exists(os.path.join(wd, PICS.BACK)):      # nothing of it is paid yet: its pictures may still be told anew
                from whatifs import storyugly as UGLY
                st, ugly = UGLY.before(st, ep); notes = notes + [f"ugly film: {ugly}"] if ugly else notes
            try: st, eye = PICS.frame_zero(st, ep, wd)
            except PICS.Held as e: PICS.save(st, ep, wd, first=False); return stopped("HELD" if isinstance(e, PICS.Spoilt) else "FAILED", scrub(e)[:200])
            except Exception: PICS.save(st, ep, wd, first=False); raise
            if eye["status"] == "missed": notes = ["first_picture: " + eye["why"], *notes]; SH._note_missed(ep, notes)      # it holds nothing: the better opening is made, and its row says so, first of all its notes (a long row of them is cut at its end)
            if st is not sc["story"] or eye["status"] == "missed": ST.reopened(st, ep, notes)
            sc = dict(ST.script(st), story_notes=notes, frame_zero=eye); rec.update(script=ST.text(st))
        rec["stranger"] = STRG.record(rec.get("stranger"), "frame_zero", sc["frame_zero"])
        kept = lambda shelf=True: PICS.save(st, ep, wd, shelf=shelf)
        try:
            from whatifs import storyvoice as SV; v = SV.speak(dict(st, least=ST.LEN_S[0], first=True), ep, wd)      # T1: under the breath the shots take their length from the voice, the film not under this
            if SV.keep(v, wd): kept(False)      # a job that is killed from here on leaves its first picture and its voice to the next try (25 Dec 2026; storyshort.cut_off)
        except ST.Held as e:      # its words do not fit the film: told as a fault of its story, one card for all such films
            kept(False); SH.step(ep, "stills", "h"); return _ends(ep, key, now, f"held: {scrub(e)[:200]}", rec, "HELD", {"held": True}, say("story"))
        except VO.NewVoiceOnce as e:
            kept(False)
            if SH._voice_tries(rec) > len(SH.VOICE_WAIT_H):      # its last try: set aside, never spoken by another voice
                from whatifs import eleven as EL; EL.short_unheard(ep, SH._voice_tries(rec))
                return _ends(ep, key, now, "its voices could not be had", rec, "FAILED", {"skipped": "voice"})
            _broke(ep); r_ = SH._voice_wait(rec, sc, topic, {"level": "story"}, brk, e, now)
            return r_ or _ends(ep, key, now, "its voices could not be had and its story could not be kept", rec, "FAILED", {"skipped": "voice"}, say("voice"))
        except Exception:
            kept()
            raise
        pl = plan(st, v); units = v["timeline"]["units"]; SH.step(ep, "gate", "1"); mine = PICS.free(ep, wd)
        for s in pl["shots"]: s["free"] = mine      # settled before its first picture, which has used a little of the credit since
        p_, c_ = PICS.at_home(st, v["secs"], wd)
        for s in pl["shots"]: s["had"] = ["picture"] * (s["i"] + 1 in p_) + ["clip"] * (s["i"] + 1 in c_)      # paid for by an earlier try: not counted again
        SF.counted(st, pl, wd); counted = _count_past(name, ep, taken_inr(pl["shots"]), counted)      # what is taken over counts into the ceiling, once
        rec.update(script="\n".join(u["text"] for u in units), sec=pl["seconds"], voice=VO.record(v["timeline"]))      # the words as they were spoken: a line left out for the length is no word of the film
        opened_by(rec, st)
        if rec["ask"] == "TRUE" and st["ask_line"]["say"] not in rec["script"]: rec["ask"] = "FALSE"      # left out for the length: nobody heard it
        _line_map(rec, units, pl, ep)
        est2 = SH.est_inr(FORM, pl); ok, why = _pays(ep, est2, now) if est2 > est + 0.05 else (True, "")
        if not ok: kept(); return _ends(ep, key, now, f"money: Rs {est2:.0f} for its pictures and clips ({str(why)[:80]})", rec, "FAILED", {"skipped": "budget"}, say("money"))
        if G.trial_left_inr() is not None:
            from whatifs import costguard as CG
            need, have = sum(x["inr"] for x in CG.lines("short", fmt=FORM, shots=pl["shots"], seconds=pl["seconds"]) if x["stage"] == "visuals"), G.trial_left_inr(making=True)
            if have is not None and need > have and G.film_past() and _once(pl["shots"]) <= have: log(f"Short {ep}: a part of it is paid for already and what is missing fits once under its ceiling: it goes on", "INFO", ep)      # its second tries may not fit; what is paid would lie there for ever (25 Dec 2026)
            elif have is not None and need > have: kept(); return _ends(ep, key, now, f"its pictures and clips cost about Rs {need:.0f} and {'the trial' if ep in SH._TRIAL else 'the film'}'s own {'stop' if ep in SH._TRIAL else 'ceiling'} leaves Rs {have:.0f} for them: none is paid", rec, "FAILED", {"skipped": "trial_money" if ep in SH._TRIAL else "film_money"}, say("money"))
        if out := shut("other "): kept(); return out
        from whatifs import costguard as CG
        planned = CG.lines("short", fmt=FORM, shots=pl["shots"], seconds=pl["seconds"])      # before its clips: the film itself uses the free credit up
        from whatifs import storytries as TRY
        try:
            got = PICS.make(st, v["secs"], ep, wd)
            if got.get("first_clip"): rec["stranger"] = STRG.record(rec.get("stranger"), "first_clip", got["first_clip"])
        except PICS.Held as e: PICS.save(st, ep, wd); return stopped("HELD" if isinstance(e, PICS.Spoilt) else "FAILED", scrub(e)[:200])      # HELD = the story's own fault, FAILED = the machine's, a seller's or the money's (shorts2.story_no)
        except Exception: PICS.save(st, ep, wd); raise
        finally: TRY.note(ep, v)
        if ST.shots(st)[0]["start"] != pl["shots"][0]["picture"]: pl["shots"][0]["picture"] = ST.shots(st)[0]["start"]; ST.reopened(st, ep, notes)
        SH.step(ep, "stills", "m" if got["again"] else "1"); SH._note_stood(ep, got.get("stood_in")); SH._note_uncut(ep, got.get("uncut")); DOOR.record_stills(ep, "pass", {"by": "storypics.look", "looked": got["looked"], "again": got["again"], "soft": {str(k): x for k, x in got["soft"].items()}, "stood_in": got.get("stood_in") or []})      # each picture and clip was looked at beside its people's sheet: a shot whose fault stayed was mended (SPARED), more than two have raised
        G.trial_clips_paid(); _tight(st, v, pl, got, rec, ep, wd)
        try: made = film(st, v, pl, got, ep, wd)
        except Exception: PICS.save(st, ep, wd); raise
        gf = judged(made, st, v, pl, rec, ep, wd)
        made, gf, more = SF.watched(st, made, gf, v, pl, got, rec, ep, wd)      # one blunt question, and what numbers can mend is mended for nothing
        first = _viewer_first(gf, None, st, pl, made, ep, wd)      # V1
        if first: st, sc, made, gf = _mended(st, sc, made, gf, v, pl, got, rec, ep, wd, notes, first)
        elif not gf["ok"] or more and SF.sure(made, pl, more["at"], ep, wd): st, sc, made, gf = _mended(st, sc, made, gf, v, pl, got, rec, ep, wd, notes, more if gf["ok"] else None)
        if DIR.viewer_no(gf.get("viewer")): DIR.note_next(ep, DIR.viewer_no(gf["viewer"]))      # still no after the one round (or no picture to mend): the next plan's note; the film goes on
        SH.step(ep, "file", "1" if gf["ok"] else "h")
        return _over(rec, sc, st, v, pl, made, g, gf, topic, ep, key, wd, publish, now, planned=planned)
    except Exception as e:
        if rec.get("made") and any(r.get("id") == ep and SH._made(r) for r in SH._rows()): _broke(ep); log(f"Short {ep} was made; a step after it failed: {scrub(e)[:200]}", "WARN", ep); return dict(rec, ok=True, path=os.path.join(WORK, ep, f"{ep}.mp4"))
        try: return _ends(ep, key, now, f"the Short failed ({DISK_FULL if disk_full(e) else scrub(e)[:100]})", rec, "FAILED", err=e, tell=say("story" if isinstance(e, ST.Held) else "money" if isinstance(e, G.NoRoom) else "outside"))
        except Exception: return {"ok": False, "why": scrub(e)[:200]}

DEEPER_DB = 6.0                         # a line that is drowned, a silence that is not silent: what lies under the voices goes down by so much, and no picture is made
BRIGHT_END = {"draw": "The very last moment is bright and clear, and things still move in it.", "faults": []}

def _wrong(gf, st, pl, made, ep, wd):
    """The ONE thing that is wrong with a finished film and can be mended from what is paid: {"said", and "story": told anew | "wrong": {("picture" | "clip", shot): what to draw instead} | "under": dB}. None = it is more than one thing, or one that
    nothing here mends (its length, its loudness, the whole of it)."""
    from whatifs import remake as RMK, storyview as VIEW
    if gf.get("lost"):
        two = VIEW.anew(st, gf["lost"], ep); return {"story": two, "said": "two viewers did not understand " + " and ".join(VIEW.POINTS[k] for k in gf["lost"]["lost"]) + ": its weakest pictures were made anew"} if two else None
    if not RMK.on() or len(gf["failed"]) != 1: return None
    what, why = gf["failed"][0][0], str(gf["failed"][0][1]); said = why[:160] + ": that alone was made anew"
    if what == "story_sound": return {"under": DEEPER_DB, "said": said} if re.search("are drowned|is not silent", why) and not re.search("LUFS loud|nothing is heard|could not be", why) else None
    if what == "ends_clean" or what == "story_film" and why.startswith("it ends in a fade") and ";" not in why: x = VIEW.piece(st, pl, len(pl["shots"])); return {"wrong": {x: BRIGHT_END}, "said": said} if x else None
    if what == "look_ok" or what == "short_stranger" and gf.get("eye") and all("deformed face" in p for p in gf["eye"].split("; ")): x = VIEW.where(st, pl, made["path"], why, ep, wd); return {"wrong": x, "said": said} if x else None
    return None

def first_kept(made, v, pl, rec, ep, wd, low=False):
    """The finished film's files beside themselves (".first"), its clock and its plan: what is returned puts all of it back. low = only its sound is made anew."""
    keep = {p: p + ".first" for p in dict.fromkeys([made["path"], made.get("cover") or "", os.path.join(wd, "bed.wav"), os.path.join(wd, "mix.wav"), os.path.join(wd, "captions.ass"), *((made.get("stems") or {}).values()), *(os.path.join(wd, f"sound_{x}.flac") for x in ("voice", "music", "effects"))]) if p and os.path.exists(p)}
    if not low and os.path.exists(v.get("wav") or ""): keep[v["wav"]] = v["wav"] + ".first"      # its clock is laid anew too
    if not low: keep.update({p: p + ".first" for n in os.listdir(wd) if re.fullmatch(r"c\d+(_laid|_rest)?\.mp4|f\d+\.png", n) for p in [os.path.join(wd, n)]})      # its shots too: the archive and the film that stays show the same (L24)
    was = copy.deepcopy((v, pl))
    for src, dst in keep.items(): shutil.copyfile(src, dst)
    def restore():
        for src, dst in keep.items():
            if os.path.exists(dst): os.replace(dst, src)
        if (v, pl) == was: return
        for now, old in zip((v, pl), was): now.clear(); now.update(old)
        rec["sec"] = pl["seconds"]; _line_map(rec, v["timeline"]["units"], pl, ep)
    return restore

def _viewer_first(gf, m, st, pl, made, ep, wd):
    """V1: the one viewer said NO - his one thing goes first into the one mend round. m = what that round would mend without him (None = nothing). Returns the round's mend, or None where his thing is in no
    one picture (then it is a note alone). A fault that holds the film is never pushed out of the round by him."""
    from whatifs import remake as RMK, storyview as VIEW
    thing = DIR.viewer_no(gf.get("viewer"))
    if not thing or not RMK.on(): return None
    if not gf["ok"]:
        m = m or _wrong(gf, st, pl, made, ep, wd)
        if not m or "wrong" not in m: return None      # his picture cannot join a mend of another kind
    x = VIEW.where(st, pl, made["path"], thing, ep, wd)
    if not x: return None
    both = {**x, **{k: val for k, val in (m or {}).get("wrong", {}).items() if k not in x}} if not gf["ok"] else x
    if len(both) > VIEW.SHOTS: return None
    return {"wrong": both, "said": f"the viewer: {thing}" + (f"; and {m['said']}" if not gf["ok"] else "")}

def _mended(st, sc, made, gf, v, pl, got, rec, ep, wd, notes, m=None):
    """ONE thing is wrong with the finished film (_wrong): that is made once more, everything else of it stays, and it is judged again. Never twice, and never for more than a third of a new film (storypics.once_more). (the story, its script, the film,
    its gate) - those of the first film when nothing here mends it, or the money or the job's time says no."""
    from whatifs import remake as RMK, shorts2 as SH, storypics as PICS, stranger as STRG
    from whatifs.manage import paused
    left = SH.time_left_min(); first = st, sc, made, gf
    if (left is not None and left < SH.MAKE_MIN) or (ep not in SH._TRIAL and paused()): log(f"Short {ep}: no time is left to mend it", "WARN", ep); return first
    m = m or _wrong(gf, st, pl, made, ep, wd)      # m: what the blunt question found in a film that passed, and a second eye saw too (stagefilm.watched)
    if not m: return first
    two = m.get("story") or copy.deepcopy(st); low = {"under": m["under"]} if "under" in m else {}
    if not low and not PICS.once_more(two, v["secs"], ep, wd, m.get("wrong")): return first
    from whatifs import storycut as CUT
    restore = first_kept(made, v, pl, rec, ep, wd, bool(low))
    RMK.note(ep, m["said"])
    try:
        if not low: CUT.whole(v, pl, wd); got = PICS.make(two, v["secs"], ep, wd); _tight(two, v, pl, got, rec, ep, wd); SH._note_stood(ep, got.get("stood_in")); SH._note_uncut(ep, got.get("uncut"))
        film2 = film(two, v, pl, got, ep, wd, **low)
        if gf.get("lost"): rec["stranger"] = STRG.record(rec.get("stranger"), "first_film", gf["lost"])
        gf2 = judged(film2, two, v, pl, rec, ep, wd)
    except Exception as e: log(f"Short {ep}: it could not be mended ({scrub(e)[:160]}): the first film stays held", "WARN", ep); restore(); return first
    if gf["ok"] and not gf2["ok"] or any(k in ("story_film", "story_sound") for k, _ in gf2["failed"]) and not any(k in ("story_film", "story_sound") for k, _ in gf["failed"]): restore(); return first
    for s, x in zip(pl["shots"], ST.shots(two)): s["picture"] = x["start"]
    ST.reopened(two, ep, [*notes, m["said"]]); log(f"Short {ep}: {m['said']}; judged again: {'whole' if gf2['ok'] else 'still held'}", episode=ep)
    return two, dict(ST.script(two), story_notes=notes, frame_zero=sc.get("frame_zero")), film2, gf2

def again(ep, why, ev=None):
    """THE FILM JUDGE SAID NO (publicdoor.sweep) to a made story film nobody can see yet: when it is for ONE thing that can be mended, that is made once more from the film's own archives (_mended), out of the film's own money, and the new file takes the
    place of the old one on its record. Its path, for the judge's second look, or "" - it is no such film, it was mended before, or it is not whole yet."""
    from whatifs import governor as G, ladder as LAD, release as REL, remake as RMK, shorts2 as SH, storypics as PICS
    no = re.findall(r"(\w+) is a no", str(why)); rec = next((dict(r) for r in store().rows("Specials") if r.get("id") == ep), None); step = LAD.row(ep) or {}
    if rec and ST.told(rec) and RMK.on() and not SH.on_youtube(rec):
        from whatifs import scenecut as SC
        if SC.scene_of(rec):      # 1 Jan 2027: a Short out of a long film has no footage of its own: it is mended from its kept picture
            from whatifs import scenemend as MEND
            return MEND.again(rec, why, ev)
    if not rec or not ST.told(rec) or not RMK.on() or len(no) != 1 or no[0] not in ("look_ok", "ends_clean") or not step.get("footage") or SH.on_youtube(rec): return ""
    steps = {**RMK._steps(rec), **(SH._STEPS_SEEN.get(ep) or {})}
    if steps.get("remake"): log(f"Short {ep}: the film judge said no, and it was mended once already", "WARN", ep); return ""
    SH._STEPS_SEEN[ep] = steps; os.makedirs(WORK, exist_ok=True); wd = tempfile.mkdtemp(prefix=ep + "_mend_", dir=WORK); G.film_starts({ep} | stopped_tries(str(rec["slate"])[len(ST.MARK):], ep))
    try:
        st, pl, v = _archived(step["footage"], wd); path = os.path.join(wd, f"{ep}.mp4"); shutil.copyfile(REL.master(rec)[0], path)
        if not PICS.brought(st, wd): return ""
        RMK.note(ep, "begun: " + str(why)[:120]); SH._put({"id": ep})      # before anything is paid: a job that is cut off here does not mend it a second time
        gf = {"ok": False, "failed": [(no[0], str(why))], "rows": []}; got = _parts(pl, wd); free = SF.judge_said(st, v, pl, got, {"path": path}, why, rec, ep, wd)      # numbers first: they cost nothing
        st, sc, made, gf2 = (st, dict(ST.script(st), story_notes=[]), free, {"ok": True}) if free else _mended(st, {}, {"path": path}, gf, v, pl, got, rec, ep, wd, [])
        if gf2 is gf: SH._STEPS_SEEN[ep].pop("remake", None); SH._put({"id": ep}); return ""      # nothing was made: it was refused once, not twice (remake.week)
        if not gf2["ok"]: return ""
        new = {k: x for k, x in SH._keep_master(ep, made["path"], None, now_utc()).items() if k in ("file", "sha")}
        if "file" not in new: return ""      # Drive took no copy: only the first film can be had tomorrow
        SH._put({"id": ep, "stranger": rec.get("stranger") or "", **new}); _card_shows(ep, rec.get("file"), new["file"])
        if foot := LAD.keep(ep, wd, sc, pl, v["timeline"]): store().update(LAD.TAB, "id", ep, {"footage": foot})
        return made["path"]
    finally: G.film_over()

def _card_shows(ep, was, new):
    """His open card links to the film that goes out, not to the one before it was mended."""
    a, b = (str(x or "").replace("drive:", "") for x in (was, new))
    try:
        for r in store().rows("Owner_Actions"):
            if a and r.get("status") == "OPEN" and str(r.get("episode_id")) == ep and a in str(r.get("text")): store().update("Owner_Actions", "id", r["id"], {"text": str(r["text"]).replace(a, b)})
    except Exception as e: log(f"Short {ep}: his card still links to the film before it was mended ({scrub(e)[:100]})", "WARN", ep)

def _archived(footage, wd):
    """(the story, the plan, the voices) of a made film from its archive (ladder.keep), its files on this job's disk. ValueError with the reason when it cannot be put together from it."""
    import zipfile
    from whatifs import publish as PUB
    os.makedirs(wd, exist_ok=True); z = os.path.join(wd, "kept.zip"); PUB.drive_download(footage, z); p = lambda n: os.path.join(wd, n)
    with zipfile.ZipFile(z) as f:
        for n in f.namelist():
            if re.fullmatch(r"c\d+(_laid|_rest)?\.mp4|f\d+\.png|voice\.wav|short\.json", n): f.extract(n, wd)
    d = json.load(open(p("short.json"), encoding="utf-8")); st, pl = (d.get("script") or {}).get("story"), d["plan"]
    if not st: raise ValueError("it is no story of the story road")
    if not os.path.exists(p("voice.wav")): raise ValueError("its voices are not in its archive")
    return st, pl, {"wav": p("voice.wav"), "timeline": d["timeline"], "seconds": pl["seconds"], "clock": [{"beat": s["beat"] + 1, "start": s["start"], "end": s["end"]} for s in pl["shots"]], "secs": [round(s["end"] - s["start"], 3) for s in pl["shots"]]}

def _parts(pl, wd):
    """The clips and pictures of a made film as storypics.make hands them over, from its archive."""
    p = lambda n: os.path.join(wd, n)
    return {"clips": [p(s.get("clip") or f"c{s['i']}.mp4") for s in pl["shots"]], "pictures": [p(f"f{s['i']}.png") for s in pl["shots"]], "by_code": [s["i"] + 1 for s in pl["shots"] if s.get("type") == "still"]}

def _title(key): return next((str(r.get("title") or "") for r in store().rows("Specials") if str(r.get("id")) == key), "")

def _told(ep, why, brk):
    """One line to him about a story whose pictures or clips kept a fault: it is not posted, and its place is owed."""
    try:
        from whatifs import notify as NT, shorts2 as SH
        if why.startswith(SH.WAITS):
            half = "free machine" in why; NT.send("slot_skipped", f"The free machine stopped in the middle of a film, and the month's money does not hold the bought rest ({why.split(': ', 1)[-1]}). The film keeps what it has and is tried again by itself. Nothing for you to do." if half else
                    "The seller of our moving pictures did not deliver all shots of a film today. The film keeps what it has and is finished by itself at its next try, all of it by one maker, so that it looks the same from start to end. Nothing for you to do.",
                    episode=ep, dedupe_key=f"special|waits{'' if half else '2'}|{now_utc():%Y-%m}"); return
        NT.send("slot_skipped", f"A new Short was stopped while its pictures were made: {why}. It is not posted; " + ("the follow-up of that winner is still open." if brk else "its place in the month is owed."), episode=ep, dedupe_key=f"special|{ep}")
    except Exception as x: log(f"the line about the stopped Short {ep} was not sent: {scrub(x)[:120]}", "WARN", ep)

def remix(ep, wd=None):
    """THE SOUND ANEW, for nothing (24 Dec 2026), by hand: a made film nobody can see yet is put together once more from its archive (ladder.keep): its own clips, voices and captions, with the sound today's story, library and code give it.
    No model and no seller is asked. The new file takes the film's place on its record only when its sound is whole; the old one stays in Drive. {"ok", "path", "was"} or {"ok": False, "why"}."""
    from whatifs import ladder as LAD, publish as PUB, release as REL, shorts2 as SH
    no = lambda why: (log(f"Short {ep} got no new sound: {why}", "WARN", ep), {"ok": False, "why": why})[1]
    rec = next((r for r in store().rows("Specials") if r.get("id") == ep), None); step = LAD.row(ep) or {}
    if not rec or not rec.get("made"): return no("no such film with an archive")
    if SH.on_youtube(rec): return no("it is public or on the channel already: its file stays as it is there")
    if not step.get("footage"): return no("no such film with an archive")
    os.makedirs(WORK, exist_ok=True); wd = wd or tempfile.mkdtemp(prefix=ep + "_sound_", dir=WORK)
    try: st, pl, v = _archived(step["footage"], wd)
    except ValueError as e: return no(str(e))
    today = next((x for x in ST.first_list() if x["id"] == st.get("id")), None)
    if today and len(today["beats"]) == len(st["beats"]): st = dict(st, beats=[dict(b, sound=t["sound"]) for b, t in zip(st["beats"], today["beats"])])
    made = film(st, v, pl, _parts(pl, wd), ep, wd)
    bad, found = heard(made, v["timeline"]["units"])
    if bad: return no(bad)
    fid = str(PUB.drive_upload(made["path"], f"{ep}_sound.mp4", public=False)[0]); was = str(rec.get("file") or "")
    store().update("Specials", "id", ep, {"file": "drive:" + fid, "sha": REL.sha(made["path"])}); _card_shows(ep, was, "drive:" + fid); log(f"Short {ep} has a new sound ({found}): {fid} takes the place of {was}, which stays in Drive", episode=ep)
    return {"ok": True, "path": made["path"], "was": was}

def _over(rec, sc, st, v, pl, made, g, gf, topic, ep, key, wd, publish, now, planned=None):
    """The film is made: kept with what it is made of, on record, on the ladder, and handed over - or held when it is broken. Bookkeeping never loses a paid film."""
    from whatifs import brain as BR, costguard as CG, ladder as LAD, opening as OPN, shorts2 as SH, stranger as STRG
    def try_(what, f, else_=None):
        try: return f()
        except Exception as x: log(f"Short {ep}: {what} ({scrub(x)[:120]}) - the Short is kept", "WARN", ep); return else_
    from whatifs import firsttry as FT
    try_("its count of first tries was not kept", lambda: S("FIRST_GO_ON", bool) and FT.note_film(ep, st.get("title"), FT.pieces(ep, FT.SHORT), now))
    footage = try_("its footage was not kept", lambda: LAD.keep(ep, wd, sc, pl, v["timeline"]))
    from whatifs import storyproof as PROOF
    try_("what shows how it was made was not kept", lambda: PROOF.keep(ep, wd, st, pl, v))
    try_("its brain tag was not written", lambda: BR.tag(ep, "short", title=st["title"], premise=st["title"], hook="story", sec=made["seconds"], lead=FORM, origin="story", arm=None, holdout=False))
    try_("its forecast was not written", lambda: BR.forecast(ep, "short", hook="story"))
    reviewed = try_("the count of reviewed Shorts was not read", lambda: sum(1 for r in SH._rows() if not SH._unmade(r) and not SH._kept(r)), 0)
    if gf["ok"] and not SH._not_checked((g, gf)):      # its cover is finished, and paid, only for a film that goes out: a held one keeps the free cut
        made["cover"], said = try_("its cover was not finished", lambda: COVER.finish(st, ep, wd, made["cover"]), (made["cover"], None))
        if said: rec["stranger"] = try_("what was said of its cover was not written down", lambda: STRG.record(rec.get("stranger"), "cover", said), rec.get("stranger"))
    if planned is not None: try_("its costs were not reconciled", lambda: CG.reconcile(ep, planned, "short story"))
    rec.update(SH._keep_master(ep, made["path"], made["cover"], now))
    from whatifs import dash as DS
    try_("its dashboard picture was not stored", lambda: DS.put_thumb(ep, made["cover"] or os.path.join(wd, "f0.png")))
    if not SH._not_checked((g, gf)): rec["checks"] = "pass"
    SH._note_find(ep, made.get("find"), st)
    SH._put(rec)
    from whatifs import storypics as PICS
    PICS.spent(st)      # only now: until its row stands, a retry must find what was paid
    from whatifs import notify as NOTE
    NOTE.close_key("special|lost|", "a Short was made again", prefix=True)
    try_("its ladder step was not written", lambda: LAD.enter(rec, topic, footage, hook_line=OPN.hook_of(v["timeline"]["units"])))
    if not gf["ok"]: rec.update(SH._file_hold(rec, gf, publish)); _broke(ep)
    elif ep in SH._TRIAL:
        rec["status"] = SH.TRIAL_KEPT; SH._put(rec); fid = str(rec.get("file") or "").replace("drive:", "")
        def card():
            from whatifs import notify as NT
            NT.send("special_held", f"The trial film '{st['title']}' is made and passed the checks of its file; the film judge looks at it next, and you hear of that only if it says no. The pipeline never posts it by itself, also not after your Resume. Nothing for you to do." + (f" Watch: https://drive.google.com/file/d/{fid}/view" if fid else ""), (), tier="now", episode=ep, dedupe_key=f"special|{ep}")
        try_("the line about the trial film was not sent", card)
    elif publish and HB.by_hand(rec, take=True): rec["status"] = SH.HAND_WAITS; SH._put(rec)      # rows B22, L36: its card comes after the film judge's yes (shorts2.hand_cards)
    elif publish: rec.update(SH._hand_over(rec, sc, made["path"], made["cover"], reviewed, now, gates=(g, gf)))
    if key: LAD.order_done(key, ep, now, kept=str(rec.get("status")) if SH._kept(rec) else "")
    log(f"Short {ep} (a story; {made['seconds']:.0f} s, {made['clips']} clips, loop {made['loop_diff']}): {st['title']} -> {rec['status']}", episode=ep)
    return dict(rec, ok=True, path=made["path"])
