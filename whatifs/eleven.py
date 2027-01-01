"""ElevenLabs bought through fal (no account of its own): the voice on Eleven v4 with the service's own word timings, a Short's music bed and its two moment sounds; Google's voice is the long videos' whole stand-by. See docs/CURRENT/SYSTEM.md."""
# The tools list, PART V with its AMENDMENT 1 (his items 624, 629, 632). Read on 11 Dec 2026 on fal's own pages and its model listing
# (api.fal.ai/v1/models, expand=openapi-3.0, the listing scout.fal_schema reads):
# - elevenlabs/tts/eleven-v4, "$0.08 per 1000 character", Commercial use: text (at most 5,000 characters; "Supports audio tags such as [whispering]"),
#   voice (one of the names the schema lists, or "an ElevenLabs voice ID": read again 22 Dec 2026), stability (0.5), similarity_boost (0.75), seed, language_code,
#   output_format (pcm_24000 among them), apply_text_normalization, timestamps (true/false: "character-level timing" in the input, "for each word"
#   in the output, its items untyped) -> audio.url and timestamps. No previous-text field: a long narration keeps one voice, one seed, one stability.
# - elevenlabs/tts/eleven-v4-turbo: the same schema (tags and timestamps listed), "$0.04 per 1000 character".
# - elevenlabs/sound-effects/v3: text (450), duration_seconds 0.5-30, prompt_influence, loop -> audio.url, "$0.002 per second", Commercial use.
# - elevenlabs/music/v2.5: prompt (4,100), music_length_ms 3,000-600,000, force_instrumental -> audio.url, "$0.6 per output audio minute", rounded UP
#   to the minute, Commercial use.
# - fal-ai/elevenlabs/text-to-dialogue/eleven-v3 is Eleven v3 with no timestamps: not used (two speakers = a request for each speaker's run).
# ElevenLabs' own v4 page (best practices): audio tags [whispers] [sighs] [exhales] [curious] [excited] [laughs] ...; "Capitalization increases
# emphasis"; no SSML. Only those tags are written (TAGS_USED); pace stays the pipeline's own pauses (the schema has no speed).
from __future__ import annotations
import contextlib, datetime as dt, difflib, hashlib, io, json, math, os, re, subprocess, threading
import numpy as np
from whatifs.core import S, env, log, cost, FAKE, WORK, scrub, month_entries, now_utc, iso, parse_iso, store, set_setting, safe_append, flush_costs, DEFAULTS

SR = 24000
TTS = {"v4": "elevenlabs/tts/eleven-v4", "turbo": "elevenlabs/tts/eleven-v4-turbo"}      # the models that speak: pinned (model_id)
SFX = "elevenlabs/sound-effects/v3"
MUSIC = "elevenlabs/music/v2.5"
TEXT_MAX = 5000                                         # the schema's maxLength of `text`
# LASTING VOICES (22 Dec 2026). ElevenLabs' own help page "What are Default voices?" (read that day): every Default voice (George, Brian, Chris, Liam, Alice,
# Jessica ...) expires on 31 December 2026; its "Infinity" voices "have an infinite notice period". The page's table, whole: the name a cell, a card and a
# timeline show -> (the id the seller is asked with, the Default voice it follows). Only _voice_id() turns a name into its id, at the request itself.
LASTING = {"Eldrin": ("6WwXjDDEMyNmFG95zycZ", "George"), "Sawyer": ("8dEUmyPMdDdK91vboYih", "Brian"), "Darian": ("gOupLcAkjEnguROwi4oS", "Roger"),
           "Finley": ("fnYMz3F5gMEDGMWcH1ex", "Daniel"), "Caleb": ("AaOhDHYJ1XLZk74lXhdE", "Chris"), "Lawrence": ("ktkP7Nsj67dw2zcplQYt", "Liam"),
           "Eddie": ("l7kNoIfnJKPg7779LI2t", "Eric"), "Warren": ("7QN34D2r3hCNwbOYIeK0", "Will"), "Wyatt": ("FrS6cKLB1wg4WYgPa9GW", "Bill"),
           "Baxter": ("jSuBIjxMKhqIfb0wCK1F", "Charlie"), "Callum": ("fs2OqxduwXgp9foh2xjK", "Callum"), "Kaelen": ("10NkTYmU7tSz3Kkl3Lex", "Harry"),
           "Alicia": ("BFd5oBc2DDna33pSi4Gf", "Alice"), "Jade": ("g7LVvkPWALzPxOQbF6OE", "Jessica"), "Elara": ("WQP7cQUF5aAS6Axh5yaa", "Laura"),
           "Talia": ("OZ0L6eISlOejga3XjDFt", "Sarah"), "Maisie": ("QtY3JBOUKEB5xzrRfOKc", "Matilda"), "Florence": ("22N9cF8z0o7y23njdyaY", "Lily"),
           "Elowen": ("dvbL7qkNGZY1IqPGZAjM", "River")}
ENDS = {old: new for new, (_id, old) in LASTING.items() if old != new}      # a Default voice -> the lasting one that follows it
DEFAULT_VOICE = str(DEFAULTS["SHORT_VOICE_D"][0]).partition("|")[2]      # his pick for the Shorts, named in ONE place (core.py, cell SHORT_VOICE_D); any voice nobody knows falls to it
DOC_VOICES = tuple(LASTING)                             # the voices known here when fal's live schema cannot be read
SHORT_PICKS = ("Darian", "Sawyer", "Eldrin")            # his ear, 22 Dec 2026 (item 1057): who speaks a Short, in this order - a refused voice's place is taken by the next one
WOMEN = ("Alicia", "Jade", "Elara", "Talia", "Maisie", "Florence")      # the lasting voices that are women
CLOSEST = {"Eldrin": "Sawyer", "Sawyer": "Darian", "Darian": "Sawyer", "Finley": "Eldrin", "Caleb": "Eddie", "Lawrence": "Warren", "Alicia": "Elara", "Jade": "Talia", "Elara": "Jade", "Florence": "Alicia", "Wyatt": "Caleb"}      # a long video's ONE stand-in
TAGS_USED = ("[whispers]", "[sighs]", "[exhales]", "[curious]", "[excited]", "[laughs]")      # each one on ElevenLabs' v4 list
MOOD = {"A": "Beat-led instrumental underscore for a short science story: a dry, tight pulse of drums, plucked notes and short bass notes that builds "
             "tension, then awe; minor key; no sustained pads, no held chords, no drones; steady and unobtrusive so a voice can speak over it; no vocals",
        "B": "Beat-led tense instrumental underscore: a dry ticking pulse of drums, plucked notes and short bass notes, calm at first, then tightening "
             "steadily; minor key; no sustained pads, no held chords, no drones; steady and unobtrusive so a voice can speak over it; no vocals"}      # UPDATE 1 U13: hits are drier (a held-note bed under 5 of 20 hits, 15 of 24 non-hits)
KEEPS = {"C": "A"}      # PART B C (the desk's ruling 2, 12 Dec): a format that never buys a sound - the whole story takes the pieces kept for A's mood
SOUND = {"rise": "A cinematic riser that swells and builds tension upward into an impact; no music, no voices",
         "hit": "A deep cinematic boom hit with a heavy wooden gavel strike and a short ringing tail; no music, no voices"}

class ElevenFailed(RuntimeError):
    """The ElevenLabs voice could not voice the narration: the WHOLE narration goes to Google's voice (voice.narrate)."""

class ElevenRefused(ElevenFailed):
    """The money door refused the narration (the month's stop, fal's credit, the month closed): told by the month's note, never counted as the tool
    failing (missed)."""

class ElevenFlagged(ElevenFailed):
    """1 Jan 2027: the seller's content checker refused the WORDS of this request (whatever field it names): no word against the voice, nothing is waited for, no other voice is asked, the same words are not sent again."""

# ---------------------------------------------------------------- the switch
_FORCE = threading.local()
class forcing:
    """with eleven.forcing("eleven", "turbo"): ... / forcing("google") - the voice trial's takes: the engine (and model, voice) for the work inside."""
    def __init__(self, engine, model=None, voice=None): self.v = (engine, model, voice)
    def __enter__(self): self.was = getattr(_FORCE, "v", None); _FORCE.v = self.v; return self
    def __exit__(self, *a): _FORCE.v = self.was; return False

def _forced(): return getattr(_FORCE, "v", None)

def picked():
    """The engine pick (cell VOICE_ENGINE_PICK, shipped 'eleven') with fal's key present and the paid engine in use. FALSE = today's voice, byte for byte."""
    f = _forced()
    if f: return f[0] == "eleven" and bool(env("FAL_KEY"))
    if str(S("VOICE_ENGINE_PICK") or "").strip().lower() != "eleven" or not env("FAL_KEY"): return False
    return str(S("TTS_ENGINE") or "gemini").strip().lower() == "gemini"

_READ = threading.local()
def wanted(note=True, short=False):
    """ElevenLabs speaks: picked, the month's ElevenLabs money (month_usd) under its stop (ELEVEN_MONTH_USD) and the month not closed; past the stop
    Google's voice speaks and ONE plain note a month tells him (note=True). The TV join (Duet job 11 T-5): once that note is out, the month is
    closed - Google's voice speaks until the 1st, as the note says, even when a smaller narration would still fit. The month's money read here is
    the one read of this narration (TV1 b: the narration's purse takes it). short=True (item 874: no other voice speaks a Short): the Shorts' own stop
    (short_stop_usd) - the long videos' note never closes the month for them."""
    if not picked(): return False
    spent = month_usd(); _READ.v = (now_utc().strftime("%Y-%m"), spent, store())
    if short: return spent < short_stop_usd()
    if spent < S("ELEVEN_MONTH_USD", float) and not _closed(): return True
    if note: _note_month()
    return False

def _closed():
    """Has this month's stop note gone out (voice_month|YYYY-MM)? Then Google's voice speaks until the 1st (the note's own words)."""
    key = f"voice_month|{now_utc().strftime('%Y-%m')}"
    try: return any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions"))
    except Exception: return False

def sound_on():
    """A Short's music bed and moment sounds from ElevenLabs: ELEVEN_SOUND_ON with fal's key present."""
    return S("ELEVEN_SOUND_ON", bool) and bool(env("FAL_KEY"))

# ---------------------------------------------------------------- the model, found live
_LIVE = {}
def model_id(kind=None):
    """The endpoint of the voice model `kind` ('v4' | 'turbo'; None = his pick, cell ELEVEN_MODEL): always the pinned one (TTS). ONE VOICE (24 Dec
    2026): a newer version is another voice to the ear, so it never speaks by itself - he is told once that it exists (newer)."""
    f = _forced(); kind = str(kind or (f[1] if f and f[1] else "") or S("ELEVEN_MODEL") or "v4").strip().lower()
    return TTS["turbo" if kind == "turbo" else "v4"]

def newer():
    """ONE VOICE: does fal's listing hold a newer version of the voice model in use? ONE plain line for each version, read or not (called by the weekly tool scout). Never raises."""
    if FAKE: return ""
    try:
        from whatifs import scout as SC, notify as NT
        pat = re.compile(r"^elevenlabs/tts/eleven-v(\d+(?:\.\d+)?)(-turbo)?$"); mine = pat.match(model_id())
        h = {"Authorization": f"Key {env('FAL_KEY')}"} if env("FAL_KEY") else {}
        ms = SC._get(f"{SC.FAL}/models", [("q", "elevenlabs"), ("limit", "50")], h).get("models") or []
        got = [m_.group(1) for m in ms for m_ in [pat.match(str(m.get("endpoint_id") or ""))] if m_ and m_.group(2) == mine.group(2) and str((m.get("metadata") or {}).get("status") or "active") == "active"]
        v = max(got, key=float, default="0"); key = f"newer_voice|{v}"
        if float(v) <= float(mine.group(1)) or any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return ""
        return NT.send("voice_month", f"The maker of your films' voice has a newer version of it (version {v}). Nothing changes: your films keep version {mine.group(1)}, the voice you picked by ear. "
                       "Nothing for you to do.", tier="week", dedupe_key=key) or key
    except Exception as e: log(f"the ElevenLabs voice models were not read on fal's listing ({scrub(e)[:120]})", "WARN"); return ""

