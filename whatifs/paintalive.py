"""The painted film comes alive: its paintings really move before it is drawn (RULES 81). See docs/CURRENT/SYSTEM.md."""
# A drawn film whose paintings only slide past the camera is a slideshow, and a viewer who has just seen a real hit leaves it.
# Before a painted film's segments are drawn, EVERY view of it is made to move by the month's film machine (freemotion.takes, kind "clip"): a view with beings in it as ONE picture that moves
# whole, a view of a place alone by its painting. The clips are made small and sharpened on the same card (cloud_motion.sharpen); one that is refused is made once more. The clip stands in the
# painting's place in the plan (layer["film"], paintlive.Layer); the camera, the effects, the words and the sound stay as planned.
# Every no is a painting that stands still, as before: no credit, no key, no machine, a clip that cuts, melts or shows what was never there. It never holds a film and never
# raises; a film asks once (a job killed on the way does not ask again).
import copy, hashlib, json, math, os, re, shutil, time

from whatifs.core import FAKE, S, log, scrub
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

CLIP_W, CLIP_H, FPS = 832, 480, 24            # the size the model's makers recommend; it comes home sharpened to 1920 x 1080
# THE NUMBERS THAT EXPERIENCE MAY MOVE stand in Settings (1 Jan 2027: later nobody changes this code). Each is read when it is needed, as PA.FILM_USD or _n("FILM_USD"); a cell that is empty, no number or out of its
# bounds is the number tried here. None of them is a money stop: they say what is reckoned and what is good enough. What a film and a Short are reckoned at a cell may only lower; only their own bills (REAL) say more.
_CELLS = {
    "MOVING_LEAST": (lambda: S("PAINT_MOVE_SHARE", float), 0.85, 0.5, 1.0),      # so much of a film's views must have a clip of their own; the stop, never the aim, which is every view (K46)
    "UNTOLD_MOST": (lambda: S("PAINT_HELD_MOST", int), 3, 0, 20),                # so many scenes that nobody tells are held without one more ask (wayout)
    "REFUSED_MOST": (lambda: S("PAINT_LATE_CLIPS", int), 2, 0, 12),              # scenes of the first minute and great deeds the month's machine failed at twice, bought beside the film's own number
    "FILM_USD": (lambda: S("PAINT_FILM_USD", float), 4.3, 1.0, 4.3),             # what an 8.5-minute film with every view moving is reckoned at
    "SHORT_USD": (lambda: S("PAINT_SHORT_USD", float), 0.9, 0.2, 0.9),           # and its phone Short (one start, eight upright clips of five seconds)
    "FILM_LEAST_USD": (lambda: S("PAINT_FILM_LEAST_USD", float), 4.0, 1.0, 12.0),     # what the month must still have before a film is begun
}


def _n(name):
    cell, tried, least, most = _CELLS[name]
    try: got = cell()
    except Exception: got = None
    got = got if isinstance(got, (int, float)) and least <= got <= most else tried
    if name in REAL and (real := _took(name)) is not None: got = min(max(real, REAL[name][0]), REAL[name][1] or max(got, film_usd()))
    return got


REAL = {"FILM_USD": (2.0, None), "SHORT_USD": (0.5, 1.2)}      # once three have ended the month is planned with what they really took of the machine, inside these bounds (None: a film's own most, film_usd)


def _took(name):
    """The dollars of the machine the last three finished films (the dearest of them, as governor.films_bare_inr reckons) or Shorts (their mean) really took. None until three have ended, or when it cannot be read."""
    try:
        from whatifs import freemotion as FM
        from whatifs.core import store
        rows = FM._rows()
        if len(rows) < 3: return None
        if name == "FILM_USD": done = [str(r["id"]) for r in sorted((r for r in store().rows("Specials") if r.get("kind") == "setfilm" and r.get("format") == "comic" and r.get("id")), key=lambda r: str(r.get("ts") or ""), reverse=True)]
        else:
            from whatifs import scenecut as SC
            done = SC.made_eps()[::-1]
        from whatifs import comicfilm as CF
        asked = {str(d.get("id")): float(d.get("machine_need_usd") or 0) for _r, d in CF.papers()} if name == "FILM_USD" else {}      # what all its scenes asked for: a film that got less of a short month is no cheaper film
        got = [max(u, asked.get(i, 0.0)) for i in dict.fromkeys(done) if (u := FM.spent_usd(i, rows)) > .05][:3]
        return None if len(got) < 3 else max(got) if name == "FILM_USD" else sum(got) / 3
    except Exception as e: log(f"what the last ones took of the machine was not read ({type(e).__name__})", "WARN"); return None


