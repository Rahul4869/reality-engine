"""ElevenLabs bought through fal (no account of its own): the voice on Eleven v4 with the service's own word timings, a Short's music bed and its two moment sounds; Google's voice is the stand-by, whole. See docs/CURRENT/SYSTEM.md."""
# The tools list, PART V with its AMENDMENT 1 (his items 624, 629, 632). Read on 11 Dec 2026 on fal's own pages and its model listing
# (api.fal.ai/v1/models, expand=openapi-3.0, the listing scout.fal_schema reads):
# - elevenlabs/tts/eleven-v4, "$0.08 per 1000 character", Commercial use: text (at most 5,000 characters; "Supports audio tags such as [whispering]"),
#   voice (a NAME; default "Rachel"; the names the schema lists are DOC_VOICES), stability (0.5), similarity_boost (0.75), seed, language_code,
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
import difflib, hashlib, io, json, math, os, re, subprocess, threading
import numpy as np
from whatifs.core import S, env, log, cost, FAKE, WORK, scrub, now_utc, iso, store, set_setting, safe_append, flush_costs

SR = 24000
TTS = {"v4": "elevenlabs/tts/eleven-v4", "turbo": "elevenlabs/tts/eleven-v4-turbo"}      # the pinned stand-by ids (the live listing is read first: model_id)
SFX = "elevenlabs/sound-effects/v3"
MUSIC = "elevenlabs/music/v2.5"
TEXT_MAX = 5000                                         # the schema's maxLength of `text`
DEFAULT_VOICE = "Rachel"                                # the schema's default voice
DOC_VOICES = ("Aria", "Roger", "Sarah", "Laura", "Charlie", "George", "Callum", "River", "Liam", "Charlotte", "Alice", "Matilda", "Will", "Jessica",
              "Eric", "Chris", "Brian", "Daniel", "Lily", "Bill")      # the voices the v4 schema lists (read 11 Dec 2026); the live schema is read first
CLOSEST = {"Brian": ("Roger", "George", "Daniel"), "Chris": ("Eric", "Will", "Liam"), "George": ("Daniel", "Brian", "Roger"), "Roger": ("Brian", "George", "Bill"),
           "Liam": ("Will", "Eric", "Chris"), "Alice": ("Laura", "Sarah", "Matilda"), "Jessica": ("Laura", "Sarah", "Matilda"), "Lily": ("Alice", "Laura", "Sarah")}
TAGS_USED = ("[whispers]", "[sighs]", "[exhales]", "[curious]", "[excited]", "[laughs]")      # each one on ElevenLabs' v4 list
MOOD = {"A": "Cinematic instrumental underscore for a short science story: a slow mysterious pulse that builds tension, then awe; minor key; "
             "steady and unobtrusive so a voice can speak over it; no vocals",
        "B": "Tense instrumental underscore: calm at first, then tightening steadily with a ticking pulse; minor key; steady and unobtrusive so a "
             "voice can speak over it; no vocals"}
SOUND = {"rise": "A cinematic riser that swells and builds tension upward into an impact; no music, no voices",
         "hit": "A deep cinematic boom hit with a heavy wooden gavel strike and a short ringing tail; no music, no voices"}

class ElevenFailed(RuntimeError):
    """The ElevenLabs voice could not voice the narration: the WHOLE narration goes to Google's voice (voice.narrate)."""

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

def wanted(note=True):
    """ElevenLabs speaks: picked, and the month's ElevenLabs money (month_usd) is under its stop (ELEVEN_MONTH_USD); past it Google's voice speaks
    and ONE plain note a month tells him (note=True)."""
    if not picked(): return False
    if month_usd() < S("ELEVEN_MONTH_USD", float): return True
    if note: _note_month()
    return False

def sound_on():
    """A Short's music bed and moment sounds from ElevenLabs: ELEVEN_SOUND_ON with fal's key present."""
    return S("ELEVEN_SOUND_ON", bool) and bool(env("FAL_KEY"))

