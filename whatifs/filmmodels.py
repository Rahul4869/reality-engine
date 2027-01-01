"""Every paid model a story film cannot be made without, and what the pipeline does the day its maker ends one. See docs/CURRENT/SYSTEM.md."""
# JOB 66 (24 Dec 2026). Part 3: a clip maker whose address answers that its model is gone is remembered (cell CLIP_GONE), so the next film starts with the other maker
# for all its clips; the weekly tool scout looks both makers up on fal's own list and empties the cell when one is back. Part 4: TABLE, below.
import datetime as dt, json, re
from whatifs.core import S, iso, log, now_utc, parse_iso, scrub, set_setting

ENDED = re.compile(r"\((?:404|410)\)|\bresult (?:404|410)\b|\b(?:model|endpoint|application) (?:was )?not found\b|no longer (?:available|served|supported)", re.I)      # the answer of a model that is gone


def ended(whys):
    """Pure: does one of these answers of a maker say that its model is gone (404 or 410 on the order or the result, "not found", "no longer available")?
    A busy or broken seller (429, 5xx, no connection), a refusal of one shot's words and an empty purse are not an end."""
    return any(ENDED.search(str(w or "")) for w in (whys or ()))


def clip_gone():
    """{clip kind: the day its address answered that the model is gone} (cell CLIP_GONE); an unreadable cell = nothing gone."""
    try: v = json.loads(S("CLIP_GONE") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}


def _makers():
    from whatifs import scout as SC, storypics as PICS
    return tuple(getattr(PICS.StandIn, "CLIPS", None) or SC.STAND_INS)      # scout.STAND_INS writes the same two out (a test may stand a function in for the class)


def movers():
    """The paid makers the cells MOVERS and GREAT_MOVERS name for a painted film's scenes, gone or not (movers.py)."""
    from whatifs import movers as MV
    return MV.named() + [k for k in [MV.great_named()] if k and k not in MV.named()]


def mover_of(kind):
    """The name in the cell MOVERS under which this kind is bought (an upright kind stands under its wide one's), "" = none."""
    from whatifs import movers as MV
    return next((n for n in movers() if kind in (n, MV.shape(n, True), MV.shape(n, False))), "")


def watched():
    """Every clip maker looked up each week: the story films' own and those of MOVERS."""
    return tuple(dict.fromkeys([*_makers(), *movers()]))


def clip_order(clips=None):
    """The clip makers a film asks, in their order, without one that is gone ([] = both are gone)."""
    gone = clip_gone(); return [k for k in (clips or _makers()) if k not in gone]


def clip_maker():
    """THE maker a film's money plan counts with: the first one that is not gone (while nothing has ended, the first, to the last paisa as before)."""
    return (clip_order() or list(_makers()))[0]


def _name(kind):
    from whatifs import samplekinds as SK
    m = str(SK.KINDS.get(kind, {}).get("model") or kind)
    for word, name in (("mischief", "Mischief"), ("longcat", "LongCat")):
        if word in m: return name
    return "HeyGen" if "heygen" in m else "MiniMax" if "minimax" in m else m.split("/")[0]


def clip_ended(kind, now=None):
    """The address of `kind` answered that its model is gone: kept with the day. The first time: ONE line (which ended, which makes the films now, what a
    film costs more or less) - or, when the other is gone too, ONE card. Returns True when it was new."""
    from whatifs import notify as NT, sellers as SL, storyshort as SS
    gone = clip_gone()
    if kind in gone: return False
    gone[kind] = (now or now_utc()).strftime("%Y-%m-%d"); set_setting("CLIP_GONE", json.dumps(gone, sort_keys=True))
    log(f"clip maker {kind} answered that its model is gone: no film asks it again until fal lists it again", "WARN")
    left = clip_order()
    if not left: both_gone(); return True
    d = (SL.usd(left[0]) - SL.usd(kind)) * S("USD_INR", float) * SS.most_clips()
    cost = f"a film costs about Rs {abs(d):.0f} {'more' if d > 0 else 'less'}" if abs(d) >= 0.5 else "a film costs about the same"
    NT.send("text_model_new", f"The clip maker {_name(kind)} stopped making clips. Your films' clips are made by {_name(left[0])} from now on: {cost}. Nothing for you to do.",
            default="the other maker makes the clips", dedupe_key=f"clip_gone|{kind}|{gone[kind]}")
    return True


