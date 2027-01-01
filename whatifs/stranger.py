"""The stranger's eye and ear: one judge that sees only the finished film (or hears only the voice take); code decides. See docs/CURRENT/SYSTEM.md."""
# The stranger's eye and ear (the mend list after the review, his item 623 of 11 Dec: of the last Short "Literally nothing made sense ... not even the topic was understandable"):
# THE STRANGER - one judge, two moments, one form, one set of bars, one code that decides.
# - the EYE: the finished film, with its sound, is all it is given (a Short whole: check short_stranger; a long video's first
# LONG_STRANGER_S seconds: check film_stranger). A call that failed or an answer that cannot be read = COULD NOT LOOK.
# - the EAR: the voice take alone, BEFORE any picture is paid: a step of the writing, never a gate row; a miss sends the stranger's
# own words to the writer for one rewrite on the existing road (shorts2._ear); a call that could not hear holds nothing.
# Nothing is uploaded anywhere for it: the file (a small copy of a film, or the voice's wav) is sent INLINE in the one request (Google's pages
# on video and audio understanding, read 11 Dec 2026: a request is at most 20 MB in all; models.ask_video refuses a larger one).
from __future__ import annotations
import json, os, subprocess, time
from whatifs.core import S, log, quiet, store, FAKE, scrub
from whatifs import direction as DIR
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

IN_TOK = 900                # the fixed form and its few words
THINK = 8000                # REVIEW1 B1: the thinking room of the one call - the house's room for a look (org/floor.py THINK); was 1,800, and a Pro look that thought more was cut, paid, and read as could not look
ANSWER = 1000               # REVIEW1 B1: the room for its answer (about 700) on top of the thinking (Google's thinking guide, read 11 Dec 2026: the output limit includes thought tokens)
OUT_TOK = THINK + ANSWER    # the most one call can be billed for its output: the request carries it (REVIEW1 B1a: inr() prices ANSWER + the planned STRANGER_PLAN_THINK_TOK)
SMALL_W = 360               # the small copy's width; its sound is kept
KEY = "short_stranger"      # the check's name on a Short's made file (stage short_file)
KEY_LONG = "film_stranger"  # the check's name on a long video's opening (stage final)
KEY_EAR_LONG = "film_ear"   # the join (K14b): the reason the long video's script gate sends back when the ear missed its opening (never a gate row)
RETRY_WAIT_S = (30, 90)     # REVIEW1 B2 (ii): an eye that COULD NOT LOOK looks again after each of these waits - at most 2 more tries, each through the money door

_VOICE = ('"voice": {"clear": "yes|no", "natural": "yes|no", "same_tone": "yes|no (yes = every line is said in the same tone; no = the delivery changes with what happens)", '
          '"grabs": "yes|no (did the first words grab you)", "hanging": "yes|no (did the last line leave you hanging)", '
          '"odd_stress": "<a word said with an odd stress, or none>", "too_quiet": "<a line too quiet to hear, or none>", '
          '"person": "yes|no (does it sound like a person, not a machine)", "fits": "yes|no (does it fit what is told and the scene)", "why": "<one sentence>"}')      # the join (V6): the voice builder's questions, the same call

def _form(picture=True, long=False, story=False, viewer=False):
    """THE ONE FORM: the eye's (with the picture questions) and the ear's (without them) are the same fields, the same names."""
    keep = ("keep watching it" if long else "watch it to the end and again") if picture else "keep listening to the end"
    return ('{"about": "<one sentence: what is this about>", "happens": ["<what happens, in order>"], '
            '"understood_at_s": <the second at which you understood what it is about; null if you never did>, '
            + ('"wanted": "<what does the one it is about want; empty when you do not know>", "changed": "<what is different at the end from the beginning; empty when nothing>", "cost": "<what does he give up or risk for it; empty when nothing>", ' if story else "")      # storyview, 24 Dec 2026
            + ('"mismatch": [<the numbers of the scenes (1 = the first) whose picture does not show what the voice says>], ' if picture else "")
            + ('"defects": [<the numbers of the scenes that show a deformed or melted face or hand, or garbled or misspelled text>], ' if picture else "")      # THE ONE PR (13 Dec): the Shorts' defect reject, in the same call
            + _VOICE + ", "
            + ('"music": {"present": "yes|no", "effect": "fits|distracts|none", "why": "<one sentence>"}, ' if picture else "")
            + ('"viral": "yes|no", "thing": "<the one thing that decides it>", "thing_at": <the second where it shows>, "send": <the second you would send>, ' if viewer else "")
            + f'"watch": <1 to 10: would you {keep}>, "watch_why": "<the one reason>"}}')