def _schema_input(mid):
    """The input properties of `mid` on fal's listing ({} offline or when it cannot be read)."""
    if FAKE: return {}
    try:
        from whatifs import scout as SC
        doc = SC.fal_schema(mid) or {}
        return next((v.get("properties") or {} for k, v in ((doc.get("components") or {}).get("schemas") or {}).items() if k.endswith("Input")), {})
    except Exception: return {}

def live_voices(mid):
    """The voice names the model's live schema lists (its examples and its default), else DOC_VOICES itself (the list could not be read)."""
    if "v:" + mid not in _LIVE:
        p = _schema_input(mid).get("voice") or {}
        names = [str(x) for x in (p.get("examples") or [])] + ([str(p["default"])] if p.get("default") else [])
        _LIVE["v:" + mid] = tuple(dict.fromkeys(names)) or DOC_VOICES
    return _LIVE["v:" + mid]

def turbo_ok():
    """Does the Turbo model's page list the audio tags and the timestamps (the voice trial's take 2)? Offline: its schema as read 11 Dec (yes)."""
    if FAKE: return True
    p = _schema_input(model_id("turbo"))
    return "timestamps" in p and "audio tags" in str((p.get("text") or {}).get("description") or "").lower()

def voice_name(v):
    """The name of a voice as he reads it: a lasting voice's id, or a known name in any case, is its name; any other word stays as it is."""
    v = str(v or "").strip()
    return next((n for n in list(LASTING) + list(ENDS) if v.lower() == n.lower() or n in LASTING and v == LASTING[n][0]), v)

# 1 Jan 2027: A CHILD'S OWN VOICE. The lasting voices hold no child. These stand in the seller's library: young by themselves, nothing is bent; yet such a voice can be taken away on any day (its help page), so each has another behind it
# that speaks the moment the seller does not give it, the last of them a lasting one made younger (storyvoice.lifts_of): no wait, no card. name -> (id, who stands behind it). Cell VOICE_CHILD_OWN names the one in use:
# Lola, first of four with both outside listeners (1 Jan 2027: "closest to a real child"); Gigi was heard as a grown-up playing one, yet less worked on than the bent voice.
KIDS = {"Lola": ("mHX7OoPk2G45VMAuinIt", "Gigi"), "Gigi": ("n7Wi4g1bhpw4Bs8HK5ph", "Jade")}
KID_NOTE = "ElevenLabs did not give the child's voice"      # ... and no piece is spoken again for it (comicfilm.speak): the next answer would be the same
def child_voice(): return n if (n := str(S("VOICE_CHILD_OWN") or "").strip()) in KIDS else ""
def _voice_id(name): return LASTING[name][0] if name in LASTING else KIDS[name][0] if name in KIDS else name      # what the seller is asked with: a lasting voice by its id, one of fal's own names as it is

def stand_in(out, short=False):
    """LASTING VOICES: who speaks next once the voices `out` were refused (the first of them is the voice that was asked); '' = nobody is left. A Short:
    the next of SHORT_PICKS; a figure of a story ("figure"): the one closest to it. A long video: ONE voice - the lasting one that follows an old voice, or the closest to a lasting one."""
    if short and short != "figure" and _TELLS and voice_name(_TELLS[-1]) == out[0]: return next((v for v in (CLOSEST.get(out[0]), *(("Elara", "Florence", "Alicia") if out[0] in WOMEN else SHORT_PICKS)) if v and v not in out), "")      # a woman's story stays with a woman
    if short and short != "figure": return next((v for v in SHORT_PICKS if v not in out), "")
    if short and len(out) == 1:      # a figure: never the one who tells the film (26 Dec 2026)
        tells = short_voice() or DEFAULT_VOICE; return next((v for v in (CLOSEST.get(out[0]), "Caleb", "Eddie", *LASTING) if v and v != tells and v not in out), "")
    return "" if len(out) > 1 else ENDS.get(out[0]) or CLOSEST.get(out[0], DEFAULT_VOICE)

_GONE, _CARD = {}, threading.Lock()
def spoken(voice):
    """The voice that speaks when `voice` is asked in this job: itself, or the stand-in that spoke once the seller refused it (one narration, one voice)."""
    return _GONE.get(voice, voice) if _GONE.get("of") is store() else voice

def _gone(out, alt):
    if _GONE.get("of") is not store(): _GONE.clear(); _GONE["of"] = store()      # this job's store: never another job's (or another test's), as _slow
    _GONE.update({v: alt for v in (*out, *(k for k, w in _GONE.items() if k != "of" and w in out))})      # who stood in for another and is gone too: that one goes straight to the last

# ONE VOICE (24 Dec 2026, the steady recipe): a refusal is often a passing error, and another voice is HEARD. So a Short waits for its voice (shorts2.VOICE_WAIT_H) for 12 hours (25 Dec 2026; it was three days); only then the next one speaks, and it stays.
REFUSED_H, REFUSED_GAP_H = 12, 48      # hours a refused voice is waited for; a refusal so many hours after the one before it (a pause, one passing error long ago) begins the 12 hours anew
def _out():
    """What cell SHORT_VOICE_OUT holds: {a refused voice: [its first refusal, its last]} while it is waited for, {a figure's voice: the one that took its place for good}."""
    try: d = json.loads(S("SHORT_VOICE_OUT") or "{}"); return d if isinstance(d, dict) else {}
    except ValueError: return {}

def _out_put(d): set_setting("SHORT_VOICE_OUT", json.dumps(d, separators=(",", ":")) if d else "")

def _waits(voice):
    """The seller refused a Short's voice just now: is it still waited for? The refusal is noted. False = the 12 hours are over, or its stand-in spoke in this job already."""
    if spoken(voice) != voice: return False
    now = now_utc()
    with _CARD:
        d = _out(); was = [parse_iso(x) for x in d[voice]] if isinstance(d.get(voice), list) else []
        first = was[0] if len(was) == 2 and all(was) and now - was[1] <= dt.timedelta(hours=REFUSED_GAP_H) else now
        d[voice] = [iso(first), iso(now)]; _out_put(d)
    return now - first < dt.timedelta(hours=REFUSED_H)

def _heard(voice):
    """It spoke: its refusals before are forgotten."""
    if isinstance(_out().get(voice), list):
        with _CARD: d = _out(); d.pop(voice, None); _out_put(d)

def _stays(out, alt, only):
    """After the 12 hours `alt` spoke for out[0]: it keeps the place, and nothing goes back by itself - the Shorts' own voice in his cell SHORT_VOICE_D (when that names the refused one), a figure's in SHORT_VOICE_OUT."""
    with _CARD:
        d = _out(); d.pop(out[0], None)
        if only == "figure": d[out[0]] = alt
        _out_put(d)
        from whatifs import looks as LK
        kind, name = LK.voice_pick()
        if only != "figure" and voice_name(name) == out[0]: set_setting("SHORT_VOICE_D", f"{kind}|{alt}")

def figure_voice(name):
    """A story figure's voice: `name`, or the one that took its place for good."""
    alt = _out().get(name); return alt if isinstance(alt, str) and alt in LASTING else name

def resolve(name, mid, notes=None):
    """The voice `name`: a lasting one, or one the model lists; else its stand-in (a Default voice fal no longer lists: the lasting one that follows it) -
    a note and the card, never a failure."""
    n = voice_name(name)
    if spoken(n) != n: return spoken(n)                                # told once a job: never a card, a note and a Sheet read a request
    live = live_voices(mid); low = {v.lower(): v for v in live}
    if n in LASTING or live is DOC_VOICES and n in ENDS: return n      # a list that could not be read calls no voice gone: the seller's own answer decides (speak)
    if n.lower() in low: return low[n.lower()]
    alt = stand_in([n])
    msg = f"ElevenLabs voice {n or '(none)'} is not listed for {mid}: the closest, {alt}, speaks"
    log(msg, "WARN")
    if notes is not None: notes.append(msg)
    if n: _gone([n], alt); voice_card([n], alt, False, listed=False)
    return alt

def voice_card(out, alt, short, episode=None, listed=True):
    """LASTING VOICES: ONE card for a voice in use that the seller refused or no longer lists - which voice, what the pipeline did, what he can tap
    (kind voice_gone; one open row a voice). out = the refused voices, the one in use first; alt = who spoke instead, '' = nobody was left. Names
    only, never an id. Never raises."""
    voice, also = out[0], " and ".join(out[1:])
    try:
        from whatifs import notify as NT
        whose = "a figure in your story Shorts" if short == "figure" else "your Shorts" if short else "your long videos"; why = " ElevenLabs set 31 December 2026 as the last day of its old voices." if voice in ENDS else ""
        what = f"ElevenLabs did not take {voice}, the voice of {whose}" + (f", for {REFUSED_H} hours." if short else ".") if listed else f"{voice}, the voice of {whose}, is no longer on the seller's list."
        did = ("from now on " if short else "") + f"{alt} speaks for {whose} instead" + (f" ({also} was refused too)" if also else "") if alt else (f"{also} {'were' if len(out) > 2 else 'was'} refused too" if also else "no other voice is left") \
            + f", so {'the Short waits and is tried again' if short else 'the video keeps the stand-by voice'}"
        tap = ([(f"Keep {alt}", f"VOICE {alt}")] if alt else []) + [(f"Use {v}", f"VOICE {v}") for v in SHORT_PICKS if v != alt and v not in out] if short and short != "figure" else []
        with _CARD:                                                    # the requests of one narration run side by side: the first writes the card, the next find it open
            return NT.send("voice_gone", f"{what}{why} What was done: {did}. Nothing was paid twice. "
                           + ("Tap a voice for your Shorts; without a tap nothing else changes." if tap else "Nothing for you to do."), tap or [("Noted", "NOTED")],
                           episode=episode, tier="now", default=f"{alt} speaks" if alt else "it is tried again", expires_h=24 * 7,
                           dedupe_key=f"voice_refused|{'figure' if short == 'figure' else 'short' if short else 'long'}|{voice}" + ("" if alt else "|nobody"))
    except Exception as e: log(f"the card about the voice {voice} was not written: {scrub(e)[:120]}", "WARN"); return ""

def _took(out, alt, only, episode):
    """`alt` spoke for the refused voices `out`: known for the rest of the job, kept for good (a Short), and told."""
    _gone(out, alt)
    if only: _stays(out, alt, only)
    voice_card(out, alt, only, episode)

def _voice_answer(row, choice):
    """His tap on that card: the Shorts speak in the voice he named from the next one on (cell SHORT_VOICE_D, its voice kind kept)."""
    from whatifs import looks as LK
    p = str(choice).split(None, 1); v = voice_name(p[1]) if len(p) == 2 and p[0].upper() == "VOICE" else ""
    if v not in LASTING and v not in ENDS: return "noted"
    kind = LK.voice_pick()[0]
    set_setting("SHORT_VOICE_D", f"{kind if (LK.VOICE_KINDS.get(kind) or ('',))[0] == 'eleven' else 'voice_el_v4'}|{v}")
    return f"done: {v} speaks your Shorts from the next one on"

# ---------------------------------------------------------------- the voices of a narration
_TELLS = []      # the voice of the film in the making that is told by somebody else than the cell's narrator (comicfilm.narrator)
@contextlib.contextmanager
def told_by(name):
    """Inside it `name` is the narrator, for the voices, for whom no figure may sound like and for who stands in; "" = the cell's."""
    if name: _TELLS.append(name)
    try: yield
    finally:
        if name: _TELLS.pop()

def short_voice():
    """Item 874 ("Switch to George"): the ElevenLabs voice of EVERY Short, whatever its format - the name in cell SHORT_VOICE_D. '' = the cell names none."""
    from whatifs import looks as LK
    kind, name = LK.voice_pick()
    return (_TELLS[-1] if _TELLS else name) if (LK.VOICE_KINDS.get(kind) or ("",))[0] == "eleven" else ""

def _gender(gvoice):
    try:
        from whatifs import cast as CAST
        return next((str(r.get("gender") or "").strip().lower() for r in CAST.rows(active_only=False) if str(r.get("voice") or "").strip() == str(gvoice or "").strip()), "")
    except Exception: return ""

