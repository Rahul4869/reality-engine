"""STAGE 1 D5, D7, D8: the look, the figure and the voice of a form-D Short - the sample card's own texts (looks.json), the figure's sheet, who makes which picture and clip, who speaks. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re, unicodedata
from whatifs.core import S
from whatifs import makers as MK, samplekinds as SK

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "looks.json")
LOOKS = ("A", "B")                               # cell SHORT_LOOK: the two looks of the sample card
FIGURE_KIND = "pic_google"                       # a shot that SHOWS the figure: the maker that takes the figure's sheet - never another
PLAIN_KINDS = ("pic_google", "pic_plain")        # cell SHORT_PLAIN_KIND: the makers of a shot WITHOUT the figure
CLIP_KINDS = tuple(k for k, v in SK.KINDS.items() if v["ext"] == "mp4")      # cell SHORT_CLIP_KIND (D7): the clip kinds of the sellers' table, every one a valid value
VOICE_KINDS = {"voice_el_v4": ("eleven", "v4"), "voice_el_turbo": ("eleven", "turbo"), "voice_google": ("google", None)}      # cell SHORT_VOICE_D (D8): the sellers' voice kinds as the voice job's (engine, model)
# RFT-1 (22 Dec 2026): THE ONE TABLE of the seconds a syllable takes, by the voice of cell SHORT_VOICE_D - measured on the FIRST sentence (14 syllables by tts_gemini.syllables,
# a comma in it, as our hooks have) of the eight takes of 18 Dec, and for the lasting voices and George again (22 Dec) on slate row 1's (13 syllables, a comma). One sentence a voice: a guide with a margin (shortseat.HOOK_SPARE_S), never a check of the made voice.
# A new voice is ONE line: "<voice kind>|<voice name>" and its seconds (an id in the cell is read as its name). Two takes of a voice: the slower.
SYLLABLE_S = {
    "voice_el_v4|Brian": 0.212,
    "voice_el_v4|Chris": 0.218,
    "voice_el_v4|Eric": 0.214,
    "voice_el_v4|George": 0.239,
    "voice_el_v4|Liam": 0.209,
    "voice_el_v4|Will": 0.226,
    "voice_el_v4|Darian": 0.222,
    "voice_el_v4|Sawyer": 0.225,
    "voice_el_v4|Eldrin": 0.258,
    "voice_google|Fenrir": 0.201,
    "voice_google|Puck": 0.224,
}
SYLLABLE_S_UNMEASURED = max(0.246, *SYLLABLE_S.values())      # any other voice: the slowest of all measured (0.246 = the slowest of the 56 sentences of the takes of 18 Dec)
SHOT_LEAST = 100                                 # a shot's own words are never cut under this many characters to make room for a light or mend tail
# the words that name a person in a picture: a shot marked figure-free whose words hold one is a figure shot all the same (the plain maker never draws a person)
PERSON = re.compile(r"\b(man|men|woman|women|person|persons|people|figure|figures|human|humans|somebody|someone|crowd|crowds|child|children|boy|girl|he|him|his|she|her|hers|you|your|yours|yourself)\b", re.I)
_PLAIN = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u2026": "...", "\u00a0": " "}
_CARD = {}


def card():
    """The sample card's texts: {looks: {A, B}, figure, nobody, sheet: {A, B}} (looks.json, read once)."""
    if not _CARD:
        with open(FILE, encoding="utf-8") as f: _CARD.update(json.load(f))
    return _CARD

def look(): return str(S("SHORT_LOOK") or "").strip()

FIRST_D = 3                                      # JOB 30 E5, E7, E8: the FIRST form-D Shorts - one an India day after a Resume, each sent to him with its sound before it is public; their count of moving shots turns no maker
YIELD_KIND = "pic_plain"                         # ... and the maker the shots without the figure come from once a later Short is short of motion

def _by_month(cell):
    """{YYYY-MM: value} of a cell written as JSON by month; {} when it is empty or unreadable (the plain cell then stands alone)."""
    try: d = json.loads(str(S(cell) or "").strip() or "{}")
    except ValueError: return {}
    return {str(k): v for k, v in d.items()} if isinstance(d, dict) else {}