def system(picture=True, long=False, story=False, hit=None):
    """hit (V1, ONE VIEWER of a finished Short): the named hit of its kind - the question gets its two lines more."""
    what = (("the OPENING of a video" if long else "ONE video") if picture else
            ("the OPENING of one video's narration, without its pictures" if long else "ONE voice recording (the narration of a short video, without its pictures)"))
    how = "Watch it with its sound" if picture else "Listen to it"
    return (f"You are a stranger scrolling a phone. You are given {what} and nothing else: no title, no description, no script. {how}, as it is, and answer "
            "ONLY from what you saw and heard. Return JSON only, exactly this form: " + _form(picture, long, story, hit is not None)
            + ("" if hit is None else f"\nTwo last questions, answered in the same JSON. Is this viral-worthy beside the named hit of its kind, {hit}: yes or no, and the one thing that decides it, with the second where it shows? Which second would you send to a friend?"))

def inr(seconds, picture=True):
    """The most ONE stranger call costs, in rupees, from the price cells: the seconds at STRANGER_VIDEO_TOK_S tokens (a film: its frames at low
    resolution and its sound) or STRANGER_AUDIO_TOK_S (the voice alone), the form in, its answer and thinking out - at the Pro cells
    (PRICE_GEM_PRO_IN / _OUT; Google's price page, read 11 Dec 2026, lists no separate audio price for 3.1 Pro) and USD_INR.
    REVIEW1 B1a (the desk's ruling): the output priced is the answer room plus the PLANNED thinking (cell STRANGER_PLAN_THINK_TOK), not the call's
    whole room: the plan never prices a ceiling nobody has measured; Cost_Log books what the service reports it used (models._gemini)."""
    tok_s = S("STRANGER_VIDEO_TOK_S", float) if picture else S("STRANGER_AUDIO_TOK_S", float)
    out = ANSWER + max(0, S("STRANGER_PLAN_THINK_TOK", int))
    usd = ((float(seconds or 0) * tok_s + IN_TOK + (DIR.tokens() if picture else 0)) * S("PRICE_GEM_PRO_IN", float) + out * S("PRICE_GEM_PRO_OUT", float)) / 1e6
    return round(usd * S("USD_INR", float), 2)


def _stems(text):
    from whatifs import shortab as AB
    return {w[:5] for w in AB._content(text)}

def fake_answer(premise, title, picture=True):
    """The offline answer (fake mode): a stranger who understood it at 2 s - the code still judges it."""
    a = {"about": f"A video about {str(premise or title).strip().rstrip('?.!')}.", "happens": ["it opens on the idea", "it shows what follows"], "understood_at_s": 2,
         "voice": {"clear": "yes", "natural": "yes", "same_tone": "no", "grabs": "yes", "hanging": "yes", "odd_stress": "none", "too_quiet": "none", "person": "yes", "fits": "yes",
                   "why": "a fake voice"}, "watch": 7, "watch_why": "the offline answer"}
    if picture: a.update(mismatch=[], defects=[], music={"present": "yes", "effect": "fits", "why": "a fake bed"})
    return a