# ---------------------------------------------------------------- the model, found live
_LIVE = {}
def model_id(kind=None):
    """The endpoint of the voice model `kind` ('v4' | 'turbo'; None = his pick, cell ELEVEN_MODEL): the newest such ElevenLabs model active on fal's
    listing (read once a process), else the pinned stand-by (TTS)."""
    f = _forced(); kind = str(kind or (f[1] if f and f[1] else "") or S("ELEVEN_MODEL") or "v4").strip().lower()
    kind = "turbo" if kind == "turbo" else "v4"
    if FAKE: return TTS[kind]
    if kind not in _LIVE:
        try:
            from whatifs import scout as SC
            h = {"Authorization": f"Key {env('FAL_KEY')}"} if env("FAL_KEY") else {}
            ms = SC._get(f"{SC.FAL}/models", [("q", "elevenlabs"), ("limit", "50")], h).get("models") or []
            pat = re.compile(r"^elevenlabs/tts/eleven-v(\d+(?:\.\d+)?)" + ("-turbo$" if kind == "turbo" else "$"))
            c = [(float(pat.match(m["endpoint_id"]).group(1)), m["endpoint_id"]) for m in ms if pat.match(str(m.get("endpoint_id") or ""))
                 and str((m.get("metadata") or {}).get("status") or "active") == "active"]
            _LIVE[kind] = max(c)[1] if c else TTS[kind]
        except Exception as e:
            log(f"the ElevenLabs voice models were not read on fal's listing ({scrub(e)[:120]}) - {TTS[kind]} is used", "WARN"); _LIVE[kind] = TTS[kind]
    return _LIVE[kind]

def _schema_input(mid):
    """The input properties of `mid` on fal's listing ({} offline or when it cannot be read)."""
    if FAKE: return {}
    try:
        from whatifs import scout as SC
        doc = SC.fal_schema(mid) or {}
        return next((v.get("properties") or {} for k, v in ((doc.get("components") or {}).get("schemas") or {}).items() if k.endswith("Input")), {})
    except Exception: return {}

def live_voices(mid):
    """The voice names the model's live schema lists (its examples and its default), else DOC_VOICES."""
    if "v:" + mid not in _LIVE:
        p = _schema_input(mid).get("voice") or {}
        names = [str(x) for x in (p.get("examples") or [])] + ([str(p["default"])] if p.get("default") else [])
        _LIVE["v:" + mid] = tuple(dict.fromkeys(names)) or DOC_VOICES + (DEFAULT_VOICE,)
    return _LIVE["v:" + mid]

def turbo_ok():
    """Does the Turbo model's page list the audio tags and the timestamps (the voice trial's take 2)? Offline: its schema as read 11 Dec (yes)."""
    if FAKE: return True
    p = _schema_input(model_id("turbo"))
    return "timestamps" in p and "audio tags" in str((p.get("text") or {}).get("description") or "").lower()

def resolve(name, mid, notes=None):
    """The voice `name` when the model lists it, else the closest listed voice (CLOSEST, then the schema's default) - a note, never a failure."""
    live = live_voices(mid); low = {v.lower(): v for v in live}; n = str(name or "").strip()
    if n.lower() in low: return low[n.lower()]
    alt = next((low[c.lower()] for c in CLOSEST.get(n, ()) if c.lower() in low), None) or low.get(DEFAULT_VOICE.lower()) or (live[0] if live else DEFAULT_VOICE)
    msg = f"ElevenLabs voice {n or '(none)'} is not listed for {mid}: the closest, {alt}, speaks"
    log(msg, "WARN")
    if notes is not None: notes.append(msg)
    return alt

# ---------------------------------------------------------------- the voices of a narration
def _gender(gvoice):
    try:
        from whatifs import cast as CAST
        return next((str(r.get("gender") or "").strip().lower() for r in CAST.rows(active_only=False) if str(r.get("voice") or "").strip() == str(gvoice or "").strip()), "")
    except Exception: return ""

def speakers(blend, speaker_blends, seed):
    """{ROLE: voice name}. A Short's guide (and the voice trial): the format's cell (ELEVEN_VOICE_A; ELEVEN_VOICE_B for B and every other format).
    A long video: DIRECTOR from ELEVEN_VOICE_DIRECTOR, every other role from ELEVEN_VOICE_SKEPTIC, each 'male|female' by the cast member's gender."""
    roles = dict(speaker_blends or {}) or {"NARRATOR": blend}
    f = _forced()
    if str(seed or "").endswith("|short") or str(seed or "").startswith("voice_trial|"):
        from whatifs import formats as FMT
        v = (f[2] if f and f[2] else "") or str((S("ELEVEN_VOICE_A") if FMT.short_current() == "A" else S("ELEVEN_VOICE_B")) or "").strip() or DEFAULT_VOICE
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
    t = _clean(u.text); st = str(getattr(u, "stress", "") or "").strip()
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