def figure_kind():
    """FOREVER 2: who draws a picture that shows the figure: FIGURE_KIND, or - when Google no longer has it - the next maker that takes his sheet (makers.use)."""
    return MK.use("figure", str(S("SHORT_FIGURE_KIND") or "").strip() or FIGURE_KIND)      # TOOLS 4: the cell holds another maker only after its test (bettertools)

def may(job, kind):
    """Is `kind` a maker this job may be done by? The typed ones, or one the pipeline found and tested for this very job (TOOLS 4)."""
    return kind in {"figure": (FIGURE_KIND, MK.ROLE), "plain": PLAIN_KINDS + (MK.ROLE,), "clip": CLIP_KINDS}[job] or MK.FOUND.get(kind) == job

def plain_kind(now=None):
    """The maker of a picture without the figure: the picked one (_plain_pick), or the next one while its seller no longer has it (FOREVER 2)."""
    return MK.use("plain", _plain_pick(now))

def _plain_pick(now=None):
    """JOB 30 E5 (his pick, by date): the maker of a form-D picture WITHOUT the figure. A kind he typed in SHORT_PLAIN_KIND wins. While that cell
    holds its shipped value: pic_plain from the moment a form-D Short after the first FIRST_D was planned short of moving shots, to the end of
    that month (SHORT_PLAIN_SINCE, written by note_moving); else the newest entry of SHORT_PLAIN_BY_MONTH up to this month (January 2027: pic_plain -
    FOREVER 6: it stands until another entry, never one month only); else the cell (pic_google: December 2026). An entry that names no maker is passed over."""
    from whatifs.core import DEFAULTS, now_utc
    cell = str(S("SHORT_PLAIN_KIND") or "").strip()
    if cell != DEFAULTS["SHORT_PLAIN_KIND"][0]: return cell
    mk = (now or now_utc()).strftime("%Y-%m")
    if str(S("SHORT_PLAIN_SINCE") or "").strip()[:7] == mk: return YIELD_KIND
    dated = [v for m, v in sorted((m, str(v or "").strip()) for m, v in _by_month("SHORT_PLAIN_BY_MONTH").items()) if m <= mk and v in PLAIN_KINDS]
    return dated[-1] if dated else cell

def moving_shots(pl):
    """The shots of a plan that show a paid clip moving (its first view, its later views, the loop): what he sees move, counted as the film judge
    counts shots - a view is a shot."""
    return sum(1 for s in (pl or {}).get("shots") or [] if isinstance(s, dict) and s.get("type") == "kling")

def note_moving(pl, made_before, now=None):
    """JOB 30 E5: asked once a form-D Short, on its plan, BEFORE its first picture is bought. In a month with an entry in SHORT_PLAIN_UNDER_MOVING
    (December 2026: 12) a Short after the first FIRST_D (`made_before` = the form-D Shorts made before this one) planned with fewer moving shots
    than the entry writes SHORT_PLAIN_SINCE - from then to the month's end the shots without the figure come from YIELD_KIND, this Short's own
    included (plain_kind): the month's money is short of motion, and the dearer maker gives way before more motion does. Written once a month;
    returns the count when it wrote, else None."""
    from whatifs.core import now_utc, iso, set_setting, log
    if str((pl or {}).get("format") or "") != "D" or int(made_before) < FIRST_D: return None
    t = now or now_utc(); mk = t.strftime("%Y-%m")
    try: least = int(_by_month("SHORT_PLAIN_UNDER_MOVING").get(mk) or 0)
    except (TypeError, ValueError): least = 0
    n = moving_shots(pl)
    if least <= 0 or n >= least or str(S("SHORT_PLAIN_SINCE") or "").strip()[:7] == mk: return None
    set_setting("SHORT_PLAIN_SINCE", f"{iso(t)} {n} moving shots (under {least})")
    log(f"form D: a Short is planned with {n} moving shots (under {least}) - to the end of {mk} the pictures without the figure come from {YIELD_KIND}")
    return n

def clip_kind():
    """The maker of every paid clip: the cell's, or the next fitting one while its seller no longer has it (FOREVER 2: makers.use)."""
    return MK.use("clip", str(S("SHORT_CLIP_KIND") or "").strip())