def verdict(ans, premise, title, kind="short"):
    """CODE decides, never the model. (status, why, line): 'pass', 'fail' (what it missed) or 'unread' (the answer cannot be read = COULD NOT LOOK).
    kind 'short' (a finished Short), 'long' (a long video's opening), 'ear' (a Short's voice take alone: no picture questions) or 'ear_long' (the
    opening of a long video's voice take alone, the long video's bars). His line ends with whether the voice fitted (V6). PASS only when
    the sentence names the subject and the event of the premise (two content words of the premise or the title; one when the premise holds only
    one), the topic was understood by SHORT_GET_IT_BY_S (a long video: LONG_GET_IT_BY_S), at most SHORT_MISMATCH_MAX scenes do not match (a
    finished Short), the voice is clear, and the watch score is at least SHORT_WATCH_MIN (LONG_WATCH_MIN). The rest is stored and shown - and so is a finished
    Short's watch score itself while SHORT_WATCH_HOLDS is FALSE (open rows, row 3, 23 Dec 2026: no exam has proven it, so it holds no paid film)."""
    if not isinstance(ans, dict) or not str(ans.get("about") or "").strip(): return "unread", "the stranger's answer could not be read", ""
    try:
        at = None if ans.get("understood_at_s") in (None, "") else float(ans["understood_at_s"]); k = float(ans.get("watch"))
        v = ans.get("voice") if isinstance(ans.get("voice"), dict) else None
        ear = kind in ("ear", "ear_long")
        mm = ans.get("mismatch") if isinstance(ans.get("mismatch"), list) else ([] if kind != "short" else None)      # REVIEW1 B6: only a finished Short's bars read the mismatch list; a long opening's answer without it is read
        if mm is None or v is None: raise ValueError("form")
    except (TypeError, ValueError): return "unread", "the stranger's answer is not the form that was asked", ""
    long = kind in ("long", "ear_long"); about = " ".join(str(ans["about"]).split())[:200]
    by = S("LONG_GET_IT_BY_S", float) if long else S("SHORT_GET_IT_BY_S", float)
    wmin = S("LONG_WATCH_MIN", float) if long else S("SHORT_WATCH_MIN", float)
    want = _stems(premise) | _stems(title); need = min(2, max(1, len(_stems(premise))))
    p = []
    if len(want & _stems(about)) < need: p.append("it did not say what it is about")
    if at is None: p.append("it never understood the topic")
    elif at > by + 1e-6: p.append(f"it understood the topic only at {at:g} s (by {by:g} s)")
    if kind == "short" and len(mm) > S("SHORT_MISMATCH_MAX", int): p.append(f"{len(mm)} scenes do not show what the voice says (at most {S('SHORT_MISMATCH_MAX', int)})")
    dd = sorted({int(str(d).strip()) for d in (ans.get("defects") if isinstance(ans.get("defects"), list) else []) if str(d).strip().isdigit()})      # THE ONE PR (13 Dec): as qc.vision
    if kind == "short" and (len(dd) >= 2 or dd == [1]):                                                                      # holds a long video - two scenes, or the first, with a visible defect
        p.append("the first scene shows a deformed face or hand or garbled text" if dd == [1] else f"{len(dd)} scenes show a deformed face or hand or garbled text")
    if str(v.get("clear") or "").strip().lower() != "yes": p.append("the voice is not clear")
    if k < wmin - 1e-6 and (kind != "short" or S("SHORT_WATCH_HOLDS", bool)): p.append(f"it would {'keep listening' if ear else 'keep watching' if long else 'watch again'} only {k:g}/10 (at least {wmin:g})")
    who = (("heard only the opening" if long else "heard only the voice") if ear else ("saw only the opening" if long else "saw only the film"))
    head = (f'A stranger who {who}: "{about}" - ' + (f"understood at {at:g} s" if at is not None else "never understood")
            + f", would {'keep listening' if ear else 'keep watching' if long else 'watch again'} {k:g}/10.")
    fit = str(v.get("fits") or "").strip().lower(); vwhy = " ".join(str(v.get("why") or "").split())[:120].rstrip(". ")      # V6 (the join): did the voice fit
    if fit in ("yes", "no"): head += " The voice fitted." if fit == "yes" else (f" The voice did not fit: {vwhy}." if vwhy else " The voice did not fit.")
    return ("fail" if p else "pass"), "; ".join(p), head + (f" It missed: {'; '.join(p)}." if p else "")

def _story(ans, premise, title):
    """What the stranger's answer means for a story (the story road): held only when it is broken for him - a deformed face or garbled text, a voice that is not clear, or a film he could neither name nor ever understood.
    The rest of a Short's bars (a scene that shows more than the words say, understood late) is said on its line and holds nothing: a story's first seconds ask a question on purpose."""
    st, why, line = verdict(ans, premise, title)
    if st != "fail": return st, why, line
    said = why.split("; "); bad = [p for p in said if "deformed face" in p or p == "the voice is not clear"]
    if "it never understood the topic" in said and "it did not say what it is about" in said: bad.append("it never understood what it is about")
    return ("fail" if bad else "pass"), "; ".join(bad), line