# ---------------------------------------------------------------- the reply: audio and the service's own timings
def _norm(w): return re.sub(r"[^a-z0-9']", "", str(w).lower())

def word_list(ts):
    """The reply's timestamps as [(word, start, end)]: word items or character items (a list, or ElevenLabs' characters / *_times_seconds arrays);
    the audio tags taken out. [] when there are none."""
    if not ts: return []
    if isinstance(ts, dict):
        a = ts.get("alignment") if isinstance(ts.get("alignment"), dict) else ts
        items = [{"text": c, "start": s, "end": e} for c, s, e in zip(a.get("characters") or [], a.get("character_start_times_seconds") or [], a.get("character_end_times_seconds") or [])]
    else: items = [x for x in ts if isinstance(x, dict)]
    def get(x, *ks): return next((x[k] for k in ks if x.get(k) is not None), None)
    rows = []
    for x in items:
        t, s, e = get(x, "text", "word", "token", "character", "char"), get(x, "start", "start_time", "start_s", "start_seconds", "start_time_seconds"), get(x, "end", "end_time", "end_s", "end_seconds", "end_time_seconds")
        if t is not None and s is not None and e is not None: rows.append((str(t), float(s), float(e)))
    if rows and all(len(t) <= 1 for t, _, _ in rows):                       # character level: a word is a run between blanks
        words, cur = [], []
        for t, s, e in rows + [(" ", 0.0, 0.0)]:
            if t.strip(): cur.append((t, s, e))
            elif cur: words.append(("".join(c[0] for c in cur), cur[0][1], cur[-1][2])); cur = []
        rows = words
    out = []
    for t, s, e in rows:
        t2 = re.sub(r"\[[^\]]*\]", "", t).strip()
        if t2 and _norm(t2): out.append((t2, s, e))
    return out

def map_units(wts, unit_words):
    """The service's word timings laid on the lines of one request: [[(word, start, end)] a line] or None when fewer than 80 % of the words match."""
    R = [(k, w) for k, ws in enumerate(unit_words) for w in ws]
    if not R or not wts: return None
    a, b = [_norm(w) for _, w in R], [_norm(t) for t, _, _ in wts]; tm = [None] * len(R)
    if a == b or len(a) == len(b): tm = [(s, e) for _, s, e in wts]
    else:
        for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            for j in range(blk.size): tm[blk.a + j] = wts[blk.b + j][1:]
        if sum(x is not None for x in tm) < 0.8 * len(R): return None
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

def _decode(b, sr):
    """Audio bytes as mono float32 at `sr`: a WAV, an MP3 / Ogg / FLAC (through ffmpeg), else raw 16-bit PCM at `sr` (the requested pcm_<sr>)."""
    if b[:4] == b"RIFF":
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
    """This month's ElevenLabs money in USD (Cost_Log rows whose item starts with `prefix`, the rows of this job included)."""
    try: flush_costs()
    except Exception: pass
    mk = now_utc().strftime("%Y-%m"); inr = 0.0
    for r in store().rows("Cost_Log"):
        if str(r.get("ts", "")).startswith(mk) and str(r.get("item") or "").startswith(prefix) and r.get("basis") != "summary":
            try: inr += float(r.get("inr") or 0)
            except (TypeError, ValueError): pass
    return inr / (S("USD_INR", float) or 99.0)

def usd_1k(mid):
    """USD per 1,000 characters of the voice model `mid` (price cells from fal's pages)."""
    return S("PRICE_ELEVEN_TURBO_USD_1K", float) if "turbo" in str(mid) else S("PRICE_ELEVEN_V4_USD_1K", float)

def chars(seconds):
    """Characters of `seconds` of narration: WPM_ESTIMATE words a minute, ELEVEN_CHARS_PER_WORD characters a word (the tags inside the margin)."""
    return float(seconds) * S("WPM_ESTIMATE", float) / 60.0 * S("ELEVEN_CHARS_PER_WORD", float)

def voice_inr(seconds, mid=None):
    """Rupees of `seconds` of narration on the ElevenLabs model in use (the cost model's voice line when ElevenLabs speaks)."""
    return chars(seconds) / 1000.0 * usd_1k(mid or model_id()) * S("USD_INR", float)