def voice_pick():
    """(voice kind, voice name) of cell SHORT_VOICE_D, written '<voice kind>|<name>'."""
    k, _, n = str(S("SHORT_VOICE_D") or "").partition("|"); return k.strip(), n.strip()

def syllable_s():
    """The seconds a syllable takes on the voice that speaks form D (SYLLABLE_S), the careful value for a voice nobody measured: the cell's voice, or the
    stand-in that spoke once the seller refused it in this job (eleven.spoken)."""
    from whatifs import eleven as EL
    kind, name = voice_pick(); return SYLLABLE_S.get(f"{kind}|{EL.spoken(EL.voice_name(name))}", SYLLABLE_S_UNMEASURED)

def voice_force(fmt):
    """STAGE 1 D8: `with looks.voice_force(fmt):` - inside it the voice job of a form-D Short speaks with the engine, the model and the voice the
    cell SHORT_VOICE_D names (eleven.forcing, the voice trial's own switch). Any other form, and a long video: nothing is picked, the voice job
    speaks as before (VOICE_ENGINE_PICK). An unreadable cell raises: no voice is bought on a guess."""
    import contextlib
    if str(fmt or "") != "D": return contextlib.nullcontext()
    kind, name = voice_pick()
    if kind not in VOICE_KINDS or not name: raise ValueError(f"SHORT_VOICE_D is {str(S('SHORT_VOICE_D') or '')!r}: it names a voice kind and a voice")
    from whatifs import eleven as EL
    return EL.forcing(VOICE_KINDS[kind][0], VOICE_KINDS[kind][1], name)

def ready():
    """Why a form-D Short cannot be made with the cells as they are ('' = it can), asked BEFORE its first paid call: the look, the maker of the
    shots without the figure, the clip kind, the voice, the figure's sheet. A cell's value is never guessed or mended."""
    if look() not in LOOKS: return f"SHORT_LOOK is {look()!r} (it may be {' or '.join(LOOKS)})"
    if not may("figure", figure_kind()): return f"SHORT_FIGURE_KIND is {figure_kind()!r} (it may be {FIGURE_KIND}, or a maker the pipeline tested)"
    if not may("plain", plain_kind()): return f"SHORT_PLAIN_KIND is {plain_kind()!r} (it may be {' or '.join(PLAIN_KINDS)})"
    if not may("clip", clip_kind()): return f"SHORT_CLIP_KIND is {clip_kind()!r} (it may be {', '.join(CLIP_KINDS)})"
    if voice_pick()[0] not in VOICE_KINDS or not voice_pick()[1]: return f"SHORT_VOICE_D is {str(S('SHORT_VOICE_D') or '')!r} (it is '<voice kind>|<voice name>'; the kind may be {', '.join(VOICE_KINDS)})"
    if not str(S("SHORT_SHEET_FILE") or "").strip(): return "SHORT_SHEET_FILE is empty: the figure's sheet is not filed, and no picture of the figure is bought without it"
    return MK.none_left()

def shows_figure(shot):
    """Does this picture show the figure? Yes - unless its writer marked it figure-free ("figure": false) AND its words name no person (PERSON):
    an unmarked or unclear shot is a figure shot, so the plain maker is never asked for a person."""
    return not (isinstance(shot, dict) and shot.get("figure") is False and not PERSON.search(str(shot.get("picture") or "")))

def plain(text):
    """One line of plain letters, as the sellers take words (samplekinds: ASCII only)."""
    t = "".join(_PLAIN.get(c, c) for c in str(text or ""))
    return " ".join(unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode("ascii").split())

def _cut(text, most):
    """`text` at a word's end, inside `most` characters."""
    if len(text) <= most: return text
    return text[:max(0, most) + 1].rsplit(" ", 1)[0].rstrip(" ,;:-") if most > 0 else ""

def _stop(said):
    """`said` ended as a sentence: a full stop behind it where it has none ('' stays '')."""
    return said if not said or said.rstrip("\"')").endswith((".", "!", "?")) else said.rstrip(" ,;:-") + "."

