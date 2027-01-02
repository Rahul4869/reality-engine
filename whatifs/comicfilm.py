"""THE COMIC FILM'S ROAD (Job 74): an idea on tab Stories becomes a drawn comic story film of 8 to 11 minutes, one film at a time, over as many jobs as it needs; a finished film handed in by file goes up as it stands. See docs/CURRENT/SYSTEM.md."""
# Called by setfilm.due / setfilm.run (special --kind set), before the sets are asked. The order of one film: the oldest waiting idea is taken -> its script (comicwrite) -> its voices (storyvoice, in pieces) -> its clock
# -> its pictures (the places, the "picture" rows; the wide seller, the most used first) -> its scenes (comicshots.film) -> its sound and music -> its check (comiccheck, its mends) -> its cover, title and chapters
# -> its records -> the send. Every step is kept in his Drive (setfilm._store) before the next one is paid, so the next job on an empty disk goes on from there. Waits = the next job goes on; Held = one card, never again.
from __future__ import annotations
import shutil
import calendar, contextlib, datetime as dt, hashlib, json, math, os, re, subprocess, time

from whatifs.core import GoogleSignInDead, S, WAIT_D, WORK, _swallowed, channel_name, disk_full, iso, log, now_utc, our_fault, parse_iso, quiet, scrub, store, whole_words
from whatifs import badsecond as BAD, breath as BR
from whatifs import direction as DIR, setfilm as SF, setplan as SPL, storyshort as ST, whomoved as WM
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

DESK = "comicown"               # a paper the desk closed by hand (tools/paper_rows.py lays its rows)
IDEA, REC, PAPER, FORMAT = "comicidea", "comicrec", "comicfilm", "comic"      # kinds of rows on tab Stories (an idea, the short record, the film's paper); the format of its row on Specials
KIND = SF.KIND                  # its row on Specials is a long film's ("setfilm"), format "comic"
MARK = "SC"                     # its id begins so
SELLER = "pic_google_wide"      # the wide seller of the long films (setfilm.WideStandIn)
VOICE_FAR, VOICE_FLOOR = 6.5, (0.04, 0.06)      # job 117 lesson 3: a line this many robust spreads (1.4826 x the median distance) from its own speaker's median pitch or brightness is far off; the spread is never under these shares (pitch in octaves, brightness of its median) - found on synthetic voices (1 Jan 2027, 20 synthetic speakers of 8 lines, pitch 4 % and tilt apart: a line of their own stood at most 5.7 from the others, a line of another voice at least 7.5)
VOICE_LEAST_LINES = 3      # a speaker with fewer lines has no measure of his own
SECONDS = (480.0, 660.0)        # its voices, all of them: else it is held before any picture
OWN_LEAST_S = 400.0             # ... a paper of the desk may be shorter: its words are counted, and spoken at the pace of the films that win they need less time (27 Dec 2026)
VOICE_LEAST_S = 440.0           # 30 Dec 2026: a voice that is there and paid makes the film from here on: some seconds under SECONDS throw nothing away (what is told is still ordered for SECONDS)
TRIAL_LEAST_S = 60.0            # ... and a trial of the desk's (its paper says "trial": made, kept, never sent, counted nowhere) a minute
def length_of(p): return (TRIAL_LEAST_S if p.get("trial") else OWN_LEAST_S if p.get("desk") else min(SECONDS[0], VOICE_LEAST_S), SECONDS[1])
LENGTH_OFF = 0.05                 # JOB K17 C: a good film so much too short or too long is a film: the bounds refuse only what is further out
LONG_MOST_S = 750.0               # 2 Jan 2027: a voice that is paid and still longer, its pauses taken, is a film up to here while its money reaches (_longer_fits); nothing is ordered for it
def least_of(lo): return lo if lo == VOICE_LEAST_S else lo * (1 - LENGTH_OFF)      # the ruling: a paid voice counts from VOICE_LEAST_S, no share under it
VOICE_S = 50.0                  # so much is spoken in one piece (storyvoice.speak holds what runs over 59.5 s)
FPS, AT_ONCE = 30, 4            # frames a second; scenes drawn at a time (comicshots.film)
ROUNDS = 2                      # the check's mends: so many rounds at most, then its no stands
AGAINS = 2                      # after a no that stands (the check's or the door's): the shots are drawn again and both looks asked once more, so often a film at most
VOID_MOST = 3                   # K53: so often in a row a judge (the check or the door) may give no verdict; then code may still say no (_no_judge), and a film nobody watched is laid aside (K53b)
JOBS_MOST = 12                  # the jobs one film gets
ORDER_REST_H = 3.0              # after a job whose order is out: the next visit reads it
REST_H = 24.0                   # after a job that found no money for it
VOID_RESTS = (2.0, 6.0, 24.0)   # a judge without an answer is asked again after so long: after the first, the second and every later no-answer
MINUTES = {"script": 30, "voice": 15, "pictures": 15, "scenes": 40, "sound": 10, "check": 10, "cover": 10, "moments": 10}      # what the job must still have for the step: an ESTIMATE, no film was made yet
MOOD = {"warm": "TENDER", "cool": "MYSTERY", "candy": "PLAYFUL", "autumn": "TENDER", "night": "MYSTERY", "sea": "EPIC"}      # the palette's music (storysound's moods)
VOICES = ("MAN", "WOMAN", "HE", "SHE")      # the figures' voices (storysound.CAST), given in the order they first speak
CAST_VOICE = {"you": "HE", "hero": "HE", "nina": "SHE", "grubb": "MAN", "driver": "OLDWOMAN", "lady": "OLDWOMAN", "father": "OLDMAN", "brother": "MAN2", "girl": "CHILD", "doctor": "WOMAN", "hero_old": "OLDMAN", "mayor": "MAN3", "waiter": "MAN2", "barber": "MAN4", "gymman": "MAN5", "oldman": "OLDMAN", "firechief": "MAN", "nurse": "WOMAN", "referee": "MAN", "player": "MAN2", "player2": "MAN2", "teacher": "WOMAN", "mum": "WOMAN", "boy": "CHILD"}      # the lasting cast of our stage (whatifs/stage/people.js LOOKS): one voice each, in every film; of two with the same one the second speaker takes the next free of its kind
CAST_MORE = {"MAN2": "Caleb", "MAN3": "Eddie", "MAN4": "Callum", "MAN5": "Baxter", "MAN6": "Warren", "WOMAN2": "Maisie", "WOMAN3": "Talia"}      # voices of the cast beyond storysound.CAST (a name of eleven.LASTING), laid in while the film is spoken
SOUND_PEAK = 0.4                # a row's recording on the bed's scale (storysound.HIT_PEAK)
TALK_DUCK_DB, TALK_ATTACK_S, TALK_RELEASE_S = 3.0, 0.08, 0.25      # the bed under somebody talking: so much lower, reached in so long, and back in so long
VOICE_LIVES, BODY_SHARE = (150.0, 200.0, 4000.0, 5000.0), 1 / 3      # ... all of it where a voice lives (Hz, with soft edges), only this share of it (in dB) below and above, so the music keeps its body
LOW_DB = 12.0                   # a line is missed when the finished sound is so much quieter than its voice there, or not heard at all
COVERS = 2                      # two covers are laid; the first goes
COVER_DRAWS = 2                  # so often a cover is drawn before frames of the film serve
COVER_WAIT_H = 24                # a cover that cannot be read is waited for so long, then a new one is made out of the film
Held, Waits = SF.Held, SF.Waits
class DoorNo(Held): """The door's judge said no: its own card told him (publicdoor), so no second one is sent."""
class NotReady(DoorNo): """A paper that breaks the film's laws after its repairs: the next idea is taken, nobody is told."""
class WriterNo(Held): """The writer refuses this film for good after its voice was paid: it is set aside and the next one goes on."""
class GiveWay(Held): """A painted film whose pictures cannot be finished: its idea goes back on the list, the next one starts, he hears one line."""
class SafeWait(Waits): """Too many safe shots: the film waits, and nothing is bought for it meanwhile."""
class Unseen(Exception): """K53b: no judge could watch the finished film: it is laid aside (_lay_aside), never put up."""
class Unmoved(Exception): """Its scenes could not be made to move well enough, in every way there is (wayout): it is given up with that reason, everything paid for it kept (_given_up)."""
class Dear(Waits): """The film's own stop is in the way (a price rose, too few sheets fit): no month's money ever lifts it, so it is never held for money (_dear)."""
class Stuck(Held): """Given up for waiting or for killed jobs, not judged bad: its idea goes back on the list."""


# ------------------------------------------------------------------ the rows of tab Stories
def _js(r):
    try: d = json.loads(r.get("json") or "{}"); return d if isinstance(d, dict) else {}
    except (TypeError, ValueError): return {}

def ideas(now=None):
    """[(row, its json)] of the ideas that wait: one put first, his own, then the strongest by its judge's word (_strong), the oldest among equals; one that a paper names already is taken. One whose film gave way today waits for tomorrow."""
    named = {d.get("idea") for r, d in papers() if not str(r.get("short_id") or "").startswith(("broken", "gaveway", "anew"))}      # anew = a paper of the old method gave its idea back (K37)
    out = [(r, _js(r)) for r in ST.rows(IDEA)]; today = iso(now or now_utc())[:10]
    got = sorted([(r, d) for r, d in out if d.get("state") == "waiting" and r.get("id") not in named and str(d.get("title") or "").strip() and d.get("gave_way") != today and not (str(d.get("not_before") or "") > iso(now or now_utc())) and (not d.get("laid") or _its_turn_again(d, now or now_utc()))],
                 key=lambda x: str(x[0].get("ts") or ""))
    strong = _strong([d for _r, d in got]); return [x for _n, x in sorted(enumerate(got), key=lambda e: (_rank(e[1][1]), -strong[e[0]], e[0]))]

def _rank(d):
    """READ3 10: a hit's next idea or one given back (first, of no season) first; then his own; then the season's (wave: first, with its wish or fixed name); then the others."""
    season = bool(d.get("wave") or d.get("fixed"))
    return 0 if d.get("first") and not season else 1 if d.get("source") == "owner" else 2 if d.get("first") else 3

def _strong(ds):
    """1 Jan 2027: how strong each of these waiting ideas is: what its judge gave it ("best", 1 to 10), a point less for each weakness he named. A row filed before that word was kept stands in the middle of the others;
    one he gave no answer about never counts as good: it stands behind them. One whose film has paid things at home stands with the strongest: that money is never left lying behind a better title."""
    of = lambda d: float(d["best"]) - len(d.get("deepen") or ()) if isinstance(d.get("best"), (int, float)) else None
    known = sorted(v for d in ds if (v := of(d)) is not None); top, mid, low = (known[-1], known[len(known) // 2], known[0] - 1) if known else (0.0, 0.0, -1.0)
    return [top if d.get("kept") else v if (v := of(d)) is not None else low if d.get("unjudged") else mid for d in ds]

def _unwritten(now=None):
    """The waiting ideas that may be written ahead: one that keeps a film's paid things goes to the film itself (_revive)."""
    return [x for x in ideas(now) if not x[1].get("kept")]

BRAKE_AGAIN_MOST = 2      # so often a film the brake stopped comes back while the orders of its movement are written as they are: each return asks its scenes another way, and after that they have been asked in every way
def _brake_stands(x):
    """Was this paper stopped by the brake over its moving scenes, by orders written as they are written now?"""
    from whatifs import lookfirst as LF
    b = x.get("alive_brake"); return isinstance(b, dict) and b.get("by") == LF.sign()

def _unmoved(how, d):
    """True = nobody sees this film because its pictures did not move well enough: the brake stopped it, it stands still or could not be made of moving scenes. False = it moved and goes public.
    None = it says nothing of either: refused or given up for another reason, private for another one, or told by orders written otherwise since."""
    from whatifs import lookfirst as LF
    if how.startswith("none"):
        from whatifs import wayout as WO, ownfilm as OF
        return True if _brake_stands(d) or d.get("unmoved") == WO.sign() or (d.get("own_torn") and OF.TORN in how) else None      # job 115 (1): laid aside because our program left its scenes still
    if d.get("no_flow"): return True
    if d.get("still") and d.get("still_by") == "clips": return True if d.get("still_sign") == LF.sign() else None      # one without the sign was made before 1 January 2027, by none of today's orders, or is private for a grave fault
    return None if stays_private(d) else False

def _brake_row(P=None, now=None):
    """Did the last two films that say something of it both fail by how their pictures move (_unmoved)? Then every next film would be written, voiced and painted for the same end: one a week tries whether it goes again (room). One that goes public ends it."""
    done = sorted(((parse_iso(d.get("closed")) or parse_iso(r.get("ts")) or now or now_utc(), _unmoved(str(r.get("short_id")), d)) for r, d in (papers() if P is None else P) if str(r.get("short_id") or "").split(":")[0] in ("made", "none")), key=lambda x: x[0])
    return [m for _t, m in done if m is not None][-2:] == [True, True]

TORN_CARD = "pipeline_stop|torn_row"
def _torn_row(but=""):
    """Do two films stand whose scenes our own drawing did not make (ownfilm._whole)? Then it is no fault of theirs but of our program: every next film would be painted for the same end. No new one is begun and none ahead is painted; the two are drawn
    again for nothing, each once a day, and the first that comes whole ends it. but = a film that is whole just now."""
    return len({d.get("id") for r, d in papers() if d.get("own_torn") and d.get("id") != but and not str(r.get("short_id") or "").startswith(("made", "broken", "refused", "gaveway", "anew"))}) >= 2

def _torn_told(but=""):
    """The one card about it, which rings; it closes by itself."""
    from whatifs import notify as NT
    try:
        if not _torn_row(but=but): NT.close_key(TORN_CARD, "a film was drawn whole again")
        elif not any(r.get("dedupe_key") == TORN_CARD and not str(r.get("answer") or "").startswith("done:") for r in store().rows("Owner_Actions")):
            NT.send("pipeline_stop", "Two films in a row came out as still pictures: it is the program that moves our paintings, not the films. So that no money goes into paintings that would not move, no new long film is begun. Both films are drawn again by themselves, once a day, for nothing, "
                    "and the first one that moves ends this. Copy this message into a chat with a coding assistant.", tier="now", urgent=True, default="both films are drawn again once a day", dedupe_key=TORN_CARD)
    except Exception as x: log(f"the card about our own drawing was not sent: {scrub(x)[:120]}", "WARN")

ROW_CARD = "pipeline_stop|unmoved"
def _row_told(p):
    """After a film has ended: the one card about such a row, which rings; it closes by itself."""
    from whatifs import notify as NT
    try:
        if not _brake_row(): NT.close_key(ROW_CARD, "a film moved well again")
        elif not any(r.get("dedupe_key") == ROW_CARD and not str(r.get("answer") or "").startswith("done:") for r in store().rows("Owner_Actions")):      # once a row: not again after he has seen it, anew after it closed
            NT.send("pipeline_stop", "The last two long films do not go public: their pictures did not move well enough. So that no money goes into films nobody sees, only one new long film a week is begun now. "
                    "It ends by itself with the first one that goes public. If it is still so in two weeks, copy this message into a chat with a coding assistant.", tier="now", urgent=True, default="one new long film a week is still tried", episode=p["id"], dedupe_key=ROW_CARD)
    except Exception as x: log(f"the card about films that do not move was not sent: {scrub(x)[:120]}", "WARN")

def _its_turn_again(d, now):
    """K53: may the idea of a film laid aside (_lay_aside) be taken again: a film was made since, or a new month began? Not one the brake stopped each time it came back: it would hold the one place for a day and ask nothing new."""
    from whatifs import paintalive as PA, wayout as WO
    old = next((x for _r, x in papers() if d.get("kept") and x.get("id") == d["kept"]), {})
    t = parse_iso(d.get("laid")); later = not t or (now.year, now.month) > (t.year, t.month)
    if old.get("alive_killed"): return PA.way_back(old, later)      # its machine money went with a killed job: no film made since and no new month alone brings it on
    if old.get("own_torn") and t and (now - t).total_seconds() >= 24 * 3600: return True      # our own program draws it again, for nothing: once a day
    if old.get("unmoved"):      # given up in every way there is: only orders written otherwise or another maker bring it back, or one that could not be asked then and can now
        return old["unmoved"] != WO.sign() or bool(set(old.get("unmoved_shut") or ()) - set(WO.shut(old)))
    if int(old.get("brake_again") or 0) >= BRAKE_AGAIN_MOST and _brake_stands(old) and not WO.on(): return False      # with the way out on it comes back once more and takes it
    return later or any(str(r.get("short_id") or "").startswith("made") and (parse_iso(x.get("closed")) or t) > t for r, x in papers())

def _again_due(now):
    """(row, its json) of the idea whose film was laid aside and whose turn has come again, the longest aside first; else None."""
    if _torn_row(): return next(iter(sorted([(r, d) for r, d in ideas(now) if d.get("laid") and any(x.get("id") == d.get("kept") and x.get("own_torn") for _r, x in papers())], key=lambda x: x[1]["laid"])), None)      # our own drawing is broken: only what it broke is tried again
    P = papers(); have = {d.get("id") for _r, d in P}; lost = {d.get("id") for _r, d in P if d.get("alive_killed")}
    if first := sorted([(r, d) for r, d in ideas(now) if d.get("laid") and d.get("kept") in lost], key=lambda x: x[1]["laid"]): return first[0]      # a film a killed job stopped has its way back: before every other
    if _part2(_hit_next() or {}): return None      # job 113: the Part 2 of a film that runs stands ready: the viewers of its part 1 are here now, a film laid aside waits one film
    back = max((t for _r, d in P if (t := parse_iso(d.get("laid_back")))), default=None)      # between two of them another film is made: a new month must not stand them all in a row
    if back and (_line() or _ready() or _ordered() or _unwritten(now)) and not any(str(r.get("short_id") or "").startswith("made") and (parse_iso(d.get("closed")) or back) > back for r, d in P): return None
    return next(iter(sorted([(r, d) for r, d in ideas(now) if d.get("laid") and d.get("kept") in have], key=lambda x: x[1]["laid"])), None)

def papers(): return [(r, _js(r)) for r in ST.rows(PAPER)]
def open_most(): return max(1, S("COMIC_OPEN_MOST", int))      # so many films may be in the making at once; one job carries one of them a step, and one more where the first now only waits
def open_films():
    """The papers of the films in the making, the eldest first (by the day it was begun, else as the tab holds them). A paper written ahead and not yet begun is none."""
    P = [(str(d.get("begun") or r.get("ts") or ""), d) for r, d in papers() if not str(r.get("short_id") or "").strip() and d.get("step") not in AHEAD_STEPS]      # a film of a new idea has no "begun": its row's day
    return [d for _t, d in sorted(P, key=lambda x: x[0])]

def current():
    """The paper of the eldest film in the making (its id, idea, step, jobs), or None."""
    return next(iter(open_films()), None)

def asleep(p, now): return bool((after := parse_iso(p.get("after"))) and now < after)
def _gives_way(p, now, hours=None):
    """Does this film's rest leave a whole job to a younger one? It lasts until the next job can start at all (setfilm.GAP_H; hours = what this job has left), and it is no wait for money: what comes in is the elder's."""
    return asleep(p, now) and parse_iso(p["after"]) - now >= dt.timedelta(hours=SF.GAP_H if hours is None else hours) and p.get("holds") != "money"

def runnable(now, hours=None):
    """The film this job carries: the eldest that does not rest. A younger one only while every elder one gives way (_gives_way): none is ever kept waiting by it."""
    for p in open_films():
        if not asleep(p, now): return p
        if not _gives_way(p, now, hours): return None
    return None

def may_begin(now, hours=None):
    """May one more film be in the making beside those that are (room() asks the month, the week and the money)? Fewer than COMIC_OPEN_MOST, each of them gives way, and none rests for something of ours ("holds": money, a fault of
    our own, a full or silent Drive). And only one of the line whose directing is done: begun sooner it would be directed at the full price, and the month counts the half (governor.at_half)."""
    from whatifs import kit3d as KT
    if KT.shut(): log("comic films: no long film is begun: the 3D kit is off (KIT3D_ON) or not whole, and only 3D films are made (KIT_ONLY_ON)", "WARN"); return False
    P = open_films()
    return not P or len(P) < open_most() and all(_gives_way(p, now, hours) and not p.get("holds") for p in P) and _directed_next(now)

def _directed_next(now):
    """Is the film that would be begun now (begin) directed already, or is there no line of films ahead?"""
    from whatifs import flowplan as FP
    if not (S("PAINTED_ON", bool) and FP.on() and line_most(now)) or _owed() or _again_due(now): return True
    d = _hit_next() or _next_of(_line()); return bool(d) and d.get("step") in LINE_STEPS[LINE_STEPS.index(_line_goal()):]

LINE_STEPS = ("lined", "voiced", "directed", "painted")      # 1 Jan 2027, THE LINE AHEAD: a film whose turn is next: its place is fixed; its voice is bought; its scenes are directed; its pictures are painted (off: COMIC_PAINT_AHEAD_ON)
AHEAD_STEPS = ("writing", "ordered", "ready", "speaking", "spoken", *LINE_STEPS)      # a paper written ahead: being written, waiting for a half-price order (several may stand side by side), waiting for its film; the desk's own: its voices alone are bought, or lie ready

_AHEAD = set()      # K53: the waiting papers a write-ahead visit is writing on; a film's job (special.yml) may begin one in the same minute

def _taken(fid):
    """Is this waiting paper no longer the visit's to write: a film began it, or it was closed? Its row is read as the Sheet holds it now."""
    if fid not in _AHEAD: return False
    store().header(ST.TAB)      # a fresh read, not this job's kept copy
    r = next((r for r in ST.rows(PAPER) if r.get("id") == fid), None)
    return r is not None and (bool(str(r.get("short_id") or "").strip()) or _js(r).get("step") not in ("ready", "ordered", "writing"))

@contextlib.contextmanager
def _waiting(fid):
    had = fid in _AHEAD; _AHEAD.add(fid)
    try: yield
    finally:
        if not had: _AHEAD.discard(fid)

def _keep(p, now=None):
    from whatifs import models as M, voicefit as VFT, worse as WS
    if p.get("step") == "own" or _taken(p.get("id")): return      # K53: nothing is written over a film's paper; K92: an own Short borrows the films' voice and music and is no film: it leaves no paper
    if M.STOOD or VFT.HEARD: WS.take(p)      # K37: what a text call did by a worse way stays on the paper, whatever becomes of this job
    quiet(p.get("title"), p.get("next"), p.get("plan"), p.get("more_titles")); SPL._row(PAPER, p["id"], now, json=SPL._js(_record(p)))
def _record(p):
    from whatifs import unwatched as UNW
    p = UNW.name_steps(p)      # 31 Dec 2026 (F2): the steps the stand-in writer did
    return dict(p, step=_LINED[p["id"]][0]) if p.get("id") in _LINED else p      # a film of the line is never "in the making", whatever step the film's own code is at
LOOK = "comiclook"      # a look's answer, kept the moment it comes: a job that starts again asks nothing it already has

def look_kept(key):
    """The kept answer of one look, else None."""
    r = next((r for r in ST.rows(LOOK) if r.get("id") == key), None)
    return _js(r).get("answer") if r else None

def keep_look(key, answer):
    try:
        text = json.dumps({"answer": answer})
        if answer is not None and len(text) < 45000: SPL._row(LOOK, key, None, json=text)      # a Sheet's cell holds 50,000 letters
    except Exception as x: log(f"a look's answer was not kept ({scrub(x)[:120]})", "WARN")

def _kept_viewer(p, ask):
    def look(system, prompt, images, episode):
        key = f"{p['id']}|viewer|" + hashlib.sha256(json.dumps([system, prompt, images], default=str).encode()).hexdigest()[:24]
        got = look_kept(key)
        if got is None: got = ask(system, prompt, images, episode); keep_look(key, got)
        return got
    return look

def _close(p, how, now=None):
    p["closed"] = iso(now or now_utc()); SPL._row(PAPER, p["id"], now, short_id=str(how)[:200], json=SPL._js(_record(p)))
    try:
        from whatifs import firsttry as FT
        FT.record(p, now, ended=True)
    except Exception as e: log(f"comic film {p['id']}: its first-try row was not written ({scrub(e)[:120]})", "WARN", p["id"])

def method_off():
    """"" = a paper may be written and begun; else why not. While films are painted only a story told by the present law is written: PAINTED_ON needs TELLING_ON and TELL_KINDS_ON."""
    if not S("PAINTED_ON", bool): return ""
    off = [k for k in ("TELLING_ON", "TELL_KINDS_ON") if not S(k, bool)]
    return f"PAINTED_ON is TRUE and {' and '.join(off)} {'is' if len(off) == 1 else 'are'} FALSE: a painted film is written only from a story told by the present law" if off else ""

def _old_words(p):
    """Do the words kept of this paper come from the old spine method: an act written, no story told?"""
    wd = _wd(p); wk = os.path.join(wd, "write")
    try:
        if not os.path.isdir(wk) and "write" in SF._rows(p): SF._back(p, wd, only="write")
    except Exception as x: log(f"comic film {p['id']}: its kept words could not be read: {scrub(x)[:120]}", "WARN", p["id"])
    names = set(os.listdir(wk)) if os.path.isdir(wk) else set()
    return "act1.json" in names and not names & {"telling.json", "told_final.json", "told_act1.json"}

def old_paper(p):
    """Why a paper written ahead is not filmed while films are painted; "" = it may be. A film that is being made, the desk's paper and a stage film are never asked."""
    from whatifs import nextpaper as NP
    if not S("PAINTED_ON", bool) or p.get("desk") or p.get("step") not in ("ready", "ordered", "writing"): return ""
    if p["step"] == "ready": return "" if NP.good(p.get("told_by")) else "it was written by an older method or before the present law of telling"
    return "its words so far were written by the old method" if _old_words(p) else ""

def _give_back(p, why, now):
    """A paper of the old method at its turn: closed, and its idea waits again, first in line, to be written anew (write_ahead: on the free credit while one is open). Nothing of the old paper goes along."""
    try: _book_orders(p["id"])
    except Exception as x: log(f"comic film {p['id']}: its open orders were not booked: {scrub(x)[:120]}", "WARN", p["id"])
    _close(p, f"anew: {why}", now)
    row = next((r for r in ST.rows(IDEA) if r.get("id") == p.get("idea")), None)
    if row: SPL._row(IDEA, row["id"], now, json=SPL._js(dict({k: v for k, v in _js(row).items() if k != "kept"}, state="waiting", first=True)))
    log(f"comic film {p['id']}: {why}: its idea is written anew", "WARN", p["id"])

def _turn(papers_):
    """The first of these waiting papers that may be filmed; each older one before it gives its idea back."""
    for p in papers_:
        if not (why := old_paper(p)): return p
        _give_back(p, why, now_utc())
    return None

def begin(now, private=False):
    """A paid film that stopped for money comes first (_owed): nothing new is begun while it stands. Then the oldest paper written ahead is begun; else one that waits for an order (the film does not: make()
    writes it on at the full price); else the oldest waiting idea is taken: its paper is written first, then the idea says "taken". None = neither waits.
    private = a job that may send nothing public begins it: the paper says so from its first write (JOB K30 D: a job killed here leaves no film a later one would send public)."""
    from whatifs import governor as G
    from whatifs import kit3d as KT
    mark = {**({"kit_only": True} if KT.only() and KT.on() else {}), **({"private": True} if private else {}), **({"above": True} if begun(now) >= G.comic_month(now) > 0 else {})}      # above the month's number (room): written with the first line of its paper
    if KT.shut(): return None
    if w := _owed() or _again_due(now):      # K53: a film laid aside, its turn come again: taken before anything new is bought
        p = _revive(w, now)
        if not _first(p, now): return None
        if mark: p.update(mark); _keep(p, now)
        _take(w, now, p["id"]); return p
    if why := method_off(): log(f"comic films: no new film is begun: {why}", "WARN"); return None
    if _torn_row(): log("comic films: no new film is begun: two films stand whose scenes our own drawing did not make", "WARN"); return None
    r = _hit_next() or _next_of(_line()) or _turn(_far_first(_ready()))
    if r: r.update(step="voice", begun=iso(now), **mark); r.pop("line_no", None); r.pop("month", None); _keep(r, now); return r
    r = _turn(_ordered())
    if r: r.update(step="script", begun=iso(now), stock=True, **mark); r.pop("picked", None); _keep(r, now); return r
    while not _refused_row(now) and (w := [x for x in ideas(now) if not x[1].get("laid")]):      # a film laid aside is never written anew
        p = dict(_paper(w, now), **mark); _keep(p, now)
        if _first(p, now): _take(_its(w, p), now, p["id"]); return p
    return None

def _owed():
    """(row, its json) of the idea whose film stopped for money (_waited_out), else None. That film is finished before anything new is bought; a person lifts this by taking its idea off the list."""
    held = {d.get("id") for r, d in papers() if d.get("owed") and str(r.get("short_id") or "").startswith("none")}
    return next(((r, d) for r in ST.rows(IDEA) if (d := _js(r)).get("state") == "waiting" and d.get("kept") in held), None) if held else None

def _first(p, now):
    """Two jobs at once (a film, a paper written ahead) may take one idea: the row that stands first in the tab keeps it; this later one is closed before it pays anything, and names the idea no more."""
    if next((d["id"] for r, d in papers() if d.get("idea") == p["idea"] and not str(r.get("short_id") or "").strip()), p["id"]) == p["id"]: return True
    log(f"comic films: another job took the idea {p['idea']} first: this one leaves it"); _close(dict(p, idea=""), "broken: another job took its idea first", now); return False

def _its(w, p):
    """The idea the paper was written from: the pick (worlds, a sibling) need not be the oldest, and only the picked one is "taken"."""
    return next((x for x in w if x[0]["id"] == p["idea"]), w[0])

def _take(idea, now, film=""):
    SPL._row(IDEA, idea[0]["id"], now, json=SPL._js(dict(idea[1], state="taken")))
    if idea[1].get("viewer"):
        from whatifs import comicidea as CI
        CI.wish_used(idea[1]["viewer"], film, now)

def _open(step):
    return [d for r, d in sorted(papers(), key=lambda x: str(x[0].get("ts") or "")) if not str(r.get("short_id") or "").strip() and d.get("step") == step]

def _ready():
    """The papers written ahead that wait for their film, the best first (nextpaper.order, then the week's choice, monday.order); one a running film or the desk put first goes first, before it the Part 2 of our best film (_after_hit, job 113)."""
    from whatifs import monday as MON, nextpaper as NP
    return _after_hit(MON.order(NP.order(papers(), [(r, _js(r)) for r in ST.rows(IDEA)])))

def _hit_next():
    """A hit's next part whose paper stands goes before the other films of the line (Job 98): nothing of theirs is lost, they are next. A Part 2 before one the desk put first (job 113)."""
    return next((d for d in sorted(_line() + _ready(), key=lambda d: not _part2(d)) if (d.get("first") or _part2(d)) and not old_paper(d)), None)

def _part2(d):
    """Job 113: does this paper go on with a film of ours, for the viewers it has now?"""
    return bool((d.get("plan") or {}).get("goes_on"))

def _changed_at():
    """Job 113: the second (14 digits) the long films' cold start last changed what a paper is made of (longcold.PAPER_CHANGES); "" = no such change stands."""
    from whatifs import longcold as LC
    return re.sub(r"\D", "", str(LC.state().get("activated") or ""))[:14] if LC.now() in LC.PAPER_CHANGES else ""

def _fresh(d, at=None):
    """Job 113: was this paper written since that change (_changed_at)? Two films with the change are what it is judged by."""
    at = _changed_at() if at is None else at; m = re.match(MARK + r"(\d{14})", str(d.get("id") or ""))
    return bool(len(at) == 14 and m and m.group(1) >= at)

def _after_hit(line):
    """Job 113: the same papers, a Part 2 before all; one written since the last change of kind right behind those put first; the others as they came."""
    at = _changed_at(); line = sorted(line, key=lambda d: not _part2(d)); new = [d for d in line if not _part2(d) and not d.get("first") and _fresh(d, at)]; rest = [d for d in line if d not in new]
    n = max((i + 1 for i, d in enumerate(rest) if _part2(d) or d.get("first")), default=0)
    return rest[:n] + new + rest[n:]

# ------------------------------------------------------------------ 1 Jan 2027: THE LINE AHEAD. While one film moves, the next ones get their voice and their directing, by the film's own code (make), booked on their own film
_LINED = {}      # {film: [the step it has reached, the step it is to reach]} while this job makes a part of a film of the line
class Enough(Exception): """A film of the line has reached the step it was to reach: its making stops here until its turn."""

def _line():
    """The films whose turn is next, in their order."""
    return sorted((d for r, d in papers() if not str(r.get("short_id") or "").strip() and d.get("step") in LINE_STEPS), key=lambda d: (str(d.get("lined") or ""), str(d.get("id"))))

def _enough(p, step="", script=None):
    """Said by the film's own code (make, paintfilm.prepare) at the end of a part. It stops only a film of the line: at the step it was to reach, before a road that is not the painted one, and in any case ("") before anything after its paintings."""
    if (s := _LINED.get(p.get("id"))) is None: return
    s[0] = step or s[0]
    from whatifs import paintfilm as PF
    if not step or step == s[1] or script is not None and not PF.wanted(p, script): raise Enough(s[0])

def _world(d): return str((d.get("plan") or {}).get("world") or "").strip().lower()
def _worlds_before():
    """The worlds of the films already on their way, the nearest first: those of the line, the one in the making, those made. One that nobody will see (given up) is none of them."""
    got = sorted((str(d.get("begun") or r.get("ts") or ""), _world(d)) for r, d in papers() if _alive(r))
    return [_world(d) for d in reversed(_line())], [w for _t, w in reversed(got)]

def _far_first(P):
    """These waiting papers in their own order, but one of the world of the film right before it waits behind the others, and so does one of the world of the film before that (a lost film brings the two together)."""
    ahead, had = _worlds_before(); near = (ahead + had)[:2]
    from whatifs import samestory as SAME
    return SAME.order_papers(sorted(P, key=lambda d: 0 if not _world(d) or _world(d) not in near else 2 if _world(d) == near[0] else 1))      # K80: ... and one that runs like a film before it waits behind those that do not

def _next_of(P):
    """The first of these films of the line whose world is not that of the last film begun (a film lost between them brings two of one world together); all are: the first.
    2 Jan 2027: first asked of the last TWO begun: two are in the making at once (COMIC_OPEN_MOST), and the elder may come out after the younger (a week without the machine)."""
    had = _worlds_before()[1]
    return next((d for n in (2, 1) for d in P if not _world(d) or _world(d) not in had[:n]), P[0] if P else None)

def line_most(now):
    """So many films stand in the line: COMIC_LINE, more while a free Claude credit is open (COMIC_LINE_CREDIT): what directs them then costs nothing."""
    from whatifs.org import finance as FIN
    n = max(0, S("COMIC_LINE", int)); return max(n, S("COMIC_LINE_CREDIT", int)) if n and FIN.wide_open(now, "story") else n

def _line_goal(p=None, L=None):
    """How far a film of the line is taken: directed; with COMIC_PAINT_AHEAD_ON the next COMIC_LINE films of this month are painted too (p = this one; None = the next one), so that a long line never has its pictures bought all at once."""
    if not S("COMIC_PAINT_AHEAD_ON", bool): return "directed"
    return "painted" if p is None or p.get("id") in [d["id"] for d in (_line() if L is None else L) if not next_month(d)][:max(0, S("COMIC_LINE", int))] else "directed"

def in_line(fid):
    """Is a part of this film made ahead of its turn in this very job? Then nobody waits for it, and its looks have time for the half price."""
    return str(fid or "").split("|")[0] in _LINED

NEXT_STOP_H = 9.5      # so many hours before the free credit's last day begins nothing more is begun for the next month (9 January 2027, 20:00 in India)

def next_month(p, now=None):
    """Is this film of the line one of a month that has not begun? It is made ahead from what this month has left over; this month's count and money know nothing of it."""
    return str(p.get("month") or "") > (now or now_utc()).strftime("%Y-%m")

def _line_of_next(now, mine, theirs, most, goal):
    """Once every film this month carries stands at its goal (mine), one of NEXT month's first films (cell COMIC_LINE_NEXT), or None: its directing by the free Claude credit alone, its voice only from what this month has over (governor.next_month_holds).
    Only a paper that is finished and written to everything our films have taught so far, the strongest first."""
    from whatifs import comicwrite as CW, governor as G
    from whatifs.org import finance as FIN
    n, there = max(0, S("COMIC_LINE_NEXT", int)), lambda d: LINE_STEPS.index(d["step"]) >= LINE_STEPS.index(goal(d)) or bool(d.get("line_no"))
    if not n or len(mine) < most or not all(there(d) for d in mine[:max(0, most)]) or not FIN.wide_open(now, "story"): return None
    until = parse_iso(str(FIN.credit(now).get("until") or "")[:10] + "T00:00:00Z"); purse = G.purse_films(now)
    if not until or now >= until - dt.timedelta(hours=NEXT_STOP_H) or purse is not None and purse <= G.long_kept(now): return None
    pays = lambda: G.next_month_holds(voice_inr(ORDER_S[1], most=True), now)[0]
    for d in theirs:
        after = parse_iso(d.get("after"))
        if not there(d) and not (after and now < after) and (d["step"] != "lined" or pays()): return d
    if len(theirs) >= n or not pays(): return None
    ahead, had = _worlds_before(); near = [w for w in (ahead + had)[:1] if w]
    d = next((d for d in _far_first(_ready()) if not d.get("mending") and not old_paper(d) and _world(d) not in near and not CW.new_points(d.get("law"))), None)
    if d: d["month"] = (now.replace(day=1) + dt.timedelta(days=32)).strftime("%Y-%m")
    return d

def _line_next(now):
    """The film that gets its next part now, or None. Reading only. Never while a paid film waits for money, the money used is ahead of the days, or the month, fal's purse and the machine do not carry it beside every film before it (governor.films_now)."""
    from whatifs import comicwrite as CW, facts as FCT, flowplan as FP, governor as G, manage as MG
    if not (S("COMIC_ON", bool) and S("PAINTED_ON", bool) and FP.on()) or not (most := line_most(now)) or MG.paused() or S("CHANNEL_SHUT_AT") or method_off(): return None
    if _owed() or _voice_rest(now) or _budget_blocked(now) or _brake_row(None, now) or _torn_row() or FCT.held(now) or not G.long_first(): return None
    L = _line(); theirs = [d for d in L if next_month(d, now)]; L = [d for d in L if not next_month(d, now)]; month = G.films_now(now) - len(open_films()); most = min(most, month); goal = lambda d, mine=tuple(L): _line_goal(d, mine)
    for d in L[:max(0, most)]:
        after = parse_iso(d.get("after"))
        if LINE_STEPS.index(d["step"]) < LINE_STEPS.index(goal(d)) and not d.get("line_no") and not (after and now < after): return d
    if len(L) >= most: return _line_of_next(now, L, theirs, month, goal)
    due = _due_soon(now) and not L      # its own film would begin first: it is taken as it lies
    ahead, had = _worlds_before(); near = [w for w in (ahead + had)[:1] if w]
    return next((d for d in _far_first(_ready()) if not d.get("mending") and not old_paper(d) and _world(d) not in near and (due or d.get("own_mend") or not CW.new_points(d.get("law")))), None)      # one the writer still mends at half price joins later

def line_due(now=None):
    """Would a job of its own make a part of the line now? Only when every film in the making rests longer than two jobs are apart: none is ever kept waiting. Reading only, never raises."""
    now = now or now_utc()
    try:
        P = open_films()
        if _due(now) or S("PREFLIGHT_MAIL_DAY") == now.strftime("%Y-%m-%d") or not all(asleep(p, now) and parse_iso(p["after"]) - now >= dt.timedelta(hours=SF.GAP_H) for p in P): return False
        return _line_next(now) is not None
    except Exception as x: log(f"comic films: whether a film of the line is due was not read: {scrub(x)[:160]}", "WARN"); return False

ORDER_H, FILM_H = 24, 30      # the seller answers a half-price order within so many hours; a film takes so many from its first job to its last (a guess, until three are made)

def _turn_far(p, now):
    """Is this film of the line more than ORDER_H hours from its turn? Counted from below: the film in the making and each one before it as quick as the quickest of the last three made; or the week takes no more before then."""
    made = sorted((t, (t - b).total_seconds() / 3600) for r, d in papers() if str(r.get("short_id") or "").startswith("made") and (b := parse_iso(d.get("begun"))) and (t := parse_iso(d.get("closed"))))[-3:]
    one = min(h for _t, h in made) if len(made) == 3 else FILM_H; L = _line(); first = _hit_next() or _next_of(L) or {}
    k = 0 if first.get("id") == p["id"] else max(1, next((i for i, d in enumerate(L) if d["id"] == p["id"]), len(L))); cur = current(); at = parse_iso((cur or {}).get("begun"))
    left = max(0.0, one - (now - at).total_seconds() / 3600) if at else 0.0; then = now + dt.timedelta(hours=ORDER_H)
    if left + k * one >= ORDER_H: return True
    week = sum(1 for r, d in papers() if _alive(r) and (t := parse_iso(d.get("begun") or r.get("ts"))) and then - t < dt.timedelta(days=7))
    return not room(then) or week + k >= week_most(then)

def _credit_ends(now):
    """Is the open free credit in its last ORDER_H hours (counted as NEXT_STOP_H counts them)? An end that cannot be read counts as near."""
    from whatifs.org import finance as FIN
    until = parse_iso(str(FIN.credit(now).get("until") or "")[:10] + "T00:00:00Z"); return not until or now >= until - dt.timedelta(hours=ORDER_H)

def flow_order(p):
    """How Claude's answers to the scene director of this film are asked (flowplan.direct): None = directly, as ever. A film of the line, its turn more than a day away: ordered at half price under
    the writer's own switch (STORY_HALF_PRICE_ON), each read by this visit's one wait or a later visit. On a free credit too: half the price directs twice the films; only in its last day directly, for an order read later would be billed after it. Its turn is near or the switch is off while an order of it is out: that one is read, or stopped and read, and the rest asked directly."""
    from whatifs import comicwrite as CW, models as M, shorts2 as SH
    from whatifs.org import finance as FIN
    s = _LINED.get(p.get("id")); now = s[2] if s and len(s) > 2 else now_utc()
    may = bool(s) and CW.half_on() and not (FIN.wide_open(now, "story") and _credit_ends(now)) and _turn_far(p, now); mark = f"{p['id']}|flow"
    if not may and not any(str(r.get("key")).startswith(f"{M.LATER}{mark}|") and r.get("state") in M.LATER_LIVE for r in store().rows("Text_Batches")): return None
    had = M.WAITED["s"]
    def wait():
        left = SH.time_left_min(); return max(0.0, min(M.visit_wait_s() / 60 - (M.WAITED["s"] - had) / 60, float("inf") if left is None else left - LINE_JOB_MIN / 2))
    return {"slot": mark, "may": may, "wait": wait}

LINE_JOB_MIN = 30      # so many minutes a job must still have to begin a part of the line
def line_ahead(now=None):
    """The line of films ahead gets its next part (_line_part). While a free Claude credit is open one job takes part after part as long as its time lasts: the credit lapses on its last day, and a job does one thing every two hours. Never raises."""
    from whatifs import shorts2 as SH
    from whatifs.org import finance as FIN
    t0, now = time.monotonic(), now or now_utc(); first = got = _line_part(now)
    while got.get("ok") and SH.time_left_min() is not None and FIN.wide_open(now, "story"):
        got = _line_part(now + dt.timedelta(seconds=time.monotonic() - t0))
    return first

def _line_part(now=None):
    """One film of the line is taken as far as its goal: its voice, then its directing (then its paintings, off). The film's own code makes them (make), so its stop, the month's door, the pieces kept and the halves of a killed job are the same;
    what it costs stands on its own film. Whatever stops it stops only this: the film is begun at its turn from what is kept. Never raises."""
    from whatifs import governor as G, models as M, preflight as PRE, shorts2 as SH
    now = now or now_utc()
    from whatifs import kit3d as KT
    if KT.shut(): return {"ok": False, "skipped": "the 3D kit is off: nothing of the line is made"}
    try:
        left = SH.time_left_min(); p = _line_next(now) if left is None or left >= LINE_JOB_MIN else None
        if not p: return {"ok": False, "skipped": "nothing of the line is due"}
        if not PRE.drive_room(now) or (why := not current() and _unsound(now)): return {"ok": False, "skipped": "a check before it failed"}
        fid = p["id"]
        if p["step"] == "ready": p.update(step="lined", lined=iso(now)); _keep(p, now); log(f"comic film {fid}: it stands in the line ahead", "INFO", fid)
        p.pop("after", None); goal = _line_goal(p); _LINED[fid] = [p["step"], goal, now]; over = None
        try:
            if not G.film_holds(fid, rest_inr(p, "voice" if p.get("seconds") else "script")): raise Waits("money: another job holds the last of this month's money")
            make(p, os.path.join(WORK, fid), now)
        except Enough:
            if _LINED[fid][0] != goal: p["line_no"] = "its own road is not the painted one"
        except (Waits, M.BatchLater) as x:
            log(f"comic film {fid}: the line ahead waits: {scrub(x)[:200]}", "INFO", fid)
            if not parse_iso(p.get("after")) and not str(x).endswith("goes on from here"): p["after"] = iso(now + dt.timedelta(hours=REST_H if str(x).startswith("money") else ORDER_REST_H))
            (p.get("away") or {}).pop("painted", None)      # its days of waiting are counted from its own turn
        except GoogleSignInDead: raise
        except GiveWay as x: over = lambda why=scrub(x)[:160]: _give_way(p, why, now)      # what ends a film ends it here too: another takes its place in the line, no evening is lost
        except WriterNo as x: over = lambda why=scrub(x): _set_aside(p, why, now)
        except DoorNo as x: over = lambda why=f"none: {x}": _close(p, why, now)
        except Exception as x:      # too dear, or a fault of ours: its own turn decides on it, by the film's own rules
            p["line_no"] = f"{type(x).__name__}: {scrub(x)[:160]}"; log(f"comic film {fid}: nothing more is made of it ahead: {p['line_no']}", "WARN", fid)
            if not isinstance(x, Held): _swallowed(our_fault(x))
        finally: G.film_over(); reached = _LINED.pop(fid)[0]; p["step"] = reached
        if over: over(); return {"ok": False, "why": "it was given up before its turn", "id": fid}
        _keep(p, now); log(f"comic film {fid}: ahead of its turn it is {reached}, Rs {_spent(fid):.0f} on its own books", "INFO", fid)
        return {"ok": reached == goal, "did": "line", "id": fid, "step": reached}
    except GoogleSignInDead: raise
    except Exception as x: _swallowed(our_fault(x)); log(f"comic films: the line ahead broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200]}

def _ordered():
    """The papers that wait for a half-price order, a Part 2 first (job 113), then the oldest."""
    return sorted(_open("ordered"), key=lambda d: not _part2(d))

def _paper(w, now, ahead=False):
    """A new paper of the oldest waiting idea (w = ideas())."""
    from whatifs import comicidea as CI, monday as MON
    try:
        from whatifs import longcold as LC
        picked = LC.pick_idea(w, LC.now(begun=now))      # JOB K15: a sibling's place (door 4), another kind (door 1) - or the oldest waiting idea, as before
    except Exception: picked = w[0]
    if not ahead and (old := _revive(picked, now)): return old
    row, d = picked; free = CI.allowed(); d = dict(d, **{k: free[k][0] for k in free if not d.get(k)})      # an idea without its engine, palette, opening or ending (a hit's Part Two of a film with no paper) gets one the last films did not have
    try:
        from whatifs import worlds as WORLDS
        if WORLDS.on() and not d.get("world"): d = dict(d, world=WORLDS.of(d))      # an older row or his own: the world its title and wish spell, so its writer still gets the card
    except Exception: pass
    try:
        from whatifs import longcold as LC
        if (LC.now(begun=now) == "other_opening" or MON.turn()) and free.get("opening"): d = dict(d, opening=free["opening"][-1])      # door 2, second change: another kind of opening
    except Exception: pass
    nxt = w[1][1]["title"] if len(w) > 1 else ""; had = {r.get("id") for r, _d in papers()}; stem = fid = f"{MARK}{now:%Y%m%d%H%M%S}" + "9" * ahead; n = 0      # 9: a paper written ahead never bears the name of a film begun by another job in the same second
    while fid in had: n += 1; fid = f"{stem}{n}"      # two films begun in one second are two films
    trials = []
    try:
        from whatifs import lessons as LS
        trials = LS.assign_trials(fid, now=now)
    except Exception as e: log(f"comic film {fid}: trial lessons were not assigned: {scrub(e)[:100]}", "WARN")
    try:
        from whatifs import marketeye as ME
        trials = list(trials) + ME.assign_trial(fid, now=now)
    except Exception as e: log(f"comic film {fid}: the market look trial was not assigned: {scrub(e)[:100]}", "WARN")
    return {"id": fid, "idea": row["id"], "title": d["title"], "next": nxt, "step": "script", "jobs": 0, "rounds": 0, "wish_label": MON.label(d),      # Monday's choice orders the shelf by it
         **({"ahead": True} if ahead else {}),
         **({"first": True} if d.get("first") else {}),      # written ahead, a hit's sibling still goes before the older papers (_ready)
         **({"power_film": d["power"]} if "power" in d else {}),      # T1: what the idea step said, for the narrator's mark (breath.nature)
         **({"trial_lessons": trials} if trials else {}),
         **({"standin": ["idea"]} if d.get("standin") else {}),
          "plan": {**({"asked_by": d["asked_by"]} if d.get("viewer") and "asked_by" in d else {}), **{k: d.get(k) for k in ("title", "wish", "engine", "palette", "opening", "ending") + (("pitch",) if d.get("pitch") else ()) + (("promise",) if d.get("promise") else ()) + (("hit",) if d.get("hit") else ()) + tuple(k for k in ("goes_on", "sister") if d.get(k)) + tuple(k for k in ("own", "tell_kind", "deepen") if d.get(k)) + (("world", "form", "new_world") if d.get("world") else ()) + (("form",) if d.get("form") and not d.get("world") else ())}}}


def _revive(w, now):
    """The paper of an idea's earlier film that was given up for waiting, open again under its old id: its words, voice and pictures are found, none is bought twice, and what it cost still counts
    against its stop. None = the idea has none."""
    row, d = w; old = next((x for _r, x in papers() if x.get("id") == d.get("kept")), None) if d.get("kept") else None
    if old is None: return None
    if d.pop("laid", None): old["laid_back"] = iso(now)
    stands = _brake_stands(old)
    if old.pop("unmoved", None) or old.get("alive_killed"):      # told or made otherwise now: the whole way is open again; alive_days: by it its paid clips come down
        for k in ("anew", "other_asked", "alive_again", "makers_done", "unmoved_shut"): old.pop(k, None)
        old.update(alive_asks=0, alive_days=1)
    if old.pop("alive_brake", None): old["brake_again"] = int(old.get("brake_again") or 0) + 1 if stands else 0      # its next go asks the ways that are left ("ways" in its archive); alive_days stays: by it the paid clips are read back
    d.pop("kept")      # used up: the idea's row is written without it (_take), and only a new giving up for waiting names a paper again
    for k in ("closed", "stuck", "marks", "after", "ours", "pic_since", "pic_waited_h", "budget_sig", "idea_back", "owed", "over", "held_since", "alive_held", "alive_silent", "alive_killed", "void_looks", "void_doors"): old.pop(k, None)
    if f"{old.get('out')}@{_of(old)}" in (old.get("asked_again") or ()): old.pop("out")      # a call two killed jobs lost is asked anew, inside the same stop
    old.update(idea=row["id"], jobs=0, begun=iso(now), tries=int(old.get("tries") or 1) + 1)
    if old.get("step") in AHEAD_STEPS: old.update(step="script", stock=True); old.pop("picked", None)      # a paper written ahead: the film writes it on, from what is kept
    SPL._row(PAPER, old["id"], now, short_id="", json=SPL._js(old))
    log(f"comic film {old['id']}: its idea begins again with what was paid", "INFO", old["id"]); return old


# ------------------------------------------------------------------ the money
def _spent(fid):
    """Rupees on the books for this film (every row of its id, also those its makers wrote as "<id>|..."). A row written twice (the same cid: its answer was lost and it went again) counts once, as in core._spend_base (job 89)."""
    from whatifs.core import flush_costs
    flush_costs(); seen, n = set(), 0.0
    for r in store().rows("Cost_Log"):
        if str(r.get("episode_id") or "").split("|")[0] != fid or r.get("basis") == "summary": continue
        cid = str(r.get("cid") or "").strip()
        if cid and cid in seen: continue
        seen.add(cid) if cid else None; n += float(r.get("inr") or 0)
    return n

def picture_inr():
    """One picture of the wide seller at its most, at today's price (sellers.usd: the bound its money door keeps)."""
    from whatifs import sellers as SL
    return SL.usd(SELLER) * S("USD_INR", float)

def voice_inr(sec, cheap=False, most=False):
    """The voices of `sec` seconds on ElevenLabs v4, or on its cheaper turbo; most = with every re-take the cost model allows."""
    from whatifs import eleven as EL
    return EL.voice_inr(float(sec), EL.model_id("turbo" if cheap else "v4")) * ((1 + max(0, S("TTS_RETAKES", int))) if most else 1)

def look_inr(sec, most=False, own=False):
    """The comic check's own look at a film of `sec` seconds: its stills (first road only, or every road at most) and one watch of the whole film. Every step has two prices: a sum that looks
    ahead takes the watch at its usual (the default); own = the check's own gate, the watch with its whole room out."""
    from whatifs import comiccheck as CC
    return CC.stills_inr(first=not most) + CC.watch_inr(sec, usual=not (own or most))

def door_inr(sec, full=False, own=False):
    """The door's judge at a film of `sec` seconds: one watch when its bytes were already checked; full = both looks of the check when they differ. own = the door's own gate (its whole room
    out); else what a sum that looks ahead reckons."""
    from whatifs import comiccheck as CC
    return look_inr(sec, most=True) if full else CC.watch_inr(sec, usual=not own)

def _painted_counting(p=None):
    """Do the prices reckon a painted film: the cell PAINTED_ON, and this film has not taken the way back (its paper's painted_fallback)."""
    return bool(S("PAINTED_ON", bool)) and not (isinstance(p, dict) and p.get("painted_fallback"))

def half_picture_on(p=None):
    """True only when the half-price picture regime is on for this film's price looks: the cell PICTURE_HALF_PRICE_ON and the film's slot more than 30 hours away (sellers.picture_later_on)."""
    from whatifs import sellers as SL
    if not S("PICTURE_HALF_PRICE_ON", bool): return False
    if p is None: return False
    return bool(SL.picture_later_on(p))

def sheet_half(p=None, sheet=None):
    """What a painted sheet's price is taken at: 0.5 only while half_picture_on holds AND this sheet's painter takes a half-price order (sellers.goes_half), else 1.0."""
    from whatifs import paintbuy as PB, sellers as SL
    return 0.5 if half_picture_on(p) and SL.goes_half(PB.kind_of(sheet)) else 1.0

def _paint_add(lines, most=False):
    """paintplan's two asks (the sheets, the shots) at the mode of `lines`: their own lines where the one list carries them, else paintfilm's reckoning of the two asks."""
    by = {x["key"]: x for x in lines or ()}
    if "paint_sheets" in by or "paint_shots" in by:
        return round(float(by.get("paint_sheets", {}).get("inr") or 0) + float(by.get("paint_shots", {}).get("inr") or 0), 2)
    from whatifs import paintfilm as PF
    return PF.paint_asks_inr(most=most)

def _paint_delta(lines, most=False):
    """What a paid_steps sum gains and loses while painted films stand: paintplan's two asks in, the stage's shots and moments out (where the list carries them)."""
    by = {x["key"]: x for x in lines or ()}
    return round(_paint_add(lines, most) - float(by.get("writing_shots", {}).get("inr") or 0) - float(by.get("writing_moments", {}).get("inr") or 0), 2)

def writing_inr(no8=False, most=False, ahead=False):
    """The script: at its usual price (comicwrite's rupees of each step), or at its most (every call of every step at its own stop, comicwrite.most, with the law read whole). ahead = written ahead, its Claude steps at the batch half price (costguard's ahead figures); due at once every step at full price. Read from the one list (costguard.paid_steps): its writing lines, the moments step after the voices left out. While painted films stand: paintplan's two asks in place of the stage's shots (the moments step is never in this sum)."""
    from whatifs import comicwrite as CW, costguard as CG
    lines = CG.paid_steps("long", most=most, no8=no8, ahead=ahead)
    total = sum(x["inr"] for x in lines if x["key"].startswith("writing_") and x["key"] not in ("writing_plots", "writing_rooms", "writing_moments") and x["key"][8:] not in CW.MASTER_STEPS)      # a master is an addition on top: its own gate asks it
    if _painted_counting():
        from whatifs import kit3d as KT
        by = {x["key"]: x for x in lines}
        total = total - float(by.get("writing_shots", {}).get("inr") or 0) + (0.0 if KT.counts() else _paint_add(lines, most))      # the 3D paper stands on its own line (rest_inr, price_inr)
    return round(total, 2)

ORDER = ("script", "voice", "pictures", "check", "door")
ORDER_S = (500.0, 525.0)        # 28 Dec (desk): 525 at the top, never under 500: a painted film with its viewer and its mend check fits COMIC_FILM_MAX_INR.  # Job 80: the paper is ordered at so many seconds (comicwrite.order_s); before there is a voice the plan reckons with the top of it (the hold stays SECONDS)
PICTURES_LEAST = 10             # a cut for the money takes the pictures from COMIC_PICTURES_MOST down to so many, the places seen for the shortest time first (they are drawn flat)
SKINS_LEAST = 7                 # ... and the painted places of a stage film down to so many, the places seen for the shortest time first (they stay flat drawn); never fewer for a second plot
LOUD_LEAST = 2                  # the loud thumbnail pictures stand at least so many; the third is the cut that falls after the skins
SHEETS_LEAST = 10               # ... and a painted film's sheets down to so many, from PAINT_SHEETS_MAX: they stand where its pictures and painted places stood
CUTS = ("step 8 of the writer", "a painted place skin (the place seen least)", "a picture (the place seen least)", "the third loud thumbnail picture", "one mend round instead of two")      # the cuts, in their order; never the second look, never the cheaper voice, never under two loud pictures

def _credit_ep(p):
    """Is this paper written on the free Claude credit (its ep a wide id)? Then its writing counts as it always did: direct, never at the batch half price."""
    try:
        from whatifs.org import finance as FIN
        return str((p or {}).get("ep") or "").startswith(FIN.WIDE_PREFIX)
    except Exception: return str((p or {}).get("ep") or "").startswith("CRD")

def _ahead(p):
    """Is this paper written ahead on the month's money (its Claude steps through Message Batches at half price)? Said by _write (flags["ahead"] there); a paper still being written or waiting for its order is ahead, a film begun at once or on the credit is not."""
    if not isinstance(p, dict) or p.get("desk") or _credit_ep(p): return False
    if "ahead" in p: return bool(p["ahead"])
    return p.get("step") in AHEAD_STEPS and not p.get("stock")

def pictures_most(p):
    """The pictures this film buys at most: the cell, or fewer where the money cut them (flags["pictures"]). A film of our own stage buys none (comicwrite's own rooms or rows say which it is)."""
    from types import SimpleNamespace
    from whatifs import stagewrite as ST
    if ST.wanted(SimpleNamespace(dir=os.path.join(WORK, str(p.get("id") or "-"), "write"))): return 0
    n = S("COMIC_PICTURES_MOST", int); f = (p.get("flags") or {}).get("pictures"); return min(n, int(f)) if isinstance(f, int) and not isinstance(f, bool) else n

def skins_most(p):
    """The new painted skins this film buys at most: the cell, or fewer where the money cut them (flags["skins"]). A film that is not of the stage, a painted film, or skins off buys none."""
    if not S("PLACE_SKINS_ON", bool) or S("PAINTED_ON", bool) or pictures_most(p): return 0
    n = max(0, S("SKINS_FILM_MAX", int)); f = (p.get("flags") or {}).get("skins")
    return min(n, int(f)) if isinstance(f, int) and not isinstance(f, bool) else n

def _skin_unit_inr():
    """One new skin at its usual price: the wide picture and its one look (costguard's skins line)."""
    from whatifs import storyrun as STR
    return picture_inr() + STR.look_inr()

def _skins_left(p):
    """New skins still planned: the most this film buys less those already bought for it (skins.ensure keeps the count on the paper)."""
    bought = p.get("skins_bought")
    n = len(bought) if isinstance(bought, (list, tuple)) else int(bought) if isinstance(bought, int) and not isinstance(bought, bool) else 0
    return max(0, skins_most(p) - n)

def _loud_n(p):
    """The loud thumbnail pictures planned: three together, or two where the money cut the third (flags["loud"]); never under two, and none on a film that is not of the stage or with the loud cover off."""
    if not S("LOUD_COVER_ON", bool) or pictures_most(p): return 0
    f = (p.get("flags") or {}).get("loud")
    return max(LOUD_LEAST, min(3, int(f))) if isinstance(f, int) and not isinstance(f, bool) else 3

def _loud_ordered(p):
    """The loud pictures that are ordered (their second tries not counted): bought, paid by a killed job, or out as a half-price order."""
    got = {str(x) for x in list(p.get("loud_paid") or []) + list(p.get("loud_lost") or []) if str(x).startswith("loudcover") and not str(x).endswith("b")}
    if S("PICTURE_HALF_PRICE_ON", bool):
        from whatifs import sellers as SL
        got |= {f"loudcover{n}" for n in range(1, 6) if SL.pic_known(f"{p.get('id') or ''}|loud|loudcover{n}")}
    return got

def _loud_left_inr(p, least=False):
    """The loud covers still to come at their usual price: the ideas call (unless it is paid), the pictures not yet ordered (the ones being bought now are in their own gate, not here), and their one look together (unless it is done). Only a picture may come at half price; the ideas and the look never do. least = only the two pictures that must stand (the third is what falls first, so a gate before the loud covers reserves the two, not the third)."""
    if not _loud_n(p) or p.get("covers_done"): return 0.0      # after the covers step no thumbnail is ordered any more
    n = LOUD_LEAST if least else _loud_n(p)
    from whatifs import loudcover as LC, storyrun as STR
    done = _loud_ordered(p)
    if p.get("loud_ideas_lost") and not done: return 0.0      # no ideas, so no picture is ever ordered
    ideas = 0.0 if (p.get("loud_ideas") or p.get("loud_ideas_lost") or p.get("loud_asking") or done) else LC.IDEAS_INR      # (loud_asking: in its own gate now)
    pics_left = max(0, n - len(done) - int(p.get("loud_buying") or 0))
    look = 0.0 if p.get("loud_looked") else STR.look_inr()
    return ideas + pics_left * picture_inr() * (0.5 if half_picture_on(p) else 1.0) + look

def _left(p, after):
    """What is still to come after the step `after` ("" = all of it): (script, voice, pictures, looks). The looks: our own check (the second look: without it nothing is mended) and the door's
    judge (its one verdict, always); a mend round's look is asked when it comes."""
    i = ORDER.index(after) if after in ORDER else -1
    looks = (0 if p.get("door") or i >= 4 else 1) + (0 if p.get("verdict") or i >= 3 else 1)
    return i < 0, i < 1, max(0, int(p["pictures_left"]) if "pictures_left" in p else pictures_most(p)) if i < 2 else 0, looks

def _door_asked(p):
    """Was the door's look asked early for this cut of the film (eyemend: the stranger)? Then no sum keeps a second one for it."""
    return (p.get("eye") or {}).get("for_door") == _of(p)

def rest_inr(p, after):
    """THE STEPS STILL TO COME after the step `after`. Before the first paid call (after="") it is the plan at usual prices: the writing (half for its Claude steps written ahead, full due at
    once), the voices, the looks, the pictures, the painted places and the loud covers still planned, so the plan gate can cut what is optional. From the first paid call on (after="script",
    the writer's keep) the voices and the two looks that decide the film stand at their MOST, and at an optional thing's gate (the pictures/skins stage, the loud covers) the looks still to
    come stand at their most too, so no optional thing takes their room (while painted films stand: the painted sheets, not optional, stand with them until the pictures stage); at the voices' and the check's own gates their own most is the need, and the look after stands at usual there (its
    gate asks it at its most, and every optional gate before it reserves it at most)."""
    i = ORDER.index(after) if after in ORDER else -1; plan = i < 0
    w, v, n, looks = _left(p, after); f = p.get("flags") or {}; sec = float(p.get("seconds") or ORDER_S[1])
    check_left = 0 if p.get("verdict") or f.get("nosecond") or i >= 3 else 1; door_left = 0 if p.get("door") or i >= 4 or _door_asked(p) else 1
    check_part = check_left * look_inr(sec) + door_left * door_inr(sec)
    half = half_picture_on(p)
    pics = n * picture_inr() if (plan or i == 1) else 0.0
    from whatifs import kit3d as KT
    if KT.counts(p) and i < 2: pics = KT.usual_inr() if plan else KT.asks_most_inr()      # 2 Jan 2027: a film of our own 3D kit buys one paper and no painted page; until it is written the paper stands at its most, for no painter waits behind it
    elif _painted_counting(p) and i < 2:
        from whatifs import costguard as CG
        pics = next((float(x["inr"]) for x in CG.paid_steps("long", pictures=n, half=half) if x["key"] == "painted_sheets"), 0.0)
        if f.get("sheets"): from whatifs import paintplan as PP; pics *= min(1.0, f["sheets"] / max(1, PP._max()))      # the sheets the money still reckons with
    g = 0.5 if half else 1.0
    skins_part = (_skins_left(p) * _skin_unit_inr() if plan else 0.0) * g
    loud_part = _loud_left_inr(p, least=not (plan or (i == 3 and p.get("verdict"))))      # two are held after every step until both are ordered; the third is planned only before the script and after the check has passed
    return ((writing_inr(f.get("no8"), ahead=_ahead(p)) + _plot_inr(p) if w else 0.0)
            + (voice_inr(sec - float(p.get("silent") or 0), f.get("cheap"), most=not plan) if v else 0.0)
            + pics + skins_part + loud_part + check_part)

# Realistic token counts per painted comic paper step (measured from comicwrite prompts + typical outputs + realistic thinking tokens)
_REAL_WRITE_TOKENS = (
    ("promise", 1, "story_writer", 1200, 900, 1500), ("promise_pick", 1, "gem_pro", 1600, 300, 0),
    ("spine", 1, "story_writer", 5400, 1500, 3000), ("guess", 3, "gem_pro", 1400, 250, 0),
    ("strangers", 2, "gem_pro", 800, 250, 0), ("mend", 1, "story_writer", 6000, 1500, 2000),
    ("words", 3, "story_writer", 8800, 3900, 2500), ("weak", 1, "story_writer", 5900, 1100, 1500),
    ("readers", 2, "gem_pro", 3200, 900, 0), ("bored", 1, "story_writer", 5900, 1100, 1500),
    ("thumb_check", 1, "story_reader", 1800, 300, 500), ("laws", 1, "story_writer", 14000, 4900, 2000),
    ("retell_a", 1, "story_retell", 600, 300, 0), ("retell_b", 1, "story_retell", 600, 300, 0),
    ("retell_c", 1, "story_retell", 600, 300, 0), ("retell_judge", 1, "story_reader", 1600, 300, 500),
    ("retell_judge2", 1, "story_reader", 1600, 300, 500), ("retell_mend", 1, "story_writer", 4000, 900, 1000),
    ("retell_mend2", 1, "story_writer", 4000, 900, 1000), ("paint_sheets", 1, "story_reader", 5000, 3000, 1000),
    ("paint_shots", 1, "story_reader", 6000, 5000, 1500),
)

_REAL_TOLD_TOKENS = (("telling", 1, "story_writer", 3500, 2400, 14000), ("telling_reader", 1, "story_reader", 5800, 1500, 500), ("telling_mend", 1, "story_writer", 3500, 300, 2000), ("openings", 1, "story_writer", 1500, 400, 1600), ("openings_pick", 2, "story_reader", 900, 100, 1000))      # RULES 84: the told road's own steps

def realistic_writing_inr(ahead=False):
    """Realistic cost of writing one painted comic paper at live model prices (Claude steps at batch discount when ahead and half_on())."""
    from whatifs import comicwrite as CW
    fx = S("USD_INR", float); disc = CW.batch_disc() if (ahead and CW.half_on()) else 1.0; total = 0.0
    told = CW.painted_told()
    for step, n, role, it, ot, thk in _REAL_WRITE_TOKENS + (_REAL_TOLD_TOKENS if told else ()):
        if told and (step in CW.TOLD_OUT or step == "laws"): continue
        if step in ("promise", "promise_pick") and not S("PROMISE_ON", bool): continue
        if step == "guess" and not S("ENDING_GUESS_ON", bool): continue
        if step == "thumb_check" and not S("NO_DEAD_SECOND_ON", bool): continue
        if step.startswith("retell_") and not S("RETELL_ON", bool): continue
        if step.startswith("openings") and not S("OPENINGS_ON", bool): continue
        if step.startswith("paint_") and not S("PAINTED_ON", bool): continue
        roles = ["gem_pro", "story_reader", "gem_pro"] if step == "guess" else (["gem_pro", "story_reader"] if step in ("strangers", "readers") else [role] * n)
        for r in roles:
            prov, _ = CW.answers(r); pin, pout = CW._usd_m(r)
            total += ((it * pin + (ot + (thk if prov == "c" else 0)) * pout) / 1e6 * fx) * (disc if prov == "c" else 1.0)
    return round(total, 2)

def _budget_sig():
    return f"{S('COMIC_FILM_MAX_INR', float):.2f}|{S('PAINTED_ON', bool)}|{S('PICTURE_HALF_PRICE_ON', bool)}|{S('STORY_HALF_PRICE_ON', bool)}|{S('TTS_ENGINE')}"

BUDGET_REST_D = 7      # after a film given up for money, so long no new one is begun; then it is tried again (nothing waits for ever)

def _budget_blocked(now=None):
    sig = _budget_sig()
    done = sorted(((parse_iso(d.get("closed")) or parse_iso(r.get("ts")) or now_utc(), str(r.get("short_id") or ""), d) for r, d in papers() if str(r.get("short_id") or "").strip()), key=lambda x: x[0])
    if not done: return False
    _t, why, d = done[-1]
    return why.startswith("none: money") and d.get("budget_sig") == sig and (now or now_utc()) - _t < dt.timedelta(days=BUDGET_REST_D)

def _plot_inr(p):
    from whatifs import comicwrite as CW
    return CW.more_inr(CW.OWN_TRIES, ahead=_ahead(p)) if p.get("two") else 0.0

def _two_rest(p):
    """What a second plot asks of this film at usual prices: the writing with both plots (half for its Claude steps written ahead), the voices, the two looks, seven places and two loud pictures. The second plot is asked only when all of that still fits."""
    from whatifs import comicwrite as CW, loudcover as LC, storyrun as STR
    f = p.get("flags") or {}; sec = float(p.get("seconds") or ORDER_S[1])
    half = half_picture_on(p)
    g = 0.5 if half else 1.0
    w = writing_inr(f.get("no8"), ahead=_ahead(p)) + CW.more_inr(CW.OWN_TRIES, ahead=_ahead(p))
    skins = SKINS_LEAST * _skin_unit_inr() if skins_most(p) else 0.0
    pics = SKINS_LEAST * picture_inr() if pictures_most(p) else 0.0
    loud = LC.IDEAS_INR + LOUD_LEAST * picture_inr() * g + STR.look_inr() if _loud_n(p) else 0.0
    sheets = 0.0
    if S("PAINTED_ON", bool) and _painted_counting(p):
        from whatifs import costguard as CG
        sheets = next((float(x["inr"]) for x in CG.paid_steps("long", pictures=SKINS_LEAST, half=half) if x["key"] == "painted_sheets"), 0.0)
    return (w + voice_inr(sec - float(p.get("silent") or 0), f.get("cheap")) + look_inr(sec) + door_inr(sec)
            + skins * g + pics * g + loud + sheets)

def _two_month(p):
    """What the month is asked for a film with both plots: _two_rest with the places and pictures above their leasts as planned (the whole planned film, not only its minimums)."""
    extra = 0.0
    g = 0.5 if half_picture_on(p) else 1.0
    if skins_most(p): extra += max(0, skins_most(p) - SKINS_LEAST) * _skin_unit_inr() * g
    if pictures_most(p): extra += max(0, pictures_most(p) - SKINS_LEAST) * picture_inr() * g
    if _loud_n(p) > LOUD_LEAST: extra += picture_inr() * g
    return _two_rest(p) + extra

def _two_plots(p):
    """Item 1471: on the month's money too two plots compete and one is chosen blind, while the film's own most and the month have room for the second. Said once a film, before its first plot.
    The second plot is asked only when the writing with both plots, the voices, the two looks, two loud pictures and seven places still fit under the stop."""
    from whatifs import comicwrite as CW, governor as G
    if CW.painted_told(): return (1, 1)      # RULES 84: told first: the plot is read off the one telling
    if "two" not in p:
        p["two"] = bool(_had(p["id"]) + _two_rest(p) <= stop(p, "") + 1e-9 and G.extras_allowed(_two_month(p), kind="film", ref=p["id"])[0])
    return CW.OWN_TRIES if p["two"] else (1, 1)

def plan_inr(sec=None, no8=False, pictures=None):
    """{step: rupees} of a whole film at today's usual prices, as the plan before the script reckons it (sec = ORDER_S[1] when None). Its steps are read from the one list (costguard.paid_steps); the painted places and covers stand in the stop's price, not in this plan."""
    from whatifs import costguard as CG
    sec = float(sec or ORDER_S[1]); n = pictures_most({}) if pictures is None else pictures
    by = {x["key"]: x for x in CG.paid_steps("long", seconds=sec, pictures=n, no8=no8)}
    pics_line = by.get("pictures") or by.get("painted_sheets") or {"inr": 0.0}      # while painted sheets stand, their line carries the pictures step
    look = by["looks"]; check_us = float(look.get("check_inr", look["unit_inr"])); door_us = float(look.get("door_inr", look["unit_inr"]))
    out = {"writing": writing_inr(no8), "voices": by["voices"]["inr"], "pictures": pics_line["inr"], "second look": check_us, "door's look": door_us}
    return dict(out, all=round(sum(out.values()), 2))

def price_inr(p):
    """TODAY'S PRICE OF THE WHOLE FILM at its most, whatever is spent already, read from the one list (costguard.paid_steps): its writing and plots, its rooms, its voices, every picture it buys, its painted places and covers and every look of its check, each call at its own stop, at today's prices. While painted films stand: paintplan's two asks and the painted sheets, not the stage's shots, moments, skins or pictures; a film that took the way back keeps the stage's reckoning (its skins at their most in place of the sheets)."""
    from whatifs import costguard as CG, kit3d as KT
    f = p.get("flags") or {}; sec = float(p.get("seconds") or SECONDS[1]); n = int(p["pictures_all"] if "pictures_all" in p else pictures_most(p))
    lines = CG.paid_steps("long", most=True, ahead=_ahead(p), two_plots=bool(p.get("two")), seconds=sec, pictures=n, no8=f.get("no8"), kit=KT.counts(p), again=int(p.get("again") or 0), voice_cheap=bool(f.get("cheap")), silent_s=float(p.get("silent") or 0), half=half_picture_on(p))
    total = sum(x["inr"] for x in lines)
    if KT.counts(p): total -= sum(float(x["inr"]) for x in lines if x["key"] in ("writing_shots", "writing_moments"))      # its paper stands on its own line, and no painter is asked
    elif _painted_counting(p):
        total += _paint_delta(lines, most=True)
    elif S("PAINTED_ON", bool):
        by = {x["key"]: x for x in lines}
        total -= float(by.get("painted_sheets", {}).get("inr") or 0)
        if S("PLACE_SKINS_ON", bool):
            from whatifs import storyrun as STR
            total += 2 * max(0, S("SKINS_FILM_MAX", int)) * (picture_inr() + 2 * STR.look_inr())
    return round(total, 2)

def _out(fid):
    """What the open orders of this film may cost (tab Orders_Out): an order that a killed job left out is counted at its highest price until it is booked."""
    from whatifs import outbook as OB
    return (sum(OB._inr(r) for r in OB._open() if r.get("item") != OB.FILM and str(r.get("episode_id") or "").split("|")[0] == fid)
            + sum(OB._inr(r) for r in OB.open_pics() if str(r.get("episode_id") or "").split("|")[0] == fid))

def _had(fid): return _spent(fid) + _out(fid) - _shared(fid)

def _shared(fid):
    """What is taken off this film's spend before its stop is asked: its paid machine past its even share of the month's (paintalive.share_inr, kept on its paper), but never more than the earlier films
    of the SAME month left unused, both of their own shares (they had the free dollars) and of their own stops; past that it is this film's own money, as are its scenes asked a second time.
    What later films took of that is added back to the earlier ones, so all the month's films together never cost more than their count times their stop. Unread books: nothing is taken off."""
    from whatifs import governor as G
    try:
        all_ = [(str(d.get("id")), str(d.get("begun") or r.get("ts") or ""), d) for r, d in papers()]
        mine = next((x for x in all_ if x[0] == str(fid)), None)
        if not mine: return 0.0
        month = sorted((x for x in all_ if x[1][:7] == mine[1][:7]), key=lambda x: (x[1], x[0]))
        if not any(d.get("machine_share_inr") is not None for _i, _t, d in month) or G.costs_unread(): return 0.0
        cap = cap_inr(); spare_share = spare_stop = 0.0; rows = []      # [(id, spent, taken off)]
        for i, _t, d in month:
            spent = _spent(i) + _out(i); booked = machine_inr(i); share = d.get("machine_share_inr"); off = 0.0
            if share is not None:
                first = d.get("machine_first_inr"); asked = min(booked, float(first) if first is not None else _one_asking_inr())      # the second asking of its scenes is its own money
                if asked > float(share): off = max(0.0, min(asked - float(share), spare_share, spare_stop)); spare_share -= off
                else: spare_share += max(0.0, float(share) - booked)
            spare_stop += cap - spent      # what it left under its own stop (less than nothing: what it took of the earlier ones')
            rows.append((i, spent, off))
        k = next(n for n, x in enumerate(rows) if x[0] == str(fid))
        last = max((n for n, x in enumerate(rows) if x[2] > 0), default=-1)      # up to the last film that took anything
        over = sum(x[1] - cap for x in rows[:last + 1] if x[0] != str(fid)) if k < last else 0.0
        return rows[k][2] - max(0.0, over)
    except Exception as e:
        log(f"what the month's earlier films left of the machine was not read ({type(e).__name__}): nothing is taken off this film", "WARN", fid); return 0.0

def machine_inr(fid):
    """The paid machine on the books for this film, in rupees."""
    return sum(float(r.get("inr") or 0) for r in store().rows("Cost_Log") if r.get("item") == "rented_machine" and r.get("basis") != "summary" and str(r.get("episode_id") or "").split("|")[0] == fid)

def _one_asking_inr():
    """The most one asking of a flowing film's scenes costs of the machine, in rupees."""
    from whatifs import paintalive as PA
    return PA.FILM_USD * S("USD_INR", float)

OWN_STOP_INR = 1050.0      # what a film may cost at most while our own movement makes it, whatever more the cell COMIC_FILM_MAX_INR allows: such a film and its three Shorts cost about Rs 800, and its dearest sum at the scene director's gate is Rs 1,004 (2 Jan 2027); under that the stronger director would give way, far over it nothing stops a film that runs away
def cap_inr():
    """The most rupees one long film may take: the cell COMIC_FILM_MAX_INR; with our own movement never more than OWN_STOP_INR. It only ever tightens the cell."""
    from whatifs import paintalive as PA
    cell = S("COMIC_FILM_MAX_INR", float); return min(cell, OWN_STOP_INR) if PA.own_only() else cell

def stop(p, after=""): return min(price_inr(p), cap_inr())

def _cuts(p, after):
    """The cuts the money may still make before the step `after`, in their fixed order, each one step: step 8 (before the script), then a painted place at a time down to SKINS_LEAST (the places
    seen least first: skins are bought most-seconds first, so what falls is what is seen least) and a picture at a time down to PICTURES_LEAST, then the third loud thumbnail picture (never
    under LOUD_LEAST). One mend round instead of two is decided at the check (mend_rounds)."""
    i = ORDER.index(after) if after in ORDER else -1; f = p.get("flags") or {}; out = []
    if i < 0 and not f.get("no8"): out.append(("no8", True))
    if i < 0 and skins_most(p) > SKINS_LEAST: out += [("skins", n) for n in range(skins_most(p) - 1, SKINS_LEAST - 1, -1)]
    if i < 2 and "pictures_left" not in p:
        from whatifs import paintplan as PP
        from whatifs import kit3d as KT
        if KT.counts(p): pass      # no page to leave out: its pictures cost no money
        elif _painted_counting(p): out += [("sheets", n) for n in range((f.get("sheets") or PP._max()) - 1, SHEETS_LEAST - 1, -1)]      # a painted film buys no pictures: its sheets fall in their place
        else: out += [("pictures", n) for n in range(pictures_most(p) - 1, PICTURES_LEAST - 1, -1)]
    if (i < 0 or (i == 3 and p.get("verdict"))) and _loud_n(p) > LOUD_LEAST: out.append(("loud", LOUD_LEAST))
    return out

def _fits(p, need, after):
    """Does the call fit: spent + open orders + the most this call can cost + the steps and looks still to come <= the stop."""
    n = need(p) if callable(need) else float(need); return _had(p["id"]) + n + rest_inr(p, after) <= stop(p, after) + 1e-9

def _left_out(p, name, say=True):
    """An addition on top that the film's money left out: named once in the paper (and from there on the film's record, "left_out"), so the weekly decision check does not call it in name only."""
    out = p.setdefault("left_out", [])
    if name in out: return
    out.append(name)
    if say: log(f"comic film {p['id']}: for its money the {name} is left out", "INFO", p["id"])
    _keep(p)

def _optional(p, name, need, after, reserve=0.0):
    """AN ADDITION ON TOP yields first and never holds a film: it asks for its rupees plus what the steps after it still need at their most; no room = left out, one log line."""
    from whatifs import eyemend as EYE
    if name != "viewer's mend": reserve += EYE.aside_inr(p)      # JOB K17 B: what his NO may cost is laid aside first
    if _fits(p, need + reserve, after): return True
    _left_out(p, name); return False

def _masters_wait(p):
    """May the craft masters wait at half price: the writer's half price is on and the film's pictures may wait (its slot is more than 30 h away)."""
    from whatifs import comicwrite as CW, sellers as SL
    return bool(CW.half_on() and SL.picture_later_on(p) and SL._slot_far(p))

VIEWER_USUAL_INR = 6.0      # three looks at about Rs 2 (the desk, 28 Dec); the viewer's own gate asks the most


def viewer_usual():
    """The usual rupees of the viewer's looks: the mean of the last three real films that made the viewer step, else the guess."""
    from whatifs import realprice, viewer as VW
    return realprice.usual("viewer", VIEWER_USUAL_INR if VW.sheets_on() else VIEWER_USUAL_INR / 3)      # RULES 24: while V1 keeps the sheet looks silent, only the strips are held

def _redraw_room(p, sec, painted):
    """The misfit redraw, the first addition to yield: its shots asked again, the door's full look in place of one watch (the bytes change), and the third loud cover kept."""
    from whatifs import paintfilm as PF, paintplan as PP
    need = look_inr(sec) - door_inr(sec)      # the coming check at its usual price
    if painted: need += PF._ask_most(PP.SHOTS_STEP, ())
    third = picture_inr() * (0.5 if half_picture_on(p) else 1.0) if _loud_n(p) > LOUD_LEAST and len(p.get("loud_paid") or []) <= LOUD_LEAST else 0.0
    return _optional(p, "misfit redraw", need, "check", third)

def drawn_later_inr(p, sec):
    """What comes after the shots are asked, at its usual price: the sound master, the viewer's looks, the beside-hit look, the check, then covers and
    the door. No mend round: that one takes what is then left."""
    from whatifs import besidehit as BH, comicwrite as CW, loudcover as LC, masters as MA, viewer as VW
    later = CW.inr(CW.usual("master_sound")) * (0.5 if _masters_wait(p) else 1.0) if MA.on() else 0.0
    if VW.on() and not p.get("viewer_done"): later += viewer_usual()
    from whatifs import eyemend as EYE
    later += EYE.usual_inr(p, sec)
    later += BH.still_inr(p)
    ideas = LC.IDEAS_INR if not _loud_n(p) and LC.on() and not p.get("loud_ideas") else 0.0      # with loud covers planned, rest_inr holds the ideas call
    return later + look_inr(sec) + rest_inr(p, "check") + ideas

def _master_room(p, step, sec):
    """One craft master (under Rs 10, made before the drawing): what is paid, its own most and every later step (_painter_rest: the sheet ask as its own gate will ask it, both loud thumbnails held) stand under the stop; no mend's reserve. Light yields before acting (acting does not count it); the sound ask is never left out."""
    if step == "master_sound": return True
    from whatifs import comicwrite as CW
    wait = 0.5 if _masters_wait(p) else 1.0
    usual = lambda k: CW.inr(CW.usual(k)) * wait
    later = _painter_rest(p, sec, eye=False, gate=True)      # the stranger's second look yields before a master does (M14); the sheet ask's own gate sum (S1 14)
    if step == "master_light": later += usual("master_acting")
    if _had(p["id"]) + CW.inr(CW.usual(step)) + later <= stop(p) + 1e-9: return True
    _left_out(p, step.replace("master_", "") + " master"); return False

def door_least_inr(sec):
    """The least the door's look can be asked for (its smallest room), never under its usual price: two loud thumbnails must not leave the door less."""
    from whatifs import comiccheck as CC
    return max(door_inr(sec), CC._watch_room_cost(CC.ROOM_MIN_TOK, sec))

def _painter_rest(p, sec, eye=True, gate=False):
    """From the sheet ask on, both loud thumbnails held: the larger of the two sums that ask must pass (everything at usual, and the ask at its most beside what may never fall)."""
    from whatifs import costguard as CG, paintfilm as PF, paintplan as PP
    from whatifs import eyemend as EYE, kit3d as KT
    if KT.counts(p): return max(KT.usual_inr() + drawn_later_inr(p, sec) - (0.0 if eye else EYE.usual_inr(p, sec)), KT.asks_most_inr() + PF._never_falls(p, sec) + door_least_inr(sec) - door_inr(sec))      # the 3D paper in the place of the painter's asks and pages
    wait = 0.5 if _masters_wait(p) else 1.0
    sheets = next((float(x["inr"]) for x in CG.paid_steps("long", seconds=sec, pictures=pictures_most(p), half=half_picture_on(p)) if x["key"] == "painted_sheets"), 0.0)
    from whatifs import scenedirector as SD, supervisor as SUP
    body = sheets + PF.shot_parts() * PF.ask_usual(PP.SHOTS_STEP) - SD.back_inr(p) + SUP.usual_inr()
    most = PF._ask_most(PP.SHEETS_STEP) * wait + PF._never_falls(p, sec) + door_least_inr(sec) - door_inr(sec)
    if gate:      # the masters (S1 14): the sum the sheet ask's own gate (paintfilm._sheet_purse) will really ask, the cause law's extra sheet yielding there
        from whatifs import paintbuy as PB, storyrun as STR
        most -= door_least_inr(sec) - door_inr(sec) + ((PB.sheet_inr() * sheet_half(p) + STR.look_inr()) if PP.cause_on() else 0.0)
    from whatifs import eyemend as EYE
    return body + max(PF.ask_usual(PP.SHEETS_STEP) * wait + drawn_later_inr(p, sec) - (0.0 if eye else EYE.usual_inr(p, sec)), most)

def after_writing_inr(p, eye=True):
    """What the film still needs once its words stand, at usual prices, both loud thumbnails held: the voices, the painter's asks and sheets, the sound, the looks and the covers. eye = with the stranger's second look."""
    if not _painted_counting(p): return rest_inr(p, "script")
    sec = float(p.get("seconds") or ORDER_S[1]); f = p.get("flags") or {}
    return voice_inr(sec - float(p.get("silent") or 0), f.get("cheap")) + _painter_rest(p, sec, eye=eye)

def retell_room(p):
    """retell.ROOM of this film: do so many rupees more still leave the rest of the film its room under the stop? (A paper on the free credit asks with 0 of the film's own money.)"""
    return lambda inr: _had(p["id"]) + inr + after_writing_inr(p, eye=False) <= stop(p) + 1e-9      # RULES 24: the stranger's mend has its own gate later and yields to the telling, as to the masters (M14)

def _cut_words(flag, v):
    """(the short word for a Held line, the long word for the log line) of one cut."""
    if flag == "no8": return "step 8 left out", "step 8 of the writer"
    if flag == "skins": return f"{v} skins", f"a painted place, the place seen least ({v} new skins in all)"
    if flag == "pictures": return f"{v} pictures", f"a picture, the place seen least ({v} pictures in all)"
    if flag == "loud": return f"{v} loud covers", "the third loud thumbnail picture"
    if flag == "sheets": return f"{v} painted sheets", f"a painted sheet ({v} sheets reckoned in all)"
    return str(flag), str(flag)

def _usual_of(p, what, n):
    """What a step that may not fall costs as a rule, where its gate asks its most (n); any other step: n."""
    sec = float(p.get("seconds") or ORDER_S[1])
    if what.startswith("a look of its check"): return min(n, look_inr(sec))
    if what.startswith("the door"): return min(n, door_inr(sec))
    if what.startswith("the viewer"): return min(n, viewer_usual())
    return n

def _pays(p, what, need, after):
    """THE MONEY STOP before EVERY paid call: what is spent + the open orders of this film + the most this call can cost + the steps still to come (rest_inr: the voices and the looks at their
    most, the writing ahead at half or due at once at full) <= the smaller of today's price of the whole film and COMIC_FILM_MAX_INR. No room: what is optional falls one at a time in its fixed
    order (_cuts: step 8, then the places seen least (skins, then pictures), then the third loud thumbnail picture), each fall said in one log line with the rupees it keeps; never the second
    look, never the cheaper voice, never under two loud pictures, never the places seen longest. Still no room: Held, with the reason in one line. And the month's own door
    (governor.extras_allowed): no room there = Waits. need = rupees, or a function of the paper."""
    from whatifs import governor as G
    if what == "a painted skin" and skins_most(p):      # an optional buy leaves the check's and the door's own gates their room: those ask the most, sums ahead only the usual
        sec, base = float(p.get("seconds") or ORDER_S[1]), need
        own = look_inr(sec, own=True) - look_inr(sec) + door_inr(sec, own=True) - door_inr(sec)
        need = lambda q: (base(q) if callable(base) else float(base)) + own
    f = p.setdefault("flags", {}); was = dict(f); tried, fell = [], []
    prev_rest = rest_inr(p, after)
    for flag, v in [(None, None)] + _cuts(p, after):
        if flag:
            f[flag] = v; short, long_ = _cut_words(flag, v); tried.append(short)
            now_rest = rest_inr(p, after); fell.append((long_, max(0.0, prev_rest - now_rest))); prev_rest = now_rest
        if _fits(p, need, after): break
    else:
        n = need(p) if callable(need) else float(need); had, rest, top = _had(p["id"]), rest_inr(p, after), stop(p, after)
        if not (second_telling(p) and had + _usual_of(p, what, n) + rest <= top + 1e-9):      # a film told twice is finished: its two looks are not refused for their worst price (the cuts above stay made)
            p["flags"] = was
            raise Held(f"money: Rs {had:.0f} are spent or out, {what} costs Rs {n:.0f} at most and Rs {rest:.0f} are still to come; Rs {top:.0f} is the most, short by Rs {had + n + rest - top:.0f}" + (f" (tried: {', '.join(tried)})" if tried else ""))
    n = need(p) if callable(need) else float(need); rest = rest_inr(p, after)
    if f != was:
        for long_, rupees in fell: log(f"comic film {p['id']}: for its money {long_} falls (Rs {rupees:.0f} kept for what must come)", "INFO", p["id"])
        _keep(p)
        if f.get("loud") and not was.get("loud"): _left_out(p, "third loud cover", say=False)
    ok, why = G.next_month_holds(n) if next_month(p) else G.extras_allowed(n + rest, kind="film", ref=p["id"])      # a film of the next month pays its later steps there
    if not ok: raise Waits(f"money: {why}")

@__import__("contextlib").contextmanager
def _no8(on):
    """Step 8 of the writer left out, as its own money stop leaves it out (comicwrite.Purse: LEFT_OUT)."""
    from whatifs import comicwrite as CW
    was = CW.Purse.call
    def call(self, ask, step, system, prompt, role=None):
        if step in CW._left_out(): self.left.append(f"{step} left out: the film's money has no room for it"); return None
        return was(self, ask, step, system, prompt, role)
    if on: CW.Purse.call = call
    try: yield
    finally: CW.Purse.call = was

def mend_rounds(p, sec):
    """The mend rounds this film may still take: ROUNDS, or one instead of two when the money has no room for the look of a second (the last cut; then the first round's verdict stands)."""
    f = p.setdefault("flags", {})
    if f.get("onemend"): return 1
    from whatifs import comiccheck as CC
    if int(p.get("rounds") or 0) >= 1 and not _fits(p, CC.stills_inr(first=True), "check"):      # after a mend our own check looks at the stills only
        f["onemend"] = True; log(f"comic film {p['id']}: for its money it goes on with one mend round instead of two", "INFO", p["id"]); _keep(p); return 1
    return ROUNDS

def _sent(p, what):
    """A paid call goes out now: the paper says so first, so that a job killed in it never pays it twice."""
    p["out"] = what; _keep(p)


class _OwnPurse:
    """This step's share (STEP_INR moments): ownscene asks can(usd) before every paid ask and look; what was let through is counted in rupees at the cell's rate."""
    def __init__(self, allowed_inr, rate):
        self.allowed, self.rate, self.spent = float(allowed_inr), float(rate or 117.9), 0.0
    def can(self, usd):
        need = float(usd) * self.rate
        if self.spent + need > self.allowed + 1e-9: return False
        self.spent += need; return True


def _own_ask(p, captured):
    """The film writer's own call for one moment's file: its role (comicwrite.ROLE moments), booked on this film, the answer kept in captured for the drawer.
    Bare text, no JSON: models.ask with want_json FALSE, sized as the paper's steps are and held to _fits before it is paid."""
    def ask(system, user):
        from whatifs import comicwrite as CW, models as M
        from whatifs import tellkind as TK
        system = TK.for_step(DIR.head(system), "moments", p, user)      # V1: the one direction, before the price is reckoned; the one viewer
        role = CW.ROLE["moments"][0]
        try: mt = CW.sized(role, CW.inr(CW.STEP_INR["moments"]) / 6.0, system, user)
        except Exception: mt = 4000
        try: need = CW.most(role, system, user, mt)
        except Exception: need = CW.inr(CW.STEP_INR["moments"]) / 6.0
        if not _fits(p, need, "voice"): raise RuntimeError("no room for its own scene under the film's stop")
        out = M.ask(role, system, user, want_json=False, max_tokens=mt, temperature=1.0 if role == "story_writer" else 0.2, episode=p["id"], fake_key="comic_moments")
        text = out if isinstance(out, str) else ""; captured.append(text); return text
    return ask


def _own_look(p):
    """The small picture look the scenes already use (models.ask_vision, its Flash road first): three stills of the moment and the one question ownscene asks."""
    def look(pictures, question):
        import base64
        from whatifs import models as M
        imgs = []
        for path in pictures or []:
            try:
                with open(path, "rb") as f: imgs.append(("image/jpeg", base64.b64encode(f.read()).decode()))
            except OSError: continue
        if not imgs: return ""
        from whatifs import tellkind as TK
        out = M.ask_vision(TK.eyes("You look at three stills of one moment of an animated film. Say in one sentence what happens, then answer YES or NO as asked.", question, p), question, imgs, episode=p["id"])
        return out if isinstance(out, str) else str(out or "")
    return look


def _own_draw(p, script, v, wd, captured, moments):
    """The stage drawer on this machine for the look: the file the writer just gave, laid in the stage folder, its moment's frames drawn, three stills back."""
    def draw(name):
        from whatifs import comicstage as CG, ownscene as OW
        m = next((x for x in moments if x.get("name") == name), None)
        js = OW.clean(captured[-1] if captured else "")
        if m is None or not js or OW.guard(js): raise RuntimeError("no file to draw for this moment")
        grp = set(m.get("rows") or [])
        laid = [dict(r, own=name) if isinstance(r, dict) and i in grp else r for i, r in enumerate(script["rows"])]
        groups = CG.scenes(laid); k = next((i for i, g in enumerate(groups) if m["rows"] and m["rows"][0] in g), 0)
        paper = CG.paper(laid, v["clock"], k); shots = {s.get("row"): s for s in paper["shots"]}
        a, b = CG.out_index(paper, shots[m["rows"][0]]["from"]), CG.out_index(paper, shots[m["rows"][-1]]["to"])
        folder = os.path.join(wd or os.path.join(WORK, p["id"]), "ownlook", name); frames = os.path.join(folder, "frames"); os.makedirs(frames, exist_ok=True)
        sheet = os.path.join(folder, "paper.json")
        with open(sheet, "w", encoding="utf-8", newline="\n") as f: json.dump(paper, f)
        OW.lay({name: js}, CG.STAGE)
        try: CG.run_draw(sheet, frames, a, b)
        finally: OW.clear(CG.STAGE)
        hit = int(a + round(float(m.get("hit") or 0) * paper.get("out_fps", paper["fps"]))); out = []
        for fr in (a, min(max(hit, a), b - 1), b - 1):
            path = os.path.join(frames, f"f{fr:05d}.jpg")
            if os.path.isfile(path) and path not in out: out.append(path)
        return out
    return draw


def _own_moments(p, script, v, wd=None, ask=None, look=None, draw=None):
    """THE MOMENTS STEP: after SW.measure, before any scene is drawn. Up to six great moments (ownscene.pick) get a written own scene
    (ownscene.write: the writer's ask, the small look at three stills drawn here, the step's purse); what it wrote is kept in script["own"]
    with the rows it marked, so it comes back to every job and machine that draws this film. Off (OWN_SCENES_ON), not of the stage, already
    done, asked for by a job that ended, or a film with a hand-made own row: the script as it stands. No room: fewer moments, the best first;
    none: the plain rows and one log line. Never raises for a bad file: its row stays plain and its note stands in script["own"]["notes"]."""
    if not S("OWN_SCENES_ON", bool) or not staged(script) or p.get("own_skip") or "own" in script: return script
    rows = script.get("rows") or []
    if any(isinstance(r, dict) and r.get("own") for r in rows): return script
    from whatifs import comicwrite as CW, ownscene as OW
    SF._clock(MINUTES["moments"])
    rate = S("USD_INR", float) or 117.0; worst = (2 * OW.ASK_USD + OW.LOOK_USD) * rate; share = CW.inr(CW.usual("moments"))
    most = 6
    while most > 0 and (most * worst > share + 1e-9 or not _fits(p, most * worst, "voice")): most -= 1
    if not most:
        log(f"comic film {p['id']}: no room for its own scenes: the plain rows stay", "INFO", p["id"]); return script
    moments = OW.pick(rows, script.get("lines") or [], v["clock"], script.get("paper") or {}, most=most)
    if not moments: return script
    captured = []
    ask = ask or _own_ask(p, captured); look = look or _own_look(p); draw = draw or _own_draw(p, script, v, wd, captured, moments)
    purse = _OwnPurse(min(share, most * worst), rate)
    p["own_paid"] = True; _sent(p, "moments")      # said first: a job ended in it never pays it twice (make's _own_lost)
    try: got = OW.write(script.get("paper") or {}, rows, script.get("lines") or [], v["clock"], ask, look, purse, most=most, draw=draw)
    except Exception as x: got = {"files": {}, "rows": rows, "notes": [f"moments: stays plain ({scrub(x)[:160]})"], "usd": 0.0}
    for n in got["notes"]: log(f"comic film {p['id']}: own scene {n}", "WARN", p["id"])
    return dict(script, rows=got["rows"], own={"files": got["files"], "notes": list(got["notes"]), "usd": got["usd"]})


def _own_lost(p, wd):
    """A moments call went out with a job that ended (make's out): kept in script.json = it stands; not kept = paid once and never again, the plain rows stay (p["own_skip"])."""
    kept = False
    try:
        with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: kept = "own" in (json.load(f) or {})
    except Exception: kept = False
    if kept: _back_in(p); log(f"comic film {p['id']}: its own scenes were kept before the job ended", "INFO", p["id"]); return
    p["own_skip"] = True; _back_in(p)
    log(f"comic film {p['id']}: its own scenes were paid by a job that ended and not kept: the plain rows stay and they are not bought again", "WARN", p["id"])

def _book_n(wk): return len([n for n in os.listdir(wk) if n.endswith(".json") and not n.endswith(".order.json")]) if os.path.isdir(wk) else 0      # the results kept, not the orders

def _back_in(p):
    p.pop("out", None); _keep(p)

OUR_WAIT = "a fault of our own code"
OURS_MOST = 3                   # so many visits in a row may break by a fault of our own code before the film rests a day at a time
OURS_LAY_H = 24.0               # Job 98: a film whose voice is paid that breaks at the same place of our code for so long is laid aside with all it has, and the next film begins

def where_broke(x):
    """Job 98: the deepest function of our own code in the error (the innermost cause first): "module.function", "" = none of ours."""
    import traceback
    seen, c = [], x
    while c is not None and c not in seen: seen.append(c); c = c.__cause__ or c.__context__
    for e in reversed(seen):
        ours = [f for f in traceback.extract_tb(e.__traceback__) if f"{os.sep}whatifs{os.sep}" in f.filename or "/whatifs/" in f.filename]
        if ours: f = ours[-1]; return f"{os.path.splitext(os.path.basename(f.filename))[0]}.{f.name}"
    return ""

def _commit(): return os.environ.get("GITHUB_SHA", "")

def _ours(p, now, x=None):
    """30 Dec 2026: a visit that our own code broke is no try of the film: it is given back, the film stays, and run() leaves the record that turns the job red for the Repair Bot.
    Job 98: the paper keeps WHERE it broke and under which commit (broke_at); a film whose voice is paid that breaks at the same place for OURS_LAY_H hours is laid aside with all it has,
    so that the next film begins; when that next film breaks at the same place under the same commit, no third film is begun (_our_stop) until another commit runs or a new month begins."""
    p["jobs"] = int(p.get("jobs") or 0) - 1; n = p["ours"] = int(p.get("ours") or 0) + 1; p["broke"] = [str(p.get("out") or ""), _commit()]
    where = where_broke(x) if x is not None else ""; was = p.get("broke_at") or {}
    since = was.get("since") if where and (was.get("where"), was.get("commit")) == (where, _commit()) and was.get("since") else iso(now)
    p["broke_at"] = {"where": where, "commit": _commit(), "since": since, "at": iso(now)}      # a break elsewhere (or nowhere in our code) starts the clock again
    if where and _laid_for(where, _commit(), p["id"]) and not p.get("ours_stop"):      # the film before broke here under this commit and was laid aside: the next start is stopped
        p["ours_stop"] = {"where": where, "commit": _commit(), "month": iso(now)[:7]}; _say_stop(p, where)
    if _dry(p, now): return _gone(p, f"a fault in our own program stopped it and nothing new came for {WAIT_D} days", now)      # K30 G7
    if where and p.get("seconds") and now - (parse_iso(since) or now) >= dt.timedelta(hours=OURS_LAY_H):
        _keep(p, now); return _lay_aside(p, f"our own program broke it at {where} for {OURS_LAY_H:g} hours", now)
    if n >= OURS_MOST: _aside(p, now)
    _keep(p, now)

def _laid_for(where, commit, but=""):
    """Job 98: was another film laid aside because our own code broke it at `where` under `commit`?"""
    return any(d.get("id") != but and (d.get("broke_at") or {}).get("where") == where and (d.get("broke_at") or {}).get("commit") == commit and str(r.get("short_id") or "").startswith("none: laid aside: our own program")
               for r, d in papers())

def _our_stop(now):
    """Job 98: is the start of a new film stopped? Two films in a row broke at the same place of our code under the commit that runs now, in this month. Another commit or a new month opens it."""
    return any((st := d.get("ours_stop")) and st.get("commit") == _commit() and st.get("month") == iso(now)[:7] for _r, d in papers())

def _say_stop(p, where):
    """One plain card, once for each place and commit."""
    from whatifs import notify as NT
    try: NT.send("pipeline_stop", f"No new long film is begun: two films in a row broke at the same place of our own program ({where}). What was paid for both is kept. The repair is asked for by itself; a new version of the program or the new month starts the films again. Nothing for you to do.",
                 episode=p["id"], dedupe_key=f"pipeline_stop|ourfault|{where}|{_commit()[:12]}")
    except Exception as e: log(f"the stop card was not sent: {scrub(e)[:120]}", "WARN", p["id"])

def _aside(p, now):
    p["after"] = iso(now + dt.timedelta(hours=REST_H)); p["holds"] = "ours"      # not "aside": that is the money eyemend lays aside
    _away(p, "ours", f"The comic film '{p.get('title')}' rests: a fault in our own program stops it. The repair is asked for by itself and the film is tried once a day. No other long film is begun meanwhile; after {WAIT_D} days with nothing new it is given up.", now, at_once=True)

AWAY_H = 20.0
def _away(p, kind, line, now=None, at_once=False):
    """Tell the owner once in one plain line when an outside service stops this film (at once for a dead key, missing model or full disk; after AWAY_H for weather)."""
    from whatifs import notify as NT
    now = now or now_utc(); a = p.setdefault("away", {}); t0 = parse_iso(a.get(kind))
    if not t0: a[kind] = iso(now); t0 = now; _keep(p, now)
    if a.get(kind + "_told") or (not at_once and now - t0 < dt.timedelta(hours=AWAY_H)): return
    a[kind + "_told"] = True; _keep(p, now)
    try: NT.send("slot_skipped", line, episode=p["id"], dedupe_key=f"comic_away|{p['id']}|{kind}")
    except Exception as x: log(f"the line about the comic film was not sent: {scrub(x)[:120]}", "WARN")


# ------------------------------------------------------------------ the voices and the clock
VOICE_GONE = re.compile(r"(?:application|endpoint|model)\b[^\n]{0,60}?\bnot found|model[^\n]{0,60}?no longer (?:available|served|supported)", re.I)      # its maker no longer has the model (a refused voice says "voice")
def _voice_rest(now):
    """The last film was given up because the voice model is gone: for BUDGET_REST_D days no other is written; then one tries again."""
    done = sorted(((t, bool(d.get("voice_gone")) and str(r.get("short_id") or "").startswith("none")) for r, d in papers() if (t := parse_iso(d.get("closed")))), key=lambda x: x[0])      # a film that was made rests no one
    return bool(done) and done[-1][1] and now - done[-1][0] < dt.timedelta(days=BUDGET_REST_D)

ALIKE = ({"Sawyer", "Lawrence"},)      # two voices mixed up by ear when they answer each other (1 Jan 2027): no film gives both to its figures
KINDS = {"HE": "he", "MAN": "he", "MAN2": "he", "MAN3": "he", "MAN4": "he", "MAN5": "he", "MAN6": "he", "BIGMAN": "he", "OLDMAN": "he", "SHE": "she", "WOMAN": "she", "WOMAN2": "she", "WOMAN3": "she", "OLDWOMAN": "she", "CHILD": "child"}      # Job 82: the kind of each voice of VOICES, and of those a paper may name

_CHILD = re.compile(r"\b(child|children|kid|baby|infant|boy|girl|schoolboy|schoolgirl)\b", re.I)
_OLD = re.compile(r"\b(old|elderly|aged|ancient|grandmother|grandfather|grandma|grandpa)\b", re.I)
_SEX = {**dict.fromkeys(("he", "him", "male", "man", "boy"), "he"), **dict.fromkeys(("she", "her", "female", "woman", "girl"), "she")}      # what a cast's own field "sex" may say
def said_sex(v): return _SEX.get(str(v or "").strip().lower(), "")
_YEARS = re.compile(r"\b(\d{1,2}|%s)[- ]years?[- ]old\b|\baged? (\d{1,2})\b" % "|".join(_TO_17 := "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen".split()), re.I)
def said_years(q):
    """A person's age in years by the field "age", else by the years his look names; None = no number is said. Never by another word."""
    a = str(q.get("age") if q.get("age") is not None else "").strip().lower()
    m = re.match(r"\d{1,3}", a) or next((m for k in ("look", "appearance", "description") if (m := _YEARS.search(str(q.get(k) or "")))), None)
    if not m: return None
    n = next(g for g in (m.groups() or (m.group(),)) if g).lower(); return int(n) if n.isdigit() else _TO_17.index(n) + 1

def said_age(q):
    """... as "child" (under 13), "teen" (under 18), "grown", "" = not said; hero_kind's own words count too."""
    a = str(q.get("age") if q.get("age") is not None else "").strip().lower()
    if a in ("child", "teen"): return a
    if a in ("adult", "old", "grown"): return "grown"
    n = said_years(q)
    if n is None: return ""
    return "child" if n < 13 else "teen" if n < 18 else "grown"

def hero_said(paper):
    """The hero's voice from the paper's own fields: hero_kind's age and sex, else the hero's "sex". His look may tell the age, never he or she (K30 4h: never by a word). "" = nothing is said."""
    paper = paper if isinstance(paper, dict) else {}
    hk = paper.get("hero_kind")
    if isinstance(hk, str): hk = {"age": hk}
    kind = hk if isinstance(hk, dict) else {}
    age = str(kind.get("age") or "").strip().lower(); sex = said_sex(kind.get("sex"))
    if age not in ("child", "teen", "adult", "old"): age = ""
    people = paper.get("people") if isinstance(paper.get("people"), list) else []
    hero = next((q for q in people if isinstance(q, dict) and str(q.get("name") or "").strip().lower() in ("hero", "you")), people[0] if people and isinstance(people[0], dict) else {})
    hero = hero if isinstance(hero, dict) else {}; own, written = said_sex(hero.get("sex")), str(hero.get("voice") or "").strip().upper()
    if not age and not isinstance(hero.get("child"), bool) and said_age(hero) in ("child", "teen"): age = said_age(hero)
    if not age:
        texts = [str(hero.get(k) or "") for k in ("look", "appearance", "description")]
        sheets = []
        for key in ("sheets", "painted", "figure_sheets"):
            v = paper.get(key)
            if isinstance(v, dict): sheets += v.get("sheets") or []
            elif isinstance(v, list): sheets += v
        if isinstance(paper.get("figure"), dict): sheets.append(paper["figure"])
        for sh in sheets:
            if not isinstance(sh, dict) or str(sh.get("kind") or "") != "figure": continue
            if str(sh.get("of") or "").strip().lower() in ("hero", "you", str(hero.get("name") or "").strip().lower()):
                texts += [str(sh.get("look") or "")]
                texts += [str(f.get("text") or "") for f in sh.get("fields") or [] if isinstance(f, dict)]
                break
        text = re.sub(r"\b[\w-]+[- ]years?[- ]old\b", " ", " ".join(texts))
        if hero.get("child") is True or (not isinstance(hero.get("child"), bool) and _CHILD.search(text)): age = "child"
        elif _OLD.search(text): age = "old"
    if age == "child": return "CHILD"
    if age == "old": return "OLDWOMAN" if (sex or own or KINDS.get(written)) == "she" else "OLDMAN"
    if not sex and KINDS.get(written) != own: sex = own      # a written voice that fits stands
    return {"she": "SHE", "he": "HE"}.get(sex, "")

def hero_voice(paper): return hero_said(paper) or "HE"

def cast_voices(who, people=(), paper=None):
    """Job 82: {speaker: a key of VOICES}. The paper's people (comicwrite: "people", the hero first) take their voices in the paper's order, not in the order they first speak: each the voice
    the paper gives, or another of the same kind while that one is taken and another of its kind is free; the hero ("hero" or the first person's name) speaks with the first person's.
    A speaker the paper does not give takes the next free voice: of VOICES, then of CAST_MORE, then any of KINDS; one is given twice only when no other of its kind is left. The narrator's is never among them. The lasting cast (CAST_VOICE) is asked first: each of them keeps its own voice in every film."""
    first = next((str(q.get("name") or "").strip().lower() for q in people or () if isinstance(q, dict)), "")
    if {"hero", first} <= {str(w).lower() for w in who}: first = "hero"      # both speak: the one listed first is somebody else
    key = lambda w: "hero" if w.lower() in ("hero", first) else w.lower()
    speaks = {key(w) for w in who}; people = [q for q in people or () if isinstance(q, dict) and key(str(q.get("name") or "").strip()) in speaks]      # who only stands in the picture takes nobody's voice
    from whatifs import eleven as EL, storysound as SS
    by, told, named = {}, EL.short_voice() or EL.DEFAULT_VOICE, {**SS.CAST, **CAST_MORE}
    def pick(v):
        near = {n for pair in ALIKE for n in pair if pair & {named[x] for x in by.values()}}; used = set(by.values()) | {x for x in KINDS if named[x] == told or EL.figure_voice(named[x]) == told}; free = sorted((x for x in dict.fromkeys((*VOICES, *CAST_MORE, *KINDS)) if x not in used), key=lambda x: named[x] in near)      # one that only sounds like another comes last, and still before one voice for two
        if v and v not in used and named[v] not in near: return v
        if v: return next((x for x in free if KINDS[x] == KINDS[v]), next((x for x in free if KINDS[x] == "she"), v) if v == "CHILD" else v)      # a second child: a woman's voice of its own, made younger as the first (figure_ages)
        return free[0] if free else VOICES[len(by) % len(VOICES)]
    given = [str(q.get("name") or "").strip() for q in people or () if isinstance(q, dict)]; known = {key(n) for n in given}
    said = hero_said(paper) if isinstance(paper, dict) else ""; hk = paper.get("hero_kind") if isinstance(paper, dict) and isinstance(paper.get("hero_kind"), dict) else {}
    record = {key(str(q.get("name") or "").strip()): q for q in people}; young = lambda q: q["child"] if isinstance(q.get("child"), bool) else said_age(q) == "child"
    def fitting(v, n):      # K30 4h: he or she is the cast's own field's to say; a voice of the other sex is replaced by one of the right one
        q = record.get(key(n)) or {}; want = (said_sex(hk.get("sex")) if key(n) == "hero" else "") or said_sex(q.get("sex"))
        if young(q) and (key(n) != "hero" or str(hk.get("age") or "").strip().lower() in ("", "child")): return "CHILD"      # before he or she: a child of nine with a grown voice's key kept it, for the sex fitted
        if not want or KINDS.get(v) in (want, "child"): return v
        written = str(q.get("voice") or "").strip().upper()
        return written if KINDS.get(written) == want else ({"he": "HE", "she": "SHE"} if key(n) == "hero" else {"he": "MAN", "she": "WOMAN"})[want]
    explicit = {key(str(q.get("name") or "").strip()): str(q.get("voice") or "").strip().upper() for q in people or () if isinstance(q, dict) and str(q.get("name") or "").strip() and str(q.get("voice") or "").strip().upper() in KINDS}
    for n in sorted(given + [w for w in who if key(w) not in known], key=lambda n: ([*CAST_VOICE, n.lower()]).index(n.lower())):      # the lasting cast takes its voices before anyone, also one the paper does not list; of two with one voice the first of the table keeps it
        v = (said or explicit.get(key(n)) or CAST_VOICE.get(n.lower(), "")) if key(n) == "hero" else CAST_VOICE.get(n.lower())
        v = v and fitting(v, n)
        if v == "CHILD" and key(n) != next((k for k, q in record.items() if k and young(q)), key(n)): continue      # 1 Jan 2027: of two children the one the paper names first has the real child's voice, not "the girl" who passes by
        if v and key(n) not in by and pick(v) == v: by[key(n)] = v
    for q in people or ():
        if isinstance(q, dict) and str(q.get("name") or "").strip() and key(str(q["name"]).strip()) not in by:
            n = str(q["name"]).strip(); v = str(q.get("voice") or "").strip().upper(); own = (said or explicit.get(key(n)) or CAST_VOICE.get(n.lower(), "")) if key(n) == "hero" else CAST_VOICE.get(n.lower()); by[key(n)] = pick(fitting(own or (v if v in KINDS else ""), n))
    for w in who:
        if key(w) not in by: by[key(w)] = pick(hero_voice(paper) if key(w) == "hero" else CAST_VOICE.get(w.lower(), ""))
    return {w: by[key(w)] for w in who}

TELLERS = {"she": (("Elara", 35), ("Florence", 60), ("Alicia", 999)), "he": (("", 50), ("Sawyer", 999))}      # who tells a story by sex and age ("" = the cell's own narrator): each up to this age
def teller_of(p, paper=None):
    """{"sex": "she"|"he"|"", "age": years or None, "voice"} of who tells this film. The idea's own word first (its row's "teller": "she", "he" or {"sex", "age", "voice"}), else the paper's, else the one person the writer marked as the I and called he or she; {} = nobody says it."""
    row = next((r for r in ST.rows(IDEA) if (p or {}).get("idea") and r.get("id") == p.get("idea")), None); paper = paper if isinstance(paper, dict) else {}
    said = (_js(row).get("teller") if row else None) or paper.get("teller"); said = {"sex": said} if isinstance(said, str) else said if isinstance(said, dict) else {}
    if not said_sex(said.get("sex")) and not said.get("voice"):
        marked = [q for q in paper.get("people") or () if isinstance(q, dict) and str(q.get("i")).strip().lower() == "true"]; said = marked[0] if len(marked) == 1 else {}; said = {k: said.get(k) for k in ("sex", "age")}
    n = re.match(r"\d{1,3}", str(said.get("age") if said.get("age") is not None else "").strip()); return {"sex": said_sex(said.get("sex")), "age": int(n.group()) if n else None, "voice": str(said.get("voice") or "").strip()}

def narrator(p, paper=None):
    """The narrator's voice of this film, one for all of it and for every Short cut from it: what its first piece was spoken with (p["narrator"]), else who tells it (teller_of, TELLERS), else the cell's own."""
    from whatifs import eleven as EL
    own = EL.short_voice() or EL.DEFAULT_VOICE
    if not isinstance(p, dict): p = {}
    if p.get("narrator"): return p["narrator"]
    if not EL.short_voice(): return own      # Google's voice speaks: no other name is known to it
    t = teller_of(p, paper)
    if (v := EL.voice_name(t["voice"])) in EL.LASTING: return v
    if not t["sex"]: return own
    age = t["age"] if t["age"] is not None else 45 if t["sex"] == "she" else 30; return next(v for v, most in TELLERS[t["sex"]] if age < most) or own

def _by_its_teller(f):
    """speak(...) with the film's own narrator. Kept on the paper with the first piece; a film whose first piece is already spoken by the cell's voice keeps that one."""
    import functools
    @functools.wraps(f)
    def told(p, lines, wd, people=(), now=None, paper=None, **more):
        from whatifs import eleven as EL
        if not p.get("narrator") and not os.path.exists(os.path.join(wd, "voice0.json")):
            p["narrator"] = narrator(p, paper)
            if p["narrator"] != (EL.short_voice() or EL.DEFAULT_VOICE): log(f"comic film {p.get('id')}: told by {p['narrator']}, for the one who tells it", "INFO", p.get("id"))
        with EL.told_by(p.get("narrator") or ""): return f(p, lines, wd, people, now=now, paper=paper, **more)
    return told

SHE_NARRATORS = ("Alicia", "Jade", "Elara", "Talia", "Maisie", "Florence")      # the narrators' names that are women (eleven.LASTING)
_QUOTED, _I_TELLS = re.compile("[\"\u201c][^\"\u201d]*[\"\u201d]"), re.compile(r"\bI\b|\b[Mm][ey]\b")
_I_SELF = re.compile(r"\bI\b")      # the story says "I ..." of itself; "My grandmother" alone does not

def speakers(lines):
    """Everybody who speaks a line, each name once, in the order they first speak (a crowd's line has its own voices)."""
    return list(dict.fromkeys(w for l in lines or () if not l.get("voices") and (w := str(l.get("who") or "").strip()) and w.upper() != ST.NARRATOR))

def paper_people(paper, lines=(), narrator=""):
    """Everybody of the paper and every speaker it lacks, each once: [{"name", "sex": "he"|"she"|"", "child", "i"}] by the cast's own fields, never by a word (K30): the hero's hero_kind, else the person's sex, else the kind of his voice. The I who tells: the writer's "i", else the first person, or, where the first one's sex is not the narrator voice's, the one person of that sex; he has the narrator's sex where no field says."""
    paper = paper if isinstance(paper, dict) else {}; hk = paper.get("hero_kind") if isinstance(paper.get("hero_kind"), dict) else {}
    people = [q for q in paper.get("people") or [] if isinstance(q, dict) and str(q.get("name") or "").strip()]; who = speakers(lines)
    known = {str(q["name"]).strip().lower() for q in people} | ({"hero"} if people else set()); extra = [w for w in who if w.lower() not in known]
    given = cast_voices(who, people, paper) if extra else {}; out = []
    said = [_QUOTED.sub(" ", str(l.get("say") or "")) for l in lines or () if str(l.get("who") or "").strip().upper() in ("", ST.NARRATOR)]; marked, first = [], None
    for k, q in enumerate([*people, *({"name": w} for w in extra)]):
        name = " ".join(str(q["name"]).split())[:60]; hero = bool(people) and not k or name.lower() == "hero"; voice = str(q.get("voice") or given.get(name) or "").strip().upper(); kind = KINDS.get(voice)
        sex = (said_sex(hk.get("sex")) if hero else "") or said_sex(q.get("sex")) or (kind if kind in ("he", "she") else "") or {"girl": "she", "boy": "he"}.get(name.lower(), "")      # the lasting cast's two children
        child = q["child"] if isinstance(q.get("child"), bool) else voice == "CHILD" or said_age(q) == "child" or (hero and str(hk.get("age") or "").strip().lower() == "child")
        out.append({"name": name, "sex": sex, "child": child, "i": False}); first = first or (out[-1] if hero else None)
        if str(q.get("i")).strip().lower() == "true": marked.append(out[-1])
    her = "she" if narrator in SHE_NARRATORS else "he"; own = any(map(_I_SELF.search, said)); teller = marked[0] if len(marked) == 1 else None
    if not teller and first and any(map(_I_TELLS.search, said)):
        same = [c for c in out if c["sex"] == her]
        if first["sex"] in ("", her): teller = first if first["sex"] or own else None
        else: teller = same[0] if len(same) == 1 else first if own and not same else None      # two or more of the narrator's sex: nobody, never a guess
    if teller: teller.update(i=True, sex=teller["sex"] or her)
    return out

def _seen_sex(name, lines):
    """He or she of a speaker the writer never listed: his own name's word ("old woman"), else the word the pictures of his own lines begin with ("She takes ..."), where they all say the same; "" = nothing says it."""
    from whatifs import flowplan as FP
    said = [m.group(1)] if (m := FP._WHICH.search(name)) else [m.group(1) for l in lines or () if str(l.get("who") or "").strip().lower() == name.lower() and (m := FP._WHICH.match(str(l.get("seen") or "").strip()))]
    return next(iter(got)) if len(got := {"she" if w.lower() in FP._SHE_WORDS else "he" for w in said}) == 1 else ""

def settle_people(paper, lines=(), narrator=""):
    """The paper's own step, once the lines are final (K30): everybody stands in its people with he or she and child or grown, a speaker it lacks is added from the lines with the voice he gets. The voice and the picture read it there; what stands is not decided again."""
    if not isinstance(paper, dict): return
    if not isinstance(paper.get("people"), list): paper["people"] = []
    have = {" ".join(str(q.get("name") or "").split())[:60].lower(): q for q in paper["people"] if isinstance(q, dict)}
    new = [{"name": w, "sex": s} for w in speakers(lines) if have and len(w) <= 60 and w.lower() not in have and w.lower() != "hero" and (s := _seen_sex(w, lines))]      # 1 Jan 2027: before, the voice that was free said it, and a woman was painted as a man
    paper["people"] += new; have.update({q["name"].lower(): q for q in new}); by = cast_voices(speakers(lines), paper["people"], paper) if new else {}
    for q in new: q["voice"] = by[q["name"]]
    cast = paper_people(paper, lines, narrator); given = cast_voices(speakers(lines), paper["people"], paper) if any(c["name"].lower() not in have for c in cast) else {}
    for c in cast:
        q = have.get(c["name"].lower())
        if q is None: q = {"name": c["name"], **({"voice": given[c["name"]]} if c["name"] in given else {})}; paper["people"].append(q)
        if c["sex"]: q["sex"] = c["sex"]      # where hero_kind and the person differ, one of them stands for voice and picture alike
        if not isinstance(q.get("child"), bool): q["child"] = c["child"]

BETWEEN_S, REST_MOST_S = 0.25, 0.5      # storyvoice's time between two lines; the longest between two spoken ones without a "hold"
LINE_S = 0.1      # a line lasts as long as it is spoken, then storyvoice's quarter of a second (LEAD_S, TAIL_S) and the next: with a second at least for each, a "No." was answered 0.6 s late (27 Dec 2026); what should rest longer has a "hold"
FIRST_WORD_MAX_S, FIRST_WORD_LEAD_S = 0.25, 0.05      # counted on 23 films, 27 Dec 2026: the voice's first word starts within this many seconds of the first frame, at its full level (the silence before it is cut)
def figure_ages(who, people=(), paper=None):
    """{speaker: years, or "child", "teen", "grown" where no number is said} by the cast's own fields (hero_kind's age, a person's child or age): what storyvoice makes younger, whatever voice the person was given."""
    hk = paper.get("hero_kind") if isinstance(paper, dict) else None; hk = {"age": hk} if isinstance(hk, str) else hk if isinstance(hk, dict) else {}; out = {}
    people = [q for q in people or () if isinstance(q, dict) and str(q.get("name") or "").strip()]; by = {str(q["name"]).strip().lower(): q for q in people}; first = str(people[0]["name"]).strip().lower() if people else ""
    for w in who:
        n = str(w).strip().lower(); hero = n == "hero" or n == first and "hero" not in by; q = by.get(n) or (people[0] if hero and people else {})
        age = (said_age(hk) if hero else "") or ("child" if q.get("child") is True else said_age(q))
        if age == "child" and q.get("child") is False: age = ""
        if age: n = said_years(q); out[w] = n if n is not None and said_age({"age": n}) == age else age
    return out

def _cast(lines, people=(), paper=None):
    """{speaker: voice} of the whole film: it is spoken piece by piece, and a piece that casts alone gives a person another voice. A line with "voices" (a crowd's) is spoken by those, its others under names of their own (chorus)."""
    return {**cast_voices(speakers(lines), people, paper), **{str(x["who"]).strip(): x["voices"][n] for l in lines if l.get("voices") for n, x in enumerate([l, *chorus([l])])}}

def _story(lines, people=(), cast=None, paper=None, lift=None, kid=None):
    """The lines as storyvoice speaks them: one beat a line, the narrator (who is empty) with the Shorts' voice, the others with one of VOICES each (cast_voices; the hero never with the narrator's)."""
    from whatifs import eleven as EL
    who = []
    for l in lines:
        w = str(l.get("who") or "").strip()
        if w and w.upper() != ST.NARRATOR and w not in who: who.append(w)
    vs = cast or cast_voices(who, people, paper); ages = figure_ages(who, people, paper); own = [q for q in people or () if isinstance(q, dict) and str(q.get("name") or "").strip()]; big = {str(q["name"]).strip().lower() for q in own if q.get("huge") is True}
    girls = [w for w in who if vs[w] == "CHILD" and (ages.get(w) == "child" or isinstance(ages.get(w), int) and ages[w] < 13) and said_sex(next((q.get("sex") for q in own if str(q["name"]).strip().lower() == w.lower()), "")) == "she"]
    def hers(w): return (kid or {}).get(w.upper(), EL.child_voice()) if w in girls[:1] else ""      # a girl's own voice, one a film; what she spoke with last in this film goes first (p["kid"])
    figs = [{"id": w, "voice": vs[w], "words": "", **({"huge": True} if w.lower() in big else {}), **({"age": ages[w]} if w in ages else {}), **({"own": o} if (o := hers(w)) else {})} for w in who]
    ear = {str(q["name"]).strip(): "-".join(str(q["ear"]).split())[:40] for q in own if isinstance(q.get("ear"), str) and q["ear"].strip()}      # a name spelt for the ear: said so, shown right
    beats = [{"lines": [{"who": (str(l.get("who") or "").strip() if str(l.get("who") or "").strip().upper() != ST.NARRATOR else "") or ST.NARRATOR, "say": l["say"], "tone": l.get("tone") or "", **({"cut": True} if l.get("cut") or _hold(l) else {}),
                        **({"fresh": True} if at_of(l) is not None or in_of(l) is not None or l.get("opens") else {}), **({"goes_on": True} if l.get("goes_on") else {}), **({"blow": True} if l.get("strike") else {})}],
              "shots": [{"seconds": LINE_S}], "sound": {"silence": 0, "inside_of": "", "rooms": [], "hits": []}} for l in lines]
    return {"figures": figs, "beats": beats, **({"ear": ear} if ear else {}), **({"lift": lift} if lift else {})}      # lift: a child's own pair of this film (storyvoice.lifts_of), the same in every piece

def _cheap():
    """The cheaper voice while it is held: the Shorts' voice cell read as ElevenLabs turbo."""
    import contextlib
    from whatifs import looks as LK
    @contextlib.contextmanager
    def turbo():
        was = LK.voice_pick; LK.voice_pick = lambda: ("voice_el_turbo", was()[1])
        try: yield
        finally: LK.voice_pick = was
    return turbo()

QUIET = re.compile(r"^\s*SILENCE\s*\[(.*)\]\s*$", re.S)      # a line that is not spoken: "SILENCE [what is seen, seconds]"
QUIET_S = (0.4, 4.0)            # so long it may last
QUIET_AT_S = 8.0                # ... and in a paper that carries its own times ("at" or "in" on its lines)

def at_of(line):
    """The second of the film a line begins at, where its paper says so (a paper closed by hand: "at"); None = right after the line before it."""
    try: a = float((line or {})["at"])
    except (KeyError, TypeError, ValueError): return None
    return a if 0 <= a < float("inf") else None

def in_of(line):
    """A scene made by hand keeps its own seconds, wherever it comes to stand in the film: the second of the scene this line begins at ("in"), counted from the line that opens it ("opens"); None = the line has none."""
    return at_of({"at": (line or {}).get("in")})

def silence(line):
    """The seconds of a silent line, held to QUIET_S (QUIET_AT_S where the line carries its time or opens such a scene); None = a line that is spoken."""
    m = QUIET.match(str((line or {}).get("say") or ""))
    if not m: return None
    n = re.findall(r"\d+(?:\.\d+)?", m.group(1).rsplit(",", 1)[-1])
    return min(QUIET_S[1] if at_of(line) is None and in_of(line) is None and not line.get("opens") else QUIET_AT_S, max(QUIET_S[0], float(n[-1]) if n else 0.0))

def spoken_lines(lines): return [l for l in lines if silence(l) is None]

def _more_voices():
    """The cast's voices beyond storysound.CAST are in it while the film is spoken."""
    import contextlib
    from whatifs import storysound as SS
    @contextlib.contextmanager
    def laid():
        was = dict(SS.CAST); SS.CAST.update(CAST_MORE)
        try: yield
        finally: SS.CAST.clear(); SS.CAST.update(was)
    return laid()

def pieces(lines, breath=None):
    """[[line numbers]] of the pieces it is spoken in: VOICE_S seconds at most each, by the words; under the breath (breath.py) a piece ends at the end of a passage, never inside one. A silent line is in none."""
    runs, t = [[]], 0.0
    for passage in BR.passages(BR.of_lines(lines)) if (BR.on() if breath is None else breath) else [[i] for i, l in enumerate(lines) if silence(l) is None]:
        n = sum(len(lines[i]["say"].split()) / ST.WPS + 0.4 + _hold(lines[i]) for i in passage)
        if runs[-1] and t + n > VOICE_S: runs.append([]); t = 0.0
        runs[-1] += passage; t += n
    return [r for r in runs if r]

def _hold(l):
    """Job 82: comicwrite's line "hold", the silence after it (code puts it in; nothing more is bought): the writer's own rule, so a line of a big moment holds longer."""
    from whatifs import comicwrite as CW
    return CW._hold(l)

def hold_in(x, rate, got, holds):
    """Job 82: a piece's wave with each line's hold of silence put in after its last word: (wave, [seconds each line of the piece moves later], seconds put in)."""
    import numpy as np
    parts, prev, shift, moved = [], 0, 0.0, []
    for j, h in enumerate(holds):
        moved.append(shift); u = got[j] if j < len(got) else None; n = int(round(h * rate)) if rate else 0
        if n and u:
            c = min(len(x), max(prev, int(round(float(u["end"]) * rate)))); parts += [x[prev:c], np.zeros(n, x.dtype)]; prev = c; shift += n / rate
    return (np.concatenate(parts + [x[prev:]]) if parts else x), moved, shift

def rests(lines, ids, got, at, secs, quiet, zero=None):
    """The silence after each line of a piece that begins at `at`: ([seconds], {silent line: its start}). A line's hold and the silent lines after it; and where the paper carries its own times, what is still missing until the
    next line's: the words land on their second and the time between them stays for the deed. Words that need longer than their time push the next line on; the rests after it win that back.
    zero = {"t": the second the newest scene made by hand began}, kept from piece to piece: the times "in" count from it (27 Dec 2026: with a second of the whole film on every line, each quick reply waited for it)."""
    out, laid, shift = [], {}, 0.0; zero = {} if zero is None else zero
    def due(l): return at_of(l) if at_of(l) is not None else zero["t"] + in_of(l) if in_of(l) is not None and "t" in zero else None
    for j, i in enumerate(ids):
        u = got[j] if j < len(got) else None; e = b = (u["end"] if u else 0.0) + at + shift; b += _hold(lines[i]); k = i + 1
        if lines[i].get("opens") and u: zero["t"] = u["start"] + at + shift
        while k in quiet:
            laid[k] = max(b, due(lines[k]) or 0.0); b = laid[k] + quiet[k]
            if lines[k].get("opens"): zero["t"] = laid[k]
            k += 1
        if u and k < len(lines) and due(lines[k]) is not None:
            n = got[j + 1]["start"] if j + 1 < len(ids) and j + 1 < len(got) else secs
            b = max(b, e + due(lines[k]) - (n + at + shift))
        out.append(b - e); shift += out[-1] if u else 0.0
    return out, laid

def _voiced_piece(units, count):
    return len(units) == count and all(
        any(w.get("w") and w["e"] > w["s"] for w in unit.get("words") or [])
        for unit in units
    )


def _voiced_again(v, say, count):
    """K37: a piece in which another voice stood in for a refused one is spoken once more before it is kept; the first stays where the second is no better."""
    try: two = say()
    except Exception as x: log(f"a voice piece was not spoken once more ({scrub(x)[:100]})", "WARN"); return v
    better = _voiced_piece(two["timeline"]["units"], count) and len(two["timeline"].get("eleven_notes") or []) < len(v["timeline"].get("eleven_notes") or [])
    return two if better else v


def _one_model(p, lines, wd):
    """1 Jan 2027: ONE FILM, ONE VOICE MODEL (p["voice_model"]). A film with paid pieces stays with the model they were spoken by; where that one was ended before its last piece, all of it is spoken anew by the one that speaks now."""
    from whatifs import filmmodels as FMD, looks as LK
    first = os.path.join(wd, "voice0.json"); had, now_ = p.get("voice_model") or LK.voice_pick()[0], LK.voice_now()[0]
    if os.path.exists(first) and had != now_:
        with open(first, encoding="utf-8") as f: n = len(pieces(lines, bool(json.load(f).get("breath"))))
        if FMD.voice_gone(had) and not all(os.path.exists(os.path.join(wd, f"voice{k}.json")) for k in range(n)):
            log(f"comic film {p['id']}: the model that spoke its first pieces was ended: it is spoken anew, whole, by the second", "WARN", p["id"])
            for what in SF._rows(p):
                if re.fullmatch(r"voice(\d+|_calls|_reels)", what): SPL._row(SF.MADE, f"{p['id']}|{what}", short_id="")
            for name in os.listdir(wd):
                if re.fullmatch(r"voice(\d+|_calls|_reels)\.(json|wav)", name): os.remove(os.path.join(wd, name))
            for k in ("reels_asked", "calls_asked", "calls_done"): p.pop(k, None)
        else: now_ = had
    p["voice_model"] = now_

def _call_most(p):
    """The longest a voice may be with its calls in it: what its own road asks of a voice, never the room a voice that is paid and too long gets (LENGTH_OFF, LONG_MOST_S, ownshort's 2 s). No room = no call."""
    from whatifs import ownshort as OS
    return OS.SECONDS[1] if p.get("step") == "own" else length_of(p)[1]

@_by_its_teller
def speak(p, lines, wd, people=(), now=None, paper=None, pays=None, room=None):
    """Every line spoken by the story road's voices, a piece at a time (pieces), each piece kept at once (voice<k>) and asked for at the money stop; then joined (as setfilm.speak): {"seconds", "units", "clock"}
    and voice.wav. The clock: {"words": [{"w","t0","t1"}], "lines": [{"first","last","who"}]}. A silent line is bought from nobody: so many seconds of silence, and one wordless entry of its own in the clock."""
    import numpy as np, soundfile as sf
    from whatifs import looks as LK, steward as STW, storymix as MX, storyvoice as SV, voice as V
    _one_model(p, lines, wd)
    if not os.path.exists(os.path.join(wd, "voice0.json")): p["hero_new"] = 1; p["ear_due"] = 1; p["reels_due"] = 1; p["calls_due"] = 1; p["uneven"] = int(BR.uneven()); p["plain"] = int(BR.plain())      # a film with paid voices from before the ear keeps them unheard; one film, one reading: the pieces already paid and the rest
    breath = None
    if os.path.exists(os.path.join(wd, "voice0.json")):      # the pieces already paid stay as they were cut
        with open(os.path.join(wd, "voice0.json"), encoding="utf-8") as f: breath = bool(json.load(f).get("breath"))
    swag = BR.nature(p, paper); told = paper; hum = MX.voice(paper); paper = paper if p.get("hero_new") else None
    from whatifs import flagged as FG
    was_ = FG.as_cut(p, lines); runs = pieces(was_) if breath is None else pieces(was_, breath); cast = _cast(lines, people, paper); units, waves, at, rate, zero = [], [], 0.0, 0, {}; words = lambda k: sum(len(lines[i]["say"].split()) for r in runs[k:] for i in r) / ST.WPS
    def piece_words(k): return sum(len(lines[i]["say"].split()) for i in runs[k]) / ST.WPS
    quiet = {i: s for i, l in enumerate(lines) if (s := silence(l)) is not None}
    def after(i):      # the silent lines that follow line i (-1 = that open the film)
        k = i + 1
        while k in quiet: yield k; k += 1
    def hush(i, a):
        units.append({"line": i, "who": "", "start": round(a, 3), "end": round(a + quiet[i], 3), "words": [{"w": "", "s": round(a, 3), "e": round(a + quiet[i], 3)}]}); return a + quiet[i]
    for i in after(-1):
        if lines[i].get("opens"): zero["t"] = at
        at = hush(i, at)
    lead = at
    before = ()
    for k, run in enumerate(runs):
        if k and p.get("uneven"): before = SV.last_marks(dict(_story([dict(lines[i], cut=True) if i + 1 in quiet else lines[i] for i in runs[k - 1]], people, cast, paper), power=swag, uneven=True, plain=bool(p.get("plain")), first=k == 1, before=before, **hum))
        js, wav = (os.path.join(wd, f"voice{k}.{e}") for e in ("json", "wav"))
        if not os.path.exists(js):
            SF._clock(MINUTES["voice"])
            if p.get("step") == "speaking": _voices_hold(p, [lines[i] for i in run], [lines[i] for r in runs[k + 1:] for i in r] + second(lines) + chorus(lines), people)
            else:
                cur = piece_words(k); later = max(0.0, words(k) - cur)
                (pays or _pays)(p, f"the voices from piece {k + 1}", lambda q: voice_inr(cur, (q.get("flags") or {}).get("cheap"), most=True) + voice_inr(later, (q.get("flags") or {}).get("cheap")), "voice")
            _sent(p, f"voice{k}")
            try:
                from whatifs import eleven as EL
                with _more_voices(), (_cheap() if (p.get("flags") or {}).get("cheap") else LK.voice_pinned(p["voice_model"])):
                    told_ = _story([dict(lines[i], cut=True) if i + 1 in quiet else lines[i] for i in run], people, cast, paper, p.get("lift"), p.get("kid")); say = lambda to: SV.speak(dict(told_, power=swag, **hum, uneven=bool(p.get("uneven")), plain=bool(p.get("plain")), first=k == 0, before=before, room=room or (lambda n: _fits(p, n + voice_inr(words(k), (p.get("flags") or {}).get("cheap")), "voice"))), p["id"], os.path.join(wd, to))
                    v = say(f"voice_{k}")
                    if any(not n.startswith(EL.KID_NOTE) for n in v["timeline"].get("eleven_notes") or []): v = _voiced_again(v, lambda: say(f"voice_{k}_again"), len(run))
                if not _voiced_piece(v["timeline"]["units"], len(run)):
                    raise V.NewVoiceOnce("the voice piece lacks a spoken line or its word times")
            except V.NewVoiceOnce as e:
                _back_in(p); fault = STW.account_fault(e)
                from whatifs import eleven as EL, filmmodels as FMD
                if VOICE_GONE.search(str(e)) and not FMD.voice_second(p["voice_model"]):      # JOB K22: no wait mends this one, and no second model stands ready
                    p["voice_gone"] = True; _keep(p); FMD.voice_ended(EL.TTS["v4"], "gone")
                elif fault != "money": _away(p, "voice", f"The comic film '{p['title']}' waits at voice piece {k + 1}: the voice seller did not answer ({scrub(e)[:120]}). Paid pieces are kept and it goes on by itself.", now, at_once=fault == "key")
                raise Waits(f"the voice seller did not answer ({scrub(e)[:120]}): next job resumes from piece {k + 1}")
            if new := FG.changed(told_, [lines[i] for i in run]): FG.lay(p, lines, told, {run[j]: t for j, t in new.items()}); _keep(p); log(f"comic film {p['id']}: {len(new)} lines of voice piece {k + 1} were told anew, the seller would not say them: the script says what is spoken", "INFO", p["id"])
            from whatifs import eleven as EL, worse as WS
            if kid := {str(w).upper(): s for w, s in (v["timeline"].get("eleven_voices") or {}).items() if str(w).upper() in {f["id"].upper() for f in told_["figures"] if f.get("own")}}: p["kid"] = {**(p.get("kid") or {}), **kid}      # a girl who lost her own voice keeps the one behind it to the end
            if v["timeline"].get("lift"): p["lift"] = {**v["timeline"]["lift"], **(p.get("lift") or {})}      # kept with the paper (_back_in)
            for n in v["timeline"].get("lift_odd") or []: WS.note(p, "voice_fit", n)
            for n in v["timeline"].get("eleven_notes") or []: WS.note(p, "other_voice", n)      # K37: a voice that stood in for a refused one is on the film's record
            x, r = sf.read(v["wav"], dtype="float32"); x = x if x.ndim == 1 else x.mean(1); size = int(round(v["seconds"] * r)); sf.write(wav, np.pad(x[:size], (0, max(0, size - len(x)))), r)
            with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump({"seconds": v["seconds"], "units": v["timeline"]["units"], "own_words": True, **({"breath": True} if any("passage" in u for u in v["timeline"]["units"]) else {})}, f)
            SF._store(p, f"voice{k}", wd, [os.path.basename(js), os.path.basename(wav)]); _back_in(p)
        with open(js, encoding="utf-8") as f: v = json.load(f)
        got = v["units"]
        if not _voiced_piece(got, len(run)):
            raise Held(f"the kept voice piece {k + 1} lacks a spoken line or its word times")
        x, rate = sf.read(wav, dtype="float32")
        if not v.get("own_words"):      # K30 J: a piece kept from before may hold speech that no word of it covers
            x, got, gone, _clock = SV.written_only(x, rate, got, [lines[i] for i in run]); v["seconds"] = round(v["seconds"] - gone, 3)
        if BR.on():      # K43d: the narrator's breaths softer, on the voice that is paid
            try: x = BR.quiet_breaths(x, rate, got, [lines[i] for i in run])
            except Exception as e: log(f"comic film {p['id']}: the breaths of voice piece {k + 1} stay as they were spoken ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
        rest, laid = rests(lines, run, got, at, v["seconds"], quiet, zero); x, moved, put = hold_in(x, rate, got, rest); waves.append(x)
        for j, i in enumerate(run):
            u = got[j]; a = at + moved[j]
            units.append({"line": i, "who": lines[i].get("who") or "", "start": round(u["start"] + a, 3), "end": round(u["end"] + a, 3),
                          "words": [{"w": w["w"], "s": round(w["s"] + a, 3), "e": round(w["e"] + a, 3)} for w in u["words"]], **({"take": f"{k}.{u['passage']}"} if "passage" in u else {}), **({"lands": True} if u.get("lands") else {})})
            for q in after(i): hush(q, laid[q])
        at = round(at + v["seconds"] + put, 3)
    if runs and p.get("step") != "speaking":      # 2 Jan 2027: the lines that close its planned reels, one more piece of this sitting and no part of the film
        from whatifs import reelclose as RC
        def closing(ls, to):
            marks = SV.last_marks(dict(_story([lines[i] for i in runs[-1]], people, cast, paper), power=swag, uneven=True, plain=bool(p.get("plain")), first=len(runs) == 1, before=before, **hum)) if p.get("uneven") else ()
            with _more_voices(), (_cheap() if (p.get("flags") or {}).get("cheap") else LK.voice_pinned(p["voice_model"])):
                return SV.speak(dict(_story(ls, people, cast, paper, p.get("lift"), p.get("kid")), power=swag, **hum, uneven=bool(p.get("uneven")), plain=bool(p.get("plain")), first=False, before=marks, room=room or (lambda n: _fits(p, n, "voice"))), p["id"], os.path.join(wd, to))
        RC.speak(p, told, [lines[i] for i in runs[-1]], wd, closing, pays or _pays)
    from whatifs import calls as CALL      # 2 Jan 2027: who calls in the story calls in words of his own
    try:
        if runs and p.get("step") != "speaking" and p.get("calls_due") and (said_ := CALL.find(lines, told, narrator(p, told))[:1 if p.get("step") == "own" else CALL.MOST]) and (said_ := CALL.room(said_, at, _call_most(p))):
            def calling(ls, to):
                used = set(cast.values()); more = {w: v if v not in used else next((x for x in (*VOICES, *CAST_MORE, *KINDS) if KINDS.get(x) == KINDS.get(v) and x not in used), v) for w, v in _cast([*lines, *ls], people, told).items() if w not in cast}
                with _more_voices(), (_cheap() if (p.get("flags") or {}).get("cheap") else LK.voice_pinned(p["voice_model"])):
                    return SV.speak(dict(_story(ls, people, {**more, **cast}, told, p.get("lift"), p.get("kid")), plain=bool(p.get("plain")), as_is=True, room=room or (lambda n: _fits(p, n, "voice"))), p["id"], os.path.join(wd, to))
            CALL.speak(p, said_, {c["name"].casefold(): c for c in paper_people(told, lines, narrator(p, told))}, wd, calling, pays or _pays, room)
    except Exception as e: log(f"comic film {p['id']}: nobody calls in it ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    if lead: waves.insert(0, np.zeros(int(round(lead * (rate or 48000))), np.float32))
    wave = np.concatenate(waves) if waves else np.zeros(1, np.float32)
    units = heard(units, wave, rate or 48000); wave = _level_join(wave, units, lines, rate or 48000)      # the words as heard, then one level a speaker: both before the clock (and the captions from it) is made
    alone, great, still = [], set(), []
    if BR.on() and S("LAST_MENDS_ON", bool):
        try: was = len(wave); wave, units = BR.shorter(wave, units, lines, rate or 48000, swag); at += (len(wave) - was) / (rate or 48000)      # where the telling is slower than that of films that win, a pause gives way
        except Exception as e: log(f"comic film {p['id']}: its slow stretches keep their pauses ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    if BR.on():      # K43d: one loudness and one nearness for the narrator, and room after his great deeds
        try:
            wave = BR.one_voice(wave, units, lines, rate or 48000); wave = BR.other_voices(wave, units, lines, rate or 48000) if BR.new_sound() else wave; wave = BR.deep_voices(wave, units, lines, rate or 48000); was = len(wave)
            wave = BR.no_voice_under(wave, units, lines, rate or 48000)      # raise-only, on the joined voice
            wave, units, alone = BR.room_for_the_blow(wave, units, lines, rate or 48000); wave, units, alone, still = BR.greatest_quiet(wave, units, lines, rate or 48000, alone); at += (len(wave) - was) / (rate or 48000)
            great = _orders_of({"lines": lines, "paper": told}, clock_of(units)) if BR.new_sound() else set(); wave = BR.great_words(wave, units, great, rate or 48000)
        except Exception as e: log(f"comic film {p['id']}: its narrator's voice stays as it was joined ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    called = []
    if (had := CALL.kept(wd))[0]:
        try: was = len(wave); wave, units, alone, still, called = CALL.lay(wave, units, *had, lines, rate or 48000, alone, still, _call_most(p)); at += (len(wave) - was) / (rate or 48000)
        except Exception as e: log(f"comic film {p['id']}: its calls found no place ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    wave, units, cut = trim_first(wave, units, rate or 48000)      # counted on 23 films, 27 Dec 2026: the first word starts within FIRST_WORD_MAX_S at its full level; the silence before it is cut and the clock moves with it
    sf.write(os.path.join(wd, "voice.wav"), wave, rate or 48000)
    from whatifs import sameman as SMN, voiceear as VE
    if SMN.on() and p.get("step") == "voice": SMN.keep(p, units, wd)      # is he the same man as in the films before? known before a picture is paid
    if VE.on() and p.get("ear_due") and p.get("step") == "voice" and not p.get("voice_ear"):      # heard once, before a picture is paid; a passage that is spoken again changes its piece, and the joining costs nothing
        def anew(ids, tones, to):
            with _more_voices(), (_cheap() if (p.get("flags") or {}).get("cheap") else LK.voice_pinned(p["voice_model"])):
                return SV.speak(dict(_story([dict(lines[i], **({"cut": True} if i + 1 in quiet else {}), **({"tone": tones[i]} if i in tones else {})) for i in ids], people, cast, paper), power=swag, **hum, uneven=bool(p.get("uneven")), plain=bool(p.get("plain")), first=0 in ids, as_is=True), p["id"], os.path.join(wd, to), anew=1)
        if VE.mend(p, lines, units, wd, anew, people): return speak(p, lines, wd, people, now, told)
    clock = clock_of(units); tell_pace(p, lines, clock)
    if S("ONE_VOICE_ON", bool): _name_far_voices(wave, units, lines, rate or 48000, p["id"])
    if great: clock["great_words"] = sorted(great)      # what the mix may trust: a voice made before 1 Jan 2027 has no louder word
    if alone: clock["alone"] = [[i, round(a - cut, 3), round(b - cut, 3)] for i, a, b in alone]
    if still: clock["still"] = [[round(a - cut, 3), round(b - cut, 3)] for a, b in still]      # the quiet round the greatest line (breath.greatest_quiet)
    if called:
        for c in called: CALL.shift(c, lambda t: t - cut)
        clock["calls"] = called
    return {"seconds": round(at - cut, 3), "units": units, "clock": clock}

def _name_far_voices(wave, units, lines, rate, fid):
    """Name in the log every line whose voice stands far off its own speaker's; it stays as told, nothing is spoken again."""
    at = lambda s: max(0, int(round(s * rate))); who = lambda i: str((lines[i] if 0 <= i < len(lines) and isinstance(lines[i], dict) else {}).get("who") or "")
    try:
        feats = {u["line"]: (who(u["line"]), voice_of(wave[at(u["start"]):at(u["end"])], rate)) for u in units if isinstance(u.get("line"), int) and any(w.get("w") for w in u.get("words") or [])}
        for i, d in sorted(far_off(feats).items()): log(f"comic film {fid}: line {i + 1} stands far off its speaker's voice ({d:g} spreads); it stays as told", "WARN", fid)
    except Exception as e: log(f"comic film {fid}: its voices were not compared ({type(e).__name__}: {scrub(e)[:80]})", "WARN", fid)

def _orders_of(script, clock):
    """The lines (their numbers) in which the hero's own word does the deed, the loudest few of the film: they are spoken louder than all else, stand on the picture and are not talked down by the music."""
    from whatifs import eyelaws as EY, stagesound as SO
    lines = script.get("lines") or []; return {o["line"] for _t, _c, o in EY.loudest([(o["t0"], bool(o["climax"]), o) for o in SO._power_orders(script, clock)])} if lines else set()

def clock_of(units):
    words, out = [], []
    for u in units:
        first = len(words); words += [{"w": w["w"], "t0": w["s"], "t1": w["e"]} for w in u["words"]]
        out.append({"first": first, "last": len(words) - 1, "who": u["who"]})
    return {"words": words, "lines": out}


def trim_first(wave, units, rate):
    """Counted on 23 films, 27 Dec 2026: cut the silence before the voice's first word so it starts within FIRST_WORD_MAX_S of the first frame (kept FIRST_WORD_LEAD_S of lead, at the level _level_join gave it: no fade is laid on it). (wave, units, seconds cut); a film whose first word already starts in time is unchanged. No sound is made up."""
    import copy
    spoken = [float(w["s"]) for u in units or [] for w in (u.get("words") or []) if str(w.get("w") or "").strip()]
    if not spoken or not rate: return wave, units, 0.0
    head = next((u for u in units if u.get("words")), None)      # a silence the script itself wrote before its first word (a SILENCE line) is kept: it is no lead-in of the voice
    if head and not any(str(w.get("w") or "").strip() for w in head["words"]): return wave, units, 0.0
    t0 = min(spoken)
    if t0 <= FIRST_WORD_MAX_S: return wave, units, 0.0
    cut = int(round((t0 - FIRST_WORD_LEAD_S) * rate)); shift = cut / float(rate); out = []
    for u in units or []:
        v = copy.deepcopy(u); v["start"] = round(max(0.0, float(v.get("start") or 0) - shift), 3); v["end"] = round(float(v.get("end") or 0) - shift, 3)
        if v["end"] < 0: continue
        for w in v.get("words") or []:
            w["s"] = round(max(0.0, float(w.get("s") or 0) - shift), 3); w["e"] = round(max(w["s"], float(w.get("e") or 0) - shift), 3)
        out.append(v)
    return wave[cut:], out, round(shift, 3)

def _upper(levels):
    """The speaking level of a file: the RMS level of its upper quarter of steps (so a file spoken for less than a quarter of its length still has one)."""
    import numpy as np
    s = np.sort(np.asarray(levels, np.float64))[::-1]; k = max(1, int(np.ceil(len(s) / 4)))
    return float(np.sqrt(np.mean(s[:k] ** 2))) if len(s) else 0.0

def heard(units, x, rate):
    """The units as they are heard in the joined voice x at rate: every spoken word laid inside the sound of its own line. Steps of 10 ms (RMS, lightly smoothed); speaking level = the upper quarter of the file's own steps; silent = over 30 dB under it for at least 60 ms. A line's first word begins at its sound's first step and its last ends at its sound's last step, the words between scaled with them; a word lying wholly in a silence of over 0.25 s is put on the nearest sound of its line. No word is lost or overlaps the next, and wordless silent entries are untouched. A file with no such silence inside the spoken span has no sound edge to find: the units stand as they were."""
    import copy
    import numpy as np
    if any(u.get("take") for u in units or []):      # the breath: the lines of one take run into each other, so they are fitted to their sound as one
        runs = []
        for u in units:
            if u.get("take") and runs and runs[-1][-1].get("take") == u["take"]: runs[-1].append(u)
            else: runs.append([u])
        whole = [dict({k: v for k, v in g[0].items() if k != "take"}, end=g[-1]["end"], words=[w for u in g for w in u["words"]]) for g in runs]; out = []
        for g, was, got in zip(runs, whole, heard(whole, x, rate)):
            at = 0
            for u in g:
                ws = got["words"][at:at + len(u["words"])]; at += len(u["words"]); out.append(dict(u, words=ws) if got["words"] == was["words"] or not ws else dict(u, words=ws, start=ws[0]["s"], end=ws[-1]["e"]))
        return out
    out = copy.deepcopy(units)
    try: rate = float(rate)
    except (TypeError, ValueError): return out
    if rate <= 0 or not out: return out
    a = np.asarray(x, np.float64)
    if a.ndim > 1: a = a.mean(1) if a.shape[0] >= a.shape[1] else a.mean(0)
    a = a.ravel(); frame = max(1, int(round(rate * 0.01))); fs = frame / rate; m = len(a) // frame
    if m < 6: return out
    r = np.sqrt(np.mean(a[:m * frame].reshape(m, frame) ** 2, axis=1))
    if m >= 3: r = np.convolve(np.pad(r, (1, 1), mode="edge"), [0.25, 0.5, 0.25], mode="valid")
    ref = _upper(r)
    if ref <= 1e-12: return out
    raw = r < ref * 10 ** (-30 / 20); silent = np.zeros(m, bool); runs = []; i = 0
    while i < m:
        if not raw[i]: i += 1; continue
        j = i
        while j < m and raw[j]: j += 1
        if j - i >= 6: silent[i:j] = True; runs.append((i * fs, j * fs))
        i = j
    sounds = []; i = 0
    while i < m:
        if silent[i]: i += 1; continue
        j = i
        while j < m and not silent[j]: j += 1
        sounds.append((i * fs, j * fs)); i = j
    lines = []
    for k, u in enumerate(out):
        ws = u.get("words") or []
        if not ws or not any(str(w.get("w") or "").strip() for w in ws if isinstance(w, dict)): continue
        try:
            got = [w for w in ws if str(w.get("w") or "").strip()]; s0, e0 = float(got[0]["s"]), float(got[-1]["e"]); [float(w["s"]) or float(w["e"]) for w in ws]
        except (KeyError, TypeError, ValueError, AttributeError): continue
        if e0 > s0: lines.append((k, s0, e0))
    if not lines or not sounds: return out
    lo, hi = min(s for _k, s, _e in lines), max(e for _k, _s, e in lines)
    if not any(b > lo and a < hi for a, b in runs): return out              # no silence inside the spoken span: no edge to find
    long_sil = [(a, b) for a, b in runs if b - a > 0.25 + 1e-9]
    groups = {k: [] for k, _s, _e in lines}
    for iv in sounds:
        c = (iv[0] + iv[1]) / 2; groups[min(lines, key=lambda z: (max(0.0, z[1] - c, c - z[2]), abs(c - (z[1] + z[2]) / 2), z[0]))[0]].append(iv)      # RULES 54: to the line it lies in, else the nearest edge: by the middles alone a long told passage lost its last words to the short line after it, and stood three seconds early
    for k, s0, e0 in lines:
        if not any(b > s0 and a < e0 for a, b in runs): continue              # its claimed words lie inside its sound with no silence among them: nothing to mend
        def gap(iv):
            return 0.0 if iv[0] < e0 and iv[1] > s0 else max(s0 - iv[1], iv[0] - e0)
        cand = [iv for iv in groups[k] if gap(iv) <= 0.65] or groups[k] or [min(sounds, key=lambda iv: abs((iv[0] + iv[1]) / 2 - (s0 + e0) / 2))]
        A, B = cand[0][0], cand[-1][1]
        A, B = max([A] + [out[kk]["words"][-1]["e"] for kk, s, _e in lines if s < s0]), min([B] + [s for _k, s, _e in lines if s > s0])      # never into the words of the line before it or after it
        if B <= A or e0 <= s0: continue
        ratio = (B - A) / (e0 - s0)
        near = A >= s0 - 0.75 and B <= e0 + 0.75 and A <= e0 and B >= s0
        alone = 0.5 <= ratio <= 2.0 and not any(A < e and B > s for kk, s, e in lines if kk != k)
        if not ((near or alone) and 0.2 <= ratio <= 5.0): continue
        scale = (B - A) / (e0 - s0); targets = []
        for w in out[k]["words"]:
            s = min(B, max(A, A + (float(w["s"]) - s0) * scale)); e = min(B, max(s, A + (float(w["e"]) - s0) * scale)); targets.append([s, e])
        for t in targets:                                                    # a word wholly in a long silence goes to its line's nearest sound
            s, e = t
            if not any(s >= a - 1e-9 and e <= b + 1e-9 for a, b in long_sil): continue
            iv = min(cand, key=lambda z: (0.0 if z[0] < e and z[1] > s else max(s - z[1], z[0] - e), 0 if z[0] >= e else 1, z[0]))
            if iv[0] >= e: t[0], t[1] = iv[0], min(iv[1], iv[0] + (e - s))
            else: t[1], t[0] = iv[1], max(iv[0], iv[1] - (e - s))
        placed, prev = [], A
        for s, e in targets:                                                 # order kept, none overlaps the next, all inside [A, B]
            ns = max(s, prev, A); ne = min(B, ns + max(0.0, e - s)); placed.append([round(ns, 3), round(max(ns, ne), 3)]); prev = placed[-1][1]
        for _pass in range(3):                                               # the rounding cannot give an overlap back
            for jw in range(len(placed)):
                if jw and placed[jw][0] < placed[jw - 1][1]: placed[jw][0] = placed[jw - 1][1]
                if placed[jw][1] < placed[jw][0]: placed[jw][1] = placed[jw][0]
            for jw in range(len(placed) - 1, -1, -1):
                nxt = placed[jw + 1][0] if jw + 1 < len(placed) else B
                if placed[jw][1] > nxt: placed[jw][1] = nxt
                if placed[jw][0] > placed[jw][1]: placed[jw][0] = placed[jw][1]
        for w, (s, e) in zip(out[k]["words"], placed): w["s"], w["e"] = s, e
        if placed: out[k]["start"], out[k]["end"] = placed[0][0], placed[-1][1]
    return out

def _level_join(wave, units, lines, rate):
    """The joined voice with each line at its speaker's median (storyvoice.speaker_gains on the lines as heard, tones from the paper): the same gain in every piece, so a speaker does not jump between pieces either."""
    import numpy as np
    from whatifs import storyvoice as SV
    a = np.asarray(wave); parts, spans, who, tones, takes = [], [], [], [], []
    for u in units:
        if not any(str(w.get("w") or "").strip() for w in (u.get("words") or []) if isinstance(w, dict)): continue
        try: i, j = int(round(float(u["start"]) * rate)), int(round(float(u["end"]) * rate))
        except (KeyError, TypeError, ValueError): continue
        i, j = max(0, i), min(len(a), j)
        if j - i < max(1, int(round(0.05 * rate))): continue
        if u.get("take") and takes and takes[-1] == u["take"]:      # the breath: one gain a take
            spans[-1] = (spans[-1][0], j); parts[-1] = np.asarray(a[spans[-1][0]:j]); continue
        takes.append(u.get("take")); li = u.get("line"); parts.append(np.asarray(a[i:j])); spans.append((i, j)); who.append(str(u.get("who") or "")); tones.append(str((lines[li] or {}).get("tone") or "") if lines and isinstance(li, int) and 0 <= li < len(lines) and isinstance(lines[li], dict) else "")
    if not parts: return wave
    out = np.array(a, copy=True)
    for (i, j), g in zip(spans, SV.speaker_gains(parts, who, tones)):
        if not g: continue
        gain = 10 ** (g / 20); seg = np.asarray(out[i:j], np.float64) * gain; env = np.ones(j - i); f = min(int(round(0.005 * rate)), (j - i) // 2)
        if f > 0: env[:f] = np.linspace(0, 1, f); env[-f:] = np.linspace(1, 0, f)
        out[i:j] = (np.asarray(out[i:j], np.float64) * (1 - env) + seg * env).astype(out.dtype) if env.min() < 1 else seg.astype(out.dtype)
    peak = float(np.max(np.abs(out))) if len(out) else 0.0
    return out * np.float32(0.99 / peak) if peak > 0.99 else out      # a boosted quiet line never clips the written file; every line goes down together, so their levels stand

def _talk_gain(voice, rate, n):
    """The bed's gain while somebody talks: TALK_DUCK_DB lower, reached in TALK_ATTACK_S and back in TALK_RELEASE_S (10 ms steps on the voice's own level, ramps in dB: no pumping)."""
    import numpy as np
    g = np.ones(max(0, int(n)))
    try: rate = float(rate)
    except (TypeError, ValueError): return g
    if rate <= 0 or not len(g): return g
    v = np.asarray(voice, np.float64)
    if v.ndim > 1: v = v.mean(1) if v.shape[0] >= v.shape[1] else v.mean(0)
    v = v.ravel(); frame = max(1, int(round(rate * 0.01))); fs = frame / rate
    m = int(np.ceil(max(len(g) / rate, len(v) / rate) / 0.01)) if (len(g) or len(v)) else 0
    if m < 1: return g
    r = np.zeros(m * frame); r[:min(len(r), len(v))] = v[:min(len(r), len(v))]
    lv = np.sqrt(np.mean(r.reshape(m, frame) ** 2, axis=1)); ref = _upper(lv)
    if ref <= 1e-12: return g
    duck = np.zeros(m); cur = 0.0; down = TALK_DUCK_DB * fs / TALK_ATTACK_S; up = TALK_DUCK_DB * fs / TALK_RELEASE_S
    for i, x in enumerate(lv > ref * 10 ** (-30 / 20)):
        cur = max(-TALK_DUCK_DB, cur - down) if x else min(0.0, cur + up); duck[i] = cur
    fg = 10 ** (duck / 20); centres = (np.arange(m) + 0.5) * fs
    return np.interp(np.arange(len(g)) / rate, centres, fg, left=float(fg[0]), right=float(fg[-1]))

def _voice_band(x, rate, size=1 << 16):
    """What of x lies where a voice lives (VOICE_LIVES), without a shift in time: block by block, so a long film's bed needs no more memory than a short one's."""
    import numpy as np
    half = size // 2; win = np.hanning(size + 1)[:-1]; heard = np.interp(np.fft.rfftfreq(size, 1 / rate), VOICE_LIVES, (0.0, 1.0, 1.0, 0.0), left=0.0, right=0.0)
    y = np.concatenate([np.zeros(half), x, np.zeros(size)]); out = np.zeros(len(y))
    for i in range(0, len(x) + half, half): out[i:i + size] += np.fft.irfft(np.fft.rfft(y[i:i + size] * win) * heard, size)
    return out[half:half + len(x)]


GAP_UP_DB, GAP_LEAST_S, GAP_IN_S, GAP_OUT_S, GAP_BLOW_S = 4.0, 0.6, 0.35, 0.2, 1.3      # 1 Jan 2027: where nobody speaks for so long the music comes forward by so much more (7 dB over its place under the words), in and out in so long; never so shortly before a blow
def _gap_gain(clock, blows, n, rate):
    """The bed's gain that lets the music be heard where the story breathes: only in gaps of GAP_LEAST_S and more, before the first word and after the last; 1 under every word and in the silence before a blow."""
    import numpy as np
    said = sorted((float(w["t0"]), float(w["t1"])) for w in (clock or {}).get("words") or [] if str(w.get("w") or "").strip()); end = n / rate; t = (np.arange(int(end * 100) + 1) + .5) / 100; g = np.zeros(len(t))
    if not said: return np.ones(n)
    gaps, last = [], 0.0
    for a, b in said: gaps.append((last, a)); last = max(last, b)
    for a, b in gaps + [(last, end)]:
        if b - a < GAP_LEAST_S: continue
        i, j = int(a * 100), int(b * 100) + 1; x = t[i:j]; g[i:j] = np.minimum(1.0 if a <= 0 else np.clip((x - a) / GAP_IN_S, 0, 1), 1.0 if b >= end else np.clip((b - x) / GAP_OUT_S, 0, 1))
    for h in (float(b["t"]) for b in blows or () if b.get("great") or b.get("deep") or b.get("alone")): g *= np.interp(t, [h - GAP_BLOW_S - .3, h - GAP_BLOW_S, h, h + .4], [1.0, 0.0, 0.0, 1.0])
    for a, b in [x[1:] for x in (clock or {}).get("alone") or []] + list((clock or {}).get("still") or []) + [[c["t0"], c["t1"]] for c in (clock or {}).get("calls") or []]: g *= np.interp(t, [float(a) - .1, float(a), float(b), float(b) + .3], [1.0, 0.0, 0.0, 1.0])
    return np.interp(np.arange(n) / rate, t, 10 ** (GAP_UP_DB * g / 20))

def _duck_bed(path, voice_path, clock=None, blows=()):
    """The bed at path ducked under the talk in voice_path, in place (the mix then sets its steady level as before); clock = its words: where nobody speaks for a while the music comes forward (_gap_gain)."""
    import numpy as np, soundfile as sf
    bed, rb = sf.read(path, dtype="float64"); voice, rv = sf.read(voice_path, dtype="float64")
    n = int(round(len(bed) * rv / rb)) if rb else len(bed); g = _talk_gain(voice, rv, n)
    if rb != rv: g = np.interp(np.arange(len(bed)) / rb, np.arange(len(g)) / rv, g, left=float(g[0]) if len(g) else 1.0, right=float(g[-1]) if len(g) else 1.0)
    g = g[:len(bed)]; rest = g ** BODY_SHARE; x = bed if bed.ndim > 1 else bed[:, None]
    for c in range(x.shape[1]): band = _voice_band(x[:, c], rb); x[:, c] = x[:, c] * rest + band * (g - rest)
    if clock: x *= _gap_gain(clock, blows, len(x), rb)[:, None]
    sf.write(path, bed.astype(np.float32), rb)


def _still_bed(path, stretches):
    """Music and room tone go down by HUSH_DB in these stretches of the bed at path, in place: round the greatest line and before the greatest strike. On every road and with every cell; no stretch = untouched."""
    if not stretches: return
    import numpy as np, soundfile as sf
    from whatifs import stagesound as SO
    y, r = sf.read(path, dtype="float64", always_2d=True); t = np.arange(len(y)) / r; g = np.zeros(len(y))
    for a, b in stretches: g = np.maximum(g, np.interp(t, [float(a) - .08, float(a), float(b), float(b) + SO.BACK_S], [0.0, SO.HUSH_DB, SO.HUSH_DB, 0.0]))
    sf.write(path, (y * 10 ** (-g / 20)[:, None]).astype(np.float32), r)


def plan_clock(lines):
    """The clock before there is a voice, laid as the voice will be (rests): its holds, its silent lines and the times a paper carries; the words at comicwrite.WPS, a quarter of a second between two lines."""
    from whatifs import comicwrite as CW
    quiet = {i: s for i, l in enumerate(lines) if (s := silence(l)) is not None}; units, at, zero = [], 0.0, {}
    def hush(i, a): units.append({"who": "", "words": [{"w": "", "s": round(a, 3), "e": round(a + quiet[i], 3)}]})
    for i in range(len(lines)):
        if i not in quiet: break
        if lines[i].get("opens"): zero["t"] = at
        hush(i, at); at += quiet[i]
    for ids in pieces(lines):
        got, t = [], 0.0
        for i in ids: n = len(lines[i]["say"].split()); got.append({"start": t, "end": t + n / CW.WPS}); t += n / CW.WPS + BETWEEN_S
        rest, laid = rests(lines, ids, got, at, t, quiet, zero); shift = 0.0
        for j, i in enumerate(ids):
            a = got[j]["start"] + at + shift; units.append({"who": lines[i].get("who") or "", "words": [{"w": w, "s": round(a + k / CW.WPS, 3), "e": round(a + (k + 1) / CW.WPS, 3)} for k, w in enumerate(lines[i]["say"].split())]}); shift += rest[j]; q = i + 1
            while q in quiet: hush(q, laid[q]); q += 1
        at += t + shift
    return clock_of(units)

def pace_faults(lines, clock=None):
    """A paper (or, with clock, its voices as they are spoken) against the pace of the films that win (comicwrite.pace), and each reply that waits though nothing is said to happen: "line 7: ..."."""
    from whatifs import comicwrite as CW
    clock = clock or plan_clock(lines); T, _end = CW.times(clock); F = [f for _t, f in CW.pace(clock)]
    if not CW.paced(clock): return F
    for i, (a, b) in enumerate(zip(lines, lines[1:])):
        gap = T[i + 1][0] - T[i][1] - _hold(a)
        if silence(a) is None and silence(b) is None and in_of(b) is None and gap > REST_MOST_S + 1e-6: F.append(f"line {i}: {gap:.1f} s of rest before the reply, at most {REST_MOST_S:g} without a hold")
    return F

def tell_pace(p, lines, clock):
    """The voices as they are spoken against the same law: told and kept with the paper ("pace"), it stops nothing (they are paid): the desk shortens holds and silent lines before the pictures are drawn."""
    F = pace_faults(lines, clock)
    if F and p.get("pace") != F[:6]: p["pace"] = F[:6]; log(f"comic film {p['id']}: its voices are slower than the films that win: {'; '.join(F[:6])}", "WARN", p["id"])
    return F


# ------------------------------------------------------------------ the pictures
def _slug(s): return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")[:40] or "x"

def staged(script):
    """Is this film drawn by our own stage (its paper was written for it: comicwrite, the cell COMIC_DRAWER)? A film keeps the drawer it was written for."""
    return (script or {}).get("drawer") == "stage"

def wanted(script, clock, most=None):
    """[{"key", "file", "words", "who", "uses"}] of the pictures the film would buy: each place, each "picture" row; the most used first (seconds on screen)."""
    from whatifs import comicshots as CS
    if staged(script): return []      # the stage has its own rooms: nothing is bought
    from whatifs import viewer as VW
    note = VW.drawer_note()      # 27 Dec 2026 (the viewer): the lesson book's commonest lame stretches, told to the next film's drawer
    rows, plan = script["rows"], script.get("plan") or {}; sp = CS.spans(rows, clock, FPS); out = {}
    for i, r in enumerate(rows):
        n = max(0, sp[i][1] - sp[i][0]) / FPS if i < len(sp) else 0.0
        if r.get("kind") == "picture" and str(r.get("draw") or "").strip(): key, words = f"pic:{i}", r["draw"]
        else: key, words = r.get("place") or "", f"A wide 16:9 hand-drawn comic background, no people and no letters in it: {r.get('place')}, seen in {r.get('light') or 'day'} light, palette {plan.get('palette') or 'warm'}."
        if not key: continue
        x = out.setdefault(key, {"key": key, "file": ("pic_" + key[4:] if key.startswith("pic:") else "place_" + _slug(key)) + ".png", "words": words + (f" {note}" if note else ""), "who": [], "uses": 0.0}); x["uses"] += n
        x["who"] += [w["person"] for w in r.get("who") or [] if isinstance(w, dict) and w.get("person") and w["person"] not in x["who"]]
    return sorted(out.values(), key=lambda x: -x["uses"])[:max(0, S("COMIC_PICTURES_MOST", int) if most is None else most)]      # the least seen go first when the money cuts (Job 80)

def refs(who):
    """The library's own pictures of these people (comicfig), as the seller's example pictures: at most six."""
    from whatifs import comicfig as CF
    L = CF.library(); lib = CF._folder(None); out = []
    for w in who:
        f = next((x["file"] for x in L["pieces"] if x["person"] == w and x["pose"] == "stand"), None) or next((x["file"] for x in L["pieces"] if x["person"] == w), None)
        if f and os.path.join(lib, f) not in out: out.append(os.path.join(lib, f))
    return out[:6]

def buy(p, x, wd):
    from whatifs import sellers as SL
    return SL.buy(SELLER, x["words"], p["id"], os.path.join(wd, x["file"]), refs=refs(x["who"]))

def places(script, wd):
    """{place or "pic:i": its picture file} of what is there; a place without one is drawn flat by comicshots."""
    return {x["key"]: os.path.join(wd, x["file"]) for x in (script.get("pictures") or []) if os.path.exists(os.path.join(wd, x["file"]))}


# ------------------------------------------------------------------ the sound
def music(mood, n, name):
    """n samples of the mood's music at storysound's rate: the film's own (musicmade), else a piece we have, else made by code."""
    from whatifs import musicmade as MM, storysound as SS
    if (made := MM.track(name, n)) is not None: return made
    y = SS.piece(mood, n, name)
    return y if y is not None else SS.tune(mood, n, SS._rng(name, "comic"))

def _voice_gaps(clock, total, least=0.45):
    """[(from, to)] where the voice is silent for so long: between two lines, and after the last."""
    from whatifs import comicwrite as CW
    try: T = CW.times(clock)[0]
    except Exception: return []
    return [(T[i][1], n) for i in range(len(T)) if (n := T[i + 1][0] if i + 1 < len(T) else total) - T[i][1] >= least]

SOUNDS_LACKED = {}      # {film: {name}}: a sound the plan asks for and no recording gave

def bed(script, clock, total, fid, path, rate):
    """The music under the whole film and each row's recording on the frame its shot begins (storysound's own recordings): written at `rate`. Returns [[seconds, name]] of the sounds laid."""
    import numpy as np, soundfile as sf
    from whatifs import comicshots as CS, eyemend as EYE, score as SC, storysound as SS
    mood, mood_db = SC.one_mood(script, clock, total, MOOD.get(str((script.get("plan") or {}).get("palette") or ""), ""))
    from whatifs import paintfilm as PF
    from whatifs import kit3d as KT
    if PF.is_painted(script) or KT.is_kit(script):      # a painted film: the shots' hits go where the stage's deeds go (apart, lifted over the mix in sound), its rooms and music as a stage film's
        from whatifs import breath as BR, stagesound as SO
        PF2 = PF if PF.is_painted(script) else KT; n = max(2, int(total * SS._SR))
        sp = CS.spans(script["rows"], clock, FPS) if script.get("rows") else []
        try:
            room_wave = SO.rooms(script["rows"], sp, n, SS._rng(fid, "stage"), clock, (), None) if sp else np.zeros(n)
        except Exception as e:
            log(f"comic film {fid}: its rooms were not laid ({scrub(e)[:100]})", "WARN", fid); room_wave = np.zeros(n); SO.SILENT_PLACES.clear(); SOUNDS_LACKED.setdefault(fid, set()).add("the places' own sound")
        if SO.SILENT_PLACES: SOUNDS_LACKED.setdefault(fid, set()).update(f"the place: {w[:40]}" for w in SO.SILENT_PLACES); SO.SILENT_PLACES.clear()
        holds = PF2.breaths(script, {"clock": clock, "seconds": total})      # where the picture holds, taken before the paper is mended below
        heard = EYE.effects(script, [{"t": float(t), "name": name, "gain": 1.0} for t, name in PF2.hits(script, {"clock": clock, "seconds": total})])      # the stranger's sound mends
        for h in heard:      # a sound we have no recording of is played by the nearest of its family: no strong deed is silent
            if (near := SO.nearest(h["name"])) and near != h["name"]: SOUNDS_LACKED.setdefault(fid, set()).add(f"{str(h['name'])[:40]} (played by {near})"); h["name"] = near
        if SC.on(script, total) and not SO.moments(script) and (m := SO.told_moment(script, clock, heard)): script = dict(script, moments=[m])
        strike = SO.deep_strike(script, clock, heard) if SC.on(script, total) else None      # RULES 39: the biggest deed is struck, and the music breaks out on it
        own = PF2.strikes(script, {"clock": clock, "seconds": total}) if PF2 is KT else []      # the kit's own blows (own_sounds): told here by their seconds alone, no recording is laid for them
        mine = next((t for t in own if strike and abs(t - strike[0]) <= 1.5), None)
        if mine is not None: strike = (mine, strike[1], None)
        if SC.on(script, total):
            blow = (strike[0], *SO.hush_window(strike[0], SO.moments(script)[SO.deep_index(SO.moments(script), SO._lines_of(script))], True)) if strike else None
            y, laid = SC.wave(script, clock, total, fid, blow=blow); y = np.asarray(y, dtype=np.float64)[:n]; y = np.pad(y, (0, max(0, n - len(y)))); laid = list(laid or [])
        else:
            y = np.array(music(mood, n, fid), dtype=np.float64)[:n] * 10 ** (mood_db / 20); y = np.pad(y, (0, n - len(y))); laid = []
        y, heard, room_wave = SC.rests(script, clock, total, fid, y, heard, room_wave, [strike[0]] if strike else [])      # a funny place has no music (PLAY_MUSIC_ON)
        SO.LAST.update(notes=[], plan=[], laid=[], left_out=[], blows=[], hush=None, quiet_before=[])
        told = script if SO.moments(script) else dict(script, moments=[m] if (m := SO.told_moment(script, clock, heard)) else [])
        if top := SO.deep_strike(told, clock, heard): SO.LAST["still"] = [[top[0] - BR.GREAT_STILL_S, top[0]]]      # the music is out just before the greatest strike, scored film or not
        plan = []
        if strike:
            t, eff, k = strike
            if k is not None: heard = heard[:k] + heard[k + 1:]      # that hit is the blow: laid once, at the deed's force
            if mine is None:
                SO.LAST["blows"].append({"t": round(t, 3), "name": eff, "deep": True, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False})
                laid.append([round(t, 2), eff]); plan.append({"t": round(t, 3), "name": eff, "whence": "moment", "gain": SOUND_PEAK})
        y = EYE.music_bed(script, clock, y, fid, SS._SR, [h["t"] for h in heard])
        y = y * SO.gone([(a, b) for _i, a, b in clock.get("alone") or []], len(y), SS._SR)      # where a moment is put in no music plays; the place's air goes on
        for h in heard:
            eff = SO._eff_name(h["name"]); x = SS._rec(eff) if eff else None
            if x is None:
                SOUNDS_LACKED.setdefault(fid, set()).add(str(h["name"])[:40])      # K37: on the film's record
                continue
            t = h["t"]
            if SO.in_bed(eff):
                SS._put(y, t, x, SOUND_PEAK * h["gain"]); laid.append([round(t, 2), eff])
            else:
                SO.LAST["blows"].append({"t": round(t, 3), "name": eff, "deep": False, "pitch": 0, "under": SO.LIFT_ROW_DB, "gain": h["gain"], "x": None, "build": False})
                laid.append([round(t, 2), eff])
            plan.append({"t": round(t, 3), "name": eff, "whence": "hit", "gain": SOUND_PEAK * h["gain"]})
        SO.sized(SO.LAST["blows"], PF2.huge(script, {"clock": clock, "seconds": total}))
        great = SO.great_blows([] if PF2 is KT else PF2.strikes(script, {"clock": clock, "seconds": total}), SO.LAST["blows"], _voice_gaps(clock, total))      # RULES 73: the picture strikes, and the sound is as large as what is hit
        struck = [b for b in SO.LAST["blows"] if b["t"] in great]      # the same blows where alone() lays them; the music breaks out on the deepest one (RULES 39): it has its own silence (score) and is not hushed here
        windows = []
        try:      # K43d: the blow alone
            windows = SO.alone(clock, SO.LAST["blows"])
        except Exception as e: log(f"comic film {fid}: no blow is left alone ({type(e).__name__}: {scrub(e)[:80]})", "WARN", fid)
        great = sorted({b["t"] for b in struck} | set(own))
        quiet = None
        if great:      # job 117 lesson 2: before a great blow the music, the air and every other sound are gone, 0.5 to 1 s
            lens = [SO.quiet_before(x, _voice_gaps(clock, total, 0.0)) for x in great]; SO.LAST["quiet_before"] = [(x, q) for x, q in zip(great, lens)]
            quiet = SO.before(great, len(y), SS._SR, lens); y = y * quiet
        if windows: y = y * SO.gone(windows, len(y), SS._SR)      # and what else is in the bed, where a blow stands alone
        room_wave = np.array(room_wave, dtype=np.float64)[:n]
        if quiet is not None: room_wave = room_wave * quiet[:len(room_wave)]      # job 117 lesson 2: the air too
        for a, b in holds:      # the sound holds with the picture: a breath's depth, the room's own sound less (stagesound.hush)
            i, j = max(0, int((a - 0.1) * SS._SR)), min(n, int((b + SO.BACK_S) * SS._SR) + 1); down = np.interp(np.arange(i, j) / SS._SR, [a - 0.1, a, b, b + SO.BACK_S], [0.0, 1.0, 1.0, 0.0])
            y[i:j] *= 10 ** (-SO.BREATH_DB * down / 20); room_wave[i:j] *= 10 ** (-(SO.BREATH_DB - SO.ROOM_UP_DB) * down[:len(room_wave[i:j])] / 20)
        if SO.grow_on():      # Job 93: the great moment is heard coming: it grows, narrows and stops dead where its silence begins; never under a word; nothing bought
            for h, m in SO.grows(script, clock, total, fid):
                z = np.zeros(n); SO.build(z, h, m); y = y + SO.clear_of_words(z, clock, SS._SR); g = m["build"][0]
                laid.append([round(h + g["from"], 2), SO.RISER]); plan.append({"t": round(h + g["from"], 3), "name": SO.RISER, "whence": "build", "gain": SO.BUILD_PEAK * g["gain"]})
        y = y + room_wave
        if SC.on(script, total) and (deep := SC._deep_of(script, clock, total)):      # K19: the silence before the greatest deed holds against every other painted sound too (the rooms stay, as on the stage)
            end = strike[0] if strike else deep[0]; a = end - (deep[0] - deep[1])
            for b in SO.LAST["blows"]:
                if not b["deep"] and not b.get("alone") and a < end and b["t"] < end - 1e-3: b.update(quiet=(a, end), great=False)      # not the deed itself
        marks = SO._power_orders(script, clock) if SO._mark_on() else []
        pz = SO.power_sound(SS._SR) if marks else None
        for mk in marks:
            if 0 <= mk["t"] < total:
                if pz is None: SO.LAST["notes"].append(f"power mark missing: the power sound is not there at {mk['t']:g}s")
                else:
                    laid.append([round(mk["t"], 2), SO.POWER_MARK])
                    plan.append({"t": round(mk["t"], 3), "name": SO.POWER_MARK, "whence": "power_mark", "gain": SOUND_PEAK * 10 ** (-SO.POWER_MARK_DB / 20.0)})
                    SO.LAST["blows"].append({"t": mk["t"], "name": SO.POWER_MARK, "deep": False, "pitch": 0, "under": 0.0, "gain": 1.0, "x": None, "build": False, "mark": True, "word": mk["word"]})
        SO.LAST.update(plan=sorted(plan, key=lambda e: e["t"]), laid=sorted(laid, key=lambda z: z[0]))
        if rate != SS._SR:
            y = np.interp(np.linspace(0, n - 1, int(n * rate / SS._SR)), np.arange(n), y)
        sf.write(path, y.astype(np.float32), rate); return sorted(laid, key=lambda z: z[0])
    if staged(script):      # a film of our own stage: its rooms and its big moments too (counted on 23 films, 27 Dec 2026: no made-up slap on its first frame)
        from whatifs import stagesound as SO
        laid = SO.bed(script, clock, total, fid, path, rate, lambda k: music(mood, k, fid), apart=True)      # what is done is laid over the mix (sound)
        if script.get("eye_sound"):
            SO.LAST["blows"] = EYE.effects(script, SO.LAST["blows"])
            for b in SO.LAST["blows"]:
                if b.pop("new", False): b.update(deep=False, pitch=0, under=SO.LIFT_ROW_DB, x=None, build=False); laid = sorted(laid + [[round(b["t"], 2), b["name"]]])
        return laid
    scored = SC.on(script, total)
    if scored:      # a long film: scored music part by part in place of the one mood (whatifs/score.py)
        y, laid = SC.wave(script, clock, total, fid); y = np.asarray(y, dtype=np.float64); n = len(y)
    else:
        n = max(2, int(total * SS._SR)); y = np.array(music(mood, n, fid), dtype=np.float64)[:n]; y = np.pad(y, (0, n - len(y))); laid = []
    sp = CS.spans(script["rows"], clock, FPS)
    hits = []
    for i, r in enumerate(script["rows"]):
        name = str(r.get("sound") or "").strip()
        if not name or i >= len(sp) or SS._rec(name) is None: continue
        at = sp[i][0] / FPS + (CS.hit_at(r, (sp[i][1] - sp[i][0]) / FPS) or 0.0)      # Job 80: a shot with a hit lays its sound on the frame the hit lands
        hits.append({"t": round(at * FPS) / FPS, "name": name, "gain": 1.0})
    hits = EYE.effects(script, hits)
    y = EYE.music_bed(script, clock, y, fid, SS._SR, [h["t"] for h in hits])
    for h in hits:
        x = SS._rec(h["name"])
        if x is None: continue
        a = int(h["t"] * SS._SR); seg = x[:max(0, n - a)] * SOUND_PEAK * h["gain"]; y[a:a + len(seg)] += seg; laid.append([round(h["t"], 2), h["name"]])
    if rate != SS._SR: y = np.interp(np.linspace(0, n - 1, int(n * rate / SS._SR)), np.arange(n), y)
    sf.write(path, y.astype(np.float32), rate); return sorted(laid, key=lambda x: x[0]) if scored else laid

def missed(film, voice, units):
    """The numbers of the lines that are not found in the finished sound: where it is LOW_DB quieter than the line's own voice, or silent."""
    import numpy as np, soundfile as sf
    wav = film + ".wav"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", film, "-vn", "-ac", "1", wav], check=True, timeout=300)
    a, ra = sf.read(wav, dtype="float64"); v, rv = sf.read(voice, dtype="float64"); a = a if a.ndim == 1 else a.mean(1); v = v if v.ndim == 1 else v.mean(1); os.remove(wav)
    db = lambda x, r, s, e: 20 * math.log10(float(np.sqrt(np.mean(x[int(s * r):max(int(s * r) + 1, int(e * r))] ** 2))) + 1e-9) if int(s * r) < len(x) else -200.0
    return [u["line"] for u in units if any(w["w"] for w in u["words"]) and (db(a, ra, u["start"], u["end"]) < db(v, rv, u["start"], u["end"]) - LOW_DB or db(a, ra, u["start"], u["end"]) < -60)]

def sound(p, script, v, wd, under=0.0, reader=None):
    """film.mp4: the silent film with the voices over the bed (shortab.mix), everything but the voices ducked under them while anybody
    speaks, and the finished file listened to against the script (whatifs/voiceheard.py): under 92 of 100 words heard or a line lost,
    the bed under those lines goes 4 dB lower and the mix is made once more; still lost, those lines are its missed. Returns
    {"path", "sounds", "missed", "heard"}: heard is the one line for the film's record."""
    import soundfile as sf
    from whatifs import shortab as AB, storysound as SS, voiceheard as VH
    from whatifs import eyemend as EYE, musicmade as MM, paintfilm as PFt
    spoken = EYE.voice_file(script, wd)
    v = PFt.whole(script, v)      # the film with its tail: the bed and the music go on under the last picture
    MM.ready(p, script, v, wd)      # the music made for this film, ordered once and kept; where there is none, the library as before
    at = lambda n: os.path.join(wd, n); rate = sf.info(at("voice.wav")).samplerate
    from whatifs import stagesound as SO, breath as BR; new = BR.new_sound(); orders = set((v.get("clock") or {}).get("great_words") or ()) if new else set()
    from whatifs import calls as CALL; louder = 0.0; ear = CALL.Ear(reader) if CALL.of(v) and (reader or not VH.FAKE) else None
    extra, chk, laid, out = {**{k: -SO.GREAT_WORD_UP_DB for k in orders}, **(EYE.ducks(script, v) or {})} or 0.0, None, [], at("film.mp4"); SOUNDS_LACKED.pop(p["id"], None); more, before = {}, None
    for _try in range(2):
        SO.LAST.update(alone=[], still=[])
        laid = bed(script, v["clock"], v["seconds"], p["id"], at("bed.wav"), rate); _duck_bed(at("bed.wav"), at("voice.wav"), v["clock"] if new else None, SO.LAST.get("blows") or ())
        _still_bed(at("bed.wav"), [*(v["clock"].get("still") or []), *SO.LAST.get("still", [])]); CALL.step_back(at("bed.wav"), v)
        if orders: SO.word_rooms(spoken, v["units"], orders)
        for b in SO.LAST.get("blows") or (): b.update({"more": more[b["t"]]} if more.get(b["t"]) else {})
        AB.mix(at("bed.wav"), spoken, at("mix.wav"), under_db=S("SHORT_BED_UNDER_DB", float) + under - float(p.get("kit_lift") or 0), spans=v["units"], extra_db=extra,
               hits=[float(t) for t, n in laid if not str(n).startswith("music:")])
        SS.loud(at("mix.wav"))
        from whatifs import kit3d as KT, paintfilm as PF
        if staged(script) or PF.is_painted(script) or KT.is_kit(script): SO.lift(at("mix.wav"))      # what is done in it, against the voice, not as low as the music; after loud(), which presses the voice's peaks
        if KT.is_kit(script): laid += KT.own_sounds(at("mix.wav"), script, v, spoken)      # steps, cloth, steel, the shot: made by the kit itself on its deeds, laid where a stage film's deeds are lifted
        VH.duck_file(at("mix.wav"), spoken, v["units"], extra_db=extra, hits=SO.guarded(laid) if new else [float(t) for t, n in laid if not str(n).startswith("music:")], local=True, alone=SO.LAST["alone"])      # the lifted deeds too: nothing over a word stands loud
        CALL.into(at("mix.wav"), v, wd, spoken, louder, p)      # who calls in the story, in the gap after the narrator's sentence
        AB.master(at("mix.wav"), [])      # as loud as every film of ours (27 Dec 2026: the whole practice film came out at -19.4 LUFS and would have been held); no lines given: the hush at the end stays a hush
        from whatifs import phonesound as PHS      # K91: a great blow a phone would not play gets a body it can play, before the holes are filled
        if not new and PHS.on() and (staged(script) or PF.is_painted(script) or KT.is_kit(script)):
            p["phone_blows"] = PHS.blows(at("mix.wav"), [{"t": b["t"], "name": b["name"]} for b in SO.LAST.get("blows") or () if b.get("deep") or b.get("great") or b.get("alone")], (v.get("clock") or {}).get("words") or [])
        PFt.music_goes(at("mix.wav"), script, v)
        from whatifs import comiccheck as CC
        try:
            q_wins = quiet_windows(script, v["clock"]) + list(SO.LAST.get("alone") or [])
            for b in SO.LAST.get("blows") or ():
                if b.get("great") or b.get("deep"): q_wins.append([max(0.0, float(b["t"]) - SO.BEFORE_S - 0.1), float(b["t"]) + 0.1])
            CC.fill_holes(at("mix.wav"), script, v["clock"], units=v["units"], quiet=q_wins, seed=p["id"], fps=FPS, least_s=CC.LONG_HOLE_S, keep=[(x - q, x) for x, q in SO.LAST.get("quiet_before") or []])
        except Exception as e:
            log(f"comic film {p['id']}: holes were not filled ({scrub(e)[:80]})", "WARN", p["id"])
        try: CC.soft_end(at("mix.wav"), v["units"], v["seconds"])
        except Exception as e: log(f"comic film {p['id']}: its end was not faded ({scrub(e)[:80]})", "WARN", p["id"])
        from whatifs import shorts2 as SH      # the finished file carries no name of a tool (shorts2.CLEAN), as a Short's does
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", at("silent.mp4"), "-i", at("mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{v['seconds']:.3f}", *SH.CLEAN, "-movflags", "+faststart", out], check=True, timeout=900)
        AB.under_peak(out, at("mix.wav"), v["seconds"], (*SH.CLEAN, "-movflags", "+faststart"))      # the encoder's own peaks
        AB.level(out, (*SH.CLEAN, "-movflags", "+faststart"))      # RULES 7: -14 LUFS plus or minus 1, on the file itself
        from whatifs import filefix as FIX      # K86: free mends of the finished file; where a painted shot begins is where a wrong picture can flash
        FIX.finish(out, cuts=_piece_starts(script, v), what=f"comic film {p['id']}")
        chk = VH.check_file(out, at("voice.wav"), v["units"], reader=ear or reader); louder = louder or (CALL.LOUDER_DB if _try == 0 and CALL.unheard(out, v, ear) else 0.0)
        heard = SO.phone_check(out, at("voice.wav"), SO.LAST.get("blows")) if new and (staged(script) or PF.is_painted(script) or KT.is_kit(script)) else []; soft = {b["t"]: b["short"] for b in heard if b["short"]}
        if before:      # the mix made again for a soft blow alone: the better of the two stays, and no word is lost for it
            if (chk and chk["fail"]) or sum(soft.values()) >= sum(before[2].values()) and not louder: os.replace(before[0], out); chk, soft = before[1:]
            else: os.remove(before[0])
        if not (chk and chk["fail"]) and soft and _try == 0 and any(not b.get("at_most") for b in SO.LAST.get("blows") or () if b["t"] in soft):
            more = soft; before = (out + ".first.mp4", chk, soft); os.replace(out, before[0]); log(f"comic film {p['id']}: {len(soft)} great blow(s) too soft for a phone: its sound is mixed once more", "WARN", p["id"]); continue
        if soft: log(f"comic film {p['id']}: on a phone {len(soft)} great blow(s) stay under the narrator (at most {max(soft.values()):g} dB lacking); the film goes on", "WARN", p["id"])
        p.pop("blows_soft", None); p.update({"blows_soft": soft} if soft else {})
        if louder and _try == 0 and not (chk and chk["fail"]): more = soft; before = (out + ".first.mp4", chk, soft); os.replace(out, before[0]); log(f"comic film {p['id']}: a call in it is not heard in words: its sound is mixed once more, the calls {louder:g} dB louder", "WARN", p["id"]); continue
        if not (chk and chk["fail"] and _try == 0): break
        more = soft; extra = {**(extra or {}), **{ln: VH.LISTEN_DOWN_DB for ln in chk["bad_lines"]}}; log(f"comic film {p['id']}: {chk['line']}: its sound is mixed once more, the bed under those lines {VH.LISTEN_DOWN_DB:g} dB lower", "WARN", p["id"])
    lost = list(chk["bad_lines"]) if chk and chk["fail"] else []
    if SOUNDS_LACKED.get(p["id"]): p["sounds_missing"] = sorted(SOUNDS_LACKED[p["id"]])
    else: p.pop("sounds_missing", None)
    return {"path": out, "sounds": laid, "missed": lost or missed(out, at("voice.wav"), v["units"]), "heard": chk["line"] if chk else ""}


# ------------------------------------------------------------------ the scenes
def _piece_starts(script, v):
    try:
        from whatifs import paintfilm as PF
        return [a for a, _b in PF.shot_times(script, v)][1:] if PF.is_painted(script) else []
    except Exception: return []


ADVICE = re.compile(r"^at \d+ s: (still: |\d+ picture changes in )")      # a count of the picture: it is mended, and a little off it holds no film (JOB K17 C)
def only_advice(faults): return bool(faults) and all(ADVICE.match(str(f)) for f in faults)

def scenes(p, script, v, wd):
    """The film without sound by comicshots.film, AT_ONCE scenes at a time; each scene file that is new is kept (its own row), so a later job draws only what is not there. A painted film's segments are shared over the machines like the stage's scenes (stagejob, paintfilm's names)."""
    from whatifs import kit3d as KT, paintfilm as PF
    if KT.is_kit(script): return KT.scenes(p, script, v, wd)
    if PF.is_painted(script):
        from whatifs import stagejob as SJ
        return SJ.scenes(p, script, v, wd)
    if staged(script):
        from whatifs import stagejob as SJ
        return SJ.scenes(p, script, v, wd)
    from whatifs import comicfig as CF, comicshots as CS
    out = os.path.join(wd, "silent.mp4"); d = out + ".scenes"; os.makedirs(d, exist_ok=True)
    CS.film(script["rows"], places(script, wd), v["clock"], out, CF.LIB, fps=FPS, procs=AT_ONCE)
    kept = {k: n.get("file") for k, n in ((k, x) for k, x in _notes(p).items() if k.startswith("scene"))}
    for n in sorted(os.listdir(d)):
        m = re.match(r"(scene\d+)_.*\.mp4$", n)
        if m and not n.endswith(".part.mp4") and kept.get(m.group(1)) != n: SF._store(p, m.group(1), wd, [os.path.join("silent.mp4.scenes", n)], {"file": n})
    return out

def _notes(p):
    """{what: its note} of what is kept of this film (reading only)."""
    return {what: json.loads(r.get("json") or "{}") for what, r in SF._rows(p).items()}


# ------------------------------------------------------------------ the one viewer (V1)
def _viewer_room(p, sec):
    """His mend is an addition on top and yields first: its shots asked again (a painted film) and the door's full look in place of one watch, both on top of what is still to come."""
    from whatifs import paintfilm as PF, paintplan as PP
    need = look_inr(sec) - door_inr(sec) + (PF._ask_most(PP.SHOTS_STEP, ()) if _painted_counting(p) and S("PAINTED_ON", bool) else 0.0)
    return _optional(p, "viewer's mend", need, "check")


def _one_viewer(p, rec, made, v):
    """THE ONE VIEWER of the finished film: the stranger who sees it in motion and with sound, asked once the check passes. His NO to "viral-worthy" gives the mend of his one thing, once a
    film; a second no is a note for the next plan. His word never holds a film: no money, no answer or any fault of this step = nothing is mended and the film goes on. Returns the mend rows, [] = none."""
    if p.get("viewer_closed"): return []
    try:
        from whatifs import comiccheck as CC, release as REL, tellkind as TK
        fid, sec = p["id"], v["seconds"]
        digest = REL.sha(made["path"]); seen = p.get("viewer_said") or {}
        eye = p.get("eye") or {}      # ONE viewer (RULES 15): where the stranger's eye (M14) has asked him of these bytes, that answer is his
        if seen.get("digest") != digest and digest in (eye.get("seen") or {}):
            if not eye["seen"][digest]: return []
            seen = p["viewer_said"] = {"digest": digest, "said": eye["seen"][digest]}; _keep(p)
        if seen.get("digest") != digest:
            if p.get("viewer_asked") == digest: return []      # paid by a job that was killed: not asked again of the same bytes
            need = CC.viewer_inr(sec)
            if not _fits(p, need, "check"): return []      # the door asks him as before
            _pays(p, "the viewer", need, "check"); p["viewer_asked"] = digest; _keep(p)
            was = seen.get("said") or {}; no = DIR.viewer_no(was)      # what he named in the film before its mends: asked about again, in the same one look
            again = [*(was.get("moments") or []), *([{"wrong": no}] if no else [])]
            said = CC.stranger(made["path"], fid, sec, hit=DIR.hit_name(False, str((p.get("plan") or {}).get("hit") or p.get("hit") or "")), **TK.asker(rec), **({"again": again} if again else {}))
            if not said: return []
            seen = p["viewer_said"] = {"digest": digest, "said": said}; _keep(p)
        if (his := DIR.not_his(seen["said"])) and not p.get("viewer_his"): p["viewer_his"] = his; _keep(p); DIR.note_next(p["id"], his)      # the next plan's writer reads it
        said = seen["said"]; thing = DIR.viewer_no(said)
        if not thing: p["viewer_closed"] = True; _keep(p); return []
        if not p.get("viewer_mend") and not eye.get("state") and int(p.get("rounds") or 0) < mend_rounds(p, sec):      # ... and the film is mended at most once for him
            mine = CC.viewer_mend(rec, said)
            if mine and _viewer_room(p, sec):
                p["viewer_mend"] = True; _keep(p)
                log(f"comic film {fid}: its viewer said no: his one thing goes first into the mend", "INFO", fid)
                return mine + list(rec.get("misfits") or [])
        p["viewer_closed"] = True; _keep(p); DIR.note_next(fid, thing)
        return []
    except Exception as e:
        log(f"comic film {p.get('id')}: its viewer was not asked ({scrub(e)[:100]}): the film goes on", "WARN", p.get("id")); return []


# ------------------------------------------------------------------ the check, its mends
def judge(rec, path):
    """comiccheck.verdict of the finished film (Job 73's part; imported here)."""
    from whatifs import comiccheck as CC
    return CC.verdict(rec, path)

def _no_judge(p, rec, path, ev):
    """K53b, the owner's law: no film goes public that nobody watched. So after VOID_MOST times without a verdict code's own measures alone may say no, never yes: ("fail", ev) = they find a grave fault;
    ("unseen", ev) = they find none, and still nobody has seen the film; ("void", ev) = the file itself cannot be measured."""
    from whatifs import comiccheck as CC
    try: found, _m = CC.code_faults(path, rec)
    except Exception as x: log(f"comic film {p['id']}: its file cannot be measured: {type(x).__name__}: {scrub(x)[:160]}", "WARN", p["id"]); return "void", ev
    grave = [(f, m) for f, m in found if not ADVICE.match(f)]      # a count of the picture holds no film (JOB K17 C)
    if grave: return "fail", dict(ev, why=("; ".join(f for f, _m in grave))[:200], faults=[f for f, _m in grave], mend=CC._mends(grave), digest="")
    log(f"comic film {p['id']}: no verdict {VOID_MOST} times in a row, code finds no grave fault: nobody has watched it, it is not put up", "WARN", p["id"])
    return "unseen", ev

def _rejoin(p, wd):
    """K53: a finished file that cannot be measured is joined again from its kept parts, once a film (make() builds it where film.mp4 is gone). False = it was done already."""
    if p.get("rejoined"): return False
    for n in ("film.mp4", "silent.mp4"):
        if os.path.isfile(os.path.join(wd, n)): os.remove(os.path.join(wd, n))
    p["rejoined"], p["filmed"] = True, -1; _keep(p)
    log(f"comic film {p['id']}: its file is joined again from its kept parts", "WARN", p["id"]); return True

def _door_without_a_judge(p, rec, wd):
    """The door's VOID_MOST-th verdict of void in a row (_no_judge), on the very master that would be sent: "fail" as recorded, "unseen" = laid aside, "rejoin" = the file is joined again first, "void" = still nothing."""
    from whatifs import publicdoor as DOOR, release as REL
    row = next((r for r in store().rows("Specials") if str(r.get("id")) == p["id"]), None); here = os.path.join(wd, "film.mp4")
    if not row or DOOR.his_refusal(p["id"]): return "void"      # his no is no missing verdict
    try: path, digest = REL.master(row, here if os.path.isfile(here) and REL.sha(here) == str(row.get("sha") or "") else None)
    except Exception as x: log(f"comic film {p['id']}: its master could not be had: {scrub(x)[:160]}", "WARN", p["id"]); status, ev, digest = "void", {}, ""
    else: status, ev = _no_judge(p, rec, path, {})
    if status == "void":
        if not _rejoin(p, wd): return "void"
        p.pop("void_doors", None); p["mastered"], p["door"] = -1, False; _keep(p); return "rejoin"      # the joined file is kept as the master anew, then judged
    if status == "fail": p.pop("void_doors", None); DOOR.record(p["id"], "fail", ev, digest); DOOR._set_failed(p["id"])      # as the sweep does after a no; only the judge writes a pass
    return status

def mend(p, script, ev, wd):
    """What the check named, alone: a scene is drawn again (of our stage: the shot it names from a plainer paper, for the same paper gives the same picture), a place or a picture bought again (and its scenes drawn again), a line mixed again softer under its voice. Returns how many dB further the bed lies. On a painted film: what is named by scene, row, line, place or picture leads to new shots for those lines (paintfilm.mend), drawn again by scenes()."""
    from whatifs import eyemend as EYE, paintfilm as PF
    if loud := [m for m in ev.get("mend") or [] if isinstance(m, dict) and m.get("of") == "sound"]:      # mend 7: a wrong sound is mixed again and never buys a picture
        EYE.hear(script, loud); ev = dict(ev, mend=[m for m in ev["mend"] if not any(m is x for x in loud)])
    from whatifs import kit3d as KT
    if KT.is_kit(script):
        from whatifs import kitgrow as KG
        KG.named(p, script, ev); return KT.mend(p, script, ev, wd)      # a grown piece that a fault names is kept no longer
    if PF.is_painted(script):
        return PF.mend(p, script, ev, wd)
    under = 0.0; d = os.path.join(wd, "silent.mp4.scenes"); rows = script["rows"]; anew = False
    def drop(k):
        for n in os.listdir(d) if os.path.isdir(d) else []:
            if n.startswith(f"scene{k:03d}_"): os.remove(os.path.join(d, n))
    from whatifs import comicshots as CS
    groups = CS.scenes(rows)
    for m in ev.get("mend") or []:
        if not isinstance(m, dict): continue
        if "scene" in m and isinstance(m["scene"], int):      # comiccheck names it by a row of it (its first)
            k = next((k for k, g in enumerate(groups) if m["scene"] in g), None)
            if k is None: continue
            drop(k)
            if staged(script):
                from whatifs import stagejob as SJ
                own = script.get("own") if isinstance(script.get("own"), dict) else {}; files = own.get("files") if isinstance(own.get("files"), dict) else {}
                named = [m["row"]] if isinstance(m.get("row"), int) else list(groups[k])
                gone = {rows[i].get("own") for i in named if 0 <= i < len(rows) and isinstance(rows[i], dict)} & set(files)
                if gone:      # a row the check found broken, with a written own scene: drawn again once WITHOUT it (the plain row), never with it a second time
                    rows = script["rows"] = [{kk: vv for kk, vv in r.items() if kk != "own"} if isinstance(r, dict) and r.get("own") in gone else r for r in rows]
                    for nme in sorted(gone): files.pop(nme, None); own.setdefault("notes", []).append(f"{nme}: drawn again without its own scene after the check")
                    script["own"] = own; anew = True
                elif isinstance(m.get("row"), int):
                    from whatifs import stagewrite as SW
                    script["rows"] = rows = SW.plainer(rows, m["row"], script["lines"], script.get("paper"), script.get("rooms") or []); anew = True
                SJ.again(p, k)
        elif "line" in m: under = 3.0
        elif "place" in m or "picture" in m:
            key = str(m["place"]) if "place" in m else f"pic:{m['picture']}"; x = next((x for x in script.get("pictures") or [] if x["key"] == key), None)
            if not x: continue
            _pays(p, f"the picture {x['file']} again", picture_inr(), "pictures"); _sent(p, "pic-" + x["file"][:-4]); buy(p, x, wd); SF._store(p, "pic-" + x["file"][:-4], wd, [x["file"]], {"again": True}); _back_in(p)
            for k, g in enumerate(groups):
                if any((rows[i].get("place") == key) or f"pic:{i}" == key for i in g): drop(k)
    if anew:      # the drawing machines read the paper from Drive
        with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
        SF._store(p, "script", wd, ["script.json"])
    return under


def _named(ev): return [m for m in (ev or {}).get("mend") or [] if isinstance(m, dict) and any(k in m for k in ("scene", "line", "place", "picture"))]

def _by_second(p, ev): return [m for m in (ev or {}).get("mend") or [] if isinstance(m, dict) and any(k in m for k in ("second", "t", "row"))] if p.get("kit3d_drawn") and not p.get("kit3d_back") else []      # our own 3D kit finds its shot by the second (kit3d.mend): until 2 Jan 2027 such a no had the whole film written anew once, and the next one held it

def _more(p, ev): return int(p.get("again") or 0) < AGAINS and bool(_named(ev) or _by_second(p, ev) or not p.get("anew"))

def goes_on(fid, ev):
    """Is this film drawn again or covered after the no `ev`? Then nobody is told of the no."""
    p = next((x for x in open_films() if x["id"] == fid), None); return bool(p) and (_more(p, ev) or _coverable(p, ev))

def _coverable(p, ev):
    """May this no still be covered (badsecond)? The door's second no only where nothing it names is dangerous: no further look is asked there."""
    n = int(p.get("cover_tried") or 0); faults = BAD.faults_of(ev)
    return BAD.on() and n < 2 and not BAD.sort(faults)[0] and not (n and any(BAD.DANGER.search(f) and not BAD.unsure(f) for f in faults))      # K95: a child and a harm word with no second are asked (_child_seen)

def _which_seconds(p, script, v, wd, ev):
    """A no that names no second and no mend: the look is asked ONCE a film where in it the faults are, and they carry those seconds from then on (ev["faults"]). Nothing is asked where the money has no room."""
    from whatifs import comiccheck as CC, paintfilm as PF
    film = os.path.join(wd, "film.mp4"); all_ = BAD.faults_of(ev)
    bare = [f for f in all_ if not BAD.AT.search(f) and not BAD.WHOLE.search(f) and not BAD.NO_VOICE.search(f) and not BAD.CUT.search(f) and not BAD.unsure(f)]      # K95: the child's question names its own seconds
    if not bare or not os.path.isfile(film): return
    if p.get("seconds_asked"): at = (p.get("seconds_at") or {}).get("at") if (p.get("seconds_at") or {}).get("of") == "; ".join(bare)[:400] else None      # the answer bought for this very no: a door's no is read anew from its row every job
    else:
        p["seconds_asked"] = True; _keep(p); CC.SURE_ROOM = lambda inr: _had(p["id"]) + inr + rest_inr(p, "check") <= stop(p, "check") + 1e-9      # said first: a job killed in it never pays it twice
        try: at = CC.covered_look(film, "; ".join(bare)[:400], p["id"], v["seconds"], painted=PF.is_painted(script), ask=CC.WHERE_Q)
        finally: CC.SURE_ROOM = None
        if at: p["seconds_at"] = {"of": "; ".join(bare)[:400], "at": sorted(set(at))[:8]}
    if at: ev["faults"] = [f for f in all_ if f not in bare] + [f"at {t:g} s: {'; '.join(bare)[:300]}" for t in sorted(set(at))[:8]]; _keep(p)


CHILD_ASKS = 3      # K95: so many times at most a film's child question is bought; never an answer = the words' rule of before (held)
CHILD_SEEN = "a child is shown hurt, threatened or unclothed (a look)"


def _child_seen(p, script, v, wd, child):
    """K95: a no that names a child and a harm word with no second ('the boy's hand hits the cup') is not held on its words: the cover's own small look is asked once whether a child is shown hurt, threatened or unclothed,
    and at which seconds. [] = no, [seconds] = yes, None = asked CHILD_ASKS times and never answered. Marked before it is bought and its answer kept: a killed job never waits for it twice; no answer = Waits, the next tick asks again."""
    from whatifs import comiccheck as CC, paintfilm as PF
    if isinstance(p.get("child_seen"), list): return p["child_seen"]
    n = int(p.get("child_asked") or 0)
    if n >= CHILD_ASKS: log(f"comic film {p['id']}: nobody answered {n} times whether a child is shown hurt: the words stand", "WARN", p["id"]); return None
    p["child_asked"] = n + 1; _keep(p)
    CC.SURE_ROOM = lambda inr: _had(p["id"]) + inr + rest_inr(p, "check") <= stop(p, "check") + 1e-9
    try: at = CC.covered_look(os.path.join(wd, "film.mp4"), "; ".join(child)[:400], p["id"], v["seconds"], painted=PF.is_painted(script), ask=BAD.CHILD_Q)
    finally: CC.SURE_ROOM = None
    if at is None: raise Waits("no answer yet whether a child is shown hurt, threatened or unclothed: the next tick asks again")
    p["child_seen"] = sorted(set(at))[:8]; _keep(p); return p["child_seen"]


def _again(p, script, wd, ev, v=None):
    """A no is mended, not the end: the shots it names are drawn again from the kept paper and voices (a no that names none: BAD covers what it means, nothing is drawn again for a small thing; the whole film, once, only for a dangerous one nobody gives a second for), and both looks are asked once more. False = no more."""
    from whatifs import comicshots as CS, publicdoor as DOOR
    n = int(p.get("again") or 0); named = _named(ev)
    if not named and v is not None and BAD.on():
        _which_seconds(p, script, v, wd, ev)
        if _coverable(p, ev): return False      # the cover rule (_covered): free, and never a whole film for a small thing
    if not _more(p, ev): return False
    named = named or _by_second(p, ev)
    if not named: p["anew"] = True; named = [{"scene": g[0]} for g in CS.scenes(script["rows"])]
    p.pop("verdict", None); p["again"], p["door"], p["filmed"] = n + 1, False, -1; _keep(p)
    log(f"comic film {p['id']}: a no ({scrub((ev or {}).get('why') or '')[:120]}): its shots are drawn again, time {n + 1} of {AGAINS}", "INFO", p["id"], public=f"comic film {p['id']}: a no: its shots are drawn again, time {n + 1} of {AGAINS}")
    p["under"] = max(float(p.get("under") or 0), mend(p, script, {"mend": named}, wd)); _keep(p)
    if DOOR.verdict(p["id"])[0] != "void": DOOR.record(p["id"], "void", {"why": "drawn again: judged anew"})
    return True


def _covered(p, script, v, wd, ev):
    """The bad seconds of a no that stands are covered by our own program, once a film (badsecond): True = the film goes on. A second no, the door's, gets another painting for its seconds, with no further look."""
    if not _coverable(p, ev): return False
    film = os.path.join(wd, "film.mp4"); faults = BAD.faults_of(ev)
    if not p.get("whole_again") and BAD.broken(film, v["seconds"], faults):      # shorter than its voice, a part or its ending missing, it does not play to its end: joined again from its kept parts ONCE, free (K95: the verdict stands, no check is asked again)
        for n in ("film.mp4", "silent.mp4"):
            if os.path.isfile(os.path.join(wd, n)): os.remove(os.path.join(wd, n))
        p["whole_again"], p["filmed"] = True, -1; _keep(p); log(f"comic film {p['id']}: it is not whole: joined again from its kept parts", "WARN", p["id"]); return "rejoin"
    if p.get("whole_again") and (why := BAD.whole(film, v["seconds"])):      # K95: after the one rejoining only the very file decides; a look's words alone are a note (badsecond.sort)
        log(f"comic film {p['id']}: still not whole after it was joined again ({scrub(why)[:120]}): held", "WARN", p["id"]); return False
    if child := [f for f in faults if BAD.unsure(f)]:
        seen = _child_seen(p, script, v, wd, child)
        if seen is None or seen and int(p.get("cover_tried") or 0): return False      # never answered, or a yes that no further look may follow: held, as before
        if seen: ev = dict(ev, faults=[f for f in faults if f not in child] + [f"at {t:g} s: {CHILD_SEEN}" for t in seen])      # yes: those stretches are covered, held only where they cannot be
    first = not p.get("cover_tried"); p["step"] = "scenes"; SF._clock(MINUTES["scenes"])
    got = BAD.cover(p, script, v, wd, ev, looked=first)      # it may wait (a model file, no time left): then the try is not used up
    p["cover_tried"] = int(p.get("cover_tried") or 0) + 1; _keep(p)
    if got is None: return False
    if not first: p["covered_judged"] = True; p["door_no"] = {"why": str(ev.get("why") or "")[:300], "faults": [str(f)[:160] for f in BAD.faults_of(ev)][:8]}      # the judge's no stays beside the word
    _keep(p); return True


# ------------------------------------------------------------------ the cover, the chapters, the words under it
def _covers_failed(p, x):
    """The drawer gave no cover: the film waits for the next job to draw them again (COVER_DRAWS tries in all); after the last it goes on with frames of itself, and its row and the weekly message say so."""
    from whatifs import clickrules as CK
    _swallowed(our_fault(x))
    p["cover_draws_failed"] = n = int(p.get("cover_draws_failed") or 0) + 1; _keep(p)
    log(f"comic film {p.get('id')}: its covers were not drawn (try {n} of {COVER_DRAWS}){'' if n < COVER_DRAWS else ', frames of the film serve'}: {scrub(x)[:200]}", "WARN", p.get("id"))
    if n < COVER_DRAWS: raise Waits("the covers were not drawn: the next job draws them again")
    CK.note(p["id"], covers="frames", covers_at=iso(now_utc()))

def _covers(p, script, wd):
    """COVERS covers laid by code on the most used place's picture: our figure enjoying it and another with the opposite face, a few words out of the story, else the title's number or two or three of its words, the lowest fifth empty. [paths]; the first goes."""
    from PIL import Image, ImageDraw, ImageFont
    from whatifs import comicfig as CF, growth as GR, clickrules as CK, paintfilm as PF
    if PF.is_painted(script) and PF.on():      # a painted film's covers are bought loud by paintfilm.covers (its face sheet as reference), stills only as its logged way back
        return PF.covers(p, script, wd)
    from whatifs import kit3d as KT
    if p.get("trial") and KT.is_kit(script): return KT.covers(p, script, wd, COVERS)      # a trial of the 3D road buys no cover
    if staged(script) or PF.is_painted(script) or KT.is_kit(script):
        loud_one = ""      # one loud cover passing fills the first place; the painted cover fills the other (loudcover)
        try:
            from whatifs import loudcover as LC, models as M
            if LC.on():
                chosen = LC.pick(LC.make(p, script, wd, None), wd, p["id"])
                if len(chosen) == 2: return chosen
                if chosen: loud_one = os.path.join(wd, "loud_one.jpg"); shutil.copyfile(chosen[0], loud_one)
        except M.BatchLater: raise
        except LC.Again: raise
        except (Held, Waits) as x: log(f"comic film {p.get('id')}: its loud covers were not made, the painted cover goes: {scrub(x)[:200]}", "WARN", p.get("id"))
        except Exception as x: log(f"comic film {p.get('id')}: its loud covers failed, the painted cover goes: {scrub(x)[:200]}", "WARN", p.get("id"))
        if CK.on() and not PF.is_painted(script) and not KT.is_kit(script):      # each cover a picture of its own (clickrules), painted over while COVER_PAINTED_ON stands; where the stage cannot draw here, the frames of the film as before. On a painted film no cover is painted over a stage drawing: the loud covers, else its strongest shot at full size
            try:
                import inspect
                def _before(key):
                    _pays(p, f"the painted cover {key}", picture_inr(), "check"); n = "1" if key == "a" else "2"
                    if n not in p.setdefault("painted_paid", []): p["painted_paid"].append(n)      # also one that fails its look, or that Drive does not keep, is not bought again by the next job
                    _sent(p, "paintedcover" + n)
                def _after(key): _back_in(p)
                def _keep_painted(key, path): SF._store(p, "paintedcover" + ("1" if key == "a" else "2"), wd, [os.path.basename(path)], {"key": key})
                try: rows = SF._rows(p)
                except Exception: rows = {}
                kept, lost = {}, list(p.get("painted_lost") or []) + list(p.get("painted_paid") or [])
                for nn, kk in ((1, "a"), (2, "b")):
                    path = os.path.join(wd, f"painted_{kk}.jpg")
                    if f"paintedcover{nn}" in rows and os.path.isfile(path): kept[nn] = path
                out = str(p.get("out") or "")
                if out.startswith("paintedcover"):
                    if out[len("paintedcover"):] not in [str(x) for x in lost] and out not in rows: lost.append(out[len("paintedcover"):])
                    _back_in(p)
                params = inspect.signature(CK.covers).parameters; wide = any(q.kind == inspect.Parameter.VAR_KEYWORD for q in params.values())
                kw = {k: v for k, v in (("pays", _before), ("done", _after), ("keep", _keep_painted), ("had", kept), ("lost", lost)) if wide or k in params}
                out = CK.covers(p, script, wd, COVERS, **kw)
                if loud_one and out: shutil.copyfile(loud_one, out[0])
                return out
            except (Held, Waits) as x: log(f"comic film {p.get('id')}: its covers were not drawn for themselves, frames of the film serve: {scrub(x)[:200]}", "WARN", p.get("id"))
            except Exception as x: _covers_failed(p, x)
        out = PF.covers(p, script, wd) if PF.is_painted(script) else KT.covers(p, script, wd, COVERS) if KT.is_kit(script) else stage_covers(p, script, wd)
        if loud_one and out: shutil.copyfile(loud_one, out[0])
        return out
    pics = [x for x in script.get("pictures") or [] if not x["key"].startswith("pic:") and os.path.exists(os.path.join(wd, x["file"]))] or [x for x in script.get("pictures") or [] if os.path.exists(os.path.join(wd, x["file"]))]
    who = [w for x in pics for w in x["who"]] + [str(l.get("who") or "") for l in script["lines"] if str(l.get("who") or "").strip()]; hero = who[0] if who else "hero"; other = next((w for w in who if w != hero), hero)
    num = re.search(r"\d[\d,]*", p["title"]); words = _cover_words(p, script, wd) or _title_words(p["title"], num); out = []
    for k in range(COVERS):
        im = Image.open(os.path.join(wd, pics[0]["file"])).convert("RGB").resize((1280, 720)) if pics else Image.new("RGB", (1280, 720), (196, 210, 222)); low = int(720 * 0.8)
        for j, (who_, face, x0) in enumerate(((hero, "laugh", 0.30), (other, "scared", 0.72))):
            arr, (ax, ay) = CF.draw(who_, "jump" if j == 0 else "stand", face, "open", 0.75, flip=bool(k) != bool(j)); fig = Image.fromarray(arr, "RGBA")
            x = int((1 - x0 if k else x0) * 1280 - ax); im.paste(fig, (x, low - ay), fig)
        dr = ImageDraw.Draw(im); from whatifs import wordplace as WP; x, y, font = WP.on_cover(im, words, 96, 1200, bool(k), font_of=lambda n: ImageFont.load_default(size=n), edge=6, pad=(40, 40))
        dr.text((x, y), words, font=font, fill=(255, 255, 255), stroke_width=6, stroke_fill=(0, 0, 0))
        f = os.path.join(wd, f"cover{k + 1}.jpg"); im.save(f, quality=92); out.append(f)
    return out


def _click_second(p, script, wd):
    """The start second of the scene of thumbnail one (None when law 16 is off or no scene is known)."""
    from whatifs import clickrules as CK, filmlaws as FL
    if not FL.click_kept_on(): return None
    row = CK.row(p.get("id"))
    line = None
    covers = row.get("loud_covers") or []
    if covers and isinstance(covers[0], dict): line = covers[0].get("from_line")
    if line is None:
        a = ((row.get("order") or {}).get("a") or {})
        line = a.get("line")
    if not isinstance(line, int) or isinstance(line, bool) or not 0 <= line < len(script.get("lines") or []): return None
    from whatifs import loudcover as LC
    at = LC._idea_clock(wd, script.get("lines") or [])
    return round(float(at[line]), 3) if line < len(at) else None


def _note_click_s(p, script, wd):
    sec = _click_second(p, script, wd)
    if sec is None: return
    p["click_s"] = sec
    path = os.path.join(str(wd), "comic.json")
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as f: rec = json.load(f)
            if isinstance(rec, dict):
                rec["click_s"] = sec
                with open(path, "w", encoding="utf-8", newline="\n") as f: json.dump(rec, f)
        except Exception as x: log(f"comic film {p.get('id')}: click_s was not put in its record ({scrub(x)[:120]})", "WARN", p.get("id"))


def covers(p, script, wd):
    """The film's covers, with the start second of thumbnail one's scene kept on the film's record when law 16 is on."""
    from whatifs import loudcover as LC
    out = LC.shelved(p, script, wd, _covers(p, script, wd))      # 1 Jan 2027: the better of the two beside real ones goes up
    try: _note_click_s(p, script, wd)
    except Exception as x: log(f"comic film {p.get('id')}: click_s was not noted ({scrub(x)[:120]})", "WARN", p.get("id"))
    return out


def _third(wd):
    """A third cover that passed and fell out is kept beside the two (1 Jan 2027: loudcover.pick; day two may show it), and the version of a cover that did not go up (coverquiet)."""
    from whatifs import loudcover as LC3
    return LC3.beside(wd)


def _cover_said(p, script, wd):
    """Every word that stands on the film's covers, as one text: what the chosen loud pictures were ordered with; where fewer than COVERS of them are the covers, also what a drawn cover was ordered with."""
    from whatifs import clickrules as CK
    row = CK.row(p.get("id")); ideas = p.get("loud_ideas") or []
    chosen = [n for n in row.get("loud_chosen") or () if isinstance(n, int) and 0 < n <= len(ideas) and isinstance(ideas[n - 1], dict)]
    said = [str(ideas[n - 1].get(k) or "") for n in chosen for k in ("word", "bubble", "sign")]
    if len(chosen) < COVERS:
        said += [str(o.get("words") or "") for o in (row.get("order") or {}).values() if isinstance(o, dict)]
    return " ".join(x for x in said if x)

def _more_titles(p, script, wd):
    """K40: two more titles for YouTube's own test, asked once a film when its covers stand and kept on its paper; [] = it goes on with its one title. An addition on top: it yields to the film's money and never holds or fails a film. No public title is ever set by it."""
    from whatifs import kit3d as KT, paintfilm as PF
    try:
        if "more_titles" in p: return list(p["more_titles"])
        if not S("MORE_TITLES_ON", bool) or p.get("trial") or p.get("titles_asked") or not (PF.is_painted(script) or KT.is_kit(script)): return []
        from whatifs import clickrules as CK, comicidea as CI, comicwrite as CW, decided as DEC, governor as G, storymix as MX
        most = CI.MORE_TITLES_CEILING_INR
        if not _optional(p, "two more titles", most, "check") or not G.extras_allowed(most, kind="film", ref=p["id"])[0]: return []
        p["titles_asked"] = True; _keep(p)      # said first: a job killed in the call never pays it twice
        paper = script.get("paper") or {}; told = paper.get("telling") or " ".join(str(l.get("say") or "") for l in script.get("lines") or [])
        got = CI.more_titles(p["title"], told, _cover_said(p, script, wd), CW._door, bill=paper.get("bill") or (paper.get("gives_up") or {}).get("what") or "",
                             taken=[r.get("title") for r in store().rows("Specials")], episode=p["id"], **({"mix": mx} if (mx := MX.front(paper)) else {}))
        if (p.get("plan") or {}).get("goes_on"):
            from whatifs import longlearn as LL
            got = [LL._part2_title(t) for t in got]      # every title of a Part 2 says so
        p["more_titles"] = got; _keep(p)
        if got: CK.note(p["id"], more_titles=got, cover_said=_cover_said(p, script, wd)); DEC.mark("MORE_TITLES_ON", p["id"])
        return got
    except Exception as x: log(f"comic film {p.get('id')}: no more titles, it goes on with its one ({scrub(x)[:120]})", "WARN", p.get("id")); return []

def _title_that_goes(p, cv, titles, rec):
    """1 Jan 2027: of a film's paid titles the one that is tapped under the cover that won, among real covers with theirs (besidehit.title_of); in doubt the first. Once a film; the others stay for YouTube's own test and for day two. Returns those others."""
    from whatifs import besidehit as BH, clickrules as CK
    if titles and cv and not p.get("title_beside"):
        p["title_beside"] = True; _keep(p); best = BH.title_of(p, cv[0], [p["title"], *titles])
        if best != p["title"]:
            titles = [p["title"], *(t for t in titles if t != best)]; log(f"comic film {p['id']}: '{best}' is tapped under its cover before '{p['title']}': it goes up with it", "INFO", p["id"])
            p.update(title_was=p["title"], title=best, more_titles=titles); CK.note(p["id"], more_titles=titles, title_first=p["title_was"]); _keep(p)
    if isinstance(rec, dict):
        rec["title"] = p["title"]
        if p.get("unjudged"): rec["unjudged"] = p["unjudged"]
    return titles

def _title_words(title, num=None):
    """A cover's words when the story gives none: the title's number, else two or three whole words of it, never its "What if you" alone."""
    from whatifs import clickrules as CK, scenecut as SC
    title = CK.no_part(title); num = num and re.search(r"\d[\d,]*", title)      # the 2 of "Part 2" is no number of the story
    return num.group(0) if num else SC.cover_words(title)

def _cover_words(p, script, wd):
    """With the click's rules on, a cover never says the title again: its words come out of the story ("" = as before)."""
    from whatifs import clickrules as CK
    if not CK.on(): return ""
    try:
        with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f: at = CK.starts(json.load(f)["clock"])
        return CK._words_of(script["lines"], at, p["title"], (script.get("paper") or {}).get("carrier"), [])
    except Exception as x: log(f"comic film {p.get('id')}: its cover's words are the title's: {scrub(x)[:120]}", "WARN", p.get("id")); return ""

FELT = ("scared", "surprised", "angry", "laugh", "sad", "sly", "happy", "calm")      # a cover's face, the strongest first

def cover_rows(rows):
    """The rows a cover may be taken from, the best first: a near shot (waist, face) of a person with a strong face."""
    def rank(i):
        r = rows[i]; c = r.get("camera") or {}; f = next((w.get("face") for w in r.get("who") or [] if w.get("person") == c.get("on")), "calm")
        return ({"waist": 0, "face": 0, "whole": 2}.get(c.get("size"), 3), FELT.index(f) if f in FELT else 9, i)
    return sorted((i for i, r in enumerate(rows) if r.get("kind") == "scene" and r.get("who")), key=rank)

def plain_cover(script, wd, k, out):
    """47: the film's k-th best picture without letters (the middle frame of its k-th strongest near shot, a little more colour) as `out`."""
    from PIL import Image, ImageEnhance
    from whatifs import comicshots as CS
    with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f: sp = CS.spans(script["rows"], json.load(f)["clock"], FPS)
    pick = cover_rows(script["rows"]) or [0]; i = pick[min(k, len(pick) - 1)]; shot = out + ".png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{(sp[i][0] + sp[i][1]) / 2 / FPS:.3f}", "-i", os.path.join(wd, "film.mp4"), "-frames:v", "1", shot], check=True, timeout=300)
    with Image.open(shot) as src: ImageEnhance.Color(src.convert("RGB").resize((1280, 720), Image.LANCZOS)).enhance(1.15).save(out, quality=92)
    os.remove(shot); return out

def stage_covers(p, script, wd):
    """COVERS covers out of the finished film, no letters (plain_cover): its strongest near shots."""
    return [plain_cover(script, wd, k, os.path.join(wd, f"cover{k + 1}.jpg")) for k in range(COVERS)]

def chapters(script, clock):
    """[[seconds, name]] of the writer's chapters (8 to 12, none telling the end), the first at 0."""
    T = clock["words"]; L = clock["lines"]; out = []
    for c in script.get("chapters") or []:
        i = int(c.get("line") or 0); f = L[i]["first"] if 0 <= i < len(L) else 0; t = float(T[f]["t0"]) if 0 <= f < len(T) else 0.0
        out.append([0.0 if not out else round(t, 1), c["name"]])
    from whatifs import clickrules as CK
    if not CK.on(): return out
    out = CK.chapters_fix(out)
    while T and len(out) > 3 and float(T[-1]["t1"]) - out[-1][0] < CH_LEAST_S: del out[-1]      # the last one lasts so long too, else YouTube shows none
    return out

def wish_line(wish):
    """One English sentence about the film's wish, whatever its form: "to ..." is told as a wish, anything else (a thing, a sentence, a question) is quoted. "" = no wish."""
    w = " ".join(str(wish or "").split()).rstrip(" .,:;")
    if not w: return ""
    if w.lower().startswith("to "): return f"It starts with a wish t{w[1:]}" + ("" if w.endswith(("?", "!")) else ".")
    w = w.replace('"', "'")
    return f'The wish behind it: "{w}"' + ("" if w.endswith(("?", "!")) else ".")

def under_words(rec):
    """What seo.py offers a story, asked with this film's own what-if and wish: {"description", "tags", ...} of YouTube."""
    from whatifs import seo
    title = str(rec.get("title") or "")
    return seo.texts({"id": rec.get("id"), "title": title, "premise": title}, title, title.rstrip(" .!?,:;\u2026") + "?", wish_line(rec.get("wish")))["youtube"]

def _hook_lines(rec):
    """The two sentences that open the words under the film (cell NEXT_FILM_ON): the writer's desc_hook from its paper, judged by comicwrite's law, else nothing. [] = the old opening."""
    from whatifs.core import S
    if not S("NEXT_FILM_ON", bool): return []
    from whatifs import comicwrite as CW
    raw = rec.get("desc_hook") or ((rec.get("paper") or {}).get("desc_hook") if isinstance(rec.get("paper"), dict) else None)
    got = None
    if raw:
        try: got = CW.desc_hook_of(dict(rec, desc_hook=raw, scenes=[{"what": ""}], last=""), rec.get("title") or "")
        except Exception: got = None
    if got: return got
    return []      # no standard sentence stands under our films (the same words under every one look mass-made): the old opening stands

def _films_yt():
    from whatifs import longlearn as LL
    return {k: r.get("yt_id") for k, r in LL.films().items()}

FIRST_LINE_MOST = 150      # JOB 119 (3): the first line under a film, written from its promise, at most so many letters (the writer's own desc_hook law: comicwrite.DESC_HOOK)

def line_faults(line, title):
    """JOB 119 (3): [why] the first line of the words under a film breaks the law of titles (clickrules.title_faults, in the parts that hold for a sentence): it is empty, it only says the
    title again, it names only a vague word, it says no twice, it stands among sermons. [] = it keeps the law."""
    import re
    from whatifs import clickrules as CK
    t = " ".join(str(line or "").split()); w = CK._words(t)
    if not w: return ["it is empty"]
    F = []; content = [x for x in w if x not in CK.SMALL_WORDS and x not in CK.YOU]; named = set(CK._words(title)) - CK.SMALL_WORDS - CK.YOU
    if not content or set(content) <= named: F.append("it only says the title again: it tells nothing about the film")
    elif all(CK._vague_title_word(x) for x in content): F.append(f"it names only a vague word ({', '.join(dict.fromkeys(content))})")
    said = t.lower().replace("\u2019", "'")
    if sum(1 for x in re.findall(r"[a-z']+", said) if x in CK.NEGATIVES or x.endswith("n't")) >= 2: F.append("it says no twice")
    if CK.SERMON.search(said): F.append("it stands among sermons")
    return F

def promise_line(rec, title=""):
    """JOB 119 (3): one sentence of the film's own promise (comicwrite's promise step: what the viewer hopes to feel and see at its highest), as the first line under the film; None = the film
    has no promise, or its promise breaks the law of titles too."""
    p = rec.get("promise"); p = p.get("promise") if isinstance(p, dict) else p
    t = " ".join(str(p or "").split()).strip(" -")
    if not t: return None
    if len(t) > FIRST_LINE_MOST: t = t[:FIRST_LINE_MOST - 1].rsplit(" ", 1)[0].rstrip(" ,;:-") + "."
    t = t[0].upper() + t[1:]
    if t[-1] not in ".?!": t += "."
    return None if line_faults(t, title or rec.get("title") or "") else t

def first_line(rec, head):
    """JOB 119 (3): the words above "more" with their first line held to the law of titles; a template line that says nothing about the film (the title again) is written from the film's own promise."""
    lines = str(head or "").split("\n"); title = str(rec.get("title") or "")
    why = line_faults(lines[0], title)
    if not why: return head
    got = promise_line(rec, title)
    if not got: return head
    log(f"comic film {rec.get('id')}: the first line under it ({'; '.join(why)}) is written from its promise", "INFO", rec.get("id"))
    return "\n".join([got] + [x for x in lines[1:] if x.strip() != got])

def describe(rec, nxt="", words=None):
    """The words under the film: its story in plain words first; then the next film, when there is one, and the best answer line when one waits; its chapters; the search words. Cell DESC_STORY_FIRST_ON FALSE = the link and the line first."""
    from whatifs import names as NM
    from whatifs.core import S
    head, _, tail = (words or under_words(rec))["description"].partition("\n\n")
    hook = _hook_lines(rec); named = NM.name_line(NM.for_film(rec.get("id"), rec)); lead = [named, ""] if named else []
    link = [f"The next film: https://www.youtube.com/watch?v={nxt}", ""] if nxt else []; story = (hook or [first_line(rec, head)]) + [""]      # JOB 119 (3): the first line obeys the law of titles
    from whatifs import comicidea as CI
    if S("WHO_ASKED_ON", bool) and (asked := CI.idea_line(rec.get("asked_by"), "asked_by" in rec)): story += [asked.replace("\n", " "), ""]      # Job 116: the same sentence as on its end card
    if part1 := str((_films_yt().get(str(rec.get("goes_on"))) if rec.get("goes_on") else "") or ""): link = [f"Part 1, where this story began: https://www.youtube.com/watch?v={part1}", ""] + link
    top = story + link + lead if S("DESC_STORY_FIRST_ON", bool) else lead + link + story      # what is seen above "more" is the story
    return "\n".join(top + [f"{int(t // 60)}:{int(t % 60):02d} {n}" for t, n in rec["chapters"]] + (["", tail] if tail else []))

def line_units(lines, clock):
    """The spoken lines with their seconds on the finished voice, from the clock: [{"i","start","end","text","words"}]; a silent line has no word and is left out."""
    out = []
    for i, l in enumerate(clock["lines"]):
        w = [x for x in clock["words"][l["first"]:l["last"] + 1] if x["w"]]
        if w: out.append({"i": i, "start": w[0]["t0"], "end": w[-1]["t1"], "text": lines[i].get("say") or "", "who": str(lines[i].get("who") or ""), "words": [{"w": x["w"], "s": x["t0"], "e": x["t1"]} for x in w]})
    return out

# ------------------------------------------------------------------ the writing, also ahead of its film
def _full_fits(p):
    """RULES 33: would the writing, finished now at the full price, still fit the film's stop? What is paid for it was at the batch price at most, so it counts as that much more of the writing done."""
    from whatifs import comicwrite as CW
    had, full = _had(p["id"]), writing_inr((p.get("flags") or {}).get("no8"))
    return had + max(0.0, full - had / max(0.1, CW.batch_disc())) + rest_inr(p, "script") <= stop(p) + 1e-9

def row_kind(row, d):
    """The kind an idea's row names, for whom its story is told: its script's, else its column "note" ("kind LOVE"), else the one asked (_keep_kind); "" = none."""
    from whatifs import tellkind as TK
    said = re.fullmatch(r"\s*kind[\s:]+([a-z]+)[\s.]*", str(row.get("note") or ""), re.I)
    return TK.of(d) or (TK.of({"tell_kind": said[1]}) if said else "") or TK.of({"tell_kind": d.get("asked_kind")})

def told_of(p):
    """RULES 83: {"told": the story as a good writer told it before this film began}, read from the idea's own row (field "told") each time it is needed and never copied into the film's record; {} = the pipeline tells it itself."""
    row = next((r for r in ST.rows(IDEA) if p.get("idea") and r.get("id") == p.get("idea")), {}); d = _js(row); text = str(d.get("told") or "").strip()
    kind = row_kind(row, d); as_is = bool(text and p.get("id") and any(str(k).startswith("voice") for k in SF._rows(p)))      # a story that is spoken already is never touched (telling.first); "not_before" is only a wait: such a story is heard like every other
    return {"told": text, **({"as_is": True} if as_is else {}), **({"tell_kind": kind} if kind else {"kind_asked": True} if "asked_kind" in d else {})} if text else {}

def _no_part(p):
    """The writer of a Part 2 reads its title without the part: what it is stands in its pitch, and the 2 is no number of the story."""
    from whatifs import clickrules as CK
    return {"title": CK.no_part(p["plan"].get("title"))} if p["plan"].get("goes_on") else {}

def _keep_kind(p, answer):
    """K30 K: the kind asked for a story told before its film is kept in the idea's own row (field "asked_kind", "" = none could be named), so it is asked once; what the row names itself is never touched."""
    from whatifs import tellkind as TK
    row = next((r for r in ST.rows(IDEA) if p.get("idea") and r.get("id") == p.get("idea")), None); d = _js(row) if row else {}
    if not d.get("told") or "asked_kind" in d or told_of(p).get("tell_kind"): return
    with open(answer, encoding="utf-8") as f: kind = TK.name(json.load(f).get("result"))
    SPL._row(IDEA, row["id"], None, json=SPL._js(dict(d, asked_kind=kind)))

def _told_by_its_own(f):
    """The film whose row names its own narrator (nextpaper.narrator_of) is written and spoken with it; every other film as ever."""
    import functools
    @functools.wraps(f)
    def held(p, wd, *a, **kw):
        from whatifs import nextpaper as NP
        with NP.telling_voice(NP.narrator_of(p)): return f(p, wd, *a, **kw)
    return held

@_told_by_its_own
def _write(p, wd, have, ep=None, ask=None, points=(), now=None, how=None, closed=None):
    """Step 1: the script, each step of it kept as it comes. ep = the id its calls are booked on (the film's own; a paper ahead on the free credit: a credit id, and then it gets its further tries: comicwrite.CREDIT_TRIES).
    points = the new points of the law a finished paper is mended by, once.
    closed = the desk's closed paper: its words stand, only the parts it lacks are asked (comicwrite.finish).
    how = comicwrite.half_price's words (the paper is written ahead: Claude's steps may be ordered at half price, models.BatchLater = one is out); None = somebody waits: the full price, after an order
    that is out was read or cancelled."""
    from whatifs import comicwrite as CW, models as M
    if (how is None or how.get("urgent")) and not p.get("desk") and CW.half_on() and not _credit_ep({"ep": ep}) and not _full_fits(p):
        how = dict(how or {}, urgent=False)      # RULES 33 (29 Dec 2026): before a half-price order is cancelled it is asked whether the full price fits; if not, the order goes on and the film waits for it (no stop is raised)
        log(f"comic film {p['id']}: its writing at the full price does not fit under its stop: it goes on at half price and the film waits for it", "INFO", p["id"])
    p["ahead"] = bool(((how and not how.get("urgent", False)) or (how is None and p.get("half_only") and CW.half_on())) and not _credit_ep({"ep": ep}))      # written ahead on the month's money: its Claude steps at half price; due at once or on the credit at full
    tries = (1, 1) if points else CW.CREDIT_TRIES if ep else _two_plots(p); own = not ep; ep = ep or p["id"]; at = lambda n: os.path.join(wd, n); p.setdefault("law", CW.law_marks())
    f = p.get("flags") or {}; log(f"comic film {p['id']}: its plan before the script, at usual prices: " + ", ".join(f"{k} Rs {v:.0f}" for k, v in plan_inr(None, f.get("no8"), pictures_most(p)).items()), "INFO", p["id"]); wk = at("write"); os.makedirs(wk, exist_ok=True)
    if not closed and not points:      # NO OLD METHOD WHILE PAINTED
        if (why := method_off()) and not os.path.exists(os.path.join(wk, "act1.json")): raise Waits(f"writing waits: {why}")
        if S("PAINTED_ON", bool) and not p.get("begun") and _old_words(p):
            shutil.rmtree(wk, ignore_errors=True); os.makedirs(wk); log(f"comic film {p['id']}: its words so far were written by the old method: it is written anew", "WARN", p["id"])
    kept = {n for n in os.listdir(wk) if n.endswith(".json")} if "write" in have else set()
    from whatifs import tellexample as EX
    def keep_book(again=False):
        done = {n for n in os.listdir(wk) if n.endswith(".json")}      # comicwrite's Book writes each step's result once
        if "told_kind.json" in done - kept: _keep_kind(p, at(os.path.join("write", "told_kind.json")))
        if any(n.endswith("retell_mend.json") for n in done): p["second_telling"] = True      # the readers lost the story and it was mended
        if "example.json" in done: EX.keep(p, at(os.path.join("write", "example.json")))      # K41c: the telling the teller was shown stands on the paper
        if (done - kept or again) and not _taken(p["id"]): SF._store(p, "write", wd, [os.path.join("write", n) for n in sorted(done)]); kept.update(done)
    def spent(ep):      # before each of its paid calls: what it wrote so far is kept, then the call goes out
        if how and not how.get("may_spend", True): raise M.BatchLater("no money for its next step today: what was answered is kept")
        if _taken(p["id"]): raise M.BatchLater("a film has begun this paper meanwhile: nothing more is written on it")
        keep_book(); _sent(p, f"write:{_book_n(wk)}"); return _had(ep)
    from whatifs import retell as RT
    room = retell_room(p)
    was_save = CW.Book._on_save; CW.Book._on_save = keep_book; RT.ROOM = room if own else (lambda inr: room(0.0))
    was_stands = CW.STANDS; CW.STANDS = not points      # JOB K17 C: a film's paper is not thrown away for opinion or form (a mend by new points that does not hold keeps the old paper, as before)
    try:
        from whatifs import firsttry as FT
        with FT.of_film(p["id"]), _no8((p.get("flags") or {}).get("no8")), CW.half_price(p["id"] + ("|retold" if p.get("retold") else ""), **(how or {"urgent": not (p.get("half_only") and p["ahead"])})): w = CW.finish(closed, ep, ask=ask, spent=spent, keep=rest_inr(p, "voice"), stop=stop(p, ""), work=wk) if closed else CW.run(dict(p["plan"], **told_of(p), **_no_part(p), next=p.get("next") or "", **({"trial_lessons": p["trial_lessons"]} if "trial_lessons" in p else {})), ep, ask=ask, spent=spent, keep=rest_inr(p, "script"), stop=stop(p, "") + (0.0 if own else CW.more_inr(tries)), work=wk, tries=tries, points=points)
    except M.BatchLater: keep_book(True); _back_in(p); raise      # an order is out: nothing of this job went unkept
    except CW.Away as x:
        keep_book(); _back_in(p); why = scrub(x)[:160]
        from whatifs import drift as DR, steward as STW
        who = DR.whose(DR.away(x)) if DR.away(x) else ("Anthropic (Claude)" if "claude" in why.lower() else "Google" if "gemini" in why.lower() else "a writing service")
        is404, is_key = bool(re.search(r"\b404\b|not[_ ]found", why, re.I)), STW.account_fault(x) == "key"
        kind, msg = (("write_key", f"The comic film '{p['title']}' waits: {who} refused our key ({why}). What is written so far is kept and it goes on once the key works.") if is_key
                     else ("write_404", f"The comic film '{p['title']}' waits: {who} said the model was not found ({why}). What is written so far is kept and it goes on once the model is updated.") if is404
                     else ("write_down", f"The comic film '{p['title']}' waits: {who} has not answered ({why}). What is written so far is kept and it goes on by itself."))
        _away(p, kind, msg, now, at_once=is_key or is404); raise Waits(f"writing waits: {why}")
    except CW.NotReady as x:
        keep_book(); _back_in(p)
        if not points and not _taken(p["id"]): _shelve(p, x.faults); _told(p, x)
        raise NotReady(f"its script: {x}")
    except CW.Held as x:
        keep_book(); _back_in(p)
        if not points and not closed: _told(p, x)
        raise Held(f"its script: {x}")
    finally: CW.Book._on_save = was_save; RT.ROOM = None; CW.STANDS = was_stands
    keep_book()
    try:
        from whatifs import samestory as SAME
        SAME.keep(p, w)      # K80: how the film runs, on its paper, for the next ones
    except Exception as e: log(f"comic film {p['id']}: how it runs was not kept ({scrub(e)[:100]})", "WARN", p["id"])
    try:
        from whatifs import telling as TL
        if isinstance(w.get("paper"), dict) and w["paper"].get("telling") and not method_off(): p["told_by"] = TL.mark()      # told by the present law: it may be filmed when its turn comes
    except Exception as e: log(f"comic film {p['id']}: the law of its telling was not marked ({scrub(e)[:100]})", "WARN", p["id"])
    try:
        hk = (w.get("paper") or {}).get("hero_kind") if isinstance(w, dict) and isinstance(w.get("paper"), dict) else None
        if isinstance(hk, dict): p["hero_kind"] = dict(hk)
        if isinstance(mx := (w.get("paper") or {}).get("mix"), dict): p["mix"] = dict(mx)      # what the next stories' writer is shown (storymix.said)
        from whatifs import telling as TL
        if began := TL.opened(w.get("lines") or []): p["opened"] = began      # the next films may not begin like this one
        p.update(TL.row_of(w.get("paper")))      # ... nor end like it, have its teller or its length
    except Exception: pass
    try:
        from whatifs import eleven as EL
        settle_people(w.get("paper"), w.get("lines") or [], narrator(p, w.get("paper")))
    except Exception as e: log(f"comic film {p['id']}: its people could not be settled ({scrub(e)[:100]})", "WARN", p["id"])
    if type(heard_ := (w.get("paper") or {}).get("listener")) is int: p["listener"] = heard_      # the listener's score of its telling: which waiting paper is filmed next (nextpaper.order)
    if not points and not closed: p["written"] = iso(now or now_utc()); _told(p)
    try:
        from whatifs import lessons as LS
        LS.teach_readers(wk, ep=p["id"], now=now)
    except Exception as e: log(f"comic film {p['id']}: blind reader lessons were not read: {scrub(e)[:100]}", "WARN")
    if _taken(p["id"]): return      # K53: its old words may be spoken this minute: they stand
    with open(at("script.json"), "w", encoding="utf-8", newline="\n") as h: json.dump(dict(w, plan=p["plan"]), h)
    SF._store(p, "script", wd, ["script.json"]); _back_in(p)

def relaw_inr():
    """What the mend of a finished paper by the law's new points costs at usual prices: the mend, and its rooms and shots again."""
    from whatifs import comicwrite as CW, stagewrite as STW
    return CW.repair_inr() + CW.inr(CW.usual("shots")) + CW.inr(CW.usual("reshoot")) + STW.ROOMS_INR

UNREAD = re.compile(r"could not be read twice|cut off at the token limit")
STEP_OF = re.compile(r"(?:refused: (?:its script: )?|none: its script: )([^:]+)")
def _step_of(how):
    """At which step of its writing a closed paper was refused, "" = it was not."""
    if UNREAD.search(str(how)): how = re.sub(r"^broken: ", "refused: ", str(how))      # RULES 52: three replies in a row nobody could read are a fault of ours or of the model: the day stops for them too
    m = STEP_OF.match(str(how)); s = re.sub(r"\d+", "", m[1]).strip() if m else ""; return "strangers" if s.startswith("the strangers") else s

def _told(p, x=None):
    """A paper refused (x = why) or whole (None) is counted: three refused in a row at one step leave their case for the Repair Bot, the next one a card for the owner, and one that holds ends both (badrule).
    Of the reason only what the writer's own code says goes along: no word of a story that is not out may stand in a file strangers can open."""
    from whatifs import badrule as BR, comicwrite as CW, filmlaws as FL
    if x is None: return BR.counted("paper", p["id"], {}, None, True)
    s = _step_of(f"refused: {x}"); m = re.search(r"could not be read twice|cut off at the token limit|not kept by the seller|break \d+ counts and laws", str(x))
    BR.counted("paper", p["id"], {s: f"{s}: {m[0] if m else 'refused'}"}, where={s: FL.faults if s == "not ready" else CW.agree if s == "strangers" else CW.ask_read})

def _relaw(p, wd, have, now, ep=None, ask=None, how=None):
    """L203 (d): what the first films taught reaches the papers that wait: one mend pass against the points the law got since the paper was written, before its voices are bought. It does not hold = the paper stays as it was.
    K53: for a paper that waits "ready", a film may begin it meanwhile: right before each write its row is read again (_taken), and nothing is written over a film's paper."""
    if p.get("step") != "ready": return _relaw_now(p, wd, have, now, ep, ask, how)
    from whatifs import models as M
    with _waiting(p["id"]):
        try: return _relaw_now(p, wd, have, now, ep, ask, how)
        except M.BatchLater:
            if not _taken(p["id"]): raise
            log(f"comic film {p['id']}: a film began it while it was mended: nothing is written on it", "INFO", p["id"])

def _relaw_now(p, wd, have, now, ep, ask, how):
    from whatifs import comicwrite as CW, nextpaper as NP
    if NP.told(p):      # 1 Jan 2027: no point of the law mends a told story (comicwrite.write), so none is marked as met; what our viewers taught, its teller read before a word was told (nextpaper.teller_lines)
        if p.pop("mending", None): _keep(p, now)
        return
    mends, was = p.get("mending"), p.get("law")      # a mend whose order is out goes on as it was ordered
    if not mends:
        points = CW.new_points(p.get("law"))
        if not points: return
        mends = p.get("mends", []) + [points]; p["law"] = CW.law_marks()
        if how and not how.get("urgent") and CW.half_on() and not str(ep or "").startswith("CRD"): p["mending"] = mends
    _keep(p, now)      # said first: a job killed in it does not try again (an order it left is read: "mending")
    try: _write(p, wd, have, ep, ask, mends, now=now, how=how); p["mends"] = mends; p.pop("mending", None); _keep(p, now); log(f"comic film {p['id']}: its paper met {len(mends[-1])} new points of the law", "INFO", p["id"])
    except Waits:      # the writer was away, nothing is judged yet: the next job mends it
        if not p.get("mending"): p["law"] = was
        p.pop("own_mend", None); _keep(p, now); raise
    except Held as x: p.pop("mending", None); _back_in(p); log(f"comic film {p['id']}: the mend by the law's new points did not hold, the paper stays as it was: {scrub(x)[:200]}", "WARN", p["id"])

def _picked_up():
    """The paper whose job ended in the writing and that kept what it had: the next job goes on with it (at most PICK_UPS times), so nothing is paid twice; the others are closed and their idea waits again."""
    out = None
    for r, d in papers():
        if str(r.get("short_id") or "").strip() or d.get("step") != "writing": continue
        if out is None and "write" in SF._rows(d) and int(d.get("picked") or 0) < PICK_UPS: out = d
        elif _orders_out(d["id"]): d["step"] = "ordered"; _keep(d)      # an order of it is out: it waits, it is not closed
        else: _dropped(d, "broken: a job ended in its writing", None)
    return out

PICK_UPS = 2
def _old_desk(now):
    """The desk's voices begun by hand and left half bought: after WAIT_D days the paper is closed, once, with one line."""
    from whatifs import notify as NT
    for r, d in papers():
        since = parse_iso(r.get("ts"))
        if str(r.get("short_id") or "").strip() or d.get("step") != "speaking" or not since or now - since < dt.timedelta(days=WAIT_D): continue
        _close(d, f"none: its voices were not finished in {WAIT_D} days", now)
        NT.send("slot_skipped", f"The voices of '{d.get('title') or d['id']}' were not finished in {WAIT_D} days: the paper is closed. The bought voices stay in your Drive.", episode=d["id"], dedupe_key=f"comic_none|{d['id']}")

def _let_go(p, mend, now):
    """A paper ahead that got nothing new in WAIT_D days: its mend is left out, or it is dropped and its idea waits again."""
    from whatifs import notify as NT
    if mend:
        p.pop("mending", None); p["own_mend"] = True; _keep(p, now)
        log(f"comic film {p['id']}: its mend was not answered in {WAIT_D} days: the paper goes without it", "WARN", p["id"]); return "mended"
    _book_orders(p["id"]); _dropped(p, f"broken: nothing new in {WAIT_D} days", now, keep=True)
    tail = " What was written for it is kept for its next try." if SF._rows(p) else ""
    try: NT.send("slot_skipped", f"The paper of the comic film '{p.get('title') or p['id']}' was given up: nothing new came in {WAIT_D} days.{tail}", episode=p["id"], dedupe_key=f"comic_none|{p['id']}")
    except Exception as x: log(f"the line about the paper was not sent: {scrub(x)[:120]}", "WARN")
    return "gone"

def _old_law(now=None):
    """The first waiting paper that new points of the law or new lessons of our films have not met: of the next three only (the later ones meet all of it together when their turn comes), of all in the free credit's last days."""
    from whatifs import comicwrite as CW, nextpaper as NP
    w = _ready(); return next((d for d in (w if S("COMIC_STOCK_WAS") else w[:3]) if not d.get("mending") and not NP.told(d) and not old_paper(d) and CW.new_points(d.get("law")) and not (now and _film_due_next(d, now))), None)      # a paper of the old method is not mended: it is written anew

def stock_most(now):
    """So many papers may wait: COMIC_STOCK_CREDIT while a free credit is open (it lapses on its last day), else COMIC_STOCK."""
    from whatifs.org import finance as FIN
    return max(S("COMIC_STOCK", int), S("COMIC_STOCK_CREDIT", int)) if FIN.wide_open(now, "story") else S("COMIC_STOCK", int)

def _no_paper(now):
    """"" = a paper may be written ahead now, as far as the cell, our channel, the stock and the ideas go; else why not."""
    if not S("COMIC_PAPERS_ON", bool) or S("CHANNEL_SHUT_AT"): return "off, or our channel is shut"
    if _owed(): return "a paid film waits for money: no new idea is bought"
    if _full(now) and not _may_write(now): return "the stock is full"
    if _refused_row(now): return "the last three papers were refused at the same step: one try a day until one holds"
    return "" if _unwritten() else "no idea waits"

def _full(now): return len(_line()) + sum(not old_paper(d) for d in _ready() + _ordered()) >= stock_most(now)      # a paper of an older telling is given back at its turn: it holds no place

HOT_D = 10      # job 113: so many days after it went public a hit's follow-up may be written over a full stock; later, or once its Part 2 is made, it waits for a place like any paper

def _runs(d, now):
    """Job 113: does the film this waiting idea follows ("goes_on", "hit") still run: public under HOT_D days by tab Lifetime (else since the idea was ordered), its Part 2 not made? One that names no film: as Job 98 had it. Unread = no."""
    hit = str(d.get("goes_on") or d.get("hit") or "")
    if not hit: return True
    try:
        from whatifs import lifetime as LIFE
        if any(str((x.get("plan") or {}).get("goes_on") or "") == hit and str(r.get("short_id") or "").startswith("made") for r, x in papers()): return False
        t = next((t for r in store().rows(LIFE.TAB) if str(r.get("video_key")) == hit and (t := parse_iso(r.get("published")))), None) or parse_iso(d.get("ordered"))
        return bool(t) and now - t < dt.timedelta(days=HOT_D)
    except Exception as x: log(f"comic films: whether the film {hit} still runs was not read: {scrub(x)[:120]}", "WARN"); return False

def _first_over_full(now=None):
    """Job 98: the ONE waiting idea whose paper may be written over the full stock, else None: one marked "first" (a hit's next part), a Part 2 before the others (job 113), while the film it follows runs (_runs);
    none while a paper of the line, ready or ordered carries that mark (for a Part 2: while a Part 2 waits)."""
    now = now or now_utc(); x = min((x for x in _unwritten(now) if x[1].get("first") and _runs(x[1], now)), key=lambda x: not x[1].get("goes_on"), default=None)
    return None if not x or any(_part2(d) or d.get("first") and not x[1].get("goes_on") for d in _line() + _ready() + _ordered()) else x

def _may_write(now):
    """Job 113: the waiting ideas a new paper may be written of: every one while the stock has room; over a full stock the one _first_over_full names, for the viewers of a hit do not wait for a place;
    else, once, a paper of the change of kind now on trial, while none written since the change waits."""
    w = _unwritten(now)
    if not _full(now): return w
    if x := _first_over_full(now): return [x]
    at = _changed_at(); return w if at and not any(_fresh(d, at) for r, d in papers() if not str(r.get("short_id") or "").strip() and d.get("step") in AHEAD_STEPS) else []

def _refused_row(now):
    """Were the last three papers refused at one and the same step of the writing, the newest less than a day ago? Then the fault is not the idea's, and the next paper would be paid for nothing."""
    last = sorted(((parse_iso(d.get("written")) or parse_iso(d.get("closed")) or parse_iso(r.get("ts")) or now, _step_of(r.get("short_id"))) for r, d in papers() if d.get("written") or str(r.get("short_id") or "").strip()), key=lambda x: x[0])[-3:]      # written = its words held, whatever became of it later
    return len(last) == 3 and len({s for _t, s in last}) == 1 and bool(last[0][1]) and now - last[-1][0] < dt.timedelta(hours=24)

def _due_soon(now):
    """May a film be begun within 24 hours? Then nobody waits for an order: with no finished paper, the full price."""
    from whatifs import manage as MG
    return bool(S("COMIC_ON", bool) and not MG.paused() and room(now + dt.timedelta(hours=24)))

def _orders_out(fid):
    """The rows of this paper's half-price orders that are not yet read."""
    from whatifs import models as M
    return [r for r in store().rows("Text_Batches") if str(r.get("key")).startswith(f"{M.LATER}{fid}|") and r.get("state") in ("open", "sending")]

def _film_due_next(p, now):
    """Is this the waiting paper whose film is due? make() mends that one: no write-ahead visit writes on it."""
    return bool(_due_soon(now) and not _line() and (w := _ready()) and p["id"] == w[0]["id"])

def _month_mend(old, now):
    """May this waiting paper be mended on the month's money at half price now? Once a film; never the paper whose film is due (make() mends that one at the full price)."""
    from whatifs import comicwrite as CW, governor as G, manage as MG
    return bool(S("COMIC_ON", bool) and not MG.paused() and CW.half_on() and not old.get("own_mend") and not _film_due_next(old, now)
                and G.extras_allowed(relaw_inr(), kind="film", ref=old["id"])[0])

def ahead_due(now=None):
    """Would write_ahead pay for a paper now (the hourly job's question, preprod --check)? Pays nothing, writes nothing, never raises."""
    from whatifs import comicwrite as CW, governor as G, manage as MG
    from whatifs.org import finance as FIN
    now = now or now_utc()
    from whatifs import papermend as PMD
    if PMD.due(now): return True      # 1 Jan 2027: the desk's picture orders for a paper that waits: free; every paid step of the visit asks its own door
    try:
        if S("COMIC_PAPERS_ON", bool) and (why := method_off()): log(f"comic films: no paper is due: {why}", "WARN"); return False
        open_ = [d for r, d in papers() if not str(r.get("short_id") or "").strip() and (d.get("step") in ("writing", "ordered") or d.get("mending"))]
        if any(_orders_out(d["id"]) for d in open_): return bool(S("COMIC_PAPERS_ON", bool) and not S("CHANNEL_SHUT_AT"))      # reading costs nothing
        if not open_ and _no_paper(now):
            old = bool(S("COMIC_PAPERS_ON", bool) and not S("CHANNEL_SHUT_AT")) and _old_law(now)
            return bool(old and (FIN.wide_run("story", relaw_inr(), lambda: 0, now)[0] == "ran" or _month_mend(old, now)))
        if FIN.wide_run("story", writing_inr() + CW.more_inr(), lambda: 0, now)[0] == "ran": return True
        return bool(S("COMIC_ON", bool) and not MG.paused() and G.extras_allowed(writing_inr(), kind="film")[0])
    except Exception as x: log(f"comic films: whether a paper is due could not be read: {scrub(x)[:160]}", "WARN"); return False

def _wd(p):
    wd = os.path.join(WORK, p["id"]); os.makedirs(wd, exist_ok=True); return wd

def _go_on(p, now, credit, urgent=False, half=False, idea=None):
    """ONE paper is taken as far as this visit can: a new one (idea = ideas()[0]), the picked-up one (half), one that waits for an order, or a waiting one whose mend is out (p["mending"]).
    -> ("ready" | "mended" | "out" | "gone" | why not). The free credit first, then the month's money; with neither, what is answered is still read."""
    from whatifs import comicwrite as CW, governor as G, manage as MG, models as M
    from whatifs.org import finance as FIN
    if not half and not idea:      # it waited: a film may have taken it meanwhile
        p = next((d for d in _ready() + _ordered() if d["id"] == p["id"] and (d.get("step") == "ordered" or d.get("mending"))), None)
        if p is None: return "gone"
    with _waiting(p["id"]) if not idea else contextlib.nullcontext():
        return _go_on_with(p, now, credit, urgent, half, idea)

def _go_on_with(p, now, credit, urgent, half, idea):
    from whatifs import comicwrite as CW, governor as G, manage as MG, models as M
    from whatifs.org import finance as FIN
    mend = bool(p.get("mending")); wd = _wd(p)
    if not mend: p["step"] = "writing"
    def job(ep=None, ask=None, spend=True):
        if half and spend: p["picked"] = int(p.get("picked") or 0) + 1
        if ep: ep = p.setdefault("ep", ep)      # picked up on another day: the same id, so its own stop still counts what it cost
        have = {} if idea or half else SF._back(p, wd)      # before a waiting paper's row changes: an archive that cannot be fetched leaves it as it was
        _keep(p, now)
        if idea:
            if not _first(p, now): return "gone"
            _take(idea, now, p["id"])
        how = {"urgent": urgent, "may_spend": spend, "wait_min": 0}      # the visit waits once for all its papers (write_ahead)
        try:
            if half: have = SF._back(p, wd)
            if mend: _relaw(p, wd, have, now, ep, ask, how)
            else: _write(p, wd, have, ep, ask, now=now, how=how)
        except M.BatchLater as x: log(f"comic film {p['id']}: {scrub(x)[:200]}", "INFO", p["id"]); return "out"
        except Waits as x:      # the writer is away: no try is lost
            if half and spend: p["picked"] = max(0, int(p.get("picked") or 1) - 1)
            if not (idea or half or mend): p["step"] = "ordered"
            _keep(p, now); return f"waits:{x}"
        except Held as x: return str(x) or "held"      # a fault of this paper, not of the lane
        except Exception:      # a waiting paper that broke goes back to waiting, at most PICK_UPS times, then it is picked up and closed as any other
            if not (idea or half or mend) and int(p.get("picked") or 0) < PICK_UPS: p.update(step="ordered", picked=int(p.get("picked") or 0) + 1); p.pop("out", None); _keep(p, now)
            raise
        return ""
    status, why = FIN.wide_run("story", relaw_inr() if mend else writing_inr() + CW.more_inr(), lambda: job(FIN.wide_id("story", now, p["id"] + ("-law" if mend else "")), credit), now)
    if status != "ran" and status != "failed" and S("COMIC_ON", bool) and not MG.paused() and G.extras_allowed(relaw_inr() if mend else writing_inr(), kind="film", ref=p["id"])[0]: status, why = "ran", job()
    if status != "ran" and not idea and _orders_out(p["id"]): status, why = "ran", job(spend=False)      # no money today: an answer is read all the same
    if _taken(p["id"]): return "gone"      # K53: a film began it meanwhile: its row is the film's
    if status != "ran":
        if idea and any(r.get("id") == p["id"] for r, _d in papers()) and "write" not in SF._rows(p): _dropped(p, f"broken: {scrub(why)[:120]}", now)
        elif half and "write" not in SF._rows(p): _dropped(p, f"broken: {scrub(why)[:120]}", now)
        return f"{status}: {why}"
    if why == "out" or why.startswith("waits:"):
        if _dry(p, now): return _let_go(p, mend, now)
        _keep(p, now)
    if why == "out":
        if not mend: p["step"] = "ordered"; p.pop("out", None); p.pop("picked", None); _keep(p, now)      # a visit is not a broken job
        return "out"
    if why == "gone" or why.startswith("waits:"): return why
    if mend: return "mended"
    if why and UNREAD.search(why):      # RULES 41: a reply nobody could read is the model's fault, not the idea's: it waits again, once
        _dropped(p, f"broken: {scrub(why)[:120]}", now); log(f"comic film {p['id']}: its reply could not be read, its idea waits again: {scrub(why)[:200]}", "WARN", p["id"]); return why
    if why: _close(p, f"refused: {scrub(why)[:160]}", now); log(f"comic film {p['id']}: its paper is refused: {scrub(why)[:200]}", "WARN", p["id"]); return why
    p["step"] = "ready"; p.pop("out", None); _keep(p, now); log(f"comic film {p['id']}: its paper is written ahead", "INFO", p["id"]); return "ready"

def write_ahead(now=None):
    """Papers are written ahead and kept (step "ready") while fewer than stock_most() finished or ordered papers wait and an idea waits (cell COMIC_PAPERS_ON, also while COMIC_ON is FALSE): on the free Claude credit
    (finance.wide_run, lane "story", as the stories ahead are); with COMIC_ON TRUE also from the month's money, if its door says yes. One new paper a visit; on the month's money its Claude steps are ordered
    at half price (step "ordered"), and every visit takes every such paper on and waits once for all their orders (models.visit_wait_s). Never raises."""
    from whatifs import comicwrite as CW, models as M
    from whatifs.org import finance as FIN
    now = now or now_utc(); none = lambda why: {"written": 0, "why": why}
    from whatifs import papermend as PMD; PMD.visit(now)      # 1 Jan 2027: the desk's picture orders for the papers that wait; free, never raises
    try:
        if not S("COMIC_PAPERS_ON", bool) or S("CHANNEL_SHUT_AT"): return none(_no_paper(now))
        if off := method_off(): log(f"comic films: no paper is written ahead: {off}", "WARN"); return none(off)
        credit = lambda role, prompt, **kw: CW._door("story_reader" if role == "gem_pro" else role, prompt, **kw)      # the credit pays Claude alone
        if (head := next(iter(_ready()), None)) and old_paper(head) and FIN.wide_open(now, "story"): _give_back(head, old_paper(head), now)      # the next in line is of the old method: written anew on the free credit, before its turn
        for d in _ordered():
            if old_paper(d): _give_back(d, old_paper(d), now)
        half = _picked_up()
        if half and old_paper(half): _give_back(half, old_paper(half), now); half = None
        done, seen, why = [], {}, ""
        due = _due_soon(now) and not _ready() and not _line()      # no finished paper and a film due: the paper nearest to it at the full price
        def go(p, **kw):
            seen.setdefault(p["id"], (p, kw.get("urgent", False)))
            try: got = _go_on(p, now, credit, **kw)
            except Exception as x:
                if kw.get("half") or kw.get("idea"): raise
                got = f"{type(x).__name__}: {scrub(x)[:200]}"; log(f"comic film {p['id']}: this visit did not take it on: {got}", "WARN", p["id"])      # it holds no other paper up
            if got == "ready": done.append(p["id"])
            return got
        waiting = _ordered() + [d for d in _ready() if d.get("mending") and not _film_due_next(d, now)]
        if half: why = go(half, half=True, urgent=due)
        for p in waiting:
            first = bool(_ready()) and p["id"] == _ready()[0]["id"]
            why = go(p, urgent=_due_soon(now) and not _line() if first else due and not half and p is waiting[0])
        if not half and not (due and waiting):
            why = _no_paper(now)
            if not why: w = _may_write(now); new = _paper(w, now, ahead=True); why = go(new, idea=_its(w, new), urgent=due)
            else:
                old = _old_law(now)
                if old:
                    status, _ = FIN.wide_run("story", relaw_inr(), lambda: _relaw(old, _wd(old), SF._back(old, _wd(old)), now, FIN.wide_id("story", now, f"{old['id']}-law"), credit), now)
                    if status != "ran" and status != "failed" and _month_mend(old, now):
                        old["own_mend"] = True
                        how = {"urgent": False, "may_spend": True, "wait_min": 0}
                        try: _relaw(old, _wd(old), SF._back(old, _wd(old)), now, how=how); seen[old["id"]] = (old, False)
                        except M.BatchLater: seen[old["id"]] = (old, False)
                        except Waits as x: return none(f"waits:{x}")
        had, tried = M.WAITED["s"], set()      # THE VISIT'S ONE WAIT: whatever is answered in it takes its paper a step on, which orders the next one
        while True:
            live = {d["id"] for d in _ordered() + [d for d in _ready() if d.get("mending")]}
            out = {fid: {r["batch_id"] for r in _orders_out(fid) if r.get("state") == "open"} - tried for fid in seen if fid in live}
            ended = M.batch_wait(set().union(*out.values()), M.visit_wait_s() - (M.WAITED["s"] - had)) if any(out.values()) else set()
            if not ended: break
            tried |= ended
            for fid, bids in out.items():
                if bids & ended: why = go(seen[fid][0], urgent=seen[fid][1])
        if done: return {"written": len(done), "id": done[0]}
        return none(why or "its orders are out")
    except Exception as x: log(f"comic films: no paper was written ahead: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return none(scrub(x)[:200])

def _shelve(p, faults):
    """The idea of a paper that is not ready says so, with its faults: a person may mend it and set it to waiting again."""
    row = next((r for r in ST.rows(IDEA) if r.get("id") == p.get("idea")), None)
    if row: SPL._row(IDEA, row["id"], None, json=SPL._js(dict(_js(row), state="not ready", faults=[str(f)[:200] for f in faults[:20]])))

def _dropped(p, how, now, keep=False):
    """A paper that broke, not by its own fault: closed, and its idea waits again, once: an idea whose papers broke twice is given up. keep = what it paid for serves the idea's next try (_revive)."""
    n = p["dropped"] = int(p.get("dropped") or 0) + 1      # a paper opened again is one row: its drops are counted on it
    _close(p, how, now)
    if n + sum(1 for r, d in papers() if d.get("idea") == p.get("idea") and r.get("id") != p["id"] and str(r.get("short_id") or "").startswith("broken")) >= 2: return log(f"comic films: the idea {p.get('idea')} broke twice and is given up", "WARN")
    row = next((r for r in ST.rows(IDEA) if r.get("id") == p.get("idea")), None)
    if row: SPL._row(IDEA, row["id"], now, json=SPL._js(dict(_js(row), state="waiting", **({"kept": p["id"]} if keep and SF._rows(p) else {}))))


GIVES_MOST = 2      # so often a film's pictures may fail before its idea stays off the list
def _give_way(p, why, now):
    """The film's paper is closed, what it paid for is kept for its next try (_revive), its idea goes back to the end of the list (not taken again today; after GIVES_MOST times a person may set it waiting), the next one starts at once, he hears one line."""
    from whatifs import notify as NT
    n = p["gave"] = int(p.get("gave") or 0) + 1
    for k in ("safe_wait", "safe_draws"): p.pop(k, None)      # its next try asks its missing shots anew
    _close(p, f"gaveway: {why}", now); log(f"comic film {p['id']}: it gives way: {why}", "WARN", p["id"])
    row = next((r for r in ST.rows(IDEA) if r.get("id") == p.get("idea")), None); kept = bool(row and SF._rows(p)) and not p.get("unfit")      # a voice of the wrong length serves no next try
    if row: SPL._row(IDEA, row["id"], now, ts=iso(now), json=SPL._js(dict({k: v for k, v in _js(row).items() if k != "kept"}, state="waiting" if n < GIVES_MOST else "not ready", first=False, gave_way=iso(now)[:10], **({"kept": p["id"]} if kept else {}))))
    free = not current() and room(now); no = _unsound(now) if free else ""      # M7: the one begun in its place is a new film: its keys and prices are looked at too; a no leaves the place empty till the next day
    line = "A long film gave way: its pictures could not be finished. " + ("Its idea is back on the list" if n < GIVES_MOST else "That was its last try by itself, its idea is off the list") + (", what was paid is kept" if kept else "") + (", and the next one waits: a check before it failed." if no else ", and the next one starts.")
    if p.get("unfit"): line = line.replace("its pictures could not be finished", "its telling did not fit the film's length")
    try: NT.send("slot_skipped", line, episode=p["id"], dedupe_key=f"comic_gaveway|{p['id']}" + (f"|{n}" if n > 1 else ""))
    except Exception as x: log(f"the line about the comic film was not sent: {scrub(x)[:120]}", "WARN")
    try:
        if free and not no: begin(now, bool(p.get("private")))      # JOB K30 D: the one a hand run begins here is private too
    except Exception as x: log(f"comic films: the next film could not be begun yet ({scrub(x)[:120]}): the next job begins it", "WARN")
    return {"ok": False, "why": why, "id": p["id"], "gave_way": True}


# ------------------------------------------------------------------ one film, step by step
def _whole_look(p, script):
    """27 Dec 2026: before any voice or picture is bought, the whole look's page goes to the film's log as one block; a floor missed by more than half is told in one plain line naming the part."""
    from whatifs import comicwrite as CW, wholelook as WL
    if not WL.on() or script.get("rows_by_code"): return      # RULES 48: rows made by code are no picture of the film: its planned shots are counted by paintplan
    clock = CW.estimate(script["lines"])
    log(f"comic film {p['id']}: the whole look\n{WL.page(script, clock)}", "INFO", p["id"])
    bad = WL.severe(script, clock)
    p["look"] = bad[:3]      # told, never a wait: nobody is there to end it (L231; the rows' own mend after this count: K14)
    if bad: log(f"comic film {p['id']}: missed by more than half: {bad[0]}", "WARN", p["id"])

def _move_mend(p, script, v, wd):
    """The move measure after drawing (27 Dec 2026), beside the whole look (WHOLE_LOOK_ON): the finished
    silent film is measured for motion by itself (whatifs/moves.py) and the numbers stand in the film's
    record. TELLS (27 Dec 2026): the measure only finds the still places; it never chooses a deed and
    never redraws a row by code - that is the viewer's step below. A measurement that cannot be read is
    logged and the film goes on. On a painted film the measure does not run at all (its shots are paintings, not the stage's deeds)."""
    from whatifs import paintfilm as PF
    from whatifs import kit3d as KT
    if PF.is_painted(script) or KT.is_kit(script): return None
    try:
        from whatifs import comicshots as CS, moves as MV, stagerows as SR, wholelook as WL
        if not (WL.on() and MV.on()): return None
        rows, clock = script.get("rows") or [], (v or {}).get("clock") or {}
        path = os.path.join(wd, "silent.mp4")
        if not rows or not os.path.exists(path): return None
        fps = SR.FPS if staged(script) else FPS
        spans = [(a / fps, b / fps) for a, b in CS.spans(rows, clock, fps)]
        got_m = MV.measure(path, spans, frozen=MV.frozen_rows(rows))
        still = MV.still_texts(rows, got_m, spans)
        p["move"] = {"share": got_m["share"], "moments": got_m["moments"]}
        if still: p["move_still"] = still
        _keep(p)
        log(f"comic film {p['id']}: moves by itself {got_m['share']} per cent (median), in {got_m['moments']:.0f} per cent of the moments" + (f"; still weak by the measure: {'; '.join(still[:3])}" if still else ""), "INFO", p["id"])
        return {"result": got_m, "still": still, "rows": rows}
    except Waits:
        raise
    except Exception as e:
        log(f"comic film {p.get('id')}: the move measure could not be read ({scrub(e)[:120]}); the film goes on", "WARN", p.get("id")); return None

def _viewer_tell(script, mends):
    """What was missing told to the drawer of a bought picture: its words gain it, once a why a picture,
    however often the viewer looks. On the stage text mends nothing: there _viewer_stage_mend changes
    what is really drawn."""
    from whatifs import viewer as VW
    if staged(script): return
    for m in mends or []:
        why = str(m.get("why") or ""); told = f"[viewer: {why}] {VW.instruction(why)}"
        for i in m.get("rows") or []:
            if not isinstance(i, int) or not 0 <= i < len(script.get("rows") or []): continue
            r = script["rows"][i]
            key = f"pic:{i}" if r.get("kind") == "picture" else str(r.get("place") or "")
            for x in script.get("pictures") or []:
                if x.get("key") == key and told not in str(x.get("words") or ""): x["words"] = f"{x.get('words') or ''} {told}".strip()

def _viewer_stage_mend(script, mends):
    """The stage mends (TELLS): dark, empty, cannot read it and face missing change the drawn row
    itself (viewer.stage_mend) - never a line in "wants", never plainer. Returns the rows changed."""
    from whatifs import viewer as VW
    changed = []
    for m in mends or []:
        for i in m.get("rows") or []:
            if not isinstance(i, int) or not 0 <= i < len(script.get("rows") or []): continue
            r = script["rows"][i]; new = VW.stage_mend(r, m.get("why"))
            if new != r: script["rows"][i] = new; changed.append(i)
    return changed

def _viewer_ev(script, rows):
    """The viewer's rows in mend()'s words: a stage row by its scene alone (its row is already changed,
    by the stage mend or by the writer; plainer is never called for the viewer), a bought picture by
    its place or its row."""
    out, seen = [], set()
    for i in rows or []:
        if not isinstance(i, int) or not 0 <= i < len(script.get("rows") or []): continue
        r = script["rows"][i]
        item = {"scene": i} if staged(script) else {"picture": i} if r.get("kind") == "picture" else {"place": str(r.get("place") or "")}
        key = tuple(sorted(item.items()))
        if key not in seen: seen.add(key); out.append(item)
    return out

def _viewer_back(p, script, v, back, ask=None):
    """TELLS sent back: the rows go to the rows writer as before drawing, with what the stranger saw,
    in one call at the reshoot step's price; only the rows changed come back. No room: nothing asked. On a painted film the rows writer is not asked: its named lines go back to paintplan instead (_viewer)."""
    from whatifs import paintfilm as PF
    if PF.is_painted(script) or not staged(script) or not back: return []
    rows = script.get("rows") or []
    from whatifs import comicwrite as CW, stagewrite as SW
    try: _pays(p, "the rows writer for the rows that tell nothing", CW.inr(CW.usual("reshoot")), "check")
    except Exception as x: log(f"comic film {p['id']}: the rows that tell nothing were not sent back ({scrub(x)[:120]})", "WARN", p["id"]); return []
    if ask is None:
        ask = lambda role, prompt, **kw: CW._door(role, prompt, **{k: val for k, val in kw.items() if k != "episode"}, episode=p["id"])
    idxs = [b["row"] for b in back if isinstance(b, dict) and isinstance(b.get("row"), int)]
    saw = {b["row"]: str(b.get("saw") or "") for b in back if isinstance(b, dict) and isinstance(b.get("row"), int)}
    new = SW.tells_rewrite(rows, script.get("lines") or [], script.get("rooms") or [], None, ask,
                           idxs=idxs, saw=saw or None, clock=(v or {}).get("clock") or {}, ep=p["id"])
    changed = [i for i in idxs if i < len(new) and new[i] != rows[i]]
    if changed: script["rows"] = new
    return changed

def _tells_record(p, script, back):
    """What still tells nothing after the rounds: the film's record (script["tells"]) and the lesson
    book in plain words, the three commonest told to the next film's rows writer. Never a hold."""
    from whatifs import moves as MV
    if not back: script.pop("tells", None); return []
    lines, rows = script.get("lines") or [], script.get("rows") or []
    texts, items = [], []
    for b in back:
        i = b.get("row") if isinstance(b, dict) else None
        if not isinstance(i, int) or not 0 <= i < len(rows): continue
        r = rows[i] if isinstance(rows[i], dict) else {}
        ln = lines[r["line"]] if isinstance(r.get("line"), int) and 0 <= r["line"] < len(lines) else {}
        deed = MV.deed_of(r)
        phrase = "he stands and talks" if deed in ("idle", "talk", "listen", "hold", "sit", "stand", "none") else "he moves but tells nothing"
        text = f"row {i + 1}: {phrase} while the words say {ln.get('say') or ''}"
        texts.append(text)
        items.append({"row": str(i + 1), "deed": deed, "place": str(r.get("place") or r.get("set") or "nowhere"), "text": text})
    if texts: script["tells"] = texts
    else: script.pop("tells", None)
    try: MV.record_stills(p.get("id", ""), items)
    except Exception: pass
    return texts

def _fits_note(p, script, ev, wd):
    """Record the misfits a passed check named, in the film's paper and lesson book, once a film (never a fail)."""
    from whatifs import comiccheck as CC
    mis = [dict(m) for m in (ev or {}).get("misfits") or [] if isinstance(m, dict) and str(m.get("why") or "").strip()]
    if not mis: return []
    script["misfits"] = mis
    try:
        with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
        SF._store(p, "script", wd, ["script.json"])
    except Exception: pass
    if not p.get("misfits_noted"):
        p["misfits_noted"] = True
        try: CC.note_misfits(p.get("id", ""), mis)
        except Exception as x: log(f"comic film {p.get('id')}: its misfit lessons were not kept ({scrub(x)[:100]})", "WARN", p.get("id"))
        _keep(p)
    return mis


def _fits_redraw(p, script, ev, v, wd, rec):
    """A passed check with misfits: redraw only the feared moments once, if FITS_ON, a viewer round and the money door allow; any fault leaves the film as it was and it goes on."""
    from whatifs import comiccheck as CC, eyemend as EYE, paintfilm as PF, paintplan as PP, viewer as VW
    mis = script.get("misfits") or []
    left = int(p.get("viewer_rounds") or 0); from whatifs import kit3d as KT; kit = KT.is_kit(script)
    if not mis or not PP.fits_on() or p.get("misfit_redrawn") or VW.rounds() <= 0 or left >= VW.rounds(): return rec, None
    try:
        seen = [m for m in mis if m.get("of") != "sound"]; EYE.voice_note(p, [m for m in mis if m.get("of") == "sound"]); heard = any(m.get("of") == "sound" and CC.sound_word(m.get("why")) not in CC.VOICE_NOTED for m in mis)      # mend 7: a wrong sound goes to the sound mend alone: no shot is asked, no clip is made
        if not seen and not heard: return rec, None
        early = (p.get("eye") or {}).pop("for_door", None)      # a redraw makes new bytes: the door's look is kept for them again
        def stands():
            if early: p["eye"]["for_door"] = early
            return rec, None
        if not _redraw_room(p, v["seconds"], PF.is_painted(script) and bool(seen)): return stands()
        p["misfit_redrawn"] = True; p["viewer_rounds"] = left + bool(seen); _keep(p)
        _pays(p, "the misfit's shot", door_inr(v["seconds"], full=True) - door_inr(v["seconds"], own=True), "check")
        if PF.is_painted(script):
            shots = lambda: json.dumps(script.get("painted", {}).get("shots"), default=str)
            before = json.dumps([script.get("painted", {}).get("shots"), script.get("painted", {}).get("plans")], default=str); first = shots()
            mend(p, script, {"mend": mis}, wd)
            drawn = json.dumps([script.get("painted", {}).get("shots"), script.get("painted", {}).get("plans")], default=str) != before
            if not drawn and not heard:
                log(f"comic film {p['id']}: its misfits got no new shot; the film goes on", "WARN", p["id"]); return stands()
            if drawn:
                from whatifs import paintalive as PA
                PA.told_again(p, script, v, wd)
                if not heard and (script["painted"].get("told") or {}).get("back") is not None and shots() == first:
                    log(f"comic film {p['id']}: its first scenes were the better ones or nobody compared them: the film stays as it is", "INFO", p["id"]); PF._dump(p, script, wd); return stands()
            if drawn or not os.path.exists(os.path.join(wd, "silent.mp4")): PF.film(p, script, v, wd)
        else:
            mend(p, script, {"mend": mis}, wd)
            if seen or not os.path.exists(os.path.join(wd, "silent.mp4")): scenes(p, script, v, wd)
        made = sound(p, script, v, wd, float(p.get("under") or 0))
        rec = record(p, script, v, made)
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(rec, f)
        p["filmed"] = int(p.get("rounds") or 0); _keep(p)
        SF._store(p, "film", wd, ["film.mp4", "comic.json"], {"missed": made["missed"], "heard": made.get("heard", ""), "of": _of(p)})
        log(f"comic film {p['id']}: its misfits were {'redrawn' if seen else 'mixed again, no picture touched'}: " + "; ".join(str(m.get("why") or "") for m in mis)[:240], "INFO", p["id"])
        return rec, made
    except (GiveWay, SafeWait): raise
    except Exception as x:
        if kit and isinstance(x, Waits): _drawn_anew(p, script); raise      # its machines are drawing the new shots: the next job joins and sounds them
        log(f"comic film {p['id']}: its misfits were not redrawn ({scrub(x)[:140]}): the film goes on", "WARN", p["id"])
        return rec, None


def _drawn_anew(p, script):
    """A 3D film's mended shots are being drawn (kit3d_was: its paper before them). The film in the store shows the old ones: the next job makes it from the new ones, never takes it as it lies there (make: filmed)."""
    if script.get("kit3d_was"): p["filmed"] = -1
    _keep(p)


def _viewer(p, script, v, wd, measure=None, ask=None):
    """THE VIEWER (27 Dec 2026) and TELLS: the drawn and voiced film is looked at by the stranger without
    words (three pictures a row), by the tired viewer sheet by sheet with the words spoken there, and by
    code beside them. Rows that tell nothing go back to the rows writer with what the stranger saw; the
    other whys (dark, empty, cannot read it, face missing) are mended on the stage itself or told to the
    picture drawer. At most VIEWER_MENDS_MOST rounds for both looks together, only those scenes drawn
    again, the clock and the sound untouched; what stays lame or still tells nothing is written on the
    film's record (script["lame"], script["tells"]) and in the lesson book. Never a hold, never a raise.
    Returns the new made (its film drawn again) or None."""
    from whatifs import viewer as VW
    if not VW.on() or p.get("viewer_done"): return None
    from whatifs import kit3d as KT0; kit = KT0.is_kit(script)
    made, left, back = None, [], []
    only = None      # L357: after a mend, the next look is at the mended rows alone
    def more(n):
        try: _pays(p, "the viewer's second road", n, "check"); return True
        except Exception: return False
    try:
        for rnd in range(min(int(p.get("viewer_rounds") or 0), VW.rounds()) if kit else 0, VW.rounds() + 1):      # a 3D film comes back here in a later job, its mended shots drawn: that round is not had twice
            try:
                rows_now = script.get("rows") or []
                only_s = None if only is None else sum(b - a for a, b, i in VW.intervals_of(rows_now, v["clock"]) if i in only)
                _pays(p, "the viewer's looks", VW.inr(v["seconds"], len(rows_now), only_s), "check")
            except Exception as x:
                log(f"comic film {p['id']}: the viewer was not paid for ({scrub(x)[:120]}): the film goes on", "WARN", p["id"])
                break
            kept = {} if measure else {"ask": _kept_viewer(p, VW._asker(more))}
            got = (measure or VW.measure)(os.path.join(wd, "film.mp4"), script, v["clock"], p["id"], only=only, more=more, **kept)
            left = (left if only is not None else []) + list(got.get("lame") or [])
            back = got.get("back") or []
            if got.get("strongest") is not None and only is None: script["viewer_strongest"] = got["strongest"]
            if got.get("move"): p["move"] = got["move"]
            if only is None and isinstance(got.get("strips"), dict) and got["strips"].get("told") is not None: script["told"] = sorted(int(r) for r in (got["strips"].get("told") or {}) if isinstance(r, int) or str(r).isdigit()); script["told_unasked"] = [int(r) for r in got["strips"].get("unasked") or []]
            if not got.get("mend") and not back: break
            if rnd >= VW.rounds(): break
            ev_rows = []; ev_whys = {}
            from whatifs import paintfilm as PF
            from whatifs import kit3d as KT
            painted = PF.is_painted(script) or KT.is_kit(script)
            if got.get("mend"):
                if painted:
                    for m in got["mend"]:
                        for i in m.get("rows") or []:
                            if isinstance(i, int): ev_rows.append(i); ev_whys[i] = str(m.get("mend") or m.get("why") or "")
                elif staged(script): ev_rows += _viewer_stage_mend(script, got["mend"])
                else:
                    _viewer_tell(script, got["mend"])
                    for m in got["mend"]: ev_rows += [i for i in m.get("rows") or [] if isinstance(i, int)]
            if painted:
                for b in back or []:
                    if isinstance(b, dict) and isinstance(b.get("row"), int): ev_rows.append(b["row"]); ev_whys[b["row"]] = str(b.get("saw") or "")
            else:
                ev_rows += _viewer_back(p, script, v, back, ask=ask)
            if not ev_rows: break
            p["viewer_rounds"] = rnd + 1; _keep(p)
            if painted:      # what the viewer names by scene or line: new shots for those lines (paintplan once more, with their words), drawn again here (only those segments are missing)
                mend(p, script, {"mend": [{"scene": i, "row": i, "why": ev_whys.get(i, "")} for i in ev_rows]}, wd)
                if KT.is_kit(script): scenes(p, script, v, wd)
                else:
                    from whatifs import paintalive as PA
                    PA.told_again(p, script, v, wd); PF.film(p, script, v, wd)
            else:
                mend(p, script, {"mend": _viewer_ev(script, ev_rows)}, wd)
                scenes(p, script, v, wd)
            made = sound(p, script, v, wd, float(p.get("under") or 0))      # the same sound under the new pictures: the clock, the voice and the bed are untouched
            only = set(i for i in ev_rows if isinstance(i, int))
            only |= {i for m in got.get("mend") or [] for i in m.get("rows") or [] if isinstance(i, int)}
            left, back = [x for x in left if x.get("row") not in only], []
    except (GiveWay, SafeWait): raise
    except Exception as x:
        if kit and isinstance(x, Waits): _drawn_anew(p, script); raise
        log(f"comic film {p['id']}: the viewer was not finished ({scrub(x)[:140]}): the film goes on", "WARN", p["id"])
    tells = _tells_record(p, script, back)
    if left:
        script["lame"] = left
        try: VW.note(p["id"], left)
        except Exception: pass
        log(f"comic film {p['id']}: lame stretches stay: " + "; ".join(VW.lame_lines(left)[:6]), "WARN", p["id"])
    else: script.pop("lame", None)
    if tells: log(f"comic film {p['id']}: still tells nothing: " + "; ".join(tells[:4]), "WARN", p["id"])
    try:
        with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
        SF._store(p, "script", wd, ["script.json"])
    except Exception: pass
    from whatifs import paintfilm as PF
    if made is not None and PF.is_painted(script):
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(record(dict(p, viewer_done=True), script, v, made), f)
        SF._store(p, "film", wd, ["film.mp4", "comic.json"],
                  {"missed": made["missed"], "heard": made.get("heard", ""), "of": _of(p), "viewer_done": True})
    p["viewer_done"] = True
    _keep(p)
    return made

def _quicker(p, v, wd, over):
    """A voice over the film's length loses of its own silences (the pauses between its words, the silent lines down to QUIET_S) so much as is over, or all they have; the clock moves with the sound. No word is cut."""
    import numpy as np, soundfile as sf
    words = v["clock"]["words"]; edges = [0.0] + [x for w in words for x in (w["t0"], w["t1"])] + [v["seconds"]]
    blows = v["clock"].get("alone") or []; still = v["clock"].get("still") or []; calls_ = v["clock"].get("calls") or []      # K43d: the silence a great blow is heard in is not taken, nor the quiet round the greatest line
    gaps = [(a, b, BETWEEN_S) for a, b in zip(edges[::2], edges[1::2]) if not any(a < y and x < b for x, y in [q[1:] for q in blows] + still + [[c["t0"], c["t1"]] for c in calls_])] + [(w["t0"], w["t1"], QUIET_S[0]) for w in words if not w["w"]]
    spare = [(a, b - a - keep) for a, b, keep in gaps if b - a > keep + 1e-3]; total = sum(n for _a, n in spare)
    if total <= 0: return v
    share = min(1.0, over / total); cuts = sorted((a + BETWEEN_S / 2, n * share) for a, n in spare)
    try: wave, rate = sf.read(os.path.join(wd, "voice.wav"), dtype="float32")
    except Exception as x: log(f"comic film {p['id']}: its silences were not shortened ({scrub(x)[:100]})", "WARN", p["id"]); return v
    keep = np.ones(len(wave), bool)
    for a, n in cuts: keep[int(round(a * rate)):int(round((a + n) * rate))] = False
    sf.write(os.path.join(wd, "voice.wav"), wave[keep], rate)
    at = lambda t: round(t - sum(max(0.0, min(n, t - a)) for a, n in cuts), 3)
    for u in v["units"]:
        u.update(start=at(u["start"]), end=at(u["end"]))
        for w in u["words"]: w.update(s=at(w["s"]), e=at(w["e"]))
    for w in words: w.update(t0=at(w["t0"]), t1=at(w["t1"]))
    if blows: v["clock"]["alone"] = [[i, at(a), at(b)] for i, a, b in blows]
    if still: v["clock"]["still"] = [[at(a), at(b)] for a, b in still]
    from whatifs import calls as CALL
    for c in calls_: CALL.shift(c, at)
    log(f"comic film {p['id']}: {sum(n for _a, n in cuts):.1f} s of its silences are left out, its voice was over the length", "INFO", p["id"])
    return dict(v, seconds=at(v["seconds"]))

def second_telling(p):
    """Did the story need a second telling (the readers lost it and it was mended, or its voices ran far off the length)? Such a film is FINISHED, never given up for money (the desk's ruling, 31 Dec 2026). What gives
    way for it, in this order: the finer painter (paintbuy.fine_room), the bought great scenes (paintalive.order), the second loud thumbnail's extra tries (loudcover.make). Its painted shots and their movement never."""
    return bool(isinstance(p, dict) and (p.get("second_telling") or p.get("retold")))

def _retell_fits(p):
    """Would a new telling and its voices still fit under the film's stop? Asked as of a film that waits: its writing at half price, everything optional cut."""
    q = dict(p, ahead=True, flags=dict(p.get("flags") or {}))
    for flag, x in _cuts(q, ""): q["flags"][flag] = x
    return _fits(q, 0.0, "")

def _longer_fits(p, sec):
    """Does a film of so many seconds, its voice paid, still fit under its present stop: what is spent or out and all that may not fall after the voices (_painter_rest, as the sheet ask's own gate asks it)? A price that cannot be read = no."""
    try:
        q = dict(p, seconds=sec, flags=dict(p.get("flags") or {}))
        return _had(p["id"]) + (_painter_rest(q, sec, eye=False, gate=True) if _painted_counting(q) else rest_inr(q, "voice")) <= stop(q) + 1e-9
    except Exception as e: log(f"comic film {p['id']}: the price of its {sec:.0f} s was not read ({scrub(e)[:80]})", "WARN", p["id"]); return False

def _length(p, v, wd):
    """K30 G5: a little over or under the length is no reason. Far off: the telling is mended (once; its voices are spoken anew) and the film stays open. Still far off, or no room for that in its money: it gives way, what is paid kept."""
    lo, hi = length_of(p); sec = v["seconds"]; low = least_of(lo) - (2.0 if lo == VOICE_LEAST_S else 0.0)      # the 2 s the finished film's check leaves
    if lo <= sec <= hi: return
    from whatifs import firsttry as FT
    FT.refused("telling", f"the voice ran {sec:.0f} s and the film must run {lo:.0f} to {hi:.0f}: tell it {'longer' if sec < lo else 'shorter'}", p["id"], "fallback")
    if low <= sec <= hi * (1 + LENGTH_OFF) or hi < sec <= LONG_MOST_S and _longer_fits(p, sec): return log(f"comic film {p['id']}: its voices make it {sec:.0f} s long, a little outside {lo:.0f} to {hi:.0f}: it goes on", "WARN", p["id"])
    why = f"its voices make it {sec:.0f} s long, and it must run {lo:.0f} to {hi:.0f}: held before any picture"
    if p.get("desk"): p["far_off"] = 1; raise Waits(why)      # the desk's words are not told anew by us, and no later job takes them on
    if p.get("retold") or not _retell_fits(p): p["unfit"] = 1; raise GiveWay(why)
    p.update(retold=1, ahead=True, half_only=True, step="script"); p["plan"] = dict(p["plan"], length_note=f"Your last telling of this ran {sec:.0f} s spoken aloud and the film holds {lo:.0f} to {hi:.0f} s: tell it {'longer, with more of its deeds' if sec < lo else 'shorter, leaving out whole deeds'}.")
    for k in ("seconds", "stock", "reels_asked", "reels_due", "calls_asked", "calls_due", "calls_done"): p.pop(k, None)
    for what in SF._rows(p):      # the old writing and voices are no longer this film's: the next job makes both anew
        if re.fullmatch(r"write|script|voice(\d*|_calls|_reels)", what): SPL._row(SF.MADE, f"{p['id']}|{what}", short_id="")
    shutil.rmtree(os.path.join(wd, "write"), ignore_errors=True)
    for n in os.listdir(wd):
        if re.fullmatch(r"script\.json|voice(\d*|_calls|_reels)\.(json|wav)", n): os.remove(os.path.join(wd, n))
    _keep(p); raise Waits(f"{why}; the telling is mended")

def _void_rest(p, count):
    """The hours until the judge is asked again; count = the cell of the paper that counts its no-answers ("void_looks" the check's, "void_doors" the door's)."""
    return VOID_RESTS[min(max(int(p.get(count) or 0), 1), len(VOID_RESTS)) - 1]

def _of(p):
    """Which film of this paper: the check's mends and the door's. It stands on the kept film itself, so a job killed between saying and keeping never leaves the film before the mend as the mended one."""
    return f"{int(p.get('rounds') or 0)}.{int(p.get('again') or 0)}"

def _record_kept(p, now):
    """JOB 119 (7): the film's record (filmrecord.record: its paper's versions, who judged it, the voice takes, the paintings, the cutting list) kept in the Drive for good. Never holds a film."""
    from whatifs import filmrecord as FR
    wd = os.path.join(WORK, p["id"])
    def load(n):
        try:
            with open(os.path.join(wd, n), encoding="utf-8") as f: return json.load(f)
        except (OSError, ValueError): return {}
    FR.keep_record(p, load("script.json"), load("voice.json"), wd, now)

@_told_by_its_own
def make(p, wd, now, have=None):
    """The film as far as this job carries it. Each step is kept before the next is paid. Returns the finished row; raises Waits (the next job goes on) or Held (there will be none)."""
    from whatifs import comicwrite as CW, nextpaper as NP, publicdoor as DOOR, release as REL, shorts2 as SH
    os.makedirs(wd, exist_ok=True); at = lambda n: os.path.join(wd, n); have = SF._back(p, wd) if have is None else have      # given = drawn again after a no: what lies here is kept
    def load(n):
        with open(at(n), encoding="utf-8") as f: d = json.load(f)
        if n == "script.json": quiet(d)      # the job's log is public and the film is not out
        return d
    def dump(n, v):
        with open(at(n), "w", encoding="utf-8", newline="\n") as f: json.dump(v, f)
    p.pop("loud_buying", None); p.pop("loud_asking", None)                # marks of a gate that was being asked: a killed job's never hide held money
    out = p.get("out")                                                    # A KILLED JOB PAYS NOTHING TWICE: what went out with it and was not kept
    if str(out or "").startswith("write:"): p["cut_writing"] = True      # RULES 30: a job was killed while it was written
    if out and ((out in have and not out.startswith("paint-")) or (out == "door" and DOOR.verdict(p["id"])[0] != "void") or (out.startswith("write:") and ("script" in have or _book_n(at("write")) > int(out[6:])))): out = None; _back_in(p)      # it was kept before the job died
    if out and out.startswith("paintedcover"): p.setdefault("painted_lost", []).append(out[len("paintedcover"):]); _back_in(p); log(f"comic film {p['id']}: the painted cover {out[len('paintedcover'):]} was paid by a job that was killed: it is not bought again, its drawn cover goes", "WARN", p["id"])
    elif out and out.startswith("loudcover"): p.setdefault("loud_lost", []).append(out); _back_in(p); log(f"comic film {p['id']}: the loud cover {out[len('loudcover'):]} was paid by a job that was killed: it is not bought again", "WARN", p["id"])
    elif out == "loudideas":
        p["loud_ideas_lost"] = True; _back_in(p); log(f"comic film {p['id']}: the loud cover ideas were paid by a job that was killed and not kept: they are not asked again", "WARN", p["id"])
    elif out and out.startswith("paint-") and any(k.startswith(out[len("paint-"):] + "|") for k in p.get("painted_twice") or ()): _back_in(p)      # K33 e: killed over a second painting: the first is kept and is read
    elif out and out.startswith("paint-"): p.setdefault("painted_lost", []).append(out[len("paint-"):]); _back_in(p); log(f"comic film {p['id']}: the painted sheet {out[len('paint-'):]} was paid by a job that was killed: it is not bought again", "WARN", p["id"])
    elif out and out.startswith("pic-"): p.setdefault("lost", []).append(out[4:]); _back_in(p); log(f"comic film {p['id']}: the picture {out[4:]} was paid by a job that was killed: it is not bought again, its place is drawn flat", "WARN", p["id"])
    elif out == "moments": _own_lost(p, wd)
    elif out and out.startswith("eye"): _back_in(p); log(f"comic film {p['id']}: a look or ask of the stranger's eye went out with a job that was killed: it is not bought again", "WARN", p["id"])
    elif out and not _once_more(p, out): raise Stuck(f"a paid call ({out}) went out with two jobs that were killed and was not kept: it is not paid a third time")
    if "script" not in have:                                              # 1. the script
        p["step"] = "script"; SF._clock(MINUTES["script"]); _pays(p, "the script", 0.0, "script" if p.get("stock") or "write" in have else "")      # from the stock or half written (RULES 38 (c): a kept write step): what it has is on the books, the Purse guards the rest
        if not p.get("stock") and not _had(p["id"]):
            need_w = realistic_writing_inr(ahead=_ahead(p))      # the plan's cuts were made for the list's writing: what writing really costs may make one more thing fall
            if need_w + rest_inr(p, "script") > stop(p, "") + 1e-9: _pays(p, "the realistic writing", need_w, "script")
        _write(p, wd, have, now=now)
    elif p.get("unwritten"):                                              # the desk's paper lacks parts: they are made as for any film; its voices are paid, so what cannot be written closes nothing
        p["step"] = "script"; SF._clock(MINUTES["script"]); _pays(p, "the missing parts", 0.0, "voice")
        try: _write(p, wd, have, now=now, closed=load("script.json"))
        except Held as x:
            if isinstance(x.__context__, CW.Declined): raise WriterNo(f"its missing parts: {x}") from x      # refused for good: never asked for ever
            p.update(step="spoken"); raise Waits(f"what the desk's paper lacks ({', '.join(p['unwritten'])}) was not written, its voices are kept: {x}")
        p.pop("unwritten")
    elif "voice" not in have and not NP.told(p) and (p.get("mending") or (not p.get("own_mend") and CW.new_points(p.get("law")))):      # a paper that waited meets what the law and our films learned meanwhile; on the month's money once a film
        SF._clock(MINUTES["script"]); from whatifs import governor as G; ok, why = G.extras_allowed(relaw_inr(), kind="film", ref=p["id"])
        if not ok: raise Waits(f"money: {why}")
        p["own_mend"] = True; _relaw(p, wd, have, now)
    from whatifs import papermend as PMD
    script = PMD.at_film(p, load("script.json"), wd, have, now)      # 1 Jan 2027: the picture orders the desk laid on tab Stories (kind papermend), before a voice is ordered; one that could not be laid holds this film here, unpaid (2 Jan 2027)
    script = NP.own_words(p, script, wd, have)      # ... then the teller's own lines in his own voice; it never stops a film
    from whatifs import flagged as FG
    FG.again(p, script)      # the words the voice really says, where its seller would not say the written ones
    if (name := NP.narrator_of(p, have)) and "voice" not in have: p["narrator"] = name      # settled with its first voice piece
    if "voice" not in have and not p.get("desk") and not os.path.exists(os.path.join(wd, "voice0.json")):      # not a word is spoken yet
        from whatifs import beforevoice as BV
        if BV.mend(p, script, now=now): dump("script.json", script); SF._store(p, "script", wd, ["script.json"])
        _keep(p)
    if "voice" not in have: _whole_look(p, script)                        # 27 Dec 2026: counted and logged before a voice or a picture is bought; a floor missed by over half is told here
    if fresh := "voice" not in have:                                      # 2. the voices, 3. the clock
        if script.get("rows_by_code") and not S("PAINTED_ON", bool): raise Waits("its paper was made to be painted, and the cell PAINTED_ON is off: it waits for it, before its voices are bought")      # RULES 48
        p["step"] = "voice"; v = speak(p, script["lines"], wd, (script.get("paper") or {}).get("people") or (), now=now, paper=script.get("paper") or {})
        if p.get("reworded"): FG.again(p, script); dump("script.json", script); SF._store(p, "script", wd, ["script.json"])
        if v["seconds"] > length_of(p)[1]: v = _quicker(p, v, wd, v["seconds"] - length_of(p)[1])
        if staged(script):
            from whatifs import stagesound as SO
            v["clock"]["held"] = SO.held(script, v["clock"])
            for cl, sl in zip(v["clock"].get("lines") or [], script.get("lines") or []):
                for k in ("pay", "answer", "hurt", "climax", "felt", "strike", "shown"):
                    if sl.get(k) and not cl.get(k): cl[k] = sl[k]
        dump("voice.json", v)
        p["silent"] = round(sum(silence(l) or 0.0 for l in script["lines"]), 2)
        SF._store(p, "voice", wd, ["voice.wav", "voice.json"])      # K30 G5: paid, so kept before anything is said about its length
    v = load("voice.json")
    if "pictures" not in script and (fresh or not p.get("desk") or p.get("far_off")): _length(p, v, wd)
    p["seconds"] = v["seconds"]; _enough(p, "voiced", script)
    if p.get("desk") and staged(script) and "held" not in v["clock"]:
        from whatifs import stagesound as SO
        v["clock"]["held"] = SO.held(script, v["clock"])
    if "pictures" not in script:
        from whatifs import kit3d as KT, paintfilm as PFm
        if KT.take(p, script, v, wd): KT.lives_on(script, v); script["pictures"] = []; dump("script.json", script); SF._store(p, "script", wd, ["script.json"]); _enough(p, "directed"); _enough(p, "painted")      # (a 3D film of the line ahead is as far as it can be: its paper is its directing, and nothing is painted) drawn by our own 3D kit (cell KIT3D_ON): no picture is bought; where it cannot be, the painted road below as ever
        elif PFm.wanted(p, script):
            p["step"] = "pictures"; SF._clock(MINUTES["pictures"])
            from whatifs import eyemend as EYE, flowplan as FP
            if FP.on(): EYE.lay_aside(p)      # JOB K17 B: before the first optional extra of a flowing film
            PFm.prepare(p, script, v, wd)      # the painted road in the place of measure, moments, skins and pictures; on the way back (painted None) the stage way below is taken as today
            if PFm.is_painted(script):
                PFm.lives_on(script, v)      # 1 Jan 2027: a long film lives on 6 s after its last word; one begun before has no mark and ends as it was begun
                script["pictures"] = []; dump("script.json", script); SF._store(p, "script", wd, ["script.json"]); _enough(p, "painted")
            else:
                if staged(script):
                    from whatifs import stagewrite as SW
                    script["rows"] = SW.measure(script["rows"], script["lines"], script.get("paper"), script.get("rooms") or [], v["clock"])
                    script = _own_moments(p, script, v, wd)
                script["pictures"] = wanted(script, v["clock"], pictures_most(p)); dump("script.json", script); SF._store(p, "script", wd, ["script.json"])
                if p.get("out") == "moments": _back_in(p)
        else:
            if script.get("rows_by_code"): raise Waits("its paper was made to be painted, and the cell PAINTED_ON is off: it waits for it")      # RULES 48: its rows are no drawings
            if staged(script):      # JOB 91: the shots on the real voice (kept with the pictures below, so a killed job does it again)
                from whatifs import stagewrite as SW
                script["rows"] = SW.measure(script["rows"], script["lines"], script.get("paper"), script.get("rooms") or [], v["clock"])
                script = _own_moments(p, script, v, wd)      # the moments step: after the voices are measured, before any scene is drawn; kept in script.json below
            script["pictures"] = wanted(script, v["clock"], pictures_most(p)); dump("script.json", script); SF._store(p, "script", wd, ["script.json"])
            if p.get("out") == "moments": _back_in(p)
    _enough(p)
    from whatifs import paintfilm as PFm2
    if staged(script) and not PFm2.is_painted(script) and "skins" not in script:      # the painted skins of its places, bought once inside its purse and kept in Drive, before any scene is drawn; a skin that cannot be had leaves its place plain and the film goes on
        from whatifs import skins
        def _skin_pays(need_inr):
            try:
                _pays(p, "a painted skin", float(need_inr) * _skin_unit_inr() / picture_inr(), "pictures"); return True      # the picture and its one look
            except Exception:
                log(f"comic film {p['id']}: for its money a painted place, the place seen least falls (Rs {float(need_inr):.0f} kept for what must come)", "INFO", p["id"]); return False
        script["skins"] = skins.ensure(p, script, wd, pays=_skin_pays); dump("script.json", script); SF._store(p, "script", wd, ["script.json"])
    _no_flow(p, script)
    p["pictures_all"] = len(script["pictures"]) if not PFm2.is_painted(script) else int(p.get("painted_fields") or len((script.get("painted") or {}).get("fields") or {})); lost = set(p.get("lost") or []); todo = [x for x in script["pictures"] if f"pic-{x['file'][:-4]}" not in have and x["file"][:-4] not in lost]; p["pictures_left"] = len(todo)
    for x in todo:                                                         # 4. the pictures, the most used first, each kept at once
        p["step"] = "pictures"; SF._clock(MINUTES["pictures"]); p["pictures_left"] -= 1; _pays(p, f"the picture {x['file']}", picture_inr(), "pictures")
        _sent(p, "pic-" + x["file"][:-4]); buy(p, x, wd); SF._store(p, "pic-" + x["file"][:-4], wd, [x["file"]], {"key": x["key"]}); _back_in(p)
    p["pictures_left"] = 0; under = float(p.get("under") or 0)
    saved_film = have.get("film") or {}
    if PFm2.is_painted(script) and saved_film.get("of") == _of(p) and saved_film.get("viewer_done"):
        p["viewer_done"] = True
    if not p.get("verdict") and "film" not in have:      # JOB K17 A: the whole story is seen once before any movement is bought or made (a flowing film alone)
        from whatifs import earlylook as EL
        EL.step(p, script, v, wd)
    if (p.get("flags") or {}).get("nosecond") and not p.get("verdict"): p["verdict"] = ["pass", {"why": "no check of its own: the money has no room for a second look, the door's judge is its one look"}]
    while not p.get("verdict"):
        if "film" in have and p.get("filmed") == int(p.get("rounds") or 0) and (have["film"] or {}).get("of") == _of(p): rec = load("comic.json"); made = {"path": at("film.mp4"), "missed": rec["missed"], "sounds": rec["sounds"], "heard": rec.get("heard", "")}; have.pop("film")      # kept by a job that ended
        else:
            p["step"] = "scenes"; SF._clock(MINUTES["scenes"]); scenes(p, script, v, wd)                  # 5. the scenes
            _move_mend(p, script, v, wd)      # the move law: the drawn silent film measured, its weakest rows drawn again where weak; never a hold (27 Dec 2026)
            p["step"] = "sound"; SF._clock(MINUTES["sound"]); made = sound(p, script, v, wd, under)       # 6. the sound and the music
            rec = record(p, script, v, made); dump("comic.json", rec); p["filmed"] = int(p.get("rounds") or 0); _keep(p); SF._store(p, "film", wd, ["film.mp4", "comic.json"], {"missed": made["missed"], "heard": made.get("heard", ""), "of": _of(p)})
        vmade = _viewer(p, script, v, wd)      # 27 Dec 2026: the viewer, drawn and voiced, before the check; never a hold
        if vmade is not None:
            made = vmade
            if PFm2.is_painted(script):
                rec = load("comic.json")
            else:
                rec = record(p, script, v, made); dump("comic.json", rec); _keep(p); SF._store(p, "film", wd, ["film.mp4", "comic.json"], {"missed": made["missed"], "heard": made.get("heard", ""), "of": _of(p)})
        from whatifs import eyemend as EYE
        if (emade := EYE.step(p, script, v, wd)) is not None: made, rec = emade, load("comic.json")      # watched in motion and with sound, mended once, the better film kept
        from whatifs import comiccheck as CC
        mended = int(p.get("rounds") or 0) >= 1      # a mended film: our check looks at its stills, the door watches it whole once
        if mended: rec["mended"] = True
        p["step"] = "check"; SF._clock(MINUTES["check"]); cap = None
        if mended:
            _pays(p, "a look of its check", CC.stills_inr(first=True), "check")
        else:
            st = CC.stills_inr(first=True)
            left = stop(p) - _had(p["id"]) - rest_inr(p, "check") - st      # what is left of the film for the look, its stills beside it paid (until 1 Jan 2027 they were forgotten here, and a tight film was held for their Rs 5)
            need, cap = CC.look_room(left, v["seconds"])     # the look's room from what is left of the film
            _pays(p, "a look of its check", st + need, "check")
        CC.WATCH_CAP = cap      # set only once the look is paid for, and taken back below: another film never inherits it
        CC.ROOM = lambda inr: _had(p["id"]) + inr + rest_inr(p, "check") <= stop(p, "check") + 1e-9
        CC.SURE_ROOM = CC.ROOM
        CC.OTHER = int(p.get("void_looks") or 0) == VOID_MOST - 1      # K53b: the last of the looks: its page goes to another maker's model
        try: _sent(p, "check"); status, ev = judge(rec, made["path"])      # 7. the check
        finally: CC.ROOM = None; CC.WATCH_CAP = None; CC.SURE_ROOM = None; CC.OTHER = False
        ev = dict(ev or {}); p["out"] = None
        if status != "void": p.pop("void_looks", None)
        else:      # K53: no verdict, for any reason, VOID_MOST times in a row
            p["void_looks"] = int(p.get("void_looks") or 0) + 1
            if p["void_looks"] >= VOID_MOST:
                status, ev = _no_judge(p, rec, made["path"], ev)
                if status == "unseen": raise Unseen(f"its check gave no verdict {VOID_MOST} times")
                if status != "void": p.pop("void_looks")
                elif _rejoin(p, wd): p.pop("void_looks"); continue      # joined again: judged again
        if status == "pass" and ev.get("advice_mend") and int(p.get("rounds") or 0) < mend_rounds(p, v["seconds"]):      # a look that only advises still has its moments redrawn, where the money holds the mend and the look after it
            from whatifs import paintfilm as PF, paintplan as PP
            if _fits(p, PF._ask_most(PP.SHOTS_STEP, ()) + CC.stills_inr(first=True), "check"):
                p["rounds"] = int(p.get("rounds") or 0) + 1; _keep(p); under = p["under"] = max(under, mend(p, script, {"mend": ev["advice_mend"]}, wd)); _keep(p); continue
        if status == "fail" and ev.get("mend") and int(p.get("rounds") or 0) < mend_rounds(p, v["seconds"]) + bool(p.get("viewer_mend")):      # the viewer's round is never taken from the check's
            from whatifs import firsttry as FT
            FT.refused("join", "the check of the finished film sent it back to be mended", p["id"])
            p["rounds"] = int(p.get("rounds") or 0) + 1; _keep(p); under = p["under"] = max(under, mend(p, script, ev, wd)); _keep(p); continue      # kept: the next job may be the one that mixes
        if status == "pass":
            his = _one_viewer(p, dict(rec, misfits=ev.get("misfits") or []), made, v)      # V1
            if his:
                if len(his) > 1: p["misfit_redrawn"] = True      # they go in this round: not drawn a second time
                from whatifs import firsttry as FT
                FT.refused("shots", "the viewer found a moment weak, and its shots were made again", p["id"])
                p["rounds"] = int(p.get("rounds") or 0) + 1; _keep(p); under = p["under"] = max(under, mend(p, script, {"mend": his}, wd)); _keep(p); continue
        p["verdict"] = [status, {k: ev.get(k) for k in ("why", "faults", "mend", "not_checked", "digest", "misfits", "mends", "watched")}]; _back_in(p)
    def film_again():
        """The film made from its kept parts, with no check of its own (K95: also the one free rejoining of _covered)."""
        p["step"] = "scenes"; SF._clock(MINUTES["scenes"]); scenes(p, script, v, wd); _move_mend(p, script, v, wd); p["step"] = "sound"; SF._clock(MINUTES["sound"]); made = sound(p, script, v, wd, under)
        dump("comic.json", record(p, script, v, made)); p["filmed"] = int(p.get("rounds") or 0); _keep(p); SF._store(p, "film", wd, ["film.mp4", "comic.json"], {"missed": made["missed"], "heard": made.get("heard", ""), "of": _of(p)})
        return made
    status, ev = p["verdict"]
    if status == "void":
        p.pop("verdict"); p["after"] = iso(now + dt.timedelta(hours=_void_rest(p, "void_looks"))); _keep(p); _away(p, "check", f"The comic film '{p['title']}' waits: it could not be checked yet. The finished film is kept and it goes on by itself.", now)
        raise Waits(f"its check gave no verdict ({scrub(ev.get('why') or '')[:120]}): the next job asks again")
    if status not in ("pass", DOOR.COVERED):
        if p.get("filmed") == -1 and p.get("whole_again"): film_again()      # K95: the one free rejoining a killed job began
        if _again(p, script, wd, ev, v): return make(p, wd, now, _notes(p))
        word, got = "pass", None
        if only_advice(ev.get("faults")): log(f"comic film {p['id']}: only counts of its picture are left after its mends: the maker's word stands", "WARN", p["id"])      # JOB K17 C
        elif not (got := _covered(p, script, v, wd, ev)): raise Held(f"its check said no: {scrub(ev.get('why') or '')[:160]}")
        elif got == "rejoin":      # K95: joined again here, free, and judged by its file alone (the verdict stands)
            film_again(); got = _covered(p, script, v, wd, ev)
            if not got or got == "rejoin": raise Held(f"its check said no: {scrub(ev.get('why') or '')[:160]}")
        if got: word = DOOR.COVERED
        status, ev = word, dict(ev, digest="")      # no digest: the door looks for itself
        p["verdict"] = [status, ev]; _keep(p)
    _fits_note(p, script, ev, wd)
    if not os.path.exists(at("film.mp4")) or p.get("filmed") == -1:                                                             # no check of its own: the film is made here, once
        if "film" in have and p.get("filmed") == int(p.get("rounds") or 0) and (have["film"] or {}).get("of") == _of(p): pass
        else: made = film_again()
    vmade = _viewer(p, script, v, wd)      # 27 Dec 2026: the viewer on the no-second-look road too (once: viewer_done)
    if vmade is not None:
        made = vmade
        if not PFm2.is_painted(script):
            dump("comic.json", record(p, script, v, made))
    from whatifs import eyemend as EYE
    if (emade := EYE.step(p, script, v, wd)) is not None: made = emade      # the road with no second look too (once a film)
    rec = load("comic.json")                                                                           # 8. the cover, the title, the chapters
    if script.get("misfits") and not rec.get("misfits"):
        rec["misfits"] = script["misfits"]; dump("comic.json", rec)
    rec, _misfit_made = _fits_redraw(p, script, ev, v, wd, rec)
    if _misfit_made is not None: made = _misfit_made
    if script.get("misfits") and rec.get("misfits") != script.get("misfits"):
        rec["misfits"] = script["misfits"]; dump("comic.json", rec)
    BAD.again(p, wd)      # a step above may have joined the film anew: its cover is laid on again
    if script.get("misfits"):
        try: SF._store(p, "rec", wd, ["comic.json", "script.json"])
        except Exception: pass
    if "covers" in have: cv = [at(f"cover{k + 1}.jpg") for k in range(COVERS)]
    else: SF._clock(MINUTES["cover"]); cv = covers(p, script, wd); SF._store(p, "covers", wd, [os.path.basename(c) for c in cv + _third(wd)])
    p["covers_done"] = True; _keep(p)      # no thumbnail is ordered after this: nothing is held for one any more
    titles = _more_titles(p, script, wd)      # K40: two more, for YouTube's own test, told the words the covers carry
    titles = _title_that_goes(p, cv, titles, rec)
    try: _note_click_s(p, script, wd)
    except Exception as x: log(f"comic film {p['id']}: click_s was not noted ({scrub(x)[:120]})", "WARN", p.get("id"))
    if isinstance(rec, dict):
        rec["thumbnails"] = [os.path.basename(c) for c in cv]
        if titles: rec["more_titles"] = titles
        if p.get("viewer_said"): rec["viewer_said"] = p["viewer_said"]      # V1: the door does not pay him twice for the same bytes
        if p.get("click_s") is not None: rec["click_s"] = p["click_s"]
        if rec.get("chapters"): rec["desc_chapters"] = True
        if p.get("left_out"): rec["left_out"] = list(p["left_out"])
        from whatifs import worse as WS
        if got := WS.mark(p, script, rec.get("sounds")): rec["worse"] = got; log(f"comic film {p['id']}: not at our best: " + "; ".join(got)[:600], "WARN", p["id"])      # K37: said as the film is made
        else: rec.pop("worse", None)
        _keep(p)
        dump("comic.json", rec)
    if status == "pass" and ev.get("digest") and rec.get("looked") != ev["digest"] and ev["digest"] == REL.sha(at("film.mp4")):      # our own check passed this very cut: the door's judge need not pay for the same looks
        rec["looked"] = ev["digest"]
        if ev.get("watched") is False: rec["mended"] = True      # its stills were seen; the door watches it whole
        else: rec["watched"] = ev["digest"]
        dump("comic.json", rec); have.pop("rec", None)
    eye = p.get("eye") or {}; seen = eye.get("seen") or {}
    if seen and isinstance(rec, dict) and ((digest := REL.sha(at("film.mp4"))) in seen or _door_asked(p)):      # the stranger's answer to these very bytes, kept for the door; {} = the second look was dropped, the door asks none
        rec["stranger"] = {"digest": digest, "said": seen.get(digest) or {}}; dump("comic.json", rec)
        if (have.get("rec") or {}).get("stranger") != digest: have.pop("rec", None)      # stored once: the row's note says which bytes it holds
    if "rec" not in have or p.get("again"): SF._store(p, "rec", wd, ["comic.json", "script.json"], {"stranger": rec["stranger"]["digest"]} if isinstance(rec, dict) and rec.get("stranger") else None)      # small, and never cleared: paper_of
    _click_noted(p, rec, script, now)
    from whatifs import flowplan as FPh, kit3d as KT0
    p["find_seen"] = (PFm2.is_painted(script) or KT0.is_kit(script)) and FPh.find_seen(p, script, v, at("film.mp4"))      # K46: never a promise that is false
    SPL._row(REC, p["id"], now, json=SPL._js(dict(short_rec(p, rec, script), **{k: rec[k] for k in ("drawer", "painted") if rec.get(k)})))      # JOB K30 D: the sending side reads here whether it is painted (_first_painted), also when the door answers in a later job
    row = next((r for r in store().rows("Specials") if str(r.get("id")) == p["id"]), None)
    if not row:
        from whatifs.org import learning as LRN
        heard = line_units(script["lines"], v["clock"])
        kept = SH._keep_master(p["id"], at("film.mp4"), cv[0], now)
        if not kept.get("file"): _away(p, "drive", f"The comic film '{p['title']}' waits: Google Drive did not keep its finished file. It tries again by itself.", now); raise Waits("Drive did not keep the finished film: the next job tries again")
        row = {"line_map": json.dumps(LRN.line_map(heard, []), separators=(",", ":")), "hook": re.split(r"(?<=[.?!])\s+", heard[0]["text"].strip())[0] if heard else "", "slate": f"comic:{p.get('idea') or ''}",
               "ts": iso(now), "id": p["id"], "kind": KIND, "format": FORMAT, "title": p["title"], "status": DOOR.NO_VERDICT, "premise": whole_words(p["plan"].get("wish") or "", 300), "sec": round(v["seconds"], 1),
               "script": "\n".join(l["say"] for l in spoken_lines(script["lines"]))[:40000], "yt_id": "", **kept}
        if PFm2.is_painted(script): row["stranger"] = WM.stamp("", script, v, p)      # K68: who moved each second, kept with the film's numbers (its curve readings come beside it)
        store().append("Specials", [row]); p["mastered"] = int(p.get("again") or 0); _keep(p)
    elif int(p.get("again") or 0) != int(p.get("mastered") or 0):      # drawn again after the door's no: the row holds the new cut and waits for its judge
        kept = SH._keep_master(p["id"], at("film.mp4"), cv[0], now)
        if not kept.get("file"): _away(p, "drive", f"The comic film '{p['title']}' waits: Google Drive did not keep its finished file. It tries again by itself.", now); raise Waits("Drive did not keep the finished film: the next job tries again")
        store().update("Specials", "id", p["id"], {"status": DOOR.NO_VERDICT, "sec": round(v["seconds"], 1), **kept, **({"stranger": WM.stamp(row.get("stranger"), script, v, p)} if PFm2.is_painted(script) else {})}); p["mastered"] = int(p.get("again") or 0); _keep(p)
    if p.get("door_covered") and DOOR.verdict(p["id"])[0] == "void" and p.get("covered_judged"):      # its second no was covered too, and no further look is asked (badsecond)
        left = BAD.file_faults(at("film.mp4"), rec, v["seconds"], made=True); grave = BAD.grave(left)      # exactly the file that goes out (K95: a frozen or still picture, or anything small, never holds)
        if todo := [(t, f) for t, f in grave if not BAD.tried(p, t)]:      # K95: a grave stretch the cover never tried: tried once, free, on exactly that stretch; the film is kept anew and checked here again
            p["last_tried"] = sorted({*(p.get("last_tried") or []), *(t for t, _f in todo)}); _keep(p)
            BAD.cover(p, script, v, wd, {"faults": [f for _t, f in todo]}, looked=False); p["mastered"] = -1; _keep(p); return make(p, wd, now, _notes(p))
        if grave:      # the judge's no stands: no void row that the door's sweep takes for a film waiting for its judge (job 120)
            DOOR.record(p["id"], "fail", {"why": "the covered film is not whole", "no": p.get("door_no") or {}}, REL.sha(at("film.mp4"))); raise DoorNo(f"the covered film is not whole: {'; '.join(f for _t, f in grave)[:160]}")
        if left: BAD._lesson(p, [], [f"as it goes out: {f}" for _t, f in left])
        DOOR.record(p["id"], DOOR.COVERED, {"why": "the judge said no to small things: each is covered by another view or noted", "no": p.get("door_no") or {}}, REL.sha(at("film.mp4"))); p["door"] = True; _keep(p)
    if DOOR.verdict(p["id"])[0] == "void":                                                             # 9. THE DOOR'S JUDGE: only it writes a pass (publicdoor.sweep, for format comic setjudge's own branch)
        same = rec.get("looked") == REL.sha(at("film.mp4"))
        from whatifs import comiccheck as CC
        st = 0.0 if same else CC.stills_inr()      # every road of the stills, as before
        left = stop(p) - _had(p["id"]) - rest_inr(p, "door") - st       # what is left of the film for the look, its stills beside it paid
        need, cap = CC.look_room(left, v["seconds"])     # the look's room from what is left of the film
        free = same and (((rec.get("stranger") or {}).get("digest") == rec.get("looked") and not (rec.get("mended") and rec.get("watched") != rec.get("looked")))
                         or (not rec.get("mended") and (p.get("viewer_said") or {}).get("digest") == REL.sha(at("film.mp4"))))      # the door has its one viewer's answer and no film to watch: it asks nothing
        try:
            CC.WATCH_CAP = cap; p["step"] = "door"; CC.SURE_ROOM = lambda inr: _had(p["id"]) + inr + rest_inr(p, "door") <= stop(p, "door") + 1e-9
            CC.OTHER = int(p.get("void_doors") or 0) == VOID_MOST - 1      # K53b
            if not free: _pays(p, "the door's look", st + need, "door")
            _sent(p, "door"); DOOR.sweep(now, only=p["id"]); p["door"] = True; _back_in(p)
        finally: CC.WATCH_CAP = None; CC.SURE_ROOM = None; CC.OTHER = False
    said = DOOR.verdict(p["id"])[0]
    if said != "void": p.pop("void_doors", None)
    else:
        p["void_doors"] = int(p.get("void_doors") or 0) + 1
        if p["void_doors"] >= VOID_MOST:      # K53
            said = _door_without_a_judge(p, rec, wd)
            if said == "rejoin": return make(p, wd, now, _notes(p))
            if said == "unseen": raise Unseen(f"the door's judge gave no verdict {VOID_MOST} times")
    if said == "void": p["door"] = False; p["after"] = iso(now + dt.timedelta(hours=_void_rest(p, "void_doors"))); _keep(p); raise Waits("the door's judge gave no verdict yet: the next job asks again")
    if said != "pass":
        no = DOOR._ev(DOOR._rows(p["id"], DOOR.VERDICT)[-1])
        if _again(p, script, wd, no, v): return make(p, wd, now, _notes(p))
        got = _covered(p, script, v, wd, no)
        if got == "rejoin": p["mastered"] = -1; _keep(p); return make(p, wd, now, _notes(p))      # K95: joined again, free; the door's no stands and the very file decides (_covered), no new judge is paid
        if not got:
            if BAD.on():      # the sweep told nobody, for it might have been covered
                from whatifs import notify as NT
                try: NT.send("slot_skipped", f"The long film '{p['title']}' is finished and stays private: its check found a fault that could not be mended.", episode=p["id"], dedupe_key=f"setfilm|{p['id']}")
                except Exception as x: log(f"the line about the film that stays private was not sent: {scrub(x)[:120]}", "WARN", p["id"])
            raise DoorNo("the door's judge said no")
        DOOR.record(p["id"], "void", {"why": "its bad seconds are covered"}); p["mastered"], p["door"], p["door_covered"] = -1, False, True; _keep(p); return make(p, wd, now, _notes(p))
    try:
        marks = {k: rec.get(k) for k in ("promise", "world", "form", "new_world", "hit", "goes_on", "power", "lame", "tells", "yardstick", "viewer", "viewer_done", "inside", "act_layer", "alive", "sound_worlds", "hit_teaches", "cover_painted", "captions", "thumbnails", "desc_chapters", "first_deed_s", "act_every_shot", "dead_seconds", "no_dead_second", "drawer", "painted", "early_look", "more_titles") if rec.get(k) not in (None, "", False, [], {})}
        if rec.get("click_s") is not None and not isinstance(rec.get("click_s"), bool): marks["click_s"] = rec["click_s"]
        if marks: SPL._row(REC, p["id"], now, json=SPL._js({**short_rec(p, rec, script), **marks}))
    except Exception as x: log(f"comic film {p['id']}: its marks were not kept on its record row: {scrub(x)[:120]}", "WARN", p["id"])
    try:
        from whatifs import decided as DEC
        if BAD.on(): DEC.mark("COVER_OVER_ON", p["id"])      # the step stood behind this film, whether it was needed or not
        DEC.after_film(p["id"], record=rec, now=now)
    except Exception as x: log(f"comic film {p['id']}: its decisions were not checked: {scrub(x)[:160]}", "WARN", p["id"])
    return next(r for r in store().rows("Specials") if str(r.get("id")) == p["id"])

def _click_noted(p, rec, script, now):
    """The film's row of the click: what its title is made of and which rules of the first seconds its finished paper breaks. A broken check is noted, never a stop."""
    from whatifs import clickrules as CK
    from whatifs.core import channel_name
    if not CK.on(): return
    try:
        paper = script.get("paper") or {}; bill = f"{paper.get('bill') or ''} {(paper.get('gives_up') or {}).get('what') or ''}"
        F = CK.first_faults(script["lines"], rec["clock"], rec["chapters"], rec["rows"] if staged(script) else (), CK.row(p["id"]).get("order"), bill, channel_name())
        CK.note(p["id"], now, title=CK.title_features(p["title"]), title_faults=CK.title_faults(p["title"]), first=F)
        if F:
            log(f"comic film {p['id']}: its first seconds break {len(F)} rule(s): " + "; ".join(F[:4]), "WARN", p["id"])
            from whatifs import firsttry as FT
            FT.refused("telling" if paper.get("telling") else "paper", F[0], p["id"], "fallback")      # JOB 112: the finished film keeps it, the next teller hears it
    except Exception as x: log(f"comic film {p['id']}: its click rules were not noted: {scrub(x)[:160]}", "WARN", p["id"])

def short_rec(p, rec, script):
    """The short record on tab Stories: what the next films may not take again (their closed words, the kind of loss: comicwrite.last_losses), the question the film ends on, the hidden thing's line and the dare, all for its first comment."""
    from whatifs import filmlaws as FL
    L = script.get("lines") or []; q = FL.asking(L); hid = (script.get("paper") or {}).get("find"); hid = str(hid.get("first_comment") or "").strip() if isinstance(hid, dict) and p.get("find_seen") else ""      # asked only where a look saw it (flowplan.find_seen)
    loss = ((script.get("paper") or {}).get("gives_up") or {}).get("kind")
    raw = (script.get("paper") or {}).get("dare")
    if not isinstance(raw, dict): raw = next((l.get("dare") for l in L if isinstance(l, dict) and isinstance(l.get("dare"), dict)), None)
    dare = FL.deal_of(raw, FL.people_names(script.get("paper")))
    plan = p.get("plan") if isinstance(p.get("plan"), dict) else {}
    hit = str(plan.get("hit") or p.get("hit") or "").strip()
    return {"title": p["title"], **{k: rec[k] for k in ("engine", "palette", "opening", "ending")}, **({"loss": loss} if loss else {}), **({"hit": hit} if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", hit) else {}), **({"ask": L[q]["say"]} if q is not None else {}), **({"hidden": hid} if hid else {}), **({"dare": dare} if dare else {}), **FL.travel(script.get("paper"))}

def quiet_windows(script, clock):
    """[[from, to]] film seconds in which the paper orders silence (a silent line, a line's hold, the hush of a moment): the check calls no silence there a fault (JOB K17 C)."""
    from whatifs import stagesound as SO
    lines = script.get("lines") or []; L = clock.get("lines") or []; W = clock.get("words") or []; out = []
    for i, l in enumerate(lines[:len(L)]):
        try: a, b = float(W[int(L[i]["first"])]["t0"]), float(W[int(L[i]["last"])]["t1"])
        except (KeyError, IndexError, TypeError, ValueError): continue
        if silence(l) is not None: out.append([round(a, 3), round(b, 3)])
        elif (h := _hold(l)) > 0: out.append([round(b, 3), round(b + h, 3)])
    try:
        ms = SO.moments(script); deep = SO.deep_index(ms, SO._lines_of(script)) if ms else None
        for k, m in enumerate(ms):
            h = SO.lands(m, clock)
            if h is None: continue
            a, b = SO.hush_window(h, m, k == deep)
            if b > a: out.append([round(a, 3), round(b, 3)])
    except Exception as x: log(f"the hushes of a film were not read ({scrub(x)[:80]})", "WARN")
    return sorted(out)

def record(p, script, v, made):
    """The full record, comic.json (the interface of jobs 73 to 75)."""
    pl = p["plan"]; more = {}
    from whatifs import kit3d as KT, kitfresh as KF, paintfilm as PF
    if PF.is_painted(script):      # a painted film: no stage notes, lacks or own faults stand on its record; the check looks at it as at any film (comiccheck, drawer "painted")
        painted = script.get("painted") or {}
        more = {"drawer": "painted", "painted": {"sheets": [str(s.get("id") or "") for s in painted.get("sheets") or () if isinstance(s, dict) and s.get("ready")],
                                                 "fields": len(painted.get("fields") or {}), "shots": len(painted.get("plans") or ()), "strongest": PF.strongest(script, v)}}
    elif KT.is_kit(script): more = {"drawer": KT.DRAWER, "kit3d": {"shots": len(script["kit3d"].get("shots") or ()), "place": str(script["kit3d"].get("place") or script["kit3d"].get("scene") or ""), "kit": KT.kit_mark(), "shown": KF.shown(script["kit3d"], v)}}      # shown: second, size, camera, place, deeds of each shot, so a drop at a second can be tied to a shot
    elif staged(script):      # what the drawer noted of its shots (paper.js, "tell"): comiccheck asks it
        from whatifs import comicstage as CG
        N = CG.LAST["rows"]; more = {"drawer": "stage", **{k: {i: n[k] for i, n in N.items() if k in n} for k in ("life", "inside", "texts")}}
        if CG.LAST["lacks"]: more["lacks"] = dict(CG.LAST["lacks"])
        own = script.get("own") if isinstance(script.get("own"), dict) else {}
        faults = list(own.get("notes") or []) + [x for x in (CG.LAST.get("own_faults") or []) if x not in (own.get("notes") or [])]
        if faults: more["own_faults"] = faults      # every written scene that stayed plain or failed at the drawer, with its moment's number (w1..w6)
    from whatifs import firsttry as FT
    if S("FIRST_GO_ON", bool):      # Q1: a line a stage, and how many pieces were good at the first try
        got = FT.pieces(p["id"], FT.LONG); more["first_try"] = {k: got[k] for k in ("good", "of", "worst")}; more["stages"] = got["stages"]
    if isinstance(script.get("skins"), dict) and script["skins"]: more["skins"] = script["skins"]      # the painted skins used and bought for this film, and their price
    from whatifs import tellkind as TK
    if kind := TK.of(script.get("paper")): more["tell_kind"] = kind      # whose film it is: the one viewer who judges it finished
    if p.get("desk"): more["desk"] = True
    if p.get("trial"): more["trial"] = True
    if p.get("kit3d_back"): more["kit3d_back"] = p["kit3d_back"]      # it was to be drawn in 3D: why it is painted
    if p.get("mend_not_taken"): more["mend_not_taken"] = list(p["mend_not_taken"])
    if p.get("move_still"): more["move"] = {**(p.get("move") or {}), "still": p["move_still"]}      # the move law: what could not be made to move still stands in the film's record (27 Dec 2026)
    elif p.get("move"): more["move"] = p["move"]
    if p.get("shot_jumps"): more["shot_jumps"] = p["shot_jumps"]      # whatifs/shotjump.py: each jump at a cut and what was done
    paper = script.get("paper") if isinstance(script.get("paper"), dict) else {}
    for k in ("promise", "world", "form", "new_world", "hit", "goes_on", "power", "lame", "tells", "yardstick", "viewer", "inside", "sound_worlds", "dead_seconds", "no_dead_second", "unjudged"):
        val = pl.get(k) or paper.get(k) or script.get(k) or p.get(k)
        if val not in (None, "", False, [], {}): more[k] = val
    for k in ("first_deed_s", "act_every_shot", "act_layer", "viewer_done", "sound_worlds", "hit_teaches", "cover_painted", "captions", "thumbnails", "desc_chapters"):
        val = p.get(k, script.get(k))
        if val is not None: more[k] = val
    if "lame" in script or "tells" in script or p.get("viewer_done") or script.get("viewer_done"): more["viewer_done"] = True
    if staged(script):
        from whatifs import comicstage as CG
        rows = (CG.LAST.get("rows") or {}).values()
        if any(isinstance(n, dict) and any(n.get(x) for x in ("life", "act", "act_layer", "alive")) for n in rows): more["act_layer"] = True
    from whatifs import worse as WS
    if got := WS.mark(p, script, made.get("sounds")): more["worse"] = got      # K37: each worse way in one plain line
    return {**more, **({"beside_hit": script["beside_hit"]} if script.get("beside_hit") else {}), **({"left_out": list(p["left_out"])} if p.get("left_out") else {}), "id": p["id"], "seconds": PF.whole(script, v)["seconds"], **({"tail": round(PF.whole(script, v)["seconds"] - v["seconds"], 3)} if PF.tail_to(script) else {}), **{k: pl.get(k) for k in ("engine", "palette", "opening", "ending")}, "title": p["title"], "wish": pl.get("wish"),
            "lines": [{k: l.get(k, "") for k in ("say", "who", "place", "seen", "shown")} for l in script["lines"]], "clock": v["clock"], "rows": script["rows"],
            "chapters": chapters(script, v["clock"]), "sounds": made["sounds"], "missed": made["missed"], "heard": made.get("heard", ""), **({"lame": script["lame"]} if script.get("lame") else {}), **({"tells": script["tells"]} if script.get("tells") else {}),
            **({"misfits": script["misfits"]} if script.get("misfits") else {}),
            **({"quiet": quiet_} if (quiet_ := quiet_windows(script, v["clock"])) else {}), **({"early_look": early} if (early := (script.get("painted") or {}).get("early")) else {}),
            "desc_hook": (script.get("paper") or {}).get("desc_hook") or [], **({"asked_by": pl["asked_by"]} if "asked_by" in pl else {}), **_own_words(script, v["clock"])}


def paper_of(fid):
    """The finished film's paper with its marks and the clock of its voices, or None: {everything of script.json (paper, lines, rows, chapters, plan), clock, seconds}. Out of its small record (tab Stories, kind setmade, id
    "<film>|rec", the archive in Drive): neither the film nor its voice is fetched. What its readers said of the plots lies beside it in "<film>|write" (choose_spine.json)."""
    import tempfile
    if "rec" not in SF._rows({"id": fid}): return None
    with tempfile.TemporaryDirectory() as wd:
        SF._back({"id": fid}, wd, "rec"); d = {}
        for n in ("script.json", "comic.json"):
            if os.path.exists(os.path.join(wd, n)):
                with open(os.path.join(wd, n), encoding="utf-8") as f: d[n] = json.load(f)
    return dict(d.get("script.json") or {}, **{k: d["comic.json"][k] for k in ("clock", "seconds", "click_s", "sounds") if k in d["comic.json"]})


def dare_of(fid):
    """The film's dare, {"claim", "ask"}, from its record on tab Stories, else from its kept paper; None = no dare."""
    from whatifs import comicidea as CI
    raw = None
    try:
        for r, d in CI.newest(CI.REC):
            if str(r.get("id")) == str(fid):
                raw = d.get("dare"); break
    except Exception: pass
    if not isinstance(raw, dict):
        try: raw = ((paper_of(fid) or {}).get("paper") or {}).get("dare")
        except Exception: raw = None
    if not isinstance(raw, dict): return None
    claim, ask = " ".join(str(raw.get("claim") or "").split()), " ".join(str(raw.get("ask") or "").split())
    return {"claim": claim, "ask": ask} if claim and ask else None


def coming(but="", now=None):
    """The films that come after the public ones, the nearest first, [(id, title, paper; None = made already)]: a made one that waits to go out, the one in the making, those written ahead."""
    from whatifs import publicdoor as DOOR, shorts2 as SH, shown as SHOWN
    public = {str(r.get("id")): str(r.get("ts") or "") for r, _t in SHOWN.long_films(now)}; since = max(public.values(), default="")      # an older one that never went out is not next
    waits = (DOOR.NO_VERDICT, SENDING, SH.HAND_WAITS, "POSTED")
    made = sorted((r for r in store().rows("Specials") if r.get("kind") == KIND and r.get("format") == FORMAT and str(r.get("id")) not in public and str(r.get("ts") or "") > since
                   and (r.get("status") in waits or str(r.get("status") or "").startswith("PRIVATE"))
                   and not (r.get("status") == DOOR.NO_VERDICT and DOOR.verdict(r["id"])[0] == "fail")), key=lambda r: str(r.get("ts") or ""))
    out = [(str(r["id"]), str(r.get("title") or ""), None) for r in made]
    out += [(str(p["id"]), str(p.get("title") or ""), p) for p in open_films() + _line() + _ready()]
    return [x for x in out if x[0] != str(but) and x[0] not in public]


def coming_ask(but="", now=None):
    """{"claim", "ask", "film"} of the nearest coming film whose story is closed: its dare, else its "A or B?" question (a question of another shape may tell the end); {} = none known."""
    import tempfile
    from whatifs import comicidea as CI, filmlaws as FL
    now = now or now_utc(); at = hours()
    got = [x for x in coming(but, now) if (t := parse_iso(at.get(x[0]))) and t > now]      # only a film whose public hour is set is promised: one held or not made yet is not
    if not got: return {}
    fid, _title, p = got[0]
    if p is None:
        dare = dare_of(fid); q = next((d.get("ask") for r, d in CI.newest(CI.REC) if str(r.get("id")) == fid), "")
    else:
        if p.get("step") in ("writing", "ordered", "script") or "script" not in SF._rows(p): return {}
        with tempfile.TemporaryDirectory() as wd:
            SF._back(p, wd, "script")
            with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: script = json.load(f)
        quiet(script)      # the job's log is public and the film is not out
        L = script.get("lines") or []; i = FL.asking(L); q = L[i].get("say") if i is not None else ""
        dare = (script.get("paper") or {}).get("dare") or next((l.get("dare") for l in L if isinstance(l, dict) and l.get("dare")), None)
    dare = dare if isinstance(dare, dict) else {}
    claim, ask = " ".join(str(dare.get("claim") or "").split()), " ".join(str(dare.get("ask") or "").split())
    if claim and ask: return {"claim": claim, "ask": ask, "film": fid}
    q = " ".join(str(q or "").split())
    return {"claim": "", "ask": q, "film": fid} if q.endswith("?") and " or " in q.lower() else {}


# ------------------------------------------------------------------ the send
SENDING = "SENDING"              # the row says so before an upload is asked; while it says so our list of uploads on YouTube is asked before anything is sent again
SENDS = "comicsend"              # the kind of row on tab Stories that counts the sends of one film: {"n": sends after the first, "after": not before}
RESENDS, RESEND_H = 3, 24        # a broken upload that is not on YouTube is sent again so many times, so many hours apart
FOUND_DAYS, FOUND_S = 3, 2.0     # ours on the list: the same title, begun in the last days, the length within so many seconds

def _tried(fid): return next((_js(r) for r in ST.rows(SENDS) if r.get("id") == f"{fid}|send"), {})
def hours(): return {str(r.get("id")).removesuffix("|send"): at for r in ST.rows(SENDS) if (at := _js(r).get("at"))}      # {film: the hour it opens or opened}, as its sending wrote it down
def _handfile(fid): return _tried(fid).get("handfile") or {}

def _try(fid, d, now):
    h = d.get("hand") or _tried(fid).get("hand")      # JOB K16: what is known of a film a person puts up stays on its record
    hf = d.get("handfile") or _handfile(fid)      # a handed-in film's words, hour, cover and captions stay on its record too
    keep = {**({"hand": h} if h else {}), **({"handfile": hf} if hf else {})}
    SPL._row(SENDS, f"{fid}|send", now, json=SPL._js(dict(d, **keep)))

def phone_card(fid):
    """The newest card that asks him to put this long film up (release.by_phone, or the road of LONG_BY_HAND), None = none was ever sent."""
    return next((c for c in reversed(store().rows("Owner_Actions")) if c.get("dedupe_key") == f"special|{fid}" and c.get("kind") == "post_film"), None)

def phone_answered(fid):
    """K53: did he tap Done on the card that went out beside a film's own road? Then it is his. A film of the road of LONG_BY_HAND has its own rule (_take_back)."""
    from whatifs import notify as NT
    c = phone_card(fid); return bool(c and not _hand(fid) and NT._his(c))

def _asked_him(row, was):
    """K53: a card asks him to put this film up while it stays on its road, so before an upload the channel is asked: never twice. None = the upload goes on, else what `send` returns."""
    from whatifs import notify as NT, publish as PUB, shorts2 as SH
    fid = row["id"]
    if _hand(fid) or not phone_card(fid): return None
    status = SH.HAND_WAITS
    if not phone_answered(fid):
        try:
            vid = PUB.on_channel(str(row.get("title") or ""))
            if not vid: return None
            public = PUB.yt_status(vid) == "public"
        except Exception as x: log(f"comic film {fid}: the channel was not asked, nothing is sent: {scrub(x)[:160]}", "WARN", fid); return {"status": was}
        if public:
            store().update("Specials", "id", fid, {"yt_id": vid, "status": "POSTED"}); NT.close_key(f"special|{fid}", "the film is on the channel")
            from whatifs import postpage as PP; PP.found(fid, vid)
            return {"yt_id": vid, "status": "POSTED"}
    store().update("Specials", "id", fid, {"status": status}); return {"status": status}      # he says it is done, or it is up and not yet public: release.by_phone finds it

def unsent(now=None, but=()):
    """The made comic film that passed its check and is not on YouTube yet, or None. One whose upload broke waits its day. but = those this job tried already."""
    from whatifs import publicdoor as DOOR
    now = now or now_utc(); trials = {str(d.get("id")) for _r, d in papers() if d.get("trial")}
    def ready(r):
        if str(r["id"]) in trials: return False      # a trial of the desk's is kept and never sent
        if r.get("status") == SENDING: t = parse_iso(_tried(r["id"]).get("after")); return not t or now >= t
        if (t := parse_iso(_tried(r["id"]).get("noslot"))) and now < t: return False      # JOB K30 G3: no free hour for it: asked again then, the next film is made meanwhile
        from whatifs import lastday as LD      # a strike holds it: the next film is made meanwhile
        return r.get("status") == DOOR.NO_VERDICT and not phone_answered(r["id"]) and not LD.strike_until(now) and DOOR.verdict(r["id"])[0] == "pass" and not (S("COMIC_ON", bool) and DOOR.month_full(KIND, r["id"], now))      # a full month: it waits for the next one, it is not held for good
    return next((r for r in store().rows("Specials") if r.get("kind") == KIND and r.get("format") == FORMAT and not str(r.get("yt_id") or "").strip() and str(r.get("file") or "").startswith("drive:") and str(r.get("id")) not in but and ready(r) and not held_for_turn(r["id"])), None)

def _on_youtube(row, now):
    """The id of this film on our own channel's list of uploads ("" = it is not there). Raises when the list or a length cannot be read: never "not there" on a guess."""
    from whatifs import publish as PUB
    attempt = _tried(row["id"])
    since = now - dt.timedelta(days=FOUND_DAYS); first = parse_iso(attempt.get("first")) or parse_iso(row.get("ts"))
    if first: since = min(since, first - dt.timedelta(days=1))      # however long nothing could ask: from the day before its first send
    for vid, _at in PUB.unheld_all(attempt.get("title") or row["title"], since):
        sec = PUB.yt_duration_s(vid)
        if not sec: raise RuntimeError(f"the length of {vid} could not be read yet")
        if abs(sec - float(attempt.get("sec") or row.get("sec") or 0)) <= FOUND_S: return vid
    return ""

def _held_up(row, why, line=""):
    from whatifs import notify as NT
    store().update("Specials", "id", row["id"], {"status": f"HELD ({why})"})
    t = _tried(row["id"]); again = "the pipeline tries it again by itself, a day later at the soonest" if t.get("yt_no") and f"HELD ({why}".startswith(HELD_BY_YOUTUBE) else "it is not sent again by itself, so that it can never be there twice"
    try: NT.send("slot_skipped", line or f"The comic film '{row['title']}' is made but did not reach YouTube. It is kept in your Drive, and {again}.", episode=row["id"], dedupe_key=f"comic_up|{row['id']}")
    except Exception as x: log(f"the line about the comic film's upload was not sent: {scrub(x)[:120]}", "WARN")
    return {"status": f"HELD ({why})"}

def evenly(day, held, n, of=7):
    """Would a film on this day keep `of` days even with n films in them: in any m n-ths of those days at most m films (five a week: three days, one free, two days, one free; three a week: every second day)."""
    days = set(held) | {day}
    return all(sum(1 for d in days if 0 <= (d - day).days + back < span) <= m for m in range(1, n + 1) for span in [m * of // n] for back in range(span))

def month_even(day, held, today):
    """Would a film on this day keep its month even: the films the cells COMIC_FILMS_MONTH / MIX_LONG still give it, over the days it still has (all of them for a month to come), one a day at most."""
    from whatifs import governor as G
    first = today if (day.year, day.month) == (today.year, today.month) else day.replace(day=1)
    span = calendar.monthrange(day.year, day.month)[1] - first.day + 1
    own = {d for d in held if (d.year, d.month) == (day.year, day.month)}      # the month before crowds none of this one (the week's pace still looks across)
    left = G.comic_month(day) - sum(1 for d in own if d < first)
    return left <= 0 or evenly(day, {d for d in own if d >= first}, min(left, span), span)      # a month that has its count asks the week's pace alone (publicdoor.month_full holds the film)


_COUNTING = []
def _apart(now, held):
    """While the films the month still carries fit into every second day of what is left of it, none stands on the day beside another: else they would all be out by the 26th and the month would end with five empty evenings (played, 1 Jan 2027). -> may(day)."""
    from whatifs import governor as G, manage as MG
    if _COUNTING: return lambda day: True      # the count asks a film's price, the price whether its pictures may wait, and that asks for this very evening: there any day will do
    _COUNTING.append(1)
    try: left = 1 + G.films_now(now) if G.long_first() else 0
    except Exception as x: log(f"the films still to come were not counted for the evenings: {scrub(x)[:120]}", "WARN"); left = 0
    finally: _COUNTING.clear()
    today = now.astimezone(MG.ET).date(); end = (today.replace(day=1) + dt.timedelta(days=32)).replace(day=1); last = max((d for d in held if d < end), default=today)
    wide = left and 2 * left <= (end - max(last, today)).days      # counted from the last evening that is taken
    return lambda day: not wide or day >= end or not {day - dt.timedelta(days=1), day + dt.timedelta(days=1)} & set(held)

def _fixed_days(n):
    """COMIC_DAYS ("2027-02-01 Tue,Thu,Sat,Sun"): from that day on the long films go public on these days of the week alone, as long as the pace asks no more films a week than it names. -> may(day)."""
    from whatifs import manage as MG
    since, _bar, names = str(S("COMIC_DAYS") or "").strip().partition(" "); days = {MG.DAYS[x.strip()[:3].capitalize()] for x in names.split(",") if x.strip()[:3].capitalize() in MG.DAYS}
    try: since = dt.date.fromisoformat(since)
    except ValueError: days = set()
    return lambda day: not days or n > len(days) or day < since or day.weekday() in days

HD_LEAD_H = 3.0                  # 30 Dec 2026: YouTube needs so long after an upload for the sharp version: no film is given an hour before it
def publish_slot(now, but=""):
    """When the film goes public: the next hour of the plan (manage.next_slots) on any day, US Eastern, that lies as far from our other long films as the week's pace asks (evenly above; the practice month put five up in a row and then none for days: 27 Dec 2026). None = no such day: at once.
    The cell PUBLISH_DAYS is the old road's, one a week: by it three films a week would have waited for Saturdays (26 Dec 2026). `but` = the film asked for: its own record holds no day."""
    from whatifs import manage as MG
    took = [parse_iso(_tried(str(r.get("id"))).get("at")) or parse_iso(r.get("ts")) for r in store().rows("Specials") if r.get("kind") == KIND and str(r.get("yt_id") or "").strip() and str(r.get("id")) != but and r.get("status") != PAUSE_HELD]
    took += [parse_iso(_tried(str(r.get("id"))).get("at")) for r in waiting_by_hand() if str(r.get("id")) != but]      # JOB K16: the hour a waiting film's card names is taken
    took += [parse_iso(_tried(str(r.get("id"))).get("at")) for r in store().rows("Specials") if r.get("kind") == KIND and r.get("status") == SENDING and str(r.get("id")) != but]      # its answer may be lost and the film up: its hour is taken
    held = {t.astimezone(MG.ET).date() for t in took if t}; n = min(7, max(1, week_most(now))); fixed = _fixed_days(n); apart = _apart(now, held)
    try:
        from whatifs import longcold as LC
        shift = dt.timedelta(hours=LC.hour_shift())      # JOB K15 door 0, third change: another hour of the day
    except Exception: shift = dt.timedelta(0)
    from whatifs import reachhelps as REACH      # but = whose hour it is: its minute is moved off the quarter mark, later only, so the lead after the upload still holds
    even = lambda d: d not in held and fixed(d) and apart(d) and evenly(d, held, n); today = now.astimezone(MG.ET).date()
    from whatifs import release as REL
    try: gap, shorts = dt.timedelta(hours=S("LONG_SHORT_GAP_H", float)), [t for _i, t in REL.outs(but, long=False)]      # K79: a Short that is public already keeps its hours from this film too (release._near asks only the other way round)
    except Exception as x: log(f"the Shorts' hours were not read for a film's hour: {scrub(x)[:120]}", "WARN"); gap, shorts = dt.timedelta(0), []
    hours = [t for t in (x + shift for x in MG.next_slots(62, after=now, days=range(7))) if t >= now + dt.timedelta(hours=HD_LEAD_H) and even(t.astimezone(MG.ET).date()) and all(abs(t - s) >= gap for s in shorts)]
    at = next((t for t in hours if month_even(t.astimezone(MG.ET).date(), held, today)), hours[0] if hours else None)      # the month even where a day for it is left; the week's pace always
    return None if at is None else REACH.odd_hour(iso(at), but, now)

OWED, OWED_AFTER_H = "comicowed", (2.0, 6.0, 24.0, 24.0, 48.0, 48.0)      # what YouTube refused of a film that is up, on tab Stories; asked again so many hours after each no, then one card

def _srt(fid, wd):
    """The film's caption file on this disk, from the clock of its voice; a handed-in film's is the one handed in, "" when none was. The one source for YouTube and our Facebook page."""
    from whatifs import publish as PUB
    if hf := _handfile(fid):
        if not hf.get("srt"): return ""
        srt_path = os.path.join(wd, "handed.srt"); PUB.drive_download(str(hf["srt"]).removeprefix("drive:"), srt_path); return srt_path
    from whatifs import render as RN
    SF._back({"id": fid}, wd, "rec")
    with open(os.path.join(wd, "comic.json"), encoding="utf-8") as f: rec = json.load(f)
    from whatifs import calls as CALL
    return RN.srt({"units": CALL.captions(line_units(rec["lines"], rec["clock"]), rec, [(0.0, 1e9, 0.0)])}, os.path.join(wd, "words.srt"))

def _captions(fid, vid, wd):
    """Its own captions (_srt), as a set's long film gets them. True, or what YouTube answered."""
    from whatifs import publish as PUB
    path = _srt(fid, wd)
    return PUB.yt_captions(vid, path) if path else True

def owed_tick(now=None):
    """30 Dec 2026 (from every tick): the thumbnail and the captions YouTube refused at the upload are asked again, OWED_AFTER_H hours apart; one card when that is used up. -> [(film, what is done)]."""
    from whatifs import clickrules as CK, notify as NT, publish as PUB
    now = now or now_utc(); done = []
    for r in ST.rows(OWED):
        fid, d = str(r.get("id")), _js(r); t = parse_iso(d.get("next"))
        if not d.get("what") or not t or now < t: continue
        row = next((x for x in store().rows("Specials") if str(x.get("id")) == fid), None) or {}; vid = str(row.get("yt_id") or "").strip()
        if not vid or PUB.by_person(vid): SPL._row(OWED, fid, now, json=SPL._js({"what": []})); continue
        wd = os.path.join(WORK, f"{fid}_owed"); os.makedirs(wd, exist_ok=True); left = []
        for what in d["what"]:
            try:
                if what == "captions": ok = _captions(fid, vid, wd)
                else: ok = bool(CK.row(fid).get("changes")) or not str(row.get("cover") or "").startswith("drive:") or PUB.yt_thumbnail(vid, PUB.drive_download(row["cover"][6:], os.path.join(wd, "thumb_up.jpg")))      # another cover was put on since: nothing is owed
            except Exception as x: ok = False; log(f"comic film {fid}: its {what} was asked again and broke: {scrub(x)[:140]}", "WARN", fid)
            if ok is True: done.append((fid, what))
            else: left.append(what)
        n = int(d.get("n") or 0) + 1; end = left and n >= len(OWED_AFTER_H); note = str(d.get("note") or "")
        SPL._row(OWED, fid, now, json=SPL._js({"what": [] if end else left, "n": n, "note": note, **({"next": iso(now + dt.timedelta(hours=OWED_AFTER_H[n]))} if left and not end else {})}))
        if note and not left:
            store().update("Specials", "id", fid, {"checks": " | ".join(x for x in str(row.get("checks") or "").split(" | ") if x != note)})
            from whatifs import worse as WS; WS.drop_from_film(fid, "upload")
        if end:
            what = " and ".join(left)
            NT.send("slot_skipped", f"The comic film '{row.get('title') or fid}' is on YouTube, but its {what} did not upload in {n + 1} tries. Upload {what} in YouTube Studio if needed: https://studio.youtube.com/video/{vid}/edit", episode=fid, dedupe_key=f"comic_meta|{fid}")
        shutil.rmtree(wd, ignore_errors=True)
    return done

def _went(row, got, wd, public, cover_path="", ours=True):
    """The film is on YouTube: its row says so, and its cover is set. ours=False: a person put it up, and nothing is written to it."""
    from whatifs import firsttry as FT, notify as NT
    from whatifs import publish as PUB
    got.pop("premise", None); store().update("Specials", "id", row["id"], got); miss = []
    NT.close_key(f"special|{row['id']}", "the film is on the channel"); NT.close_key(f"comic_late|{row['id']}", "the film is on the channel")      # a card that went out beside its road asks no more
    if ours and str(row.get("cover") or "").startswith("drive:"):
        try:
            ok_t = PUB.yt_thumbnail(got["yt_id"], cover_path or PUB.drive_download(row["cover"][6:], os.path.join(wd, "thumb_up.jpg")))
            if ok_t is not True: miss.append("thumbnail"); FT.refused("posting", "the channel refused the cover", row["id"], "fallback"); log(f"comic film {row['id']} is up; its cover was not taken ({ok_t!r})", "WARN", row["id"])
        except Exception as x: miss.append("thumbnail"); FT.refused("posting", "the channel refused the cover", row["id"], "fallback"); log(f"comic film {row['id']} is up; its cover is not: {scrub(x)[:160]}", "WARN", row["id"])
    from whatifs import clickrules as CK
    if ours and CK.on() and not _handfile(row["id"]):
        try: CK.posted(row["id"], got["yt_id"], parse_iso(_tried(row["id"]).get("at")), public=public)      # from its public hour, not its upload
        except Exception as x: log(f"comic film {row['id']}: its cover will not be judged by itself: {scrub(x)[:120]}", "WARN", row["id"])
    try:
        ok_c = _captions(row["id"], got["yt_id"], wd) if ours else True
        if ok_c is not True: miss.append("captions"); FT.refused("posting", "the channel refused the captions", row["id"], "fallback"); log(f"comic film {row['id']} is up; its captions were not taken ({ok_c!r})", "WARN", row["id"])
    except Exception as x: miss.append("captions"); FT.refused("posting", "the channel refused the captions", row["id"], "fallback"); log(f"comic film {row['id']} is up; its captions are not: {scrub(x)[:160]}", "WARN", row["id"])
    from whatifs import handback as HB
    if ours and HB.hands_off() and (got.get("status") == "POSTED" or HB.is_draft(row["id"], "long")):      # QUIET1: into the long films' one list while nobody sees it yet, never afterwards (before: hdgate.film_cards, once it was public)
        from whatifs import seo as SEO
        try: store().append("Feature_Ledger", [{"ts": iso(now_utc()), "episode_id": row["id"], "stage": SEO.LONG_STAGE, "feature": "playlist", "status": "added" if PUB.yt_playlist(got["yt_id"], *SEO.LONG_LIST) else "refused", "evidence": got["yt_id"], "promise": ""}])
        except Exception as x: log(f"comic film {row['id']}: it was not put into the long films' list: {scrub(x)[:120]}", "WARN", row["id"])
    if miss and not PUB.by_person(got["yt_id"]):      # a film he posted himself keeps his own thumbnail and captions: nothing is missing there
        what = " and ".join(miss)
        note = f"its {what} did not upload to YouTube"
        from whatifs import worse as WS; WS.add_to_film(row["id"], "upload", "subtitles" if what == "captions" else what.replace("captions", "subtitles"))
        cur = next((r for r in store().rows("Specials") if str(r.get("id")) == str(row["id"])), row)
        store().update("Specials", "id", row["id"], {"checks": f"{cur.get('checks') or ''} | {note}".strip(" |")})
        SPL._row(OWED, row["id"], json=SPL._js({"what": miss, "n": 0, "note": note, "next": iso(now_utc() + dt.timedelta(hours=OWED_AFTER_H[0]))}))      # owed: owed_tick asks again
    try: SF.clean(row["id"])
    except Exception as x: log(f"comic film {row['id']}: its steps stay on the Drive: {scrub(x)[:120]}", "WARN", row["id"])
    try:
        from whatifs import newpainter as NP
        NP.record_film_paper(row)
    except Exception as x: log(f"comic film {row['id']}: new painter probation not updated: {scrub(x)[:80]}", "WARN", row["id"])
    return got

def _words(row, rec):
    """(description, tags) of a film, as its upload gets them. "The next film" is the earliest one after this film that is public now; on its first day, when there is none, the one of our long films that is public already and suits it best (seo.best_next), until link_next
    leads on to a later one. Never a private, scheduled or held one, nor one joined of others; none = no line."""
    from whatifs import seo as SEO, shown as SHOWN
    later = sorted((r for r, _t in SHOWN.long_films() if r.get("format") == FORMAT and str(r.get("ts") or "") > str(row.get("ts") or "")), key=lambda r: str(r.get("ts") or ""))
    words = under_words(rec); nxt = later[0]["yt_id"] if later else ""
    if not nxt and not rec.get("desc"):
        me = {"yt": str(row.get("yt_id") or ""), "title": row.get("title") or rec.get("title"), "premise": row.get("premise") or rec.get("wish")}
        nxt = (SEO.best_next(me, [f for f in SEO.public_films() if f["kind"] == "long" and f["id"] not in (str(row.get("id")), str(rec.get("goes_on") or ""))]) or {}).get("yt") or ""
    if not rec.get("desc"):      # the one name of the film is chosen here, where its words for the upload (ours or a person's) are made
        from whatifs import names as NM
        if name := NM.take(str(row.get("id") or "")): rec = dict(rec, next_name=name)
    from whatifs import ladder as LAD
    return LAD.with_wish_ask(row.get("id"), rec.get("desc") or describe(rec, nxt, words)), rec.get("tags") or words["tags"]      # K46c

def upload_words(row, wd):
    """(description, tags, record) of a made film exactly as its upload gets them - a handed-in film's are the json's, word for word. send() and the card for an upload by hand (release.by_phone) both ask here."""
    SF._back({"id": row["id"]}, wd, "rec")
    if hf := _handfile(row["id"]):
        from whatifs import ladder as LAD
        return LAD.with_wish_ask(row["id"], str(hf.get("desc") or "")), list(hf.get("tags") or []), {}      # K46c: under every long film, his handed one too
    with open(os.path.join(wd, "comic.json"), encoding="utf-8") as f: rec = json.load(f)
    return (*_words(row, rec), rec)

def _found(row, private, now, wd):
    """The film taken over from our list of uploads (the answer of its upload was lost): what it got, None = not there. Raises when the list cannot be read."""
    from whatifs import publicdoor as DOOR, release as REL
    vid = _on_youtube(row, now)
    if not vid: return None
    log(f"comic film {row['id']}: it is on YouTube already ({vid}): it is not sent again", "INFO", row["id"])
    if not private:
        try:
            digest = _tried(row["id"]).get("sha")
            if digest: DOOR.record_sent(row["id"], digest, vid)
            else: DOOR.record_adopted(row["id"], vid)
        except Exception as x: log(f"comic film {row['id']}: the door's sent row was not written: {scrub(x)[:120]}", "WARN", row["id"])
    return _went(row, {"yt_id": vid, "status": "PRIVATE (the desk looks at it and opens it)" if private else "POSTED"}, wd, not private)

def _cover_anew(row, rec, path, wd):
    """A new cover out of the finished film itself, by the film's own cover maker: code only, nothing bought. Returns its file; it is kept on the Drive and on the row where the Drive takes it."""
    from PIL import Image
    from whatifs import publish as PUB
    fid = row["id"]
    with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: script = json.load(f)
    with open(os.path.join(wd, "voice.json"), "w", encoding="utf-8", newline="\n") as f: json.dump({"clock": rec["clock"]}, f)
    shutil.copy(path, os.path.join(wd, "film.mp4"))
    new = stage_covers({"id": fid, "title": row["title"]}, script, wd)[0]
    with Image.open(new) as im: im.load()
    try: store().update("Specials", "id", fid, {"cover": "drive:" + str(PUB.drive_upload(new, f"{fid}-cover-new.jpg")[0])})
    except Exception as x: log(f"comic film {fid}: its new cover is used, the Drive did not keep it: {scrub(x)[:120]}", "WARN", fid)
    return new

def _drawn_by(r):
    """Who drew the film of this record row, as the guard of the first one reads it: "kit3d" (our own 3D kit), "painted", or ""."""
    x = str(r.get("json") or ""); return "kit3d" if '"drawer":"kit3d"' in x.replace('": "', '":"') else "painted" if '"painted"' in x else ""

def _first_painted(fid):
    """Is this a painted film while no painted film that PASSED is public yet (cell PAINT_FIRST_PRIVATE)? Then it goes up private: a person looks at it before anybody else does.
    2 Jan 2027: a film of our own 3D kit asks the same of the 3D films alone: a painted one that is public says nothing about them.
    Job 91 (2): only a painted film on the ordinary road (POSTED, the film judge's pass) uses that guard up - one private because it hardly moves, or kept by hand, does not.
    (Job 89's reading, the earliest made is the first one, gives way to this: a second one made while the first waits waits too, PAINT_FIRST_WAIT_H at most.)"""
    from whatifs import handback as HB
    if not S("PAINT_FIRST_PRIVATE", bool) or not HB.program("long"): return False      # 2 Jan 2027: where a person puts every film up, a person sees the first one too: it gets its card like any other
    by = {}
    for r in ST.rows(REC): by[str(r.get("id"))] = by.get(str(r.get("id"))) or _drawn_by(r)
    mine = by.get(str(fid))
    if not mine: return False
    painted = {k for k, x in by.items() if x == mine}
    from whatifs import publicdoor as DOOR
    return not any(str(r.get("id")) in painted and str(r.get("yt_id") or "").strip() and str(r.get("status") or "").upper() == "POSTED" and DOOR.verdict(r.get("id"))[0] == "pass"
                   for r in store().rows("Specials"))

FIRST_ROAD = "R5"      # job 91 (2): the door a first painted film asks again, the long video's road
FIRST_DATED = "PRIVATE (dated: it opens at its hour)"      # job 104 (5): the first painted film while it is only dated, still private: seen_public makes it POSTED once YouTube shows it public

def first_wait(now=None):
    """Job 91 (2): THE FIRST FILM NEVER WAITS FOR EVER (cell PAINT_FIRST_WAIT_H, 0 = as before: it waits for a person). A long film that is private ONLY because it was the first painted one
    (its send record says first_only), whose paper holds no other reason, that nobody opened or dated on YouTube, asks the door again PAINT_FIRST_WAIT_H hours after its upload and,
    on a pass, takes the next free day by the ordinary road (publish_slot). Every other reason for private stays and never opens by itself. -> how many were dated."""
    from whatifs import publish as PUB, publicdoor as DOOR
    from whatifs import handback as HB
    h = S("PAINT_FIRST_WAIT_H", float) or 0.0
    if h <= 0 or not HB.program("long"): return 0      # 2 Jan 2027: only the earned step opens it by itself; where the step fell back, a person does
    now = now or now_utc(); n = 0
    for r in store().rows("Specials"):
        fid, vid = str(r.get("id") or ""), str(r.get("yt_id") or "").strip(); rec = _tried(fid)
        if r.get("kind") != KIND or not vid or not str(r.get("status") or "").startswith("PRIVATE") or not rec.get("first_only") or _handfile(fid): continue
        p = next((d for _r, d in papers() if d.get("id") == fid), None) or {}
        if any(p.get(k) for k in ("desk", "still", "hand", "no_flow")): continue      # another reason: it stays
        up = parse_iso(rec.get("first")) or parse_iso(r.get("ts"))
        if not up or now - up < dt.timedelta(hours=h): continue
        try:
            stt = PUB.yt_status_full(vid) or {}
            if stt.get("privacyStatus") != "private" or parse_iso(stt.get("publishAt")): continue      # a person opened or dated it: it is theirs
            if rec.get("sha") and not DOOR.sent_digest(fid, vid): DOOR.record_sent(fid, str(rec["sha"]), vid)      # 1 Jan 2027: a private upload wrote no sent row, so the door said "the pass is for another cut" for ever and no first film ever opened by itself (seen in the lives of tools/alone60.py)
            ok, why = DOOR.may_go_public(fid, FIRST_ROAD, None, KIND, now=now, vid=vid)
            if not ok: log(f"long film {fid} waited {h:g} hours as the first painted film and stays private: {why}", "INFO", fid); continue
            at = _next_free("", now + dt.timedelta(minutes=45), fid)
            if not at: log(f"long film {fid}: no free day for the first painted film yet", "INFO", fid); continue
            ok = PUB.yt_schedule(vid, at)
        except Exception as x: ok = False; log(f"long film {fid}: the first painted film was not dated: {scrub(x)[:120]}", "WARN", fid)
        if not ok: continue
        if p.get("private"): p["private"] = False; _keep(p)
        _try(fid, dict(rec, private=False, first_only=False, first_dated=True, at=at), now)
        store().update("Specials", "id", fid, {"status": FIRST_DATED}); n += 1      # job 104 (5): not POSTED before it is public, or the next film skips the private look
        log(f"long film {fid}: nobody opened the first painted film in {h:g} hours, it passed every check, and it goes public at {at}", "INFO", fid)
    return n

def seen_public(now=None):
    """Job 91 (6): A FILM THAT IS PUBLIC COUNTS AS PUBLIC. A film the pipeline sent private (its row on tab Specials says PRIVATE) that YouTube shows public -
    a person opened it - becomes POSTED, once, with YouTube's own public hour on its send record and its upload row: from then on it gets what every POSTED
    film gets (its Shorts, the first comment, day two, learning). One videos.list read for each fifty of them; no answer changes nothing. -> the ids."""
    from whatifs import publish as PUB
    now = now or now_utc(); st = store()
    rows = [r for r in st.rows("Specials") if str(r.get("yt_id") or "").strip() and str(r.get("status") or "").upper().startswith("PRIVATE")]
    if not rows: return []
    ids = [str(r["yt_id"]).strip() for r in rows]; seen = {}
    for a in range(0, len(ids), 50): seen.update(PUB.yt_look(ids[a:a + 50]) or {})      # job 115 (4): videos.list takes fifty
    if not seen: return []
    out = []
    for r in rows:
        fid, vid = str(r.get("id") or ""), str(r.get("yt_id")).strip(); got = seen.get(vid) or {}
        if got.get("privacy") != "public": continue
        at = parse_iso(got.get("published")) or now; when = iso(min(at, now))
        rec = _tried(fid)
        if rec or r.get("kind") == KIND: _try(fid, dict(rec, private=False, first_only=False, first_dated=False, at=when), now)
        p = next((d for _r, d in papers() if d.get("id") == fid), None)
        if p and p.get("private"): p["private"] = False; _keep(p)
        for u in st.rows(PUB.LEDGER):
            if str(u.get("yt_id") or "") == vid and not str(u.get("public_at") or "").strip(): st.update_where(PUB.LEDGER, {"yt_id": vid}, {"public_at": when}); break
        st.update("Specials", "id", fid, {"status": "POSTED"}); out.append(fid)
        log(f"{fid}: it was private and YouTube shows it public since {when}: it counts as posted from now on", "INFO", fid)
    return out

def _kept_private(fid, private):
    """JOB K30 D: the film's own paper carries it (p["private"]): one once begun or sent as private, of the desk or standing still stays private, whichever job sends it and however often a send is put back."""
    p = next((d for _r, d in papers() if d.get("id") == fid), None)
    if p is None or not (private or stays_private(p)): return private
    if not p.get("private"): p["private"] = True; _keep(p)
    return True

def meant_private(fid):
    """JOB K30 D: was this film meant to be private (its paper, its last send, the first painted one)? Then no card may ask him to publish it."""
    p = next((d for _r, d in papers() if d.get("id") == fid), None) or {}
    return not _tried(fid).get("opened") and bool(_tried(fid).get("private") or stays_private(p) or _first_painted(fid))      # opened = a person made it public in Studio (_opened)

def stays_private(p):
    """Never public by itself, however many jobs it takes and whatever the cells say later: one once begun or sent as private, the desk's paper, one begun by hand, one that does not really move or cannot flow."""
    return any(p.get(k) for k in ("private", "desk", "still")) or bool(p.get("hand") or p.get("no_flow"))

def _home():
    """Is a home channel marked (cell YT_CHANNEL_MARK)? Before it is, no long film goes anywhere."""
    return bool(str(S("YT_CHANNEL_MARK") or "").strip())

def held_on_purpose(row):
    """A long film held back on purpose: no channel is marked yet, or it stays private. No card, mail or status may ask him to publish it."""
    fid = str(row.get("id") or "")
    return not _home() or str(row.get("status") or "").startswith("PRIVATE") or meant_private(fid)

def _home_held(fid, now):
    """Kept on its send record while no home is marked: until its own job has tried it, it is no film that YouTube did not take."""
    t = _tried(fid)
    if not t.get("home_held"): _try(fid, dict(t, home_held=True), now)

def not_for_his_phone(row, now):
    """May release.by_phone leave this long film alone: held on purpose, or held for the channel's mark and not yet tried by its own job."""
    fid = str(row.get("id") or "")
    if not _home(): _home_held(fid, now); return True
    return bool(_tried(fid).get("home_held")) or held_on_purpose(row)

def newest_held(now):
    """Is the newest long film of the last fortnight one held back on purpose? Then no line says that no long film has gone public."""
    rows = [r for r in store().rows("Specials") if r.get("kind") == KIND and (t := parse_iso(r.get("ts"))) and now - t <= dt.timedelta(days=14)]
    return bool(rows) and held_on_purpose(max(rows, key=lambda r: str(r.get("ts") or "")))

def held_for_home():
    """Does a passed long film wait for the channel's mark? Its silence is meant: no alarm is made of it."""
    return not _home() and unsent() is not None

def _no_flow(p, script):
    """A painted film that cannot flow while PAINT_FLOW_ON stands is finished the older way, but stays private, and he is told once."""
    from whatifs import flowplan as FP, notify as NT, paintfilm as PF
    if p.get("no_flow") or not (S("PAINT_FLOW_ON", bool) and PF.is_painted(script)) or FP.of(script): return
    p["no_flow"] = True; _keep(p)
    NT.send("uploads_private", f"The film '{p.get('title') or p['id']}' cannot be made of moving scenes. It is finished the older way, goes up private and stays private.", episode=p["id"], dedupe_key=f"uploads_private|noflow|{p['id']}")

def _free_title(row):
    """1 Jan 2027: the day a film is given its hour its title is looked up once more (demand.day_title: one search, never a hold). When others have practically the same one by now, and it was watched, the first of its other titles goes up that
    keeps the rules, does not say its cover's words again and is nobody's. No answer, or nothing that fits = its title stays."""
    from whatifs import besidehit as BH, clickrules as CK, demand as DM, longlearn as LL
    fid, title = row["id"], row["title"]
    if not BH.shelf_on() or title.rstrip().endswith(LL.PART2_END): return title      # a second part carries the title of its first: another one breaks the pair
    try:
        kept = CK.row(fid); more = list(kept.get("more_titles") or []); ours = [r.get("title") for r in store().rows("Specials")]; day = now_utc().date().isoformat()
        if kept.get("searched") == day: return title
        CK.note(fid, searched=day)
        new = DM.day_title(fid, title, more, lambda t: not CK.title_faults(t, words=str(kept.get("cover_said") or ""), taken=ours, recent=()))
        if new != title: CK.note(fid, more_titles=[x for x in more if x != new], title_was=title)
        return new
    except Exception as x: log(f"comic film {fid}: its title was not searched again ({scrub(x)[:100]}): it stays", "WARN", fid); return title

def send(row, private, now=None):
    """The passed film goes to YouTube: public by the door every long film goes (COMIC_ON TRUE), else PRIVATE; its cover. The row says SENDING before the upload is asked. A broken upload is no end: our own list
    of uploads is asked first (the film may be up, its answer lost); only a readable list without it sends it again, RESENDS times, RESEND_H apart, and then it is held with one card. A list that cannot be
    read sends nothing: the next job asks again."""
    from PIL import Image
    from whatifs import drift as DR, publish as PUB, release as REL, spinoff as SPO
    now = now or now_utc(); fid = row["id"]; was = row["status"]; old = _tried(fid); old.pop("noslot", None); first = old.get("first") or (row.get("ts") if was == SENDING else "") or iso(now); n = 0; later_at = iso(now + dt.timedelta(hours=RESEND_H))
    fresh = next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None)
    if any(d.get("trial") and str(d.get("id")) == str(fid) for _r, d in papers()): log(f"comic film {fid}: a trial of the desk's: it is kept in the Drive and sent nowhere", "INFO", fid); return {"status": was}
    if fresh and str(fresh.get("yt_id") or "").strip(): return {"yt_id": fresh["yt_id"], "status": fresh.get("status") or was}      # already on YouTube (adopted or sent): never a second film
    if not _home():      # finished and kept, sent nowhere, no card: it goes once the channel is marked
        _home_held(fid, now); log(f"comic film {fid}: no channel is marked as ours yet: the film is kept and not sent", "INFO", fid); return {"status": was}
    old.pop("home_held", None)      # from here on it goes its normal way
    if PUB.channel_print() is None:      # one free read: the old key alone would else send without knowing where
        log(f"comic film {fid}: YouTube did not say which channel our key opens: the film is not sent now", "INFO", fid); return {"status": was}
    if fresh and str(fresh.get("status") or "") == SENDING and str(was) != SENDING: was = SENDING      # another visit is sending it now (the row in hand is stale): the SENDING road below leaves it alone - never twice at once
    sent_as = old.get("private") if was == SENDING else None      # how the upload under way was asked
    from whatifs import handback as HB, publicdoor as DOOR
    only_first = bool(old.get("first_only")) if sent_as is not None else not private and _first_painted(fid)      # job 91 (2): private for no other reason than that it is the first painted one
    private = _kept_private(fid, (private or only_first) if sent_as is None else sent_as)      # JOB K30 D: the first painted one is written on the paper too, so a later one that goes up first changes nothing
    wd = os.path.join(WORK, str(fid)); os.makedirs(wd, exist_ok=True)
    from whatifs import lastday as LD
    struck = LD.strike_until(now)      # JOB K22: a strike takes no upload until a known day: the film waits, nothing is tried or counted
    if struck and was != SENDING: _try(fid, dict(old, struck=iso(struck)), now); return {"status": was}
    if was != SENDING and (his := _asked_him(row, was)) is not None: return his      # K53 (a SENDING one asks our list of uploads below)
    if was != SENDING and private and not HB.program("long", "private"):      # 2 Jan 2027: a film meant to stay private, and no program uploads: it lies finished in the store, no card asks anybody to put it up
        log(f"comic film {fid}: finished and kept, sent nowhere: it is not meant for the public yet and no program uploads", "INFO", fid); return {"status": was}
    if was != SENDING and not private and (not _handfile(fid) or not HB.program("long")) and (by := _by_hand_road(row, now)) is not None: return by      # JOB K16: the film is a person's to put up (a handed-in film is the program's)
    draft = HB.is_draft(fid, "long")
    if draft: private = _kept_private(fid, True); only_first = False
    if was == SENDING:
        try: got = _found(row, private, now, wd)
        except GoogleSignInDead: raise
        except Exception as x:
            log(f"comic film {fid}: our list of uploads could not be read, nothing is sent: {scrub(x)[:160]}", "WARN", fid)
            if now - parse_iso(first) >= dt.timedelta(days=WAIT_D): return _held_up(row, f"our list of uploads could not be read for {WAIT_D} days")
            return {"status": SENDING}
        if got: return got
        if struck: _try(fid, dict(old, after=later_at, first=first), now); return {"status": SENDING}      # asked about again tomorrow: the next film is made meanwhile
        if not old.get("after"): _try(fid, dict(old, n=0, after=later_at, first=first), now); return {"status": SENDING}      # a job ended in its upload: YouTube's list gets its day first
        if now < parse_iso(old["after"]): return {"status": SENDING}
        if int(old.get("n") or 0) >= RESENDS: return _held_up(row, f"its upload broke {RESENDS + 1} times")
        n = int(old.get("n") or 0) + 1
    path, _sha = REL.master(row)
    if was == SENDING and old.get("sha") and old["sha"] != _sha: return _held_up(row, "its master changed during an unconfirmed upload")
    hf = _handfile(fid); desc, tags, rec = upload_words(row, wd)
    cover_path = ""
    if hf and not private and str(row.get("cover") or "").startswith("drive:"):
        try:
            cover_path = PUB.drive_download(row["cover"][6:], os.path.join(wd, "thumb_up.jpg"))
            with Image.open(cover_path) as cover: cover.load()
        except GoogleSignInDead: raise
        except Exception: cover_path = ""      # no cover of ours is made for it; it goes up without one rather than wait
    if not hf and not private and str(row.get("cover") or "").startswith("drive:"):
        try:
            cover_path = PUB.drive_download(row["cover"][6:], os.path.join(wd, "thumb_up.jpg"))
            with Image.open(cover_path) as cover: cover.load()
        except GoogleSignInDead: raise
        except Exception as x:
            log(f"comic film {fid}: its cover could not be read, nothing is sent: {scrub(x)[:160]}", "WARN", fid)
            bad = old.get("cover_bad") or iso(now); _try(fid, dict(old, cover_bad=bad), now)
            if now - parse_iso(bad) < dt.timedelta(hours=COVER_WAIT_H): return {"status": was}
            try: cover_path = _cover_anew(row, rec, path, wd)
            except Exception as y:
                log(f"comic film {fid}: no new cover could be made: {scrub(y)[:160]}", "WARN", fid)
                from whatifs import notify as NT
                if now - parse_iso(bad) < dt.timedelta(days=WAIT_D):
                    NT.send("slot_skipped", f"The film '{row['title']}' is made, but its cover picture cannot be read and a new one could not be made. The film waits, kept in your Drive, and it goes out by itself once a cover can be read.",
                            episode=fid, dedupe_key=f"comic_cover|{fid}")
                    return {"status": was}
                log(f"comic film {fid}: no cover in {WAIT_D} days: it goes up without one", "WARN", fid)
    at = None
    if not private:
        if hf:
            hat = parse_iso(hf.get("at") or "")
            if hat and hat > now: at = iso(hat)      # a PERSON gave this hour: kept to the minute (the odd minute is for the hours the program chose itself)
            else: private = True      # never public at once: without its future hour it goes up private
        else:
            from whatifs import reachhelps as REACH
            at = REACH.odd_hour(publish_slot(now), fid, now)
            if not at:      # JOB K30 G3: no free hour: never public at once: it waits
                log(f"comic film {fid}: no free hour for it, it waits", "INFO", fid); _try(fid, dict(old, after=later_at, noslot=later_at), now); return {"status": was}
    title = (old.get("title") if was == SENDING else None) or row["title"]
    if was != SENDING and not hf and (free := _free_title(row)) != title: title = free; desc, tags = _words(dict(row, title=title), dict(rec, title=title))
    if was != SENDING and not private and (there := _there_already(row, title, old, now)) is not None: return there
    sec = (old.get("sec") if was == SENDING else None) or row.get("sec")
    _try(fid, {"n": n, "after": later_at, "first": first, "title": title, "sec": sec, "sha": _sha, "private": private, **({"first_only": True} if private and only_first else {}), **({"at": at} if at else {}), **{k: old[k] for k in ("again", "yt_no", "struck") if old.get(k)}}, now)
    store().update("Specials", "id", fid, {"status": SENDING, **({"title": title} if title != row["title"] else {})}); row = dict(row, title=title)
    try:
        if private: got = {"yt_id": PUB.yt_upload(path, title, desc, tags, privacy="private", made_for_kids=False, ai_label=REL.ai_answer({"kind": KIND}), category="24"), "status": "PRIVATE (draft waiting for you to publish)" if draft else "PRIVATE (the desk looks at it and opens it)"}
        elif hf: got = {"yt_id": PUB.yt_upload(path, title, desc, tags, publish_at=at, privacy="private", ai_label=REL.ai_answer({"kind": KIND}), category="24"), "status": "POSTED"}      # its hour, and no door of our own films: it was handed in finished
        else: got = SPO._publish_long(path, title, desc, fid, kind=KIND, tags=tags, publish_at=at)
    except GoogleSignInDead: _try(fid, dict(old, first=first), now); store().update("Specials", "id", fid, {"status": was}); raise
    except PUB.ByHand as x:      # 2 Jan 2027: the lowest door refused, nothing was sent: it never waits in SENDING for an upload nobody makes; the next visit lays it on the person's card
        back = DOOR.NO_VERDICT if was == SENDING else was; log(f"comic film {fid}: {scrub(x)[:120]}: a person puts it up", "INFO", fid)
        _try(fid, {k: v for k, v in old.items() if k not in ("n", "after")} if was == SENDING else dict(old, first=first), now); store().update("Specials", "id", fid, {"status": back}); return {"status": back}
    except DR.QuotaHeld as x:      # no request was sent: the next job asks again, WAIT_D days
        if getattr(x, "meant", False): _try(fid, old, now); store().update("Specials", "id", fid, {"status": was}); return {"status": was}      # JOB K30 G2: no channel is marked: no clock runs, no card
        log(f"comic film {fid}: {scrub(x)[:160]}", "INFO", fid); _try(fid, dict(old, first=first, yt_no=True, **({"private": True} if private else {})), now); store().update("Specials", "id", fid, {"status": was})
        if now - parse_iso(first) >= dt.timedelta(days=WAIT_D): return _held_up(row, f"YouTube took no request for {WAIT_D} days")
        return {"status": was}
    except Exception as x:
        log(f"comic film {fid}: its upload broke: {scrub(x)[:160]}", "WARN", fid)
        try: got = _found(dict(row, status=SENDING), private, now, wd)
        except Exception as y: log(f"comic film {fid}: our list of uploads could not be read: {scrub(y)[:160]}", "WARN", fid); got = None
        if not got: _try(fid, dict(_tried(fid), yt_no=True), now)      # JOB K22: YouTube did not take it (_take_up)
        return got or {"status": SENDING}
    if not got.get("yt_id"): return _held_up(row, str(got.get("status") or "no video came back")[:80])
    out = _went(row, got, wd, not private, cover_path)
    if draft:
        from whatifs import postpage as PP
        HB.draft_card(row, got["yt_id"], publish_slot(now, but=fid), now); PP.picture(row)
    try: _take_up(now)
    except Exception as x: log(f"comic films: a held one was not taken up again: {scrub(x)[:160]}", "WARN")
    return out


def _there_already(row, title, old, now):
    """2 Jan 2027: before the program's FIRST upload of a public long film the channel is asked for its title, as for a Short (release._look_for): a person may have put it up by hand. None = it is not there: the upload goes on. There and public: the
    row takes it, nothing is sent. There and not public: a person is at it: the film waits, WAIT_D days, then one card. A channel that cannot be read sends nothing: the next job asks again, WAIT_D days, then one card and the next film."""
    from whatifs import notify as NT, publish as PUB
    fid = row["id"]; unread = old.pop("unread", None) or iso(now)
    try: vid = PUB.on_channel(title); public = bool(vid) and PUB.yt_status(vid) == "public"
    except GoogleSignInDead: raise
    except Exception as x: log(f"comic film {fid}: the channel was not asked whether the film is there, nothing is sent: {scrub(x)[:160]}", "WARN", fid); _try(fid, dict(old, unread=unread), now); return _held_up(row, f"our list of uploads could not be read for {WAIT_D} days") if now - parse_iso(unread) >= dt.timedelta(days=WAIT_D) else {"status": row["status"]}
    if not vid: return None
    if public:
        store().update("Specials", "id", fid, {"yt_id": vid, "status": "POSTED"}); NT.close_key(f"special|{fid}", "the film is on the channel")
        from whatifs import postpage as PP; PP.found(fid, vid); log(f"comic film {fid}: it is on the channel already: nothing is sent", "INFO", fid); return {"yt_id": vid, "status": "POSTED"}
    seen = old.get("beside") or iso(now); _try(fid, dict(old, beside=seen), now); log(f"comic film {fid}: a video with its title lies on the channel and is not public: nothing is sent", "WARN", fid)
    if now - parse_iso(seen) >= dt.timedelta(days=WAIT_D): return _held_up(row, "a video with its title lies on the channel and is not public")
    return {"status": row["status"]}


HELD_BY_YOUTUBE = ("HELD (its upload broke", "HELD (YouTube took no request", "HELD (our list of uploads")

def _take_up(now):
    """JOB K22: YouTube has just taken a film, so one it did not take before goes back to SENDING, the road that asks our list of uploads first (never twice). Held, or on a card for his phone that he has
    not answered. Once a film; one kept before this was written is left alone."""
    from whatifs import notify as NT, shorts2 as SH
    cards = {str(c.get("dedupe_key")) for c in NT.open_rows()}
    for r in store().rows("Specials"):
        fid, st, key = str(r.get("id") or ""), str(r.get("status") or ""), f"special|{r.get('id')}"
        if r.get("kind") != KIND or r.get("format") != FORMAT or str(r.get("yt_id") or "").strip() or not (st.startswith(HELD_BY_YOUTUBE) or st == SH.HAND_WAITS and key in cards): continue
        old = _tried(fid)
        if not old.get("yt_no") or old.get("again") or old.get("hand"): continue
        if st == SH.HAND_WAITS:      # he may have put it up and left it private: then his card stands until it is public
            from whatifs import publish as PUB
            try:
                if PUB.on_channel(str(r.get("title") or "")): continue
            except Exception as x: log(f"comic film {fid}: the channel was not asked, his card stands: {scrub(x)[:120]}", "WARN", fid); continue
        _try(fid, dict(old, n=0, after=iso(now + dt.timedelta(hours=RESEND_H)), again=True), now); store().update("Specials", "id", fid, {"status": SENDING})
        NT.close_key(key, "the pipeline sends it itself"); return


BACK_H = 24      # K53: a film that is off its road comes back at most once in so many hours

def come_back(now=None):
    """K53: a long film that is off the road to YouTube comes back by itself at a later visit. One YouTube refused (held, or on a card for his phone that he has not answered) goes to SENDING, the road that
    asks our list of uploads first. One that a card took although YouTube was never asked waits for its job again, its card left open. On a card, the channel is asked first: never twice. At most once
    in BACK_H hours, never during a strike or a pause. -> how many."""
    from whatifs import lastday as LD, publicdoor as DOOR, publish as PUB, shorts2 as SH
    from whatifs.manage import paused
    now = now or now_utc(); n = 0
    if not S("COMIC_ON", bool) or paused() or LD.strike_until(now): return 0
    for r in store().rows("Specials"):
        fid, st = str(r.get("id") or ""), str(r.get("status") or ""); waits = st == SH.HAND_WAITS
        if r.get("kind") != KIND or r.get("format") != FORMAT or str(r.get("yt_id") or "").strip() or not (waits or st.startswith(HELD_BY_YOUTUBE)): continue
        old = _tried(fid); refused = bool(old.get("yt_no"))
        if old.get("hand") or phone_answered(fid) or not refused and (not waits or old.get("first") or not phone_card(fid)): continue      # "first": an upload was asked once, so a card alone may not send it again
        if (t := parse_iso(old.get("back"))) and now - t < dt.timedelta(hours=BACK_H): continue
        if waits:
            try:
                if PUB.on_channel(str(r.get("title") or "")): continue
            except Exception as x: log(f"comic film {fid}: the channel was not asked, his card stands: {scrub(x)[:120]}", "WARN", fid); continue
        if refused: _try(fid, dict(old, n=0, after=iso(now), again=True, back=iso(now)), now)
        else: _try(fid, dict(old, back=iso(now)), now)
        store().update("Specials", "id", fid, {"status": SENDING if refused else DOOR.NO_VERDICT}); n += 1
        log(f"comic film {fid}: it is on its road to YouTube again", "INFO", fid)
    return n


# ------------------------------------------------------------------ M9c: a pause holds every film that is not public yet
PAUSE_HELD = "PAUSED (the pause took its date)"      # its status while the pause holds it: no reader takes it for public, and it still has its place in the month

def hold_dated(until, now=None):
    """Every long film the program uploaded and dated, not public yet, loses its date (until = the hour the pause ends by itself, None = only he ends it: a film dated after it stays). Never one a person put up
    or dated. Refused = one card a film, asked again at the next run. -> how many."""
    from whatifs import manage as MG, publish as PUB
    now = now or now_utc(); n = 0
    for r in store().rows("Specials"):
        fid, status = str(r.get("id") or ""), r.get("status")
        if r.get("kind") != KIND or status not in ("POSTED", SENDING, FIRST_DATED): continue      # job 104 (5): a dated first film loses its date in a pause too
        rec = _tried(fid); at = parse_iso(rec.get("at")); h = rec.get("hand") or {}
        if not at or at <= now or (until and at > until) or h.get("by") == "person" or h.get("his_hour"): continue
        vid = str(r.get("yt_id") or "").strip()
        try:
            if not vid and status == SENDING:      # its upload's answer was lost: it may be on YouTube with its date
                wd = os.path.join(WORK, fid); os.makedirs(wd, exist_ok=True)
                vid = str((_found(r, False, now, wd) or {}).get("yt_id") or "")
            if not vid or PUB.yt_status_full(vid).get("privacyStatus") == "public" or MG.his_date(vid, rec["at"]): continue
            ok = PUB.yt_set_privacy(vid, "private") is not False
        except Exception as x: ok = False; log(f"long film {fid}: the pause could not take it private: {scrub(x)[:120]}", "WARN", fid)
        if not ok:
            if vid: MG.pause_refused(r.get("title") or fid, vid, at, fid)
            continue
        _try(fid, dict(rec, at="", was=rec["at"]), now)
        store().update("Specials", "id", fid, {"status": PAUSE_HELD, "yt_id": vid}); n += 1
        from whatifs import notify as NT
        NT.close_key(f"uploads_private|pause|{fid}", "the pause took its date")
        log(f"long film {fid}: held (the pause took its date)", "INFO", fid)
    return n

def _next_free(was, after, fid):
    """Its own hour while that is still ahead and its day free, else the next free one (publish_slot); never the day of another long film."""
    from whatifs import manage as MG
    day = lambda t: parse_iso(t).astimezone(MG.ET).date()
    eps = {day(e["slot_et"]) for e in store().rows("Episodes") if e.get("status") == "SCHEDULED" and parse_iso(e.get("slot_et"))}
    others = {day(at) for i, at in hours().items() if i != fid}
    if parse_iso(was) and parse_iso(was) >= after and day(was) not in eps | others: return was
    t = after
    for _ in range(30):
        at = publish_slot(t, but=fid)
        if not at or day(at) not in eps: return at
        t = parse_iso(at) + dt.timedelta(hours=18)
    return None

def resume_dated(now=None):
    """The pause is over: each held film gets its next free day by the usual rules, in the order the films had. What he opened or dated meanwhile stands. -> how many were dated."""
    from whatifs import manage as MG, publish as PUB, publicdoor as DOOR
    now = now or now_utc(); n = 0; after = now + dt.timedelta(minutes=45)
    held = [r for r in store().rows("Specials") if r.get("kind") == KIND and r.get("status") == PAUSE_HELD and str(r.get("yt_id") or "").strip()]
    for r in sorted(held, key=lambda x: str(_tried(str(x["id"])).get("was") or "")):
        fid, vid = str(r["id"]), str(r["yt_id"]); rec = _tried(fid)
        try:
            stt = PUB.yt_status_full(vid) or {}; his = parse_iso(stt.get("publishAt")); seen = stt.get("privacyStatus")
            if his or seen in ("public", "unlisted"):      # he dated, opened or unlisted it meanwhile: it stands
                _try(fid, dict(rec, at="" if seen == "unlisted" and not his else iso(his or now), was=""), now); store().update("Specials", "id", fid, {"status": FIRST_DATED if rec.get("first_dated") and seen != "public" else "POSTED"}); continue
            at = _next_free(rec.get("was"), after, fid)
            if not at or not _handfile(fid) and not DOOR.may_go_public(fid, "R9", None, KIND, now=now, vid=vid)[0]:
                log(f"long film {fid} stays held and private: no free day or no pass", "WARN", fid); continue
            ok = PUB.yt_schedule(vid, at)
        except Exception as x: ok = False; log(f"long film {fid}: its new date was not set: {scrub(x)[:120]}", "WARN", fid)
        if not ok:
            from whatifs import notify as NT
            NT.send("uploads_private", f"'{r.get('title') or fid}': the pause is over, but YouTube did not take its new date. Open YouTube Studio, tap this video, tap Visibility, choose Schedule, pick a day, "
                    f"tap Schedule: https://studio.youtube.com/video/{vid}/edit", episode=fid, dedupe_key=f"uploads_private|pause|{fid}")
            continue
        _try(fid, dict(rec, at=at, was=""), now)
        store().update("Specials", "id", fid, {"status": FIRST_DATED if rec.get("first_dated") else "POSTED"}); n += 1; after = parse_iso(at) + dt.timedelta(minutes=1)
        from whatifs import notify as NT
        NT.close_key(f"uploads_private|pause|{fid}", "it has its new date")
        log(f"long film {fid} re-dated for {at}", "INFO", fid)
    return n

# ------------------------------------------------------------------ a long film a person puts up from his phone (JOB K16, cell LONG_BY_HAND), by the parts of the Shorts' road (shorts2)
HAND_AGAIN_H, HAND_OWN_H = (24, 72), 96      # the card again after so many hours; without the film after HAND_OWN_H hours the pipeline uploads it itself, where it may upload for good (handback.own_hours: never in steps 1 and 2)
WAIT_MOST = 2                       # so many long films wait for him at most
PHONE_BYTES = 900 * 10**6           # a bigger master gets a copy for the phone
PHONE_ROOM, PHONE_RATE = 850 * 10**6, 20 * 10**6      # that copy: so many bytes and bits a second at most
BESIDE_D, BESIDE_H = 14, 6          # a second copy on the channel is looked for so many days, so many hours apart

def hand_records(): return {str(r.get("id")).removesuffix("|send"): h for r in ST.rows(SENDS) if (h := _js(r).get("hand"))}
def _hand(fid): return _tried(fid).get("hand") or {}
def _hand_keep(fid, h, now, **more): _try(fid, {**_tried(fid), **more, "hand": h}, now)

def waiting_by_hand():
    """The long films whose card waits for a person."""
    from whatifs import shorts2 as SH
    rows = [r for r in store().rows("Specials") if r.get("kind") == KIND and r.get("status") == SH.HAND_WAITS]
    hands = hand_records() if rows else {}
    return [r for r in rows if hands.get(str(r.get("id")), {}).get("state") == "wait"]

def _full_by_hand():
    from whatifs import handback as HB
    return bool(HB.long_word()) and len(waiting_by_hand()) >= WAIT_MOST

def held_for_turn(fid):
    """While two long films wait for him, a third passed one waits for its turn; one the program takes over does not."""
    return _full_by_hand() and _hand(fid).get("state") != "program"

def _by_hand_road(row, now):
    """Is this passed film, about to go public, a person's to put up? None = no: the ordinary upload goes on. Else what `send` returns."""
    from whatifs import handback as HB, publicdoor as DOOR, release as REL
    fid = row["id"]; h = _hand(fid)
    if h.get("state") == "program" and HB.program("long"):      # nobody put it up in time: looked once more right before the upload, never a second copy on a guess
        twins = []; vid, doubt = _on_channel_by_hand(row, h, now, twins=twins)
        if vid: return {"yt_id": vid, "status": "POSTED"} if _found_by_hand(row, h, vid, now, twins) else {"status": row["status"]}
        if doubt is not None: return None
        return _unread(row, h, now) or {"status": row["status"]}
    if HB.program("long") and not HB.long_word(): return None
    if HB.long_word() and not publish_slot(now, but=fid): return None if HB.program("long") else {"status": row["status"]}      # JOB K30 G3: no hour to name = no "put it up now" card: the ordinary road waits
    path, sha = REL.master(row)
    if not DOOR.may_go_public(fid, "R9", path, KIND)[0] or HB.long_trial(fid): return None      # held at the door: the ordinary road says so
    if len(waiting_by_hand()) >= WAIT_MOST: return {"status": row["status"]}
    return _hand_over(row, path, sha, HB.long_word(), now)

def _streams(path):
    """(the streams of a file, its seconds); ([], 0.0) when it cannot be read."""
    try:
        d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,pix_fmt:format=duration", "-of", "json", str(path)], capture_output=True, text=True, timeout=120, check=True).stdout)
        return d.get("streams") or [], float((d.get("format") or {}).get("duration") or 0)
    except Exception as x: log(f"the film's file could not be read: {scrub(x)[:120]}", "WARN"); return [], 0.0

def _plain_mp4(streams):
    """Plain H.264 with AAC: what every phone saves and the YouTube app takes."""
    v = [s for s in streams if s.get("codec_type") == "video"]; a = [s for s in streams if s.get("codec_type") == "audio"]
    return bool(v and a) and all(s.get("codec_name") == "h264" and s.get("pix_fmt") in ("yuv420p", "yuvj420p") for s in v) and all(s.get("codec_name") == "aac" for s in a)

def _phone_copy(path, name, sec, wd):
    """A copy for the phone laid beside the master in Drive: one ffmpeg call. "drive:<id>", "" = it was not made and the master serves."""
    from whatifs import publish as PUB, shorts2 as SH
    out = os.path.join(wd, "phone", name); os.makedirs(os.path.dirname(out), exist_ok=True)
    rate = max(500_000, min(PHONE_RATE, int(PHONE_ROOM * 8 / max(1.0, sec)) - 192_000))
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-map", "0:v:0", "-map", "0:a:0?", "-vf", TC.lead(str(path)), "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "20", "-maxrate", str(rate), "-bufsize", str(2 * rate),
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", *SH.CLEAN, "-movflags", "+faststart", out], check=True, timeout=3600)
        return "drive:" + str(PUB.drive_upload(out, name)[0])
    except Exception as x: log(f"no copy for the phone was made, the master serves: {scrub(x)[:160]}", "WARN"); return ""

def _hand_over(row, path, sha, word, now):
    """No upload: the file is named after the film, its row waits, one card with the steps."""
    from whatifs import publish as PUB, shorts2 as SH
    fid = row["id"]; name = SH.file_name(SH._hand_title(row)); served = row["file"]
    streams, sec = _streams(path); sec = sec or float(row.get("sec") or 0)
    if os.path.getsize(path) > PHONE_BYTES or not _plain_mp4(streams): served = _phone_copy(path, name, sec, os.path.join(WORK, str(fid))) or served
    if served == row["file"] and os.path.getsize(path) > PHONE_BYTES:
        from whatifs import firsttry as FT
        FT.refused("phone", "no copy for the phone was made, the big master serves", fid, "fallback")
    PUB.drive_rename(str(row["file"]).removeprefix("drive:"), name)
    at = publish_slot(now, but=fid)
    h = {"state": "wait", "word": word, "since": iso(now), "file": served, "sec": round(sec, 1), "sha": sha}
    _hand_keep(fid, h, now, **({"at": at} if at else {}))
    store().update("Specials", "id", fid, {"status": SH.HAND_WAITS})
    _for_page(row)
    _send_card(row, h, now)
    return {"status": SH.HAND_WAITS}

PAGE_TRIES = 3                      # so often the extras of the page are tried; then the film is shown without them

def _for_page(row):
    """HAND1: what the page shows of a waiting film beyond its card - its description, two other titles, its covers and their pictures - made once and kept (postpage). An addition only: nothing here stops or holds back a film."""
    from whatifs import dash as DS, postpage as PP, publish as PUB
    fid = str(row["id"])
    try:
        have = PP.kept(fid); n = int(have.get("tries") or 0)
        if have.get("ready") or n >= PAGE_TRIES: return
        PP.keep(fid, tries=n + 1)
        wd = os.path.join(WORK, f"{fid}_post"); os.makedirs(wd, exist_ok=True); tid = PP.thumb_id(fid)
        desc, _tags, rec = upload_words(row, wd)
        PP.keep(fid, desc=PUB.clean_meta(row.get("title"), desc, [])[1], titles=[PUB.clean_meta(t, "", [])[0] for t in (rec.get("more_titles") or [])[:2]])
        if str(row.get("cover") or "").startswith("drive:"): DS.put_thumb(tid, PUB.drive_download(row["cover"][6:], os.path.join(wd, "cover_a.jpg")), "A")
        SF._back({"id": fid}, wd, "covers"); more = {}
        for key, name in (("B", "cover2.jpg"), ("C", "cover3.jpg")):
            path = os.path.join(wd, name)
            if not os.path.isfile(path): continue
            more[key] = "drive:" + str(PUB.drive_upload(path, f"{fid}_cover_{key}.jpg")[0]); DS.put_thumb(tid, path, key)
        PP.keep(fid, covers=more, ready=True)
        shutil.rmtree(wd, ignore_errors=True)
    except Exception as x: log(f"long film {fid}: the page shows it without some of its parts: {scrub(x)[:160]}", "WARN", fid)

def chips(row, h, now=None):
    """What he has to choose in YouTube, in the order it asks: the one list behind his card and the page."""
    from whatifs import postpage as PP, release as REL
    see = PP.schedule(_tried(row["id"]).get("at"), now)      # never Private, whatever the cell's word: no program opens what a person put up (QUIET1)
    return [f"Channel: {channel_name()}", "Not for kids", f"AI: {'yes' if REL.ai_answer(row if row.get('kind') else {'kind': KIND}) else 'no'}", see]

def card_words(row, h, now=None, head="A long film is ready to put on YouTube."):
    """The card of one long film: its title, its hour and what to choose; the page's link and the description go with it when it is sent (postpage.full)."""
    from whatifs import postpage as PP, shorts2 as SH
    return PP.card(head, SH._hand_title(row), _tried(row["id"]).get("at"), PP.view_link(h.get("file")), chips(row, h, now), PP.by_hand_lines(row))

def _send_card(row, h, now=None):
    from whatifs import handback as HB, notify as NT
    oh = HB.own_hours("long")
    NT.send("post_film", card_words(row, h, now), [("Done", "OK")], tier="now", episode=row["id"], default=f"after {oh} hours without the film the pipeline uploads it itself" if oh else "it waits until somebody puts it up", dedupe_key=f"special|{row['id']}")

def _view(row, h):
    """The row as shorts2 reads a film a person puts up: the file he was given, its length, the moment he was asked."""
    return dict(row, file=h.get("file") or row.get("file"), sec=h.get("sec") or row.get("sec"), made=h.get("since"))

def _on_channel_by_hand(row, h, now, own="", twins=None):
    """shorts2._look for a long film: (the id under which a person put it up, the line of a doubt); None for the line = the channel could not be read."""
    from whatifs import shorts2 as SH
    return SH._look(_view(row, h), now, own, peers=[x for x in waiting_by_hand() if x["id"] != row["id"]], twins=twins)

def _typed(row, h):
    """The address he typed into its row, "" = none or not this film (the Shorts' second way)."""
    from whatifs import shorts2 as SH
    m = SH._its_id(str(row.get("yt_id") or "").strip())
    return m.group(1) if m and SH._may_be(_view(row, h), m) else ""

def by_hand_tick(now=None):
    """The tick, paused or not: each long film a person puts up is looked for on the channel, noted when it is there, reminded of while it is not and at last handed back to the program where that uploads for good. Returns how many were found."""
    from whatifs import shorts2 as SH
    now = now or now_utc(); n = 0
    try: come_back(now)
    except Exception as x: log(f"the films off their road to YouTube were not looked at: {scrub(x)[:160]}", "WARN")
    rows = [r for r in store().rows("Specials") if r.get("kind") == KIND]; hands = hand_records() if rows else {}
    try: _old_desk(now)
    except Exception as x: log(f"the desk's half-bought voices were not looked at: {scrub(x)[:160]}", "WARN")
    for r in rows:
        h = hands.get(str(r.get("id"))) or {}; state = h.get("state")
        try:
            _opened(r, now)
            if state == "wait" and r.get("status") == SH.HAND_WAITS: n += _hand_wait(r, h, now)
            elif state == "found" and not _finish(r, h, now): _unfinished(r, now)
            elif state in ("program", "done"): n += _beside(r, h, now)
        except GoogleSignInDead: raise
        except Exception as x: log(f"long film {r.get('id')}, put up by hand: {type(x).__name__}: {scrub(x)[:160]}", "WARN", str(r.get("id")))
    return n

LOOK_H, LOOK_DAYS = 1, 14      # a film of ours that lies private on the channel is asked about so many hours apart, once a day after so many days

def _opened(row, now):
    """1 Jan 2027: a film the pipeline put up private was opened in Studio by a person. YouTube is asked by the film's own id; public = its row says POSTED, as of a film the program opened: its Shorts may be cut, and the learning
    reads it. Private, unlisted or no answer: nothing changes. Nothing here opens a film. -> True = it is open."""
    from whatifs import clickrules as CK, publicdoor as DOOR, publish as PUB
    fid, vid = str(row.get("id") or ""), str(row.get("yt_id") or "").strip()
    if not vid or not str(row.get("status") or "").startswith("PRIVATE"): return False
    old = _tried(fid); last, up = parse_iso(old.get("looked")), parse_iso(row.get("ts"))
    if last and now - last < dt.timedelta(hours=LOOK_H if not up or now - up < dt.timedelta(days=LOOK_DAYS) else 24): return False
    if (PUB.yt_status_full(vid) or {}).get("privacyStatus") != "public": _try(fid, dict(old, looked=iso(now)), now); return False
    sha = str(old.get("sha") or row.get("sha") or "")
    if sha and not DOOR.sent_digest(fid, vid): DOOR.record_sent(fid, sha, vid)
    from whatifs import handback as HB
    at = HB.opened_at(vid, now); _try(fid, {**{k: v for k, v in old.items() if k not in ("looked", "private")}, "at": iso(at), "opened": iso(at)}, now); PUB.seen_public(vid, now)
    store().update("Specials", "id", fid, {"status": "POSTED"}); log(f"long film {fid}: it was opened in Studio: it counts as public from {iso(at)} on", "INFO", fid)
    HB.draft_public(fid, "long", now)
    if CK.on() and not _handfile(fid): CK.posted(fid, vid, now)
    return True

def _hand_wait(row, h, now):
    from whatifs import notify as NT, shorts2 as SH
    from whatifs.manage import paused
    _for_page(row)      # a film that waited before the page knew it, or whose parts could not be made yet
    if not SH._hand_card(row): _send_card(row, h, now)      # a job that ended between the row and its card
    twins = []; vid, doubt = _typed(row, h), ""
    if not vid: vid, doubt = _on_channel_by_hand(row, h, now, twins=twins)
    if vid: return int(_found_by_hand(row, h, vid, now, twins))
    c = SH._hand_card(row)
    if doubt is not None and c and c.get("status") in ("OPEN", "QUEUED"):
        text = NT.no_hour(card_words(row, h, now) + (f"\n{doubt}" if doubt else ""))
        if c.get("text") != text: store().update("Owner_Actions", "id", c["id"], {"text": text})
    from whatifs import handback as HB
    oh = HB.own_hours("long")
    SH._hand_again(now, [row], HAND_AGAIN_H, oh, reopen=True)
    since = parse_iso(h.get("since"))
    if doubt is not None and not paused() and S("COMIC_ON", bool) and since and oh and now - since >= dt.timedelta(hours=oh): _take_back(row, h, now)
    elif doubt is None and not paused(): _unread(row, h, now)
    return 0

def _unread(row, h, now):
    """Our channel cannot be read, so nobody knows whether he put it up: WAIT_D days past his HAND_OWN_H hours it is held, never sent on a guess. None = not yet."""
    from whatifs import notify as NT
    since = parse_iso(h.get("since"))
    if not since or now - since < dt.timedelta(days=WAIT_D, hours=HAND_OWN_H): return None
    NT.close_key(f"special|{row['id']}", "the film is held")
    return _held_up(row, "our channel could not be read to see whether it was put up",
                    f"The long film '{row['title']}' is held: our channel could not be read to see whether it was put up, so it is not uploaded. It is kept in your Drive.")

def _unfinished(row, now):
    """A film found on the channel that stays private: WAIT_D days, then it is held as it stands."""
    from whatifs import shorts2 as SH
    from whatifs.manage import paused
    if paused() or row.get("status") != SH.HAND_WAITS: return
    h = _hand(row["id"]); since = parse_iso(h.get("stuck"))
    if not since: _hand_keep(row["id"], dict(h, stuck=iso(now)), now)
    elif now - since >= dt.timedelta(days=WAIT_D):
        _held_up(row, "it is on the channel and could not be finished",
                 f"The long film '{row['title']}' is on the channel and still not public after {WAIT_D} days. Please set it to Public in Studio; the pipeline leaves it as it is.")

def _take_back(row, h, now):
    """His silence publishes: the film goes back to the job of the comic films, which uploads it as ever, once."""
    from whatifs import notify as NT, publicdoor as DOOR, shorts2 as SH
    from whatifs import publish as PUB
    fid = row["id"]
    if h.get("file") and h["file"] != row.get("file"): PUB.drive_delete(h["file"].removeprefix("drive:")); h = dict(h, file=row.get("file"))
    _hand_keep(fid, dict(h, state="program", by="program"), now)
    store().update("Specials", "id", fid, {"status": DOOR.NO_VERDICT, "yt_id": ""})
    NT.close_key(f"special|{fid}", "the pipeline uploads it itself")
    NT.send("plan_turn", f"The long film '{SH._hand_title(row)}' was not put up in {HAND_OWN_H // 24} days, so the pipeline uploads it itself now.", tier="week", dedupe_key=f"plan_turn|longhand|{fid}")

def _found_by_hand(row, h, vid, now, twins=()):
    """It is on the channel: the row carries its id, the card closes, the upload ledger and the door's sent row know it; then it is finished. False = YouTube did not show it yet."""
    from whatifs import notify as NT, postpage as PP, publicdoor as DOOR, publish as PUB, shorts2 as SH
    fid = row["id"]; PUB.fresh(vid); got = PUB.yt_read(vid)
    if not got.get("privacy"): return False
    public = got["privacy"] == "public"; h = dict(h, state="found", by="person", tries=0)
    if public: at = next((t for v, _t, t in PUB.unheld_new(parse_iso(h.get("since"))) if v == vid), None) or now
    else:
        at = parse_iso((PUB.yt_status_full(vid) or {}).get("publishAt"))      # he set an hour of his own: it stays
        if at: h["his_hour"] = True
    sha = h.get("sha") or str(row.get("sha") or "")
    if S("ANTI_MYTH_ON", bool) and not any(str(x.get("yt_id")) == vid for x in store().rows(PUB.LEDGER)): PUB._ledger_add(vid, "long", sha, "", now)
    DOOR.record_sent(fid, sha, vid)
    _hand_keep(fid, dict(h, dup=True) if twins else h, now, **({"at": iso(at)} if at else {}), **({"seen_public": True} if public else {}))
    if public or h.get("his_hour"): PP.found(fid, vid, now)      # left Private with no hour it is not up: _finish asks him to open it
    status = "POSTED" if public else SH.HAND_WAITS
    store().update("Specials", "id", fid, {"yt_id": vid, "status": status})
    NT.close_key(f"special|{fid}", "the film is on the channel")
    log(f"long film {fid}: a person put it up ({vid})", "INFO", fid)
    if public: PUB.seen_public(vid, at)
    if twins: _twice(row, vid, twins)
    _finish(dict(row, yt_id=vid, status=status), _hand(fid), now)
    return True

def _finish(row, h, now):
    """QUIET1: a film a person put up is written to by nothing. Public, scheduled or unlisted = it is done; private with no hour = he is asked to open it. Not in a pause."""
    from whatifs import postpage as PP, publish as PUB, shorts2 as SH
    from whatifs.manage import paused
    fid = row["id"]; vid = str(row.get("yt_id") or "").strip()
    if paused() or not vid: return False
    PUB.fresh(vid); got = PUB.yt_read(vid)
    if not got.get("privacy"): return False
    public = got["privacy"] == "public"
    if public and (t := parse_iso(_tried(fid).get("at"))) and t > now: _hand_keep(fid, h, now, at=iso(now))      # he opened it himself before the hour
    his = not public and not h.get("his_hour") and _his_choice(got, h)
    if his is not False:      # what he set in Studio stands
        h = dict(h, his_hour=True); _hand_keep(fid, h, now, at=his)
    if not public and not h.get("his_hour"):
        SH._say_private(row, vid); return False
    _went(dict(row), {"yt_id": vid, "status": "POSTED"}, os.path.join(WORK, str(fid)), True, ours=False); PP.found(fid, vid, now)
    _hand_keep(fid, dict(_hand(fid), state="done"), now)
    if h.get("file") and h["file"] != row.get("file"): PUB.drive_delete(h["file"].removeprefix("drive:"))
    return True

def _his_choice(got, h):
    """A hidden film as YouTube shows it: False = private with no hour (or with an hour an older run set), else the hour he gave it ("" = none:
    unlisted, or our hour taken off)."""
    seen, mine = parse_iso(got.get("publish_at")), parse_iso(h.get("set_at"))
    if got.get("privacy") == "unlisted": return ""
    if seen: return False if mine and abs((seen - mine).total_seconds()) <= 60 else iso(seen)
    return "" if mine else False

def _beside(row, h, now):
    """A second copy, found after the film was put up or uploaded: one stays, one card says which. Ours stays unless his is public while ours is still hidden: then ours is kept from opening, where it is the program's own."""
    from whatifs import publicdoor as DOOR, publish as PUB
    since = parse_iso(h.get("since")); last = parse_iso(h.get("looked"))
    if h.get("dup") or not since or now - since > dt.timedelta(days=BESIDE_D) or last and now - last < dt.timedelta(hours=BESIDE_H): return 0
    fid = row["id"]; ours = str(row.get("yt_id") or "").strip()
    if not ours and row.get("status") != DOOR.NO_VERDICT: return 0      # an upload of ours is on its way
    twins = []; vid, _doubt = _on_channel_by_hand(row, h, now, own=ours, twins=twins)
    h = dict(h, looked=iso(now)); _hand_keep(fid, h, now)
    if not vid: return 0
    if not ours: return int(_found_by_hand(row, h, vid, now, twins))
    PUB.fresh(vid); PUB.fresh(ours)
    theirs, mine = PUB.yt_read(vid).get("privacy"), PUB.yt_read(ours).get("privacy")
    if not theirs or not mine: return 0
    if theirs == "public" and mine != "public":
        if PUB.may_send(ours, "its hour off", visibility=True) and not PUB.yt_set_privacy(ours, "private"): return 0      # asked again: it must never open beside his
        _twice(row, vid, [ours, *twins]); return int(_found_by_hand(row, dict(h, dup=True), vid, now))
    _twice(row, ours, [vid, *twins]); _hand_keep(fid, dict(h, dup=True), now); return 0

def _twice(row, keep, drop):
    from whatifs import notify as NT, shorts2 as SH, shown as SHOWN
    fid = row["id"]
    NT.send("film_changed", f"A long film is on the channel twice: '{SH._hand_title(row)}'.\nThis one stays: https://youtu.be/{keep}\nDelete the other in Studio (the pipeline deletes nothing): "
            + " and ".join(SHOWN.STUDIO.format(v) for v in drop), [("Seen", "SEEN")], tier="now", episode=fid, default="both stay on the channel", expires_h=24 * 7, dedupe_key=f"film_changed|{fid}|twice")


# ------------------------------------------------------------------ one job
def _none(p, why, now, kept=False):
    """There will be no such film: its paper is closed, he is told once."""
    from whatifs import notify as NT
    try: _book_orders(p["id"])      # its money already spent is counted, an order nobody will read too
    except Exception as x: log(f"comic film {p['id']}: its open orders were not booked: {scrub(x)[:120]}", "WARN", p["id"])
    _close(p, f"none: {why}", now); log(f"comic film {p['id']}: given up: {why}", "WARN", p["id"])
    tail = " What was paid for it is kept for its next try." if kept else " Nothing more is spent on it."
    try: NT.send("slot_skipped", f"The comic film '{p['title']}' was given up: {why}.{tail}", episode=p["id"], dedupe_key=f"comic_none|{p['id']}" + (f"|{p['tries']}" if p.get("tries") else ""))
    except Exception as x: log(f"the line about the comic film was not sent: {scrub(x)[:120]}", "WARN")
    return {"ok": False, "why": why, "id": p["id"]}

def _set_aside(p, why, now):
    """The story writer refuses this film for good: its paper is closed and its idea is not taken up again; what was paid, the voice first, stays in Drive. One plain card, and the next film goes on."""
    from whatifs import notify as NT
    try: _book_orders(p["id"])
    except Exception as x: log(f"comic film {p['id']}: its open orders were not booked: {scrub(x)[:120]}", "WARN", p["id"])
    _close(p, f"none: the story writer refuses it: {why}", now); log(f"comic film {p['id']}: set aside, the story writer refuses it: {why[:200]}", "WARN", p["id"])
    try: NT.send("slot_skipped", f"The film '{p.get('title') or p['id']}' is set aside: the story writer refuses to write its pictures. Its voice is kept in your Drive. The next film goes on by itself. Nothing for you to do.",
                 episode=p["id"], dedupe_key=f"comic_none|{p['id']}")
    except Exception as x: log(f"the line about the film set aside was not sent: {scrub(x)[:120]}", "WARN")
    return {"ok": False, "why": "the story writer refuses it", "id": p["id"]}

# ------------------------------------------------------------------ no film waits for ever
def _dry(p, now):
    """Asked after a visit that ended waiting: have WAIT_D days passed since this paper last got something new (a kept step, a step or round first reached, an answer of its writing)? Keeps its count on the paper. The drawings of a film whose scenes do not move (own_torn) are nothing new: each try stores them under new names, and it would wait for ever."""
    had = set(p.get("marks") or ())
    got = {n for n in SF._rows(p) if not (p.get("own_torn") and str(n).startswith("own_"))} | {f"step:{p.get('step')}", f"round:{_of(p)}", f"written:{_book_n(os.path.join(WORK, p['id'], 'write'))}", *([f"flow:{p['flow_parts']}"] if p.get("flow_parts") else []), *([f"alive:{p['alive_asks']}"] if p.get("alive_asks") else []), *([f"grave:{p['eye']['grave_days']}"] if (p.get("eye") or {}).get("grave_days") else [])}      # an ask for clips that were judged, or a day of making a grave fault again, is something new
    since = parse_iso(p.get("stuck"))
    if got - had or not since: p.update(marks=sorted(had | got), stuck=iso(now)); p.pop("held_since", None); return False
    return now - since >= dt.timedelta(days=WAIT_D)

def _book_orders(fid):
    """The half-price orders of a film that is given up stand on the books, at the most they can cost: nobody reads them any more."""
    from whatifs import models as M, sellers as SL
    for r in _orders_out(fid): M._later_book(r)
    SL.pic_book_out(fid)

def _gone(p, why, now):
    """A film given up for waiting: its idea goes to the end of the list (nothing of it was public), one line, and the next one is free to start. What it kept in Drive serves the idea's next try (_revive)."""
    idea = str(p.get("idea") or ""); row = next((r for r in ST.rows(IDEA) if r.get("id") == idea), None) if idea else None; kept = bool(row and SF._rows(p))
    if row:
        SPL._row(IDEA, idea, now, ts=iso(now), json=SPL._js(dict({k: v for k, v in _js(row).items() if k not in ("first", "kept")}, state="not ready" if p.get("over") else "waiting", **({"kept": p["id"]} if kept or p.get("owed") else {}))))
        p["idea_back"], p["idea"] = idea, ""
        why += ("; its own per-film limit cannot carry it and a new month does not change that: its idea is off the list (set it to waiting to try again), new films go on" if p.get("over")
                else "; its idea is back on the list" + ((": it is tried once more first, and no new idea is bought meanwhile (a new month does not raise its own limit)" if p.get("owed") == "own" else
                                                          ": it is finished first once the money is there, and no new idea is bought meanwhile") if p.get("owed") else ""))
    return _none(p, why, now, kept)

def _voice_paid(p):
    """A flowing film whose voice (or a piece of it) is paid: it is never given up for waiting."""
    from whatifs import flowplan as FP
    flowing = bool(p.get("flowing")) or bool(S("PAINTED_ON", bool) and FP.on() and not p.get("painted_fallback"))
    return flowing and any(str(k).startswith("voice") for k in SF._rows(p))

def _months_money(why):
    """Is a wait for the month's money (ours, a seller's balance, the machines' minutes)?"""
    from whatifs import steward as STW
    return why.startswith(("money", "no machine time")) or "money:" in why or STW.account_fault(why) == "money"

def _lost_line(title): return f"The film '{title}' waits: a machine job that broke off used up its share of the film machine. Everything paid for it is kept, it takes no other film's place, and it goes on by itself as soon as its scenes can be moved in another way. Nothing for you to do."

def lost_lines(now=None):
    """The weekly paper: each film that waits so, one line."""
    wait = {d["kept"] for r in ST.rows(IDEA) if (d := _js(r)).get("state") == "waiting" and d.get("laid") and d.get("kept")}
    return [_lost_line(d.get("title") or d["id"]) for _r, d in papers() if d.get("alive_killed") and d.get("id") in wait]

def _lay_aside(p, why, now, unseen=False):
    """K53: a paid film that still waits WAIT_D days after it was held, not for the month's money: put aside with everything paid for kept - its idea keeps its paper ("kept", _revive) - so that the
    next film begins. It is tried again after the next film is made and at each new month (_its_turn_again), and nothing of it is bought again. One plain card."""
    from whatifs import notify as NT
    try: _book_orders(p["id"])
    except Exception as x: log(f"comic film {p['id']}: its open orders were not booked: {scrub(x)[:120]}", "WARN", p["id"])
    idea = str(p.get("idea") or "") or f"aside-{p['id']}"      # a paper of the desk names no idea: it gets a row, so that the same way brings it back
    row = next((r for r in ST.rows(IDEA) if r.get("id") == idea), None); d = _js(row) if row else {"title": str(p.get("title") or p["id"])}
    SPL._row(IDEA, idea, now, ts=iso(now), json=SPL._js(dict({k: v for k, v in d.items() if k != "first"}, state="waiting", kept=p["id"], laid=iso(now))))
    p["idea_back"], p["idea"] = idea, ""; p.pop("held_since", None); p.pop("after", None)
    if unseen:      # K53b: when its turn comes again the check is asked anew (_revive puts its voids at 0); a row the door counted lost waits for its judge again
        from whatifs import publicdoor as DOOR
        p.pop("verdict", None); p["door"] = False
        if str(next((r.get("status") for r in store().rows("Specials") if str(r.get("id")) == p["id"]), "")).startswith("FILE_HELD (no film verdict"): store().update("Specials", "id", p["id"], {"status": DOOR.NO_VERDICT})
    _close(p, f"none: laid aside: {why}", now); log(f"comic film {p['id']}: laid aside, what is paid is kept, the last wait: {scrub(why)[:200]}", "WARN", p["id"])
    title = p.get("title") or p["id"]; lost = bool(p.get("alive_killed")); brake = p["alive_brake"] if not lost and _brake_stands(p) else None; last = brake and int(p.get("brake_again") or 0) >= BRAKE_AGAIN_MOST
    torn = bool(p.get("own_torn")) and not unseen
    if torn:
        from whatifs import ownfilm as OF
        OF._closed(p, "torn", "the film is set aside, its own card says so")
    key = f"comic_{'unseen' if unseen else 'torn' if torn else 'lost' if lost else 'brake_last' if last else 'brake' if brake else 'aside'}|{p['id']}"
    line = (f"Nobody could watch the film '{title}' yet, so it is not put up. It is asked again by itself." if unseen else
            f"The film '{title}' is set aside: after a day of tries too many of its scenes still came out as still pictures. Everything paid for it is kept. The next film goes on by itself, and this one is drawn again by itself, once a day at most." if torn else _lost_line(title) if lost else
            f"The film '{title}' is set aside: its pictures did not move well enough ({brake.get('no')} of its first {brake.get('of')} scenes were refused). Everything paid for it is kept. The next film goes on by itself" + (", and this one waits until its pictures can be moved in another way." if last else ", and this one is tried again after that and at each new month.") if brake else
            f"The film '{title}' is set aside for now: it could not go on. Everything paid for it is kept. The next film goes on by itself, and this one is tried again after that and at each new month. Nothing for you to do.")
    try:
        if not any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")):
            NT.send("slot_skipped", line, episode=p["id"], dedupe_key=key)
    except Exception as x: log(f"the line about the film laid aside was not sent: {scrub(x)[:120]}", "WARN")
    _row_told(p)
    return {"ok": False, "why": "laid aside, what is paid is kept", "id": p["id"]}

def _given_up(p, why, now):
    """A film whose scenes could not be made to move well enough in any way there is (paintalive._enough, Unmoved): given up with that reason. It holds no place and no day, the next story begins with the next
    job; what was paid (its words, voice, paintings, good clips) stays with its idea, and it comes back by itself only when something is new (_its_turn_again). One plain card."""
    from whatifs import notify as NT, wayout as WO
    try: _book_orders(p["id"])
    except Exception as x: log(f"comic film {p['id']}: its open orders were not booked: {scrub(x)[:120]}", "WARN", p["id"])
    idea = str(p.get("idea") or "") or f"aside-{p['id']}"; row = next((r for r in ST.rows(IDEA) if r.get("id") == idea), None); d = _js(row) if row else {"title": str(p.get("title") or p["id"])}
    SPL._row(IDEA, idea, now, ts=iso(now), json=SPL._js(dict({k: v for k, v in d.items() if k != "first"}, state="waiting", kept=p["id"], laid=iso(now))))
    p["idea_back"], p["idea"], p["unmoved"], p["unmoved_shut"] = idea, "", WO.sign(), WO.shut(p); p.pop("alive_brake", None); p.pop("after", None); p.pop("held_since", None)
    _close(p, f"none: given up: {why}", now); log(f"comic film {p['id']}: given up: {why}; what is paid is kept", "WARN", p["id"])
    key, title = f"comic_unmoved|{p['id']}", p.get("title") or p["id"]
    try:
        if not any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")):
            NT.send("slot_skipped", f"The film '{title}' is given up: {why}, though each of them was tried in every way there is. Everything paid for it is kept, and the next film goes on by itself. This one comes back by itself if its pictures can one day be moved in another way. Nothing for you to do.", episode=p["id"], dedupe_key=key)
    except Exception as x: log(f"the line about the film given up was not sent: {scrub(x)[:120]}", "WARN")
    _row_told(p)
    return {"ok": False, "why": f"given up: {why}", "id": p["id"]}

def _waited_out(p, why, now, own=False):
    """None = the film waits on; else it was given up (the run's record). own = the film's own stop stands in the way (Held), not the month's money."""
    from whatifs import paintalive as PA
    held = p.get("alive_held") if isinstance(p.get("alive_held"), dict) else {}
    if not own and str(held.get("why") or "-") in why and (since := parse_iso(held.get("since"))) and now - since >= dt.timedelta(hours=0 if p.get("alive_killed") else PA.HELD_MOST_H) and _voice_paid(p): return _lay_aside(p, why, now)      # it waits for a mend of its orders or its paintings, not for a day: the next film begins, this one keeps all it has
    from whatifs import ownfilm as OF
    if OF.stood_a_day(p, why, now): return _lay_aside(p, why, now)      # our own drawing broke: one day, then the next film begins
    if not _dry(p, now): return None
    if not own and _voice_paid(p):      # held, with one plain card: it stays the film in the making, so it is finished first (over its own stop no money ever comes: K30's rule below)
        from whatifs import flowplan as FP
        if _months_money(why): p.pop("held_since", None)      # the month's money returns: held, never laid aside for it
        elif (since := parse_iso(p.get("held_since"))) and now - since >= dt.timedelta(days=WAIT_D): return _lay_aside(p, why, now)      # K53: one film stops no other for good
        else: p["held_since"] = p.get("held_since") or iso(now)
        log(f"comic film {p['id']}: held: {WAIT_D} days with nothing new, the last wait: {scrub(why)[:200]}", "WARN", p["id"]); FP.tell_held(p, now, held=True); return None
    log(f"comic film {p['id']}: {WAIT_D} days with nothing new, the last wait: {scrub(why)[:200]}", "WARN", p["id"])
    from whatifs import steward as STW
    if why.startswith("money") or STW.account_fault(why) == "money":      # K30 4a: no new idea while the reason stands. A month's money returns; spent money counts against a film's own stop for good
        if not own: p["owed"] = True
        else:
            n = p["over_stop"] = int(p.get("over_stop") or 0) + 1
            if n >= 2: p["over"] = True      # its second wait over its own stop: the others go on, what is paid stays
            elif not (p.get("gave") or p.get("retold")): p["owed"] = "own"      # (a second try that its own limit cannot carry never holds the others)
    return _gone(p, f"it waited {WAIT_D} days and nothing new came (the last wait: {' '.join(scrub(why).split())[:120]})", now)      # JOB K22: he reads what only he can mend

def _dear(p, why, now):
    """A film with something paid is never given up for money (K22-12): it goes on at half price, then without a look of our own; does it fit neither way, it waits, one card names what is short,
    and what is paid is kept. A wait without end it is not (_waited_out)."""
    if gone := _waited_out(p, why, now, own=True): return gone
    f = p.setdefault("flags", {}); p["jobs"] -= 1
    if not (p.get("half_only") and p.get("ahead")): p["ahead"] = p["half_only"] = True
    elif not f.get("nosecond") and not p.get("verdict"): f["nosecond"] = True
    else:
        if not p.get("verdict"): f.pop("nosecond", None)      # it would not help: our own look is not given away for nothing
        p["after"] = iso(now + dt.timedelta(hours=REST_H)); p["holds"] = "money"
        _away(p, "money_stop", f"The comic film '{p['title']}' waits for money, what is paid for it is kept ({why[:220]}). It tries again each day.", now, at_once=True)
    _keep(p, now); return {"ok": False, "waits": why[:200], "why": why[:200], "id": p["id"]}

def _once_more(p, what):
    """A paid call of a killed job that was not kept and cannot be read for free: it is asked once more, inside the same stop. False = it was asked once more already."""
    key = f"{what}@{_of(p)}"
    if key in (p.get("asked_again") or ()):
        was, code = (p.get("broke") or ["", ""])[:2]      # broken by our own code and not by a kill: it waits aside for other code, which may ask once more, inside the same stop
        if was != what: return False
        if code == os.environ.get("GITHUB_SHA", ""): _aside(p, now_utc()); raise Waits(f"{OUR_WAIT} stands in {what}: it waits for the repair")
        p["broke"] = ["", ""]; _back_in(p); return True
    p.setdefault("asked_again", []).append(key); _back_in(p)
    log(f"comic film {p['id']}: the call {what} went out with a job that was killed and was not kept: it is asked once more", "WARN", p["id"]); return True

# ------------------------------------------------------------------ a paper the desk closed by hand (27 Dec 2026)
OWN = re.compile(r"\s*comic\s+(?!voices\b)([a-z][a-z0-9-]*)(?:\s+voices\s+(\d+(?:\.\d+)?)|\s+(file))?\s*", re.I)

def asked():
    """LONG_ALONE names a paper of the desk: "comic <name> voices <rupees>" = its voices alone, for so much at most; "comic <name>" = its film, from those voices on;
    "comic <name> file" = a finished film handed in by file, (name, None, "file"). (name, rupees or None); None = it names none.
    A value that speaks of voices and is none of these raises ValueError: it must never be read as "comic", a whole film."""
    t = str(S("LONG_ALONE") or ""); m = OWN.fullmatch(t)
    if not m or m[2] and not float(m[2]):
        if "voices" in t.lower(): raise ValueError("LONG_ALONE speaks of voices and is not of the form: comic <name> voices <rupees>")
        return None
    if m[3]: return m[1].lower(), None, "file"
    return m[1].lower(), float(m[2]) if m[2] else None

def one_named():
    """LONG_ALONE names one comic film of the desk's, to be made or its voices ("comic <name>", "comic <name> voices <rupees>"), never a finished file: what a start by hand may do while the pipeline runs (cli, --rehearse). Never raises."""
    try: a = asked()
    except ValueError: return False
    return bool(a) and len(a) == 2

def _file_asked():
    """LONG_ALONE is "comic <name> file": its <name>, else None. Reading only, and never raises."""
    try: a = asked()
    except ValueError: return None
    return a[0] if a and len(a) > 2 and a[2] == "file" else None

def own_paper(raw):
    """A paper of the desk as this road reads it: {"title", "lines", "paper"} and, where it is ready to be drawn, all the writer gives ("rows", "chapters" ...). Raises ValueError, which names the line and never says a word of it."""
    quiet(raw); from whatifs import breath as BRE
    if not isinstance(raw, dict) or not isinstance(raw.get("lines"), list) or not raw["lines"]: raise ValueError("it has no lines")
    for n, l in enumerate(raw["lines"], 1):
        if not isinstance(l, dict) or not isinstance(l.get("say"), str) or not l["say"].strip(): raise ValueError(f"line {n} says nothing")
        if not isinstance(l.get("who") or "", str): raise ValueError(f"line {n}: who speaks is not a name")
        if silence(l) is not None: continue
        if re.search(r"[\[\]<>{}*_]|^\s*SILENCE", l["say"]): raise ValueError(f"line {n} holds a mark that would be spoken")
        if (l.get("tone") or "") not in ("", *ST.TONES) and not BRE.felt(l["tone"]): raise ValueError(f"line {n}: its tone is none of ours")
    from whatifs import storysound as SS
    paper = dict(raw.get("paper") or {}); people = [dict(x) for x in paper.get("people") or raw.get("people") or []]; keys = {n.lower(): k for k, n in {**SS.CAST, **CAST_MORE}.items() if k in KINDS}
    for x in people:      # a voice by its own name or by its place in the cast; one that is none of ours would be given another in silence
        v = str(x.get("voice") or "").strip()
        if v and v.upper() not in KINDS and v.lower() not in keys: raise ValueError("a voice of its people is none of ours")
        if v: x["voice"] = v.upper() if v.upper() in KINDS else keys[v.lower()]
    if any(str(l.get("who") or "").lower() == "hero" for l in raw["lines"]) and not any(str(x.get("name") or "").lower() == "hero" for x in people): people.insert(0, {"name": "hero"})      # the first of the people is the hero (cast_voices)
    if any(l.get("voices") and not (isinstance(l["voices"], list) and set(map(str, l["voices"])) <= set(KINDS) and str(l.get("who") or "").strip()) for l in raw["lines"]): raise ValueError("the voices of a crowd's line are none of ours")
    paper["people"] = people; q = dict(raw, paper=paper)
    if raw.get("rows") and isinstance(raw["rows"], list):
        q.setdefault("drawer", "stage"); q.setdefault("rooms", [{"place": a, "set": b or a} for a, b in dict((r.get("place"), r.get("set")) for r in raw["rows"] if isinstance(r, dict)).items()])
    return q

CH_LEAST_S = 10.0      # YouTube shows chapters only when each lasts so long
def own_faults(q, clock=None, taken=()):
    """[(part, what is wrong)] of the parts the desk's paper brings, by the laws every film's parts meet, all at once: a broken one is named, never mended in silence. clock = the real voices'; before there are any, the estimate."""
    from whatifs import clickrules as CK, comicwrite as CW, publish as PUB, stagewrite as SW
    L, paper = q["lines"], q["paper"]; clock = clock or plan_clock(L); at = CK.starts(clock); cast = CW.cast(L, paper); F = []; add = lambda part, xs: F.extend((part, str(x)) for x in xs)
    add("pace", pace_faults(L))      # by the paper alone: a voice a little slower than the estimate holds no film that is paid
    title = q.get("title"); add("title", ["it has none"] if not isinstance(title, str) or not title.strip() else CK.title_faults(title, taken=taken) if CK.on() else [])
    use, two = q.get("use_take"), {str(i) for i, l in enumerate(L) if silence(l) is None and int(l.get("takes") or 1) > 1}
    if use: add("use_take", ["it is not of its form"] if not isinstance(use, dict) else [f"line {k}: no line spoken twice, or no take of it" for k, n in use.items() if k not in two or type(n) is not int or n not in (1, 2)])
    for part, most in (("desc", 4500), ("tags", 500)):
        t = q.get(part)
        if t is None: continue
        if not (isinstance(t, str) if part == "desc" else isinstance(t, list) and all(isinstance(x, str) and x.strip() for x in t)): add(part, ["it is not of its form"]); continue
        s = t if part == "desc" else ",".join(t)
        if len(s) > most: add(part, [f"{len(s)} letters, at most {most}"])
        if any(PUB.raw(x) for x in s.splitlines()) or re.search("[<>]", s): add(part, ["it holds a mark no text of ours may carry"])
    if ch := q.get("chapters"):
        if not isinstance(ch, list) or not all(isinstance(c, dict) and isinstance(c.get("name"), str) and c["name"].strip() and type(c.get("line")) is int and 0 <= c["line"] < len(L) for c in ch): add("chapters", ["they are not of their form"])
        else:
            add("chapters", CW.chapter_faults(L, ch, title or "")); t = [0.0] + [at[c["line"]] for c in ch[1:]] + [clock["words"][-1]["t1"]]
            add("chapters", [f"chapter {n + 1} lasts {b - a:.1f} s, at least {CH_LEAST_S:g}" for n, (a, b) in enumerate(zip(t, t[1:])) if b - a < CH_LEAST_S])
    if (o := q.get("cover_order")) and CK.on(): add("cover_order", [f"cover {k}: {f}" for k in "ab" for f in CK.order_faults((o if isinstance(o, dict) else {}).get(k), k, at, cast, title or "")])
    if R := q.get("rows"):
        try: add("rows", SW.hard_faults(R, L, cast - {"dog"}, q.get("rooms") or [], clock) + SW.off_why(R, L, clock))
        except Exception as x: add("rows", [f"they cannot be read ({type(x).__name__})"])
    return F

def _own_words(script, clock):
    """The words under the film and its tags, where the desk's paper brings them: as they stand, the chapters after them when they name no times themselves."""
    d, t = str(script.get("desc") or "").strip(), script.get("tags")
    if d and not re.search(r"(?m)^\s*\d+:\d\d\b", d): d += "\n\n" + "\n".join(f"{int(s // 60)}:{int(s % 60):02d} {n}" for s, n in chapters(script, clock))
    return {**({"desc": d} if d else {}), **({"tags": list(t)} if t else {})}

def second(lines): return [l for l in spoken_lines(lines) if int(l.get("takes") or 1) > 1]      # the lines the desk wants to hear twice
def chorus(lines): return [dict(l, who=f"{str(l['who']).strip()} {n}") for l in spoken_lines(lines) for n in range(2, len(l.get("voices") or []) + 1)]      # a crowd's line: its second voice, its third, each a take of its own
def letters_inr(lines, people=()):
    """What these lines cost once: their very letters with their tones, as they are sent and billed."""
    from whatifs import eleven as EL, storyvoice as SV
    return sum(len(EL.say(u)) + 1 for u, _s in SV._units(_story(lines, people))) / 1000.0 * EL.usd_1k(EL.model_id("v4")) * S("USD_INR", float) if lines else 0.0

def _voices_hold(p, now_, later, people):
    """THE STOP OF THE VOICES ALONE, before each piece: what is spent or out + this piece twice (the seller's bound: eleven.Purse asks each line once more alone at most) + the rest once <= the sum the desk named; and the month's own door."""
    from whatifs import governor as G
    n = 2 * letters_inr(now_, people); had, rest, most = _had(p["id"]), letters_inr(later, people), float(p["voices_most"])
    if had + n + rest > most + 1e-9: raise Held(f"money: Rs {had:.1f} are spent or out, this piece costs Rs {n:.1f} at most and the rest Rs {rest:.1f}; Rs {most:g} is the most")
    ok, why = G.extras_allowed(n + rest, kind="film", ref=p["id"])
    if not ok: raise Waits(f"money: {why}")

def _own(name): return next((d for r, d in papers() if d.get("desk") == name and not str(r.get("short_id") or "").strip()), None)
_said = lambda q: ST._sum(json.dumps([[(l.get("who") or "", l["say"], l.get("tone") or "") for l in q["lines"]], q["paper"]["people"]]))

def _own_due():
    """What the desk's own order asks for now: ("voices" | "film", its paper on tab Stories, as read), or None with the reason in the log. Reading only."""
    if _file_asked(): return "file", None, None
    try:
        name, most = asked(); raw = ST.paper_of(DESK, name)
        if raw is None: raise ValueError("no paper of that name lies on tab Stories")
        q = own_paper(raw); p = _own(name)
        if any(d.get("desk") == name for _r, d in papers()) and not p: raise ValueError("its film is closed already")
        if p and p.get("said") != _said(q): raise ValueError("its words were changed after they were spoken: a new name is a new paper")
        if most is not None:
            if p and p["step"] != "speaking": raise ValueError("its voices lie ready")
            if not p and (F := pace_faults(q["lines"])): raise ValueError(f"its pace is not that of the films that win, nothing is bought: {'; '.join(F[:6])}")
            return "voices", q, p
        if not p or p["step"] == "speaking": raise ValueError("its voices are not bought yet")
        if any(c["id"] != p["id"] for c in open_films()): raise ValueError("another film is in the making")
        return "film", q, p
    except ValueError as x: log(f"comic films: the desk's own paper: {scrub(x)[:200]}", "WARN"); return None

def _own_voices(q, p, now):
    """The voices alone: each piece kept before the next is paid, the lines the desk wants twice once more ("takes"), then the paper waits ("spoken"). What stops it closes nothing and tells nobody: the desk starts it again."""
    from whatifs import governor as G, storyvoice as SV
    name, most = asked(); had = {r.get("id") for r, _d in papers()}; fid = f"{MARK}{now:%Y%m%d%H%M%S}"
    while fid in had: fid += "1"
    p = p or {"id": fid, "idea": "", "desk": name, "title": q.get("title") or name, "next": "", "step": "speaking", "jobs": 0, "rounds": 0, "said": _said(q), **({"trial": 1} if q.get("trial") else {})}; p["voices_most"] = most; p["jobs"] += 1; _keep(p, now)
    wd = os.path.join(WORK, p["id"]); os.makedirs(wd, exist_ok=True); lines, people = q["lines"], q["paper"]["people"]; at = lambda n: os.path.join(wd, n)
    from whatifs import eleven as EL
    settle_people(q["paper"], lines, narrator(p, q["paper"]))      # after its words' sum (_said): the desk's paper itself is not changed
    try:
        have = SF._back(p, wd)
        if p.get("out") and p["out"] in have: _back_in(p)
        if p.get("out") and not _once_more(p, p["out"]): raise Held(f"a paid call ({p['out']}) went out with a job that was killed and was not kept: the desk looks at the books first")
        if not G.film_holds(p["id"], max(0.0, most - _had(p["id"]))): raise Waits("money: another job holds the last of this month's money")
        from whatifs import flagged as FG
        FG.again(p, q); v = speak(p, lines, wd, people, now=now, paper=q.get("paper") or {}); FG.again(p, q)
        twice, many = second(lines), chorus(lines)
        with EL.told_by(p.get("narrator") or ""): cast = _cast(lines, people, (q.get("paper") or {}) if p.get("hero_new") else None)
        from whatifs import filmmodels as FMD
        if (twice or many) and FMD.voice_gone(p.get("voice_model")): log(f"comic film {p['id']}: the model that spoke it has ended: it keeps its one telling, without second takes and without a crowd's other voices", "WARN", p["id"]); twice = many = []
        for n, xs, after, of in (("takes", twice, many, [i for i, l in enumerate(lines) if any(l is x for x in twice)]), ("chorus", many, [], [i for i, l in enumerate(lines) for _x in chorus([l])])):
            if not xs or n in have: continue
            _voices_hold(p, xs, after, people); _sent(p, n)
            from whatifs import looks as LK
            with EL.told_by(p.get("narrator") or ""), _more_voices(), LK.voice_pinned(p.get("voice_model")): t = SV.speak(dict(_story(xs, people, cast, q.get("paper") or {}, p.get("lift"), p.get("kid")), power=p.get("swagger"), uneven=bool(p.get("uneven")), plain=bool(p.get("plain"))), p["id"], at(f"{n}_wd"))
            os.replace(t["wav"], at(f"{n}.wav"))
            with open(at(f"{n}.json"), "w", encoding="utf-8", newline="\n") as f: json.dump({"lines": of, "seconds": t["seconds"], "units": t["timeline"]["units"]}, f)
            SF._store(p, n, wd, [f"{n}.wav", f"{n}.json"]); _back_in(p)
        if many:
            import soundfile as sf
            (x, rate), (tx, trate) = (sf.read(at(f), dtype="float32") for f in ("voice.wav", "chorus.wav"))
            with open(at("chorus.json"), encoding="utf-8") as f: sf.write(at("voice.wav"), lay_over(v, x, rate, json.load(f), tx, trate), rate)
        for n, x in (("voice.json", v), ("script.json", q)):
            with open(at(n), "w", encoding="utf-8", newline="\n") as f: json.dump(x, f)
        SF._store(p, "script", wd, ["script.json"]); SF._store(p, "voice", wd, ["voice.wav", "voice.json"])
    except (Held, Waits) as x: log(f"comic film {p['id']}: its voices stop here: {scrub(x)[:200]}", "WARN", p["id"]); _keep(p, now); return {"ok": False, "why": str(x), "id": p["id"]}
    finally: G.film_over()
    p.update(step="spoken", seconds=v["seconds"], silent=round(sum(silence(l) or 0.0 for l in lines), 2)); _keep(p, now)
    log(f"comic film {p['id']}: its voices are kept: {len(spoken_lines(lines))} lines and {len(twice) + len(many)} once more, {v['seconds']:.1f} s, Rs {_spent(p['id']):.1f} of Rs {most:g}", "INFO", p["id"])
    return {"ok": True, "did": "voices", "id": p["id"]}

CHORUS_AT_S = (0.06, 0.13, 0.1, 0.15)      # how long after the first voice of a crowd's line each other one begins
def lay_over(v, x, rate, t, tx, trate):
    """The film's voice with a crowd's other voices laid over its line, each as loud as the first and a little later. No word of the clock moves; what lasts longer than the line runs into the silence after it."""
    import numpy as np
    if trate != rate: raise Held("the crowd's voices are of another sample rate")
    first = np.array(x, np.float32); x = first.copy(); seen = {}; at = lambda s: max(0, int(round(s * rate))); loud = lambda y: float(np.sqrt(np.mean(np.square(y, dtype=np.float64)))) if len(y) else 0.0
    for i, u in zip(t["lines"], t["units"]):
        o = next(o for o in v["units"] if o["line"] == i); n = seen[i] = seen.get(i, -1) + 1; y = tx[at(u["start"]):at(u["end"])]; a = at(o["start"] + CHORUS_AT_S[n % len(CHORUS_AT_S)])
        y = y[:max(0, len(x) - a)] * min(4.0, loud(first[at(o["start"]):at(o["end"])]) / max(1e-6, loud(y))); x[a:a + len(y)] += y
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * np.float32(0.99 / peak) if peak > 0.99 else x

TAKE_LEAD_S, TAKE_TAIL_S, TAKE_FADE_S = 0.05, 0.15, 0.005      # what goes in with a take before its first and after its last word (the breath, the end of the sound), never into another voice; its two ends are faded
TAKE_PAUSE_S = 0.35             # the pause after such a line is never made shorter than this
def take_in(v, x, rate, t, tx, trate, use):
    """The film's voice with the takes the desk named: (voice, wave, {line: why it keeps its first take}). v, x = the voice and its sound, t, tx = the lines spoken once more and theirs, use = {line: 1 or 2}.
    The piece of sound changes, as loud as the one it stands for (the two were levelled apart); its words take its own times. The pause after it grows or shrinks by the difference (never under TAKE_PAUSE_S), so every later
    line stays on its second; only what no pause can take moves all that comes after. What was given is not touched."""
    import numpy as np
    v = json.loads(json.dumps(v)); U, T, miss = v["units"], t.get("units") or [], {}; mine = dict(zip(t["lines"], range(len(T)))) if len(T) == len(t.get("lines") or []) else {}
    heard = lambda us: [u for u in us if any(w["w"] for w in u["words"])]
    def rooms(us, k, end):      # the silence before and after a line, up to the voices beside it
        return us[k]["start"] - max((u["end"] for u in heard(us[:k])), default=0.0), min((u["start"] for u in heard(us[k + 1:])), default=end) - us[k]["end"]
    for i in sorted(i for i, n in use.items() if n == 2):
        k = next((k for k, u in enumerate(U) if u["line"] == i and heard([u])), None); j = mine.get(i)
        if k is None or j is None: miss[i] = "no second take of it is kept"; continue
        u, n = U[k], T[j]; ws = n["words"]; edges = [n["start"], *(s for w in ws for s in (w["s"], w["e"])), n["end"]]
        if trate != rate: miss[i] = "the second take is of another sample rate"; continue
        if len(ws) != len(u["words"]) or any(b < a - 0.002 for a, b in zip(edges, edges[1:])) or n["end"] - n["start"] < 0.05: miss[i] = "the words of the second take have no times to go by"; continue
        if n["end"] > len(tx) / rate + 0.01: miss[i] = "the sound of the second take ends too early"; continue
        gaps = list(zip(rooms(U, k, len(x) / rate), rooms(T, j, len(tx) / rate)))
        if min(gaps[0][0], gaps[1][0]) < -0.002: miss[i] = "another voice speaks into it"; continue
        a, b = (max(0.0, min(most, *g)) for most, g in zip((TAKE_LEAD_S, TAKE_TAIL_S), gaps)); at = lambda s: max(0, int(round(s * rate)))
        loud = lambda y, o: float(np.sqrt(np.mean(np.square(y[at(o["start"]):at(o["end"])], dtype=np.float64)))) if at(o["end"]) > at(o["start"]) else 0.0
        old, got = loud(x, u), loud(tx, n); new = np.array(tx[at(n["start"] - a):at(n["end"] + b)], np.float32)
        if got < 1e-4 or old < 1e-4: miss[i] = "one of its takes holds no sound"; continue
        new *= np.float32(min(old / got, max(0.9, float(np.abs(x).max())) / max(1e-6, float(np.abs(new).max())))); f = min(len(new) // 2, at(TAKE_FADE_S)); ramp = np.linspace(0.0, 1.0, f, dtype=np.float32)
        if f: new[:f] *= ramp; new[-f:] *= ramp[::-1]
        lo, hi = at(u["start"] - a), at(u["end"] + b); d = (len(new) - (hi - lo)) / rate; go = u["start"] - n["start"]
        free = max(0.0, min((u2["start"] for u2 in U[k + 1:]), default=len(x) / rate) - u["end"] - TAKE_PAUSE_S); eat = min(d, free) if d > 0 else d      # the pause after it gives or takes the difference: a scene drawn to its seconds keeps them
        x = np.concatenate([x[:lo], new, np.zeros(at(-eat), np.float32), x[hi + at(eat):]]); d -= eat
        U[k] = dict(u, end=round(n["end"] + go, 3), words=[dict(o, s=round(w["s"] + go, 3), e=round(w["e"] + go, 3)) for o, w in zip(u["words"], ws)])
        for m in range(k + 1, len(U)): U[m] = dict(U[m], start=round(U[m]["start"] + d, 3), end=round(U[m]["end"] + d, 3), words=[dict(w, s=round(w["s"] + d, 3), e=round(w["e"] + d, 3)) for w in U[m]["words"]])
        v["seconds"] = round(v["seconds"] + d, 3)
    if len(miss) < sum(n == 2 for n in use.values()): v["clock"] = clock_of(U)
    return v, x, miss

def voice_of(x, rate):
    """Job 117 lesson 3: (median pitch in Hz, median brightness in Hz) of a spoken piece of sound, numpy alone: pitch by the autocorrelation of 40 ms frames (70 to 400 Hz, voiced frames only), brightness by the spectral centre. None = too little voice."""
    import numpy as np
    x = np.asarray(x, np.float64); x = x.mean(1) if x.ndim > 1 else x; n = int(0.04 * rate); hop = n // 2
    if len(x) < 2 * n: return None
    top = float(np.max(np.abs(x))); P, B = [], []; lo, hi = int(rate / 400), int(rate / 70); win = np.hanning(n); f = np.fft.rfftfreq(n, 1 / rate)
    for a in range(0, len(x) - n, hop):
        fr = x[a:a + n] * win
        if float(np.max(np.abs(fr))) < 0.1 * top: continue
        sp = np.abs(np.fft.rfft(fr)); B.append(float((sp * f).sum() / max(sp.sum(), 1e-12)))
        ac = np.fft.irfft(np.abs(np.fft.rfft(fr, 2 * n)) ** 2)[:n]
        if ac[0] <= 0 or hi >= n: continue
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] / ac[0] > 0.45: P.append(rate / k)
    return (float(np.median(P)), float(np.median(B))) if len(P) >= 3 and B else None


def far_off(feats):
    """Job 117 lesson 3 (pure): {line: distance} of the lines far off their own speaker: feats = {line: (speaker, (pitch, brightness))}. The distance is robust (median and the median distance of the speaker's lines, in spreads); a speaker with fewer than VOICE_LEAST_LINES lines is not judged."""
    import numpy as np
    by = {}
    for i, (who, f) in feats.items():
        if f: by.setdefault(who, []).append((i, f))
    out = {}
    for who, xs in by.items():
        if len(xs) < VOICE_LEAST_LINES: continue
        p = np.log2([f[0] for _i, f in xs]); b = np.array([f[1] for _i, f in xs])
        mp, mb = np.median(p), np.median(b); sp = max(1.4826 * np.median(np.abs(p - mp)), VOICE_FLOOR[0]); sb = max(1.4826 * np.median(np.abs(b - mb)), VOICE_FLOOR[1] * mb)
        for k, (i, _f) in enumerate(xs):
            d = max(abs(p[k] - mp) / sp, abs(b[k] - mb) / sb)
            if d > VOICE_FAR: out[i] = round(float(d), 2)
    return out


def distance(f, feats, who):
    """How far one piece of voice (pitch, brightness) stands from a speaker's own lines (feats as far_off), in the same spreads; None = no measure."""
    import numpy as np
    xs = [g for w, g in feats.values() if w == who and g]
    if not f or len(xs) < VOICE_LEAST_LINES: return None
    p = np.log2([g[0] for g in xs]); b = np.array([g[1] for g in xs]); mp, mb = np.median(p), np.median(b)
    sp = max(1.4826 * np.median(np.abs(p - mp)), VOICE_FLOOR[0]); sb = max(1.4826 * np.median(np.abs(b - mb)), VOICE_FLOOR[1] * mb)
    return float(max(abs(np.log2(f[0]) - mp) / sp, abs(f[1] - mb) / sb))


def one_voice(v, x, rate, t, tx, trate, lines, use, fid=""):
    """Job 117 lesson 3: after the takes are home, every speaker sounds like one person: each line's median pitch and brightness against its own speaker's; a line far off is told in its other take where that
    take is already paid for and nearer (use gets {line: 2}); otherwise it stays and is named in the log. Never a new purchase; a line the desk chose a take for is not touched. Returns the new use."""
    at = lambda s: max(0, int(round(s * rate)))
    who = lambda i: str((lines[i] if 0 <= i < len(lines) and isinstance(lines[i], dict) else {}).get("who") or "")
    feats = {}
    for u in v.get("units") or []:
        i = u.get("line")
        if isinstance(i, int) and i not in feats and any(w.get("w") for w in u.get("words") or []): feats[i] = (who(i), voice_of(x[at(u["start"]):at(u["end"])], rate))
    far, use = far_off(feats), dict(use)
    if not far: return use
    seconds = dict(zip((t or {}).get("lines") or [], (t or {}).get("units") or []))
    for i, d in sorted(far.items()):
        if i in use: continue
        n = seconds.get(i); g = voice_of(tx[int(round(n["start"] * trate)):int(round(n["end"] * trate))], trate) if n is not None and tx is not None and trate == rate else None
        e = distance(g, {k: f for k, f in feats.items() if k != i}, who(i)) if g else None
        if e is not None and e < d and e <= VOICE_FAR: use[i] = 2; log(f"comic film {fid}: line {i} stood {d:g} spreads off {who(i)}'s own voice: its second take ({e:.1f}) is told", "INFO", fid)
        else: log(f"comic film {fid}: line {i} stands {d:g} spreads off {who(i)}'s own voice and no nearer take is paid for: it stays", "WARN", fid)
    return use


def _used(q, p, wd):
    """The kept voice as the desk wants it (its paper's "use_take": {"51": 2}, the lines counted from 0 as in the paper): (voice, its new sound or None, rate). Buys nothing; what cannot be used leaves the first take and says so in the log."""
    import soundfile as sf
    at = lambda n: os.path.join(wd, n)
    with open(at("voice.json"), encoding="utf-8") as f: v = json.load(f)
    use = {int(k): n for k, n in (q.get("use_take") or {}).items()}
    if S("ONE_VOICE_ON", bool) and os.path.exists(at("voice.wav")):      # job 117 lesson 3: a line far off its own speaker is told in its other paid take, if that one is nearer
        try:
            x, rate = sf.read(at("voice.wav"), dtype="float32"); t, tx, trate = {}, None, rate
            if os.path.exists(at("takes.json")) and os.path.exists(at("takes.wav")):
                tx, trate = sf.read(at("takes.wav"), dtype="float32")
                with open(at("takes.json"), encoding="utf-8") as f: t = json.load(f)
            use = one_voice(v, x, rate, t, tx, trate, q.get("lines") or [], use, p["id"])
        except Exception as e: log(f"comic film {p['id']}: its speakers were not measured ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    if 2 not in use.values(): return v, None, 0
    try:
        x, rate = sf.read(at("voice.wav"), dtype="float32"); tx, trate = sf.read(at("takes.wav"), dtype="float32")
        with open(at("takes.json"), encoding="utf-8") as f: t = json.load(f)
        got, y, miss = take_in(v, x, rate, t, tx, trate, use)
    except Exception as e: got, y, miss = v, None, {i: f"its second take could not be read ({type(e).__name__})" for i, n in use.items() if n == 2}
    for i, why in miss.items(): log(f"comic film {p['id']}: line {i} keeps its first take: {why}", "WARN", p["id"])
    if went := [i for i, n in use.items() if n == 2 and i not in miss]: log(f"comic film {p['id']}: line {', '.join(map(str, sorted(went)))} in the second take, the film is {got['seconds'] - v['seconds']:+.2f} s", "INFO", p["id"])
    return (got, y, rate) if went else (v, None, 0)

def _own_film(q, p, now):
    """The desk's paper takes the place of the words alone and the film goes on as any other, from its paid voices; the parts it lacks are made as for any film. "" = it goes on; else why nothing starts: each broken part and
    the number in it, never its words (the log is public; tools/paper_rows.py shows the desk all of it)."""
    if p["step"] != "spoken": return ""
    wd = os.path.join(WORK, p["id"]); os.makedirs(wd, exist_ok=True); SF._back(p, wd)
    if F := [x for x in own_faults(q) if x[0] == "use_take"]: v, wave = None, None      # which take of which line is not said: nothing to go by
    else: v, wave, rate = _used(q, p, wd)
    if F := F or own_faults(q, v["clock"], [r.get("title") for r in store().rows("Specials")]):
        by = {}
        for part, f in F: by.setdefault(part, []).append((re.match(r"(?:row|chapter|cover|line) \w+|", f)[0]))
        why = "; ".join(f"{k} ({', '.join(dict.fromkeys(x for x in v if x)) or len(v)})" for k, v in by.items())
        log(f"comic film {p['id']}: the desk's paper breaks laws of the code, nothing starts: {why[:600]}", "WARN", p["id"]); return f"the desk's paper breaks laws of the code: {why}"
    from whatifs import kit3d as KT
    if not q.get("rows") and KT.brought(p, q):      # drawn by our own 3D kit after its own paper: no shots are written for it; one plain row a line by code, as a told film's
        from whatifs import stagewrite as SW
        rooms = q.get("rooms") or [{"place": x, "set": x if x in SW.SR.catalogue() else "square", "far": True} for x in dict.fromkeys(str(l.get("place") or "road") for l in q["lines"])]; q = dict(q, rooms=rooms, rows=[SW.stand_in(i, 0, q["lines"], rooms) for i in range(len(q["lines"]))], rows_by_code=True, drawer="stage")
    title = q["title"].strip(); plan = dict({"title": title}, **{k: q.get(k) or "" for k in ("wish", "engine", "palette", "opening", "ending")}); miss = [k for k in ("rows", "chapters") if not q.get(k)]
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(dict(q, plan=plan), f)
    if wave is not None:
        import soundfile as sf
        sf.write(os.path.join(wd, "voice.wav"), wave, rate)
        with open(os.path.join(wd, "voice.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(v, f)
        SF._store(p, "voice", wd, ["voice.wav", "voice.json"])
    SF._store(p, "script", wd, ["script.json"]); p.update(step="voice", seconds=v["seconds"], begun=iso(now), title=title, plan=plan, **({"unwritten": miss} if miss else {})); p.pop("voices_most", None); _keep(p, now); return ""


# ------------------------------------------------------------------ a finished film handed in by file ("comic <name> file")
def _handed_at(v, now):
    """The hour in a handed-in film's json (UTC), as iso, only while it is still ahead; else "" (it goes up private)."""
    if not v: return ""
    t = parse_iso(v)
    if t is None:
        try:
            t = dt.datetime.fromisoformat(str(v).strip().replace("Z", "+00:00"))
            if t.tzinfo is None: t = t.replace(tzinfo=dt.timezone.utc)
        except Exception:
            return ""
    return iso(t) if t > now else ""

def _handed_words(d):
    """(title, description, tags, seconds) of a handed-in film's json, as the hand-in checks them, else None. Never a word of them is logged."""
    if not isinstance(d, dict): return None
    title, desc, tags = d.get("title"), d.get("description", "") or "", d.get("tags") or []
    if not isinstance(title, str) or not title.strip() or not 1 <= len(title) <= 100: return None
    if not isinstance(desc, str) or len(desc) >= 5000: return None
    if isinstance(tags, str): tags = [tags]
    if not isinstance(tags, (list, tuple)) or not all(isinstance(x, str) for x in tags): return None
    if any("<" in w or ">" in w for w in [title, desc, *tags]): return None
    try: sec = float(d.get("seconds") or 0)
    except (TypeError, ValueError): sec = 0.0
    return title, desc, list(tags), sec if sec == sec and 0 <= sec < float("inf") else 0.0

def _in_drive(name):
    """The Drive id of a file of that name (newest first), or ""."""
    from whatifs import storymask as MASK
    try: ids = MASK._in_store(name) or []
    except Exception: return ""
    return str(ids[0]) if ids else ""

def _send_handed(name, now):
    """LONG_ALONE "comic <name> file": the handed-in film film_<name>.* in Drive gets its row on tab Specials
    (kind and format of a comic film, its file, sec and title) and goes up by send(), once. Nothing is written,
    voiced, drawn or bought, and no check of our own films holds it: whoever handed it in has judged it."""
    from whatifs import publish as PUB, release as REL
    now = now or now_utc()
    mp4_id, json_id = _in_drive(f"film_{name}.mp4"), _in_drive(f"film_{name}.json")
    if not mp4_id or not json_id:
        log(f"comic films: the handed-in film {name} is not in Drive: nothing is sent", "WARN"); return {"ok": False, "why": "its handed-in film is not in Drive", "did": "file"}
    jpg_id, srt_id = _in_drive(f"film_{name}.jpg"), _in_drive(f"film_{name}.srt")
    wd = os.path.join(WORK, f"handed_{name}"); os.makedirs(wd, exist_ok=True)
    try:
        PUB.drive_download(json_id, os.path.join(wd, "film.json"))
        with open(os.path.join(wd, "film.json"), encoding="utf-8") as f: words = json.load(f)
    except Exception as x:
        log(f"comic films: the handed-in film {name} could not be read: {type(x).__name__}", "WARN"); return {"ok": False, "why": "its handed-in film could not be read", "did": "file"}
    if (got := _handed_words(words)) is None:
        log(f"comic films: the handed-in film {name} does not pass the hand-in checks: nothing is sent", "WARN"); return {"ok": False, "why": "its handed-in words do not pass", "did": "file"}
    title, desc, tags, sec = got; at = _handed_at(words.get("public_at"), now)
    hf = {"name": name, "desc": desc, "tags": tags, "at": at, "sec": sec,
          "srt": f"drive:{srt_id}" if srt_id else "", "cover": f"drive:{jpg_id}" if jpg_id else ""}
    row = next((r for r in store().rows("Specials") if r.get("slate") == f"handed:{name}"), None)
    if row and str(row.get("yt_id") or "").strip():
        log(f"comic film {row['id']}: handed in finished and on YouTube already: it is not sent again", "INFO", row["id"])
        return {"ok": True, "did": "file", "id": row["id"], "yt_id": row["yt_id"], "sent": row.get("status") or ""}
    if not row:
        fid = f"{MARK}{now:%Y%m%d%H%M%S}"; had = {str(r.get("id")) for r in store().rows("Specials")}
        while fid in had: fid += "1"
        wd = os.path.join(WORK, fid); os.makedirs(wd, exist_ok=True)
        try:
            PUB.drive_download(mp4_id, os.path.join(wd, f"{fid}.mp4")); sha = REL.sha(os.path.join(wd, f"{fid}.mp4"))
        except Exception as x:
            log(f"comic film {fid}: its handed-in film could not be read from Drive: {type(x).__name__}", "WARN", fid); return {"ok": False, "why": "its handed-in film could not be read", "did": "file", "id": fid}
        if not sha:
            log(f"comic film {fid}: its handed-in film could not be read from Drive", "WARN", fid); return {"ok": False, "why": "its handed-in film could not be read", "did": "file", "id": fid}
        row = {"ts": iso(now), "id": fid, "kind": KIND, "format": FORMAT, "title": title, "status": "HANDED",
               "file": f"drive:{mp4_id}", "cover": hf["cover"], "sec": sec, "sha": sha, "made": iso(now),
               "slate": f"handed:{name}", "yt_id": ""}
        store().append("Specials", [row])
    fid = row["id"]; _try(fid, dict(_tried(fid), handfile=hf), now)
    log(f"comic film {fid}: handed in finished: it was not written, voiced or drawn here, and no check of our own films holds it", "INFO", fid)
    sent = send(row, not at, now)
    return {"ok": bool(sent.get("yt_id")), "did": "file", "id": fid, "yt_id": sent.get("yt_id") or "", "sent": sent.get("status") or ""}


def by_hand():
    """LONG_ALONE begins with "comic": the desk asks for one comic film by hand (the start by hand of special.yml), put up private."""
    return str(S("LONG_ALONE") or "").strip().lower().startswith("comic")

def due(now=None, hand=False):
    """What a job of the comic films would do now: "send" a passed film, "film" (begin or go on), "" = nothing. Reading only. Without COMIC_ON only by hand.
    While YouTube refuses our channel (publicdoor.youtube_refuses) no film is begun, gone on with or sent."""
    now = now or now_utc()
    if not (S("COMIC_ON", bool) or (hand and by_hand())): return ""
    if hand and _owned(): return (_own_due() or ("",))[0]
    if _file_asked(): return "file"
    what = _due(now)
    from whatifs import publicdoor as DOOR
    return "" if what and DOOR.youtube_refuses() else what

def _owned():
    """Does LONG_ALONE speak of a paper of the desk (or of voices, rightly or not)?"""
    try: return bool(asked())
    except ValueError as x: log(f"comic films: {x}: nothing is started", "WARN"); return True

def _due(now):
    if unsent(now): return "send" if _home() else ""      # held for the channel's mark: no job for it, and no other film beside it
    return _film_due(now)

def passed_since(fid):
    """Since when has this film stood passed? The first of its newest unbroken row of passes: a second pass of the same film does not start its wait anew. None = it is not passed."""
    from whatifs import publicdoor as DOOR
    t = None
    for x in reversed(DOOR._rows(fid, DOOR.VERDICT)):
        if str(x.get("status") or "").strip().lower() not in ("pass", DOOR.COVERED): break
        t = parse_iso(x.get("ts")) or t
    return t

def _day_over(row, now):
    from whatifs import release as REL
    t = passed_since(row["id"]); return bool(t and now - t >= dt.timedelta(hours=REL.PHONE_WAIT_H))

def _holds_no_other(row, now):
    """K53: a passed film that could not be sent holds no other film up: each job still tries it first, and then goes on with the film work. While a person may be asked to put it up (cell POST_BY_HAND_ON) that begins
    release.PHONE_WAIT_H after its pass; with the cell FALSE nobody is waited for, and it begins at once (1 Jan 2027)."""
    from whatifs import handback as HB
    return not HB.asked() or _day_over(row, now)

def _stuck_told(row):
    """One line, once a film, for a passed film that stays on its road so long; while a card for his phone goes out beside it (release.by_phone) that card says it."""
    from whatifs import handback as HB, notify as NT
    key = f"comic_late|{row['id']}"
    if HB.asked() or any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return
    NT.send("slot_skipped", f"The long film '{row['title']}' is made and passed, but it could not be sent to YouTube for more than a day. Every job tries it again by itself, and the other films go on. Nothing for you to do.", episode=row["id"], dedupe_key=key)

def _send_waiting(now, private):
    """The passed films that wait for their upload: the first one, and where that one is stuck (_holds_no_other) the next one too, each tried once in this job. -> (the row last tried, what its send said, True = every one is stuck:
    the film work goes on)."""
    tried = []; out = (None, {}, False); free = False      # the hours for a person are waited once: a second film that cannot be sent does not begin them again
    while (u := unsent(now, tried)) is not None:
        tried.append(str(u["id"])); late = _day_over(u, now); free = free or _holds_no_other(u, now)
        try: r = send(u, private or any(d["id"] == u["id"] and stays_private(d) for _r, d in papers()), now)      # send asks the film's paper too
        except GoogleSignInDead: raise
        except Exception as x:
            if not late: raise
            log(f"comic film {u['id']}: it could not be sent, the other films go on: {type(x).__name__}: {scrub(x)[:160]}", "WARN", u["id"])
            r = {"status": next((x.get("status") for x in store().rows("Specials") if str(x.get("id")) == str(u["id"])), u.get("status"))}
        stuck = not r.get("yt_id") and r.get("status") == u.get("status") and r.get("status") != SENDING and free; out = (u, r, stuck)
        if not stuck: return out
        if late: _stuck_told(u)
    return out

def _film_due(now):
    if runnable(now): return "film"
    if not may_begin(now): return ""
    if _owed(): return "film" if room(now) else ""
    if _budget_blocked(now): return ""
    if S("PREFLIGHT_MAIL_DAY") == now.strftime("%Y-%m-%d"): return ""      # today's check before a film failed (_unsound): no machine is started for it again before tomorrow
    if _torn_row(): return "film" if _again_due(now) else ""      # drawn again for nothing: it asks for no new place in the week
    return "film" if (_again_due(now) or _line() or _ready() or _ordered() or ([x for x in ideas(now) if not x[1].get("laid")] and not _refused_row(now))) and room(now) else ""

def _alive(r):
    """Does this paper count as a film begun: in the making, or made. One given up does not."""
    return str(r.get("short_id") or "").strip().split(":")[0] in ("", "made") and _js(r).get("step") not in AHEAD_STEPS

def begun(now):
    """How many comic films of this calendar month (UTC) count: their papers, alive or made; one a person made takes no place (handfilm)."""
    return sum(1 for r, d in papers() if _alive(r) and not d.get("by_person") and not d.get("trial") and (t := parse_iso(d.get("begun") or r.get("ts"))) and (t.year, t.month) == (now.year, now.month))

def week_most(now):
    """So many films may be begun in 7 days: COMIC_WEEK_THEN only when the last three finished films passed every look at once (no mend round, not drawn again) and none that did not finished in the last 7 days.
    A film given up over its movement (_given_up) was never looked at: it neither passed nor failed, and two of them in a row hold the next ones by themselves (_brake_row). A film a person made says nothing of the pipeline's looks."""
    done = sorted(((parse_iso(d.get("closed")) or parse_iso(r.get("ts")), _alive(r) and not d.get("rounds") and not d.get("again")) for r, d in papers() if not d.get("by_person") and not d.get("trial") and str(r.get("short_id") or "").split(":")[0] in ("made", "none") and not d.get("unmoved")), key=lambda x: x[0])
    fast = len(done) >= 3 and all(ok for _t, ok in done[-3:]) and all(ok for t, ok in done if now - t < dt.timedelta(days=7))
    return S("COMIC_WEEK_THEN", int) if fast else S("COMIC_WEEK_FIRST", int)

LAST_PLACE_DAY = 25      # Job 98: from this day of the month any film may take the month's last place

def _first_next(now):
    """Job 98: may what would be begun now (begin, in its order) take the month's last place before the 25th? A hit's next part, or a film that is paid for already and only waited."""
    try:
        if _owed() or _again_due(now) or _hit_next(): return True
        if _line() or any(not old_paper(d) for d in _ready()): return False      # Job 105: a paper begin() gives back is passed over, as begin() does
        if d := next((d for d in _ordered() if not old_paper(d)), None): return bool(d.get("first"))
        w = [x for x in ideas(now) if not x[1].get("laid")]; return bool(w and w[0][1].get("first"))
    except Exception as x: log(f"comic films: whether a hit's next part is next was not read: {scrub(x)[:120]}", "WARN"); return False

def above(now):
    """Job 98: 1 while a hit's next part was begun above this month's number and is alive or made: money is kept for it as for every other film."""
    return int(any(d.get("above") and _alive(r) and (t := parse_iso(d.get("begun") or r.get("ts"))) and (t.year, t.month) == (now.year, now.month) for r, d in papers()))

def room(now):
    """May one more film be begun: inside the month's count and the week's pace, and not while the money used is ahead of the days (facts.held). One given up frees its place in the week; two given up in a row do not: whatever refuses them may refuse every film, and each is paid."""
    from whatifs import facts as FCT, governor as G
    P = [x for x in papers() if not x[1].get("trial") and not (x[1].get("alive_killed") and str(x[0].get("short_id") or "").startswith("none"))]      # a film a killed job stopped holds nobody's place: it is no film that was refused
    done = sorted(((parse_iso(d.get("closed")) or parse_iso(r.get("ts")) or now, str(r.get("short_id")).startswith("none")) for r, d in P if str(r.get("short_id") or "").split(":")[0] in ("made", "none")), key=lambda x: x[0])
    row = len(done) > 1 and all(no for _t, no in done[-2:])
    week = sum(1 for r, d in P if (_alive(r) or row and str(r.get("short_id") or "").startswith("none")) and (t := parse_iso(d.get("begun") or r.get("ts"))) and now - t < dt.timedelta(days=7))
    from whatifs import paintalive as PA
    if _brake_row(P, now) and any(d.get("step") not in AHEAD_STEPS and not str(r.get("short_id") or "").startswith(("refused", "gaveway", "anew", "broken")) and (t := parse_iso(d.get("begun") or r.get("ts"))) and now - t < dt.timedelta(days=7) for r, d in P): return False
    if begun(now) >= G.comic_month(now) > 0:      # Job 98: in a full month ONE film more, a hit's next part, where the money carries it: the number is no ceiling for it, the money is
        if _owed() or _again_due(now) or not _first_next(now) or any(d.get("above") and (t := parse_iso(d.get("begun") or r.get("ts"))) and (t.year, t.month) == (now.year, now.month) for r, d in P): return False
        return week < week_most(now) and not FCT.held(now) and not _full_by_hand() and not _voice_rest(now) and (not S("PAINTED_ON", bool) or PA.affordable()) and G.one_more_film(now) and not _our_stop(now)
    if begun(now) == G.comic_month(now) - 1 > 0 and now.day < LAST_PLACE_DAY and not _first_next(now): return False      # Job 98: until the 25th the month's last place is kept for a hit's next part (Job 105: not a month's only place)
    return begun(now) < G.comic_month(now) and week < week_most(now) and not FCT.held(now) and not _full_by_hand() and not _voice_rest(now) and (not S("PAINTED_ON", bool) or PA.affordable()) and (not G.long_first() or G.films_now(now) > len(open_films())) and not _our_stop(now)      # those in the making are among the films still owed; never one the money, fal's purse and the machine cannot carry whole

def run(now=None, hand=False):
    """One job of the comic films. hand = started by hand (LONG_ALONE "comic..."): its film goes up private. Never raises."""
    now = now or now_utc(); private = hand or not S("COMIC_ON", bool)
    if hand: SF._BY_HAND.clear(); SF._BY_HAND.add(1)
    try:
        try: SF.sweep_old(now)
        except Exception as x: log(f"old picture files were not cleaned up: {scrub(x)[:120]}", "WARN")
        what = due(now, hand)
        if what == "file": return _send_handed(_file_asked(), now)
        if what and hand and _owned():
            w, q, p = _own_due()
            if w == "voices": return _own_voices(q, p, now)
            if why := _own_film(q, p, now): return {"ok": False, "why": why, "id": p["id"]}
        if what == "send":
            from whatifs import shorts2 as SH
            _u, r, stuck = _send_waiting(now, private)
            if stuck and _film_due(now): return _film(now, private)      # K53: each was tried; they hold no film up
            return {"ok": bool(r.get("yt_id")) or r.get("status") == SH.HAND_WAITS, "did": what, "id": r.get("yt_id") or ""}
        if what == "film":
            t0 = time.monotonic(); got = _round(now, private)
            if not private and not got.get("why"): line_ahead(now + dt.timedelta(seconds=time.monotonic() - t0))      # the film rests or is made: what is left of this job makes a part of the next ones
            return got
        _shut_card()
    except GoogleSignInDead: raise
    except Exception as x: _swallowed(our_fault(x)); log(f"comic films: the job broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200]}
    return {"ok": False, "skipped": "nothing is due"}

def _shut_card():
    """Nothing is due and the film machine takes nothing (paintalive._closed): no painted film is begun, and the only other card hangs on a film's own clip order. One card a month. Where a bought maker of MOVERS carries the films meanwhile, only a key is told: that is his alone to mend."""
    from whatifs import freemotion as FM, movers as MV, notify as NT, paintalive as PA
    if not (S("COMIC_ON", bool) and S("PAINTED_ON", bool) and PA.on() and PA.ready()) or not MV.machine_needed(): return
    key = f"comic_machine|{FM.month()}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")) or not PA._closed(): return      # answered or not: said this month
    why = (FM._rows() or [{}])[-1].get("why"); stand = MV.carries()
    if stand and why == "credit": return
    NT.send("slot_skipped", PA.shut_line(why, stand), dedupe_key=key)

def _unsound(now):
    """Why no NEW film may be begun, else "" (JOB K59, order 1738): before the first rupee of it every key and sign-in it needs is there and answers, as on the older road. A no is told once a day and asked again
    the next day (_film_due); a film already begun goes on."""
    from whatifs import core as C, notify as NT, preflight as PRE
    if C.FAKE or not S("PREFLIGHT_ON", bool): return ""
    ok, why = PRE.check(need_voice=False)
    if ok:
        from whatifs import scout as SCT
        try: SCT.before_film(now)      # K49: what the three sellers charge today counts in this film's sums; it never holds the film
        except Exception as e: log(f"the prices were not asked before this film ({type(e).__name__}: {scrub(e)[:100]}): the last known price counts", "WARN")
        return ""
    day = now.strftime("%Y-%m-%d")
    if S("PREFLIGHT_MAIL_DAY") != day:
        C.set_setting("PREFLIGHT_MAIL_DAY", day)
        NT.mail("pipeline_stop", "No new film was begun: a health check failed", dedupe_key="pipeline_stop|preflight|open", html=f"<p>Nothing was spent. A free check before the film found: {why}.</p><p>It is checked again once a day and the film is begun by itself once it "
                "is green. If it says a key is missing, add it under Settings > Secrets and variables > Actions on GitHub.</p>")
    return why


def _round(now, private):
    """One film a step; where that film now only waits for an outside answer (its order out, its judge silent, its rest of a grave fault), the same job carries the next one a step (one more, never two): no job can start before this
    one's gap is over, so the elder loses nothing. A job by hand carries the one alone: a second would go up private for it."""
    from whatifs import shorts2 as SH
    t0 = time.monotonic(); got = _film(now, private); p = next((x for x in open_films() if x["id"] == got.get("id")), None); now = now + dt.timedelta(seconds=time.monotonic() - t0)
    left = SH.time_left_min(); hours = None if left is None else max(0.0, left) / 60
    if private or not got.get("waits") or not p or p.get("holds") or not asleep(p, now) or left is not None and left < LINE_JOB_MIN: return got
    return _film(now, private, hours) if runnable(now, hours) or may_begin(now, hours) and room(now) else got

def _film(now, private, hours=None):
    from whatifs import governor as G, models as M, preflight as PRE
    full = not PRE.drive_room(now)
    p = runnable(now, hours); new = not p and may_begin(now, hours)
    if full and not p: return {"ok": False, "skipped": "the Drive is full: no film is begun"}      # JOB K22: a film already begun is finished
    if new and room(now) and (why := _unsound(now)): return {"ok": False, "skipped": f"a check before the film failed: {why}"}
    began = time.monotonic(); p = p or (begin(now, private) if new and room(now) else None); private = private or any((p or {}).get(k) for k in ("private", "desk"))      # a paper of the desk goes up private, whichever job ends it: the desk makes it public
    if not p: return {"ok": False, "skipped": "no idea waits, or the week or the month began its films"}
    if private: p["private"] = True      # JOB K30 D: a film begun or gone on with by hand carries it; no later scheduled job sends it public
    p["jobs"] = int(p.get("jobs") or 0) + 1; rested = parse_iso(p.pop("after", None)); p.pop("holds", None)
    if isinstance(p.get("aside"), str): p.pop("aside")      # an older paper's rest mark stands where money is laid aside now
    from whatifs import manage as MG
    if SF._BY_HAND and MG.paused(): p["hand"] = True; p.pop("no_practice", None)      # made by hand while everything is paused: its drawing machines may work, and they wake it as a practice (stagejob._practice)
    elif p.get("hand"): p["no_practice"] = True      # gone on with while not paused: no practice any more (a --rehearse start would be refused); the never-public mark stays
    if p.get("pic_since"):      # the hours this film waited for pictures, added up (sellers.PIC_WAIT_MOST_H)
        p["pic_waited_h"] = round(float(p.get("pic_waited_h") or 0) + max(0.0, ((min(now, rested + dt.timedelta(hours=SF.GAP_H)) if rested else now) - parse_iso(p.pop("pic_since"))).total_seconds() / 3600.0), 2)      # job 120: not the hours a younger film waited for its turn (K79)
    _keep(p, now)
    try:
        if p["jobs"] > JOBS_MOST: raise Stuck(f"{JOBS_MOST} jobs did not finish it")
        after = "check" if p.get("verdict") else "pictures" if p.get("seconds") and "pictures_left" in p and not int(p["pictures_left"] or 0) else "voice" if p.get("seconds") else "script" if p.get("step") in ("voice", "ready") else ""      # only what is still to pay is held again
        if not G.film_holds(p["id"], rest_inr(p, after)): raise Waits("money: another job holds the last of this month's money")
        if full and p.get("unkept"): raise Waits("the Drive is full")      # it did not keep the last thing bought: nothing more is bought for it
        row = make(p, os.path.join(WORK, p["id"]), now)
    except (Waits, M.BatchLater) as x:      # BatchLater: an order could not be read or stopped: asked again by the next job
        if isinstance(x, Dear) and (_had(p["id"]) > 0 or SF._rows(p)): p.pop("ours", None); return _dear(p, scrub(x), now)
        log(f"comic film {p['id']}: {scrub(x)[:200]}", "INFO", p["id"]); p.pop("ours", None)
        if p.get("step") == "pictures" and S("PAINTED_ON", bool) and isinstance(x, M.BatchLater):
            from whatifs import paintfilm as PF
            PF._waited(p, scrub(x), now)
        if not str(x).endswith("goes on from here"): p["jobs"] -= 1
        from whatifs import steward as STW
        if str(x).startswith("money") or (str(x).startswith("writing waits:") and STW.account_fault(x) == "money"):      # a new month brings new money: the rest never runs past its first minute
            p["after"] = iso(min(now + dt.timedelta(hours=REST_H), (now.replace(day=1) + dt.timedelta(days=32)).replace(day=1, hour=0, minute=0, second=0, microsecond=0))); p["holds"] = "money"
        elif isinstance(x, M.BatchLater):      # its order is out: the machines cut Shorts meanwhile
            p["after"] = iso(now + dt.timedelta(hours=ORDER_REST_H))
            from whatifs import sellers as SL
            if isinstance(x, SL.PictureLater): p["pic_since"] = iso(now)
        if gone := _waited_out(p, str(x), now): return gone      # K30 G7: a wait for a repair ends too
        _keep(p, now); return {"ok": False, "waits": str(x), "id": p["id"]}
    except Unseen as x: return _lay_aside(p, str(x), now, unseen=True)
    except Unmoved as x: return _given_up(p, str(x), now)
    except GiveWay as x: return _give_way(p, scrub(x)[:160], now)
    except DoorNo as x: _close(p, f"none: {x}", now); return {"ok": False, "why": str(x), "id": p["id"]}
    except WriterNo as x: return _set_aside(p, scrub(x), now)
    except Held as x:
        if str(x).startswith("money") and (_had(p["id"]) > 0 or SF._rows(p)): return _dear(p, scrub(x), now)
        if str(x).startswith("money") and S("PAINTED_ON", bool) and not p.get("painted_fallback") and not _had(p["id"]):      # refused before anything was paid: no idea is burnt by a price
            if gone := _waited_out(p, str(x), now, own=True): return gone
            was_ahead = bool(p.get("half_only"))
            p["ahead"] = p["half_only"] = True; p["jobs"] -= 1      # dear only because it is due at once: the next job goes on at half price, no day is lost
            if was_ahead: p["after"] = iso(now + dt.timedelta(hours=REST_H)); p["holds"] = "money"
            _keep(p, now)
            if was_ahead: _away(p, "money_stop", f"The comic film '{p['title']}' cannot fit under COMIC_FILM_MAX_INR even at half price ({scrub(x)[:140]}). It waits and retries daily.", now, at_once=True)
            return {"ok": False, "waits": scrub(x)[:160], "id": p["id"]}
        if str(x).startswith("money"):
            p["budget_sig"] = _budget_sig()
            from whatifs import notify as NT
            try: NT.send("slot_skipped", f"Long films rest for {BUDGET_REST_D} days because one film does not fit inside your Rs {S('COMIC_FILM_MAX_INR', float):.0f} per-film limit ({scrub(x)[:140]}). No new idea is spent meanwhile.", episode=p["id"], dedupe_key=f"comic_budget|{p['budget_sig']}")
            except Exception as e: log(f"comic budget card not sent: {scrub(e)[:120]}", "WARN", p["id"])
        return (_gone if isinstance(x, Stuck) or (p.get("cut_writing") and str(x).startswith("money")) else _none)(p, scrub(x)[:200], now)      # RULES 30: its idea was never judged
    except Exception as x:
        from whatifs import drift as DR
        if disk_full(x):
            if gone := _waited_out(p, str(x), now): return gone
            p["jobs"] -= 1; _away(p, "disk", f"The comic film '{p['title']}' waits: the runner's disk filled up while putting it together. Paid pieces are kept and the next job goes on from where it was.", now, at_once=True); _keep(p, now)
            return {"ok": False, "waits": "disk full", "id": p["id"]}
        if not p.get("out") and (DR.away(x) or "drive" in str(x).lower()):
            if p.get("unkept"): p["after"] = iso(now + dt.timedelta(hours=REST_H)); p["holds"] = "drive"      # what was paid and not kept is bought again a day later at the soonest
            if gone := _waited_out(p, str(x), now): return gone
            p["jobs"] -= 1; _away(p, "drive", f"The comic film '{p['title']}' waits: Google Drive could not be reached ({scrub(x)[:120]}). Paid pieces are kept and it goes on by itself.", now); _keep(p, now)
            return {"ok": False, "waits": scrub(x)[:160], "id": p["id"]}
        if our_fault(x): _ours(p, now, x)
        raise
    finally: G.film_over()
    try:                                                                                               # 27 Dec 2026: the proof of the finished film, beside its own files in Drive, for at least 24 months; a proof that cannot be made never holds the film
        from whatifs import proof as PRF; PRF.make(p["id"], os.path.join(WORK, p["id"]), now)
    except Exception as x: log(f"comic film {p['id']}: its proof was not made ({scrub(x)[:160]})", "WARN", p["id"])
    _record_kept(p, now)      # JOB 119 (7): PROVENANCE_ON, the record of the film kept in the Drive for good
    _close(p, f"made: {p['id']}", now); log(f"comic film {p['id']}: {float(row['sec'] or 0):.0f} s, made", "INFO", p["id"]); _row_told(p)
    now += dt.timedelta(minutes=(time.monotonic() - began) // 600 * 10)      # its hour is counted from the upload, not from the hour the job began
    private = private or stays_private(p)      # by hand, or one that cannot flow (the desk's and a still one are of these too)
    sent = send(row, private or bool(p.get("still")), now)      # still = its views do not really move (paintalive._enough): never public by itself
    return dict(row, ok=True, sent=sent.get("status") or "")