def __getattr__(name):
    if name in _CELLS: return _n(name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


LEAST_S, MOST_S, OPEN_S = 1.8, 5.0, 60.0      # a clip's length; and the first minute, where a viewer decides
BREATH_S = 0.4                                # a clip is made so much longer than its view: the model takes a breath before anything happens
VIEW_LEAST_S = 0.6                            # a shorter view is over before anything has moved
SLOWEST = 0.6                                 # a view longer than its clip plays it slower, never slower than this; then its last picture stands
UNDER_WAY, TAIL_LEAST_S, TAIL_SLOWEST = 0.35, 0.25, 0.85      # a clip moves when its step is this share of its own brisk step; a settled tail this long is cut away, first by playing what moves this much slower at most
STAND_DONE_S, EARLY_MOST, STILL_START_S = 0.5, 0.5, 0.4      # nobody who has finished acting is seen longer than this; the next view may begin so much sooner; a start in which nothing moves for so long is cut away
DEED_LEADS_S = 0.3                              # ... but the deed comes so long before its own word at most; what must stay of the still start is played
FILM_MOST = 420                               # clips a film may order: every view of an eight and a half minute film
MINUTES = 50                                  # what the job must still have
LOT = 48                                      # so many pictures or clips are asked about in one question
STAND_MOST_S = 2.0                            # no view of the first minute, of a peak or longer than this is asked for after the others (standing)
NEAR = 1.35                                   # the one more ask's picture of the same deed is seen so much nearer (simpler)
STILL_PUSH = [1, 1.08]      # how the camera nears a flowing scene that has no clip
CLOSER = {"push": [1.15, 1.25], "at": [.5, .42]}      # the moving view beside a standing one, shown again: seen closer, so that it is no second showing of the same picture
DAYS_MOST = 3            # so many times more a film asks for the clips it lacks, and never fewer real asks before it is locked as one that does not move (_enough)
FIRST_LOT, REFUSED_FEW = 12, 4                # THE BRAKE: a flowing film's first scenes go first in its one order and are judged while the machine makes the next ones; more than so many of them refused, and the order is ended there (_brake)
LOOK_MOST_S = 180                             # so long the machine goes on while those first scenes are looked at (about fifteen scenes, USD 0.47); who has not answered by then is not waited for at the machine's price
WAYS = 3                                      # so many ways one painting's scene is told to the machine, each once: its deed, its first movement alone, the least that lives; then only another picture of it helps
HELD_MOST_H = 24.0                            # so long a film waits for a mend of its orders or its paintings (_hold); then it is laid aside with all it has, and the next film begins (comicfilm._waited_out)
ASK_REST_H, SHUT_REST_H = 2.0, 20.0           # the next ask comes with the next visit: only one film is made at a time, and each rest holds all of them; the long rest only where waiting has a reason (_rest_h)
AGAIN_LEAST = 3                               # so many refused clips are worth a second start of the machine
STILL, CUT = 0.6, 38.0                        # mean grey levels: a clip that moves less is no clip; one step that jumps more is a cut
SHEET_ROWS, PICS, THUMB = 8, 4, (256, 144)
BIG = (2 * THUMB[0], 2 * THUMB[1])            # a flowing scene's painting and its clip's last picture stand over the eight, in double size
WEAK_MOST = 1                                 # so many scenes whose deed is not fully seen go along in a second start that is made anyway; none opens one of its own (a take is about USD 0.03, a start USD 0.48)
STRIKE_MOVE_S, STRIKE_SAME_S = 1.0, 0.08      # the blow's sound goes to the second its deed strikes in the picture: so far at most, and not for less
DEED_BELIEVED = False                         # his small proof on real clips (1 Jan 2027): what vanishes, appears or is another scene he saw 5 of 5 times and refused no sound clip, a deed that is not done only 2 of 4. So his "ok" counts;
                                              # what he says of the deed, its second and its neighbour is asked (the question stays the proven one) and not used: no second start, no moved sound, no other neighbour comes of it. Each such clip says "unjudged"
DEEDS = {"full": 2, "weak": 1, "no": 0}       # how much of its deed a clip shows; nobody said = it is not called weak, and "unjudged" stands on the film
FLOW_PICS = 8                                 # a scene of up to 7.6 seconds (flowplan) is looked at in so many pictures, two rows of four
HEAD = "A hand-drawn painting with clean dark ink lines comes fully alive as big-budget feature animation for grown-ups. "
SHOT = " One fixed shot from one place: what fills the picture at the start still fills it at the end. "
TAIL = (SHOT + "Bodies, faces and cloth move fast, with weight and force, from the first frame to the last, and everybody finishes the movement they are caught in. "
        "Only those who are in the picture are ever in it, with the same ink lines, faces, colours and light as drawn, and every coat, sweater and shirt stays on and closed as drawn. No cut, no text.")
PLACE = (SHOT + "Everything moves fast, with weight and force, from the first frame to the last, and only what is drawn here is ever in the picture, with the same ink lines, colours and light. No cut, no text.")
BODY = re.compile(r"\b(he|she|him|his|hers?|man|men|woman|women|boys?|girls?|child|children|people|crowds?|passengers?|officers?|sailors?|everybody|somebody|faces?|eyes?|mouths?|hands?|fingers?|arms?|shoulders?|hair|hips?)\b", re.I)      # an order that spoke of bodies brought people into an empty harbour (30 Dec 2026)
CLEAR = " The air around them stays clear and empty."      # 30 Dec 2026: "water, smoke and light" stood in every order, and white puffs and splashes came up in corridors; where nothing burns or flows the order says so
WET = re.compile(r"\b(water|sea|waves?(?! (?:his|her|their|its|a|an|both|one|at|to|goodbye|back|away|hats?|hands?|flags?)\b)|spray|surf|foam|rain(?! down)|storm|snow|smoke|steam|breath|dust|fire|flames?|burns?|burning|explo\w*|splash\w*|harbour|river|fog|mist|clouds?|powder|sparks?)\b", re.I)
EYE = "You check short clips made from paintings, before a film shows them. Answer with JSON only, naming only what you see."
ASK = ('Each row is one clip: its first picture is the painting, the next three are what became of it. For each row say whether the clip can be shown. It can NOT when a thing or a person '
       'appears that was not in the painting and does not belong (a second copy of somebody, a huge object from nowhere, lettering), when a face or a body melts or becomes somebody else, or '
       'when the picture is broken or indecent, when anybody, a child above all, wears other or fewer clothes than in the painting (a coat or sweater come open or off, bare skin that was covered), or when white puffs or water come up where nothing burns or flows, or when a body hops or wobbles as in a cartoon for children. Fast movement, people running or turning round, spray and dust that the deed throws up are what is wanted and are fine. '
       'Answer: {"rows": [{"row": 1, "ok": true, "why": "what failed, in a few words"}]}, one entry for every row.')
ASK_FLOW = ASK.replace("Each row is one clip: its first picture is the painting, the next three are what became of it. For each row say", "Each numbered block is one clip of up to eight seconds. On top, large, stand the painting it was made from and the clip's last picture; under them eight pictures of the clip in their order. Hold them against the painting: who and what stands in it, and what they wear and hold, is still there and the same at the end. For each number say").replace("one entry for every row.", "one entry for every number.").replace(
    "or when white puffs", "when somebody who was in the painting is gone without having walked or fallen out of the picture, when hair grows or a hat or a crown becomes another thing or is lost, when two bodies melt into one or two people swap heads or hair, when a thing held in a hand turns into something else, or when white puffs").replace(
    '"ok": true, "why"', '"ok": true, "good": how many of its eight pictures, counted from the first, are still right (8 = all), "why"')      # a whole scene (flowplan)
OLD_, NEW_ = "Each numbered block of two rows is one clip of up to eight seconds, eight pictures in their order: the first is the painting, the others are what became of it.", ASK_FLOW[:ASK_FLOW.index(" For each number say")]
ASK_SMALL = ASK_FLOW.replace(NEW_, OLD_)      # the same question without the large pictures, word for word as it was until 1 January 2027: for every clip the film does not hang on (hung_on)
ASK_BOTH = ASK_FLOW.replace(NEW_, OLD_ + " Some blocks are larger: on top, large, stand" + NEW_.split("On top, large, stand")[1])      # both kinds in one question: a second question of its own would cost far more than the pictures
ASK_DEED = (' Then say how the deed written under its number below is seen, which changes nothing about "ok": "deed": "full" when somebody who never read it would name it from the pictures, "weak" when it is only begun, small or taken back, '
            '"no" when it is not seen or the opposite is done; "hit": the number of the picture in which it strikes or is done, 0 when none; "goes_on": under which other words this clip could go on without a lie, "before", "after", "both" or "none". '
            'Put "deed", "hit" and "goes_on" into each row. Where a line says what to look at, look there first; it may be wrong.\n\nTHE DEEDS\n')
DIRECT = "You are the animation director of the most watched animated films. Answer with JSON only."
MOVES = ('Each numbered picture is the first frame of a shot of about two seconds, and its row below gives the words spoken over it. For each picture write in one or two plain English sentences what '
         'everybody and everything in it DOES in those two seconds: the biggest, clearest movement that fits the words and the moment, so that it tells the words with the sound off. '
         'Move what the moment forces to move, in the order the force reaches it: who or what starts it, which part moves first, what follows, resists or is left behind, and what has visibly changed when it ends. '
         'No picture stands still: a stare breathes, narrows its eyes and closes a fist while the world behind it goes on. Say who moves which part of the body and which way, and what cloth, hair, '
         'things and the crowd do, and water or smoke only where it is painted. The action goes on from the pose that is drawn: a face changes what it feels, a fall falls, a crowd turns and runs, a lamp swings to its end. Every movement is full and strong, never "slightly", "gently" or "steady". Name people by how they '
         'look, not by name. Speak only of whom and what you can see in the picture: somebody who is outside it or shows only a hand is not named, or a stranger is painted in for them. Nobody new and nothing new comes in, no camera, no light effects, no word with two meanings (the front of a ship is its prow).\nAnswer: {"rows": [{"row": 1, "moves": "..."}]}, one entry for every number.\n\n')
DIRECT_PICS, DIRECT_THUMB = 12, (480, 270)
GREAT_KIND, GREAT_TOP, GREAT_ATONCE = "clip_omni_wide_3s", 12, 3      # the maker of the great moments: of three tried on one painting it alone kept the figure and gave it weight (30 Dec 2026)
GREAT_SCENE = {(False, 5): "clip_omni_wide_5s", (False, 8): "clip_omni_wide_8s", (True, 5): "clip_omni_tall_5s", (True, 8): "clip_omni_tall_8s"}      # a flowing film's whole scenes from the same maker, wide and upright, of the length that carries them
AGAIN_SHARE = 0.25           # so many of a film's clips are reckoned to be made once more
GOOD_LEAST_S = 2.0                            # the seconds a refused clip must be right for before its good part is shown
GREAT_HEAD = "The picture is the first frame of one single shot. Keep its painted style, its colours and every figure exactly as drawn. The camera stands still, no cut. It starts at once, fast, heavy and full of force: "
GREAT_TAIL = " Nobody and nothing new comes in, no text, no music."


HELD_CAM = {"push": [1.0, 1.12], "at": [.5, .42]}      # a flowing scene that got no clip: the camera closes in, for a frozen picture reads as a film that broke


def framed(x, clip):
    """The camera of a flowing scene: at rest over its clip, closing in where it has none; on a borrowed painting it stands nearer (flowplan.closer)."""
    from whatifs import flowplan as FP
    c = FP.closer(x)
    if not c: return {"push": [1, 1]} if clip else copy.deepcopy(HELD_CAM)
    z = round(1 + (c[2] - 1) / .45, 4)      # the camera moves a painting at the back by 45 of 100 of its push (paintlive)
    return {"push": [z, z if clip else round(z + .12, 4)], "at": c[:2]}


def on():
    try: return bool(S("PAINT_ALIVE_ON", bool))
    except Exception: return False


def _alone():
    """Does our own movement alone make every scene (movers.whole)? Then none of the sums below is asked of a film: nothing is bought."""
    from whatifs import movers as MV
    return MV.whole()


def own_only(): return _alone()      # the same one truth, for the sums of other modules: flowplan, governor, costguard, scenecut, eyemend


LOTS = 1e6      # machine dollars where no machine is asked: no plan ever lacks any


def great_most():
    """How many great moments a film may buy as real clips (cell PAINT_GREAT_CLIPS); 0 = none, and none while nothing comes alive at all."""
    try: return max(0, min(GREAT_TOP, int(float(S("PAINT_GREAT_CLIPS") or 0)))) if on() and not _alone() else 0
    except (TypeError, ValueError, KeyError): return 0


def great_inr(kind=GREAT_KIND):
    """One bought clip at today's price, in rupees."""
    from whatifs import sellers as SL
    return float(SL.usd(kind)) * S("USD_INR", float)


def sold(secs, up=False): return GREAT_SCENE[bool(up), 5 if secs <= 5.6 else 8]


def great_room(p, more=0, kind=GREAT_KIND, fits=None, held=None):
    """May this film buy one more great moment (`more` = already promised and not yet booked; held = their rupees, where they are of two prices)? Only under the film's own stop with everything still to come, with the month's doors open."""
    from whatifs import comicfilm as CF, governor as G, samplekinds as SK, sellers as SL
    try:
        inr = great_inr(kind); need = inr * (1 + more) if held is None else inr + held
        return bool(SK._key(SK.KINDS[kind]["provider"])) and bool(SL.door(kind)[0]) and (fits(need) if fits else CF._fits(p, need, "pictures")) and bool(G.extras_allowed(need, kind="film", ref=p["id"])[0])
    except Exception as e: log(f"no great moment was bought ({scrub(e)[:100]})", "INFO", p.get("id")); return False


def ready(): return not FAKE and (_alone() or all(os.environ.get(k) for k in FM_KEYS()))


def FM_KEYS():
    from whatifs import freemotion as FM
    return FM.KEYS


# THE MONTH'S MACHINE: its dollars are spread over the films the money carries; what they do not reach is bought as scenes, and no scene stays a still for them



def planned():
    """Are the month's long films painted ones that move, so that its money bounds their count?"""
    return on() and bool(S("PAINTED_ON", bool))


def by_machine():
    """Is the month's machine money a thing the films are planned on: paintings come alive, films are painted, and not by our own movement alone."""
    return planned() and not own_only()


def month_usd_left():
    """(free dollars, all dollars) the machine still has this month; all = free while paid use is off."""
    from whatifs import freemotion as FM
    if _alone(): return LOTS, LOTS
    used = FM.used_usd(); free = max(0.0, FM.free_usd() - used)
    return free, (max(free, FM.most_usd() - used) if S("FREE_MOTION_PAID_ON", bool) else free)


def scene_usd():
    """The machine's dollars for one scene of a film, its second tries with it: the film's dollars over its scenes."""
    from whatifs import comicfilm as CF, flowplan as FP
    return _n("FILM_USD") * FP.BEST_S / CF.ORDER_S[1]


def bought_inr(usd):
    """The rupees of the scenes bought in place of `usd` dollars of machine: of the next maker in MOVERS, else of the great moments' own."""
    if _alone(): return 0.0
    from whatifs import movers as MV
    return max(0.0, usd) / scene_usd() * (MV.scene_inr() or great_inr(sold(5.0)))


def paid_last(names):
    """Does the machine's PAID part come after these bought makers (in the order they are asked)? Yes where a scene of the first of them, its second tries with it, costs less than the machine's own past the free credit. A dearer maker is asked after all of the machine's dollars, as before."""
    from whatifs import movers as MV
    return bool(names) and MV.MODAL in MV.list_() and S("FREE_MOTION_PAID_ON", bool) and MV.inr(names[0]) * (1 + AGAIN_SHARE) < scene_usd() * S("USD_INR", float)


def share_inr(n):
    """A film's even share of the month's paid machine, in rupees: what the machine of the films made and the `n` still to come asks past the month's free dollars, in equal parts.
    The long films have the free dollars first: a Short moves by its film's moving scenes (lent) and asks clips of its own only of what no film needs (spare_usd)."""
    if _alone(): return 0.0
    from whatifs import freemotion as FM, governor as G
    from whatifs.core import now_utc
    left, all_ = month_usd_left(); made = G.long_videos_this_month(now_utc()); films = made + max(1, n)
    from whatifs import scenecut as SC
    shorts = SC.short_eps(); theirs = FM.used_usd([r for r in FM._rows() if str(r.get("ep")) in shorts]) if shorts else 0.0
    free = min(FM.free_usd(), left + made * _n("FILM_USD") + theirs)
    return max(0.0, min(films * _n("FILM_USD"), free + max(0.0, all_ - left)) - free) / films * S("USD_INR", float)


def spare_usd():
    """The machine dollars, free or paid, that no long film still to come needs: what Shorts move by. Under SHORT_USD there is no moving Short to be had."""
    from whatifs import governor as G
    from whatifs.core import now_utc
    if _alone() or not by_machine() or not G.long_first(): return PHONE_USD if not _alone() else LOTS
    return max(0.0, month_usd_left()[1] - G.long_kept(now_utc()) * _n("FILM_USD"))


def shorts_move(n):
    """So many Shorts can move once `n` long films have their machine: by the dollars no film needs, or without number where a bought maker of upright scenes comes before the machine's paid part (paid_last)."""
    if _alone(): return 10 ** 6
    from whatifs import movers as MV
    free, all_ = month_usd_left(); films = n
    if paid_last(able := MV.able(None)):
        if any(MV.shape(m, True) for m in able): return 10 ** 6
        films = min(n, int(free / _n("FILM_USD") + 1e-9))      # the other films' scenes are the next maker's
    return max(0, int((all_ - films * _n("FILM_USD")) / _n("SHORT_USD") + 1e-9))


def short_usd(shorts=1):
    """The machine dollars a Short may move by, once so many `shorts` are to have theirs. What no long film needs (spare_usd); and where a bought maker stands behind the machine (MOVERS), a film and its Shorts are one sum: the
    Shorts' dollars are there although the films could use them, as long as the scenes then bought in their place fit into the month's rupees and under each film's own stop, so that not one film to come is lost or left short."""
    if _alone(): return LOTS
    from whatifs import governor as G, movers as MV
    from whatifs.core import now_utc
    spare = spare_usd(); need = shorts * _n("SHORT_USD")
    if by_machine() and G.long_first() and paid_last(MV.able(None)) and (left := month_usd_left()[0]) < _n("FILM_USD"): spare = max(spare, left)      # free dollars that carry no whole film: no film asks for them first
    if spare >= need - 1e-9 or not by_machine() or not G.long_first() or not MV.stands_now(): return spare
    try:
        n = G.long_kept(now_utc()); free, all_ = month_usd_left()
        if all_ < need - 1e-9: return spare
        if n <= 0: return max(spare, _n("SHORT_USD"))
        film = lambda usd: share_inr(n) + bought_inr(_n("FILM_USD") - usd / n)      # what one film's movement takes out of its stop (stop_holds), with so many dollars left for all of them
        paid = lambda usd: max(0.0, min(n * _n("FILM_USD"), all_ - usd) - max(0.0, free - usd)) * S("USD_INR", float); push = paid(need) - paid(0.0)      # the free dollars a Short takes, a film pays
        more = n * (film(all_ - need) - film(all_)) + push + (need - min(need, free)) * S("USD_INR", float); room = G.production_room_inr() - G.reserve_left_inr(now_utc()) + G._begun_comic_had() - n * G.long_price() - G.shorts_keep_inr(n) + G.stories_off_inr(n) - month_inr(n)      # as extra_great counts it, the Shorts' machine apart: that is `more`
        holds = min(G.long_price(), bare_film_inr()) + film(all_ - need) + max(0.0, push) / n <= _stop_for_moving() + 0.5
        return max(spare, _n("SHORT_USD")) if more <= room + 0.5 and holds else spare
    except Exception as e: log(f"whether the Shorts' machine money can be bought back was not read ({type(e).__name__}): they get what the films leave", "WARN"); return spare


def month_inr(n, shorts=0):
    """What the machine costs `n` more films in rupees, and `shorts` Shorts counted with them: the dollars past the free ones, and the scenes bought where all its dollars do not reach."""
    if n <= 0 or _alone() or not by_machine(): return 0.0
    free, all_ = month_usd_left(); need = n * _n("FILM_USD") + shorts * _n("SHORT_USD")
    from whatifs import movers as MV
    if paid_last(able := MV.able(None)):      # whole films by the free credit, the others by the next maker; the free dollars that carry no whole film are the Shorts'
        whole = min(n, int(free / _n("FILM_USD") + 1e-9)); theirs = max(0.0, shorts * _n("SHORT_USD") - (free - whole * _n("FILM_USD")))
        dollars = 0.0 if any(MV.shape(m, True) for m in able) else min(theirs, all_ - free)      # no upright scene to be had from it: a Short moves by the machine
        return bought_inr((n - whole) * _n("FILM_USD") + theirs - dollars) + dollars * S("USD_INR", float)
    return max(0.0, min(need, all_) - free) * S("USD_INR", float) + bought_inr(need - all_)


def film_stop():
    """The stop a film written ahead really meets (comicfilm.stop: its own price at most, never above COMIC_FILM_MAX_INR). It is read, never raised."""
    from whatifs import comicfilm as CF
    return CF.stop({"id": "", "ahead": True, "flags": {}, "seconds": CF.ORDER_S[1]})


def _last_looks_inr(sec=None):
    """What the check and the door may ask past their usual price: kept back, so that no finished film is lost at its last two looks."""
    from whatifs import comicfilm as CF
    sec = float(sec or CF.ORDER_S[1]); return CF.look_inr(sec, own=True) - CF.look_inr(sec) + CF.door_inr(sec, own=True) - CF.door_inr(sec)


def bare_film_inr():
    """What a film asks of its own stop before any clip is bought: the plan's usual price with its Short's paintings, or what the last films really cost without their bought clips (governor.films_bare_inr)
    with the last two looks' reserve. Until three films have ended: COMIC_KEEP_INR less its great clips."""
    from whatifs import comicfilm as CF, flowplan as FP, governor as G
    try: kept = float(S("COMIC_KEEP_INR") or 0)
    except (TypeError, ValueError): kept = 0.0
    real = G.films_bare_inr()
    real = kept - great_most() * great_inr(sold(5.0)) if real is None else real + _last_looks_inr()
    plan = CF.rest_inr({"id": "", "ahead": True, "flags": {}}, "") + _last_looks_inr() + (FP.short_inr() if FP.on() else 0.0)
    from whatifs import scenedirector as SD
    return max(plan - SD.usual_more_inr(), real)      # the stronger director gives way inside its film: neither the plan here nor what the films cost holds it


def _stop_for_moving():
    """film_stop without the room of what gives way first (the stronger scene director, the made music): the month's count and its machine are planned on this, so neither ever takes a moving scene's room."""
    from whatifs import comicfilm as CF, musicmade as MM, paintfilm as PF, scenedirector as SD
    price = CF.price_inr({"id": "", "ahead": True, "flags": {}, "seconds": CF.ORDER_S[1]})
    return min(price - SD.most_more_inr(PF.shot_parts()) - MM.most_inr(), film_stop())


def moving_inr():
    """What one film's paid machine and the scenes bought in its place take out of its stop this month (stop_holds' own sum); nothing while the free dollars carry the films."""
    if _alone() or not by_machine(): return 0.0
    try:
        from whatifs import governor as G
        from whatifs.core import now_utc
        n = max(1, G.long_kept(now_utc())); all_ = month_usd_left()[1]
        return share_inr(n) + bought_inr(_n("FILM_USD") - all_ / n)
    except Exception as e:
        log(f"what the machine takes of a film was not read ({type(e).__name__}): the film is weighed without it", "WARN"); return 0.0


def stop_holds(n, price):
    """With `n` films sharing the machine, can each of them (kept at `price` rupees) be made whole under its own stop? Its even share of the paid machine and of the scenes bought in its place
    is its money (share_inr: no film pays the whole machine for coming late, so films never leave the plan in pairs); the clips bought for great moments give way to them, so they are not counted."""
    if _alone() or not by_machine(): return True
    all_ = month_usd_left()[1]
    more = share_inr(n) + bought_inr(_n("FILM_USD") - all_ / n)
    return more <= 0 or min(price, bare_film_inr()) + more <= _stop_for_moving() + 0.5


def share_usd(n):
    """The machine dollars this film may use: its own most, or its even part of what the month has left for the `n` films still to come."""
    all_ = month_usd_left()[1]
    return min(film_usd(), all_ / n) if n > 0 and all_ < n * max(_CELLS["FILM_USD"][1], _n("FILM_USD")) else film_usd()      # against the number in the code too: a lower cell plans more films and never lets one of them take more than its even part


def extra_great(n):
    """Money left over goes first into the films' openings and great moments: so many clips more for this film out of what is left once each of `n` films
    and its Short keeps its money, the machine included. While the month still wants more films than its money carries (the count and the days and the week's pace that are left), what is left over waits for the next film."""
    import calendar
    from whatifs import governor as G
    from whatifs.core import now_utc
    from whatifs import movers as MV
    if n <= 0 or not G.long_first() or not great_most(): return 0
    try:
        now = now_utc(); days = calendar.monthrange(now.year, now.month)[1] - now.day + 1
        if n < min(G.long_kept(now, pace=False), G._pace_left(now, days)): return 0
        spare = (G.production_room_inr() - G.reserve_left_inr(now) + G._begun_comic_had() - n * G.long_price() - G.shorts_keep_inr(n) + G.stories_off_inr(n) - month_inr(n)) / n
    except Exception as e: log(f"what the month has left over was not read ({type(e).__name__}): no clip more is bought", "WARN"); return 0
    return max(0, min(GREAT_TOP - great_most(), int(spare // great_inr(MV.great_kind(5.0) or sold(5.0)))))


def affordable():
    """May a painted film be begun? Not while the month's machine money could not make it move: it would end as stills, and everything paid for it would lie there: what is left of it carries the film to its end, the scenes with it that the film's own stop can buy. A shut or empty machine holds no film that a bought maker in MOVERS can carry under its stop (movers.carries). True where no machine is set up (a rehearsal)."""
    if not on() or _alone() or not ready(): return True
    from whatifs import freemotion as FM, movers as MV
    try:
        from whatifs import governor as G
        return (MV.MODAL in MV.list_() and FM.stop_usd() - FM.used_usd() >= _n("FILM_LEAST_USD") and not _closed() and (month_usd_left()[1] >= _n("FILM_USD") or stop_holds(1, G.long_price()))) or MV.carries()
    except Exception as e: log(f"the machine's month could not be read ({type(e).__name__}): no painted film is begun now", "WARN"); return False


def _closed():
    """Was the machine's last run of ours turned away whole, and is it still so? Then a new painted film would only wait and be given up with everything paid for it. A refused key is asked again for free (its meter)."""
    from whatifs import freemotion as FM
    if _alone(): return False
    last = (FM._rows() or [{}])[-1]; why = str(last.get("why"))
    if why not in ("refused", "credit") or int(float(last.get("used") or 0)): return False
    return str(last.get("month")) == FM.month() if why == "credit" else FM._meter() is None


def film_usd():
    try: return max(0.0, float(S("PAINT_ALIVE_USD") or 0))
    except (TypeError, ValueError, KeyError): return 0.0


# ------------------------------------------------------------------ the views of a film
def views(plans):
    """Every view in film order: (shot, view, its plan)."""
    for i, q in enumerate(plans or []):
        for j, x in enumerate(q if isinstance(q, list) else [q]):
            if isinstance(x, dict) and not x.get("cuts"): yield i, j, x


def grounds(x):
    """The layers of a view that are whole paintings behind everything: the first one and the two of a change. (layer, the second it comes in)."""
    L = x.get("layers") or []
    if L and isinstance(L[0], dict) and L[0].get("pic"): yield L[0], 0.0
    for q in L:
        c = q.get("change") if isinstance(q, dict) else None
        if isinstance(c, dict):
            for side in ("from", "to"):
                if isinstance(c.get(side), dict) and c[side].get("pic"): yield c[side], (float(c.get("at") or 0) if side == "to" else 0.0)


def painting(path):
    """Is this file a whole painting and no figure cut out of its ground: a cut-out moved by itself would bring a black room with it."""
    import cv2
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED); return im is not None and (im.ndim < 3 or im.shape[2] < 4 or bool((im[:, :, 3] > 250).mean() > .995))


def bared(plans): return [[bare(x) if isinstance(x, dict) else x for x in q] if isinstance(q, list) else bare(q) if isinstance(q, dict) else q for q in plans or []]


SCRATCHES = ("jag", "slash", "bolts", "seam", "saw", "lines", "roar", "ripple", "tremble")      # drawn over one spot of a still painting: over somebody who moves they lie across a face (seen 30 Dec 2026)
GROUND_PIECES = ("sky", "stars", "sea")      # what our own drawing puts behind somebody where no painting stands: it belongs to the picture, everything else drawn flies through it


def drawn_ground(x):
    """The drawn sky, stars and sea a view without a painting stands on."""
    out = []
    for q in x.get("layers") or []:
        if not isinstance(q, dict) or "piece" not in q: break
        if q["piece"] in GROUND_PIECES: out.append(q)
    return out


def beings(x):
    L = [q for q in x.get("layers") or [] if isinstance(q, dict) and "piece" not in q]
    return L if drawn_ground(x) else L[1:] if (x.get("layers") or [None])[0:1] == L[0:1] else L


def faces(q):
    """The paintings one being is shown in: its own, or its poses one after the other."""
    return [q["pic"]] if q.get("pic") else [z["pic"] for z in q.get("poses") or [] if isinstance(z, dict) and z.get("pic")]


def stands(x):
    """Can this view be made one picture: a painting with its beings in it, as they are caught on their way, and no letters and no change of the painting itself. The clip moves them, not we."""
    b = beings(x)
    return bool(b) and (next(grounds(x), None) is not None or bool(drawn_ground(x))) and not x.get("letters") and all(faces(q) and not any(k in q for k in ("change", "split")) for q in b)


def bare(x):
    """The view without anything alive() laid in: what its name is taken from, so that it is the same before and after."""
    x = copy.deepcopy(x); x.pop("cover", None)
    if isinstance(x.get("was"), list): x["layers"] = x.pop("was")
    for q, _ in grounds(x): q.pop("film", None)
    return x


def name_of(x):
    """A view's name: what stands in it and how, not when it comes in the film."""
    q = bare(x); return hashlib.sha256(json.dumps([q.get("layers"), q.get("w"), q.get("h")], sort_keys=True, default=str).encode()).hexdigest()[:12]


# ------------------------------------------------------------------ the clips into the plans
def _speed(secs, have): return 1.0 if secs <= have else max(SLOWEST, have / secs)


HIT_MOVES_S, PEAK, SECOND_PEAK = 0.5, 2.0, 0.8      # ORDER 9 (1 Jan 2027): so far a sound may move to where its blow is seen; a blow is seen where the pictures jump twice as far as usual, and nowhere else nearly as far


def _blows(shot):
    """The seconds of a scene on which something strikes: its sounds that are blows."""
    from whatifs import stagesound as SO
    shot = shot if isinstance(shot, dict) and shot.get("flow") else {}; t0 = float(shot.get("t0") or 0)
    return [round(float(h.get("told", h["t"])) - t0, 3) for h in shot.get("hits") or [] if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and h["t"] >= t0 and re.search(SO.BLOWS, str(h.get("what") or ""))]


def contact(step, begin, end, rate):
    """The second of a clip on which its blow lands: its one strongest jump from picture to picture; None = no single one stands out."""
    import numpy as np
    run = step[begin:max(begin + 3, int(end * rate))]
    if len(run) < 6: return None
    k = int(np.argmax(run)); far = [x for i, x in enumerate(run) if abs(i - k) > .25 * rate]
    return round((begin + k + 1) / rate, 3) if far and run[k] >= PEAK * float(np.median(run)) and max(far) < SECOND_PEAK * run[k] else None


def _landed(clip, secs, head, lead=0.0):
    """(where the showing of a clip with a blow begins, the blow's second in its scene, how far its sound moves): the clip begins so that the jump falls on the sound, as far as it reaches without a standing
    start or an end that is missing; what is left the sound moves, HIT_MOVES_S at most. None = it stays as it is. Where the blow is seen: the second the judge of the clip named ("hit": he knows the deed), else
    its one clear jump ("contact"). What lies further apart than this reaches, the sound alone may still follow (struck, paintfilm.hits)."""
    c, got = clip.get("hit") or clip.get("contact"), []
    low, high = max(0.0, head - STAND_DONE_S), max(head, float(clip["secs"]) - secs)
    for b in clip.get("blows") or () if c else ():
        at = min(high, max(low, c - (b + lead))); rest = c - at - (b + lead)
        if abs(rest) <= HIT_MOVES_S + 1e-6 and b + rest >= 0: got.append((abs(rest), abs(at - head), at, b, rest))
    return min(got)[2:] if got else None


def _in_movement(secs, clip):
    """The speed of a whole view's clip: as before, and a little slower where its tail has settled, so that the cut at the view's end lies in the movement."""
    if clip.get("blows"): return 1.0      # a blow is never slowed to fill time: its neighbour lends it (cover)
    head = float(clip.get("head") or 0); speed = _speed(secs, clip["secs"] - head)
    return min(speed, max(TAIL_SLOWEST, _speed(secs, float(clip["end"]) - head))) if clip.get("end") else speed


def _file(pic): return re.sub(r"\.up\d+(?=\.[a-z]+$)", "", os.path.basename(str(pic).replace("\\", "/")))      # the phone version shows a finer copy of the same painting (paintcut: quay.up160.png)


def _word(shot):
    """The second of a scene on which its deed is named: the word of its first sound, else of its first later step; None = no word is known."""
    shot = shot if isinstance(shot, dict) else {}; t0 = float(shot.get("t0") or 0)
    got = [float(h["t"]) - t0 for h in shot.get("hits") or [] if isinstance(h, dict) and isinstance(h.get("t"), (int, float)) and h["t"] >= t0]
    got = got or [float(g["at"]) for g in (shot.get("flow") or {}).get("goes") or [] if isinstance(g, dict) and g.get("at")]
    return round(min(got), 3) if got else None


def _from(clip, word=None, speed=1.0):
    """The second of its clip a view begins at: a motionless start ("moves" = the second the clip starts to move) is cut away, so far that the deed comes DEED_LEADS_S before its word at most."""
    head, moves = float(clip.get("head") or 0), float(clip.get("moves") or 0)
    if not moves: return head
    return max(0.0, moves - (max(0.0, word - DEED_LEADS_S) * speed if word is not None else 0.0))      # the still start is played as far as the word asks, from its first picture if need be


def _begun(clip, secs, lead=0.0):
    """A whole view's clip as this view shows it: its "head" is where the showing begins."""
    word = clip.get("word"); word = None if word is None else word + lead
    speed = _in_movement(secs, {**clip, "head": _from(clip, word)})
    head = _from(clip, word, speed); landed = _landed(clip, secs, head, lead) if clip.get("blows") else None
    return {**clip, "head": round(landed[0] if landed else head, 3), "landed": landed}


def brief(plans, still):
    """A view that stands still is on screen as short as the words allow (ownfilm, cell COVER_OVER_ON): its seconds go to the moving view beside it in the same shot, which plays so much longer. The shot keeps its length."""
    for q in plans or []:
        L = [x for x in q if isinstance(x, dict) and not x.get("cuts")] if isinstance(q, list) else []
        for j, x in enumerate(L):
            if name_of(x) not in still: continue
            near = next((L[i] for i in (j - 1, j + 1) if 0 <= i < len(L) and name_of(L[i]) not in still), None); spare = float(x.get("secs") or 0) - VIEW_LEAST_S
            if near is None or spare <= 0: continue
            for y in (x, near): y.setdefault("full_secs", y.get("secs"))
            x["secs"] = VIEW_LEAST_S; near["secs"] = round(float(near["secs"]) + spare, 4)


def _brief_cuts(plans, V, still):
    """... and a still view that is a shot of its own: the next shot begins so much sooner, as far as its clip bears being played slower (_retime's own measure)."""
    top = {id(q) for q in plans if isinstance(q, dict)}
    for x, y in zip(V, V[1:]):
        if name_of(x) not in still or name_of(y) in still or id(x) not in top or id(y) not in top or y.get("lead"): continue
        secs = float(y.get("secs") or 0); early = round(max(0.0, min(EARLY_MOST, secs * (1 / TAIL_SLOWEST - 1), float(x.get("secs") or 0) - float(x.get("early") or 0) - VIEW_LEAST_S)), 3)
        film = (y.get("layers") or [{}])[0].get("film") if y.get("was") else None
        if not early or not film: continue
        x["early"] = round(float(x.get("early") or 0) + early, 3); y["lead"] = early; film["speed"] = round(float(film.get("speed") or 1) * max(TAIL_SLOWEST, secs / (secs + early)), 3)


def lay(plans, known, retime=True, shots=()):
    """Every clip this film has, in its places; how many views move. A view that is one picture takes its own clip; every other one the clip of the painting behind it. The same painting in two views
    in a row goes on where it was. Laid again it says the same."""
    from whatifs import flowplan as FP
    for h in (h for s in shots or () if isinstance(s, dict) for h in s.get("hits") or [] if isinstance(h, dict) and "told" in h): h["t"] = h.pop("told")      # a sound that was moved to its blow stands on its word again before it is laid anew
    for _i, _j, x in views(plans):
        if "full_secs" in x: x["secs"] = x.pop("full_secs")
    if known.get("brief"): brief(plans, set(known["brief"]))
    pics, ones, moving, last = known.get("pics") or {}, known.get("views") or {}, 0, ("", 0.0); by_file = {_file(k): c for k, c in pics.items()}; owned = {}
    for k, (_i, _j, x) in enumerate(views(plans)):
        secs = float(x.get("secs") or 0)
        for z in ("early", "lead", "replay", "stands"): x.pop(z, None)
        if isinstance(x.get("was"), list): x["layers"] = x.pop("was")
        for q, _ in grounds(x): q.pop("film", None)
        if x.get("grave"): continue      # K46: never shown again (drop): the views beside it tell its words
        held = FP.flows(x)
        if held: x["cam"] = framed(x, True)      # its clip carries the movement
        own = ones.get(name_of(x)) or ones.get(x.get("flow_was"))      # a scene that was told anew plays its old clip until its new one is home (flowplan.again)
        if own and not (own.get("lent") or own.get("instead") or whole(x)): own = None
        if any(isinstance(q, dict) and q.get("flow") for q in x.get("layers") or []) and not FP.closer(x): x["cam"] = {**(x.get("cam") or {}), "push": [1, 1] if own else STILL_PUSH}      # a scene without a clip is never a frozen picture: the film's own check refuses one that stands for 1.5 s (31 Dec 2026). A borrowed painting keeps the nearer camera (framed), or it is its neighbour's picture again
        if own:
            own = {**own, "word": _word(shots[_i]) if _i < len(shots) else None, "blows": _blows(shots[_i]) if known.get("lands") and _i < len(shots) else []}; shown = _begun(own, secs)
            begin = float((x.get("trim") or {}).get("skip") or 0)      # a view cut to its sound is drawn from the middle of its own clock: its clip begins there too
            x["was"] = x["layers"]
            x["layers"] = [{"pic": own["still"], "near": 0, "fields": [], "size": 1.0, "film": {"pic": own["pic"], "t0": round(begin, 4), "skip": shown["head"], "speed": round(_in_movement(secs, shown), 3), **({"strike": own["hit"]} if own.get("hit") else {}), **({"blow": True} if own["blows"] else {}), **({"own": True, "faces": own.get("faces") or []} if own.get("by") == "own" else {})}}] + [copy.deepcopy(q) for q in x["was"] if isinstance(q, dict) and "piece" in q and not any(q is g for g in drawn_ground({"layers": x["was"]}))]
            owned[k] = own; own["shot"] = shots[_i] if own["blows"] else None; moving += 1; last = ("", 0.0); continue
        hit, here = False, {}
        for q, at in grounds(x):
            c = pics.get(q["pic"]) or by_file.get(_file(q["pic"]))
            if not c: continue
            if not at and q["pic"] in here: q["film"] = dict(here[q["pic"]]); continue      # a change's old side is the very picture that stands behind it
            skip = last[1] if last[0] == q["pic"] and last[1] + VIEW_LEAST_S < c["secs"] and not at else _from(c)
            q["film"] = {"pic": c["pic"], "t0": round(at, 3), "skip": round(skip, 3), "speed": round(_speed(secs - at, c["secs"] - skip), 3)}; hit = True; here.setdefault(q["pic"], q["film"])
            last = (q["pic"], skip + (secs - at) * q["film"]["speed"])
        moving += hit
        if held and not hit: x["cam"] = framed(x, False)
        if not hit: last = ("", 0.0)
    if retime:
        _retime(plans, [x for _i, _j, x in views(plans)], owned)
        if known.get("brief"): _brief_cuts(plans, [x for _i, _j, x in views(plans)], set(known["brief"]))
    return moving


def _retime(plans, V, owned):
    """Nobody who has finished acting stands on screen longer than STAND_DONE_S. The view plays slower (TAIL_SLOWEST at least), then the next view begins sooner (the cut moves, the voice does not), and only for
    what is then still left, the view keeps the facts ("stands") for the cut to settle (paintfilm.as_cut)."""
    top = {id(q) for q in plans if isinstance(q, dict)}
    for k, x in enumerate(V):
        clip = owned.get(k)
        if not clip: continue
        secs = float(x.get("secs") or 0) + float(x.get("lead") or 0); clip = _begun(clip, secs, float(x.get("lead") or 0))
        if clip.get("landed"):      # the sound goes to the second on which the blow is seen
            for h in clip["shot"]["hits"]:
                was = h.get("told", h.get("t")) if isinstance(h, dict) else None
                if isinstance(was, (int, float)) and abs(was - float(clip["shot"].get("t0") or 0) - clip["landed"][1]) < 2e-3 and abs(clip["landed"][2]) > .02: h.update(t=round(was + clip["landed"][2], 3), told=was)
        film = x["layers"][0]["film"]; head = film["skip"] = clip["head"]; done = float(clip.get("end") or clip["secs"])
        words = max(TAIL_SLOWEST, float(x.get("secs") or 0) / secs) if x.get("lead") and not clip.get("blows") else 1.0      # begun sooner, it plays that much slower: its deeds stay near their words
        film["speed"] = round(min(_in_movement(secs, clip), words), 3); stands = secs - (done - head) / film["speed"]
        if stands <= STAND_DONE_S: continue
        nxt = owned.get(k + 1)
        if nxt and id(x) in top and id(V[k + 1]) in top:
            slow = 1.0 if nxt.get("blows") else TAIL_SLOWEST; room = (nxt["secs"] - _from(nxt, nxt.get("word"), slow)) / slow - float(V[k + 1].get("secs") or 0)
            early = round(max(0.0, min(stands, EARLY_MOST, room, float(V[k + 1].get("secs") or 0) * (1 / TAIL_SLOWEST - 1), float(x.get("secs") or 0) - VIEW_LEAST_S)), 3)
            if early: x["early"] = V[k + 1]["lead"] = early; stands -= early
        if stands > STAND_DONE_S and id(x) in top: x["stands"] = {"secs": round(stands, 3), "done": round((done - head) / film["speed"], 3), "end": round(done, 3)}


# ------------------------------------------------------------------ a clip as it came home
def _within(im, w, h):
    """A picture inside w x h: a wide one fills it, an upright one stands in it whole, never squashed."""
    import cv2, numpy as np
    H, W = im.shape[:2]
    if W >= H: return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    n = max(1, round(W * h / H)); out = np.full((h, w, 3), 255, np.uint8); a = (w - n) // 2; out[:, a:a + n] = cv2.resize(im, (n, h), interpolation=cv2.INTER_AREA); return out


THING = re.compile(r"glow|\bsign\b|symbol|halo|\bring\b|letter|text|writing|logo|object|nowhere|floating|not in the (?:picture|painting)", re.I)
_EXTRA = re.compile(r"\bsecond\b|another (?:head|person|man|woman)|extra (?:head|person|people|figure|man|woman)|duplicat|twice|two heads|twin|\bcopy\b|new (?:person|figure|man|woman)", re.I)
_WORN = re.compile(r"\b(coat|jacket|sweater|jumper|shirt|dress|vest|cloak|cape|hat|cap|scarf|uniform|robe|gown|apron|clothes|clothing)s?\b", re.I)


def seen_of(why, n=0):
    """What a second order says after a refusal for `why`: only what is seen of the thing that failed, never the failure's own name (the machine paints what is named). At most two sentences. n = the people in the picture."""
    w = str(why or ""); many = {1: "The one person is", 2: "Both are", 3: "All three are", 4: "All four are"}.get(n, "Everybody is"); out = []
    extra = _EXTRA.search(w); worn = _WORN.search(w)
    if extra: out.append(f"{many} there once each, with one head.")
    if re.search(r"\b(?:hand|finger|arm)s?\b", w, re.I): out.append("Each hand keeps the shape it has in the first picture.")
    elif not extra and not THING.search(w) and re.search(r"\b(?:face|head|hair|eyes?|mouth)s?\b", w, re.I): out.append("Each face and head keeps its painted shape.")
    came = re.search(r"\bappears?\b|\bnew\b|\badded\b|\bextra\b|\bsudden(?:ly)?\b|out of nowhere", w, re.I) and not re.search(r"vanish|disappear|\bgone\b|missing", w, re.I)
    if worn: out.append("Each one wears to the last picture what is painted on him." if came else f"The {worn[1].lower()} stays on, closed, the same to the last picture.")      # what came in from nowhere is not named: a thing named is drawn
    if THING.search(w) and not extra: out.append("Above and around them is only what is painted there.")
    if re.search(r"vanish|disappear|\bgone\b|missing", w, re.I) and not worn: out.append(f"{many} in the picture to its last moment.")
    if re.search(r"into one|merg|swap|melt\w* into|overlap", w, re.I): out.append("A clear space stays between them.")
    if re.search(r"\bhop|wobbl|bounc|cartoon", w, re.I): out.append("Feet stay on the ground, and weight goes into each step.")
    if re.search(r"\bst(?:ands?|ood|anding) up\b", w, re.I): out.append("Whoever sits stays seated to the last picture.")
    if not out and re.search(r"melt|warp|deform|distort|broken", w, re.I): out.append("Every shape stays as it is painted.")
    return out[:2]


def sent_up(why, deed):
    """`why` a take was refused, without its word of somebody who stands up where the scene's own deed sends somebody up (takepick.UP, as the sorter asks): a king who shall rise is never told to stay seated."""
    from whatifs import takepick as TP
    return re.sub(r"\bst(?:ands?|ood|anding) up\b", "", str(why), flags=re.I) if why and TP.UP.search(str(deed)) else why


def other_words(told, why):
    """The second order of a picture that is no flowing scene: the first sentence of what it was told to do, the others smaller, what is seen of what failed."""
    from whatifs import tellkind as TK
    t = str(told)
    for part in (HEAD, TK.grown("movement") + " " if TK.one() else "", TAIL, PLACE, CLEAR): t = t.replace(part, "") if part else t
    first = re.split(r"(?<=[.!?])\s+", t.strip())[0]
    return words([first, "The others answer smaller.", *seen_of(why)] if BODY.search(first) else [first, *seen_of(why)])


def pace(step, begin, rate):
    """(the frame by which a clip is really moving, from `begin` on; the second its movement settles): a slow start creeps and a settled tail stands, and a cut at either is felt as a stop."""
    import numpy as np
    low = UNDER_WAY * float(np.percentile(step, 75)); run = [float(np.mean(step[k:k + 4])) >= low for k in range(max(1, len(step) - 3))]
    last = max((k for k, moving in enumerate(run) if moving), default=len(run) - 1)
    return next((k for k in range(begin, len(run)) if run[k]), begin), (min(len(step), last + 4) + 1) / rate


CONTACTS = {}      # {a clip's file: the second its blow lands}, only where one jump stands out (contact)
SETTLES = {}      # {a clip's file: the second its movement settles}, as read() last saw it, only where a standing tail follows


STARTS = {}      # {a clip's file: the second its movement starts}, only where nothing at all moved in its first STILL_START_S


LAST = {}      # the clip that was read last, {its file: (its last picture in double size, how much moves from each picture to the next, pictures a second)}, for the one look that follows (order.see takes it out)


def strike(n, pics, step, rate):
    """The second a deed strikes: the judge names one of `pics` pictures, the most movement around that one says where between its neighbours."""
    import numpy as np
    if not step: return None
    gap = len(step) / max(1, pics - 1); mid = (n - 1) * gap; a, b = max(0, int(mid - gap / 2)), min(len(step), int(mid + gap / 2) + 1)
    even = np.convolve(step, np.ones(3) / 3, "same")[a:b]; return round((a + int(np.argmax(even)) + 1) / rate, 3) if len(even) else None


def _head(path, head, scene):
    """Where a clip's showing begins at the earliest: a flowing scene loses no more than the breath, for its deeds are ordered by the second. A still start is cut where the clip is laid (_from)."""
    return min(head, BREATH_S) if scene else head


def read(path, pics=PICS, ours=False):
    """(why it is no clip or '', its seconds, the second its movement begins, its few pictures for the look). ours = a scene of our own movement: its cuts are meant and ownmove.check has judged it."""
    import cv2, numpy as np
    cap = cv2.VideoCapture(path); rate = cap.get(cv2.CAP_PROP_FPS) or FPS; small, whole = [], []; every, k = max(1.0, rate / FPS), 0      # a smooth clip (60 a second) is judged at 24 a second, like any other
    while True:
        ok, f = cap.read()
        if not ok: break
        k += 1; last = f
        if k - 1 < len(small) * every - 1e-6: continue
        small.append(cv2.resize(f, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)); whole.append(_within(f, *THUMB))
    cap.release(); n = len(small); rate /= every
    if ours and n: return "", n / rate, 0.0, [whole[round(k * (n - 1) / max(1, pics - 1))] for k in range(pics)]
    if n < int(LEAST_S * rate) - 4: return "short", 0.0, 0.0, []
    step = [float(np.abs(small[k + 1] - small[k]).mean()) for k in range(n - 1)]; off = [float(np.abs(s - small[0]).mean()) for s in small]
    if max(off) < STILL * 4: return "still", 0.0, 0.0, []
    if max(step) > CUT: return "cut", 0.0, 0.0, []
    LAST.clear(); LAST[path] = (_within(last, *BIG), step, rate)
    begin = next((k for k, o in enumerate(off) if o > 0.12 * max(off)), 0)      # the machine starts from the still painting and takes a breath before anything happens: a shot has no time for it
    begin, end = pace(step, begin, rate)
    SETTLES.pop(path, None); STARTS.pop(path, None); CONTACTS.pop(path, None); k = int(round(STILL_START_S * rate))
    if max(step[:k]) < max(0.05, UNDER_WAY * float(np.percentile(step, 75))): STARTS[path] = round(min(max(0.0, n / rate - LEAST_S), max(0, begin - 1) / rate), 3)
    if n / rate - end >= TAIL_LEAST_S: SETTLES[path] = round(end, 3)
    if (c := contact(step, begin, end, rate)) is not None: CONTACTS[path] = c
    return "", n / rate, round(min(max(0.5, n / rate - LEAST_S), max(0, begin - 1) / rate), 3), [whole[round(k * (n - 1) / (pics - 1))] for k in range(pics)]


def span(x, secs):
    """The seconds of a view's clip: a little more than the view, never more than the machine makes well in one go."""
    from whatifs import flowplan as FP
    return round(max(LEAST_S, min(FP.MOST_S + BREATH_S if FP.flows(x) else MOST_S, secs + BREATH_S)), 3)


DEED_LETTERS = 480      # one clip's line in the question at most: its deed, the words before and after it, what code doubts


def large_most():
    """So many clips of one film, or of its Short, may the judge see in large (cell PAINT_LARGE_LOOKS); 0 = none."""
    try: return max(0, min(LOT, int(float(S("PAINT_LARGE_LOOKS") or 0))))
    except (TypeError, ValueError, KeyError): return 0


def hung_on(painted, lines, want, up=False):
    """The names of the scenes a film hangs on, which the judge sees in large: the first one and its one great one (the early look's strongest, else the strongest hit after the opening); of a Short every one, for it has few."""
    from whatifs import flowplan as FP
    shots = painted.get("shots") or []; rows = [r for r in want if r[0] == "view" and r[3][0] < len(shots) and isinstance(shots[r[3][0]], dict) and shots[r[3][0]].get("flow")]
    if up or not rows: return [r[1] for r in rows][:large_most()]
    of = {r[1]: shots[r[3][0]] for r in rows}; names = dearest(painted, lines, rows); best = (painted.get("early") or {}).get("strongest")
    great = [n for n in names if best is not None and of[n].get("n") == best] + [n for n in names if float(of[n].get("t0") or 0) >= FP.OPEN_S and not of[n]["flow"].get("close")] + names
    first = min(rows, key=lambda r: r[3][:2])[1]
    return [first, *[n for n in great if n != first][:1]][:large_most()]


LOOK_OUT_TOK = 6470      # what the plan counts one look at a lot of clips to write, the thinking with it, until three films have a bill (the five of the first painted film, 30 Dec 2026, wrote 3,713 to 6,182); the doors before a look keep its whole room of 10,000
def looks_inr(lots, flow=False, usual=False):
    """What the looks at a film's clips cost at most: a scene is seen in twice as many pictures, what is refused comes back in one new try, and nobody has to be asked what happens in it. usual = what they come to, for the month's plan alone: the middle of the last real bills once three films have one (realprice.middle)."""
    if own_only(): return 0.0      # no clip is bought, so none is looked at: the page look has judged the painting, code bounds the movement
    from whatifs import models as M, realprice, tellkind as TK, viewer as VW
    spare = 2 * max(0, 4000 + M.THINK_ROOM_BY_EFFORT["low"] - LOOK_OUT_TOK) * float(M._gem_prices(M.VISION_ROLES[0], M.model(M.VISION_ROLES[0]))[1]) / 1e6 * S("USD_INR", float) if usual else 0.0
    small = VW.look_inr(2 * LOT // SHEET_ROWS, len(TK.eyes(EYE)) + len(ASK_SMALL)); n = large_most() if flow else 0
    large = 2 * (VW.look_inr(2 * LOT // SHEET_ROWS + -(-n // 4) + 1, len(TK.eyes(EYE)) + len(ASK_BOTH) + len(ASK_DEED) + DEED_LETTERS * n) - small) if n else 0.0      # two large clips fill the sheet that holds four small ones; a film has its few large ones once, however many questions it takes
    most = 2 * small if flow else VW.look_inr(LOT // SHEET_ROWS, len(TK.eyes(EYE)) + len(ASK)) + VW.look_inr(LOT // DIRECT_PICS, len(TK.at_head(DIRECT, craft="movement")) + len(MOVES) + 240 * LOT)
    return lots * (2 * realprice.middle("alive", most / 2 - spare / 2, most / 2) if usual else most) + large


def look(rows, ep, ask=None, good=None):
    """The one look at every clip of an order, in one question: {key: ok}. rows = [(key, its few pictures, what it is held against)], the last for a flowing scene: {"painting", "last": pictures, "deed", "before", "after", "look": words}. A clip nobody answered for is not shown. good = where it is noted how many pictures of a refused scene are right, and under "why" why each refused one was; under "deed", "hit" and "goes_on" what was said of its deed."""
    import base64, cv2, numpy as np
    from whatifs import tellkind as TK
    if not rows: return {}
    ask = ask or _ask_one
    images = []; rows = [(r[0], r[1], r[2] if len(r) > 2 else {}) for r in rows]; deep = max(1, max(len(pics) for _k, pics, _m in rows) // PICS); large = {k for k, r in enumerate(rows) if deep > 1 and r[2]}
    for some, top in ((sorted(large), BIG[1]), ([k for k in range(len(rows)) if k not in large], 0)):      # a long scene stands in two rows of its own, one the film hangs on under its painting and its end
        high = top + deep * THUMB[1]; each = SHEET_ROWS * THUMB[1] // high
        for a in range(0, len(some), each):
            part = some[a:a + each]; sheet = np.full((len(part) * high, PICS * THUMB[0] + 60, 3), 255, np.uint8)
            for k, n in enumerate(part):
                pics, more = rows[n][1:]
                if top: sheet[k * high:k * high + top, 60:] = np.hstack([cv2.resize(x, BIG) for x in (more.get("painting") if more.get("painting") is not None else pics[0], more.get("last") if more.get("last") is not None else pics[-1])])
                for z in range(len(pics) // PICS): sheet[k * high + top + z * THUMB[1]:k * high + top + (z + 1) * THUMB[1], 60:] = np.hstack([cv2.resize(x, THUMB) for x in pics[z * PICS:(z + 1) * PICS]])
                cv2.putText(sheet, str(n + 1), (6, k * high + 84), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 2, cv2.LINE_AA)
            ok, buf = cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
            if ok: images.append(("image/jpeg", base64.b64encode(buf.tobytes()).decode()))
    deeds = [f"{k + 1}: {more['deed']}" + "".join(f" | {name}: {more[z]}" for z, name in (("before", "words before"), ("after", "words after"), ("look", "look at this")) if more.get(z)) for k, (_key, _pics, more) in enumerate(rows) if more.get("deed")]
    got = ask(TK.eyes(EYE), (ASK if deep < 2 else ASK_FLOW if len(large) == len(rows) else ASK_BOTH if large else ASK_SMALL) + (ASK_DEED + "\n".join(deeds) if deeds else ""), images, ep); said = {}
    for r in (got.get("rows") if isinstance(got, dict) and isinstance(got.get("rows"), list) else []):
        try: n = int(r["row"]); said[n] = r.get("ok") is True; why = str(r.get("why") or "")[:80]
        except (TypeError, ValueError, KeyError): continue
        if good is not None and 0 < n <= len(rows):
            try: good[rows[n - 1][0]] = max(0, min(len(rows[n - 1][1]), int(r.get("good") or 0)))
            except (TypeError, ValueError): pass
            if DEED_BELIEVED and rows[n - 1][2].get("deed") and r.get("deed") in DEEDS:
                good.setdefault("deed", {})[rows[n - 1][0]] = r["deed"]
                if r.get("goes_on") in ("before", "after", "both", "none"): good.setdefault("goes_on", {})[rows[n - 1][0]] = r["goes_on"]
                if r["deed"] != "no" and isinstance(r.get("hit"), int) and 0 < r["hit"] <= len(rows[n - 1][1]): good.setdefault("hit", {})[rows[n - 1][0]] = r["hit"]
        if not said[n]:
            log(f"the moving picture {n} of {len(rows)} is not shown: {scrub(why)}", "INFO", ep, public=f"the moving picture {n} of {len(rows)} is not shown")
            if good is not None and 0 < n <= len(rows): good.setdefault("why", {})[rows[n - 1][0]] = why
    return {key: said.get(k + 1) is True for k, (key, _p, _m) in enumerate(rows)}


def deed_of(j, shot, x):
    """One line: who does what in this scene, as the machine was told it and as a stranger would see it, without a name."""
    from whatifs import flowplan as FP, lookfirst as LF
    seen = j.get("seen")
    if seen: one = seen["people"][seen["acts"]] if seen["people"] and seen["acts"] is not None else None; return plain([(f"the {LF._head(one['looks'])} " if one else "") + seen["deed"]])[:200]
    f = (shot or {}).get("flow") or {}; S_ = FP.steps(shot, float((x.get("trim") or {}).get("skip") or 0), float(x.get("secs") or 0)) if f.get("goes") else []; t = str(S_[0]["does"]) if S_ else ""
    for w in sorted(f.get("who") or [], key=lambda w: -len(str(w.get("name")))): t = re.sub(r"(?<![-\w])" + re.escape(str(w.get("name"))) + r"(?![-\w])", lambda _m, c=FP.plainly(str(w.get("called") or "somebody")): c, t)
    return plain([t])[:200]


def struck(plan):
    """The second of a shot at which its deed strikes in the picture, as its clip is laid now; None = nobody saw one, or it lies outside what is shown."""
    at = 0.0
    for x in plan if isinstance(plan, list) else [plan]:
        if not isinstance(x, dict): continue
        secs = float(x.get("secs") or 0); f = next(iter(_films(x)), {}); c = x.get("cover") or {}
        if f.get("strike"):
            t = float(f.get("t0") or 0) + float(f["strike"]) / float(f.get("speed") or 1) - float(f.get("skip") or 0) - float((x.get("trim") or {}).get("skip") or 0) - float(x.get("lead") or 0) + sum(float(q.get("secs") or 0) for q in c.get("lead") or [])
            return round(at + t, 3) if 0 <= t < (float(c["own"]) + sum(float(q.get("secs") or 0) for q in c.get("lead") or []) if "own" in c else secs - float(x.get("early") or 0)) else None
        at += secs
    return None


# ------------------------------------------------------------------ what a film orders
def _texts(painted):
    """{a painting's file: (its name, what was asked of the painter)}."""
    said = {str(f.get("name")): str(f.get("text") or "") for s in painted.get("sheets") or [] if isinstance(s, dict) for f in s.get("fields") or [] if isinstance(f, dict)}
    return {str(f["pic"]): (n, said.get(str(n), "")) for n, f in (painted.get("fields") or {}).items() if isinstance(f, dict) and f.get("pic")}


def _ask_one(system, prompt, images, episode):
    """One question with pictures, on the cheap road of the looks, booked under its own name."""
    from whatifs import models as M
    with M.cost_as("alive"): return M.ask_vision(system, prompt, images, episode=episode, roles=M.VISION_ROLES[:2], think=M.THINK_ROOM_BY_EFFORT["low"])


def pages(paths, size, each):
    """The pictures on numbered sheets, three side by side, `each` to a sheet."""
    import base64, cv2, numpy as np
    W, H = size; images = []
    for a in range(0, len(paths), each):
        part = paths[a:a + each]; sheet = np.full((-(-len(part) // 3) * H, 3 * W, 3), 255, np.uint8)
        for k, path in enumerate(part):
            im = cv2.imread(path); y, x = k // 3 * H, k % 3 * W
            if im is not None: sheet[y:y + H, x:x + W] = _within(im, W, H)
            for c, b in ((0, 7), (255, 2)): cv2.putText(sheet, str(a + k + 1), (x + 8, y + 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (c, c, c), b, cv2.LINE_AA)
        ok, buf = cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        if ok: images.append(("image/jpeg", base64.b64encode(buf.tobytes()).decode()))
    return images


def moves(rows, ep, ask=None):
    """What each picture does in its two seconds, asked once for all of them: {key: a sentence}. rows = [(key, its picture's file, the words spoken over it)]. No answer = the painter's own words serve."""
    from whatifs import tellkind as TK
    images = pages([path for _key, path, _say in rows], DIRECT_THUMB, DIRECT_PICS)
    got = (ask or _ask_one)(TK.at_head(DIRECT, craft="movement"), MOVES + "\n".join(f"{k + 1}: {' '.join(str(say).split())[:240]}" for k, (_a, _b, say) in enumerate(rows)), images, ep); out = {}
    for r in (got.get("rows") if isinstance(got, dict) and isinstance(got.get("rows"), list) else []):
        try: n, t = int(r["row"]), " ".join(str(r["moves"]).split())
        except (TypeError, ValueError, KeyError): continue
        if 1 <= n <= len(rows) and len(t) > 20: out[rows[n - 1][0]] = t
    return out


def plain(texts):
    """What moves, in plain letters. A ship's bow is a prow: said "bow", the machine tied one round the ship (30 Dec 2026)."""
    import unicodedata
    t = " ".join(" ".join(re.sub(r"\b(Camera|View|Seen)\b[^.]*\.", " ", str(x)).split()) for x in texts if x)
    t = unicodedata.normalize("NFKD", t.replace("\u2014", ", ").replace("\u2013", "-").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')).encode("ascii", "ignore").decode()
    if re.search(r"\b(ship|liner|boat|hull|steamer|vessel|deck)\b", t, re.I) and not re.search(r"\b(violin|fiddl|cello|string|arrow|archer|quiver|tie|ribbon)", t, re.I): t = re.sub(r"\bbows?\b", "prow", t, flags=re.I)
    if len(t) > 1500: t = t[:1500].rsplit(" ", 1)[0]
    return t.strip()


def words(texts):
    """The order for the machine: who and what is in the picture, and that it moves on. A place without people is never asked for bodies, a dry one never for water or smoke."""
    from whatifs import tellkind as TK
    t = plain(texts)
    return HEAD + (TK.grown("movement") + " " if TK.one() else "") + (t or "Everybody and everything in the picture goes on from this very moment.") + ("" if WET.search(t) else CLEAR) + (TAIL if BODY.search(t) or not t else PLACE)


def great_words(t):
    """The order for the maker of the great moments: short, one event; what it may carry is 900 letters."""
    from whatifs import tellkind as TK
    how = TK.grown("movement"); how += " " if how else ""
    t = plain([t]); most = 880 - len(GREAT_HEAD) - len(GREAT_TAIL) - len(how)
    return how + GREAT_HEAD + (t if len(t) <= most else t[:most].rsplit(" ", 1)[0]) + GREAT_TAIL


def dearest(painted, lines, want, up=False, most=0):
    """The names of a flowing film's scenes in the order in which they are bought: first what opens the film (flowplan.OPEN_S), as it runs, then every scene in which two people are close (the month's machine swaps
    their heads), then its dearest hits; of a Short the scene it opens with."""
    from whatifs import flowplan as FP
    rows = [(r[1], (painted.get("shots") or [])[r[3][0]]) for r in want if r[0] == "view" and r[3][0] < len(painted.get("shots") or [])]; rows = [(n, s) for n, s in rows if isinstance(s, dict) and s.get("flow")]
    if up: return [n for n, _s in rows[:1]]
    def worth(s):
        L = [lines[n - 1] for n in s.get("lines") or [] if 0 < n <= len(lines) and isinstance(lines[n - 1], dict)]
        return sum(w * any(l.get(k) for l in L) for k, w in (("climax", 4), ("strike", 3), ("big", 1), ("moment", 1), ("send", 1))) + 2 * (s["flow"].get("power") == "great") + .1 * len(s.get("hits") or [])
    top = lambda s: any(l.get("climax") for n in s.get("lines") or [] if 0 < n <= len(lines) for l in [lines[n - 1]] if isinstance(l, dict))
    at = lambda s: float(s.get("t0") or 0); rank = lambda s: (0, 0, at(s)) if at(s) < FP.OPEN_S else (1, 0, at(s)) if s["flow"].get("close") else (2, -worth(s), -len(s["flow"].get("who") or ()), at(s))
    got = sorted(rows, key=lambda x: rank(x[1])); names = [n for n, _s in got]
    strong = next((n for n, s in got if s.get("n") is not None and s["n"] == (painted.get("early") or {}).get("strongest")), None)      # JOB K17 A: the early look's strongest scene is among the bought ones
    if strong is None:      # ORDER 9: one bought clip always belongs to the climax, also where nobody named the strongest scene
        best = max((s for s in painted.get("shots") or [] if isinstance(s, dict) and s.get("flow") and worth(s) >= 1), key=lambda s: (top(s), worth(s), at(s)), default=None); strong = next((n for n, s in got if s is best), None)
    place = min(most - 1, sum(at(s) < FP.OPEN_S for _n, s in got))      # right behind the opening: where the money ends sooner it is not the climax that goes without
    if strong is not None and most > 0 and names.index(strong) > place: names.remove(strong); names.insert(place, strong)
    return names


def _sale(j): return hashlib.sha256(str(j.get("buy") or great_words(j["said"])).encode()).hexdigest()[:12]      # the words a scene is sold under


def buyable(jobs, sales, most=None):
    """K53: the scenes that may be handed to the seller (sales = {scene key: the words it was bought under}): one never bought; one bought once, a second time under other words only and inside great_most()
    (most: the number of a maker of MOVERS, whom the film's stop holds) of all that was bought; never a third time. Whether its clip was taken changes nothing."""
    n, out = sum(map(len, sales.values())), []; most = great_most() if most is None else most
    for j in jobs:
        was = sales.get(j["key"]) or []
        if was and (len(was) > 1 or _sale(j) in was or n >= most): continue
        out.append(j); n += 1
    return out


def great(p, jobs, wd, fits=None, kept=None, sales=None, note=None, most=None, bear=0, go=None):
    """The film's greatest moments bought, dearest first and GREAT_ATONCE side by side (a clip takes about a minute): {key: its clip}. Whatever is refused, lost or has no room is simply not here; a lost
    answer that may be billed ends it for this film. The room is asked anew before each lot, for all of the lot together; kept = told after each clip what is bought so far. sales = the film's record of
    what was handed to the seller (buyable), written by note() before the seller is asked, so that a killed job forgets nothing; a call that booked nothing is taken off again. For a maker of MOVERS (movers.make): most = buyable's number, bear = so many lost answers do not end it yet, go = is there still time for a lot."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from whatifs import sellers as SL
    out = {}; price = lambda lot: sum(great_inr(x["kind"]) for x in lot if x.get("kind"))
    sales = {} if sales is None else sales; jobs = buyable(jobs, sales, most); note = note or (lambda: None); gone_ = 0
    def one(j):
        path = os.path.join(wd, "fields", j.get("file") or f"great_{j['key']}.mp4")
        try: SL.buy(j.get("kind") or GREAT_KIND, j.get("buy") or great_words(j["said"]), p["id"], path, start=j["first"]); return (path if os.path.isfile(path) else None), False
        except Exception as e:
            log(f"a great moment of {p['id']} was not made ({type(e).__name__}: {scrub(e)[:120]})", "WARN", p["id"]); return None, SL.booked_inr() is not None
    for a in range(0, len(jobs), GREAT_ATONCE):
        if go and not go(): log(f"no time is left in this visit to buy more moving scenes of {p['id']}: the rest is asked for at the next one", "INFO", p["id"]); break
        lot = []
        for j in jobs[a:a + GREAT_ATONCE]:
            if not (great_room(p, 0, j["kind"], fits, price(lot)) if j.get("kind") else great_room(p, len(lot))): break
            lot.append(j)
        if not lot: break
        for j in lot: sales.setdefault(j["key"], []).append(_sale(j))
        note(); lost = False; unsold = []
        with ThreadPoolExecutor(len(lot)) as pool:
            asked = {pool.submit(one, j): j["key"] for j in lot}
            for done in as_completed(asked):      # each is kept as it comes home: a job killed while its neighbour is made never pays it again
                path, gone = done.result(); gone_ += bool(gone); lost = gone_ > bear
                if gone and not path: p.setdefault("great_lost", []).append(asked[done])
                elif not path: unsold.append(asked[done])
                if not path: continue
                out[asked[done]] = path
                if kept: kept(dict(out))
        for key in unsold:      # nothing was booked: nothing was bought
            sales[key].pop()
            if not sales[key]: sales.pop(key)
        if unsold: note()
        if len(lot) < GREAT_ATONCE or lost or (bear and len(unsold) == len(lot)): break      # a maker of MOVERS that takes nothing of a whole lot is not asked on
    return out


def whole(x):
    """Can this view of the phone version be made one picture? There a place alone is staged anew too: its wide painting's clip would show another part of it."""
    return stands(x) or (not beings(x) and next(grounds(x), None) is not None and not x.get("letters") and not any("change" in q or "split" in q for q in x.get("layers") or [] if isinstance(q, dict)))


def wanted_up(ups):
    """The phone version's views as they run, each one picture of its own."""
    out = {}
    for i, j, x in views(ups):
        secs = float(x.get("secs") or 0)
        if secs >= VIEW_LEAST_S and whole(x): out[name_of(x)] = max(out.get(name_of(x), (0,))[0], span(x, secs)), (i, j, x)
    return [("view", n, s, at) for n, (s, at) in out.items()]


def wanted(painted):
    """Every view of the film that can move, dearest first: [("view", its name, seconds, (shot, view, plan))] for one with beings in it, [("pic", its file, seconds)] for the painting of a view without
    (one clip serves all views it stands alone in). The great deeds, then the first minute, then the last minute, then the middle: when the room ends, who stayed to the end still sees it move."""
    fields = painted.get("fields") or {}; great = {str(f.get("pic")) for f in fields.values() if isinstance(f, dict) and f.get("moment")}
    from whatifs import flowplan as FP
    behind, seen, first, open_, late, t = {}, set(), [], [], [], 0.0
    V = list(views(painted.get("plans")))
    if sum(any(z in great for q in [g for g, _ in grounds(x)] + beings(x) for z in faces(q)) for _i, _j, x in V) > len(V) / 2: great = set()      # a flowing film calls every painting a moment: then none goes before another, and the end is not what is left out
    for i, j, x in V:
        if stands(x) or FP.flows(x): continue
        for q, at in grounds(x): behind[q["pic"]] = max(behind.get(q["pic"], 0), float(x.get("secs") or 0) - at)
    for i, j, x in V:
        secs = float(x.get("secs") or 0); start, t = t, t + secs
        if secs < VIEW_LEAST_S: continue
        rows = [("view", name_of(x), span(x, secs), (i, j, x))] if stands(x) or FP.flows(x) else [("pic", q["pic"], span({}, behind[q["pic"]])) for q, _ in grounds(x)]
        big = any(z in great for q in [g for g, _ in grounds(x)] + beings(x) for z in faces(q))
        if big or start < OPEN_S: (first if big else open_).extend(rows)
        else: late.append((t, rows))
    ending = [r for end, rows in late if end > t - OPEN_S for r in rows]; middle = [r for end, rows in late if end <= t - OPEN_S for r in rows]
    if any(FP.flows(x) for _i, _j, x in V): middle = middle[::2] + middle[1::2]      # every second one first: what the room leaves out stands alone between two that move, and those can tell it (cover)
    return [r for r in first + open_ + ending + middle if not (r[:2] in seen or seen.add(r[:2]))]


def _lots(painted, had=None):
    """Questions of each kind for this film; had = what an earlier day brought home and was looked at then: it is not looked at, and not paid, again."""
    home = {n for g in ("pics", "views") for n in (had or {}).get(g) or {}}; return _questions(min(FILM_MOST, sum(1 for r in wanted(painted) if r[1] not in home)), isinstance(painted.get("flow"), dict) and not (had or {}).get("lot"))


def _questions(n, first=False):
    """So many looks at `n` clips; first = the film's first lot is judged in one of its own."""
    return 1 - (-(n - FIRST_LOT) // LOT) if first and n > FIRST_LOT else max(1, -(-n // LOT))


def picture(x, folder, to):
    """A view as one picture: its painting and its beings with their own light and shadow, nothing flying through it and the camera at rest."""
    import cv2
    from whatifs import paintfilm as PF, paintlive as PL
    q = PF._unkey(bare(x)); back = drawn_ground(q); q["layers"] = back + [L for L in q["layers"] if "piece" not in L]
    for k in ("cam", "sweep", "sparks", "rain", "sweep_under", "soft", "held", "bridge", "bridge_out", "letters", "span"): q.pop(k, None)
    q.update(shut=[[0, 0]], fps=30, secs=max(0.2, float(q.get("secs") or 1)))
    on_way = any(k in L for L in q["layers"] for k in ("path", "to", "poses", "spin", "force"))      # caught on its way, a third into the view: at its first picture it may not be there yet
    trim = q.pop("trim", None) or {}; at = float(trim.get("skip") or 0) + (q["secs"] * 0.35 if on_way else 0)
    turn = [float(z.get("t") or 0) for L in q["layers"] for z in (L.get("poses") or [])[1:2] if isinstance(z, dict)]
    if turn and min(turn) > 0: at = min(at, max(float(trim.get("skip") or 0), 0.6 * min(turn)))      # a deed shown in poses begins in its first one: the clip does the rest
    at *= 30; q["secs"] = max(q["secs"], float(trim.get("whole") or 0)); up = (q.get("h") or 0) > (q.get("w") or 1); size = (1080, 1920) if up else (1920, 1080)
    im = PL.draw(q, PL.stage(q, folder), int(at)); cv2.imwrite(to, cv2.resize(im, size, interpolation=cv2.INTER_AREA) if im.shape[1::-1] != size else im)
    return to


def _room(jobs, room):
    from whatifs import cloud_motion as CM
    return CM.takes_s([{**x, "n": CM.grid(x["secs"])} for x in jobs], False) * CM.RATE * 1.15 <= room


def _in_time(ask, end):
    """The question `ask`, for which nobody waits longer than until `end` (time.monotonic): a judge who hangs may take ten minutes a road (models), and a machine that is paid by the second goes on meanwhile."""
    import queue, threading
    def asked(*a):
        q = queue.Queue()
        def run():
            try: q.put((ask(*a), None))
            except BaseException as e: q.put((None, e))
        threading.Thread(target=run, daemon=True).start()
        try: got, e = q.get(timeout=max(0.0, end - time.monotonic()))
        except queue.Empty: raise TimeoutError(f"no answer in {LOOK_MOST_S} seconds") from None
        if e: raise e
        return got
    return asked


def _watched(take):
    """Can the first scenes of an order be looked at while this machine makes the others (freemotion.takes: watch)?"""
    import inspect
    try: P = inspect.signature(take).parameters
    except (TypeError, ValueError): return False
    return "watch" in P or any(x.kind is x.VAR_KEYWORD for x in P.values())


def _purse(room, fits):
    """The dollars of `room` this film may really use: past the month's free credit they are rupees, and those must fit under the film's own stop (fits = a question with an amount)."""
    from whatifs import freemotion as FM
    if not S("FREE_MOTION_PAID_ON", bool): return room
    free = max(0.0, FM.free_usd() - FM.used_usd())
    while room > free and not fits((room - free) * S("USD_INR", float)): room = max(free, room - 0.1)
    return room


def _need_usd(want):
    """What the machine takes for these scenes, each once."""
    from whatifs import cloud_motion as CM
    return CM.takes_s([{"w": CLIP_W, "h": CLIP_H, "n": CM.grid(r[2]), "sharp": True} for r in want], False) * CM.RATE * 1.15 if want else 0.0


def _machine_inr(p, want, room, fits):
    """Past the month's free dollars the machine is the film's money: what its scenes will cost, and its Short's where the stop holds both (fits = a clip buyer's question; None: the film's own).
    p = None: a Short asks for its own views, out of what its film's stop has left."""
    from whatifs import comicfilm as CF
    if not by_machine() or not S("FREE_MOTION_PAID_ON", bool) or not want: return 0.0
    need = min(room, _need_usd(want))
    free, inr = month_usd_left()[0], S("USD_INR", float)
    if p is None: return max(0.0, need - free) * inr
    film, both = max(0.0, need - free) * inr, max(0.0, need + _n("SHORT_USD") - free) * inr
    if not both: return 0.0      # the free dollars carry the film and its Short
    last = _last_looks_inr(p.get("seconds"))
    return last + (both if (fits(both + last) if fits else CF._fits(p, both + last, "pictures")) else film)


def _bring(p, wd, had):
    """What earlier runs paid for comes down before anything is asked or bought over it. Gone for good (Drive says it is not there) = asked for anew; any other failure = the film waits for the next run:
    nothing paid is bought again and the clips' archive is not written over."""
    from whatifs import lookfirst as LF
    names = [c[k] for g in ("pics", "views") for c in (had.get(g) or {}).values() for k in ("pic", "still") if c.get(k)] + list((had.get("bought") or {}).values()) + [LF.FILE]      # the look at its paintings was paid too
    if all(os.path.isfile(os.path.join(wd, z)) for z in names): return
    from whatifs import comicfilm as CF, publish as PUB, setfilm as SF
    try: SF._back(p, wd, "alive")
    except PUB.DriveGone as e: log(f"the clips {p['id']} had are gone from the Drive ({scrub(e)[:100]}): they are asked for again", "WARN", p["id"])
    except Exception as e: raise CF.Waits(f"the clips it has did not come down ({type(e).__name__}): nothing is bought again, the next run fetches them")


def order(p, script, wd, take=None, ask=None, room=None, up=False, had=None, film=None, instead=(), paid=False):
    """Asks once for everything this film can carry and brings home what may be shown: {"pics": {painting: clip}, "views": {view: clip}, "asked": how many, "why": why not all}. A clip = {"pic", "secs", "head"}.
    film = (the long film's id, how many great scenes it has left, a question with an amount) where a Short asks: what is bought for it is booked on its film.
    paid = the second half of an order whose machine had only the month's free credit (paid_last): what the next makers refused, lack or failed at goes to the machine, its paid part with it."""
    from whatifs import tellkind as TKD
    import subprocess
    from whatifs import cloud_motion as CM, flowplan as FP, freemotion as FM, lookfirst as LF, onestart as ONE, packaging as PKG, samplekinds as SK
    painted = {**script["painted"], "plans": bared(script["painted"].get("plans"))}; texts = _texts(painted); out = {"pics": {}, "views": {}, "asked": 0, "why": "", **({"lands": True} if not had or had.get("lands") else {})}; want = wanted_up(painted["plans"]) if up else wanted(painted)
    if instead: want = list({name_of(x): ("view", name_of(x), span(x, float(x.get("secs") or 0)), (i, j, x)) for i, j, x in views(painted["plans"]) if name_of(x) in instead}.values())      # K46: each standing view, to be made of its simpler picture
    for g in ("pics", "views"): out[g].update((had or {}).get(g) or {})      # what an earlier ask brought home stays, only the rest is asked for
    if (had or {}).get("great_more"): out["great_more"] = had["great_more"]
    owner = {"id": film[0]} if film else p      # K53: what was handed to the seller: the film's on its paper, a Short's with its clips
    sales = {k: list(v) for k, v in {**((had or {}).get("sold") or {}), **((None if film or up else p.get("great_sold")) or {})}.items()}
    early = {k: list(v) for k, v in {**((had or {}).get("sold_first") or {}), **((None if film or up else p.get("great_first")) or {})}.items()}; named_ = {}      # GREAT_MOVERS: what was handed to the named maker, beside Google's own record, and {a great scene: the kind it is asked in}
    from whatifs import setfilm as SF
    named = lambda: [c[k] for g in ("pics", "views") for c in out[g].values() for k in ("pic", "still") if c.get(k)]
    if had: _bring(p, wd, had)      # the archive is written anew below: what it holds, the bought clips too, comes down first
    own = {k: os.path.join(wd, z) for k, z in ((had or {}).get("bought") or {}).items() if os.path.isfile(os.path.join(wd, z))}      # bought by a job that was killed before it had looked at them
    if not instead: want = [r for r in want if r[1] not in out["pics" if r[0] == "pic" else "views"]]
    must = set(standing(painted, had or {}, script.get("lines") or [])); off = {} if p.get("wrong_moved") else (had or {}).get("wrong") or {}; lacks = {r[1] for r in want}
    if had: want.sort(key=lambda r: (r[1] in off, r[1] not in must))      # asked for again FIRST: what may not stand; LAST: a painting that was found to show other people
    if had and not up and not instead and p.get("alive_small"):      # every scene had its two tries: only what the film still needs
        from whatifs import wayout as WO
        needs = set(WO.small(painted, had, script.get("lines") or [])) if WO.of(painted) else lacks; want = [r for r in want if r[1] in needs]
    n, short = 0, False      # the films still to come, this one with them; does the month's machine carry them all
    if by_machine():
        from whatifs import governor as G
        from whatifs.core import now_utc
        try:
            n = max(1, G.long_kept(now_utc())) if G.long_first() else 1; short = month_usd_left()[1] < n * _n("FILM_USD")
            if G.long_first() and not up:
                if p.get("machine_share_inr") is not None and p.get("machine_first_inr") is None and FM.spent_usd(p["id"]) > 0:      # what the first asking was booked at: a second one is its own money
                    from whatifs import comicfilm as CF_
                    p["machine_first_inr"] = round(CF_.machine_inr(p["id"]), 2)
                p["machine_share_inr"] = round(share_inr(n), 2)      # its stop counts this much of the paid machine, whatever its place in the month (comicfilm._shared)
        except Exception as e: log(f"the machine's month was not shared ({type(e).__name__})", "WARN", p["id"])
    FM.settle_dead()
    try: spent = FM.spent_usd(p["id"])      # K30 G6: the room below is what the film may still use; FM.takes counts a film's whole, so it gets both
    except Exception as e: log(f"what {p['id']} has used of the machine was not read ({type(e).__name__})", "WARN", p["id"]); spent = 0.0
    given, credit = room, None
    if room is None:
        from whatifs import comicfilm as CF
        last = _last_looks_inr(p.get("seconds"))
        cap = p.get("machine_share_inr")
        room = _purse(max(0.0, min(film_usd() - spent, share_usd(n), credit := FM.credit_left())), lambda inr: CF._fits(p, (inr if cap is None else min(inr, cap)) + last + ONE.short_left_inr(p), "pictures"))      # past the free credit a clip is this film's rupees, its even share at most: never those of its own check, which asks its most, and of its Short
    from whatifs import movers as MV
    film_ = any(FP.flows(x) for _i, _j, x in views(painted["plans"])) and not up and not film and not instead      # a long film's own asking
    short_ = bool(up and film and film[2]) and not instead and any(FP.flows(x) for _i, _j, x in views(painted["plans"]))      # a flowing Short, paid by its film: what the machine's dollars do not reach is the next maker's too, not Google's at many times the price
    alone = MV.list_() == [MV.MODAL]; own_on = film_ and not alone and MV.own_stands(); idle = (film_ or short_) and _off(p, take)      # the machine is not asked at all
    jobs, keep, line = [], {}, {}; rich = 0      # so many great moments the film's own purse carries: they need no free credit
    flowing = any(FP.flows(x) for _i, _j, x in views(painted["plans"])); first_lot = flowing and not up and not instead and not (had or {}).get("lot")
    if flowing and not up and not had: p["machine_need_usd"] = round(_need_usd(want), 2)      # one start carries the whole film, its first lot with it
    if flowing and not up and not instead and not short and by_machine() and room < (need := _need_usd(want)):      # its part of the month carries fewer scenes than it has: what lacks is bought, where that makes it move
        short = great_room(p, 0, sold(5.0), None, bought_inr(max(0.0, _n("MOVING_LEAST") * need - room)))
    if (had or {}).get("lot"): out["lot"] = True
    if instead and (had or {}).get("wrong") and not p.get("wrong_moved"): out["wrong"] = dict(had["wrong"])      # the note of this ask is the film's last one: without them the next visit takes them for new
    before = int((had or {}).get("great") or 0); out.update({"great": before} if before else {}); payer, fits = ({"id": film[0]}, film[2]) if film else (p, None)
    if flowing and not up:
        from whatifs import comicfilm as CF, eyemend as EYE
        fits = lambda inr: CF._fits(p, inr + ONE.short_left_inr(p) + EYE.aside_inr(p), "pictures")      # its Short's own paintings are paid for first: a bought scene never takes their room
    pays = lambda inr: fits(inr + looks_inr(1, True) + (0.0 if up else _last_looks_inr(p.get("seconds"))))      # a scene another maker is paid for: with the look at it, and the film's last look
    next_ = [m for m in MV.able(p) if pays(MV.inr(m)) and (not up or MV.shape(m, True))] if (film_ or short_) and not alone else []      # the bought makers that can be asked for this film now, in the cell's order; for a Short only who makes upright scenes
    theirs = lambda secs: not short_ or any(MV.long_enough(m, secs, True) for m in next_)      # a Short's scene too long for all of them is bought at Google as before: a Short with a hole is not made
    if film_ and not alone:
        p.pop("makers_done", None)
        if not next_ and (can := MV.able(p)): p["makers_done"] = can      # its stop carries not one scene more of them: nobody waits for them
    full, spared, seam = room, False, False
    if not paid and not idle and room > 0 and paid_last(next_) and not ONE.LIE.get(str(p["id"])):      # THE FREE CREDIT, THEN THE NEXT MAKER, THEN THE PAID PART. A whole film or Short is one maker's, so that nobody sees the look jump: the machine's while the free credit carries all of it, else the next maker's
        free_ = min(x for x in (month_usd_left()[0], credit, given, film_usd() - spent if given is None else None) if x is not None); need = _need_usd(want); whole = pays(len(want) * MV.inr(next_[0])); begun = [c.get("by") for c in ((had or {}).get("views") or {}).values()]
        carried = free_ >= need and 2 * sum(b in next_ for b in begun) <= len(begun) and (not up or month_usd_left()[0] < _n("FILM_USD") or ONE.gathers(p["id"]))      # what one maker has begun he ends; a Short takes only free dollars that carry no whole film, or goes with its film's own start
        if carried: room, spared = free_, True
        elif whole: room, spared = 0.0, True
        elif not up: room, spared, seam = max(0.0, min(room, free_)), True, True      # its stop does not carry a whole film of his: the free dollars make its beginning, and the change lies where the place changes
    if next_ and not idle: idle = not _room([{"secs": FP.BEST_S, "w": CLIP_W, "h": CLIP_H, "tries": 1, "looked": True, "sharp": True}], room)      # not one scene has room in the machine's money
    most = (min(1, film[1]) if film and flowing else 0) if up else great_most() - before - (1 if flowing and great_most() > 1 else 0)      # one of a flowing film's great scenes is kept for its Short
    if instead: most, short = 0, False      # nothing is bought for the one more ask (K46)
    owed = 0.0 if idle else _machine_inr(None if up else p, want, room, fits)      # the rupees the machine will take out of this film's stop: no clip is bought with them
    while not instead and not flowing and not (p.get("second_telling") or p.get("retold")) and rich < most and great_room(p, rich, held=owed + rich * great_inr() if owed else None): rich += 1
    dear, held = {}, owed + (0.0 if flowing or not rich else rich * great_inr())      # {a scene's name: the kind it is bought in}
    more = extra_great(n) if flowing and not up and not film and not short and n and not instead else 0
    if p.get("second_telling") or p.get("retold"): most = more = 0      # the bought great scenes give way second (comicfilm.second_telling); a scene the month's machine cannot make is still bought: movement never gives way
    if next_ and (idle and not short_ or short_ and str(S("SHORT_FIRST_BY")).strip().lower() == "movers"): most = more = 0      # the next maker makes the film's openings too; a Short's one bought first scene only by the cell's word
    if paid: most = more = 0      # the openings had their turn in the first half
    base = max(0, most); most += more; surplus = set()
    key_of = lambda r: ("p" if r[0] == "pic" else "v") + hashlib.sha256(str(r[1]).encode()).hexdigest()[:10]
    closed = {k for k, v in sales.items() if len(v) > 1 or sum(map(len, sales.values())) >= great_most()}      # K53: bought as often as it may be
    unbought = [r for r in want if key_of(r) not in own and key_of(r) not in closed]      # a clip that is paid takes no slot and no money from another scene
    for name in dearest(painted, script.get("lines") or [], unbought, up, most) if flowing and most > 0 else ():
        if len(dear) >= most: break
        secs_ = next(float(r[3][2].get("secs") or 0) for r in want if r[1] == name); first_ = MV.great_kind(secs_, up)
        if kind := next((k for k in (first_, sold(secs_, up)) if k and great_room(payer, 0, k, fits, held)), None):
            if len(dear) >= base: surplus.add(name)
            dear[name] = sold(secs_, up); held += great_inr(kind)
            if kind == first_: named_[name] = kind
    said = [str(x.get("say") or x.get("text") or "") if isinstance(x, dict) else "" for x in script.get("lines") or []]
    for i, _j, x in views(painted.get("plans")):      # the words spoken over a picture: of the first shot it stands in
        shot = (painted.get("shots") or [])[i] if i < len(painted.get("shots") or []) else {}; say = " ".join(said[int(n) - 1] for n in (shot or {}).get("lines") or [] if str(n).isdigit() and 0 < int(n) <= len(said))
        for q, _ in grounds(x): line.setdefault(q["pic"], say)
        line.setdefault(name_of(x), say)
    for row in want:
        if len(jobs) >= FILM_MOST: break
        under = row[1] if row[0] == "pic" else next((g["pic"] for g, _ in grounds(row[3][2])), "")
        if under and not painting(os.path.join(wd, under)): continue
        key = ("o" if instead else "p" if row[0] == "pic" else "v") + hashlib.sha256(str(row[1]).encode()).hexdigest()[:10]
        j = {"key": key, "secs": row[2], "w": CLIP_H if up else CLIP_W, "h": CLIP_W if up else CLIP_H, "tries": 1, "looked": True, "sharp": True}
        if key in own or (row[1] in dear if flowing else key not in closed and sum(x["key"] not in own and bool(x.get("great")) for x in jobs) < rich): j["great"] = True
        elif idle or not _room([x for x in jobs if not (x.get("great") or x.get("beyond"))] + [j], room):
            if next_ and theirs(row[2]) or (own_on and (idle or not short)): j["beyond"] = True      # the machine is not asked for it: it is the next maker's
            elif not short and next_: continue      # too long for the next maker, and the month's machine is not short: the other scenes of this Short are still his
            elif not short or idle and (not next_ or theirs(row[2])): break      # a machine that is passed over buys no Google scene in its place: the next maker's door opens again. Not for a Short's scene too long for all of them: no later visit brings that one
            else: j["great"] = j["spill"] = True      # the month's machine does not reach this scene: it is bought instead, never left a still
        if row[0] == "pic": j.update(first=os.path.join(wd, row[1]), words=words([texts.get(row[1], ("", ""))[1]]))
        else:
            x = simpler(row[3][2]) if instead else row[3][2]; still = f"fields/alive_{key}.png"
            j.update(first=os.path.join(wd, still), words=words([texts.get(z, ("", ""))[1] for q in reversed(beings(x)) for z in faces(q)] + [texts.get(under, ("", ""))[1].split(". ")[0] + "."] * bool(under)))
            try:
                picture(x, wd, j["first"])
                if instead: _nearer(j["first"], x)
            except Exception as e: log(f"a view of {p['id']} could not be made one picture ({type(e).__name__})", "WARN", p["id"]); continue
        if not os.path.isfile(j["first"]): continue
        if row[0] == "view" and FP.flows(row[3][2]):      # a flowing scene: its director has said what happens in it, second by second
            i, _j, x = row[3]; trim = x.get("trim") or {}; shot = (painted.get("shots") or [])[i] if i < len(painted.get("shots") or []) else None
            if isinstance(shot, dict) and shot.get("flow"): j["words"], j["flow"] = FP.words(shot, float(trim.get("skip") or 0), float(x.get("secs") or 0), kind=TKD.of(script.get("paper"))), True
            if j.get("flow"): secs_ = float(x.get("secs") or 0); j["kind"] = sold(secs_, up); j["buy"] = FP.words(shot, float(trim.get("skip") or 0), secs_, 5.0 if j["kind"].endswith("_5s") else 8.0, TKD.of(script.get("paper"))); j["for"] = secs_
        if row[1] in surplus: j["surplus"] = True
        if j.get("spill"):
            kind = j.get("kind") or GREAT_KIND
            if (flowing and not j.get("buy")) or not great_room(payer, 0, kind, fits, held): break
            held += great_inr(kind)
        if j.get("beyond") and not next_ and not MV.takes(MV.OWN, j): continue
        jobs.append(j); keep[key] = row
    if seam and not had and (k := next((k for k, j in enumerate(jobs) if j.get("beyond")), 0)):      # one change in the whole film, never to and fro, and never between two halves of one talk
        place = lambda j: ((((painted.get("shots") or [])[keep[j["key"]][3][0]] or {}).get("flow") or {}).get("place") if keep[j["key"]][0] == "view" else None)
        k = next((m for m in range(k, 0, -1) if place(jobs[m]) != place(jobs[m - 1])), k)
        for j in jobs[k:]:
            if not j.get("great") and any(MV.takes(m, j) for m in next_): j["beyond"] = True
    had_files = sum(os.path.isfile(os.path.join(wd, z)) for z in [*named(), LF.FILE])      # counted before the paid look, so that its answers are kept though the machine brings nothing
    if LF.on():      # who is really in each flowing scene's painting: its order is written from that, and a painting that is not its scene's is neither moved nor bought
        tested = {keep[j["key"]][1] for j in jobs}; jobs, bad = LF.first(p, jobs, keep, own, painted, wd, fits, owed + looks_inr(_questions(len(jobs), first_lot), True), ask, TKD.of(script.get("paper")), up, bool(instead), (had or {}).get("wrong") or ())
        old = {} if instead or up or p.get("wrong_moved") else {n: w for n, w in ((had or {}).get("wrong") or {}).items() if n not in tested and n in lacks}      # noted earlier and not looked at today: the note stays
        if bad: out["why"] = LF.told_wrong({**old, **bad})
        if old or bad: out["wrong"] = {**old, **bad}
    if up and by_machine() and len(jobs) < _n("MOVING_LEAST") * len(want): return {**out, "why": "not enough of the Short could move: nothing is bought for it"}
    does = {}; mute = [j for j in jobs if not j.get("flow") and j["key"] not in own]
    for a in range(0, len(mute), LOT):
        try: does.update(moves([(j["key"], j["first"], line.get(keep[j["key"]][1], "")) for j in mute[a:a + LOT]], p["id"], ask))
        except Exception as e: log(f"nobody said how {len(mute[a:a + LOT])} pictures of {p['id']} move ({type(e).__name__}): the painter's own words serve", "INFO", p["id"])
    for j in jobs:      # the first words nobody can call harm: what it does, what was painted, or only that it goes on
        j["words"] = next((t for t in ([words([does[j["key"]]])] if j["key"] in does else []) + [j["words"]] if not PKG.ad_risk(t)), words([])); j["said"] = j["words"][len(HEAD):-len(TAIL)]
    if not jobs: return {**out, "why": out["why"] or ("no room in this month's machine money" if want else "")}
    was = dict((had or {}).get("refused") or {}); whys = {}      # {a refused clip: why}: a later run asks it the other way from the start
    ways = dict(w) if (w := (had or {}).get("ways") or {}).get("by") == LF.sign() else {"by": LF.sign()}      # {a scene: so many ways of telling it the look has refused}; written otherwise since then, all are open again
    way = lambda j: int(ways.get(j["key"], int(j["key"] in was)))
    def another(j, why, least=None):      # a refused scene is asked for in another way, never with the same words and another chance
        why = sent_up(why, " ".join([str(g.get("does")) for g in ((painted["shots"][keep[j["key"]][3][0]].get("flow") or {}).get("goes") or [])] + [str((j.get("seen") or {}).get("deed") or "")]) if j.get("flow") else j.get("said") or j["words"])
        if j.get("flow"):
            i, _j, x = keep[j["key"]][3]; skip = float((x.get("trim") or {}).get("skip") or 0); secs_ = float(x.get("secs") or 0); told = FP.other_way(painted["shots"][i], why); kind = TKD.of(script.get("paper")); least = way(j) >= WAYS - 1 if least is None else least
            new = {"words": LF.words(j["seen"], painted["shots"][i], why or "again", least) if j.get("seen") else FP.words(LF.least(told) if least else told, skip, secs_, kind=kind), "buy": FP.words(told, skip, secs_, 5.0 if j["kind"].endswith("_5s") else 8.0, kind)}
        else: new = {"words": other_words(j["words"], why)}
        new = {k: v for k, v in new.items() if not PKG.ad_risk(v)}
        return {**j, **new, **({"said": new["words"][len(HEAD):-len(TAIL)]} if "words" in new and not j.get("flow") else {})}
    jobs = [another(j, was.get(j["key"], "")) if way(j) or (j["key"] in sales and j["key"] not in own) else j for j in jobs]      # K53: bought before = other words
    open_ = lambda j: not j.get("flow") or way(j) < WAYS      # the machine still has a way of telling it: the same words and the same picture never go twice
    out["asked"] = len(jobs)
    there = lambda: [z for z in [*named(), LF.FILE] if os.path.isfile(os.path.join(wd, z))]
    def keep_up():      # K30 G4: what is paid for lies in the store at once, so that a killed job never pays it again
        try: SF._store(p, "alive", wd, there() + list((out.get("bought") or {}).values()), {"alive": out})
        except Exception as e: log(f"the clips of {p['id']} could not be kept yet ({type(e).__name__})", "WARN", p["id"])
    counted, spent_beside = set(), [float(p.get("beside_inr") or 0)]      # summed whole and rounded once
    def beside_of(got):      # what a clip cost beside the film's own price stands on the paper the moment it comes home, once a key: a job killed after it has counted it
        new = [j for j in jobs if j["key"] in got and (j["key"], got[j["key"]]) not in counted]; counted.update((j["key"], got[j["key"]]) for j in new)
        add = sum(great_inr(MV.maker_of(got[j["key"]]) or j.get("kind") or GREAT_KIND) for j in new if j.get("spill") or j.get("surplus"))
        if add and not film:      # bought beside the film's own price (the machine's shortfall, the month's surplus): the next films' keep is not raised by it
            from whatifs import comicfilm as CF
            spent_beside[0] += add; p["beside_inr"] = round(spent_beside[0], 2); CF._keep(p)
    def bought(got):      # a bought clip is kept as it came, before anything else is asked or made
        beside_of(got)
        out.setdefault("bought", {}).update({k: os.path.relpath(z, wd).replace(os.sep, "/") for k, z in got.items()})
        out["great"] = before + sum(1 for j in jobs if (j["key"] in got or j["key"] in firsts_) and not (j.get("spill") or j.get("surplus"))); keep_up()
    firsts_ = set()      # the great scenes the named maker has sold a clip of
    if own: out["bought"] = {k: had["bought"][k] for k in own}
    def note():      # before the seller is asked, so that a killed job never buys it again
        if film or up:      # a Short has no paper of the comic films
            out["sold"] = sales; out.update({"sold_first": early} if early else {}); keep_up()
        else:
            from whatifs import comicfilm as CF
            p["great_sold"] = sales; p.update({"great_first": early} if early else {}); CF._keep(p)
    if sales and (film or up): out["sold"] = sales
    if early and (film or up): out["sold_first"] = early
    lost = set(payer.get("great_lost") or ())      # billed and never came: not bought again
    clips, good = {}, {}
    door = take or ONE.door(p["id"])      # the free machine; or the one that stays up for a film and its Shorts (cell ONE_START_ON)
    def ask_for(lot, seed=0, watch=None): return (door("clip", [dict({k: v for k, v in j.items() if k not in ("great", "said", "flow", "kind", "buy", "for", "spill", "surplus", "seen")}, **({"words": LF.flat(j["words"])} if LF.on() and not j.get("seen") else {}), **({"seed": seed + n} if seed else {})) for n, j in enumerate(lot)], p["id"], film=spent + room, **({"watch": watch} if watch and _watched(door) else {})) or {}) if lot else {}
    if ONE.gathers(p["id"]): ask_for([j for j in jobs if not j.get("great") and not j.get("beyond")]); return out      # a Short's orders are only written down here (onestart): nothing is bought
    told_ = [(name_of(x), line.get(name_of(x), "")) for _i, _j, x in views(painted["plans"])]; beside = {n: ((told_[k - 1][1] if k else "")[:80], (told_[k + 1][1] if k + 1 < len(told_) else "")[:80]) for k, (n, _s) in enumerate(told_)}; against, deeds, said_of, looked = {}, {}, {}, set()      # what a clip is held against; how its deed is seen; the rest the judge said of it; the files that were looked at
    hung = set(hung_on(painted, script.get("lines") or [], want, up))      # large pictures only where the film hangs on the scene
    def held_to(key):
        if key in against: return against[key]
        import cv2
        j = next(j for j in jobs if j["key"] == key); i, _j, x = keep[key][3]; im = cv2.imread(j["first"]); before_, after_ = beside.get(keep[key][1], ("", ""))
        against[key] = {**({"painting": _within(im, *BIG)} if im is not None else {}), "deed": deed_of(j, painted["shots"][i], x), "before": before_, "after": after_}; return against[key]
    def sieve(key, path):
        """What code sees in a clip before anybody is asked: (why it is no clip or "", the second up to which it is good, what the judge should look at)."""
        from whatifs import takepick as TP
        j = next(j for j in jobs if j["key"] == key)
        try: r = TP.code(path, {"words": j["words"]})
        except Exception as e: log(f"a clip of {p['id']} was not sifted ({type(e).__name__})", "WARN", p["id"]); return "", 0.0, ""
        paid = os.path.basename(path).startswith("great_") or key in own or path in final_; no_ = not r["ok"] and not paid
        if no_ and os.path.basename(path).startswith("moved_") and float(r["good_s"]) >= spare_.get(key, (0.0,))[0]: spare_[key] = (float(r["good_s"]), path)
        return ("" if r["ok"] or paid else r["why"][0]), float(r["good_s"]), ("; ".join(w for w in r["why"] if w != "not read")[:90] if r["ok"] or paid else "")      # a great scene's clip is never refused by code alone. A next maker's may be (right in 57 of 57): the scene has its second way with him, and where none can be had the better of its clips goes before the judge after all (last_word)
    spare_, final_ = {}, set()      # {a scene: (its good seconds, the next maker's clip that code alone refused)}; those that go before the judge because no second take can be had
    tried = {}      # {a scene: (the seconds for which its best refused clip is right, the clip)}
    def see(got, ask=ask):
        rows, of, no, steps_ = [], {}, set(), {}
        for key, files in got.items():
            scene = any(j["key"] == key and j.get("flow") for j in jobs)
            for n, path in enumerate(files if scene else files[:1]) if files else ((0, ""),):
                why, secs, head, pics = read(path, FLOW_PICS if scene else PICS) if path else ("none", 0, 0, [])
                head = _head(path, head, scene)
                if why: whys.setdefault(key, why); looked.add(path); no.update([key] if path else []); log(f"a moving picture of {p['id']} is not shown: {why}", "INFO", p["id"]); continue
                last, step, rate = LAST.pop(path, (None, [], FPS)); more = {}
                if scene:
                    bad_, good_s, eye = sieve(key, path)
                    if bad_:
                        whys.setdefault(key, bad_); looked.add(path); no.add(key); log(f"a moving picture of {p['id']} is not shown: {bad_}", "INFO", p["id"])
                        if good_s > tried.get(key, (0,))[0]: tried[key] = (good_s, (path, secs, head))
                        continue
                    if keep[key][1] in hung: more = {**held_to(key), "last": last, "look": eye}
                rows.append(((key, n), pics, more)); of[key, n] = (path, secs, head); steps_[key, n] = (step, rate)
        for a in range(0, len(rows), LOT):
            right = {}
            try: said_ = look(rows[a:a + LOT], p["id"], ask, right)
            except Exception as e: log(f"the look at the moving pictures of {p['id']} failed ({scrub(e)[:80]})", "WARN", p["id"]); continue
            whys.update({key: why for (key, _n), why in right.get("why", {}).items()}); no.update(key for key, _n in right.get("why", {}))      # what nobody answered for is not refused
            looked.update(of[k][0] for k, ok in said_.items() if ok or k in right.get("why", {}))      # what nobody answered for is looked at again
            for (key, n), ok in said_.items():
                how = (right.get("deed") or {}).get((key, n))
                if ok and (not good.get(key) or how and DEEDS[how] > DEEDS.get(deeds.get(key), 2)):      # the better of two stays; where both are alike, the first
                    good[key], clips[key], deeds[key] = True, of[key, n], how; placed.discard(key); hit = (right.get("hit") or {}).get((key, n)); goes = (right.get("goes_on") or {}).get((key, n))
                    said_of[key] = {**({"hit": t} if hit and (t := strike(hit, FLOW_PICS, *steps_[key, n])) else {}), **({"goes_on": goes} if goes else {})}
                elif not ok and right.get((key, n), 0) > 1 and (s := (right[key, n] - 1) / (FLOW_PICS - 1) * of[key, n][1]) > tried.get(key, (0,))[0]: tried[key] = (s, of[key, n])
        no = {k for k in no if not good.get(k)}; unread.update(k for k, f in got.items() if f and k not in no and not good.get(k)); unread.difference_update(no, good); return no
    unread = set()      # came home and nobody has judged it yet: no other maker is paid for that scene meanwhile
    cut_at, placed, by = {}, set(), {}      # by = {a scene: our own movement}
    def home():      # what passed the look goes to its place in the film's folder and into the store, batch by batch
        n = 0
        for key, (src, secs, head) in clips.items():
            if key in placed or not good.get(key): continue
            rel = f"fields/alive_{key}.mp4"; dest = os.path.join(wd, rel)
            try: done = float(secs) > 0 and (key in cut_at or not _large(src)) and subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, *(["-t", f"{cut_at[key]:.3f}"] if key in cut_at else []), "-an", "-vf", TC.lead(src), "-c:v", "libx264", *TC.TAGS, "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", dest], timeout=120).returncode == 0
            except Exception: done = False
            if key in cut_at and not done: continue
            if not done or (key not in cut_at and read(dest)[0]): shutil.copyfile(src, dest)      # a third of its weight, where that is possible: every drawing machine brings it down
            c = {"pic": rel, "secs": round(secs, 3), "head": head, **({"part": True} if key in cut_at else {}), **({"soft": True} if not os.path.basename(src).startswith("great_") and not _large(src) else {}), **({"end": e} if (e := SETTLES.get(src)) and e < secs else {}), **({"smooth": True} if _smooth(dest) else {}), **({"moves": m} if (m := STARTS.get(src, 0)) > head else {}), **({"contact": x} if (x := CONTACTS.get(src)) and x < secs else {}), **({"by": b} if (b := MV.maker_of(src, by.get(key))) else {})}; row = keep[key]      # K37: the film's record says both; K43: where the clip settles; K48: sixty pictures a second; K43c: where it starts to move
            if any(j["key"] == key and j.get("flow") for j in jobs): c.update(deed=deeds.get(key) or "unjudged", **said_of.get(key, {}))
            if row[0] == "pic": out["pics"][row[1]] = c
            else: c["still"] = f"fields/alive_{key}.png"; out["views"][row[1]] = dict(c, instead=True) if instead else c
            placed.add(key); (out.get("bought") or {}).pop(key, None); n += 1
        if n: keep_up()
    def tell(lot, got, ask=ask):      # these clips are looked at; each no of the look closes one way of telling its scene
        no = see(got, ask); judged.update(no, set(good) - ours_)
        for j in lot:
            if j["key"] in no and j.get("flow"): ways[j["key"]] = way(j) + 1
        return [j for j in lot if j["key"] in no]
    def machine(lot, seed=0, more=None):      # what the machine makes of these scenes, looked at (with more = clips that were bought or made before)
        twice.update(j["key"] for j in lot); no = tell(lot, {**ask_for(lot, seed), **(more or {})}); home(); return no
    twice = set()      # asked of the machine a second time in this order
    lot, rest, asked, came, stop, judged, ours_ = [], [], [], {}, "", set(), set(); cut = silent = False; room_ = room      # came = what is made and not looked at yet; cut = the first order was ended at the look; ours_ = made by our own movement: no ask of anybody
    if own_on and (mine := [j for j in jobs if not j.get("great") and j["key"] not in own and MV.takes(MV.OWN, j)]):      # our own movement makes what it can before anybody is asked: no real ask (_enough), and a no of the look closes no way of telling it
        got = MV.make(MV.OWN, mine, p, wd, pays); by.update({k: MV.OWN for k in got}); ours_.update(got); see(got); unread.clear(); home()
        for j in mine: by.pop(j["key"], None); whys.pop(j["key"], None); tried.pop(j["key"], None)
    if first_lot:      # THE BRAKE: one start for the whole film. Its first scenes stand first in the order and are looked at while the machine makes the next; a no ends the order, and only what was made meanwhile is lost
        for j in (x for x in jobs if not x.get("great") and not x.get("beyond") and not good.get(x["key"]) and x["key"] not in own and x.get("flow") and open_(x)):
            if len(lot) < FIRST_LOT and _room(lot + [j], room): lot.append(j)
        rest = [j for j in jobs if not j.get("great") and not j.get("beyond") and not good.get(j["key"]) and j["key"] not in own and j not in lot and open_(j)] if lot else []; firsts = {j["key"] for j in lot}; no = []
        bad_lot = lambda: len(no) > REFUSED_FEW or 2 * len(firsts & judged) < len(lot)
        def watch(made):
            nonlocal no, cut
            if cut or firsts & judged or not (firsts <= set(made) or set(made) - firsts): return False      # not all of the first ones are made yet, or they were looked at
            try:
                end = time.monotonic() + LOOK_MOST_S
                for _once_more in (0, 1):      # a judge who does not answer is asked twice in the time there is, then the order ends: no whole film is made that nobody looks at
                    no = tell(lot, {k: v for k, v in made.items() if k in firsts}, _in_time(ask or _ask_one, end))
                    if firsts & judged or not any(made.get(k) for k in firsts) or time.monotonic() >= end: break
                cut = bad_lot()
            except Exception as e: log(f"the first moving pictures of {p['id']} could not be looked at while the machine works ({type(e).__name__}): its order is ended", "WARN", p["id"]); cut = True
            if not cut:
                ONE.passed(p["id"])
                try: home()
                except Exception as e: log(f"the first clips of {p['id']} are kept with the others ({type(e).__name__})", "WARN", p["id"])
            return cut
        came = ask_for(lot + rest, watch=watch)
        silent = cut and not firsts & judged and any(came.get(k) for k in firsts)      # nobody answered in time: what is paid is looked at once more now that no machine waits for it, and the rest is ordered at the next visit
        if not firsts & judged: no = tell(lot, {k: v for k, v in came.items() if k in firsts})      # it was over before anybody could look
        asked = lot + [j for j in rest if not cut or j["key"] in came]
        home(); came = {k: new for k, v in came.items() if (new := v if k not in judged else [] if good.get(k) else [z for z in v if z not in looked])}      # a take that was made again while the first one was looked at is looked at too
        if silent: stop = "nobody answered in time for its first scenes"; out.update({"lot": True} if not bad_lot() else {}); came = came if firsts & judged else {}
        elif len(no) > REFUSED_FEW:      # those alone once more, told the other way; the rest waits for what comes of it
            log(f"{len(no)} of the first {len(lot)} moving pictures of {p['id']} were refused: only they are made once more before anything else is made", "WARN", p["id"])
            machine([another(j, whys.get(j["key"], "")) for j in no if open_(j)], 7001); no = [j for j in no if not good.get(j["key"])]
        n_ = len(firsts & judged)
        if silent: pass
        elif len(no) > REFUSED_FEW: stop = _brake(p, lot, no, whys)
        elif 2 * n_ < len(lot): stop = f"the machine brought {n_} of its first {len(lot)} scenes home"
        elif lot or alone: out["lot"] = True
        room_ = max(0.0, room - CM.takes_s([{**x, "n": CM.grid(x["secs"])} for x in asked], False) * CM.RATE * 1.15) if lot else room
        try: room_ = max(0.0, min(room_, room - (FM.spent_usd(p["id"]) - spent)))      # what is really booked by now, the second try's own start with it
        except Exception as e: log(f"what {p['id']} has used of the machine was not read again ({type(e).__name__})", "WARN", p["id"])
        if stop: out["why"] = stop
        if stop and len(no) > REFUSED_FEW: came = {}      # made by the same orders that were just refused: no more looks are paid for them
    def by_named():
        """The great scenes at the maker GREAT_MOVERS names, each in two ways at most, looked at as they come home; what it does not bring or the judge refuses twice is left to Google below, inside the film's stop."""
        for _way in (0, 1):
            lot_ = []
            for j in jobs:
                k, kind = j["key"], named_.get(keep[j["key"]][1])
                if not (kind and j.get("great") and not j.get("spill") and j.get("buy")) or k in own or k in lost or k in unread or good.get(k) or len(early.get(k) or ()) > 1: continue
                fit = lambda t: t if t.isascii() and 0 < len(t) <= SK.text_most(kind) and not PKG.ad_risk(t) else ""
                words_ = next((w for t in ([j] if k not in early else []) + [another(j, whys.get(k, ""), least) for least in (False, True)] for w in (fit(t["buy"]), fit(MV.told(t))) if w and _sale({"buy": w}) not in (early.get(k) or ())), "")      # Google's own order, and where it is too long for him the machine's
                if words_: lot_.append({**j, "kind": kind, "buy": words_, "file": f"great_{kind}_{k}_{len(early.get(k) or ())}.mp4"})
            if not lot_: return
            was_lost = list(payer.get("great_lost") or ()); got = great(payer, lot_, wd, fits, lambda g: (firsts_.update(g), bought(g)), early, note, FILM_MOST)
            for k in (payer.get("great_lost") or [])[len(was_lost):]: early.setdefault(k, []).append("lost")      # his answer is lost: he is not asked for this scene again, and Google makes it
            if was_lost: payer["great_lost"] = was_lost
            else: payer.pop("great_lost", None)
            firsts_.update(got); note(); judged.update(see({k: [f] for k, f in got.items()}), (k for k in got if good.get(k))); home()
            if not got: return
    if named_ and not stop: by_named()
    best = {} if stop else great(payer, [j for j in jobs if j.get("great") and j["key"] not in own and not (j["key"] in firsts_ and (good.get(j["key"]) or j["key"] in unread)) and j["key"] not in lost and not (flowing and (not j.get("buy") or PKG.ad_risk(j["buy"])))], wd, fits, bought, sales, note); free = []
    lost_now = set(payer.get("great_lost") or ()) - lost
    if lost_now and not film:
        from whatifs import comicfilm as CF
        if gone_ := sum(great_inr(j.get("kind") or GREAT_KIND) for j in jobs if j["key"] in lost_now and (j.get("spill") or j.get("surplus"))): spent_beside[0] += gone_; p["beside_inr"] = round(spent_beside[0], 2)      # billed and never brought, beside the film's own price
        CF._keep(p)
    beside_of(best)
    out["great"] = before + sum(1 for j in jobs if (j["key"] in firsts_ or j["key"] in best and not os.path.basename(best[j["key"]]).startswith("moved_")) and not (j.get("spill") or j.get("surplus")))
    best = {**own, **best}
    for j in [x for x in jobs if x["key"] not in best and not x.get("great")] + [x for x in jobs if x["key"] not in best and x.get("great")]:      # a great one that was not bought asks the free machine where it still has room
        if not stop and j not in asked and not idle and not j.get("beyond") and not good.get(j["key"]) and not (j["key"] in firsts_ and j["key"] in unread) and open_(j) and _room(free + [j], room_): free.append(j)
    free.sort(key=lambda j: jobs.index(j))
    fresh = free if lot and not cut else []      # the film had its one start: a scene that was to be bought and was not goes with the second tries
    tell(asked + free, {**({} if fresh else ask_for(free)), **came, **{k: [f] for k, f in best.items()}}); home(); free = free if stop else asked + free
    bad = [j for j in free if not good.get(j["key"]) and open_(j)]      # a still among moving pictures is a hole in the film: what was refused, and only that, is made once more, from another chance
    if len(bad) >= (1 if flowing else AGAIN_LEAST) and (len(bad) < len(free) or flowing and len(free) < AGAIN_LEAST):
        weak = [j for j in free if j.get("flow") and good.get(j["key"]) and deeds.get(j["key"]) in ("weak", "no") and j["key"] not in best and j["key"] not in cut_at] if not instead else []; dearest_ = {n: k for k, n in enumerate(dearest(painted, script.get("lines") or [], want, up))}; weak = sorted(weak, key=lambda j: dearest_.get(keep[j["key"]][1], 999))[:WEAK_MOST]
        try: left_ = room - max(0.0, FM.spent_usd(p["id"]) - spent)
        except Exception: left_ = 0.0
        while weak and not _room(bad + weak, left_): weak.pop()      # they go along only where there is room for all
        log(f"{len(bad)} of {len(free)} moving pictures of {p['id']} are made once more" + (f", and {len(weak)} whose deed is hardly seen" if weak else ""), "INFO", p["id"])
        if not spared or _room(bad + weak, left_): machine([j if j in fresh else another(j, whys.get(j["key"], "")) for j in bad] + [another(j, "") for j in weak], 7001)
    def hand_over():
        """What the machine left without a good clip goes to the next maker in the same visit: first what a viewer would miss most, twelve at a time, inside the film's own stop. Each maker has the brake of its own first lot."""
        made = p.setdefault("alive_lots", {}); left = lambda: [j for j in jobs if not good.get(j["key"]) and j["key"] not in unread | set(payer.get("great_lost") or ())]
        booked = set()      # every clip this maker billed, whether it came home or not: {(scene, its file, or "lost")}
        def book(name, got, gone=()):
            new = ({(k, z) for k, z in got.items()} | {(k, "lost") for k in gone}) - booked; booked.update(new)
            if not new or up or name == MV.OWN: return      # a Short has no paper of the comic films: what it cost stands on its film's ledger
            spent_beside[0] += len(new) * MV.inr(name); p["beside_inr"] = round(spent_beside[0], 2)      # beside the film's own price, like a scene bought for the machine's shortfall: the next films' keep is not raised by it
            from whatifs import comicfilm as CF
            CF._keep(p)
        def keep_(got): out.setdefault("bought", {}).update({k: os.path.relpath(z, wd).replace(os.sep, "/") for k, z in got.items()}); keep_up()
        def lot_of(name, some):
            unsold = lambda j: next((t for least in (None, False, True) for t in [j if least is None else another(j, whys.get(j["key"], ""), least)] if _sale({"buy": MV.told(t)}) not in (sales.get(j["key"]) or ())), j)
            some = [unsold(j) for j in some]      # a maker that has not had this scene gets its whole deed, whatever the machine made of it; sold once before, it is told in the next simpler way
            was_lost = len(payer.get("great_lost") or ()); got = MV.make(name, some, payer, wd, pays, sales, note, lambda g: (book(name, g), keep_(g)))      # on the books the moment it comes home, so that a job killed half way has counted it
            try: home_ = {k: z[0] for k, z in got.items()}; book(name, home_); keep_(home_)      # what came home while something broke was not told yet
            except Exception as e: log(f"what {name} brought for {p['id']} was not written down yet ({type(e).__name__}): it is with the next clip", "WARN", p["id"])
            book(name, {}, (payer.get("great_lost") or [])[was_lost:])      # billed and never brought
            no = see(got); judged.update(no, (k for k in got if good.get(k))); home(); return got, no
        for at_, name in enumerate(next_):
            todo = MV.missed(painted, script.get("lines") or [], [j for j in left() if MV.takes(name, j)], keep); last_ = at_ == len(next_) - 1; refused = []
            while todo:
                some, todo = todo[:FIRST_LOT], todo[FIRST_LOT:]; got, no = lot_of(name, some)
                if 2 * len(set(got) - unread) < len(got): return made or p.pop("alive_lots", None)      # the judge does not answer: nothing more is bought that nobody can look at
                if len(no) > REFUSED_FEW and last_ and made.get(name) != LF.sign():
                    got2, _no = lot_of(name, [j for j in some if j["key"] in no])
                    if 2 * len(set(got2) - unread) < len(got2): return made or p.pop("alive_lots", None)      # here too: a judge who is away brakes nobody
                    no = {k for k in no if not good.get(k)}      # each in two ways, as with the machine; where another maker stands behind, the second way is his
                if len(no) > REFUSED_FEW and made.get(name) != LF.sign(): _brake(p, some, sorted(no), whys, name, not up); refused = []; break
                if not got: break      # no room, no time or a maker that takes nothing: the next one is asked
                made[name] = LF.sign(); refused += [j for j in some if j["key"] in no]
            if last_ and (again_ := [j for j in refused if not good.get(j["key"]) and len(sales.get(j["key"]) or ()) < 2]): lot_of(name, again_)
        if not made: p.pop("alive_lots", None)
    def last_word():
        """A clip that is paid and that code alone refused is not thrown away where its scene can have no second take (sold twice, its answer lost, no maker for it, or no room for one): the judge sees it, with what code saw. Nothing is bought here."""
        def over(j): return len(sales.get(j["key"]) or ()) > 1 or j["key"] in set(payer.get("great_lost") or ()) or not (who := [m for m in next_ if MV.takes(m, j)]) or not pays(min(map(MV.inr, who)))
        got = {j["key"]: [spare_[j["key"]][1]] for j in jobs if j["key"] in spare_ and not good.get(j["key"]) and j["key"] not in unread and over(j)}
        if got: final_.update(f for z in got.values() for f in z); judged.update(see(got), (k for k in got if good.get(k))); home()
    if next_ and not silent: hand_over(); last_word()      # a judge who did not answer at the machine will not answer here: the next visit goes on
    if next_ and not judged and not unread and not out["why"] and (rest_ := [j for j in jobs if not good.get(j["key"])]) and all(j.get("beyond") and not any(MV.takes(m, j) and j["key"] not in lost and len(sales.get(j["key"]) or ()) < 2 for m in next_) for j in rest_): out["why"] = NO_MONEY[0]      # the machine has no dollars for them and nobody else may have them: the film ends as one whose machine money is used up
    if film_ and next_ and not silent and not unread:      # the makers that may have nothing more of this film (each scene twice at most, never one whose answer was lost): nobody waits for them (wayout.makers, _spent_out)
        open_to = [j for j in jobs if not good.get(j["key"]) and j["key"] not in lost | set(payer.get("great_lost") or ()) and len(sales.get(j["key"]) or ()) < 2]; done_ = [m for m in next_ if not any(MV.takes(m, j) for j in open_to)]
        p.update({"makers_done": done_} if done_ and any(not good.get(j["key"]) for j in jobs) else {})      # a film with every clip in hand needs nobody: no maker is done with it
    kept = {j["key"] for j in jobs if not good.get(j["key"]) and open_(j) and j["key"] not in twice} if spared and not stop and not silent and not unread and not _off(p, take) and _room([{"secs": FP.BEST_S, "w": CLIP_W, "h": CLIP_H, "tries": 1, "looked": True, "sharp": True}], full - max(0.0, FM.spent_usd(p["id"]) - spent)) else set()      # the machine's paid part is still there for these: nobody has made them, and it has not had them twice
    if flowing and not up and great_most() and not instead and not stop:      # what the month's machine cannot make is bought, beside the film's own number, while its stop carries it
        late = [] if lost_now else [j for j in jobs if not good.get(j["key"]) and j["key"] not in kept and not j.get("beyond") and not ((next_ or j["key"] in firsts_) and j["key"] in unread) and j["key"] not in best and j["key"] not in lost and j.get("buy") and not PKG.ad_risk(j["buy"])]; late = [another(j, whys.get(j["key"], "")) for j in late if keep[j["key"]][1] in must or not S("WAY_OUT_ON", bool)]; late = buyable(late, sales)[:max(0, _n("REFUSED_MOST") - int((had or {}).get("great_more") or 0))]; more = great(payer, late, wd, fits, lambda got: (out.setdefault("bought", {}).update({k: os.path.relpath(z, wd).replace(os.sep, "/") for k, z in got.items()}), out.update(great_more=int((had or {}).get("great_more") or 0) + len(got)), keep_up()), sales, note) if late and len(late) < len(jobs) else {}
        out["great_more"] = int((had or {}).get("great_more") or 0) + len(more); see({k: [f] for k, f in more.items()}); home()
    for j in jobs:      # and the last way: the part of a refused scene that is right, played slower
        k = j["key"]
        if j.get("flow") and not good.get(k) and k in tried and tried[k][0] >= max(GOOD_LEAST_S, SLOWEST * j["for"]): cut_at[k] = tried[k][0]; path, _s, head = tried[k][1]; clips[k] = (path, cut_at[k], min(head, max(0.0, cut_at[k] - SLOWEST * j["for"]))); good[k] = True
    if cut_at: log(f"{len(cut_at)} refused scenes of {p['id']} are shown for the seconds in which they are right", "INFO", p["id"])
    home(); paid_ = {k: z for k, z in (out.pop("bought", None) or {}).items() if k in unread and MV.maker_of(z)}; out.update({"bought": paid_} if paid_ else {})      # a next maker's clip that nobody judged lies ready for the next visit: it is not paid twice
    _said_smooth(p, out, placed)
    was.update(whys); out.pop("refused", None); out.update({"refused": left} if (left := {j["key"]: was[j["key"]] for j in jobs if j["key"] in was and not good.get(j["key"])}) else {})
    if left := {k: n for k, n in ways.items() if k != "by" and not good.get(k)}: out["ways"] = {"by": ways["by"], **left}
    if len(there()) > had_files or paid_ or out.get("ways") and not up: SF._store(p, "alive", wd, there() + list(paid_.values()), {"alive": out})
    if judged: out["judged"] = len(judged)      # a real ask (_enough): clips came home and were looked at
    if rest_ := [k for k in kept if not good.get(k)]:
        log(f"{len(rest_)} scenes of {p['id']} are left by the free credit and the next maker: they go to the film machine, its paid part with it", "INFO", p["id"])
        more_ = order(p, script, wd, take, ask, None if given is None else max(0.0, given - max(0.0, FM.spent_usd(p["id"]) - spent)), up=up, had={k: v for k, v in out.items() if k not in ("asked", "judged", "why")}, film=film, paid=True)
        more_["asked"] = out["asked"]; more_.update({"judged": n_} if (n_ := len(judged) + int(more_.get("judged") or 0)) else {}); return more_
    return out


def _smooth(path):
    """Has this clip its pictures between (more than 30 a second)? What cannot be read has not."""
    import cv2
    try: cap = cv2.VideoCapture(path); rate = cap.get(cv2.CAP_PROP_FPS) or 0; cap.release(); return rate > 30.5
    except Exception: return False


def _said_smooth(p, out, placed):
    """The film's record: how many of the pictures that came home now move at 60 a second, and how many stayed at 24 (SMOOTH_CLIPS_ON)."""
    if not (placed and S("SMOOTH_CLIPS_ON", bool)): return
    rows = [c for g in ("pics", "views") for c in out[g].values() if os.path.basename(c["pic"])[len("alive_"):-len(".mp4")] in placed]
    n = sum(1 for c in rows if c.get("smooth")); out["smooth"] = {"made": n, "rough": len(rows) - n}
    log(f"{n} of {len(rows)} moving pictures of {p['id']} have their pictures between", "INFO" if n == len(rows) else "WARN", p["id"])
    try:
        from whatifs import decided as DEC
        if n: DEC.mark("SMOOTH_CLIPS_ON", p["id"], n)
    except Exception as e: log(f"the smooth pictures of {p['id']} were not noted ({type(e).__name__})", "WARN", p["id"])


def _large(path):
    """A clip that came home sharpened is packed small enough by its machine already: it is not packed again here (hundreds of them would take the drawing job's time)."""
    import cv2
    cap = cv2.VideoCapture(path); w, h = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT); cap.release(); return max(w, h) >= 1900


def fetch(script, wd, p=None):
    """The clips of a film onto this machine: its one archive. What is not there is a painting that stands still."""
    a = ((script or {}).get("painted") or {}).get("alive") or {}
    need = [c[k] for g in ("pics", "views") for c in (a.get(g) or {}).values() for k in ("pic", "still") if c.get(k)]
    if p and any(not os.path.isfile(os.path.join(wd, n)) for n in need):
        try:
            from whatifs import setfilm as SF
            SF._back(p, wd, "alive")
        except Exception as e: log(f"the moving pictures of {p.get('id')} did not come down ({type(e).__name__}): its paintings stand still", "WARN", p.get("id"))


def there(plan, wd):
    """The plan as this machine can draw it: a view whose one picture did not come down is drawn from its painting and its beings. Only what is drawn changes, never the plan's name: every machine calls the part alike."""
    from whatifs import flowplan as FP
    L = (plan.get("layers") or [{}])[0]
    if isinstance(plan.get("was"), list) and isinstance(L, dict) and L.get("pic") and not os.path.isfile(os.path.join(wd, L["pic"])): return {**plan, "layers": copy.deepcopy(plan["was"]), **({"cam": framed(plan, False)} if FP.flows(plan) else {})}
    if isinstance(plan.get("was"), list) or (any(q.get("film") for q, _ in grounds(plan)) and not any(faces(q) for q in beings(plan))):      # a living picture: no crack and no bolt is laid over it
        return {**plan, "layers": [q for q in plan.get("layers") or [] if not (isinstance(q, dict) and q.get("piece") in SCRATCHES)]}
    return plan


PHONE_USD, PHONE_MIN = 1.2, 25      # one phone Short's share of the machine, and the minutes its job must still have


def phone_beside(film):
    """Can a Short of this film move although the machine cannot carry it: does a bought maker of MOVERS that makes upright scenes stand ready? Never with the machine named alone."""
    from whatifs import movers as MV
    return bool(film) and MV.list_() != [MV.MODAL] and any(MV.shape(m, True) for m in MV.able(None))


def phone(p, ups, script, wd, keep, fits, take=None, ask=None, film=None, again=False, voice=None):
    """A phone Short's own views really move, each as it is staged for the phone: asked once a Short (p = its record: its mark is kept before the machine is asked). Every no is a view as it was. The answer: how much of the Short really moves."""
    if take is None and on() and _alone():
        from whatifs import ownfilm as OF
        return OF.phone(p, ups, script, wd, keep, fits, voice, ask)
    from whatifs import freemotion as FM, onestart as ONE, setfilm as SF, shorts2 as SH
    if not p.get("alive_asked"): ONE.home(p, wd)
    one, known, had = {"id": p["ep"], **({"alive_brakes": dict(p["alive_brakes"])} if p.get("alive_brakes") else {})}, None, None      # a maker whose brake fell at this Short's first try is not asked again at its second
    if again:      # K37: the second try asks only for what still stands; what came home stays
        try: had = json.loads((SF._rows(one).get("alive") or {}).get("json") or "{}").get("alive"); had and SF._back(one, wd, "alive")
        except Exception as e: log(f"the moving pictures of {p['ep']} did not come down ({type(e).__name__})", "WARN", p["ep"])
    if p.get("alive_asked") and not again:
        try: known = json.loads((SF._rows(one).get("alive") or {}).get("json") or "{}").get("alive"); known and SF._back(one, wd, "alive")
        except Exception as e: log(f"the moving pictures of {p['ep']} did not come down ({type(e).__name__})", "WARN", p["ep"])
    elif on() and (SH.time_left_min() is None or SH.time_left_min() >= PHONE_MIN) and ((mine := (take is not None or (all(os.environ.get(k) for k in FM.KEYS) and FM._py())) and (short_usd() >= _n("SHORT_USD") - 1e-9 or ONE.lies(p) > 0)) or phone_beside(film)):      # the long films first; a Short moves whole or is not made
        try:
            from whatifs import flowplan as FP
            looks = looks_inr(1, all(FP.flows(x) for _i, _j, x in views(ups))); room = max(0.0, min(PHONE_USD * max(1, int(p.get("tries") or 1)) - FM.spent_usd(p["ep"]), FM.credit_left(), short_usd()), ONE.lies(p)) if mine else 0.0      # its machine is the month plan's own line (governor.shorts_carried), not its film's stop
            if fits(looks):
                painted = script.get("painted") or {}; shots = painted.get("shots") or []; left = 0 if p.get("great_asked") else great_most() - int((painted.get("alive") or {}).get("great") or 0)
                p["alive_asked"] = p["great_asked"] = True; keep()      # its one bought scene is asked for once, however often the machine is
                known = order(one, {**script, "painted": {**painted, "plans": [[x] for x in ups], "shots": [shots[x["at"]] if isinstance(x.get("at"), int) and 0 <= x["at"] < len(shots) else {} for x in ups]}}, wd, take, ask, room, up=True, had=had, film=(film, left, lambda inr: fits(inr + looks)) if film else None)
                if one.get("alive_brakes"): p["alive_brakes"] = one["alive_brakes"]; keep()
        except Exception as e: log(f"the phone version of {p['ep']} is drawn without clips of its own ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["ep"])
    if had: known = {**had, **(known or {}), "views": {**(had.get("views") or {}), **((known or {}).get("views") or {})}}
    own = (known or {}).get("views") or {}      # only a view whose own clip was asked for and failed may borrow the film's wide scene
    borrowed = lent(ups, script, wd, film, {name_of(x) for _i, _j, x in views(ups)} - set(own)) if p.get("alive_asked") else {}
    if borrowed: known = {**(known or {}), "views": {**borrowed, **own}}
    if not known or not known.get("views"): return 0.0
    ones = {n: c for n, c in known["views"].items() if all(os.path.isfile(os.path.join(wd, c[k])) for k in ("pic", "still"))}
    laid = {"pics": ((script.get("painted") or {}).get("alive") or {}).get("pics") or {}, "views": ones}
    n = lay(ups, laid, retime=False); share_ = n / max(1, len(ups)); log(f"phone version {p['ep']}: {n} of its {len(ups)} views really move", "INFO", p["ep"])
    if share_ >= _n("MOVING_LEAST"):      # K46: what stands in the Short is told by its neighbours too; where that cannot be, it waits like a Short with too few clips
        if cover(ups, laid): return min(share_, _n("MOVING_LEAST") - 0.01)
        ups[:] = [z for x in ups for y in [covered(x)] for z in (y if isinstance(y, list) else [y])]
    return share_


def inside_cut(x, shot):
    """Does the code KNOW from the shot's plan that everybody who acts stands inside the phone's cut of this wide view? A plan says nowhere where its people stand (a flowing scene is one painting
    of all of them), so it is known only where the plan has nobody who acts."""
    shot = shot or {}; flow = shot.get("flow")
    return not beings(x) and not shot.get("who") and isinstance(flow, dict) and not flow.get("who")


def lent(ups, script, wd, film=None, only=None):
    """The long film's wide scene standing in for the Short's views in `only` (their own clips failed), where inside_cut knows nobody is lost: {an upright view's name: the wide view's clip}. Files are fetched once from the film's store."""
    from whatifs import setfilm as SF
    painted = (script or {}).get("painted") or {}; ones = (painted.get("alive") or {}).get("views") or {}; plans = painted.get("plans") or []; shots = painted.get("shots") or []; got, fetched = {}, False
    for _i, _j, x in views(ups):
        k = x.get("at"); q = plans[k] if isinstance(k, int) and 0 <= k < len(plans) else None
        if only is not None and name_of(x) not in only: continue
        for _a, _b, wide in views([q] if q is not None else []):
            c = ones.get(name_of(wide)) or ones.get(wide.get("flow_was"))
            if not c or not inside_cut(wide, shots[k] if k < len(shots) else {}): continue
            have = lambda: all(os.path.isfile(os.path.join(wd, c[z])) for z in ("pic", "still"))
            if not have() and film and not fetched:
                fetched = True
                try: SF._back({"id": film}, wd, "alive")
                except Exception as e: log(f"the film's own clips did not come down for its Short ({type(e).__name__})", "WARN", film)
            if have(): got[name_of(x)] = dict(c, lent=True); break
    return got


def upright(ups, script):
    """The phone version's own views, composed anew: the clip of the painting behind them moves there too."""
    lay(ups, {"pics": (((script or {}).get("painted") or {}).get("alive") or {}).get("pics") or {}}, retime=False); return ups


def again(p, script, wd):
    """A shot was mended and has a new plan: the clips this film has are laid into it, nothing is asked."""
    known = ((script or {}).get("painted") or {}).get("alive")
    if isinstance(known, dict) and (known.get("pics") or known.get("views")): _place(script["painted"]["plans"], known, script["painted"].get("shots") or [])


def share(plans, known):
    """How much of the film really moves with the clips it has: views, not seconds; nothing is laid."""
    P = copy.deepcopy(plans)
    for _i, _j, x in views(P): x.pop("flow_was", None)
    lay(P, known or {}); V = [x for _i, _j, x in views(P) if float(x.get("secs") or 0) >= VIEW_LEAST_S and not x.get("grave")]
    return sum(map(moving, V)) / len(V) if V else 1.0


def moving(x):
    """Does this view really move, with its clip laid? A figure standing still before a moving ground does not count."""
    return isinstance(x.get("was"), list) or (not any(faces(q) for q in beings(x)) and any(q.get("film") for q, _ in grounds(x)))


def standing(painted, known, lines=()):
    """The clips without which a view stands that may not (30 Dec 2026): of the first minute, of a peak (a blow, the climax, a great moment), or longer than STAND_MOST_S (a flowing scene may be told by its neighbour, however long). Their names; nothing is laid."""
    from whatifs import flowplan as FP
    P = copy.deepcopy(painted.get("plans") or [])
    for _i, _j, x in views(P): x.pop("flow_was", None)
    lay(P, known or {}); have = set((known or {}).get("pics") or {}) | set((known or {}).get("views") or {}); shots = painted.get("shots") or []
    great = {str(f.get("pic")) for f in (painted.get("fields") or {}).values() if isinstance(f, dict) and f.get("moment")}
    if len(great) > sum(1 for _ in views(P)) / 2: great = set()      # a flowing film calls every painting a moment (wanted): then its lines alone say what is great
    def peak(i):
        said = (shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}).get("lines") or []
        return any(isinstance(n, int) and 0 < n <= len(lines) and isinstance(lines[n - 1], dict) and any(lines[n - 1].get(k) for k in ("climax", "strike", "moment")) for n in said)
    out, t = [], 0.0
    for i, _j, x in views(P):
        secs = float(x.get("secs") or 0); start, t = t, t + secs
        if secs < VIEW_LEAST_S or moving(x): continue
        q = bare(x)
        if not (start < OPEN_S or secs > STAND_MOST_S and not FP.flows(q) or peak(i) or great & {z for y in [g for g, _ in grounds(q)] + beings(q) for z in faces(y)}): continue
        rows = [name_of(q)] if stands(q) or FP.flows(q) else [] if any(faces(y) for y in beings(q)) else [g["pic"] for g, _ in grounds(q)]
        out += [r for r in rows if r not in have and r not in out]
    return out


def _films(x):
    """The clips a view is laid with."""
    if isinstance(x.get("was"), list): return [q["film"] for q in x.get("layers") or [] if isinstance(q, dict) and q.get("film")]
    return [q["film"] for q, _ in grounds(x) if q.get("film")]


def _clip(x, have):
    """What a view's clip still holds: {"start", "end": the clip second this view begins and ends at, "len": the clip's}; None = the view does not move. Of several, the one that runs out first."""
    if not moving(x): return None
    begin, secs, out = float((x.get("trim") or {}).get("skip") or 0), float(x.get("secs") or 0), None
    films = _films(x)
    for f in films:
        length = float((have.get(f["pic"]) or {}).get("secs") or 0); speed = float(f.get("speed") or 1); t0 = float(f.get("t0") or 0); lead = float(f.get("skip") or 0) + max(0.0, begin - t0)
        c = {"start": speed * lead, "end": speed * (lead + secs - max(0.0, t0 - begin)), "len": length, "speed": speed, "lends": t0 <= begin + 1e-6 and len({g["pic"] for g in films}) == 1, "goes_on": (have.get(f["pic"]) or {}).get("goes_on")}
        if out is None or c["len"] - c["end"] < out["len"] - out["end"]: out = c
    return out


def _ground(x): return {_file(q["pic"]) for q, _ in grounds(bare(x))}


def _people(x): return {z for q in beings(bare(x)) for z in faces(q)}


def _fit(a, b):
    """Do the words over view a still fit view b's picture: the same shot, the same place, or somebody in both. a, b = (shot, view)."""
    return a[0] == b[0] or bool(_ground(a[1]) & _ground(b[1])) or bool(_people(a[1]) & _people(b[1]))


def _part(x, secs, at, speed, after):
    """`secs` more seconds of the clip of view x, from the clip second `at`; its camera rests where x's ends (after) or where it begins."""
    c = {k: copy.deepcopy(v) for k, v in x.items() if k not in ("trim", "hits", "letters", "bridge", "bridge_out", "cover", "rain", "span", "early", "lead", "replay", "stands")}
    if not isinstance(c.get("was"), list):
        for q in list(c.get("layers") or []):      # a change of the painting is not played twice: the side that stands next to the other view
            side = q["change"].get("to" if after else "from") if isinstance(q, dict) and isinstance(q.get("change"), dict) else None
            if isinstance(side, dict) and side.get("pic"): c["layers"] = [side] + [z for z in c["layers"][1:] if z is not q]
    for f in _films(c): f.pop("blow", None); f.update(t0=0.0, skip=round(at / speed, 4), speed=round(speed, 4))
    push = (c.get("cam") or {}).get("push")
    if isinstance(push, list) and len(push) == 2: c["cam"] = {**c["cam"], "push": [push[1 if after else 0]] * 2}
    c.update(secs=round(secs, 3), sweep=[], sparks=[]); return c


def cover(plans, known, slowest=None):
    """Nothing stands (K46). A view without a clip, and the end of a view its clip cannot carry, is told by the moving view before or after it: that clip runs on, or is cut from the seconds it has not
    used, where the words still fit; only where neither can do that is the time folded into them and both play slower (never slower than SLOWEST). One picture goes on; nothing stands, zooms or drifts.
    -> how many views no neighbour can carry (they stay as they were laid); slowest = another least speed. The plan stays one plan (flowplan.again knows it); only its segments are cut so (covered)."""
    have = {c["pic"]: c for g in ("pics", "views") for c in (known.get(g) or {}).values()}; slowest = slowest or SLOWEST
    V = [(i, x) for i, _j, x in views(plans)]
    for _i, x in V: x.pop("cover", None)
    C = [_clip(x, have) for _i, x in V]; secs = [float(x.get("secs") or 0) for _i, x in V]
    gap = [secs[k] if c is None else max(0.0, c["end"] - c["len"]) / c["speed"] for k, c in enumerate(C)]
    gap = [g if g > 0.05 else 0.0 for g in gap]; carried = [secs[k] - gap[k] if C[k] else 0.0 for k in range(len(V))]
    before, after, parts, lead, left = [0.0] * len(V), [0.0] * len(V), [[] for _ in V], [[] for _ in V], 0
    def blow(n): return any(f.get("blow") for f in _films(V[n][1]))      # ORDER 9: it is never slowed, and nothing is put before it that would move its second, while another way is left
    def unused(n): return max(0.0, (C[n]["len"] - C[n]["end"]) - (before[n] + after[n])) if C[n]["speed"] >= 1.0 - 1e-6 else 0.0      # seconds of it nobody has seen
    def spare(n): return unused(n) if blow(n) else max(0.0, (C[n]["len"] - C[n]["start"]) / slowest - carried[n] - before[n] - after[n])      # seconds it can fill when it plays slower
    def at(n, more): return min(1.0, (C[n]["len"] - C[n]["start"]) / max(1e-6, carried[n] + before[n] + after[n] + more))      # its speed with `more` seconds more
    k = 0
    while k < len(V):
        if not gap[k]: k += 1; continue
        run = [k]      # the seconds nothing carries, in one stretch: a view's own end and the standing views after it
        while run[-1] + 1 < len(V) and C[run[-1] + 1] is None and gap[run[-1] + 1]: run.append(run[-1] + 1)
        tail = C[run[0]] is not None      # the stretch begins with the end of a view whose own clip is used up: the view before may run on into that view's beginning
        P = run[0] - 1 if run[0] and C[run[0] - 1] is not None and C[run[0] - 1]["lends"] else None
        Q = run[-1] + 1 if run[-1] + 1 < len(V) and C[run[-1] + 1] is not None and C[run[-1] + 1]["lends"] else None
        D = sum(gap[n] for n in run); give = None; said = {N: C[N]["goes_on"] in (way, "both") for N, way in ((P, "after"), (Q, "before")) if N is not None and C[N].get("goes_on")}      # the judge saw the clip and read the words: that goes before the labels
        fits = lambda N: N is not None and (said[N] if N in said else all(_fit(V[n], V[N]) for n in run))
        if len(said) == 2 and said[P] != said[Q]:      # only one of the two goes on without a lie: where it can carry the time alone, the other is not asked
            N = P if said[P] else Q
            if not (tail and N == P) and max(unused(N), spare(N)) >= D - 1e-6: P, Q = (P, None) if N == P else (None, Q)
        for P, Q in [(a, b) for a in ((None, P) if P is not None and tail and blow(run[0]) else (P,)) for b in ((None, Q) if Q is not None and blow(Q) else (Q,))]:
            u = {N: unused(N) for N in (P, Q) if N is not None}; s = {N: spare(N) for N in (P, Q) if N is not None}
            if tail and P is not None: u[P], s[P] = min(u[P], gap[run[0]]), min(s[P], gap[run[0]])
            if fits(P) and u[P] >= D - 1e-6: give = D
            elif fits(Q) and u[Q] >= D - 1e-6: give = 0.0
            elif fits(P) and fits(Q) and u[P] + u[Q] >= D - 1e-6: give = u[P]
            elif s and sum(s.values()) >= D - 1e-6:      # folded in: the way that slows the clips least; one neighbour rather than two where that costs nothing
                ways = [(at(P, D), 2, D)] if s.get(P, 0.0) >= D - 1e-6 else []
                ways += [(at(Q, D), 1, 0.0)] if s.get(Q, 0.0) >= D - 1e-6 else []
                share_p = D * s.get(P, 0.0) / sum(s.values()); ways += [(min(at(P, share_p) if P is not None else 1.0, at(Q, D - share_p) if Q is not None else 1.0), 0, share_p)]
                give = max(ways, key=lambda w: (round(w[0], 3), w[1]))[2]
            if give is not None: break
        if give is None:
            n = next((n for n in (run[0], run[-1] + 1, run[0] - 1) if 0 <= n < len(V) and C[n] is not None and blow(n)), None)
            if n is None: left += len(run); k = run[-1] + 1; continue
            for f in _films(V[n][1]): f.pop("blow", None)      # no neighbour can lend: rather a slower blow than a picture that stands
            if gap[n]:
                slow = max(slowest, min(1.0, (C[n]["len"] - C[n]["start"]) / max(1e-6, secs[n])))
                for f in _films(V[n][1]): f["speed"] = round(slow, 4)
                C[n] = _clip(V[n][1], have); gap[n] = max(0.0, C[n]["end"] - C[n]["len"]) / C[n]["speed"]; gap[n] = gap[n] if gap[n] > 0.05 else 0.0; carried[n] = secs[n] - gap[n]
            continue
        rest = give
        for n in run:
            if tail and n == run[0]:
                to_p = give if give > 0.05 else 0.0
                if to_p: lead[n].append((P, to_p, True)); after[P] += to_p
                if gap[n] - to_p > 0.05 and Q is not None: parts[n].append((Q, gap[n] - to_p, False)); before[Q] += gap[n] - to_p
                rest = 0.0; continue
            to_p = min(rest, gap[n]) if P is not None else 0.0
            if to_p <= 0.05: to_p = 0.0
            rest -= to_p
            if to_p: parts[n].append((P, to_p, True)); after[P] += to_p
            if gap[n] - to_p > 0.05:
                if Q is None: parts[n].append((P, gap[n] - to_p, True)); after[P] += gap[n] - to_p
                else: parts[n].append((Q, gap[n] - to_p, False)); before[Q] += gap[n] - to_p
        k = run[-1] + 1
    speed = {n: min(1.0, max(slowest, (C[n]["len"] - C[n]["start"]) / max(1e-6, carried[n] + before[n] + after[n]))) for n in range(len(V)) if C[n] is not None and (before[n] or after[n])}
    seen_before, seen_after = [0.0] * len(V), [0.0] * len(V); got, led = [[] for _ in V], [[] for _ in V]
    for n in range(len(V)):      # in the order of the film: each clip goes on from the second it had reached
        for into, took in ((led, lead), (got, parts)):
            for N, t, is_after in took[n]:
                done = before[N] + carried[N] + seen_after[N] if is_after else seen_before[N]
                into[n].append(_part(V[N][1], t, C[N]["start"] + done * speed[N], speed[N], is_after))
                if is_after: seen_after[N] += t
                else: seen_before[N] += t
    for n, r in speed.items():      # the lending view itself: it begins where the seconds before it have ended
        begin = float((V[n][1].get("trim") or {}).get("skip") or 0)
        for f in _films(V[n][1]): f.update(skip=round((C[n]["start"] + before[n] * r) / r - max(0.0, begin - float(f.get("t0") or 0)), 4), speed=round(r, 4))
    for n, (_i, x) in enumerate(V):
        if got[n] or led[n]: x["cover"] = {"own": round(carried[n], 3), "lead": led[n], "parts": got[n]}
    return left


def covered(plan, secs=0.0):
    """A shot's plan as its segments are cut: a view told by its neighbours gives their parts (after its own seconds, where only its end is not carried); any other plan as it is. secs = the shot's own seconds."""
    if isinstance(plan, list): return [z for x in plan for y in [covered(x)] for z in (y if isinstance(y, list) else [y])]
    if isinstance(plan, dict) and plan.get("replay"):      # the deed's end seen once more, closer (_retime)
        secs = secs or float(plan.get("secs") or 0); first = secs - float(plan["replay"]["secs"])
        if first >= 0.05: return [{**{k: v for k, v in plan.items() if k not in ("replay", "bridge_out")}, "secs": round(first, 3)}, {**plan["replay"]["view"], "secs": round(secs - first, 3), **({"bridge_out": plan["bridge_out"]} if "bridge_out" in plan else {})}]
    c = plan.get("cover") if isinstance(plan, dict) else None
    if not c: return plan
    own = float(c.get("own") or 0); lead = [dict(q) for q in c.get("lead") or []]; parts = [dict(q) for q in c["parts"]]
    out = lead + ([{**{k: v for k, v in plan.items() if k not in ("cover", "bridge", "bridge_out")}, "secs": round(own, 3)}] if own > 0.05 else []) + parts
    if secs: out[-1]["secs"] = round(max(0.05, float(out[-1]["secs"]) + secs - sum(float(q["secs"]) for q in out)), 3)
    for k, at in (("bridge", 0), ("bridge_out", -1)):
        if k in plan: out[at] = {**out[at], k: plan[k]}
    return out if len(out) > 1 else out[0]


def _screen(script, v):
    """(the film's views laid with its clips, a finder): finder(second) = (the view's place, when it began, the clips on screen at that second)."""
    from whatifs import paintfilm as PF
    painted = script["painted"]; known = painted.get("alive") or {}; times = PF.shot_times(script, v)
    plans = copy.deepcopy(painted.get("plans") or []); V = list(views(plans)); lay(plans, known, shots=copy.deepcopy(painted.get("shots") or [])); cover(plans, known)
    def find(t):
        i = next((k for k, (a, b) in enumerate(times) if a <= t < b), len(times) - 1); start = times[i][0] if times else 0.0; at = None
        for n, (shot, _j, x) in enumerate(V):
            if shot == i and (at is None or start <= t): at, began = n, start
            if shot == i: start += float(x.get("secs") or 0)
        if at is None: return None, set()
        pieces = covered(V[at][2]); pieces = pieces if isinstance(pieces, list) else [pieces]; bad, end = set(), began
        for q in pieces:      # what is on screen at that second: its own clip, or the one beside it that runs on
            bad = {f["pic"] for f in _films(q)}; end += float(q.get("secs") or 0)
            if t < end: break
        return at, bad
    return V, find


def on_screen(script, v, second):
    """The clips on screen at this second."""
    return _screen(script, v)[1](second)[1]


def drop(script, v, seconds):
    """The view on screen at each of these seconds is never shown again (a fault seen in it, eyemend), nor the views right beside it that show the same clip: the moving views next to them tell their words
    (cover). False, and nothing changed, where there is no clip that could."""
    painted = script["painted"]; known = painted.get("alive") or {}; V, find = _screen(script, v)
    films = lambda x: {f["pic"] for f in _films(x)}
    out = set()
    for t in seconds:
        at, bad = find(t)
        if at is None: return False
        out.add(at)
        for step in (-1, 1):
            n = at + step
            while 0 <= n < len(V) and bad & films(V[n][2]): out.add(n); n += step
    flagged = copy.deepcopy(painted.get("plans") or []); W = list(views(flagged))
    for n in out: W[n][2]["grave"] = True
    lay(flagged, known, shots=copy.deepcopy(painted.get("shots") or []))
    if cover(flagged, known): return False
    for n, (_i, _j, x) in enumerate(views(painted["plans"])):
        if n in out: x["grave"] = True
    known["cut"] = True; _place(painted["plans"], known, painted.get("shots") or []); return True


def _place(plans, known, shots=()):
    """The clips into the plans, and after the last day what stands told by its neighbours; how many views move."""
    n = lay(plans, known, shots=shots)
    if known.get("cut"): cover(plans, known)
    if known.get("held"):      # what then still stands and was let pass (wayout.verdict): its own painting in hard cuts
        from whatifs import wayout as WO
        WO.hold(plans, known)
    return n


def untold(painted, known):
    """How many views would stand after all: no clip of their own and no neighbour that can carry them. Nothing is laid."""
    P = copy.deepcopy(painted.get("plans") or [])
    for _i, _j, x in views(P): x.pop("flow_was", None)
    lay(P, known or {}); return cover(P, known or {})


def simpler(x):
    """The simplest picture of the same deed: its place and the one who does it alone (the one shown in poses, else the largest); it is painted nearer (_nearer)."""
    q = copy.deepcopy(bare(x)); b = beings(q)
    if len(b) > 1:
        def big(L):
            try: return float(L.get("size") or 0)
            except (TypeError, ValueError): return 0.0
        doer = max(b, key=lambda L: (bool(L.get("poses")), big(L)))
        q["layers"] = [L for L in q["layers"] if L is doer or L not in b]
    return q


def _nearer(path, x):
    """A view's picture seen NEAR times nearer, on the one who does the deed."""
    import cv2
    im = cv2.imread(path); h, w = im.shape[:2]; cw, ch = int(w / NEAR), int(h / NEAR)
    at = next((q.get("at") for q in beings(x) if isinstance(q.get("at"), list) and len(q["at"]) == 2 and all(isinstance(z, (int, float)) for z in q["at"])), [0.5, 0.45])
    a, b = min(max(int(at[0] * w - cw / 2), 0), w - cw), min(max(int(at[1] * h - ch / 2), 0), h - ch)
    cv2.imwrite(path, cv2.resize(im[b:b + ch, a:a + cw], (w, h), interpolation=cv2.INTER_CUBIC))


def _other_view(p, script, wd, take, ask, known):
    """K46 (a): what still has no good clip is asked for ONCE more as another view of the same deed, nearer and with fewer people, inside the same money stops; nothing is bought for it."""
    from whatifs import comicfilm as CF
    if _off(p, take): return {}
    painted = script["painted"]; P = copy.deepcopy(painted.get("plans") or [])
    lay(P, known); names = {name_of(x) for _i, _j, x in views(P) if not moving(x)} - set(known.get("wrong") or {})      # a painting that shows other people than its scene is not moved in a nearer view either
    if p.get("alive_small"):
        from whatifs import wayout as WO
        if WO.of(painted): names &= set(WO.small(painted, known, script.get("lines") or []))
    if not names: return {}
    try:
        CF._pays(p, "the look at the other views of its standing pictures", looks_inr(1, isinstance(painted.get("flow"), dict)), "pictures")
        from whatifs import paintfilm as PF
        PF.fetch_fields(script, wd, p)      # a day that had no room for its look brought no painting down
        got = order(p, script, wd, take, ask, had=known, instead=names)
        return {k: v for k, v in got.items() if k in ("pics", "views", "ways", "judged")}
    except Exception as e:
        log(f"the other views of {p['id']} were not asked for ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"]); return {}


def _left(painted, known, mark="v", only=None):
    """Does a view still stand for which the machine can be asked in a way it was not asked before? Not for a painting that is not its scene's (lookfirst), nor for a scene refused in every way it can be told. mark = "o": of its nearer picture; only = these views alone."""
    from whatifs import lookfirst as LF
    P = copy.deepcopy(painted.get("plans") or []); lay(P, known); w = known.get("ways") or {}
    if w.get("by") != LF.sign(): w = {}
    return any(int(w.get(mark + hashlib.sha256(n.encode()).hexdigest()[:10], 0)) < WAYS for n in {name_of(x) for _i, _j, x in views(P) if not moving(x)} - set(known.get("wrong") or {}) if only is None or n in only)


def _brake(p, lot, no, whys, name="", paper=True):
    """THE BRAKE falls: too many of a film's first scenes were refused, each in two ways. What was refused stands in the log and on the paper; no further scene is ordered for this film while its orders are written as they are."""
    from whatifs import comicfilm as CF, lookfirst as LF
    why = f"{len(no)} of its first {len(lot)} moving scenes were refused, and no more are ordered"
    if name:      # a bought maker of MOVERS has a brake of its own: the machine and the makers behind it go on
        p.setdefault("alive_brakes", {})[name] = {"by": LF.sign(), "of": len(lot), "no": len(no), "why": why}; paper and CF._keep(p)      # paper = False: a Short, which is no paper of the comic films
        log(f"THE BRAKE of {name}: comic film {p['id']}: {why} from it: " + "; ".join(scrub(whys.get(k, "no reason given"))[:60] for k in no), "WARN", p["id"], public=f"THE BRAKE of {name}: comic film {p['id']}: {why} from it"); return why
    p["alive_brake"] = {"by": LF.sign(), "of": len(lot), "no": len(no), "why": why}; CF._keep(p)
    log(f"THE BRAKE: comic film {p['id']}: {why}: " + "; ".join(scrub(whys.get(j["key"], "no reason given"))[:60] for j in no), "WARN", p["id"], public=f"THE BRAKE: comic film {p['id']}: {why}"); return why


def _braked(p):
    """Does the brake hold this film ("" = no)? A change in how the orders are written lifts it."""
    from whatifs import lookfirst as LF
    b = p.get("alive_brake")
    if isinstance(b, dict) and b.get("by") == LF.sign(): return str(b.get("why"))
    if b: p.pop("brake_again", None)      # orders written otherwise begin their own count: what the old ones were refused says nothing of them
    p.pop("alive_brake", None); return ""


def _off(p, take=None):
    """Is the film machine passed over for this film: it is not on the list, its brake has fallen or its key is not here, while others are named in MOVERS? Named alone it is asked as ever."""
    from whatifs import freemotion as FM, movers as MV
    return MV.list_() != [MV.MODAL] and (MV.MODAL not in MV.list_() or bool(_braked(p)) or (take is None and not (ready() and FM._py())))



def _stopped(p):
    """The brake as the film feels it: it holds nothing while a bought maker of MOVERS that has not failed in this film can still be asked for what the machine left (wayout.makers). One that is listed and cannot be asked now (no key, its door shut) lifts nothing: the film takes its way out."""
    from whatifs import wayout as WO
    return "" if WO.makers(p) else _braked(p)


NO_LOOK = "no room for the one look at them"
NO_MONEY = ("no room in this month's machine money", "it had to wait after it had asked")      # order's and step's words for a purse that is empty now
def _rest_h(known, shut, silent=0):
    """The hours until a film's next ask. Long only where waiting brings something: the machine is shut to us, brought nothing home so many visits in a row (silent), or the month's money for it has no room now. A refused clip is asked for again at the next visit."""
    from whatifs import freemotion as FM
    if shut or silent > DAYS_MOST: return SHUT_REST_H
    if known.get("why") not in NO_MONEY: return ASK_REST_H
    try: return ASK_REST_H if known["why"] == NO_MONEY[0] and FM.credit_left() >= 1.0 else SHUT_REST_H      # the film's own purse is empty, not the month's: no day fills it
    except Exception: return SHUT_REST_H


def _open_row(p):
    """Does a row of this film stand open: an order whose job was killed, at its most until the meter tells (freemotion.settle_dead)?"""
    from whatifs import freemotion as FM
    try: return any(str(r.get("ep")) == str(p.get("id")) and r.get("state") == "open" for r in FM._rows())
    except Exception: return False


def _cell_left(p):
    """Has the film's own machine money (PAINT_ALIVE_USD, counted over every month and with what a killed job used) still room for one start and one scene?"""
    from whatifs import cloud_motion as CM, freemotion as FM
    return film_usd() - FM.spent_usd(p["id"]) >= scene_usd() + CM.takes_s([], False) * CM.RATE * 1.15


def own_mark():
    """Our own movement as it is written now (whatifs/ownmove.py, asked by paintalive.order through the list of movers), as a mark; "" = it does not stand, or the cell MOVERS does not name it."""
    try:
        from whatifs import movers as MV
        if not MV.own_stands(): return ""
        with open(MV._own().__file__, "rb") as f: return hashlib.sha256(f.read()).hexdigest()[:12]
    except Exception: return ""


def _makers_now(p, lacks):
    """The bought makers of MOVERS that can be asked for this film now and carry the `lacks` scenes it still needs under its own stop, beside what order keeps free (its pays): none is bought for a film they cannot finish."""
    try:
        from whatifs import comicfilm as CF, eyemend as EYE, flowplan as FP, movers as MV, onestart as ONE
        beside = ONE.short_left_inr(p) + EYE.aside_inr(p) + looks_inr(1, True) + _last_looks_inr(p.get("seconds"))
        return sorted(m for m in MV.able(p) if CF._fits(p, lacks * MV.inr(m) + beside, "pictures"))
    except Exception as e: log(f"whether another maker can finish {p.get('id')} was not read ({type(e).__name__}): it waits", "WARN", p.get("id")); return []


def way_back(p, new_month):
    """Can a film whose machine money went with a killed job (_killed) go on? By the machine where its cell has room again; by our own movement or by a bought maker of MOVERS, when that is new to it, or once a month where it was not enough before."""
    from whatifs import movers as MV
    was = p["alive_killed"] if isinstance(p.get("alive_killed"), dict) else {}; own = own_mark()
    try: left = not _open_row(p) and _cell_left(p)
    except Exception: left = False      # nobody could read what it has used: it stays where it is
    if left or own and (new_month or own != was.get("own", "")): return True
    by = _makers_now(p, int(was.get("lacks") or MV.scenes_least())); return bool(by and new_month or set(by) - set(was.get("by") or ()))


def _used_up(p):
    """Is its own machine money used up, and no killed job's row still open (it stands at its most until it is settled, freemotion.settle_dead)? What could not be read is not used up: it asks again."""
    try: return not _open_row(p) and not _cell_left(p)
    except Exception: return False


def _spent_out(p, known, real=True):
    """Is the film's OWN machine money used up (PAINT_ALIVE_USD, counted over every month), so that no day and no new month brings another clip? Or is the machine passed over, and every maker behind it has had all it may have of this film?
    For a film a killed job emptied that holds too where its visit had another reason and no clip came to be judged (real): our own movement was asked for it and brought nothing."""
    from whatifs import movers as MV, wayout as WO
    if known.get("why") != NO_MONEY[0] and (real or known.get("why") in (*NO_MONEY, NO_LOOK) or not _killed(p) or MV.paid(p)): return False      # a bought maker stands behind it: only order says when that one has nothing left to take either (NO_MONEY), not a visit without time or without a judge
    try:
        if known.get("why") == NO_MONEY[0] and p.get("makers_done") and not WO.makers(p) and not any(n not in p["makers_done"] for n in MV.paid(p)) and _off(p): return True      # one whose door is only shut now is waited for
    except Exception: return False      # what it has used could not be read: it asks again
    return _used_up(p)


def _killed(p):
    """Did a killed job of this film use machine money and bring nothing home for it?"""
    from whatifs import freemotion as FM
    try: return any(str(r.get("ep")) == str(p["id"]) and r.get("why") == FM.KILLED and float(r.get("usd") or 0) > 0 for r in FM._rows())
    except Exception: return True      # what cannot be read locks nothing


def _hold(p, why):
    """The film cannot go on until somebody mends its orders or its paintings: it waits with that reason, asks nothing and is not locked. After HELD_MOST_H it is laid aside, everything kept (comicfilm._waited_out)."""
    from whatifs.core import iso, now_utc
    if (p.get("alive_held") or {}).get("why") != why: p["alive_held"] = {"why": why, "since": iso(now_utc())}


def _enough(p, painted, known, lines=(), more=None, way=None):
    """Nothing in a finished film stands still (K46). While a view lacks its clip it is asked for again, visit by visit (_rest_h); after the last ask once more as another view of the same deed (more = that ask);
    what still stands is told by the moving view beside it (cover). A film with too few good clips for that stays private, and he is told: but only after DAYS_MOST real asks, visits in which clips came home and were judged.
    A silent or shut machine is no ask, the brake is none, and neither locks a film. way = a flowing film's way out (wayout.Way): it decides instead, and no film waits for a person or is made for nobody to see."""
    from whatifs import comicfilm as CF, shorts2 as SH
    from whatifs.core import iso, now_utc
    import datetime as dt
    if p.get("wrong_moved"): known.pop("wrong", None)      # an old note of the archive: they are moved by now
    s = share(painted["plans"], known); must = standing(painted, known, lines); real = bool(known.pop("judged", 0))
    if p.get("still") or (s >= 1.0 and not must): known["cut"] = True; p.pop("alive_held", None); return
    if shut := _shut(p, known):      # JOB K22: only he or the 1st opens the machine; affordable() begins no other film meanwhile
        CF._away(p, "machine", shut_line(shut), at_once=True)
    brake = _stopped(p); why = brake or known.get("why") or "too many clips were refused"
    p["alive_days"] = int(p.get("alive_days") or 0) + 1; asks = p["alive_asks"] = int(p.get("alive_asks") or 0) + real; p["alive_silent"] = 0 if real or brake else int(p.get("alive_silent") or 0) + 1
    def wait(text, h=ASK_REST_H): p.pop("alive_asked", None); p["after"] = iso(now_utc() + dt.timedelta(hours=h)); CF._keep(p); raise CF.Waits(text)
    if brake and not way: _hold(p, brake); wait(f"the brake: {brake}; it waits for a mend of its orders")
    def again():
        h = _rest_h(known, shut, p["alive_silent"])
        if h > ASK_REST_H and _open_row(p): h = ASK_REST_H      # a killed job's row is settled after some hours: the film is there when it is, for each rest holds every film
        wait(f"{1 - s:.0%} of its views do not move yet ({why}): the rest is asked for again " + (f"in {h:.0f} hours, when the machine may be open again" if h > ASK_REST_H else "at the next visit") + (f", ask {asks} of {DAYS_MOST}" if real else f"; no clip came to be judged, {asks} asks were made"), h)
    tried_ = asks      # how often clips of it were really judged
    if out_ := not brake and _spent_out(p, known, real): asks = p["alive_asks"] = max(asks, DAYS_MOST); why = known["why"] = "its own machine money is used up"      # this visit is its last: told by its neighbours where they can, else private with its card
    late = more and not p.get("other_asked") and SH.time_left_min() is not None and SH.time_left_min() < MINUTES      # its last ask needs an hour of its own
    def lost():      # its machine money went with a killed job, by no fault of its pictures, and no month brings it back: laid aside at once with all it has (comicfilm._waited_out), in nobody's place, until there is a way to go on (way_back); never locked, never given up
        p["alive_asks"] = tried_; real or p.pop("other_asked", None)      # an ask nobody made is not counted: the film that comes back has all its asks, and is not private after the first
        known.pop("cut", None); lacks = max(1, math.ceil((_n("MOVING_LEAST") - share(painted["plans"], known)) * sum(1 for _ in views(painted["plans"])) - 1e-9)); p["alive_killed"] = {"own": own_mark(), "by": _makers_now(p, lacks), "lacks": lacks}; _hold(p, why); wait(f"only {share(painted['plans'], known):.0%} of its views move and a killed job used its share ({why}): it waits with all it has")
    if way:
        try: return way.decide(known, asks, real, brake, out_, shut, late, wait, again, more)
        except CF.Unmoved:
            if not brake and _used_up(p) and _killed(p): lost()
            raise
    if not out_ and (asks if s < _n("MOVING_LEAST") else p["alive_days"]) <= DAYS_MOST and (late or _left(painted, known)): p.pop("alive_held", None); again()      # a film that moves enough waits for no more real asks: a shut machine holds it only so many visits
    if more and not shut and (not p.get("other_asked") or asks < DAYS_MOST):
        p["other_asked"] = True; CF._keep(p); got = more(known) or {}
        if got.pop("judged", 0) and not real: real = True; asks = p["alive_asks"] = asks + 1; tried_ += 1; p["alive_silent"] = 0
        known.update(got); s = share(painted["plans"], known)
    known["cut"] = True; left = untold(painted, known)
    if s >= _n("MOVING_LEAST") and not left: p.pop("alive_held", None); CF._keep(p); log(f"comic film {p['id']}: {s:.0%} of its views have a clip; the rest is told by the moving view beside it", "INFO", p["id"]); return
    if known.get("wrong") and not p.get("wrong_moved") and not out_:      # nobody paints them anew once the movement has begun, and no neighbour tells them: they are moved after all, by what is really seen in them. Before any hold and before the lock
        p["wrong_moved"] = True; known.pop("cut"); n = len(known.pop("wrong")); p.pop("alive_held", None); log(f"comic film {p['id']}: {n} paintings with other people than their scenes are moved as what is seen in them: no neighbour can tell them", "WARN", p["id"]); again()
    if asks < DAYS_MOST:      # not enough was asked to lock it
        known.pop("cut")
        if more and _left(painted, known, "o"): p.pop("alive_held", None); again()
        _hold(p, why); wait(f"only {s:.0%} of its views move and nothing more can be asked for them ({why}): it waits for a mend")
    if (out_ or _used_up(p)) and _killed(p): lost()
    from whatifs import lookfirst as LF
    p["still"], p["still_by"], p["still_sign"] = True, "clips", LF.sign(); p.pop("alive_held", None); CF._keep(p)      # still_sign: how its orders were written (comicfilm._unmoved)
    try:
        from whatifs import notify as NT
        NT.send("uploads_private", f"The film '{p.get('title') or p['id']}' is finished, but only {s:.0%} of its shots really move ({why}). It goes up private and stays private.", episode=p["id"], dedupe_key=f"uploads_private|still|{p['id']}")
    except Exception as e: log(f"the word about a film that stands still was not sent ({type(e).__name__})", "WARN", p["id"])


def _open_again(p, painted, known):
    """A film locked because too few of its views moved (_enough; before 1 January 2027 without its mark, after its last day) is open again when enough of them do now. One that is locked for a grave fault stays so (eyemend._private)."""
    old = "still_by" not in p and int(p.get("alive_days") or 0) > DAYS_MOST and not (p.get("eye") or {}).get("grave_days") and not (p.get("eye") or {}).get("drop")
    if not p.get("still") or not (p.get("still_by") == "clips" or old) or (s := share(painted.get("plans"), known)) < _n("MOVING_LEAST") or untold(painted, known): return
    from whatifs import comicfilm as CF
    p.pop("still"); p.pop("still_by", None); p.pop("still_sign", None); CF._keep(p); log(f"comic film {p['id']}: {s:.0%} of its views move now: it is no longer locked as one that stands still", "INFO", p["id"])


def shut_line(why, stand=False):
    """His one line about the shut film machine: the ended month's money opens by itself, a key only by his hand. stand = a bought maker of MOVERS carries the films meanwhile."""
    from whatifs import movers as MV
    if not MV.machine_needed(): return "Not all of this film's pictures could be made to move yet. It waits with all it has and is tried again by itself. Nothing for you to do."
    if stand: return "Modal, the machine that makes your films' pictures move, has no key that works. Another maker moves them until then, inside each film's own money. When you have a minute: make a new token on modal.com and save it on GitHub as the secrets MODAL_TOKEN_ID and MODAL_TOKEN_SECRET."
    if why == "credit": return "Modal's free money for this month is used up, so the machine that makes your films' pictures move is shut: no painted film is begun until the 1st. Nothing for you to do."
    return "Modal, the machine that makes your films' pictures move, has no key that works: make a new token on modal.com and save it on GitHub as the secrets MODAL_TOKEN_ID and MODAL_TOKEN_SECRET. No painted film is begun until it works."

def _shut(p, known):
    """"key", "refused" or "credit" = the film machine takes nothing from us (no key here, or its last answer for this film); "" = it works, or only its client did not install this time, or a bought maker of
    MOVERS stands behind it for this film: then nothing waits for the machine, and its key is told by comicfilm._shut_card."""
    from whatifs import freemotion as FM, movers as MV
    if MV.able(p): return ""      # one that is only named and cannot be asked now (no key, its door shut) hides nothing
    if known.get("why") == "the machine's key or its client is missing": return "" if all(os.environ.get(k) for k in FM.KEYS) else "key"
    try:
        last = [r for r in FM._rows() if str(r.get("ep")) == str(p.get("id"))]
        return str(last[-1]["why"]) if last and str(last[-1].get("why")) in ("refused", "credit") and not int(float(last[-1].get("used") or 0)) else ""
    except Exception as e: log(f"the film machine's record was not read ({type(e).__name__})", "WARN", p.get("id")); return ""


def _reach(p):
    """Can a maker of moving scenes be asked from here: the film machine, or a bought one of MOVERS?"""
    from whatifs import freemotion as FM, movers as MV
    return bool((ready() and (_alone() or FM._py())) or (not FAKE and MV.able(p)))


def told_again(p, script, v, wd):
    """A scene told again (flowplan.again) gets a clip of its own before the film is drawn again: without one its old clip plays and nobody sees the mend. Each new telling is ordered once."""
    painted = (script or {}).get("painted")
    if not isinstance(painted, dict) or not isinstance(painted.get("flow"), dict) or not isinstance(painted.get("alive"), dict): return
    have, asked = painted["alive"].get("views") or {}, list(p.get("told_asked") or ())
    new = [n for _i, _j, x in views(painted.get("plans")) if x.get("flow_was") and (n := name_of(x)) not in have and n not in asked]
    from whatifs import comicfilm as CF, eyemend as EYE, oldnew as ON
    if not new or not CF._fits(p, looks_inr(1, True) + ON.inr(len(new)) + EYE.aside_inr(p), "pictures"):      # with the comparison that decides which of the two stays (oldnew); never out of what is laid aside for the viewer's NO
        return ON.settle(p, script, v, wd, painted["alive"])      # no clip comes: the scene stands as it was, its sounds with it
    was = p.pop("alive_mended", None); step(p, script, v, wd)
    if p.get("alive_mended"): p["told_asked"] = asked + new
    if was: p["alive_mended"] = was
    else: p.pop("alive_mended", None)      # the check's own mend keeps its one order of new clips


HOMES = ("pics", "views", "great", "great_more", "refused", "ways", "lot", "sold", "sold_first", "wrong")


def _paid(p, had):
    """What an asking that broke off had already brought home: the archive holds a bought clip from the moment it came, so it is never forgotten and bought once more. An archive nobody can read now decides nothing."""
    from whatifs import comicfilm as CF, setfilm as SF
    try: kept = json.loads((SF._rows(p).get("alive") or {}).get("json") or "{}").get("alive") or {}
    except ValueError: kept = {}
    except Exception as e: raise CF.Waits(f"what its broken asking brought home could not be read ({type(e).__name__}): nothing is decided on it, the next run reads it")
    out = dict(had or {})
    for g in ("pics", "views", "bought"):      # joined: whichever of the two is the older loses nothing
        if kept.get(g): out[g] = {**(out.get(g) or {}), **kept[g]}
    out.update({k: max(int(out.get(k) or 0), int(kept[k])) for k in ("great", "great_more") if kept.get(k)})
    return {**out, **{k: kept[k] for k in ("refused", "ways", "lot", "sold", "sold_first") if kept.get(k)}}


def _again_standing(p, script, wd, take, ask, known):
    """K37: before the film is drawn the views that still stand are asked for once more, only they (what came home stays), inside the film's money stop."""
    from whatifs import comicfilm as CF, freemotion as FM, shorts2 as SH
    if p.get("alive_again") or share(script["painted"]["plans"], known) >= 1.0: return known
    from whatifs import flowplan as FP
    if any(FP.flows(x) for _i, _j, x in views(script["painted"]["plans"])): return known      # its refused scenes went twice in this visit already; the next one comes in two hours
    if take is None and not _reach(p): return known
    if SH.time_left_min() is not None and SH.time_left_min() < MINUTES: log(f"comic film {p['id']}: no time for a second try at its standing pictures", "WARN", p["id"]); return known
    try:
        CF._pays(p, "the second try at its standing pictures", looks_inr(1, isinstance(script["painted"].get("flow"), dict)), "pictures")
        p["alive_again"] = True; CF._keep(p)
        got = order(p, script, wd, take, ask, had=known)
        return {**{k: v for k, v in known.items() if k not in ("bought", "wrong")}, **{k: v for k, v in got.items() if k in HOMES or k == "why"}}      # what was bought has had its look
    except Exception as e:
        log(f"the standing pictures of {p['id']} could not be asked for again ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"]); return _paid(p, known) if p.get("alive_again") else known


def step(p, script, v, wd, take=None, ask=None):
    """Once a film, before its first segment is drawn: its paintings come alive. After that the clips it has are laid into its plans again (a mended shot has a new plan). True = the plans were changed."""
    from whatifs import comicfilm as CF, freemotion as FM, movers as MV, onestart as ONE, paintfilm as PF, setfilm as SF
    painted = (script or {}).get("painted")
    if not isinstance(painted, dict) or not painted.get("plans"): return False
    if take is None and on() and not FAKE and _alone():
        from whatifs import ownfilm as OF
        return OF.step(p, script, v, wd, ask)
    known = painted.get("alive")
    if not isinstance(known, dict):
        if p.get("alive_asked"):      # a job was killed on the way: nothing is asked again; what it had brought home already lies in the archive, with its own list
            try: known = json.loads((SF._rows(p).get("alive") or {}).get("json") or "{}").get("alive") or {"why": "its job was killed on the way"}
            except ValueError: known = {"why": "its job was killed on the way"}
            except Exception as e: raise CF.Waits(f"what its killed job brought home could not be read ({type(e).__name__}): nothing is decided on it, the next run reads it")
        elif not on() or (take is None and FAKE): return False
        elif take is None and not (all(os.environ.get(k) for k in FM.KEYS) and FM._py()) and not MV.able(p): known = {"why": "the machine's key or its client is missing"}
        elif any(k.startswith("pscene") for k in SF._rows(p)): known = {"why": "its pictures were being drawn already"}
        else:
            SF._clock(MINUTES); had = None
            if p.get("alive_days"):      # before anything can say no: the clips of an earlier day are never lost to it
                try: had = json.loads((SF._rows(p).get("alive") or {}).get("json") or "{}").get("alive"); had and _bring(p, wd, had)
                except Exception as e:      # a passing outage: nothing is asked or bought anew over what is paid
                    raise CF.Waits(f"the clips of its last ask did not come down ({type(e).__name__}): the next run fetches them")
                if had and not had.get("lot") and share(painted["plans"], {g: {n: c for n, c in (had.get(g) or {}).items() if not c.get("by")} for g in ("pics", "views")}) >= _n("MOVING_LEAST"): had["lot"] = True; p.pop("alive_brake", None)      # a film that moves this much has passed its first lot: asked before the brake was written. Only the machine's own clips say so, never another maker's
            brake = _stopped(p)
            try:
                if brake: raise CF.Held(brake)      # nothing is asked, nothing is paid
                CF._pays(p, "the look at its moving pictures", looks_inr(_lots(painted, had), isinstance(painted.get("flow"), dict)), "pictures")
                PF.fetch_fields(script, wd, p); p["alive_asked"] = True; CF._keep(p)      # its own mark and not CF._sent: a call that went out is asked twice there and then holds its film, this one may do neither
                known = ONE.held(p, script, v, wd, lambda: order(p, script, wd, take, ask, had=had), take)
            except CF.Held: known = {**(had or {}), "why": brake or NO_LOOK}
            except CF.Waits:
                if not p.get("alive_asked"): raise      # the month's own door, before anything was asked
                known = {**_paid(p, had), "why": "it had to wait after it had asked"}
            except Exception as e: known = {**(_paid(p, had) if p.get("alive_asked") else had or {}), "why": f"{type(e).__name__}: {scrub(e)[:80]}"}
        if take is not None or not FAKE:
            known = _again_standing(p, script, wd, take, ask, known)      # K37: the same views once more the same day; then K46 counts its days and asks for another view
            from whatifs import wayout as WO
            _enough(p, painted, known, script.get("lines") or [], lambda k: _other_view(p, script, wd, take, ask, k), WO.Way(p, script, wd, ask) if WO.of(painted) else None)
        painted["alive"] = known
    elif not p.get("alive_mended") and not _stopped(p) and (take is not None or (on() and _reach(p))) and share(painted["plans"], known) < float(known.get("share") or 0) - 1e-9:
        _bring(p, wd, known)      # before the one mend is marked: a passing outage leaves it for the next run
        try:      # a mend drew a shot anew and its old clip is not of that picture: once a film such shots get clips of their own
            SF._clock(MINUTES); PF.fetch_fields(script, wd, p); p["alive_mended"] = True; CF._keep(p)
            CF._pays(p, "the look at its mended moving pictures", looks_inr(1, isinstance(painted.get("flow"), dict)), "pictures")
            painted["alive"] = known = {**{k: v for k, v in known.items() if k != "bought"}, **{k: v for k, v in order(p, script, wd, take, ask, had=known).items() if k in HOMES}}
        except Exception as e: painted["alive"] = known = _paid(p, known); log(f"the mended shots of {p['id']} got no clip of their own ({type(e).__name__}): the painting is shown", "WARN", p["id"])
    if painted.get("told_was"):      # mend 7: a mended scene stays only where it is better than the one it stands for
        from whatifs import oldnew as ON
        ON.settle(p, script, v, wd, known, ask)
    _open_again(p, painted, known)
    before = json.dumps(painted["plans"], sort_keys=True, default=str); n = _place(painted["plans"], known, painted.get("shots") or []); all_ = sum(1 for _ in views(painted["plans"]))
    if known.get("said") is None:
        known["said"], known["share"] = n, share(painted["plans"], known); log(f"comic film {p['id']}: {n} of its {all_} views really move ({len(known.get('pics') or {})} paintings and {len(known.get('views') or {})} whole views came alive of {known.get('asked') or 0} asked" + (f"; {known['why']}" if known.get("why") else "") + ")", "INFO", p["id"])
    elif before == json.dumps(painted["plans"], sort_keys=True, default=str): return False
    PF._dump(p, script, wd); return True