FIGURE_KEEPS = "the same face, hair and build, "      # the figure's sentence (looks.json) up to here is the man himself; what follows is his fixed clothes

def figure_words(shot):
    """The figure's sentence for this shot: the sample card's, word for word - or, where the shot brings clothes of its own (a launch slate row's:
    shortab.plan), the same man in THOSE clothes: they replace the fixed ones, his face, hair and build stay the sheet's."""
    fig = card()["figure"]; own = plain((shot or {}).get("clothes")).rstrip(".")
    return fig.split(FIGURE_KEEPS)[0] + FIGURE_KEEPS + "wearing " + own + " - these clothes, never those of the reference sheet." if own else fig

def _lead(shot):
    c = card(); return c["looks"][look()] + " " + (figure_words(shot) if shows_figure(shot) else c["nobody"])

def room(shot, tail=""):
    """The characters a shot's own words have in its order: the sellers' limit less the look, the figure's sentence (or his clothes) and the `tail` behind them."""
    tail = plain(tail); return SK.TEXT_MOST - len(_lead(shot)) - 1 - (len(tail) + 2 if tail else 0)

def picture_most(figure=True, clothes=""):
    """RFT-1 (22 Dec 2026): THE ONE NUMBER form D's writer is told (formats.short_brief) and his pictures are asked for (shortseat.picture_issues) - the room of
    the tightest picture a Short orders, its FIRST: the light words of SHORT_FIRST_LIGHT stand behind it. A later picture's spare room is for the words
    of a second view (shortab.MORE_SHOTS) or of a mend. `clothes` = a slate row's own. A look the cell does not know: the least (such a Short is stopped by `ready`,
    never by the writing of its brief)."""
    if look() not in card()["looks"]: return SHOT_LEAST
    return max(SHOT_LEAST, room({"figure": figure, "clothes": clothes}, S("SHORT_FIRST_LIGHT")))

LOOK_GIVES = (" soft natural shadows,", " crisp detailed textures,", " rich true colours,", " clean computer-generated finish,")      # CUTS (22 Dec 2026): the look's words that give way, in this order, when a picture made AGAIN has no room for what must change in it

def _fit(shot, tail="", first="", again=False):
    """(what a form-D picture is asked with, [the words that had no room in it]) - see words. again = a picture made again (CUTS, 22 Dec 2026): `first` = its correction, said before
    the shot's own words and never cut; words the tail says once more are said once; LOOK_GIVES give way before anything of the shot does."""
    tail = plain(tail); first = plain(first); own = plain(shot.get("picture")); lead = _lead(shot); twice = bool(again and own.strip(" .") and own.strip(" .") in tail)
    if again:
        for g in LOOK_GIVES:
            if len(" ".join(x for x in (lead, first, "" if twice else _stop(own), tail) if x)) <= SK.TEXT_MOST: break
            lead = lead.replace(g, "", 1)
    left = SK.TEXT_MOST - len(lead) - 1 - (len(first) + 1 if first else len(tail) + 2 if tail else 0)      # beside a correction the shot's own words go before the fixed words behind them
    said = kept = "" if twice else _cut(own, max(SHOT_LEAST, left))
    if tail: said = _stop(said)      # BATCH 2 (the desk, 22 Dec): the shot's words end before the light or mend words begin
    full = " ".join(x for x in (lead, first, said, tail) if x); text = _cut(full, SK.TEXT_MOST)
    return text, [x for x in (own[len(kept):].strip(" ,;:-"), full[len(text):].strip(" ,;:-")) if x and x not in text]      # a mend may say the shot's words again: what still stands there is not lost

def words(shot, tail=""):
    """What a form-D picture is asked with: the look's own words, the figure's sentence (or 'No people anywhere.'), then the shot - inside the
    sellers' limit, the shot's words giving way to `tail` (a first picture's light words, a mend's words) down to SHOT_LEAST characters."""
    return _fit(shot, tail)[0]

MEASURED_USD = {"pic_google": 0.0503}      # F5 (help desk 3 audit, 19 Dec 2026): the mean of the 14 measured sample_pic_google rows of the sample runs SMP50242251003 and SMP50246249182 (his Cost_Log, 18 Dec 2026: Rs 69.69 at Rs 99 a dollar, Rs 4.51 to 5.44 each); the maker's bound stays 0.06