def small_copy(path, out, seconds=None):
    """The small copy the stranger sees: SMALL_W wide, its sound kept (mono AAC), `seconds` from the start (None = the whole film). Nothing is uploaded."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path)] + (["-t", f"{float(seconds):.2f}"] if seconds else []) +
                   ["-vf", f"scale={SMALL_W}:-2", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "32", "-c:a", "aac", "-b:a", "48k", "-ac", "1", str(out)],
                   check=True, timeout=300, capture_output=True)
    return out

def _ask(kind, path, premise, title, ep):
    from whatifs import models as M
    pic = kind not in ("ear", "ear_long")
    ask = "The " + ("video" if pic else "recording") + " is attached: fill in the form."
    seen = kind in ("short", "story")      # V1: the one viewer of the finished Short, who sees it in motion and with sound
    hit = DIR.hit_name(True) if seen else None
    text = system(pic, kind in ("long", "ear_long"), kind == "story", hit and (hit if hit == DIR.NAMELESS else f'"{hit}"'))
    return M.ask_video(DIR.head(text) if seen else text, ask, path, episode=ep, role="gem_pro", fake=fake_answer(premise, title, pic) if FAKE else None,
                       max_tokens=ANSWER, think=THINK)

def _judge(kind, path, premise, title, ep, small=None):
    ans = None
    try:
        if small and not FAKE: path = small()
        ans = _ask(kind, path, premise, title, ep)
    except Exception as e: log(f"the stranger could not {'hear' if kind in ('ear', 'ear_long') else 'look at'} {ep}: {scrub(e)[:160]}", "WARN", ep)
    st, why, line = _story(ans, premise, title) if kind == "story" else verdict(ans, premise, title, kind)
    log(f"{ep}: the stranger's {'ear' if kind in ('ear', 'ear_long') else 'eye'} - {st}" + (f" ({why})" if why else "") + (f": {line}" if line else ""), "INFO" if st == "pass" else "WARN", ep,
        public=f"{ep}: the stranger's {'ear' if kind in ('ear', 'ear_long') else 'eye'} - {st} (what it said is in the run log)")      # G2: its answer tells a film that is not out yet
    return {"status": st, "why": why, "line": line, "answer": ans if isinstance(ans, dict) else None}

def look(path, premise, title, ep, wd, kind="short", waits=RETRY_WAIT_S):
    """K11: ONE call (models.ask_video on the Pro route, which takes a video WITH its sound; the small copy of the MADE file sent inline) is given
    ONLY the finished film - no title, no script, no premise. kind 'long' = the first LONG_STRANGER_S seconds of a finished long video. Returns
    {status, why, line, answer}; status 'unread' = COULD NOT LOOK. Never raises.
    REVIEW1 B2 (ii) (the desk's RULING): a stranger that could not look (the call failed, was cut off, or its answer cannot be read) is never his
    matter by itself: it looks again after each of RETRY_WAIT_S - at most 2 more tries, each only when the money door lets the most it can cost
    (inr) through - before a Short is kept or a card is served. A copy too large to send is never sent again. STAGE 1B item 2: waits=() = one call
    (a later tick's look again of a kept Short: the tick is its try)."""
    from whatifs import storyshort as STY
    if kind == "short" and STY.told(next((r for r in store().rows("Specials") if str(r.get("id")) == str(ep)), {})): kind = "story"
    secs = S("LONG_STRANGER_S", float) if kind == "long" else None; small = os.path.join(wd, "stranger.mp4")
    res = _judge(kind, path, premise, title, ep, small=lambda: small_copy(path, small, secs))
    for n, w in enumerate(waits, 2):
        if res["status"] != "unread": break
        ok, why = _door(small, secs)
        if not ok: log(f"{ep}: the stranger could not look, and the money door refused one more look ({why})", "WARN", ep); break
        log(f"{ep}: the stranger could not look ({res['why']}) - it looks again in {w} s (try {n} of {len(waits) + 1})", "WARN", ep)
        if not FAKE: time.sleep(w)
        res = _judge(kind, path, premise, title, ep, small=lambda: small if os.path.isfile(small) else small_copy(path, small, secs))
    return res

def _door(small, secs):
    """REVIEW1 B2 (ii): the money door of ONE more look - (ok, why). The most it can cost (inr: the small copy's seconds, three minutes when they
    cannot be read) must fit the month's production room (governor); a copy too large to send inline is never sent again."""
    from whatifs import governor as G, models as M
    try:
        if os.path.isfile(small) and os.path.getsize(small) > M.INLINE_MAX * 3 // 4: return False, "the copy is too large to send"
        if secs is None:
            try: secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", small], capture_output=True, text=True, timeout=60).stdout.strip())
            except (OSError, ValueError, subprocess.SubprocessError): secs = 180.0
        est, room = inr(secs), G.production_room_inr()
        return (room >= est), f"Rs {est:.2f} a look, Rs {room:.0f} of production money left this month"
    except Exception as e: return False, f"the money could not be read: {scrub(e)[:80]}"

def hear(wav, premise, title, ep):
    """K14: the same judge HEARS the voice take alone (its wav, inline) before any picture is paid. {status, why, line, answer}. Never raises."""
    return _judge("ear", wav, premise, title, ep)

def hear_long(wav, premise, title, ep, wd):
    """The join (K14b): the same ear HEARS the OPENING of a long video's voice take - its first LONG_STRANGER_S seconds, a small mono copy sent
    inline (a whole narration would pass the 20 MB a request) - before any picture is paid, at the long video's bars. {status, why, line, answer}.
    Never raises."""
    def cut():      # REVIEW1 B5: a WAV (16 kHz mono PCM) sent as audio/wav - its container matches its type (Google's audio page, read 11 Dec 2026: WAV - audio/wav); it was an .m4a sent as audio/aac
        out = os.path.join(wd, "stranger_ear.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-t", f"{S('LONG_STRANGER_S', float):.2f}", "-vn", "-c:a", "pcm_s16le", "-ar", "16000", "-ac", "1", out],
                       check=True, timeout=300, capture_output=True)
        return out
    return _judge("ear_long", wav, premise, title, ep, small=cut)

def long_card(cctx):
    """K11b: "" when the stranger passed a long video's opening; else the first sentences of his review card - its one line (or why it could not
    look), the Watch link follows on the card, and his two answers: Approve posts it, Hold keeps it. His silence never posts it.
    REVIEW1 B2 (i): nor does it wait for ever - on his silence it is dropped (contract.STRANGER_DROP), and the card says so."""
    r = (cctx or {}).get("stranger")
    if isinstance(r, dict) and r.get("status") == "pass": return ""
    said = (r or {}).get("line") if isinstance(r, dict) and r.get("line") else "The stranger's eye could not look at its opening (" + str((r or {}).get("why") or "it did not run") + ")."
    return f"{said} Approve posts it, Hold keeps it private. If you do nothing: it is not posted, and the next long video takes its place this month. "

def miss_inr(seconds, psyche=True, fmt=None):
    """K14: what one ear MISS costs beyond the hearing (the rewrite on the opening retry's road): one writer's call, the psyche tags again, the voice again.
    THE ONE PR D9 (review 20D 7): the writer's call at the format's real size (formats.short_scale, as costguard's writing line) - C's rewrite is longer."""
    from whatifs import costguard as CG
    from whatifs import formats as FMT
    return round(S("SHORT_VARIANT_EST_INR", float) * (FMT.short_scale(fmt) if fmt else 1.0) + (S("PSYCHE_EST_INR", float) if psyche else 0.0) + CG.voice_inr(float(seconds or 0), short=True), 2)      # REVIEW1 B7: a Short's guide is priced as a Short's voice (the Pro voice while his tap has it on)

def voice_no(ans):
    """Row 10b (23 Dec 2026): what the ear said against the VOICE itself - a machine, or flat (every line in one tone); '' = nothing. Read by code from the one form."""
    v = (ans or {}).get("voice"); v = v if isinstance(v, dict) else {}; said = lambda k: str(v.get(k) or "").strip().lower()
    return " and ".join(w for w, no in (("like a machine", said("person") == "no"), ("flat", said("same_tone") == "yes")) if no)

def voice_points(ans):
    """Row 10b: how many of the form's six yes-or-no voice questions a take passes - two takes are compared on these alone; -1 = it could not be heard."""
    v = (ans or {}).get("voice")
    if not isinstance(v, dict): return -1
    return sum(str(v.get(k) or "").strip().lower() == good for k, good in (("person", "yes"), ("same_tone", "no"), ("natural", "yes"), ("clear", "yes"), ("fits", "yes"), ("grabs", "yes")))

FRAMES = 4                   # 23 Dec 2026: what a thumb sees of a story Short: so many stills, evenly spaced, no sound, no title
FRAME_TOK = (4 * 1120 + 200, 700)      # an ESTIMATE of that look: tokens in (a still at Gemini's full resolution 1,120, and the question) and out

def frames_inr():
    """What that look is planned at, in rupees."""
    from whatifs import models as M
    i, o = M._flash_cells(); return round((FRAME_TOK[0] * i + FRAME_TOK[1] * o) / 1e6 * S("USD_INR", float), 2)

def frames(rec_field, path, words, ep):
    """FRAMES stills of a finished story Short, no sound, no title: "what is this film about?" - one cheap look of its own, outside the film judge's (whose version stays). Code compares the answer with the title's topic
    (`words`: the story's own topic words): "pass", "miss" or "unread". It holds nothing: returns the Short's record with the answer as a note ("frames")."""
    if not S("STORY_FRAMES_ON", bool) or not S("REPEAT_JUDGES_ON", bool): return rec_field      # V1: it repeats the one viewer's "what is it about"
    import base64
    res = {"status": "unread", "why": "the four stills could not be looked at", "answer": None}
    try:
        import cv2
        from whatifs import models as M, opening as OP, storyshort as STY
        cap = cv2.VideoCapture(str(path)); sec = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 1); cap.release(); ims = [OP._frame(str(path), sec * (2 * k + 1) / (2 * FRAMES)) for k in range(FRAMES)] if sec > 0 else [None]
        if all(im is not None for im in ims):
            ans = M.ask_vision("You see four stills of ONE short video, in their order, and nothing else: no sound, no words about it.", 'What is this film about? Answer ONLY with this JSON: {"about": "<one sentence>"}',
                               [("image/jpeg", base64.b64encode(cv2.imencode(".jpg", im)[1].tobytes()).decode()) for im in ims], episode=ep, roles=("gem_flash",)); about = " ".join(str((ans or {}).get("about") or "").split())[:300]
            if about:
                ok = STY.says(words, about); res = {"status": "pass" if ok else "miss", "why": "" if ok else "from four stills alone a stranger does not name what the title promises", "answer": {"about": about}}
    except Exception as e: log(f"{ep}: the four stills were not looked at: {scrub(e)[:120]}", "WARN", ep)
    log(f"{ep}: four stills, no sound, no title - {res['status']}" + (f" ({res['why']})" if res["why"] else "") + "; it holds nothing", "INFO" if res["status"] == "pass" else "WARN", ep)
    return record(rec_field, "frames", res)