def _note_month():
    """ONE plain note a month when the month's ElevenLabs money reached its stop (ELEVEN_MONTH_USD): Google's voice speaks until the 1st."""
    mk = now_utc().strftime("%Y-%m"); key = f"voice_month|{mk}"
    try:
        if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return      # once a month, read or not
        from whatifs import notify as NT
        NT.send("voice_month", f"This month's money for the new voice (USD {S('ELEVEN_MONTH_USD', float):g}) is used up. Until the 1st your videos are voiced "
                f"by Google's voice, as before. Nothing for you to do.", tier="week", dedupe_key=key)
    except Exception as e: log(f"the voice's month note was not written: {scrub(e)[:120]}", "WARN")

def door(usd, kind="voice"):
    """(ok, why) BEFORE a paid call: fal's own door (governor.fal_allowed), the month's ElevenLabs stop (ELEVEN_MONTH_USD); a sound also its own month
    cap (ELEVEN_SOUND_USD_MONTH) and what the voice still needs this month (the voice has first call)."""
    from whatifs import governor as G
    if not G.fal_allowed(): return False, "fal's credit is empty or the month's cap is reached"
    spent = month_usd(); stop = S("ELEVEN_MONTH_USD", float)
    if kind == "voice":
        if spent + usd > stop:
            _note_month(); return False, f"the month's ElevenLabs money (USD {spent:.2f} of {stop:g}) cannot pay USD {usd:.3f} more"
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
        top = max(float(FMT.short_len(f)[1]) for f in FMT.SHORTS)
        return (sh * chars(top) + lg * chars(S("RUNTIME_MAX_SEC", float))) / 1000.0 * usd_1k(model_id())
    except Exception as e:
        log(f"the voice's need this month was not read ({scrub(e)[:100]}): no sound is bought", "WARN"); return float("inf")

# ---------------------------------------------------------------- one call through fal
def _call(mid, args):
    """fal_run (the pipeline's one fal client, FAL_KEY), or the offline stand-in shaped like the schema's reply."""
    if FAKE: return _fake(mid, args)
    from whatifs.media import fal_run
    return fal_run(mid, args, timeout=600)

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

def speak(text, voice, mid, seed, episode=None, notes=None):
    """ONE request: (audio at 24 kHz, [(word, start, end)]). The door before it; bounded tries on a busy answer (ELEVEN_MAX_RETRIES); a voice the
    model refuses is asked once more in the closest listed voice; a Cost_Log row (provider fal) for every request that was answered."""
    from whatifs.media import FalUnsettled
    voice = resolve(voice, mid, notes); key = _cache_key(episode, mid, voice, text, S("ELEVEN_STABILITY", float), seed)
    hit = _cache_get(key)
    if hit is not None: return hit[0], [tuple(x) for x in hit[1]], True
    usd = len(text) / 1000.0 * usd_1k(mid)
    ok, why = door(usd, "voice")
    if not ok: raise ElevenFailed(why)
    args = {"text": text, "voice": voice, "stability": S("ELEVEN_STABILITY", float), "seed": int(seed) % 4294967295, "output_format": "pcm_24000", "timestamps": True}
    last, tried_voice = None, False
    for a in range(max(1, S("ELEVEN_MAX_RETRIES", int))):
        try: j = _call(mid, args)
        except FalUnsettled as e:
            cost("eleven_tts", "fal", len(text), usd, episode, model=mid, basis="unsettled"); raise ElevenFailed(f"ElevenLabs on fal: {scrub(e)[:200]}")
        except Exception as e:
            last = e; s = str(e)
            if re.search(r"\b(400|404|422)\b", s) and re.search(r"voice", s, re.I) and not tried_voice:
                alt = next((c for c in CLOSEST.get(voice, ()) if c in live_voices(mid) and c != voice), DEFAULT_VOICE)
                msg = f"ElevenLabs refused voice {voice}: {alt} speaks"; log(msg, "WARN", episode); tried_voice = True; args["voice"] = voice = alt
                if notes is not None: notes.append(msg)
                continue
            if re.search(r"\b(400|401|403|404|422)\b", s): break             # a refused request: the same request cannot do better
            log(f"ElevenLabs voice request failed (try {a + 1}): {scrub(e)[:200]}", "WARN", episode); continue
        cost("eleven_tts", "fal", len(text), usd, episode, model=mid, basis="characters")
        url = ((j or {}).get("audio") or {}).get("url")
        if not url: raise ElevenFailed("ElevenLabs on fal answered with no audio")
        audio = _decode(_fetch(url), SR); words = word_list((j or {}).get("timestamps"))
        _cache_put(key, audio, words); return audio, words, False
    raise ElevenFailed(f"ElevenLabs on fal failed: {scrub(last)[:300]}")