def plan_usd(figure=True):
    """F5: USD one picture is counted at in the month's PLAN (costguard's Short lines): its maker's measured mean (MEASURED_USD) where one is on
    file, else its bound (usd). The money doors before a buy keep the bound."""
    k = figure_kind() if figure else plain_kind()
    return MEASURED_USD.get(k, float(SK.KINDS[k]["bound"]) * MK.times(k) if k in PLAIN_KINDS or k in MK.FOUND else usd(figure))      # FOREVER 6: at the seller's price of today

def usd(figure=True):
    """USD one picture is counted at before it is bought: its maker's bound (a figure shot: FIGURE_KIND; a shot without the figure: the cell's - a
    mistyped cell is counted at the dearer maker: the Short itself is not started, and an estimate only errs upward)."""
    if figure: return MK.bound(figure_kind())
    return MK.bound(plain_kind()) if may("plain", plain_kind()) else max(float(SK.KINDS[k]["bound"]) for k in PLAIN_KINDS)

def pic_item(figure=True):
    """The Cost_Log item a picture is booked under: image, or image_ref when Google's role model draws it (anim.gemini_image books its own row)."""
    return "image_ref" if (figure_kind() if figure else plain_kind()) == MK.ROLE else "image"

def _clip_row():
    """The kind an estimate prices a clip by: the cell's; a mistyped cell is counted at the dearest clip kind (the Short itself is not started)."""
    k = clip_kind(); return k if may("clip", k) else max(CLIP_KINDS, key=lambda x: float(SK.KINDS[x]["bound"]))

def clip_usd(): return float(SK.KINDS[_clip_row()]["bound"]) * MK.times(_clip_row())      # FOREVER 6: at the seller's price of today; STAGE 1 D2: USD one clip is counted at before it is bought - its kind's bound

def clip_s():
    """The seconds one clip of the cell's kind is booked with (sellers.SECONDS: what the kind's request buys)."""
    from whatifs import sellers as SL
    return float(SL.SECONDS[_clip_row()])

def clip_count():
    """STAGE 1 D2: the clips one form-D Short is counted with before its plan exists - the clip seconds a Short may buy (governor.d_clip_s: P1's share)
    in clips of the kind's own seconds, at least one (as shortseat.clip_count counts the hero model's)."""
    from whatifs import governor as G
    return max(1, int(float(G.d_clip_s()) // clip_s()))

def sheet(wd):
    """The figure's sheet as a picture file in the Short's folder (cell SHORT_SHEET_FILE: a file, or 'drive:<its Drive id>'), read BEFORE any
    picture is bought. No cell, no file, or a file that is no picture: it raises - no sheet, no paid picture."""
    from PIL import Image
    ref = str(S("SHORT_SHEET_FILE") or "").strip()
    if not ref: raise RuntimeError("the figure's sheet is not filed (SHORT_SHEET_FILE is empty): no picture is bought without it")
    path = os.path.join(wd, "sheet.png")
    try:
        if ref.startswith("drive:"):
            from whatifs import publish as PUB
            src = PUB.drive_download(ref[6:], os.path.join(wd, "sheet.src"))
        else: src = ref
        with Image.open(src) as im: im.convert("RGB").save(path, "PNG")
    except Exception as e: raise RuntimeError(f"the figure's sheet could not be read ({type(e).__name__}): no picture is bought without it") from e
    return path

SHEET_ITEM = "sheet_{look}"                      # JOB 30 E6: the sample card's item of the figure's sheet in a look (its ledger key; the card of 18 Dec 2026 bought sheet_A and sheet_B)
SHEET_NAME = "FIGURE SHEET {look}.png"           # ... its name in his Drive (a private file)
SHEET_LOOK_H = 6.0                               # ... and the hours between two looks for it while it is not filed
SHEET_RUNS = 30                                  # the newest sample runs a look reads
SHEET_KEPT = {"B": ("data/figure/sheet_B.png", "f6eea296f47b253ac4e715c69f7243d4b0ab3217bca8fd2ef056891ffc2e5b82")}      # JOB 34 Z3: the sheet of a look as the sample run of 18 Dec 2026 bought it, kept in this repository (a place that does not expire; GitHub drops that run's files on 21 Dec): its file under whatifs/ and the sha256 of its bytes, typed here

def kept_sheet(lk):
    """JOB 34 Z3: (the bytes of the look's sheet kept in this repository, None) - only when the file's sha256 is the one typed beside it and the
    bytes are a picture; else (None, why). The file is read, never written; its bytes go nowhere but his own Drive (file_sheet)."""
    import hashlib, io
    row = SHEET_KEPT.get(lk)
    if not row: return None, f"no sheet of look {lk} is kept in the repository"
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), *row[0].split("/")), "rb") as f: data = f.read()
    except OSError: return None, f"the sheet of look {lk} kept in the repository cannot be read"
    if hashlib.sha256(data).hexdigest() != row[1]: return None, f"the sheet of look {lk} kept in the repository is not the file that was bought (its sha256 differs)"
    try:
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im: im.verify()
    except Exception: return None, f"the sheet of look {lk} kept in the repository is no picture"
    return data, None