def speakers(blend, speaker_blends, seed):
    """{ROLE: voice name}. A Short's guide: the voice his ear chose (item 874; short_voice). The voice trial, and a Short while that cell names Google's
    voice: the format's cell (ELEVEN_VOICE_A; ELEVEN_VOICE_B for B and every other format).
    A long video: DIRECTOR from ELEVEN_VOICE_DIRECTOR, every other role from ELEVEN_VOICE_SKEPTIC, each 'male|female' by the cast member's gender."""
    roles = dict(speaker_blends or {}) or {"NARRATOR": blend}
    f = _forced()
    if str(seed or "").endswith("|short") or str(seed or "").startswith("voice_trial|"):
        from whatifs import formats as FMT
        v = (f[2] if f and f[2] else "") or (short_voice() if str(seed).endswith("|short") else "") or str((S("ELEVEN_VOICE_A") if FMT.short_current() in ("A", "C") else S("ELEVEN_VOICE_B")) or "").strip() or DEFAULT_VOICE      # PART B C: the whole story speaks in A's voice
        return {str(k).upper(): v for k in list(roles) + ["NARRATOR"]}
    out = {}
    for role, b in roles.items():
        cell = str((S("ELEVEN_VOICE_DIRECTOR") if str(role).upper() in ("DIRECTOR", "NARRATOR") else S("ELEVEN_VOICE_SKEPTIC")) or "")
        male, _, female = cell.partition("|")
        out[str(role).upper()] = (female.strip() if _gender(getattr(b, "gvoice", "")) == "female" and female.strip() else male.strip()) or DEFAULT_VOICE
    if out.get("SKEPTIC") and out.get("SKEPTIC") == out.get("DIRECTOR"):      # two roles never share one voice
        male, _, female = str(S("ELEVEN_VOICE_SKEPTIC") or "").partition("|"); out["SKEPTIC"] = (female if out["SKEPTIC"] == male.strip() else male).strip() or out["SKEPTIC"]
    out.setdefault("NARRATOR", out.get("DIRECTOR") or next(iter(out.values())))
    return out

# ---------------------------------------------------------------- what is said: the direction as the model's own tags
def tags(u):
    """The audio tags of a line (TAGS_USED only): a directed whisper, a breath or sigh or laugh, the curious or excited lines."""
    if getattr(u, "mark", None) is not None: return [u.mark] if u.mark else []      # a story's line brings its own one (storyvoice.MARKS)
    d = str(getattr(u, "direction", "") or "").lower(); loud = int(getattr(u, "loud", 0) or 0)
    w = set(getattr(u, "curve", None) or []) | set(getattr(u, "events", None) or []) | {str(getattr(u, "tag", "none") or "none")}
    out = []
    if w & {"breath", "exhale"}: out.append("[exhales]")
    if "sigh" in w: out.append("[sighs]")
    if w & {"laugh", "chuckle"}: out.append("[laughs]")
    if loud <= -2 or w & {"whisper", "hushed"} or "whisper" in d: out.append("[whispers]")
    elif "curious" in d: out.append("[curious]")
    elif "wow" in w or "excited" in d or "amazed" in d: out.append("[excited]")
    return list(dict.fromkeys(out))

def say(u):
    """The words of one line as they are sent: its tags, then its text with the stressed word in capitals (captions keep unit.text)."""
    from whatifs.tts_gemini import _clean
    t = _clean(getattr(u, "sent", None) or u.text); st = str(getattr(u, "stress", "") or "").strip()
    if st: t = re.sub(r"\b" + re.escape(st) + r"\b", lambda m: m.group(0).upper(), t, count=1, flags=re.IGNORECASE)
    return (" ".join(tags(u)) + " " + t).strip()

def chunks(units, limit):
    """Consecutive lines in requests of <= limit characters, cut preferably at a paragraph; each speaker's run of lines its own request. [[indexes]]."""
    out, cur, n = [], [], 0
    for i, u in enumerate(units):
        w = len(say(u)) + 1
        if cur and (n + w > limit or (getattr(u, "new_para", False) and n >= limit * 0.6)): out.append(cur); cur, n = [], 0
        cur.append(i); n += w
    if cur: out.append(cur)
    runs = []
    for c in out:
        for i in c:
            if runs and runs[-1][0] in c and str(units[runs[-1][-1]].speaker).upper() == str(units[i].speaker).upper(): runs[-1].append(i)
            else: runs.append([i])
    return runs

def by_speaker(units, limit):
    """All that one speaker says in one request (<= limit characters), whoever speaks between: a story's voice goes through the film in one breath. [[indexes]]."""
    who = {}
    for i, u in enumerate(units): who.setdefault((str(u.speaker).upper(), getattr(u, "take", None)), []).append(i)      # T1: a narrator passage is a request of its own (breath.py)
    return [[ids[j] for j in g] for ids in who.values() for g in chunks([units[i] for i in ids], limit)]

# ---------------------------------------------------------------- the reply: audio and the service's own timings
def _norm(w): return re.sub(r"[^a-z0-9']", "", str(w).lower())

def word_list(ts):
    """The reply's timestamps as [(word, start, end)]: word items or character items (a list, or ElevenLabs' characters / *_times_seconds arrays);
    the audio tags taken out. [] when there are none."""
    if not ts: return []
    parts = [x["alignment"] if isinstance(x.get("alignment"), dict) else x for x in ([ts] if isinstance(ts, dict) else ts) if isinstance(x, dict)]
    if isinstance(ts, dict) or any("characters" in x for x in parts):      # the real reply is a LIST of such pieces, one text with times that run on (24 Dec 2026)
        items = [{"text": c, "start": s, "end": e} for x in parts for c, s, e in zip(x.get("characters") or [], x.get("character_start_times_seconds") or [], x.get("character_end_times_seconds") or [])]
    else: items = parts
    def get(x, *ks): return next((x[k] for k in ks if x.get(k) is not None), None)
    rows = []
    for x in items:
        t, s, e = get(x, "text", "word", "token", "character", "char"), get(x, "start", "start_time", "start_s", "start_seconds", "start_time_seconds"), get(x, "end", "end_time", "end_s", "end_seconds", "end_time_seconds")
        if t is not None and s is not None and e is not None: rows.append((str(t), float(s), float(e)))
    if rows and all(len(t) <= 1 for t, _, _ in rows):                       # character level: a word is a run between blanks
        words, cur, tag = [], [], False
        for t, s, e in rows + [(" ", 0.0, 0.0)]:
            tag = tag or t == "["      # an audio tag of several words is none of the line's
            if tag: tag = t != "]"; continue
            if t.strip(): cur.append((t, s, e))
            elif cur: words.append(("".join(c[0] for c in cur), cur[0][1], cur[-1][2])); cur = []
        rows = words
    out = []
    for t, s, e in rows:
        t2 = re.sub(r"\[[^\]]*\]", "", t).strip()
        if t2 and _norm(t2): out.append((t2, s, e))
    return out

LINE_HELD = 0.5             # the TV join (REVIEW1 line 27): at least this share of EACH line's own words must be found in the service's timings

def map_units(wts, unit_words):
    """The service's word timings laid on the lines of one request: [[(word, start, end)] a line] or None when fewer than 80 % of the words match,
    or when ONE line's own words are not there (fewer than LINE_HELD of them: a dropped line is never given a sliver of the take - the TV join).
    Timings with as many words as the lines are taken word for word only when their words are the lines' words (Duet job 10, tools-v (a))."""
    R = [(k, w) for k, ws in enumerate(unit_words) for w in ws]
    if not R or not wts: return None
    a, b = [_norm(w) for _, w in R], [_norm(t) for t, _, _ in wts]; tm = [None] * len(R)
    if len(a) == len(b) and sum(x == y for x, y in zip(a, b)) >= 0.8 * len(a):
        tm = [(s, e) for _, s, e in wts]; hit = [x == y for x, y in zip(a, b)]
    else:
        for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            for j in range(blk.size): tm[blk.a + j] = wts[blk.b + j][1:]
        hit = [x is not None for x in tm]
        if sum(hit) < 0.8 * len(R): return None
    for k, ws in enumerate(unit_words):
        mine = [h for (kk, _w), h in zip(R, hit) if kk == k]
        if mine and sum(mine) < LINE_HELD * len(mine): return None
    if any(x is None for x in tm):
        k = 0
        while k < len(tm):                                                   # a word the timings do not name: placed evenly between its neighbours
            if tm[k] is not None: k += 1; continue
            j = k
            while j < len(tm) and tm[j] is None: j += 1
            lo = tm[k - 1][1] if k else 0.0; hi = tm[j][0] if j < len(tm) else lo + 0.3 * (j - k); step = max(0.0, hi - lo) / (j - k)
            for m in range(k, j): tm[m] = (lo + step * (m - k), lo + step * (m - k + 1))
            k = j
    out = [[] for _ in unit_words]
    for (k, w), (s, e) in zip(R, tm): out[k].append((w, float(s), float(max(e, s))))
    starts = [ws[0][1] for ws in out if ws]
    if any(not ws for ws in out) or any(y < x for x, y in zip(starts, starts[1:])): return None
    return out

QUIET_DB, HOP_S = 32.0, 0.005      # a place of a take is quiet when it lies so far under the loudest of the words beside it; how finely it is looked for
def _quiet_at(a, lo, hi):
    """Where a take is cut between two lines (25 Dec 2026: the seller's word times are up to 0.25 s off, and "So" lost its first 0.15 s to the line before it): the middle of the longest quiet stretch of the AUDIO between
    the seconds lo and hi (only what lies between them counts), and where nothing is quiet the middle of its lowest 30 ms."""
    h = int(HOP_S * SR); n = len(a) // h; i, j = max(0, int(lo / HOP_S)), min(n, int(np.ceil(hi / HOP_S)))
    if j - i < 6: return float(min(max((lo + hi) / 2, 0.0), len(a) / SR))
    p = np.convolve(np.mean(np.asarray(a[:n * h], np.float64).reshape(n, h) ** 2, 1), np.ones(3) / 3, "same"); soft = p < max(p[i:j].max() * 10 ** (-QUIET_DB / 10), 1e-12); best = (0, 0.0); k = i
    while k < j:
        if not soft[k]: k += 1; continue
        s = e = k
        while e < j and soft[e]: e += 1
        best = max(best, (e - s, (s + e) / 2 * HOP_S)); k = e
    return best[1] if best[0] >= 6 else (i + int(np.argmin(np.convolve(p[i:j], np.ones(6), "valid"))) + 3) * HOP_S