def first(path, st, ep):
    """FRAME ZERO of a story Short: its first picture alone, before a word is spoken, and three questions: what goes on, what can this person do, and what is odd here? Code sets the answer beside the story: "named" = it says one of the topic's
    words, two telling words of the power and its rule, or two of what is odd in this picture. Where code finds none of them and he said what goes on, one short question asks whether it is the same thing in other words (storyview.same_odd, 25 Dec 2026). "missed" = it is not, or he cannot say what goes on;
    "unread" = no answer, twice, or nobody could say: the film goes on, a silent helper stops nothing."""
    from PIL import Image
    from whatifs import models as M, storypics as SPI, storyshort as STY
    ans, x, img = None, STY.shots(st)[0], SPI._b64(Image.open(path))
    for _try in (0, 1):
        try: r = M.ask_vision("You see ONE picture, the first of a short video, and nothing else: no sound, no words about it. You know nothing about it. Say only what you see in it; do not be polite and do not guess.",
                              'What goes on here? What can this person do that nobody can, and what is odd? Answer ONLY with this JSON: {"on": "<what goes on, one sentence; empty when one cannot tell>", "can": "<what the one this is about can do that nobody can, one sentence; empty when the picture shows no such thing>", "odd": "<the ONE thing in it that cannot be so, one sentence; empty when all is as it should be>"}', [img], episode=ep, roles=("gem_flash",))
        except Exception as e: log(f"{ep}: the first picture was not looked at: {scrub(e)[:120]}", "WARN", ep); r = None
        if isinstance(r, dict) and {"can", "odd"} & set(r): ans = {k: " ".join(str(r.get(k) or "").split())[:300] for k in ("on", "can", "odd") if k in r or k != "on"}; quiet(ans); break      # the job's log is public and the film is not out
    if not ans: res = {"status": "unread", "why": "nobody answered what is odd in the first picture", "answer": None}
    else:
        both = STY.own(ans["can"] + " " + ans["odd"]); ok = ans.get("on") != "" and (STY.says(st["topic_words"], ans["can"] + " " + ans["odd"]) or len(both & STY.own(st["power"] + " " + st["rule"])) > 1 or len(STY.own(ans["odd"]) & STY.own(x["start"])) > 1)
        if not ok and ans.get("on"):
            from whatifs import storyview as VIEW
            ok = VIEW.same_odd(st, ans, ep)
        res = {"status": "unread", "why": "nobody could say whether a stranger saw what is odd in the first picture", "answer": ans} if ok is None else {"status": "named" if ok else "missed", "why": "" if ok else f"a stranger does not see in the first picture what is odd: {ans['odd'] or ans['can'] or 'nothing, he says'}", "answer": ans}
    log(f"{ep}: frame zero {res['status']}", "INFO" if res["status"] == "named" else "WARN", ep); return res