def mover_ended(name, now=None):
    """A maker of MOVERS answered that its model is gone: kept with the day, told once; the films go to the next maker on the list by themselves."""
    from whatifs import movers as MV, notify as NT
    gone = clip_gone()
    if name in gone: return False
    gone[name] = (now or now_utc()).strftime("%Y-%m-%d"); set_setting("CLIP_GONE", json.dumps(gone, sort_keys=True))
    log(f"clip maker {name} answered that its model is gone: no film asks it again until fal lists it again", "WARN")
    more = MV.paid()
    if name not in MV.named():
        NT.send("text_model_new", f"The clip maker {_name(name)}, which made your films' greatest scenes, stopped. Google's film maker makes them again, as before. Nothing for you to do.", default="Google makes them", dedupe_key=f"mover_gone|{name}|{gone[name]}"); return True
    NT.send("text_model_new", f"The clip maker {_name(name)}, which moves your films' scenes when the film machine cannot, stopped. " + (f"{_name(more[0])} takes its place. Nothing for you to do." if more else
            "No other one stands behind the film machine now, so a film waits on a day that machine is shut. Nothing for you to do."), default="the next maker on the list", dedupe_key=f"mover_gone|{name}|{gone[name]}")
    return True


def both_gone():
    """Both clip makers are gone: no clip is ordered, the films wait with their pictures kept, and he gets ONE card."""
    from whatifs import notify as NT
    names = " and ".join(_name(k) for k in _makers())
    NT.close_key("clip_gone|clip_", "both clip makers are gone", prefix=True)      # the line that named the other maker no longer holds
    return NT.send("model_dead", f"Both makers of your films' moving clips have stopped ({names}). No film goes out until one of them is back or a new maker is "
                   "chosen; the pictures already made are kept, and nothing more is paid for meanwhile. The pipeline looks them up every week.",
                   default="the films wait with their pictures kept", dedupe_key="clip_gone|both")


def clip_back(kind):
    """fal lists the maker again: the cell forgets it, and the next film may ask it."""
    gone = clip_gone()
    if kind not in gone: return False
    gone.pop(kind); set_setting("CLIP_GONE", json.dumps(gone, sort_keys=True))
    from whatifs import notify as NT
    NT.close_key("clip_gone|both", f"{kind} is listed again", prefix=True)
    log(f"clip maker {kind} is listed again on fal: films may ask it", "WARN"); return True