def _his_day(ts):
    """'18 Dec' - the India day of a GitHub time stamp ('' when it cannot be read)."""
    import datetime as dt
    try: t = dt.datetime.strptime(str(ts)[:19], "%Y-%m-%dT%H:%M:%S") + dt.timedelta(hours=5, minutes=30)
    except ValueError: return ""
    return f"{t.day} {t:%b}"

def find_sheet(api, lk):
    """JOB 30 E6: (the sheet's bytes, None) as a sample run LEFT it - the newest run whose ledger (artifact sample-ledger-1, ledger.json) holds the
    item sheet_<look> paid with a file, read from that run's kept files (artifact sample-bought); or (None, what the record holds instead)."""
    key = SHEET_ITEM.format(look=lk); seen = ""
    for run in sorted(api.runs(), key=lambda r: str(r.get("created_at") or ""), reverse=True)[:SHEET_RUNS]:
        arts = {a.get("name"): a for a in api.artifacts(run["id"])}
        led = arts.get("sample-ledger-1")
        if not led or led.get("expired"): continue
        try: rows = next((json.loads(v) for k, v in api.files(led["id"]).items() if str(k).replace("\\", "/").rsplit("/", 1)[-1] == "ledger.json"), {}).get("rows") or []
        except (ValueError, AttributeError): continue
        row = next((r for r in rows if isinstance(r, dict) and r.get("key") == key and r.get("state") in ("paid", "over") and r.get("file")), None)
        if not row: continue
        day = _his_day(run.get("created_at")); kept = arts.get("sample-bought")
        if not kept or kept.get("expired"): seen = seen or f"the sample run of {day} bought it, and GitHub no longer keeps that run's files"; continue
        data = next((v for k, v in api.files(kept["id"]).items() if str(k).replace("\\", "/").rsplit("/", 1)[-1] == str(row["file"])), None)
        if not data: seen = seen or f"the sample run of {day} bought it, and its kept files do not hold it"; continue
        try:
            import io
            from PIL import Image
            with Image.open(io.BytesIO(data)) as im: im.verify()
        except Exception: seen = seen or f"the file the sample run of {day} kept as the sheet is no picture"; continue
        return data, None
    return None, seen or "no sample run's record holds the sheet"