# ---------------------------------------------------------------- the backend voice.narrate drives
class ElevenBackend:
    """narrate() calls prime(units) once (every paid request happens there), then take(i, unit) a line - the same road as tts_gemini.GeminiBackend."""
    engine = "eleven"
    def __init__(self, voices, episode=None, take=False, model=None):
        self.spk = {str(k).upper(): v for k, v in (voices or {}).items() if v}; self.ep = episode; self.one_take = bool(take)
        if not self.spk: raise ElevenFailed("no ElevenLabs voice for any speaker")
        self.mid = model or model_id(); self.seed = int(hashlib.md5(f"{episode}|eleven".encode()).hexdigest()[:8], 16)      # ONE seed for every chunk of the narration
        self.parts, self.words, self.align, self.notes = {}, {}, {}, []
        self.stats = {"requests": 0, "chunks": 0, "line_by_line": 0, "seconds": 0.0, "model": self.mid, "characters": 0, "voices": dict(self.spk)}
        self._lock = threading.Lock()
    def _voice(self, sp): return self.spk.get(str(sp).upper()) or self.spk.get("DIRECTOR") or self.spk.get("NARRATOR") or next(iter(self.spk.values()))
    def _one(self, g, units):
        """One request for the lines `g` (one speaker), its audio cut into lines at the service's own word timings."""
        from whatifs.tts_gemini import _clean, split_turns, _weight
        text = " ".join(say(units[i]) for i in g)
        audio, wts, cached = speak(text, self._voice(units[g[0]].speaker), self.mid, self.seed, self.ep, self.notes)
        with self._lock:
            self.stats["requests"] += 0 if cached else 1; self.stats["characters"] += 0 if cached else len(text); self.stats["seconds"] += len(audio) / SR
            if cached: self.stats["cache_hits"] = self.stats.get("cache_hits", 0) + 1
        per = map_units(wts, [_clean(units[i].text).split() for i in g])
        if per is not None:
            ends = [ws[-1][2] for ws in per]; starts = [ws[0][1] for ws in per]
            cut = [0.0] + [(ends[k] + starts[k + 1]) / 2 for k in range(len(g) - 1)] + [len(audio) / SR]
            for k, i in enumerate(g):
                a0 = int(cut[k] * SR); self.parts[i] = audio[a0:int(cut[k + 1] * SR)]
                self.words[i] = [{"w": w, "s": round(max(0.0, s - cut[k]), 3), "e": round(max(0.0, e - cut[k]), 3)} for w, s, e in per[k]]
            with self._lock: self.align["eleven"] = self.align.get("eleven", 0) + len(g)
            return
        segs = split_turns(audio, [_weight(units[i].text) for i in g], loose=True) if len(g) > 1 else [(0.0, len(audio) / SR)]
        if segs is not None:
            for i, (s, e) in zip(g, segs): self.parts[i] = audio[int(s * SR): int(e * SR)]
            return
        with self._lock: self.stats["line_by_line"] += 1                  # the timings and the pauses cannot place the lines: each line on its own
        for i in g: self._one([i], units)
    def prime(self, units):
        self.units = units; groups = chunks(units, min(TEXT_MAX, max(500, S("ELEVEN_CHUNK_CHARS", int))))
        self.stats["chunks"] = len(groups)
        usd = sum(len(say(units[i])) + 1 for g in groups for i in g) / 1000.0 * usd_1k(self.mid)
        ok, why = door(usd, "voice")                                         # the whole narration must fit the month's stop before the first request
        if not ok: raise ElevenFailed(why)
        import concurrent.futures as cf
        with cf.ThreadPoolExecutor(max_workers=1 if FAKE else max(1, S("ELEVEN_WORKERS", int))) as ex:
            for f in [ex.submit(self._one, g, units) for g in groups]: f.result()
        missing = [i for i in range(len(units)) if i not in self.parts]
        if missing: raise ElevenFailed(f"{len(missing)} line(s) without audio")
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