# ------------------------------------------------------------------ part 4: what a story film cannot be made without (storyrun.film and what it calls)
# One row a model. lines / calls: the keys of the story film's lines in the one cost model (costguard.lines("short", fmt="D") on the story road) that this model
# pays - tests/test_job66_switches.py turns red when a paid line of a story film stands in no row. names: the cell or line that names the model; notices: who
# sees its end; day: what the film does that day; told: who tells him. mend: what JOB 66 changed for that day ("" = it was already handled).
TABLE = (
    {"model": "writer", "what": "the story found, written, rewritten once, and directed (roles story_writer, story_director: OPUS_ALONE)", "names": "models.ROUTES story_writer / story_director -> tab Models (script family)",
     "lines": ("writing", "story_idea"), "calls": ("text:story_writer", "text:story_director"), "notices": "models.ask: its 404 -> drift.revive (the newest id of the tier that answers one token)",
     "day": "the film is written by that id, on probation; none answers = no film until one does", "told": "drift.switch_text (one card), else drift.gone (one card a day, one open)", "mend": ""},
    {"model": "readers", "what": "the second words, the second reader, the drawing check, the viewer's view, the retelling (sonnet and haiku roles)", "names": "models.ROUTES story_words, story_reader, story_draw, story_view, story_retell -> tab Models",
     "lines": ("second_words", "second_reader", "story_draw", "story_view", "ugly_film", "story_retell", "first_same"), "calls": ("text:story_words", "text:story_reader", "text:story_draw", "text:story_view", "text:story_retell"),
     "notices": "models.ask: its 404 -> drift.revive; the role's chain asks its backup meanwhile", "day": "the film goes on (backup, then the revived id)", "told": "drift.switch_text or drift.gone", "mend": ""},
    {"model": "gem_pro", "what": "the film judge, the story's judge and the finished film's own looks (Google Pro)", "names": "tab Models gem_pro (filmjudge.LOOK_ROLE)",
     "lines": ("film_judge", "story_judge", "stranger"), "calls": ("video:gem_pro",), "notices": "Google's page of ending models, weekly (drift.judge_ends); models.ask's 404 on the day",
     "day": "the successor that passed the small proof before the end takes over (judgenext); none = films wait until one passes", "told": "one line; one card under 14 days with none proven", "mend": "parts 1 and 2"},
    {"model": "gem_flash", "what": "the look at every picture and clip, the stills look, the bored stranger, the four frames, the film's marks (Google Flash)", "names": "tab Models gem_flash (stillsproof._model)",
     "lines": ("story_looks", "leave_look", "four_frames", "film_marks"), "calls": ("vision", "video:gem_flash"), "notices": "as gem_pro", "day": "as gem_pro", "told": "as gem_pro", "mend": "parts 1 and 2"},
    {"model": "picture maker", "what": "every picture, every new person's sheet and the cover (sellers kinds pic_google and, for a long film's painted cover over the stage drawing, pic_google_wide)", "names": "samplekinds.KINDS pic_google / pic_google_wide (newpicture.py, another helper's, is to name it)",
     "lines": ("pictures", "cover"), "calls": ("sell:pic_google", "sell:pic_google_wide"), "notices": "sellers.buy: a 404 -> sellers._next_picture (the newest on Google's list)", "day": "the newest picture model draws, booked at the kind's bound; a painted cover whose maker is away falls back to the drawn cover",
     "told": "sellers._new_maker (one line, once)", "mend": ""},
    {"model": "clip makers", "what": "the moving clips, one maker a film (storypics.StandIn.CLIPS)", "names": "storypics.StandIn.CLIPS; cell CLIP_GONE",
     "lines": ("hero_clips", "first_clip"), "calls": tuple(f"sell:{k}" for k in ("clip_heygen_768_5s", "clip_h3turbo_768_3s")), "notices": "StandIn.clips: a 404 / 410 / 'not found' answer; scout.makers_week weekly",
     "day": "the next film is made by the other maker; both gone = the film waits with its pictures kept", "told": "one line; both gone = one card", "mend": "part 3"},
    {"model": "voice", "what": "every line spoken (ElevenLabs on fal, pinned version; or Google's voice when his cell says so)", "names": "cell SHORT_VOICE_D (kind and voice), cell ELEVEN_MODEL -> eleven.TTS; gem_tts for voice_google; cell VOICE_SECOND names the model that follows",
     "lines": ("voice",), "calls": ("voice_job",), "notices": "eleven.speak: two 'gone' answers an hour apart (voice_refused); JOB 66: the weekly look at fal's list (scout.makers_week)",
     "day": "VOICE_SECOND named: the next film is spoken whole by that model, the same narrator; empty: the Short waits for its voice (three days, then the next of his three voices is asked, which a gone model refuses too); no picture is paid before the voice",
     "told": "eleven.voice_card names the voices only; JOB 66: one card that names the model when fal no longer lists it", "mend": "part 4: the weekly look and its card (the voice is never changed by it); 1 Jan 2027: the second model"},
    {"model": "sounds and music", "what": "the sound under a story film", "names": "storysound: our own recordings (data) and tune() by code; eleven.SFX / eleven.MUSIC are bought only for the older Short forms (shortab.short_bed)",
     "lines": (), "calls": (), "notices": "nothing to notice: no model is called for a story film's sound", "day": "unchanged", "told": "nobody", "mend": ""},
    {"model": "translator", "what": "a film's title and description in its first languages", "names": "models.ROUTES localize -> tab Models",
     "lines": ("short_localize",), "calls": ("text:localize",), "notices": "models.ask -> drift", "day": "the film goes out in English; its languages wait", "told": "drift", "mend": ""},
    {"model": "viewer answers", "what": "answers to viewers in a film's first two days (after it is public)", "names": "models.ROUTES viewer_answer",
     "lines": ("answers",), "calls": ("text:viewer_answer",), "notices": "models.ask -> drift", "day": "the film is already out; answers wait", "told": "drift", "mend": ""},
)


def row_of(key):
    """The row that pays a story film's cost line `key` (or one of its call keys), or None."""
    return next((r for r in TABLE if key in r["lines"] or key in r["calls"]), None)


def unlisted(lines):
    """Pure: the paid lines of a story film (the one cost model's) that stand in no row of TABLE - each is a model whose end nobody has thought through."""
    return sorted({x["key"] for x in lines if (x.get("inr") or x.get("calls")) and not row_of(x["key"]) and not any(row_of(c) for c in (x.get("calls") or {}))})