def file_sheet(now=None, api=None, upload=None):
    """JOB 30 E6: THE FIGURE'S SHEET FILES ITSELF - its address is typed nowhere in this repository. While stage 1 is on and SHORT_SHEET_FILE is
    empty, at most once every SHEET_LOOK_H hours: the sheet of the cell's look is looked for, put in his Drive as a PRIVATE file, and drive:<its id>
    is written to SHORT_SHEET_FILE - on his Sheet only; the id is never logged. JOB 34 Z3 - TWO ROADS, in this order: (1) the sheet kept in this
    repository (kept_sheet: its sha256 is typed beside it; it does not expire); (2) only when that one cannot be used, the record the sample run
    left on GitHub (find_sheet; GitHub keeps a run's files for a few days). Not found on either, or a fault on the way: SHORT_SHEET_NOTE keeps when
    it looked and why (his dashboard's line, dash._sheet_line), and the next look tries again. Offline (fake mode with no stand-in given: a test,
    the rehearsal) nothing is read and nothing is filed, as before - a rehearsal's Shorts keep their forms.
    Returns 'filed', 'set', 'off', 'waiting' or the reason."""
    import tempfile
    from whatifs.core import now_utc, iso, parse_iso, set_setting, log, env, FAKE
    if not S("STAGE1_FORM_D_ON", bool): return "off"
    if str(S("SHORT_SHEET_FILE") or "").strip(): return "set"
    t = now or now_utc()
    def note(why): set_setting("SHORT_SHEET_NOTE", f"{iso(t)} {why}"); log(f"form D: the figure's sheet is not filed yet - {why}", "WARN"); return why
    if look() not in LOOKS: return note(f"SHORT_LOOK is {look()!r} (it may be {' or '.join(LOOKS)})")
    last = parse_iso(str(S("SHORT_SHEET_NOTE") or "").split(" ", 1)[0])
    if last and 0 <= (t - last).total_seconds() < SHEET_LOOK_H * 3600: return "waiting"
    offline = FAKE and api is None and upload is None                        # a test or the rehearsal, no stand-in given: neither road is walked
    data, kept_why = (None, None) if offline else kept_sheet(look())         # THE FIRST ROAD (JOB 34 Z3): the sheet kept in this repository, checked by its sha256
    if data is None:                                                         # THE SECOND ROAD: the record a sample run left on GitHub
        if api is None:
            if FAKE: data, why = None, "no sample run's record holds the sheet"      # offline: no GitHub call is made
            elif not (env("GH_REPO") and (env("GH_ACTIONS_TOKEN") or env("GH_TOKEN"))): data, why = None, "this job has no GitHub token to read the sample run's record"
            else:
                from whatifs import samples as SMP
                api = SMP.GitHub(env("GH_REPO"), env("GH_ACTIONS_TOKEN") or env("GH_TOKEN"))
        if api is not None:
            try: data, why = find_sheet(api, look())
            except Exception as e: data, why = None, f"the sample run's record could not be read ({type(e).__name__})"      # never its text: it may hold an address
        if data is None: return note(why + (f"; {kept_why}" if kept_why and look() in SHEET_KEPT else ""))      # a kept sheet that could not be used is said beside it
    try:
        if upload is None:
            from whatifs import publish as PUB
            upload = PUB.drive_upload
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sheet.png")
            with open(path, "wb") as f: f.write(data)
            fid = str(upload(path, SHEET_NAME.format(look=look()), public=False, parent=None)[0] or "").strip()
        if not fid: raise RuntimeError("no id")
    except Exception as e: return note(f"the sheet could not be put in your Drive ({type(e).__name__})")
    set_setting("SHORT_SHEET_FILE", "drive:" + fid); set_setting("SHORT_SHEET_NOTE", "")
    log(f"form D: the figure's sheet of look {look()} is filed in his Drive (private) and its cell is set")      # never its id
    return "filed"

def buyer(shot, sheet_path):
    """The one buy of this shot's picture, in the call shape of media.still (make() and the picture check's re-make call it as they call that):
    a shot that shows the figure from FIGURE_KIND with the sheet, any other from the cell's maker with no sheet. Words added behind the shot's
    own (light, mend) are kept; the shot's words give way to them - and RFT-1: what is cut from an order is said in the log, never in silence."""
    fig = shows_figure(shot); base = words(shot)
    def still(prompt, path, episode, seed=None, w=None, h=None, tail="", first=""):
        kind = figure_kind() if fig else plain_kind()      # FOREVER 2: asked at every buy - a maker that went with the last picture is not asked again
        if not fig and not may("plain", kind): raise ValueError(f"SHORT_PLAIN_KIND is {kind!r} (it may be {' or '.join(PLAIN_KINDS)})")      # never bought on a guess
        more = prompt[len(base):] if str(prompt).startswith(base) else ""
        again = bool(more.strip() or first); more = (more.strip() + (" " if more.strip() and str(tail or "").strip() else "") + str(tail or "").strip()).strip()
        asked, lost = _fit(shot, more, first, again)
        if lost:
            from whatifs.core import log
            log(f"Short {episode}: a picture's words are over the seller's {SK.TEXT_MOST} characters - cut, and lost: " + " | ".join(f"'{x[:300]}'" for x in lost), "WARN", episode,
                public=f"Short {episode}: a picture's words are over the seller's {SK.TEXT_MOST} characters - cut ({len(lost)} part(s) lost)")
        return MK.buy("figure" if fig else "plain", kind, asked, episode, path, sheet=sheet_path if fig else None, seed=seed)[0], None
    still.takes_first = True      # CUTS (22 Dec 2026): a picture made again is told what to draw instead before anything else of its shot (shorts2._mend_words)
    still.anew = lambda picture: buyer(dict(shot, picture=picture), sheet_path)      # BATCH 2: a shot whose own words are written anew has its own buyer - this one would send the old words again
    return still