def first_clip(path, st, ep):
    """THE FIRST CLIP, five of its pictures in their order, without a sound or a word: what happens, and to whom or what does it pull? Set beside the story's power as the first picture's answer is (storyview.same_odd). The same three words as first()."""
    from whatifs import models as M, storypics as SPI, storyshort as STY, storyview as VIEW
    x = STY.shots(st)[0]; ans = None
    try:
        ims = SPI.frames(path, 5); r = M.ask_vision("You see five pictures of the first seconds of ONE short video, in their order, and nothing else: no sound, no words about it. You know nothing about it. Say only what you see; do not be polite and do not guess.",
                                                    'What happens here, from the first picture to the last? Does something pull or drive somebody, and to whom or to what does it go? Answer ONLY with this JSON: {"happens": "<what happens, one sentence; empty when one cannot tell>", "pulls": "<what pulls or drives, and to whom or what it goes, one sentence; empty when nothing does>"}',
                                                    [SPI._b64(im) for im in ims], episode=ep, roles=("gem_flash",)) if ims else None
        if isinstance(r, dict) and "happens" in r: ans = {k: " ".join(str(r.get(k) or "").split())[:300] for k in ("happens", "pulls")}; quiet(ans)
    except Exception as e: log(f"{ep}: the first clip was not looked at: {scrub(e)[:120]}", "WARN", ep)
    ok = None if not ans else False if not ans["happens"] else VIEW.same_odd(st, {"on": ans["happens"], "can": "", "odd": ans["pulls"]}, ep, STY.seen(x))
    res = {"status": "unread", "why": "nobody could say what happens in the first clip", "answer": ans} if ok is None else {"status": "named" if ok else "missed", "why": "" if ok else f"a stranger does not see in the first clip what happens and to whom it goes: {'; '.join(v for v in ans.values() if v) or 'nothing, he says'}", "answer": ans}
    log(f"{ep}: the first clip {res['status']}", "INFO" if res["status"] == "named" else "WARN", ep); return res

def record(rec_field, moment, res):
    """Every answer on the Short's record (Specials column `stranger`): {"ear": ..., "eye": ...} as JSON, so the learning job can set the bars
    from real views later."""
    try: d = json.loads(rec_field) if rec_field else {}
    except ValueError: d = {}
    d[moment] = {"status": res.get("status"), "why": res.get("why"), "answer": res.get("answer")}
    return json.dumps(d, separators=(",", ":"), ensure_ascii=True)

def seen(rows):
    """The stranger's one line on a gate's rows (its check's evidence), "" when it has none."""
    for r in rows or []:
        if r.get("feature") in (KEY, KEY_LONG) and str(r.get("evidence") or "").startswith("A stranger"): return str(r["evidence"])
    return ""