def voice_ended(mid, status):
    """JOB 66 part 4: fal's list no longer has the pinned voice model as active. ONE card that names the model; the voice is never changed by it."""
    from whatifs import eleven as EL, notify as NT
    kind = next((k for k in VOICES if EL.TTS[k[9:]] == mid), "")
    if voice_second(kind):      # 1 Jan 2027: a second model stands ready: it speaks by itself once this one refuses
        return "" if voice_gone(kind) else NT.send("text_model_new", f"fal says the voice of your films ({mid}) is {status}. The day it stops, a second voice service speaks for your films by itself, with the same narrator. Nothing for you to do.",
                                                   default="the second model takes over by itself", dedupe_key=f"voice_ending|{mid}|{status}")
    return NT.send("model_dead", f"The voice model of your films ({mid}) is {status} on fal's list. No other voice speaks in its place by itself, so the films wait for it; "
                   "a new voice model is chosen only by ear: give this card to a coding assistant.", default="the films wait for their voice", dedupe_key=f"voice_model|{mid}")


# ------------------------------------------------------------------ 1 Jan 2027: the second voice model (cell VOICE_SECOND), for the day fal ends the first one
VOICES = ("voice_el_v4", "voice_el_turbo")      # the kinds the film road can speak with (storyvoice.speak); eleven.TTS holds each one's address
VOICE_APART_H, VOICE_WINDOW_H = 1, 48           # two refusals so far apart are an end; one so long after the last begins anew
_LOST = re.compile(r"\bsubmit (?:404|410)\b|\b(?:application|endpoint|model)\b[^\n]{0,60}?\bnot found\b", re.I)      # media.fal_run's own words: "fal submit 404: Application ... not found"
_NO_END = re.compile(r"\bvoice\b|\b(?:401|402|403|429|5\d\d)\b|balance|quota|rate limit", re.I)      # a refused voice, a key, the money, a busy seller

def _voices_out():
    """{voice kind: [its first refusal, its last, the day it counted as ended or ""]} (cell VOICE_REFUSED); what cannot be read = nothing."""
    try: v = json.loads(S("VOICE_REFUSED") or "{}")
    except ValueError: v = {}
    return {k: x for k, x in v.items() if k in VOICES and isinstance(x, list) and len(x) == 3 and parse_iso(x[0]) and parse_iso(x[1])} if isinstance(v, dict) else {}

def _voices_put(d): set_setting("VOICE_REFUSED", json.dumps(d, sort_keys=True, separators=(",", ":")) if d else "")

def voice_gone(kind): return bool((_voices_out().get(kind) or ["", "", ""])[2])

def voice_second(kind):
    """The model that speaks when `kind` has ended: cell VOICE_SECOND, another one of VOICES that is not gone itself; "" = none."""
    k = str(S("VOICE_SECOND") or "").strip(); return k if k in VOICES and k != kind and kind in VOICES and not voice_gone(k) else ""

def voice_kind(kind):
    """The voice kind that speaks now: `kind`, or the second once it has ended."""
    return voice_second(kind) or kind if voice_gone(kind) else kind

def voice_refused(mid, why, now=None):
    """eleven.speak heard `why` from the model `mid`: is it an end? Noted; the second one an hour or more after the first makes it one, and he is told once. True = a second model stands ready, so the narrator is not called refused."""
    from whatifs import eleven as EL, notify as NT
    kind = next((k for k in VOICES if EL.TTS[k[9:]] == mid), "")
    if not kind or _NO_END.search(str(why)) or not (ended([why]) or _LOST.search(str(why))): return False
    now = now or now_utc(); d = _voices_out(); was = d.get(kind); two = voice_second(kind)
    if was and was[2]: return bool(two)
    first = parse_iso(was[0]) if was and now - parse_iso(was[1]) <= dt.timedelta(hours=VOICE_WINDOW_H) else now
    over = now - first >= dt.timedelta(hours=VOICE_APART_H); d[kind] = [iso(first), iso(now), f"{now:%Y-%m-%d}" if over else ""]; _voices_put(d)
    log(f"the voice model {mid} answered that it is gone" + (": it counts as ended" if over else ": asked again later, a second such answer an hour on ends it"), "WARN")
    if over and two:
        NT.send("text_model_new", f"The seller has ended the voice model of your films ({mid}). From the next film on a second model ({EL.TTS[two[9:]]}) speaks, with the same narrator; a film whose voices were half spoken is spoken again whole. Nothing for you to do.",
                default="the second model speaks", dedupe_key=f"voice_second|{kind}|{now:%Y-%m}")
    return bool(two)

def voice_back(kind):
    """fal lists the model again, or it spoke: its refusals are forgotten, and the next film speaks with it."""
    d = _voices_out(); was = d.pop(kind, None)
    if not was: return False
    _voices_put(d)
    if was[2]: log(f"the voice model {kind} is there again: the next film speaks with it", "WARN")
    return True