CLIP_BEGUN = "The movement has already begun in the first frame. The camera holds still."      # P1 part C: how every form-D clip is asked - the thing moves, never the camera (the sample clips of 18 Dec 2026 were bought so)
CLIP_NEVER = "no morphing faces, no extra fingers, no text, no lip movement, no camera cuts"      # form D's own list: its look is realistic, so anim.AVOID's "no realistic human skin, no glossy plastic look" is never said to it

MOVE_MOST = 160                                   # the most characters of a scene's move: one clause
NOT_A_MOVE = re.compile(r"\b(?:camera\w*|zoom\w*|pan(?:s|ned|ning)?|doll(?:y|ies|ied|ying)|tracking shot|then)\b|[.!?;]\s", re.I)      # words that name the camera, or a second action

def move_of(beat):
    """CLIP WORDS (22 Dec 2026): the ONE motion the writer gave a form-D scene (its beat's "move"), as its clip is asked with it. "" = none, or one
    that names the camera or tells more than one clause: the clip is then asked as one without a move, and nothing is held or bought for it."""
    m = beat.get("move"); m = plain(m).rstrip(" .,;:-") if isinstance(m, str) else ""
    return "" if len(m) > MOVE_MOST or NOT_A_MOVE.search(m) else m

def shows_move(move, picture):
    """Do these picture words hold what moves - a thing both name, or a person in both?"""
    from whatifs.shortab import _content
    return bool(_content(move) & _content(picture)) or bool(PERSON.search(move) and PERSON.search(picture))

def clip_words(shot):
    """CLIP WORDS (22 Dec 2026): what a form-D clip is asked with - what moves in it (the shot's "doing": shortab.plan) where its scene has a move, its
    movement already begun, the camera still, then what its picture shows (each a sentence of its own) and what must not happen."""
    s = shot or {}; doing = _stop(plain(s.get("doing")))
    return " ".join(x for x in (doing[:1].upper() + doing[1:], CLIP_BEGUN, _stop(plain(s.get("picture"))), CLIP_NEVER + ".") if x)

def clip(img, text, path, episode, sheet_path, seed=None, need=0.0):
    """STAGE 1 D7: one paid clip of a form-D Short, through the sellers' door - the kind the cell SHORT_CLIP_KIND names, started on its own picture
    `img`, with the figure's sheet where the kind takes references; then its shape is measured against its picture (clips.shape_ok): a clip that
    came back in another shape is no clip of this Short (it raises, as a refused clip does). need = the seconds its shot shows: a stand-in for a
    maker that is gone (FOREVER 2) never gives fewer."""
    from whatifs import clips as CL
    kind = clip_kind()
    if not may("clip", kind): raise ValueError(f"SHORT_CLIP_KIND is {kind!r}: no clip is bought on a guess")
    _p, kind = MK.buy("clip", kind, _cut(plain(text), SK.TEXT_MOST), episode, path, start=img, sheet=sheet_path, seed=seed, need=need)
    ok, said = CL.shape_ok(path, img)
    if not ok: raise RuntimeError(f"{kind}: the clip came back in another shape than its start picture ({said}) - the Short is not made of it")
    return path
