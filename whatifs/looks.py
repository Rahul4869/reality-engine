"""STAGE 1 D5, D7, D8: the look, the figure and the voice of a form-D Short - the sample card's own texts (looks.json), the figure's sheet, who makes which picture and clip, who speaks. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re, unicodedata
from whatifs.core import S
from whatifs import samplekinds as SK

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "looks.json")
LOOKS = ("A", "B")                               # cell SHORT_LOOK: the two looks of the sample card
FIGURE_KIND = "pic_google"                       # a shot that SHOWS the figure: the maker that takes the figure's sheet - never another
PLAIN_KINDS = ("pic_google", "pic_plain")        # cell SHORT_PLAIN_KIND: the makers of a shot WITHOUT the figure
CLIP_KINDS = tuple(k for k, v in SK.KINDS.items() if v["ext"] == "mp4")      # cell SHORT_CLIP_KIND (D7): the clip kinds of the sellers' table, every one a valid value
VOICE_KINDS = {"voice_el_v4": ("eleven", "v4"), "voice_el_turbo": ("eleven", "turbo"), "voice_google": ("google", None)}      # cell SHORT_VOICE_D (D8): the sellers' voice kinds as the voice job's (engine, model)
SHOT_LEAST = 100                                 # a shot's own words are never cut under this many characters to make room for a light or mend tail
# the words that name a person in a picture: a shot marked figure-free whose words hold one is a figure shot all the same (the plain maker never draws a person)
PERSON = re.compile(r"\b(man|men|woman|women|person|persons|people|figure|figures|human|humans|somebody|someone|crowd|crowds|child|children|boy|girl|he|him|his|she|her|hers|you|your|yours|yourself)\b", re.I)
_PLAIN = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u2026": "...", "\u00a0": " "}
_CARD = {}


FORMS = ("D", "E")                               # the forms whose pictures, clips and voice come through this module (FORM E: nobody on screen, one place)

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

def plain_kind(now=None):
    """JOB 30 E5 (his pick, by date): the maker of a form-D picture WITHOUT the figure. A kind he typed in SHORT_PLAIN_KIND wins. While that cell
    holds its shipped value: pic_plain from the moment a form-D Short after the first FIRST_D was planned short of moving shots, to the end of
    that month (SHORT_PLAIN_SINCE, written by note_moving); else the month's entry of SHORT_PLAIN_BY_MONTH (January 2027: pic_plain); else the cell
    (pic_google: December 2026, and from 1 February 2027). An entry that names no maker is not followed: the cell stands."""
    from whatifs.core import DEFAULTS, now_utc
    cell = str(S("SHORT_PLAIN_KIND") or "").strip()
    if cell != DEFAULTS["SHORT_PLAIN_KIND"][0]: return cell
    mk = (now or now_utc()).strftime("%Y-%m")
    if str(S("SHORT_PLAIN_SINCE") or "").strip()[:7] == mk: return YIELD_KIND
    dated = str(_by_month("SHORT_PLAIN_BY_MONTH").get(mk) or "").strip()
    return dated if dated in PLAIN_KINDS else cell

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

def clip_kind(): return str(S("SHORT_CLIP_KIND") or "").strip()

def voice_pick():
    """(voice kind, voice name) of cell SHORT_VOICE_D, written '<voice kind>|<name>'."""
    k, _, n = str(S("SHORT_VOICE_D") or "").partition("|"); return k.strip(), n.strip()

def voice_force(fmt):
    """STAGE 1 D8: `with looks.voice_force(fmt):` - inside it the voice job of a form-D Short speaks with the engine, the model and the voice the
    cell SHORT_VOICE_D names (eleven.forcing, the voice trial's own switch). Any other form, and a long video: nothing is picked, the voice job
    speaks as before (VOICE_ENGINE_PICK). An unreadable cell raises: no voice is bought on a guess. FORM E speaks with the same cell."""
    import contextlib
    if str(fmt or "") not in FORMS: return contextlib.nullcontext()
    kind, name = voice_pick()
    if kind not in VOICE_KINDS or not name: raise ValueError(f"SHORT_VOICE_D is {str(S('SHORT_VOICE_D') or '')!r}: it names a voice kind and a voice")
    from whatifs import eleven as EL
    return EL.forcing(VOICE_KINDS[kind][0], VOICE_KINDS[kind][1], name)

def ready(fmt="D"):
    """Why a form-D Short cannot be made with the cells as they are ('' = it can), asked BEFORE its first paid call: the look, the maker of the
    shots without the figure, the clip kind, the voice, the figure's sheet. A cell's value is never guessed or mended. FORM E asks for no sheet and
    no plain maker: nobody is on screen, and every picture comes from the maker that takes its first one as the reference (buyer)."""
    if look() not in LOOKS: return f"SHORT_LOOK is {look()!r} (it may be {' or '.join(LOOKS)})"
    if fmt != "E" and plain_kind() not in PLAIN_KINDS: return f"SHORT_PLAIN_KIND is {plain_kind()!r} (it may be {' or '.join(PLAIN_KINDS)})"
    if clip_kind() not in CLIP_KINDS: return f"SHORT_CLIP_KIND is {clip_kind()!r} (it may be {', '.join(CLIP_KINDS)})"
    if voice_pick()[0] not in VOICE_KINDS or not voice_pick()[1]: return f"SHORT_VOICE_D is {str(S('SHORT_VOICE_D') or '')!r} (it is '<voice kind>|<voice name>'; the kind may be {', '.join(VOICE_KINDS)})"
    if fmt != "E" and not str(S("SHORT_SHEET_FILE") or "").strip(): return "SHORT_SHEET_FILE is empty: the figure's sheet is not filed, and no picture of the figure is bought without it"
    return ""

def shows_figure(shot):
    """Does this picture show the figure? Yes - unless its writer marked it figure-free ("figure": false) AND its words name no person (PERSON):
    an unmarked or unclear shot is a figure shot, so the plain maker is never asked for a person. FORM E: its plan marks every shot "nobody" - the
    form says it, never the words ("your street" is an empty street)."""
    if isinstance(shot, dict) and shot.get("nobody"): return False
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

PLACE_SAID = "One place in one light, the same in every picture: {place}."      # FORM E: ONE SCENE LOCK - said with every picture
REF_SAID = "The reference picture is that same place a little earlier: keep its place, its main thing, its colours and its light, and show what is new now."      # ... and with every picture that has the reference
CLIP_SAME = "It is the same place and the same light from the first frame to the last: {place}."      # ... and with every clip
CLIP_ON = "It goes on from the clip before: {before}."
CLIP_NOBODY = "no people, no morphing shapes, no text, no camera cuts"      # FORM E's own list: nobody is on screen, so no word of faces, fingers or lips

def anchor(fmt, wd):
    """What the pictures and clips of a Short are bought with beside their words: form D the figure's sheet (sheet: it raises without one); FORM E the
    Short's own FIRST picture (its path: nothing is read or bought here); any other form None (the older roads)."""
    return sheet(wd) if fmt == "D" else os.path.join(wd, "f0.png") if fmt == "E" else None

def _refs(shot, path):
    """FORM E: the reference a picture is bought with. Every later picture: the first one. The first itself: none - or, made again when the others stand
    already (the look over all pictures, a file mend), the second one, which was drawn from it: the place stays the one they all show."""
    if (shot or {}).get("i"): return [path]
    second = os.path.join(os.path.dirname(path), "f1.png"); return [second] if os.path.isfile(second) else []

def _lead(shot):
    c = card()
    if shot.get("nobody"): return " ".join(x for x in (c["looks"][look()], c["nobody"], PLACE_SAID.format(place=plain(shot["place"]).rstrip(".")) if shot.get("place") else "", REF_SAID if shot.get("ref") else "") if x)
    return c["looks"][look()] + " " + (figure_words(shot) if shows_figure(shot) else c["nobody"])

def words(shot, tail=""):
    """What a form-D picture is asked with: the look's own words, the figure's sentence (or 'No people anywhere.'), then the shot - inside the
    sellers' limit, the shot's words giving way to `tail` (a first picture's light words, a mend's words) down to SHOT_LEAST characters."""
    lead = _lead(shot); tail = plain(tail)
    room = SK.TEXT_MOST - len(lead) - 1 - (len(tail) + 2 if tail else 0)
    said = _cut(plain(shot.get("picture")), max(SHOT_LEAST, room))
    if tail: said = _stop(said)      # BATCH 2 (the desk, 22 Dec): the shot's words end before the light or mend words begin
    return _cut(" ".join(x for x in (lead, said, tail) if x), SK.TEXT_MOST)

MEASURED_USD = {"pic_google": 0.0503}      # F5 (help desk 3 audit, 19 Dec 2026): the mean of the 14 measured sample_pic_google rows of the sample runs SMP50242251003 and SMP50246249182 (his Cost_Log, 18 Dec 2026: Rs 69.69 at Rs 99 a dollar, Rs 4.51 to 5.44 each); the maker's bound stays 0.06

def plan_usd(figure=True):
    """F5: USD one picture is counted at in the month's PLAN (costguard's Short lines): its maker's measured mean (MEASURED_USD) where one is on
    file, else its bound (usd). The money doors before a buy keep the bound."""
    k = FIGURE_KIND if figure else (plain_kind() if plain_kind() in PLAIN_KINDS else None)
    return MEASURED_USD.get(k, usd(figure)) if k else usd(figure)

def usd(figure=True):
    """USD one picture is counted at before it is bought: its maker's bound (a figure shot: FIGURE_KIND; a shot without the figure: the cell's - a
    mistyped cell is counted at the dearer maker: the Short itself is not started, and an estimate only errs upward)."""
    if figure: return float(SK.KINDS[FIGURE_KIND]["bound"])
    return float(SK.KINDS[plain_kind()]["bound"]) if plain_kind() in PLAIN_KINDS else max(float(SK.KINDS[k]["bound"]) for k in PLAIN_KINDS)

def _clip_row():
    """The kind an estimate prices a clip by: the cell's; a mistyped cell is counted at the dearest clip kind (the Short itself is not started)."""
    k = clip_kind(); return k if k in CLIP_KINDS else max(CLIP_KINDS, key=lambda x: float(SK.KINDS[x]["bound"]))

def clip_usd(): return float(SK.KINDS[_clip_row()]["bound"])      # STAGE 1 D2: USD one clip is counted at before it is bought - its kind's bound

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
    own (light, mend) are kept; the shot's words give way to them. FORM E (a "nobody" shot; `sheet_path` = anchor: its first picture): every picture
    from FIGURE_KIND, the maker that takes a reference, with the reference _refs names - asked at the moment it is bought."""
    from whatifs import sellers as SL
    if shot.get("nobody"):
        base0 = words(shot)
        def one_place(prompt, path, episode, seed=None, w=None, h=None, tail=""):
            refs = _refs(shot, sheet_path); own = dict(shot, ref=bool(refs)); more = prompt[len(base0):] if str(prompt).startswith(base0) else ""
            return SL.buy(FIGURE_KIND, words(own, " ".join(x for x in (more.strip(), str(tail or "").strip()) if x)), episode, path, refs=refs, seed=seed), None
        one_place.anew = lambda picture: buyer(dict(shot, picture=picture), sheet_path)
        return one_place
    fig = shows_figure(shot); kind = FIGURE_KIND if fig else plain_kind(); base = words(shot)
    def still(prompt, path, episode, seed=None, w=None, h=None, tail=""):
        if not fig and kind not in PLAIN_KINDS: raise ValueError(f"SHORT_PLAIN_KIND is {kind!r} (it may be {' or '.join(PLAIN_KINDS)})")      # never bought on a guess
        more = prompt[len(base):] if str(prompt).startswith(base) else ""
        more = (more.strip() + (" " if more.strip() and str(tail or "").strip() else "") + str(tail or "").strip()).strip()
        return SL.buy(kind, words(shot, more) if more else base, episode, path, refs=[sheet_path] if fig else (), seed=seed), None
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
    movement already begun, the camera still, then what its picture shows (each a sentence of its own) and what must not happen. FORM E: also what goes
    on from the clip before it, and the same place in the same light; its picture's words give way inside the sellers' limit, never those."""
    s = shot or {}; doing = _stop(plain(s.get("doing")))
    if s.get("nobody"):
        head = " ".join(x for x in (doing[:1].upper() + doing[1:], CLIP_ON.format(before=plain(s["before"]).rstrip(" .")) if s.get("before") else "", CLIP_BEGUN) if x)
        tail = " ".join(x for x in (CLIP_SAME.format(place=plain(s["place"]).rstrip(".")) if s.get("place") else "", CLIP_NOBODY + ".") if x)
        return " ".join(x for x in (head, _stop(_cut(plain(s.get("picture")), SK.TEXT_MOST - len(head) - len(tail) - 3)), tail) if x)
    return " ".join(x for x in (doing[:1].upper() + doing[1:], CLIP_BEGUN, _stop(plain(s.get("picture"))), CLIP_NEVER + ".") if x)

def clip(img, text, path, episode, sheet_path, seed=None):
    """STAGE 1 D7: one paid clip of a form-D Short, through the sellers' door - the kind the cell SHORT_CLIP_KIND names, started on its own picture
    `img`, with the figure's sheet where the kind takes references; then its shape is measured against its picture (clips.shape_ok): a clip that
    came back in another shape is no clip of this Short (it raises, as a refused clip does)."""
    from whatifs import clips as CL, sellers as SL
    kind = clip_kind()
    if kind not in CLIP_KINDS: raise ValueError(f"SHORT_CLIP_KIND is {kind!r}: no clip is bought on a guess")
    SL.buy(kind, _cut(plain(text), SK.TEXT_MOST), episode, path, start=img, refs=[sheet_path] if int(SK.KINDS[kind].get("max_refs") or 0) > 0 else (), seed=seed)
    ok, said = CL.shape_ok(path, img)
    if not ok: raise RuntimeError(f"{kind}: the clip came back in another shape than its start picture ({said}) - the Short is not made of it")
    return path