def _bucket(kind, sec):
    if kind == "music": return int(max(1, math.ceil(float(sec) / 60.0 - 1e-9)) * 60)      # fal bills music by the started minute
    return round(max(0.5, math.ceil(float(sec) * 2 - 1e-9) / 2.0), 1)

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
    Shorts are never counted as twelve minutes of music. 0 once the library holds what this Short needs."""
    if not sound_on() or fmt not in MOOD: return 0.0
    from whatifs import shortab as AB
    need = [("music", _bucket("music", seconds)), ("rise", _bucket("rise", AB.RISE_S)), ("hit", _bucket("hit", AB.HIT_S))]
    usd = sum(_price(k, b) for k, b in need if len(_rows(k, fmt, b)) < S("ELEVEN_SOUND_VARIANTS", int))
    return min(usd, S("ELEVEN_SOUND_USD_MONTH", float) / max(1, S("SHORTS_PER_MONTH", int))) * S("USD_INR", float)

def _load(row, sr):
    p = os.path.join(WORK, "_sound_lib", os.path.basename(str(row["file"]).replace("drive:", "")))
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        from whatifs import publish as PUB
        PUB.drive_download(str(row["file"]).replace("drive:", ""), p)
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
    try: j = _call(mid, args)
    except FalUnsettled as e: cost(item, "fal", bucket, usd, seed, model=mid, basis="unsettled"); log(f"the {kind} was not fetched ({scrub(e)[:120]})", "WARN"); return None
    except Exception as e: log(f"the {kind} was not bought ({scrub(e)[:160]})", "WARN"); return None
    cost(item, "fal", bucket, usd, seed, model=mid, basis="minutes" if kind == "music" else "seconds")
    try:
        a = _decode(_fetch(((j or {}).get("audio") or {})["url"]), sr)
        if a.size < int(0.4 * sr) or float(np.abs(a).max()) < 1e-3: raise RuntimeError("an empty or silent piece")
        import soundfile as sf
        name = f"sound_{kind}_{mood}_{str(bucket).replace('.', '_')}_{_tag(seed)}.wav"
        d = os.path.join(WORK, "_sound_lib"); os.makedirs(d, exist_ok=True); p = os.path.join(d, name); sf.write(p, a, sr, subtype="PCM_16")
        from whatifs import publish as PUB
        fid = PUB.drive_upload(p, name)[0]
        if fid != name: os.replace(p, os.path.join(d, os.path.basename(str(fid))))
        safe_append("Sound_Library", [{"ts": iso(), "kind": kind, "mood": mood, "bucket": bucket, "file": f"drive:{fid}", "seconds": round(a.size / sr, 2),
                                       "usd": round(usd, 4), "model": mid, "prompt": (args.get("prompt") or args.get("text"))[:200]}])
        return a
    except Exception as e: log(f"the {kind} bought was not kept ({scrub(e)[:160]})", "WARN"); return None

def piece(kind, mood, bucket, seed, sr=48000):
    """A piece of the library for this Short: looked up BEFORE anything is bought; a new one is bought only while the library holds fewer than
    ELEVEN_SOUND_VARIANTS of its kind, mood and length and the door lets it; else one kept is re-used (chosen by the Short's id). None = none."""
    rows = _rows(kind, mood, bucket)
    mine = [r for r in rows if _tag(seed) in str(r.get("file"))]                # this Short's own piece (a remake buys nothing again)
    if mine:
        try: return _load(mine[-1], sr)
        except Exception as e: log(f"this Short's {kind} could not be read again ({scrub(e)[:120]})", "WARN")
    if len(rows) < max(1, S("ELEVEN_SOUND_VARIANTS", int)):
        a = _buy(kind, mood, bucket, seed, sr)
        if a is not None: return a
    if not rows: return None
    rows.sort(key=lambda r: str(r.get("ts"))); r = rows[int(hashlib.md5(str(seed).encode()).hexdigest()[:8], 16) % len(rows)]
    try: return _load(r, sr)
    except Exception as e: log(f"a kept {kind} could not be read ({scrub(e)[:120]})", "WARN"); return None

def _lead(a, sr):
    """The piece from its first sound (a quiet start would leave the Short's first second without its bed)."""
    env_ = np.abs(a); thr = 10 ** (-40 / 20) * (float(env_.max()) + 1e-9); i = int(np.argmax(env_ > thr)) if (env_ > thr).any() else 0
    return a[max(0, i - int(0.01 * sr)):]

def bed_pieces(total, sounds, seed, sr=48000):
    """{music, rise?, hit?} for a scenes Short's bed (shortab.music_bed), every piece from ElevenLabs, or None = the code-made sound, WHOLE (off, a
    format with no mood, or any piece missing). The music covers the Short; it is not looped."""
    from whatifs import formats as FMT
    fmt = FMT.short_current()
    if not sound_on() or fmt not in MOOD: return None
    got = {}
    for kind, b in _need(total, sounds):
        a = piece(kind, fmt, b, seed, sr)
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
    """(need, offer): the month's budget the one cost model asks with the new tools on - the long videos and Shorts of the month's plan, the reserve and
    what the cap keeps back (maintenance, earmarks, the organisation) - and the offer: rounded UP to the next Rs 50, never above ELEVEN_BUDGET_OFFER_INR."""
    from whatifs import governor as G
    long_ = G.full_episode_inr() * S("BUDGET_SAFETY_MARGIN", float) * G.max_long_videos(); short = G.short_inr() * S("SHORTS_PER_MONTH", int)
    kept = G.cap_inr() - G.breakout_fund_inr() - G.month_room_inr()
    need = long_ + short + max(0.0, S("MONTH_RESERVE_INR", float)) + kept
    return round(need), min(int(math.ceil(need / 50.0 - 1e-9) * 50), S("ELEVEN_BUDGET_OFFER_INR", int))

def budget_card():
    """V5: ONCE, after the tools are live, one card - the month's need and the offer - with Set / Keep the present one. Never sent when the present
    budget already holds the need. Returns the card's id, or ''."""
    if not (picked() or sound_on()) or str(S("ELEVEN_BUDGET_AT") or "").strip(): return ""
    from whatifs import governor as G, notify as NT
    need, offer = month_need_inr(); now = G.cap_inr() - G.breakout_fund_inr()
    if now >= need or offer <= now: return ""
    set_setting("ELEVEN_BUDGET_AT", iso())
    return NT.send("voice_budget", f"The new voice and sound are on. The month now needs Rs {need:,}. Set the month's budget to Rs {offer:,}?",
                   [(f"Set {offer:,}", f"BUDGETSET {offer}"), ("Keep the present one", "BUDGETSET KEEP")], tier="now", default="the present budget stays",
                   expires_h=72, dedupe_key="voice_budget|" + iso())

def _budget_answer(row, choice):
    p = str(choice).split()
    if len(p) < 2 or p[0].upper() != "BUDGETSET" or p[1].upper() == "KEEP": return "kept: the month's budget stays as it is"
    try: y = int(p[1])
    except ValueError: return "not a number"
    if not (0 < y <= S("ELEVEN_BUDGET_OFFER_INR", int)): return "that is not the offered budget"
    for k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"): set_setting(k, str(y))      # the cells governor.cap_inr reads, as every budget change of his
    from whatifs import governor as G
    mk = now_utc().strftime("%Y-%m"); ov = G.month_override_inr(mk)
    if ov is not None and ov < y:                                            # this month's own cap of his, if one stands below the offer
        set_setting("MONTH_CAP_OVERRIDES", ",".join(f"{mk}={y}" if part.strip().partition("=")[0].strip() == mk else part.strip()
                                                     for part in str(S("MONTH_CAP_OVERRIDES") or "").split(",") if part.strip()))
    return f"done: the month's budget is Rs {y:,}"

def register():
    from whatifs import notify as NT
    NT.register("voice_budget", on_answer=_budget_answer)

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

def _fake(mid, args):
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
        return {"audio": {"url": _fake_path(a, SR, mid), "content_type": "audio/pcm"}, "timestamps": ts if args.get("timestamps") else None}
    sr = 48000
    if "music" in mid:
        n = int(int(args.get("music_length_ms") or 30000) / 1000 * sr); tt = np.arange(n) / sr
        a = 0.2 * (np.sin(2 * np.pi * 110 * tt) + 0.5 * np.sin(2 * np.pi * 164.8 * tt) + 0.3 * np.sin(2 * np.pi * 220 * tt)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.5 * tt))
    else:
        n = int(float(args.get("duration_seconds") or 1.0) * sr); tt = np.arange(n) / sr; rng = np.random.default_rng(n)
        a = (0.5 * rng.standard_normal(n) * np.linspace(0.1, 1.0, n) if "riser" in str(args.get("text")) else
             np.sin(2 * np.pi * (50 + 80 * np.exp(-tt * 6)) * tt) * np.exp(-tt * 2.5))
    return {"audio": {"url": _fake_path(np.asarray(a, np.float32), sr, mid), "content_type": "audio/pcm"}}