def _decode(b, sr, asked=""):
    """Audio bytes as mono float32 at `sr`: a WAV, an MP3 / Ogg / FLAC (through ffmpeg), else raw 16-bit PCM at `sr` (the requested pcm_<sr>).
    T3 (job 26): asked "pcm_*", bytes that are no WAV are read raw, never sniffed (a first sample of -1 is FF FF, an MP3 frame's mark); empty or an
    odd byte count cannot be read (ValueError)."""
    if str(asked).startswith("pcm_") and b[:4] != b"RIFF":
        if not b or len(b) % 2: raise ValueError(f"the raw audio cannot be read ({len(b)} bytes)")
        a, r = np.frombuffer(b, "<i2").astype(np.float32) / 32768.0, sr
    elif b[:4] == b"RIFF":
        import soundfile as sf
        a, r = sf.read(io.BytesIO(b), dtype="float32")
    elif b[:3] == b"ID3" or b[:4] in (b"OggS", b"fLaC") or (len(b) > 1 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0):
        p = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", str(sr), "pipe:1"], input=b, capture_output=True, timeout=300, check=True)
        a, r = np.frombuffer(p.stdout[: len(p.stdout) // 2 * 2], "<i2").astype(np.float32) / 32768.0, sr
    else: a, r = np.frombuffer(b[: len(b) // 2 * 2], "<i2").astype(np.float32) / 32768.0, sr
    if a.ndim > 1: a = a.mean(1)
    if r != sr: a = np.interp(np.arange(int(len(a) * sr / r)) * r / sr, np.arange(len(a)), a)
    return np.asarray(a, np.float32)

def _fetch(url):
    """The bytes of a file fal made: fetched again on a failure, never bought again (media._paid_dl). Offline: the stand-in's file."""
    if FAKE:
        with open(url, "rb") as f: return f.read()
    import tempfile
    from whatifs import media as MD
    p = os.path.join(tempfile.mkdtemp(), "eleven.bin"); MD._paid_dl(url, p)
    with open(p, "rb") as f: return f.read()

# ---------------------------------------------------------------- money: per use, the door before every call
def month_usd(prefix="eleven_"):
    """This month's ElevenLabs money in USD (Cost_Log rows whose item starts with `prefix`, the rows of this job included). The TV join (Duet job 11
    T-2): a request booked "unsettled" (a time-out: no audio came back) does not eat the month's stop - the queue is cut at the first one, so a
    video books at most ELEVEN_WORKERS of them (the month's whole cap still counts every row: costguard)."""
    try: flush_costs()
    except Exception: pass
    mk = now_utc().strftime("%Y-%m"); inr = 0.0; eps = {}
    for r in store().rows("Cost_Log"):
        if not str(r.get("ts", "")).startswith(mk) or r.get("basis") in ("summary", "unsettled"): continue
        it = str(r.get("item") or "")
        if it in ("eleven_tts", "gemini_tts") and str(r.get("episode_id") or ""):      # which voice spoke each narration this month (the month line, TV join (C))
            e = eps.setdefault(str(r["episode_id"]), [str(r.get("ts")), set()]); e[0] = min(e[0], str(r.get("ts"))); e[1].add(it)
        if it.startswith(prefix):
            try: inr += float(r.get("inr") or 0)
            except (TypeError, ValueError): pass
    _SNAP.update(mk=mk, eps=eps, of=store())          # this store's month (a job in production; one test in the suite)
    return inr / (S("USD_INR", float) or 117.0)

_SNAP = {}
MISSED_RUN = 3               # the TV join (C): the month line goes out when this many videos in a row were voiced by the stand-by, or when the new voice is back

def _voices(this=None, engine=None):
    """This month's narrations in order [(seed, 'eleven' | 'google')], from the narration's one read of the Cost_Log (month_usd; none here), `this`
    narration added. A voice trial, a voice check or a lab take is not a video."""
    mk = now_utc().strftime("%Y-%m")
    if _SNAP.get("mk") != mk or _SNAP.get("of") is not store(): month_usd()
    out = sorted((v[0], s, "eleven" if "eleven_tts" in v[1] else "google") for s, v in (_SNAP.get("eps") or {}).items()
                 if s != this and not s.startswith(("voice_trial", "voicecheck", "lab", "castlab")))
    return [(s, e) for _t, s, e in out] + ([(this, engine)] if this else [])

def _month_line(words):
    key = f"voice_missed|{now_utc().strftime('%Y-%m')}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return ""      # ONE line a month, read or not
    from whatifs import notify as NT
    return NT.send("voice_month", words, tier="week", dedupe_key=key) or key

def spoke(seed):
    """The TV join (C): the new voice spoke this narration. If Google's stand-by spoke the video before it, the new voice is BACK: the month's one line
    says so and how many videos the stand-by voiced this month. No Sheet read unless that line is due. Never raises."""
    try:
        v = _voices(seed, "eleven"); standby = [s for s, e in v[:-1] if e == "google"]
        if len(v) < 2 or v[-2][1] != "google": return ""
        n = len(standby)
        return _month_line(f"The new voice is back. This month Google's stand-by voice spoke {n} of your video{'s' if n != 1 else ''} while the new "
                           f"voice could not be reached. Nothing for you to do.")
    except Exception as e: log(f"the voice's month line was not written: {scrub(e)[:120]}", "WARN"); return ""

def usd_1k(mid):
    """USD per 1,000 characters of the voice model `mid`: the price cells from fal's pages, at today's price (scout.moved)."""
    from whatifs import scout as SC
    return (S("PRICE_ELEVEN_TURBO_USD_1K", float) if "turbo" in str(mid) else S("PRICE_ELEVEN_V4_USD_1K", float)) * SC.moved(mid)

def chars(seconds):
    """Characters of `seconds` of narration: WPM_ESTIMATE words a minute, ELEVEN_CHARS_PER_WORD characters a word (the tags inside the margin)."""
    return float(seconds) * S("WPM_ESTIMATE", float) / 60.0 * S("ELEVEN_CHARS_PER_WORD", float)

def voice_inr(seconds, mid=None):
    """Rupees of `seconds` of narration on the ElevenLabs model in use (the cost model's voice line when ElevenLabs speaks)."""
    return chars(seconds) / 1000.0 * usd_1k(mid or model_id()) * S("USD_INR", float)

def short_stop_usd(now=None):
    """Item 874: the month's ElevenLabs stop for a SHORT is its plan, not a fixed figure - every Short of the month (the push's count) and one winner's
    daily ones at the longest Short, and the long videos, each with the cost model's re-takes, and the sound's cap; never under ELEVEN_MONTH_USD.
    What a Short may cost the month is still asked at its own money doors. A plan that cannot be read: the cell."""
    cell = S("ELEVEN_MONTH_USD", float)
    try:
        from whatifs import governor as G, formats as FMT
        n = G.push_shorts(max(1, S("SHORTS_PER_MONTH", int)), now) + S("PUSH_WINNER_DAYS", int); top = max(float(FMT.short_len(f)[1]) for f in FMT.SHORTS)
        takes = (n * chars(top) + G.max_long_videos() * chars(S("RUNTIME_MAX_SEC", float))) * (1 + max(0, S("TTS_RETAKES", int)))
        return max(cell, takes / 1000.0 * usd_1k(model_id()) + S("ELEVEN_SOUND_USD_MONTH", float))
    except Exception as e:
        log(f"the Shorts' voice plan was not read ({scrub(e)[:100]}): the month's stop stands", "WARN"); return cell

def short_unheard(ep, tries):
    """A Short was set aside because its voice could not be had in `tries` tries: ONE plain line a month, never silent. Never raises."""
    try:
        key = f"voice_short|{now_utc().strftime('%Y-%m')}"
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return ""
        from whatifs import notify as NT
        return NT.send("voice_month", f"The voice of your Shorts could not be reached in {tries} tries over three days, so one Short was set aside: no other voice spoke it, "
                       "and its place is made again. Nothing for you to do.", tier="week", dedupe_key=key)
    except Exception as e: log(f"the line about {ep}'s voice was not written: {scrub(e)[:120]}", "WARN"); return ""

def _note_month():
    """ONE plain note a month when the month's ElevenLabs money reached its stop (ELEVEN_MONTH_USD): Google's voice speaks until the 1st."""
    mk = now_utc().strftime("%Y-%m"); key = f"voice_month|{mk}"
    try:
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return      # once a month, read or not
        from whatifs import notify as NT
        NT.send("voice_month", f"This month's money for the new voice (USD {S('ELEVEN_MONTH_USD', float):g}) is used up. Until the 1st your long videos are voiced "
                f"by Google's voice, as before; your Shorts keep their own voice. Nothing for you to do.", tier="week", dedupe_key=key)
    except Exception as e: log(f"the voice's month note was not written: {scrub(e)[:120]}", "WARN")

CLIP_MISSED = ("This month a video got none of its clips' own sounds (the sound service did not answer), so it kept the usual background sound. "
               "Every video tries again. Nothing for you to do.")

def missed(tool, ep=None):
    """The TV join (Duet job 11 T-4; the desk's ruling (C); TOOLS-S desk list a): a new tool that failed a WHOLE video is never silent - ONE plain line
    a month. 'voice' (the narration went to Google's stand-by): the line goes out when MISSED_RUN videos in a row were voiced by the stand-by (the
    new voice not back), else spoke() tells him it is back - each time with how many videos the stand-by voiced. 'clip_sound' (no clip of the video
    got its own sound): the first such video of the month. An inform row: nothing to tap; it leaves by itself (notify's inform rule). Never raises."""
    try:
        log(f"{tool}: a whole video without the new tool ({ep or 'this video'})", "WARN", ep)
        if tool == "voice":
            run = 0
            for _s, e in reversed(_voices(ep, "google")):
                if e != "google": break
                run += 1
            if run < MISSED_RUN: return ""
            return _month_line(f"The new voice could not be reached for your last {run} videos, so Google's stand-by voice spoke them. Every video "
                               f"tries the new voice again. Nothing for you to do.")
        if tool == "clip_sound":
            key = f"clip_sound_missed|{now_utc().strftime('%Y-%m')}"
            if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return ""      # once a month, read or not
            from whatifs import notify as NT
            return NT.send("voice_month", CLIP_MISSED, tier="week", dedupe_key=key) or key      # the month's voice-and-sound line (its own key); never "audio_drop":
                                                                                                 # that kind is the Instagram audio drop milestone, kept only while a sender is left
        return ""
    except Exception as e: log(f"the {tool} note was not written: {scrub(e)[:120]}", "WARN"); return ""

def door(usd, kind="voice", spent=None, short=False):
    """(ok, why) BEFORE a paid call: fal's own door (governor.fal_allowed), the month's ElevenLabs stop (ELEVEN_MONTH_USD); a sound also its own month
    cap (ELEVEN_SOUND_USD_MONTH) and what the voice still needs this month (the voice has first call). spent = the month's money already read by
    this narration (its purse), else it is read here. short=True: a Short's narration - its own stop (short_stop_usd), and no note about the month."""
    from whatifs import governor as G
    if _slow(): return False, "fal's ElevenLabs did not answer in time a moment ago in this job"
    if not G.fal_allowed(): return False, "fal's credit is empty or the month's cap is reached"
    spent = month_usd() if spent is None else float(spent); stop = short_stop_usd() if short else S("ELEVEN_MONTH_USD", float)
    if kind == "voice":
        if spent + usd > stop:
            if not short: _note_month()
            return False, f"the month's ElevenLabs money (USD {spent:.2f} of {stop:g}) cannot pay USD {usd:.3f} more"
        return True, "ok"
    snd = month_usd("eleven_sound"); cap = S("ELEVEN_SOUND_USD_MONTH", float)
    if snd + usd > cap: return False, f"the month's sound money (USD {snd:.2f} of {cap:g}) cannot pay USD {usd:.3f}"
    need = voice_need_usd()
    if spent + usd + need > stop: return False, f"the voice keeps USD {need:.2f} of this month's ElevenLabs money"
    return True, "ok"

def voice_need_usd():
    """USD the voice still needs this month: the Shorts and long videos still to make, at the longest Short and the long video's longest narration
    (one pass each: the cost model's re-take allowance, TTS_RETAKES, is a margin of the month's budget, not money ElevenLabs is sure to take)."""
    try:
        from whatifs import governor as G, shorts2 as SH, formats as FMT
        sh = max(0, S("SHORTS_PER_MONTH", int) - SH.made_this_month()); lg = max(0, G.max_long_videos() - G.long_videos_this_month())
        top = max(float(FMT.short_len(f)[1]) for f in FMT.SHORTS if f not in ("C", "D"))      # THIRD PR (a join red, C x TV V3): every Short at the longest of the others,
        mix = FMT.plan_shares(); tot = float(sum(mix.values()) or 1); c = float(mix.get("C") or 0) / tot      # as before format C; only the whole stories
        d = float(mix.get("D") or 0) / tot                                          # STAGE 1 D1: form D at its own longest, by the share the plan makes (0 as it ships: the figure before D)
        per = (1 - c - d) * chars(top) + c * chars(float(FMT.short_len("C")[1])) + d * chars(float(FMT.short_len("D")[1]))       # the month's plan carries at C's longest (C at 0 had kept every sound piece unbought)
        return (sh * per + lg * chars(S("RUNTIME_MAX_SEC", float))) / 1000.0 * usd_1k(model_id())
    except Exception as e:
        log(f"the voice's need this month was not read ({scrub(e)[:100]}): no sound is bought", "WARN"); return float("inf")

# ---------------------------------------------------------------- one call through fal
WAIT_S = 600                 # the longest wait for one ElevenLabs answer on fal (its queue included); past it the request is booked "unsettled"
_SLOW = {"at": None, "of": None}
def _slow():
    """The TV join (Duet job 11 T-2): an ElevenLabs request of THIS job timed out on fal - no more ElevenLabs request (voice or sound) is sent in this
    job, so a slow service costs a video one wait, never one a request (Google's voice and the code-made bed are the stand-bys, whole)."""
    return _SLOW["at"] is not None and _SLOW["of"] is store()      # this job's store: never another job's (or another test's) mark

def _call(mid, args, usd=0.0):
    """fal_run (the pipeline's one fal client, FAL_KEY), or the offline stand-in shaped like the schema's reply. A time-out marks the job slow."""
    from whatifs.media import FalUnsettled
    try:
        if FAKE: return _fake(mid, args)
        from whatifs.media import fal_buy
        return fal_buy(usd, mid, args, timeout=WAIT_S)
    except FalUnsettled:
        _SLOW.update(at=iso(), of=store()); raise

class Purse:
    """ONE narration's money and its stop (the TV join, TV1 b and c, Duet job 11 T-2): the month's ElevenLabs money read ONCE (the read wanted() just
    made on this thread, else one read here), fal's door asked once (prime), what this narration books added as it goes - no Sheet read a request.
    `cap` bounds the requests the narration may send (each planned request once, each line once more alone, plus the tries of one request: a whole
    re-voice line by line fits, a run of retries does not); `stop` is set at the first failed request, and nothing more is sent."""
    def __init__(self, spent=None, short=False):
        mk = now_utc().strftime("%Y-%m"); got = getattr(_READ, "v", None); _READ.v = None
        self.spent = float(spent) if spent is not None else (got[1] if got and got[0] == mk and got[2] is store() else month_usd())
        self.month = short_stop_usd() if short else None                    # item 874: a Short's own stop, read once (None = the cell, as before)
        self.booked, self.sent, self.cap = 0.0, 0, 10 ** 6; self.lock = threading.Lock(); self.stop = threading.Event()
    def door(self, usd):
        """(ok, why) before one request of the narration: never a Sheet read."""
        if self.stop.is_set(): return False, "an earlier request of this narration failed: nothing more is sent"
        if _slow(): return False, "fal's ElevenLabs did not answer in time a moment ago in this job"
        with self.lock:
            stop = S("ELEVEN_MONTH_USD", float) if self.month is None else self.month
            if self.sent >= self.cap: return False, f"the narration reached its bound of {self.cap} ElevenLabs requests"
            if self.spent + self.booked + usd > stop + 1e-9: return False, f"the month's ElevenLabs money (USD {self.spent + self.booked:.2f} of {stop:g}) cannot pay USD {usd:.3f} more"
            return True, "ok"
    def sending(self):
        with self.lock: self.sent += 1
    def add(self, usd):
        with self.lock: self.booked += float(usd)

def _cache_key(*parts):
    return hashlib.sha256(json.dumps(["eleven"] + list(parts), sort_keys=True, default=str).encode()).hexdigest()[:24]

def _cache_get(key):
    if not S("TTS_CACHE_ON", bool): return None
    from whatifs.tts_gemini import _cache_dir
    p = os.path.join(_cache_dir(), key + ".npz")
    try:
        if not os.path.exists(p): return None
        z = np.load(p, allow_pickle=False); return z["a"].astype(np.float32), json.loads(str(z["w"]))
    except Exception: return None

def _cache_put(key, a, words):
    if not S("TTS_CACHE_ON", bool): return
    from whatifs.tts_gemini import _cache_dir
    try: np.savez(os.path.join(_cache_dir(), key + ".npz"), a=np.asarray(a, np.float32), w=np.array(json.dumps(words)))
    except Exception as e: log(f"voice cache write skipped: {scrub(e)[:100]}", "WARN")

def speak(text, voice, mid, seed, episode=None, notes=None, purse=None, only=False, stab=None):
    """ONE request: (audio at 24 kHz, [(word, start, end)]). The door before it (the narration's purse when one is given: no Sheet read); bounded
    tries on a busy answer (ELEVEN_MAX_RETRIES); a voice the model refuses is no try: the next one is asked (stand_in: a long video's ONE stand-in, a
    Short's next of the three, only once its own was refused for 12 hours: _waits) and he gets the card (voice_card); a refused request is not billed, and a Cost_Log row (provider fal) is written for
    every request that was answered. The answer is kept under the voice that really spoke (a refused voice's key is never kept). only=True (a Short,
    item 874): its own voice - a listing that does not name it is not believed, and no failure but a refusal gives it to another voice."""
    from whatifs.media import FalUnsettled
    from whatifs.governor import NoRoom
    voice = spoken(voice_name(voice) if only else resolve(voice, mid, notes))
    stab = S("ELEVEN_STABILITY", float) if stab is None else stab
    hit = _cache_get(_cache_key(episode, mid, _voice_id(voice), text, stab, seed))
    if hit is not None: return hit[0], [tuple(x) for x in hit[1]], True
    usd = len(text) / 1000.0 * usd_1k(mid)
    ok, why = purse.door(usd) if purse is not None else door(usd, "voice")
    if not ok: raise (ElevenFailed if purse is not None and (purse.stop.is_set() or purse.sent >= purse.cap or _slow()) else ElevenRefused)(why)
    args = {"text": text, "voice": _voice_id(voice), "stability": stab, "seed": int(seed) % 4294967295, "output_format": "pcm_24000", "timestamps": True}
    last, out, named, a, most = None, [], False, 0, max(1, S("ELEVEN_MAX_RETRIES", int))      # out = the refused voices, the first one asked first
    while a < most:
        if purse is not None:
            if (a or out) and purse.stop.is_set(): raise ElevenFailed("an earlier request of this narration failed: nothing more is sent")
            if purse.sent >= purse.cap: raise ElevenFailed(f"the narration reached its bound of {purse.cap} ElevenLabs requests")
            purse.sending()
        try: j = _call(mid, args, usd)
        except NoRoom as e: raise ElevenRefused(str(e))
        except FalUnsettled as e:
            cost("eleven_tts", "fal", len(text), usd, episode, model=mid, basis="unsettled"); raise ElevenFailed(f"ElevenLabs on fal: {scrub(e)[:200]}")
        except Exception as e:
            last = e; s = str(e)
            from whatifs import flagged as FG
            if FG.names(e):      # before any word against a voice: a refused request is free and counts against no bound
                if purse is not None:
                    with purse.lock: purse.sent -= 1
                said = scrub(FG.answer(e))[:1500]; log(f"ElevenLabs will not say these words (voice {voice}, {len(text)} letters): {said}", "WARN", episode); raise ElevenFlagged(f"ElevenLabs refused the words: {said[:200]}") from e
            if voice in KIDS and (re.search(r"\b(400|401|403|404|422)\b", s) or a + 1 >= most):      # before any word against the model or the seller: if it is that, the voice behind it is told the same
                own, voice = voice, KIDS[voice][1]; args["voice"] = _voice_id(voice); a = min(a, most - 1); _gone([own], voice)
                msg = f"{KID_NOTE} {own}: {voice}{'' if voice in KIDS else ', made younger,'} speaks"; log(msg, "WARN", episode)
                if notes is not None: notes.append(msg)
                hit = _cache_get(_cache_key(episode, mid, _voice_id(voice), text, stab, seed))
                if hit is not None: return hit[0], [tuple(x) for x in hit[1]], True
                continue
            from whatifs import filmmodels as FMD
            if FMD.voice_refused(mid, s): raise ElevenFailed(f"ElevenLabs on fal: {scrub(e)[:200]}")      # 1 Jan 2027: the model is gone and a second one stands ready: no word against the voice
            named = bool(re.search(r"voice", s, re.I))                     # a refusal in other words (400, 404, 422) of a Short's voice counts too: refused requests are free, and if the next one speaks the same words after the three days, the voice was the reason
            other_field = False
            if re.search(r"\b422\b", s):
                m_ = re.search(r"\{.*\}", s, re.S)
                if m_:
                    try:
                        ds = json.loads(m_.group(0)).get("detail") or []
                        if isinstance(ds, list) and ds:
                            locs = [str(x).lower() for d in ds if isinstance(d, dict) for x in (d.get("loc") or [])]
                            if locs and not any("voice" in x for x in locs): other_field = True
                    except Exception: pass
            if not other_field and (named and re.search(r"\b(400|404|422)\b|fal failed", s) or only and re.search(r"\b(400|404|422)\b", s)):
                if only and not out and _waits(voice): raise ElevenFailed(f"ElevenLabs refused voice {voice}: the Short waits for it, {REFUSED_H} hours at most ({scrub(e)[:120]})")
                out.append(voice); alt = stand_in(out, only)
                if not alt: break
                msg = f"ElevenLabs refused voice {voice}: {alt} speaks"; voice = alt; args["voice"] = _voice_id(voice); log(msg, "WARN", episode)
                if notes is not None: notes.append(msg)
                hit = _cache_get(_cache_key(episode, mid, _voice_id(voice), text, stab, seed))
                if hit is not None: _took(out, voice, only, episode); return hit[0], [tuple(x) for x in hit[1]], True
                continue
            if re.search(r"\b(400|401|403|404|422)\b", s): break             # a refused request: the same request cannot do better
            a += 1; log(f"ElevenLabs voice request failed (try {a}): {scrub(e)[:200]}", "WARN", episode); continue
        cost("eleven_tts", "fal", len(text), usd, episode, model=mid, basis="characters")
        if purse is not None: purse.add(usd)
        if S("VOICE_REFUSED"):
            from whatifs import filmmodels as FMD
            FMD.voice_back("voice_el_turbo" if mid == TTS["turbo"] else "voice_el_v4")      # it speaks: what it answered before was no end
        if out: _took(out, voice, only, episode)
        elif only: _heard(voice)
        url = ((j or {}).get("audio") or {}).get("url")
        if not url: raise ElevenFailed("ElevenLabs on fal answered with no audio")
        words = word_list((j or {}).get("timestamps"))
        spoken_text = re.sub(r"\[[^\]]*\]", "", text).strip()
        for f in range(2):                                              # T3 (job 26): an answer that cannot be read is fetched again once (free), never bought again
            try:
                audio = _decode(_fetch(url), SR, args["output_format"])
                if spoken_text and (audio.size < int(0.08 * SR) or float(np.max(np.abs(audio))) < 1e-4):
                    raise ValueError("the audio is empty or silent")
                if words and audio.size / SR < max(e for _w, _s, e in words) - 0.25: raise ValueError("the audio is shorter than its own word timings")
                break
            except Exception as e:
                if f: raise ElevenFailed(f"ElevenLabs on fal: the audio could not be read ({scrub(e)[:160]})")
                log(f"the ElevenLabs audio could not be read ({scrub(e)[:160]}): fetched again", "WARN", episode)
        _cache_put(_cache_key(episode, mid, _voice_id(voice), text, stab, seed), audio, words); return audio, words, False
    if named and out and not stand_in(out, only): voice_card(out, "", only, episode)      # the last one was refused too
    raise ElevenFailed(f"ElevenLabs on fal failed: {scrub(last)[:300]}")

# ---------------------------------------------------------------- the backend voice.narrate drives
class ElevenBackend:
    """narrate() calls prime(units) once (every paid request happens there), then take(i, unit) a line - the same road as tts_gemini.GeminiBackend."""
    engine = "eleven"
    def __init__(self, voices, episode=None, take=False, model=None):
        self.spk = {str(k).upper(): voice_name(v) for k, v in (voices or {}).items() if v}; self.ep = episode; self.one_take = bool(take)
        self.short = str(episode or "").endswith("|short")                  # item 874: a Short is spoken by its own voice; only when the seller refuses that voice, by the next of the three (SHORT_PICKS)
        if not self.spk: raise ElevenFailed("no ElevenLabs voice for any speaker")
        self.mid = model or model_id(); self.seed = int(hashlib.md5(f"{episode}|eleven".encode()).hexdigest()[:8], 16)      # ONE seed for every chunk of the narration
        self.parts, self.words, self.align, self.notes = {}, {}, {}, []
        self.guessed = set()      # K30 J: lines of a take whose end the seller did not time: nothing is cut there
        self.stats = {"requests": 0, "chunks": 0, "line_by_line": 0, "seconds": 0.0, "model": self.mid, "characters": 0, "voices": dict(self.spk)}
        self.ear, self.opens, self.as_is, self.room, self.reworded = {}, False, False, None, {}      # a flagged passage: names spelt for the ear, does line 0 open the film, may nothing be told anew, the film's own money, {line: its new words}
        self._lock = threading.Lock(); self.purse = None; self.whole = False; self.figures = set()      # a story's figures: each keeps its own voice, and a refused one's place is taken by the closest, never by the narrator
    def _voice(self, sp): return self.spk.get(str(sp).upper()) or self.spk.get("DIRECTOR") or self.spk.get("NARRATOR") or next(iter(self.spk.values()))
    def _one(self, g, units):
        """One request for the lines `g` (one speaker), its audio cut into lines at the service's own word timings. The TV join (REVIEW1 line 27, the
        final voice path): every line is checked against its OWN words in the service's timings (map_units); a take whose timings do not hold every
        line (a line dropped or merged) is re-voiced line by line - never cut loosely by its pauses. Only a reply with no timings at all is cut at its
        pauses, and then each line's length is held against its words (tts_gemini.split_turns, worded=True)."""
        try: return self._take(g, units)
        except BaseException:
            if self.purse is not None: self.purse.stop.set()               # Duet job 11 T-2: the first failed request cuts the queue - a request waiting in the pool sends nothing
            raise
    def _take(self, g, units, again=False):
        """The lines `g`, whatever the seller's content checker says to their words (flagged.py). A second take of paid words is never told anew."""
        try: return self._asked(g, units, again)
        except ElevenFlagged:
            if again or self.as_is: raise
            self._anew(list(g), units)
    def _said(self, i, units):
        from whatifs.storyvoice import _eye
        return _eye(units[i].text, self.ear)
    def _put(self, g, units, new, was):
        from whatifs import flagged as FG
        from whatifs.storyvoice import _ear
        for i, t, o in zip(g, new, was):
            u = units[i]; u.text = _ear(t, self.ear)
            if getattr(u, "sent", None): u.sent = (u.text.rstrip()[:-1] if u.text.rstrip()[-1:] in FG.ENDS else u.text.rstrip()) + ","
            with self._lock: self.reworded.pop(i, None) if t == o else self.reworded.__setitem__(i, t)
    def _anew(self, g, units):
        """Told anew by the story's writer, twice at most; then asked in its halves, its own words again, so that only the refused line changes; that one is said plainly."""
        from whatifs import flagged as FG
        was = [self._said(i, units) for i in g]; who = units[g[0]].speaker; tried = []; FG.learn(" ".join(was))
        def asked(new):
            self._put(g, units, new, was)
            try: self._asked(g, units); return True
            except ElevenFlagged: return False
        for _n in range(FG.REWRITES):
            new = FG.anew(was, who, self.ep, tried, first=self.opens and 0 in g, room=self.room, around=FG.beside(g, [(u.speaker, self._said(i, units)) for i, u in enumerate(units)]))
            if new is None: break
            if asked(new): log(f"a passage the voice would not say was told anew by its writer and is spoken ({len(g)} lines, try {len(tried) + 1})", "INFO", self.ep); return
            tried.append(new)
        self._put(g, units, was, was); self._halved(g, units, who)
    def _halved(self, g, units, who):
        from whatifs import flagged as FG
        if len(g) > 1:
            for h in FG.halves(g, [units[i].text for i in g]):
                if getattr(units[h[0]], "mark", None) == "" and getattr(units[g[0]], "mark", ""): units[h[0]].mark = units[g[0]].mark      # the half goes on in the tone of its passage
                try: self._asked(h, units)
                except ElevenFlagged: self._halved(h, units, who)
            return
        was = [self._said(g[0], units)]; plain = FG.anew(was, who, self.ep, first=self.opens and 0 in g, plain=True, room=self.room, around=FG.beside(g, [(u.speaker, self._said(i, units)) for i, u in enumerate(units)])); last = None
        for how, new in (("plainly by its writer", plain), ("with softer words", [FG.plainly(was[0])]), ("by a sentence of ours", [FG.LAST[str(who).upper() not in ("NARRATOR", "DIRECTOR")]])):
            if not new or new == was: continue
            self._put(g, units, new, was)
            try: self._asked(g, units); log(f"one line the voice would not say is said {how}", "WARN" if how.startswith("by") else "INFO", self.ep); return
            except ElevenFlagged as e: last = e
        self._put(g, units, was, was); raise last or ElevenFlagged("ElevenLabs refused the words")      # it refuses even those: that is no matter of words, and the film waits as for any silent seller
    def _asked(self, g, units, again=False):
        from whatifs.tts_gemini import _clean, split_turns, _weight
        if self.purse is not None and self.purse.stop.is_set(): raise ElevenFailed("an earlier request of this narration failed: nothing more is sent")
        text = " ".join(say(units[i]) for i in g)
        audio, wts, cached = speak(text, self._voice(units[g[0]].speaker), self.mid, self.seed, self.ep, self.notes, purse=self.purse, only="figure" if str(units[g[0]].speaker).upper() in self.figures else self.short, stab=getattr(units[g[0]], "stab", None))
        with self._lock:
            self.stats["requests"] += 0 if cached else 1; self.stats["characters"] += 0 if cached else len(text); self.stats["seconds"] += len(audio) / SR
            if cached: self.stats["cache_hits"] = self.stats.get("cache_hits", 0) + 1
        per = map_units(wts, [_clean(units[i].text).split() for i in g])
        if per is None and again: raise ElevenFailed("a second take without its word times")      # ... and it is never bought line by line
        if per is not None:
            last = next((n for i in reversed(g) for w in reversed(_clean(units[i].text).split()) if (n := _norm(w))), "")
            if _norm(wts[-1][0]) != last: self.guessed.update(g)      # the end of the take was placed by a guess
            cut = [0.0]
            for k in range(len(g) - 1): lo = max(cut[-1], per[k][-1][1]); cut.append(_quiet_at(audio, lo, max(lo, per[k + 1][0][1])))      # not at the seller's times: they are off, and nearly always late (76 real takes, 25 Dec 2026: a start by 0.05 s, 0.23 at most in 19 of 20; an end by 0.24, up to 0.6): the pause lies between the START of a word and the start of the next
            cut.append(len(audio) / SR)
            for k, i in enumerate(g):
                self.parts[i] = audio[int(cut[k] * SR):int(cut[k + 1] * SR)]; a, b = per[k][0][1], max(per[k][-1][2], per[k][0][1] + 1e-3); lo, hi = max(a, cut[k]), min(b, cut[k + 1])
                if hi - lo < 0.5 * (b - a): lo, hi = cut[k], cut[k + 1]      # times that lie beside their own line
                at = lambda t: round(lo + (t - a) * (hi - lo) / (b - a) - cut[k], 3)      # a line whose times reach over its cut has them moved inside it, all of them in step
                self.words[i] = [{"w": w, "s": max(0.0, at(s)), "e": max(0.0, at(e))} for w, s, e in per[k]]
            with self._lock: self.align["eleven"] = self.align.get("eleven", 0) + len(g)
            return
        if len(g) == 1: segs = [(0.0, len(audio) / SR)]
        elif wts: segs = None                                                # the service's own timings say the lines are not all there: line by line
        else: segs = split_turns(audio, [_weight(units[i].text) for i in g], loose=True, worded=True)
        if segs is not None:
            for i, (s, e) in zip(g, segs): self.parts[i] = audio[int(s * SR): int(e * SR)]
            return
        with self._lock: self.stats["line_by_line"] += 1                  # the timings and the pauses cannot place the lines: each line on its own
        for i in g: self._one([i], units)
    def prime(self, units):
        """Every paid request of the narration. The TV join: the money door ONCE (the narration's purse: one read of the month's money, fal's door
        once), the requests bounded (Purse.cap: the planned requests, one more a line, the tries of one), and the first failed request stops the queue - the
        requests not yet sent are never sent, and the narration waits for no more than the requests already in flight (Duet job 11 T-2)."""
        self.units = units; groups = (by_speaker if self.whole else chunks)(units, min(TEXT_MAX, max(500, S("ELEVEN_CHUNK_CHARS", int))))
        self.stats["chunks"] = len(groups)
        usd = sum(len(say(units[i])) + 1 for g in groups for i in g) / 1000.0 * usd_1k(self.mid)
        self.purse = Purse(short=self.short); self.purse.cap = len(groups) + len(units) + max(1, S("ELEVEN_MAX_RETRIES", int)); self.stats["request_cap"] = self.purse.cap
        ok, why = door(usd, "voice", spent=self.purse.spent, short=self.short)                # the whole narration must fit the month's stop before the first request
        if not ok: raise ElevenRefused(why)
        import concurrent.futures as cf
        ex = cf.ThreadPoolExecutor(max_workers=1 if FAKE else max(1, S("ELEVEN_WORKERS", int)))
        futs = [ex.submit(self._one, g, units) for g in groups]
        try:
            for f in cf.as_completed(futs): f.result()
        except BaseException:
            self.purse.stop.set(); ex.shutdown(wait=True, cancel_futures=True); raise
        ex.shutdown(wait=True)
        self.spk = {k: spoken(v) for k, v in self.spk.items()}      # LASTING VOICES: the timeline names who really spoke
        missing = [i for i in range(len(units)) if i not in self.parts]
        if missing: raise ElevenFailed(f"{len(missing)} line(s) without audio")
    def again(self, g, units):
        """The lines `g` (one passage) asked for once more, from another seed: {line: (audio, words)}; None = no room or no answer. The first take stays in place."""
        old = {i: (self.parts.get(i), self.words.pop(i, None)) for i in g}; seed, self.seed = self.seed, self.seed + 1; was, self.guessed = self.guessed, set()
        try: self._take(g, units, again=True); return {i: (self.parts[i], None if i in self.guessed else self.words.get(i)) for i in g}
        except Exception as e: log(f"a passage could not be spoken once more ({scrub(e)[:100]}): the first one stays", "WARN", self.ep); return None
        finally:
            self.seed, self.guessed = seed, was
            for i, (a, w) in old.items():
                self.parts[i] = a; self.words.pop(i, None)
                if w is not None: self.words[i] = w
    def take(self, i, unit):
        a = self.parts.get(i)
        if a is None: raise ElevenFailed(f"line {i} has no audio")
        w = self.words.get(i)
        if w is None:
            from whatifs.tts_gemini import word_times
            w, how = word_times(a, unit.text); self.align[how] = self.align.get(how, 0) + 1
        return np.asarray(a, np.float32), w

# ---------------------------------------------------------------- a Short's music bed and its two moment sounds (the library)
def _tag(seed): return "s" + hashlib.md5(str(seed).encode()).hexdigest()[:8]

SFX_S = (0.5, 30.0)          # JOB 24 part C: the sound model's duration_seconds 0.5-30 (its page, line 9)
MUSIC_MS = (3000, 600000)    # JOB 24 part C: the music model's music_length_ms 3,000-600,000 (its page, line 10)

def _bucket(kind, sec):
    if kind == "music": return int(min(max(1, math.ceil(float(sec) / 60.0 - 1e-9)), MUSIC_MS[1] // 60000) * 60)      # fal bills music by the started minute; never over the model's longest
    return round(min(max(SFX_S[0], math.ceil(float(sec) * 2 - 1e-9) / 2.0), SFX_S[1]), 1)                           # JOB 24 part C: inside the model's 0.5-30 s

def _fake_refusal(mid, args):
    """JOB 24 part C: THE OFFLINE STAND-IN REFUSES AS THE MODEL DOES - raises what media.fal_run raises on the model's 422 for a field outside its
    page's limits (a voice text over TEXT_MAX characters; a sound's text over 450 characters or a duration outside 0.5-30 s; a music prompt over
    4,100 characters or a length outside 3,000-600,000 ms). None = taken."""
    det = []
    if "music" in mid:
        if len(str(args.get("prompt") or "")) > 4100: det.append(("string_too_long", "prompt", "String should have at most 4100 characters"))
        v = args.get("music_length_ms")
        if not isinstance(v, int) or not MUSIC_MS[0] <= v <= MUSIC_MS[1]: det.append(("range", "music_length_ms", f"Input should be between {MUSIC_MS[0]} and {MUSIC_MS[1]}"))
    elif "sound-effects" in mid:
        if len(str(args.get("text") or "")) > 450: det.append(("string_too_long", "text", "String should have at most 450 characters"))
        try: v = float(args.get("duration_seconds"))
        except (TypeError, ValueError): v = -1.0
        if not SFX_S[0] <= v <= SFX_S[1]: det.append(("range", "duration_seconds", f"Input should be between {SFX_S[0]} and {SFX_S[1]}"))
    elif len(str(args.get("text") or "")) > TEXT_MAX: det.append(("string_too_long", "text", f"String should have at most {TEXT_MAX} characters"))
    if det: raise RuntimeError("fal result 422: " + json.dumps({"detail": [{"type": t, "loc": ["body", f], "msg": m} for t, f, m in det]}))

def music_buckets(fmt, seconds):
    """THIRD PR T11 (the desk, 12 Dec 2026): every music bed a Short of format `fmt` can take - the bucket of `seconds` and of EVERY length its band
    reaches (formats.short_len; fal bills music by the started minute: a B Short of 50-64 s takes a 60 s or a 120 s bed). Its length is never cut for it."""
    from whatifs import formats as FMT
    lo, hi = FMT.short_len(fmt)
    return sorted({_bucket("music", seconds), *range(_bucket("music", lo), _bucket("music", hi) + 1, 60)})

def _price(kind, bucket):
    return bucket / 60.0 * S("PRICE_ELEVEN_MUSIC_USD_MIN", float) if kind == "music" else bucket * S("PRICE_ELEVEN_SFX_USD_S", float)

def _rows(kind, mood, bucket):
    from whatifs.core import safe_rows
    return [r for r in safe_rows("Sound_Library") if r.get("kind") == kind and r.get("mood") == mood and str(r.get("bucket")) == str(bucket) and r.get("file")]

def _need(total, sounds):
    sd = sounds or {}; r = sd.get("rise") or []
    from whatifs import shortab as AB
    return [("music", _bucket("music", total))] + ([("rise", _bucket("rise", float(r[1]) - float(r[0])))] if len(r) == 2 else []) + ([("hit", _bucket("hit", AB.HIT_S))] if sd.get("hits") else [])

def sound_inr(fmt, seconds):
    """A Short's line in the cost model while the library still buys (it holds fewer than ELEVEN_SOUND_VARIANTS of a kind): the pieces it would buy,
    at most its share of the month's sound money (ELEVEN_SOUND_USD_MONTH over SHORTS_PER_MONTH) - the month never buys more than that cap, so twelve
    Shorts are never counted as twelve minutes of music. 0 once the library holds what this Short needs. THIRD PR T11: its music at every length its
    format's band reaches (music_buckets), so a format lacks while any bed it can take lacks a piece."""
    if not sound_on() or fmt not in MOOD: return 0.0
    from whatifs import shortab as AB
    need = [("music", b) for b in music_buckets(fmt, seconds)] + [("rise", _bucket("rise", AB.RISE_S)), ("hit", _bucket("hit", AB.HIT_S))]
    usd = sum(_price(k, b) for k, b in need if len(_rows(k, fmt, b)) < S("ELEVEN_SOUND_VARIANTS", int))
    return min(usd, S("ELEVEN_SOUND_USD_MONTH", float) / max(1, S("SHORTS_PER_MONTH", int))) * S("USD_INR", float)

def _name(kind, mood, bucket, seed): return f"sound_{kind}_{mood}_{str(bucket).replace('.', '_')}_{_tag(seed)}.wav"

def _load(row, sr):
    """DUET 20 (13): a row's file is "drive:<id>", or "drive:<id>#<name>" when Drive's id is not the piece's own name (live): the copy in the work
    folder keeps the name, Drive is asked by the id."""
    fid, _, nm = str(row["file"]).replace("drive:", "").partition("#")
    p = os.path.join(WORK, "_sound_lib", os.path.basename(nm or fid))
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        from whatifs import publish as PUB
        PUB.drive_download(fid, p)
    return _read(p, sr)

def _read(p, sr):
    import soundfile as sf
    a, r = sf.read(p, dtype="float32")
    if a.ndim > 1: a = a.mean(1)
    return a if r == sr else np.interp(np.arange(int(len(a) * sr / r)) * r / sr, np.arange(len(a)), a).astype(np.float32)

def _buy(kind, mood, bucket, seed, sr):
    """One piece bought through fal, kept on Drive (where the pipeline keeps its made files) with a Sound_Library row; None when it cannot be bought."""
    from whatifs.media import FalUnsettled
    usd = _price(kind, bucket); ok, why = door(usd, "sound")
    if not ok: log(f"no {kind} bought for a Short ({why})", "INFO"); return None
    mid = MUSIC if kind == "music" else SFX
    args = ({"prompt": MOOD[mood], "music_length_ms": int(bucket * 1000), "force_instrumental": True, "output_format": "pcm_48000"} if kind == "music"
            else {"text": SOUND[kind], "duration_seconds": float(bucket), "prompt_influence": 0.5, "output_format": "pcm_48000"})
    item = "eleven_sound_music" if kind == "music" else "eleven_sound_sfx"
    try: j = _call(mid, args, usd)
    except FalUnsettled as e: cost(item, "fal", bucket, usd, seed, model=mid, basis="unsettled"); log(f"the {kind} was not fetched ({scrub(e)[:120]})", "WARN"); return None
    except Exception as e: log(f"the {kind} was not bought ({scrub(e)[:160]})", "WARN"); return None
    cost(item, "fal", bucket, usd, seed, model=mid, basis="minutes" if kind == "music" else "seconds")
    try:
        a = _decode(_fetch(((j or {}).get("audio") or {})["url"]), sr, args["output_format"])
        if a.size < int(0.4 * sr) or float(np.abs(a).max()) < 1e-3: raise RuntimeError("an empty or silent piece")
    except Exception as e: log(f"the {kind} bought was not kept ({scrub(e)[:160]})", "WARN"); return None
    try:                                                                # DUET 20 (13): from here the paid piece is never dropped - it plays in this Short
        import soundfile as sf
        name = _name(kind, mood, bucket, seed)
        d = os.path.join(WORK, "_sound_lib"); os.makedirs(d, exist_ok=True); p = os.path.join(d, name); sf.write(p, a, sr, subtype="PCM_16")
        from whatifs import publish as PUB
        fid = str(PUB.drive_upload(p, name)[0])
        if not safe_append("Sound_Library", [{"ts": iso(), "kind": kind, "mood": mood, "bucket": bucket, "file": f"drive:{fid}" + ("" if fid == name else f"#{name}"),
                                              "seconds": round(a.size / sr, 2), "usd": round(usd, 4), "model": mid, "prompt": (args.get("prompt") or args.get("text"))[:200]}]):
            log(f"the {kind} bought is on Drive ({fid}) but its library row was not written: it plays in this Short", "WARN",
                public=f"the {kind} bought is on Drive but its library row was not written: it plays in this Short")      # MEND 4: its id only in the Run_Log
    except Exception as e: log(f"the {kind} bought plays in this Short, but the library could not keep it ({scrub(e)[:160]})", "WARN")
    return a

def piece(kind, mood, bucket, seed, sr=48000):
    """A piece of the library for this Short: looked up BEFORE anything is bought; a new one is bought only while the library holds fewer than
    ELEVEN_SOUND_VARIANTS of its kind, mood and length and the door lets it; else one kept is re-used (chosen by the Short's id). None = none."""
    rows = _rows(kind, mood, bucket)
    mine = [r for r in rows if _tag(seed) in str(r.get("file"))]                # this Short's own piece (a remake buys nothing again)
    if mine:
        try: return _load(mine[-1], sr)
        except Exception as e: log(f"this Short's {kind} could not be read again ({scrub(e)[:120]})", "WARN")
    own = os.path.join(WORK, "_sound_lib", _name(kind, mood, bucket, seed))      # DUET 20 (13): bought in this work folder, its row or its Drive copy not written
    if not mine and os.path.isfile(own):
        try: return _read(own, sr)
        except Exception as e: log(f"this Short's {kind} could not be read again ({scrub(e)[:120]})", "WARN")
    from whatifs import governor as G      # hook (the tools join part B, h2 + h7): a yield stops BUYING, never playing a kept piece - the first piece of a kind only while the Shorts' music is on, a variety piece only while the month's sound line holds its price
    if len(rows) < max(1, S("ELEVEN_SOUND_VARIANTS", int)) and G.tool_on("short_music") and (not rows or (G.tool_on("sound_variety") and _price(kind, bucket) <= G.variety_left_usd() + 1e-9)):
        a = _buy(kind, mood, bucket, seed, sr)
        if a is not None: return a
    if not rows: return None
    rows.sort(key=lambda r: str(r.get("ts"))); r = rows[int(hashlib.md5(str(seed).encode()).hexdigest()[:8], 16) % len(rows)]
    try: return _load(r, sr)
    except Exception as e: log(f"a kept {kind} could not be read ({scrub(e)[:120]})", "WARN"); return None

def kept_piece(kind, mood, bucket, seed, sr=48000):
    """PART B C: a piece the library ALREADY holds for `mood` - of this bucket first, else of any - chosen by the Short's id; NEVER bought. None = none kept."""
    from whatifs.core import safe_rows
    rows = _rows(kind, mood, bucket) or [r for r in safe_rows("Sound_Library") if r.get("kind") == kind and r.get("mood") == mood and r.get("file")]
    if not rows: return None
    rows.sort(key=lambda r: str(r.get("ts"))); r = rows[int(hashlib.md5(str(seed).encode()).hexdigest()[:8], 16) % len(rows)]
    try: return _load(r, sr)
    except Exception as e: log(f"a kept {kind} could not be read ({scrub(e)[:120]})", "WARN"); return None

def repeat(a, n, sr=48000, fade_s=1.5):
    """PART B C: a kept piece played again until it covers n samples, each join an equal-power crossfade of fade_s (no gap, no click, no dip)."""
    a = np.asarray(a, np.float32); f = max(1, min(int(fade_s * sr), len(a) // 3))
    if len(a) >= n: return a[:n]
    t = np.linspace(0.0, np.pi / 2, f, dtype=np.float32); fo, fi = np.cos(t), np.sin(t); out = a.copy()
    while len(out) < n: out = np.concatenate([out[:-f], out[-f:] * fo + a[:f] * fi, a[f:]])
    return out[:n]

def _lead(a, sr):
    """The piece from its first sound (a quiet start would leave the Short's first second without its bed)."""
    env_ = np.abs(a); thr = 10 ** (-40 / 20) * (float(env_.max()) + 1e-9); i = int(np.argmax(env_ > thr)) if (env_ > thr).any() else 0
    return a[max(0, i - int(0.01 * sr)):]

def bed_pieces(total, sounds, seed, sr=48000):
    """{music, rise?, hit?} for a scenes Short's bed (shortab.music_bed), every piece from ElevenLabs, or None = the code-made sound, WHOLE (off, a
    format with no mood, or any piece missing). The music covers the Short; it is not looped."""
    from whatifs import formats as FMT
    fmt = FMT.short_current(); mood = KEEPS.get(fmt, fmt)
    if not sound_on() or mood not in MOOD: return None
    got = {}
    for kind, b in _need(total, sounds):
        a = piece(kind, fmt, b, seed, sr) if fmt in MOOD else kept_piece(kind, mood, b, seed, sr)      # PART B C: a whole story buys nothing
        if a is not None and kind == "music" and fmt not in MOOD: a = repeat(_lead(a, sr), int(float(total) * sr) + sr, sr)      # ... its music is the kept piece repeated
        if a is None and fmt not in MOOD:
            log(f"Short {seed}: no {kind} kept for format {mood}'s mood - the whole story takes the code-made sound, whole (it never buys one)", "INFO"); return None
        if a is None or (kind == "music" and len(_lead(a, sr)) < int(float(total) * sr)):
            log(f"Short {seed}: the ElevenLabs {kind} is missing - the code-made sound, whole", "WARN"); return None
        got[kind] = _lead(a, sr) if kind != "hit" else a
    return got

def music(pieces, n):
    """The bought music for a bed of n samples, set to the bed's level (shortab.BED_RMS) - the Shorts-wiring builder's mix keeps it under the voice."""
    from whatifs import shortab as AB
    x = np.asarray(pieces["music"][:n], np.float64); sr = 48000; w = max(1, int(0.4 * sr))
    c = np.concatenate([[0.0], np.cumsum(x ** 2)]); i = np.clip(np.arange(len(x)) - w // 2, 0, max(0, len(x) - w))
    env_ = np.sqrt((c[np.minimum(len(x), i + w)] - c[i]) / w) + 1e-6; mid = float(np.median(env_))
    x = x * np.clip((mid / env_) ** 0.7, 0.25, 4.0)                          # held steady, as the code's bed is: a scene change's accent stays above it
    return x * AB.BED_RMS / (np.sqrt(np.mean(x ** 2)) + 1e-9)

def _accents_ok(bed, cuts, sounds, sr):
    """The bed alone as shortab.bed_report reads the made file: an accent on every scene change at least ACCENT_DB (+1 dB of room) above the bed."""
    from whatifs import shortab as AB
    if not cuts: return True
    keep = np.ones(len(bed), bool)
    for c in [0.0] + [float(x) for x in cuts]: keep[max(0, int((c - 0.05) * sr)):int((c + 0.25) * sr)] = False
    for a, b in (sounds or {}).get("skip") or []: keep[max(0, int(float(a) * sr)):max(0, int(float(b) * sr))] = False
    bdb = AB._db(bed[keep]); step = int(0.03 * sr)
    for c in cuts:
        x = bed[max(0, int((float(c) - 0.04) * sr)):int((float(c) + 0.12) * sr)]
        top = max((AB._db(x[i:i + step]) for i in range(0, max(1, len(x) - step), step // 2)), default=-120.0)
        if top < bdb + AB.ACCENT_DB + 1.0: return False
    return True

def short_bed(total, cuts, seed, path, sr=48000, sounds=None, keep=None):
    """tools V3: a scenes Short's bed from ElevenLabs (shortab.music_bed asks it first): the bought music at the bed's level, the code's place textures
    and hush (shortab._layers), the bought rise and hit where the plan puts them, the code's accent on the first frame and every scene change.
    None = the code-made bed, WHOLE: off, a piece missing, or an accent the made file's check could not find."""
    pieces = bed_pieces(total, sounds, seed, sr)
    if not pieces: return None
    import soundfile as sf
    from whatifs import shortab as AB
    n = max(2, int(float(total) * sr)); bed = music(pieces, n)
    if len(bed) < n: return None
    if sounds:
        tex, _code_fx, gain = AB._layers(n, sounds, seed, sr, keep); bed = (bed + tex) * gain + moments_fx(n, sounds, pieces, sr)      # the tools join: TOOLS S1's keep - a clip's own sound takes the place texture's seconds here too
    rng = np.random.default_rng(int(hashlib.md5(f"{seed}|accent".encode()).hexdigest()[:8], 16))
    for at in [0.0] + [float(c) for c in cuts or []]:                     # the code's accent, as shortab.music_bed makes it
        m = int(0.16 * sr); u = np.arange(m) / sr
        s = 0.55 * np.sin(2 * np.pi * 900 * u) * np.exp(-u * 40) + 0.35 * rng.standard_normal(m) * np.exp(-u * 70) + 0.45 * np.sin(2 * np.pi * 70 * u) * np.exp(-u * 20)
        i0 = int(at * sr); e = min(n, i0 + m)
        if e > i0: bed[i0:e] += s[:e - i0] * 1.2
    ramp = max(1, int(0.004 * sr)); bed[:ramp] *= np.linspace(0, 1, ramp)
    tail = min(n, int(0.25 * sr)); bed[-tail:] *= np.linspace(1, 0.2, tail)
    if not _accents_ok(bed, cuts, sounds, sr):
        log(f"Short {seed}: the ElevenLabs music hides a scene change's accent - the code-made bed, whole", "WARN"); return None
    sf.write(path, np.stack([bed, bed], 1).astype(np.float32), sr); return path, "music"

def moments_fx(n, sounds, pieces, sr=48000):
    """The rise and the hits from the bought pieces, where and as loud as shortab._layers puts the code's (RISE_PEAK, HIT_PEAK, its tail fade)."""
    from whatifs import shortab as AB
    fx = np.zeros(n); sd = sounds or {}; r = sd.get("rise") or []
    if len(r) == 2 and float(r[1]) - float(r[0]) > 0.1 and pieces.get("rise") is not None:
        m = int((float(r[1]) - float(r[0])) * sr); x = np.asarray(pieces["rise"][:m], np.float64); x = x * np.linspace(0.25, 1.0, len(x))      # it climbs into the payoff
        x *= AB.RISE_PEAK / (np.abs(x).max() + 1e-9); i0 = int(float(r[0]) * sr); e = min(n, i0 + len(x)); fx[i0:e] += x[:e - i0]
    for h in sd.get("hits") or []:
        if pieces.get("hit") is None: continue
        m = int(AB.HIT_S * sr); x = np.zeros(m); y = np.asarray(pieces["hit"][:m], np.float64); x[:len(y)] = y
        x *= np.minimum(1.0, (m - np.arange(m)) / (0.3 * sr)); x *= AB.HIT_PEAK / (np.abs(x).max() + 1e-9)
        i0 = int(float(h["at"]) * sr); e = min(n, i0 + m)
        if e > i0: fx[i0:e] += x[:e - i0]
    return fx

# ---------------------------------------------------------------- the budget card (V5), once
def month_need_inr():
    """(need, figure): the tools join part B (h8) - the month's need = governor.month_need_inr(): the smallest limit (to Rs 10) at which the month's
    plan with EVERY new tool on pays the hero clip, the sound line as the library stands this month; the figure the card offers = that need, never
    above governor.cells_most_inr() (his Rs 6,500 all-in less GitHub's most: Rs 6,375)."""
    from whatifs import governor as G
    return G.month_need_inr(), G.budget_figure()      # JOINB J3 (M-b): the card's figure is governor.budget_figure, the one figure every money line offers

def budget_card():
    """V5: ONCE, after the tools are live, one card - the figure, what it buys in videos, what was done to avoid it, what speaks until he taps and
    the all-in sum (item 560) - with Set / Keep the present one. Never sent when the present limit already holds the figure. Returns the card's id, or ''."""
    if not (picked() or sound_on()) or str(S("ELEVEN_BUDGET_AT") or "").strip(): return ""
    from whatifs import governor as G, notify as NT
    need, fig = month_need_inr(); now = G.limit_inr()
    if fig <= now + 0.5: return ""
    set_setting("ELEVEN_BUDGET_AT", iso())
    nl, ns = G.max_long_videos(), max(0, S("SHORTS_PER_MONTH", int))
    from whatifs import allin as AI
    text = (f"Set Rs {fig:,} a month for AI and services: it buys the new voice on all {nl} long videos and {ns} Shorts, real sound on the clips and music on "
            f"the Shorts. {AI.month_sum(ai=fig)} Already done to keep it down: music reused from a library, two old monthly agents off. Until you tap, the present voice speaks (now Rs {now:,.0f}).")      # his phone: the first two sentences and what his silence does
    return NT.send("voice_budget", text, [(f"Set Rs {fig:,}", f"BUDGETSET {fig}"), (f"Keep Rs {now:,.0f}", "BUDGETSET KEEP")], tier="now",
                   default=f"Rs {now:,.0f} stays and the present voice speaks", expires_h=72, dedupe_key="voice_budget|" + iso())

def _budget_answer(row, choice):
    """His tap on the budget card, on the line of what yields (kind budget) or on the "budget reached" alarm (W5): BUDGETSET <figure> sets the cap
    cells (never above governor.cells_most_inr()); KEEP keeps them. A line of what yields leaves by itself when nothing yields any more.
    UPDATE2 D10 (20D finding 9): a refused figure starts with notify.UNDONE (WhatsApp and the dashboard say "Not done: "), and the set budget is
    said without its own "done:" (they put "Done: " before it)."""
    from whatifs import notify as NT
    p = str(choice).split()
    if len(p) < 2 or p[0].upper() != "BUDGETSET" or p[1].upper() == "KEEP": return "kept: the month's budget stays as it is"
    try: y = int(p[1])
    except ValueError: return NT.UNDONE + "that is not a number"
    from whatifs import governor as G
    if not (0 < y <= G.cells_most_inr()): return NT.UNDONE + "that is not the offered budget"
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"): set_setting(k, str(y))      # the cells governor.cap_inr reads, as every budget change of his
    mk = now_utc().strftime("%Y-%m"); ov = G.month_override_inr(mk)
    if ov is not None and ov < y:                                            # this month's own cap of his, if one stands below the offer
        set_setting("MONTH_CAP_OVERRIDES", ",".join(f"{mk}={y}" if part.partition("=")[0].strip() == mk else part
                                                     for part in month_entries(S("MONTH_CAP_OVERRIDES"))))
    try: G._YMEMO.clear(); G.yield_tell()                                    # what yields is read again at the new limit: its line leaves now when nothing yields
    except Exception as e: log(f"what yields was not read again after his tap: {scrub(e)[:100]}", "WARN")
    return f"the month's budget is Rs {y:,}"

def register():
    from whatifs import notify as NT
    for kind in ("voice_budget", "budget", "money_stop"): NT.register(kind, on_answer=_budget_answer)      # the tools join part B: one tap, three cards (h2's line, W5)
    NT.register("voice_gone", on_answer=_voice_answer)

# ---------------------------------------------------------------- the doctor's one row, the dashboard's line
def doctor():
    """(ok, words) for the Setup check: which voice speaks, and the month's ElevenLabs money as Cost_Log counts it (never an invented number)."""
    if not env("FAL_KEY"): return True, "Google's voice speaks: no fal key, so ElevenLabs is off"
    if not picked(): return True, "Google's voice speaks: the engine pick (VOICE_ENGINE_PICK) is google"
    return True, f"ElevenLabs on fal ({model_id()}): USD {month_usd():.2f} of the month's USD {S('ELEVEN_MONTH_USD', float):g} used (Cost_Log)"

# ---------------------------------------------------------------- offline stand-in, shaped like the schemas' replies
_FAKE_PITCH = {}
def _fake_path(a, sr, tag):
    d = os.path.join(WORK, "_fake_fal"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, hashlib.md5(f"{tag}|{a.size}|{float(np.sum(np.abs(a))):.4f}".encode()).hexdigest()[:16] + ".pcm")
    with open(p, "wb") as f: f.write((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
    return p

def _fake_pieces(words, most=23):
    """The stand-in's word times as the seller really gives them (24 Dec 2026): a list of pieces of so many characters, cut wherever they fall, each character with its own times."""
    ch = []
    for w in words:
        n = len(w["text"]); d = (w["end"] - w["start"]) / n
        if ch: ch.append((" ", ch[-1][2], w["start"]))
        ch += [(c, w["start"] + i * d if i else w["start"], w["start"] + (i + 1) * d if i < n - 1 else w["end"]) for i, c in enumerate(w["text"])]
    return [dict(zip(("characters", "character_start_times_seconds", "character_end_times_seconds"), map(list, zip(*ch[i:i + most])))) for i in range(0, len(ch), most)]

def _fake(mid, args):
    _fake_refusal(mid, args)                                            # JOB 24 part C: refused as the model refuses it, before any reply
    if "/tts/" in mid:
        if str(args.get("voice") or "").startswith("BROKEN"): raise RuntimeError("fal result 422: voice not found (fake)")
        f0 = _FAKE_PITCH.setdefault(args.get("voice"), 140 + 11 * (len(_FAKE_PITCH) % 9)); amp = 1.0; t = 0.10; pieces = [np.zeros(int(0.10 * SR), np.float32)]; ts = []
        for tok in re.findall(r"\[[^\]]*\]|\S+", str(args.get("text") or "")):
            if tok.startswith("[") and tok.endswith("]"):
                if tok.lower() in ("[whispers]", "[whispering]"): amp = 0.4
                ts.append({"text": tok, "start": round(t, 3), "end": round(t, 3)}); continue
            n = max(0.12, len(tok) * 0.058); tt = np.arange(int(n * SR)) / SR
            pieces.append((0.25 * amp * np.sin(2 * np.pi * f0 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.3 * tt))).astype(np.float32))
            ts.append({"text": tok, "start": round(t, 3), "end": round(t + n, 3)}); t += n
            g = 0.42 if tok[-1] in ".!?" else 0.08; pieces.append(np.zeros(int(g * SR), np.float32)); t += g
            if tok[-1] in ".!?": amp = 1.0
        a = np.concatenate(pieces)
        return {"audio": {"url": _fake_path(a, SR, mid), "content_type": "audio/pcm"}, "timestamps": _fake_pieces(ts) if args.get("timestamps") else None}
    sr = 48000
    if "music" in mid:
        n = int(int(args.get("music_length_ms") or 30000) / 1000 * sr); tt = np.arange(n) / sr
        a = 0.2 * (np.sin(2 * np.pi * 110 * tt) + 0.5 * np.sin(2 * np.pi * 164.8 * tt) + 0.3 * np.sin(2 * np.pi * 220 * tt)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.5 * tt))
    else:
        n = int(float(args.get("duration_seconds") or 1.0) * sr); tt = np.arange(n) / sr; rng = np.random.default_rng(n)
        a = (0.5 * rng.standard_normal(n) * np.linspace(0.1, 1.0, n) if "riser" in str(args.get("text")) else
             np.sin(2 * np.pi * (50 + 80 * np.exp(-tt * 6)) * tt) * np.exp(-tt * 2.5))
    return {"audio": {"url": _fake_path(np.asarray(a, np.float32), sr, mid), "content_type": "audio/pcm"}}
