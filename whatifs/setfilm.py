"""THE LONG FILM OF A SET: wide, drawn, voiced and scored by the story road's own parts, over as many jobs as it needs; its money, its film file and its way to the public. See docs/CURRENT/SYSTEM.md."""
# Called by cli (special --kind set); the tick starts that job (start). Everything ships off (cell SET_ON). ONE JOB does one thing: plan a set, write its long film, or make the film as far as the clock carries it. What is made
# is kept in his Drive at once (rows of kind "setmade" on tab Stories), so the next job on an empty disk goes on from there. Every picture is drawn wide, also one whose moment a Short shows: a Short's picture is upright and
# never goes into this film, and a Short is never cut out of a wide one (that needs a picture of 3414 x 1920, and no maker of the road draws one). Nothing is bought before the whole rest of the film fits the money.
from __future__ import annotations
import datetime as dt, hashlib, json, math, os, re, subprocess, tempfile, zipfile

from whatifs.core import GoogleSignInDead, S, WORK, _swallowed, iso, log, now_utc, our_fault, parse_iso, quiet, scrub, set_setting, store
from whatifs import setjudge as SJ, setplan as SPL, storypics as PICS, storyrun as STR, storyshort as ST, storysound as SS, storytake as TAKE, truecolour as TC

KIND, MADE = SJ.KIND, "setmade"
W, H, FPS = 1920, 1080, 30
BATCH = 8                       # so many pictures are made and kept in one go: a job that dies in the middle loses no more than these (it was 36, about Rs 270, 25 Dec 2026)
FREE_BATCH = 36                 # ... and on the free machine
PICTURES_MIN, CLIPS_MIN, FILM_MIN = 40, 35, 65      # minutes the job must still have for the next pictures, for the clips, for the film with its look: an ESTIMATE: a wide film of 560 s took 16 minutes to cut offline, enlarging a picture takes 14 s (both measured online 25 Dec 2026)
VOICE_S = 50.0                  # so much of the film is spoken in one piece (storyvoice.speak holds what runs over 59.5 s)
LOST_MOST = 3                   # so many pictures may stay without a faultless one: the picture before it is shown instead, from another side; never the first, a hero or a clip
JOBS_MOST = 12                  # the jobs one long film gets
GAP_H = 2.0                     # between two jobs of a set
SCENE_AWAKE_H = 9.0      # ... and one in so many hours also while the eldest film never rests (up to 80 a month: three Shorts of each of 25 films are 75; with 12 hours the first Short of a film was cut a day after it)
SCENE_TURN_H, TURN = 8.0, "sceneturn"      # while films in the making fill every job, a due scene Short gets one job in so many hours (three a day); TURN = its row on tab Stories
REST_H = 24.0                   # after a job that found no money for the film
ZOOM = {"whole": (1.0, 0.5), "left": (1.4, 0.36), "middle": (1.4, 0.5), "right": (1.4, 0.64)}      # a view: how near the camera stands, and where the middle of what it sees lies from left to right
BAIT_MIN = 6.0                  # minutes this job must have left for one bait clip cut

class Held(RuntimeError): pass

def _batch():
    """How many pictures go in one go: few where they are bought; many on the free machine, which is loaded anew for each go and is no money of his."""
    from whatifs import freemotion as FM
    return FREE_BATCH if FM.on() else BATCH


# ------------------------------------------------------------------ the money
def price(pics, clips, sec, shown, writing=True, spoken=False, ep="", sheets=0, asks=0, letters=None):
    """What such a film costs him in rupees: {"inr", "lines", "machine_usd", "credit_inr"}. A share of its pictures and clips is made on the free machine, as far as one film's stop (cell SET_FILM_USD) and this month's free
    dollars reach; the rest is bought. sheets = the people drawn for it, asks = the looks that find what its near shots go near to, letters = what its voices speak (extra). credit_inr = what the free share would cost: it is no money of his and is said beside the sum. Wide clips are not measured on the machine (cloud_motion.GEN)."""
    from whatifs import freemotion as FM, looks as LK, samplekinds as SK
    u = S("USD_INR", float); p, c = math.ceil(pics * (1 + STR.AGAIN)), math.ceil(clips * (1 + STR.AGAIN)); w, h = Wide.EDIT; e = FM.CP.MODELS["edit"]
    usd = (FM.CP.pictures_s("edit", [{"w": w, "h": h, "tries": 1, "refs": [1]}] * p) + (math.ceil(pics / _batch()) - 1) * FM.CP.pictures_s("edit", [])) * e["usd_s"] if p else 0.0
    usd += FM.CM.RATE * FM.CM.takes_s([{"w": Wide.CLIP[0], "h": Wide.CLIP[1], "n": 125, "tries": 1}] * c, False) if c else 0.0; free = 0.0
    if FM.on() and usd:
        try: had = sum(FM._n(r.get("usd"), 1.0) for r in FM._rows() if ep and str(r.get("ep")) == ep); free = max(0.0, min(1.0, (S("SET_FILM_USD", float) - had) / usd, (FM.free_usd() - FM.used_usd()) / usd))
        except Exception as x: log(f"set film: the free machines' month was not read ({scrub(x)[:100]}): every picture and clip is counted as bought", "WARN")
    m = STR.writer_prices(); words = 2 * math.ceil(sec / SPL.SCRIPT_S)
    L = {"pictures": ((1 - free) * p + sheets) * LK.plan_usd() * u, "clips": (1 - free) * c * SK.KINDS["clip_heygen_768_5s"]["bound"] * u, "looks at them": (p + c + sheets + asks) * STR.look_inr(), "voices": 0.0 if spoken else _voices_inr(sec, letters), "judge": SJ.looks_inr(shown) if shown else 0.0,
         "script": words * (SPL.SCRIPT_TOK[0] * float(m["in"]) + SPL.SCRIPT_TOK[1] * float(m["out"])) / 1e6 * u if writing else 0.0}
    return {"inr": round(sum(L.values()), 1), "lines": {k: round(v, 1) for k, v in L.items()}, "machine_usd": round(usd * free, 2), "credit_inr": round(usd * free * u, 1)}

def _voices_inr(sec, letters=None):
    """The voices of a film of so many seconds; of a written one by its letters: the seller is paid by them, and a story film is silent for long (a share of them is spoken again)."""
    from whatifs import costguard as CG, eleven as EL
    x = CG._voice_line(STR.FORM, sec)
    return x["inr"] * letters / EL.chars(sec) * (1 + STR.AGAIN) / (1 + max(0, S("TTS_RETAKES", int))) if letters is not None and x["item"] == "eleven_tts" else x["inr"]

def room(clips, sec):
    """The most pictures, those that a Short shows too with the new ones, that a film of so many clips and seconds may have inside SET_COST_MAX_INR at today's prices. The writer is told it before it writes."""
    most = S("SET_COST_MAX_INR", float); shown = min(sec, SJ.OPEN_S + SJ.LAST_S + 2 * SJ.SIDE_S * 9); n = 0
    while n < 200 and price(n + 1, clips, sec, shown)["inr"] <= most: n += 1
    return n

def _spent(ep):
    """What this film cost so far: its rows in the books, and its orders whose answer is not in them yet at their highest price - a job that died paid them perhaps (governor._paid_for counts both; its voices are booked as "<ep>|short")."""
    from whatifs import governor as G
    return G._paid_for({ep})

def _most(p): return min(S("SET_COST_MAX_INR", float), float(p["film"].get("most") or "inf"))      # the most rupees this film may cost

def _letters(fs):
    """The letters its voices are paid for (with the marks of tone)."""
    from whatifs import eleven as EL, storyvoice as SV
    return sum(len(EL.say(u)) + 1 for u, _s in SV._units(fs))

def extra(p, have=()):
    """{"sheets", "asks", "letters"} still to be paid for this film beside its pictures and clips: the sheets of people who are not of the kept cast (a set's are drawn for its Shorts), and one look for each picture that shots go near to, one for each such shot on a clip."""
    fs = p["film"]["script"]; xs = ST.shots(fs); near = [k for k, x in enumerate(xs, 1) if x.get("near")]; kept = {c["id"]: c["words"] for c in ST.cast()}; on = {i for x in xs for i in x["figures"]}; there = ((have.get("sheets") or {}).get("who") or []) if isinstance(have, dict) else []
    return {"sheets": sum(1 for f in fs.get("figures") or [] if f["id"] in on and f["id"] not in there and kept.get(f["id"]) != f["words"]) if p.get("alone") and "people" not in have else 0,
            "asks": (len({ST.base(fs, k) for k in near if xs[k - 1].get("take") == "picture"}) if "places" not in have else 0) + sum(1 for k in near if xs[k - 1].get("take") != "picture"), "letters": max(0, _letters(fs) - sum(int(n.get("letters") or 0) for n in (have.values() if isinstance(have, dict) else ())))}      # a kept piece of the voice is counted as spent

def _pays(p, ep, pics, clips, sec, spoken=True, have=()):
    """THE MONEY STOP, asked before the voices, the people, every batch of pictures, before the clips and before the film: what was spent on it and all that is still to come stay under SET_COST_MAX_INR, and the month's own door
    has room for the rest. Raises Waits; told once."""
    from whatifs import governor as G
    from whatifs.core import flush_costs
    flush_costs(); had, rest = _spent(ep), price(pics, clips, sec, _shown(p, sec), writing=False, spoken=spoken, ep=ep, **extra(p, have))["inr"]; most = _most(p)
    ok, why = (False, f"Rs {had:.0f} are spent on it and Rs {rest:.0f} are to come; Rs {most:.0f} is the most") if had + rest > most else G.extras_allowed(rest, kind="film", ref=ep)
    if not ok: _no_money(p, ep, rest, why)

def _no_money(p, ep, rest, why):
    """The film waits for money: told once, nothing of it is lost. Raises Waits."""
    from whatifs import governor as G, notify as NT
    try: NT.send("slot_skipped", f"The long film {'' if p.get('alone') else 'of the set '}'{p['title']}' waits for money: Rs {rest:.0f} are needed for the rest of it. Nothing of it is lost{', it goes on first, and the Shorts wait for it' if G.long_first() else ', and the Shorts go on'}.", episode=ep, dedupe_key=f"set_money|{p['id']}")
    except Exception as x: log(f"the line about the waiting long film was not sent: {scrub(x)[:120]}", "WARN")
    raise Waits(f"money: {why}")

def _no_voice(p, ep, why):
    """The voice cannot speak now (no key, its month's money is used up, its seller refuses): the film waits as it waits for money, told once. Raises Waits."""
    from whatifs import notify as NT
    try: NT.send("slot_skipped", f"The long film '{p['title']}' waits for its voice: {why}. It is asked again later. Nothing of it is lost.", episode=ep, dedupe_key=f"set_voice|{p['id']}")
    except Exception as x: log(f"the line about the waiting long film was not sent: {scrub(x)[:120]}", "WARN")
    raise Waits(f"voice: {why}")

def _stays(p, ep, what, why):
    """The one long film without Shorts is never given up for a person, a picture or a clip nobody could make: what is paid is kept and the film waits, told once - the desk gives it other words or starts it again (26 Dec 2026). Raises Waits."""
    from whatifs import notify as NT
    try: NT.send("slot_skipped", f"The long film '{p['title']}' waits: {why}. What is made of it is kept, nothing of it is lost.", episode=ep, dedupe_key=f"set_{what}|{p['id']}")
    except Exception as x: log(f"the line about the waiting long film was not sent: {scrub(x)[:120]}", "WARN")
    raise Waits(f"{what}: {why}")

def _no_people(p, ep, wd, why):
    """Somebody got no sheet: the sheets that came are paid, so they are kept first. Raises Waits."""
    names = sorted(n for n in os.listdir(wd) if re.fullmatch(r"sheet_[A-Z0-9_]+\.png", n))
    if names: _store(p, "sheets", wd, names, {"who": [n[6:-4] for n in names]})
    _stays(p, ep, "people", why)

class Waits(RuntimeError): pass

_FELL = {}                      # {film: {what fell back: [the shots or pictures]}}: it stands on the film's row, the desk looks at the film with it
def _fell(ep, what, k=None):
    ks = _FELL.setdefault(ep, {}).setdefault(what, [])
    if k is not None and k not in ks: ks.append(k)
def _fallen(ep): return "; ".join(w + (": " + ", ".join(map(str, sorted(ks))) if ks else "") for w, ks in _FELL.get(ep, {}).items())
LOOKS = "its first pictures are there: the desk looks at them (cell LONG_ALONE, look)"

def _shown(p, sec): return 0 if p.get("alone") else SJ.shown_s(SJ.pieces(SPL.record(p)["chapters"], sec))      # a long film without Shorts goes before no judge: the desk looks at it (publicdoor.waiting)

def _clock(need):
    """Is there time in this job for the next step? And is he paused?"""
    from whatifs import shorts2 as SH
    from whatifs.manage import paused
    left = SH.time_left_min()
    if paused() and not _BY_HAND: raise Waits("the engine is paused")
    if left is not None and left < need: raise Waits(f"{left:.0f} minutes are left of this job, the next step needs {need}: the next job goes on from here")


# ------------------------------------------------------------------ what is made stays made
def _rows(p):
    rows = {r["id"].split("|", 1)[1]: r for r in ST.rows(MADE) if r["id"].startswith(p["id"] + "|")}; on_way = rows.pop("alive-next", None)
    if on_way and on_way.get("note") and on_way["note"] != (rows.get("alive") or {}).get("note"):      # 1 Jan 2027: a job killed after its clips were put in his Drive and before their row: they are found by the name it wrote down first, not made again
        from whatifs import storymask as MASK
        if ids := MASK._in_store(on_way["note"]): SPL._row(MADE, f"{p['id']}|alive", short_id=ids[0], note=on_way["note"], json=on_way["json"]); rows["alive"] = dict(on_way, id=f"{p['id']}|alive", short_id=ids[0])
    return rows

def _store(p, what, wd, names, note=None):
    """The named files as one archive in his Drive, and its row. A step that could not be kept is made again by the next job, so it stops the film here."""
    from whatifs import publish as PUB
    z = os.path.join(wd, f"{p['id']}_{what}.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for n in names: f.write(os.path.join(wd, n), n)
    name = os.path.basename(z)
    if what == "alive": name = f"{p['id']}_alive_{os.urandom(12).hex()}.zip"; SPL._row(MADE, f"{p['id']}|alive-next", note=name, json=SPL._js(note or {}))      # its name, on record before it goes up
    try: fid = str(PUB.drive_upload(z, name)[0])
    except Exception:
        if p.get("out") == what: p.pop("out"); p["unkept"] = True      # JOB K22: this job lives and knows it was not kept: it is bought again, never drawn flat (a killed job's mark stays)
        raise
    p.pop("unkept", None); SPL._row(MADE, f"{p['id']}|{what}", short_id=fid, **({"note": name} if what == "alive" else {}), json=SPL._js(note or {})); os.remove(z)

THROWN = re.compile(r"scene\d+|silent|voice\d+|pic\d+|eyefirst|own_\w+")      # steps of a film that is public: its scenes without sound, its voice in pieces; the film, its words, voice, record and covers (clickrules swaps one later) stay for ever
def clean(fid):
    """A film is out: the big steps on its way leave the Drive (a year of them fills it); how many went."""
    from whatifs import publish as PUB
    return sum(bool(r.get("short_id") and PUB.drive_delete(r["short_id"])) for what, r in _rows({"id": fid}).items() if THROWN.fullmatch(what))

OLD_D, SWEPT_MOST = 60, 30      # so many days after a film is public its raw pictures leave the Drive, about so many files a job
def sweep_old(now=None):
    """The raw pictures of films POSTED and public for more than OLD_D days leave his Drive (scenes being drawn, the drawn road's pictures, painted sheets); how many files went. What a later job reads stays: the film, words, voice, record, covers, cut fields, the people's sheets and the moving clips."""
    from whatifs import publish as PUB, shown as SHOWN
    now = now or now_utc(); rows = [r for r in store().rows("Specials") if r.get("status") == "POSTED" and str(r.get("yt_id") or "").strip()]
    hours = SHOWN.public_hours(rows, now); public = {str(r.get("id")) for r in rows if (t := hours.get(str(r.get("id")))) and t < now - dt.timedelta(days=OLD_D)}; gone = 0
    for r in ST.rows(MADE):
        if gone >= SWEPT_MOST: break
        fid, _, what = str(r.get("id") or "").partition("|")
        if fid not in public or not r.get("short_id") or not what.startswith(("paint-", "pscene", "pic-")): continue
        try:
            if what.startswith("paint-"): gone += _sheet_apart(fid, what[len("paint-"):], r["short_id"])
            if PUB.drive_delete(r["short_id"]): SPL._row(MADE, r["id"], short_id=""); gone += 1
        except Exception as x: log(f"old picture files of {fid} were not cleaned up this time: {type(x).__name__}: {scrub(x)[:100]}", "WARN", fid)
    return gone

def _sheet_apart(fid, sid, archive):
    """Before a painted sheet's archive goes: every cut field in it is kept under its own name (a Short reads it so), and so is the people's sheet; any other raw sheet under its own name goes too. How many went."""
    from whatifs import flowplan as FP, paintbuy as PB, publish as PUB, storymask as MASK
    cast = sid.startswith(FP.CAST); raw = [] if cast else [PB.sheet_name(fid, sid), PB.sheet_name(fid, f"{sid}_first")]; n = 0
    with tempfile.TemporaryDirectory() as d:
        z = os.path.join(d, "sheet.zip")
        try: PUB.drive_download(archive, z)
        except PUB.DriveGone: z = ""      # nothing is left in it to lose
        if z:
            with zipfile.ZipFile(z) as f:
                for m in f.namelist():      # K30 M3: the order written beside a sheet names its copies in the store
                    if not cast and m.endswith(".order"): key = f.read(m).decode("ascii", "ignore").strip(); raw += [PB.kept_name(fid, sid, key), PB.kept_name(fid, f"{sid}_first", key)]
                for m in f.namelist():
                    name = os.path.basename(m)
                    if name not in raw and not name.endswith(".order") and not MASK._in_store(name): PUB.drive_upload(f.extract(m, d), name)
    for name in raw:
        for x in MASK._in_store(name):
            if not PUB.drive_delete(x): raise RuntimeError("Drive did not delete a raw sheet")
            n += 1
    return n


def _rescued(p, ep, wd, what, had):
    """The job stops in the middle of a batch: the whole pictures or clips it had got are paid, so they are kept before the error goes on its way (25 Dec 2026). had = {shot: its file}."""
    from PIL import Image
    try:
        for k, f in had.items():
            if what == "clip": os.replace(f, os.path.join(wd, f"c{k:03d}.mp4"))
            else:
                with Image.open(f) as im: im.convert("RGB").save(os.path.join(wd, f"p{k:03d}.png"))
        if what == "clip": _store(p, "clips", wd, sorted(n for n in os.listdir(wd) if re.fullmatch(r"c\d{3}\.mp4", n)))
        else: _store(p, f"pictures{min(had):03d}-{now_utc():%d%H%M%S%f}", wd, [f"p{k:03d}.png" for k in had], {"lost": []})
    except Exception as e: log(f"set film {ep}: what was made before it stopped was not kept ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep)

def _back(p, wd, only=""):
    """Everything earlier jobs made (or that one thing), on this job's disk: {what: its note}."""
    from whatifs import publish as PUB
    out = {}
    for what, r in sorted(_rows(p).items(), key=lambda x: x[0] != "rec"):      # the small record first: it holds a second copy of the paper and of comic.json, older than the ones a mend kept since (26 Dec 2026)
        if only and what != only or not r.get("short_id"): continue      # swept (sweep_old)
        z = os.path.join(wd, "back.zip")
        try:
            PUB.drive_download(r["short_id"], z)
            with zipfile.ZipFile(z) as f: f.extractall(wd)
        except (PUB.DriveGone, zipfile.BadZipFile):
            if only or not what.startswith("kscene"): raise
            continue      # a 3D piece that is gone or broken is drawn again for nothing (kit3d.scenes): it never stops the film's job
        os.remove(z); out[what] = json.loads(r.get("json") or "{}")
    return out


# ------------------------------------------------------------------ the makers, wide
class Wide(PICS.Machine):
    EDIT, SCENE, CLIP = (1360, 768), (2048, 1152), (1280, 720)
    def most(self): return S("SET_FILM_USD", float)

class WideStandIn(PICS.StandIn):
    PICTURE = "pic_google_wide"

NAMED = re.compile(r"\b(?:lights?\b(?!-|\s+(?:skin|skinned|hair|haired|wood|wooden|blue|brown|gr[ea]y|green|red|pink|yellow|orange|purple|violet|white|beige|blonde?)\b(?!\s+and\b))|(?:day|moon|sun|star|candle|lamp|torch|fire|street|spot|head|flash|twi)lights?|lit|lamps?(?! posts?\b)|sun(?:ny|rise|set|shine)?|moon|candles?|dawn|dusk|twilight|morning|noon|afternoon|evening|nights?|daytime|sky|skies)\b", re.I)      # words that say what light a picture has: a light, a time of day, a sky; "a flight of stairs", "light brown hair" say none, "the light grey and weak" does
def words(st, k, short=False):
    """The words of picture k of a long film: a Short's, wide, with its far background clear in every mood (its shots go near into it) - and where the shot's own words or its place name a light, the light of the music's mood is
    not said on top of it (25 Dec 2026: a grey photograph was ordered in a violet evening)."""
    w = PICS.picture_words(st, k, short).replace("vertical 9:16", "wide 16:9"); x = ST.shots(st)[k - 1]; own = f"{x['start']} {next(p['words'] for p in st['places'] if p['id'] == x['place'])}"
    for near, far in PICS.WIDE.items(): w = w.replace(near, far)
    return w.replace(" " + PICS.light(st, k), "", 1) if NAMED.search(own) else w

def people(p, ep, wd, by):
    """{figure: its sheet}: the kept people's own, those the set's Shorts were drawn from (their private archives), a new one only for somebody no Short has."""
    lad = {str(r.get("id")): r for r in store().rows("Ladder")}; fs = p["film"]["script"]; have = {}; say = {f["id"]: f["words"] for f in p["figures"]}
    for n, (how, sid) in SPL.standing(p).items():
        if how != "made" or all(f["id"] in have for f in p["figures"]): continue
        got, st = PICS.kept(str((lad.get(sid) or {}).get("footage") or ""), os.path.join(wd, f"kept{n}")); had = {f["id"]: f["words"] for f in st.get("figures") or []}
        have.update({i: f for i, f in got.items() if i not in have and had.get(i) == say.get(i)})
    return PICS.sheets(fs, ep, wd, by, have=have)


# ------------------------------------------------------------------ the voices
def speak(p, ep, wd, have=()):
    """The whole film spoken by the story road's voices, VOICE_S at a time and joined: {"seconds", "clock", "units"} and voice.wav. Each piece is kept before the next is paid (have = what earlier jobs kept: a piece of the same
    words is taken from there). Its length is asked here, before any picture is paid."""
    import numpy as np, soundfile as sf
    from whatifs import storyvoice as SV
    fs = p["film"]["script"]; runs, t = [[]], 0.0
    for b in fs["beats"]:
        s = max(ST.beat_s(b), ST.mute_s(b) + ST.beat_words(b) / ST.WPS)
        if runs[-1] and t + s > VOICE_S: runs.append([]); t = 0.0
        runs[-1].append(b); t += s
    clock, units, waves, at, n, rate = [], [], [], 0.0, 0, 0
    for i, run in enumerate(runs):
        name, said = f"voice{i}", hashlib.sha256(json.dumps(run, sort_keys=True).encode()).hexdigest()[:16]; v = have[name] if name in have and said in (have[name].get("said"), have[name].get("now")) else None
        if not v:
            got = SV.speak(dict(fs, beats=run), ep, os.path.join(wd, name)); v = {"said": said, "now": hashlib.sha256(json.dumps(run, sort_keys=True).encode()).hexdigest()[:16], "letters": _letters(dict(fs, beats=run)), "wav": os.path.relpath(got["wav"], wd).replace(os.sep, "/"), "seconds": got["seconds"], "clock": got["clock"], "units": got["timeline"]["units"]}; _store(p, name, wd, [v["wav"]], v)
        x, rate = sf.read(os.path.join(wd, v["wav"]), dtype="float32"); x = x if x.ndim == 1 else x.mean(1); size = int(round(v["seconds"] * rate)); waves.append(np.pad(x[:size], (0, max(0, size - len(x)))))
        clock += [{"beat": c["beat"] + n, "start": SS.frame(at + c["start"]), "end": SS.frame(at + c["end"])} for c in v["clock"]]
        for u in v["units"]: units.append(dict(u, i=len(units), beat=u["beat"] + n, start=round(u["start"] + at, 3), end=round(u["end"] + at, 3), words=[dict(w, s=round(w["s"] + at, 3), e=round(w["e"] + at, 3)) for w in u["words"]]))
        n += len(run); at = SS.frame(at + v["seconds"])
    sf.write(os.path.join(wd, "voice.wav"), np.concatenate(waves), rate); lo, hi = S("SET_FILM_MIN_S", float), S("SET_FILM_MAX_S", float)
    if not lo <= at <= hi: raise Held(f"its voices make it {at:.0f} s long, and it must run {lo:.0f} to {hi:.0f}: held before any picture")
    return {"seconds": at, "clock": clock, "units": units}


# ------------------------------------------------------------------ the pictures, the clips, the film
def moved(img, out, secs, view, k):
    """A picture that is not filmed: the camera goes from one view of it to the other, slowly, or breathes on one; nobody in it is moved."""
    import cv2, numpy as np
    im = cv2.imread(img); h, w = im.shape[:2]; n = max(2, round(secs * FPS)); (za, xa), (zb, xb) = (ZOOM[v] for v in view); fit = max(W / w, H / h)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", TC.CODED, *CODE, out], stdin=subprocess.PIPE)
    for i in range(n):
        u = i / (n - 1); e = u * u * (3 - 2 * u); z = za + (zb - za) * e + 0.05 * (e if k % 2 else 1 - e); b = fit * z; half = W / 2 / b; x = min(w - half, max(half, w * (xa + (xb - xa) * e)))
        y = min(h - H / 2 / b, max(H / 2 / b, h * (0.5 - 0.06 * (z - 1))))
        p.stdin.write(cv2.warpAffine(im, np.float32([[b, 0, W / 2 - b * x], [0, b, H / 2 - b * y]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("the picture could not be moved")
    return out

def beside(p, wd, ks):
    """Two moments of the set's Shorts side by side as one wide clip, no picture paid: each upright clip fills half the frame, its middle and upper part (720 wide, shown 954 wide). Returns the shots whose moments could
    not be had: they are drawn wide from their own words."""
    lad = {str(r.get("id")): str(r.get("footage") or "") for r in store().rows("Ladder")}; xs = ST.shots(p["film"]["script"]); here, need, got, gone = SPL.standing(p), {}, {}, []; pair = lambda k: (xs[k - 1]["from"], xs[k - 1]["beside"])
    for k in ks:
        for ref in pair(k): n, b = map(int, ref.split(".")); need.setdefault(n, set()).add(b)
    for n, bs in need.items():
        if here[n][0] == "made": got.update({f"{n}.{b}": f for b, f in PICS.moments(lad.get(here[n][1], ""), os.path.join(wd, f"moments{n}"), sorted(bs)).items()})
    half = "scale=954:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=954:1080:(iw-954)/2:(ih-1080)*0.3,setsar=1,fps=30"
    for k in ks:
        a, b = (got.get(ref) for ref in pair(k)); out = os.path.join(wd, f"c{k:03d}.mp4")
        if not (a and b): gone.append(k); continue
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-i", b, "-filter_complex", f"[0:v]{half},pad=966:1080:0:0:color=0xF3E3C8[l];[1:v]{half}[r];[l][r]hstack=shortest=1,{TC.CODED}[v]", "-map", "[v]", *CODE, out], check=True, timeout=300)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-frames:v", "1", os.path.join(wd, f"p{k:03d}.png")], check=True, timeout=60)
    return gone

CODE = ("-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-video_track_timescale", "15360", *TC.TAGS, "-an")      # every piece alike, so they are joined without another loss

def _norm(src, out, n, slow=1.0, back=False, swell=""):
    """A piece of the film to its very frame, in one shape with all the others (CODE), so that they are joined without another loss."""
    vf = ",".join(t for t in ("reverse" if back else "", f"setpts={slow:.4f}*(PTS-STARTPTS)", f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=6,trim=end_frame={n}", swell, TC.CODED) if t); vf = TC.lead(src) + "," + vf
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", vf, *CODE, out], check=True, timeout=600); return out

def _pic(wd, k):
    """Picture k as the film is cut from it: enlarged when it is."""
    big = os.path.join(wd, f"p{k:03d}_big.png"); return big if os.path.exists(big) else os.path.join(wd, f"p{k:03d}.png")

def _bases(p): fs = p["film"]["script"]; return sorted({ST.base(fs, k) for k in range(1, len(ST.shots(fs)) + 1)})

def enlarged(p, wd, ep):
    """Every picture of the film as fine as its near shots need it (storylarge). One that could not be enlarged is cut as it was drawn."""
    from whatifs import storylarge as LARGE
    if not LARGE.on(): return
    for k in _bases(p):
        f, big = os.path.join(wd, f"p{k:03d}.png"), os.path.join(wd, f"p{k:03d}_big.png")
        if os.path.exists(big) or not os.path.exists(f): continue
        try: LARGE.larger(f, big)
        except Exception as e: _fell(ep, "pictures not enlarged", k); log(f"set film {ep}: picture {k} is cut as it was drawn, not enlarged ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep)

def _sum(f):
    with open(f, "rb") as h: return hashlib.sha256(h.read()).hexdigest()[:16]

def places(p, wd, ep):
    """Where in each picture that lies is what its shots go near to: one look a picture, kept (places.json). What was not found is seen from the middle."""
    fs = p["film"]["script"]; xs = ST.shots(fs); at = os.path.join(wd, "places.json"); d, want, new = {}, {}, False
    if os.path.exists(at):
        with open(at, encoding="utf-8") as f: d = json.load(f)
    for k, x in enumerate(xs, 1):
        if x.get("near") and x.get("take") == "picture": want.setdefault(ST.base(fs, k), []).append(x["near"])
    for k, names in want.items():
        f = os.path.join(wd, f"p{k:03d}.png"); names = list(dict.fromkeys(names)); have = d.get(str(k)) or {}
        if not os.path.exists(f) or (have.get("sum") == _sum(f) and set(names) <= set(have["asked"])): continue
        try: d[str(k)] = {"sum": _sum(f), "asked": names, "at": TAKE.views(f, names, ep)}; new = True
        except Exception as e: log(f"set film {ep}: where to go near in picture {k} was not found ({type(e).__name__}: {scrub(e)[:100]}): its middle is shown", "WARN", ep)
    if new or not os.path.exists(at):
        with open(at, "w", encoding="utf-8", newline="\n") as f: json.dump(d, f)
    if new: _store(p, "places", wd, ["places.json"])
    for k, x in enumerate(xs, 1):
        if x.get("near") and x.get("take") == "picture" and x["near"] not in ((d.get(str(ST.base(fs, k))) or {}).get("at") or {}): _fell(ep, "shots that go near to the middle, their thing was not found", k)

def _seen(wd, k, x):
    """The shot with the place it goes near to, when the film's pictures were looked at for it (places)."""
    at = os.path.join(wd, "places.json")
    if not x.get("near") or x.get("take") != "picture" or not os.path.exists(at): return x
    with open(at, encoding="utf-8") as f: return dict(x, seen=((json.load(f).get(str(k)) or {}).get("at") or {}).get(x["near"]) or dict(TAKE.NEAR_NONE))

def _cut(p, k, clock, pulses, wd, ends=None, ep=""):
    """Shot k as a piece of the film, to its very frame, as a Short's shot is made (storypics.make), wide: its clip (forwards, backwards, or cut by its deed: storycut), a shot that stands on an earlier picture or clip
    ("take": again, on, held, picture; "near", "flip", "light": storytake), one laid together by code ("layers": storylayer), one effect (storyfx), or its moved picture; where we are inside a body the picture swells with the heart."""
    from whatifs import storycut as CUT, storyfx as FX, storylayer as LAY, storytake as TK
    fs = p["film"]["script"]; x = ST.shots(fs)[k - 1]; a, z = clock[k - 1]["start"], clock[k - 1]["end"]; n = max(1, round(z * FPS) - round(a * FPS)); secs = n / FPS; ends = {} if ends is None else ends
    out, src, at = os.path.join(wd, f"s{k:03d}.mp4"), os.path.join(wd, f"c{x['same'] if x['back'] else k:03d}.mp4"), lambda m: os.path.join(wd, f"s{m:03d}.mp4")
    swell = STR.swell([t - a for t in pulses if a - 0.2 <= t < z], W, H); tmp = os.path.join(wd, "m.mp4"); slow, back = 1.0, False
    with LAY.size(W, H):
        if x.get("take") and not x["back"]:
            m = ST.owner(fs, x["same"]) if x["take"] != "picture" else 0; clip = at(m) if m else None
            src = TK.taken(_seen(wd, ST.base(fs, k), x), clip, _pic(wd, ST.base(fs, k)), tmp, secs, end=ends.get(x["same"], 0.0), k=k, ep=ep)
            ends[k] = ends.get(x["same"], 0.0) if x["take"] == "held" else (TK.begins(x["take"], secs, TK.length(clip), ends.get(x["same"], 0.0)) if m else 0.0) + secs
        elif ST.laid(fs, k): lay = ST.laid(fs, k); src = LAY.film(lay, LAY.file(lay["ground"]) if lay.get("ground") else _pic(wd, ST.base(fs, k)), secs + 0.1, x["seconds"] * (secs + 0.1) / secs, tmp)
        elif not (x["clip"] or x["back"] or x["beside"]): src = moved(_pic(wd, ST.base(fs, k)), tmp, secs, x["view"], k)
        elif x["clip"] and (cut := CUT.of(fs, k, src)): src = CUT.film(cut, src, secs + 0.1, x["seconds"] * (secs + 0.1) / secs, tmp)      # a cut file of the desk's for this very clip (data/story/cuts/<the set>.json)
        else: slow = max(1.0, secs / max(0.1, STR._long(src))); back = bool(x["back"] or x.get("reverse"))
        ends.setdefault(k, secs)
        if x["clip"] and {"near", "flip", "light"} & set(x): _norm(src, out, n, slow, back); src, slow, back = TK.taken(dict(x, take="again"), out, None, tmp, secs, k=k, ep=ep), 1.0, False      # its own clip, nearer, mirrored or in another light
        if x.get("effect"):
            _norm(src, out, n, slow, back); src, slow, back = out[:-4] + "_raw.mp4", 1.0, False; os.replace(out, src)
            try: src = FX.slowed(src, secs, tmp) if x["effect"] == "slow" else FX.over(src, x["effect"], tmp, secs)
            except Exception as e: _fell(ep, "shots without their effect", k); log(f"set film: shot {k} goes without its {x['effect']} ({type(e).__name__}: {scrub(e)[:100]})", "WARN")
    return _norm(src, out, n, slow, back, swell)

def film(p, v, ep, wd, under=0.0):
    """The finished file from its pictures, clips and voices, by the Shorts' own functions: one sound under the whole film (storysound.track, its music and its tails; a drowned line made softer; its stems), every shot cut to its frame,
    one table of colours for all of them (storygrade), joined; its words as a file of their own; its thumbnail from its own picture and the planner's words (field "thumb"). under = so many dB further below the voices."""
    from whatifs import art as ART, growth as GR, render as RN, shortab as AB, storygrade as GRADE
    fs, clock, total, at = p["film"]["script"], v["clock"], v["seconds"], lambda n: os.path.join(wd, n)
    t = SS.track(fs, clock, total, ep, at("bed.wav"), music=lambda mood, n: SS.piece(mood, n, ep, p["id"]), voice=at("voice.wav")); snd = AB.mix(t["path"], at("voice.wav"), at("mix.wav"), under_db=SS.UNDER_DB + under, spans=v["units"]); g, soft, twin = None, [], ""
    try: g, soft, twin = SS.softer(snd, v["units"])
    except Exception as e: log(f"set film {ep}: whether a line is drowned was not measured ({scrub(e)[:120]})", "WARN", ep)
    SS.loud(snd, twin); AB.master(snd, v["units"], [twin] if twin else None)
    try: twin and SS.laid(snd, g, twin)
    except Exception as e: soft = []; log(f"set film {ep}: its softer mix was not laid in ({scrub(e)[:120]})", "WARN", ep)
    SS.tracks(t, snd, wd, g if soft else None)
    xs = ST.shots(fs); GRADE.film([at(f"c{k:03d}.mp4") for k in SPL.clips(fs) if os.path.exists(at(f"c{k:03d}.mp4"))], [at(f"p{k:03d}.png") for k in sorted({ST.base(fs, k) for k in range(1, len(xs) + 1)}) if os.path.exists(at(f"p{k:03d}.png"))], wd)
    enlarged(p, wd, ep); ends, pieces = {}, []
    for k in range(1, len(clock) + 1): pieces.append(_cut(p, k, clock, t["score"]["pulses"], wd, ends, ep))
    with open(at("list.txt"), "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") for x in pieces))
    out = at(f"{ep}.mp4"); from whatifs import filefix as FIX; FIX.join(pieces, at("pics.mp4"), at("list.txt")); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", at("pics.mp4"), "-i", snd, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", out], check=True, timeout=900)
    AB.level(out, ("-movflags", "+faststart"))      # RULES 7
    FIX.finish(out)      # K86
    RN.srt({"units": v["units"]}, at("words.srt")); k, words = thumb(p)
    try: cover = ART.compose_thumbnail(_pic(wd, ST.base(fs, k)), wd, words)[0]
    except Exception as x: cover = ""; _fell(ep, "no thumbnail was drawn"); log(f"the thumbnail of {ep} was not drawn ({scrub(x)[:100]})", "WARN", ep)
    return {"path": out, "cover": cover, "srt": at("words.srt"), "stems": AB.stem_paths(snd), "score": t["score"], "softer": soft, "left_out": t["left_out"]}

def thumb(p):
    """(the shot whose picture is the thumbnail, its words): the planner's field "thumb" when it has one, else the film's own cover shot and the title's words."""
    from whatifs import growth as GR
    fs = p["film"]["script"]; t = p["film"].get("thumb") or {}; n = len(ST.shots(fs))
    if isinstance(t.get("shot"), int) and 1 <= t["shot"] <= n and str(t.get("words") or "").strip(): return t["shot"], " ".join(str(t["words"]).split()[:3])
    return STR.cover_of(fs)[0], GR.thumb_words(p["film"]["title"])

def heard(p, made, v, ep, wd):
    """THE VOICES ARE IN THE FINISHED FILM: the Shorts' own check (storyrun.heard). A film whose lines are drowned or missing is mixed once more, softer under them; when it still is, it is held. Returns its finding."""
    bad, found = STR.heard(made, v["units"])
    if not bad: return found
    log(f"set film {ep}: {bad}: its sound is mixed once more, softer under the voices", "WARN", ep); again = film(p, v, ep, wd, under=4.0 if "not heard" in bad else 3.0); made.update(again); bad, found = STR.heard(made, v["units"])
    if bad: raise Held(f"its sound: {bad}")
    return found

def make(p, ep, wd):
    """The film as far as this job carries it: its voices, its people, its pictures BATCH by BATCH, its clips, the file. Each step is kept before the next is paid. Raises Waits (the next job goes on) or Held (there will be none)."""
    from PIL import Image
    os.makedirs(wd, exist_ok=True); fs = p["film"]["script"]; xs = ST.shots(fs); have = _back(p, wd); pics, clips = SPL.drawn(fs), SPL.clips(fs); at = lambda n: os.path.join(wd, n); sec = SPL.planned(fs)[-1]["end"]; tally = {"looked": 0, "again": 0}
    if "voice" not in have:
        _pays(p, ep, len(pics), len(clips), sec, spoken=False, have=have)
        from whatifs.voice import NewVoiceOnce
        try: v = speak(p, ep, wd, have)
        except NewVoiceOnce as x: _no_voice(p, ep, scrub(x).split("could not speak: ")[-1][:160])
        with open(at("voice.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(v, f)
        _store(p, "voice", wd, ["voice.wav", "voice.json"])
    with open(at("voice.json"), encoding="utf-8") as f: v = json.load(f)
    pairs = [k for k, x in enumerate(xs, 1) if x["beside"]]
    if pairs and "beside" not in have: have["beside"] = {"drawn": beside(p, wd, pairs)}; _store(p, "beside", wd, [f"{a}{k:03d}.{b}" for k in pairs if k not in have["beside"]["drawn"] for a, b in (("c", "mp4"), ("p", "png"))], have["beside"])
    for k in have.get("beside", {}).get("drawn") or []: xs[k - 1]["beside"] = ""
    pics = SPL.drawn(fs); sec = v["seconds"]; lost = {int(k) for note in have.values() for k in note.get("lost") or []}; todo = [k for k in pics if k not in lost and not os.path.exists(at(f"p{k:03d}.png"))]; film_ = [k for k in clips if not os.path.exists(at(f"c{k:03d}.mp4"))]
    whole, first, anew, cell = len(todo), p["film"].get("look") or [], [k for k in p["film"].get("anew") or [] if k in pics and k not in todo and "clips" not in have], str(S("LONG_ALONE")); only = bool(first)
    if anew and not any(note.get("anew") == cell for note in have.values()): todo += anew; whole += len(anew)      # drawn once more, once for these words of the cell
    if only:
        none = [k for k in first if k not in pics]; first = [k for k in first if k in pics]
        for k in first:      # what it is drawn from comes with it (the list grows while it is read)
            if (m := ST.like(fs, k)) and m in pics and m not in first: first.append(m)
        if none: log(f"set film {ep}: shot {', shot '.join(map(str, none))} has no picture of its own: it is not among the first pictures", "WARN", ep)
        todo = [k for k in todo if k in first or k in anew]
        if not todo: raise Waits(LOOKS)
    by = PICS.makers(ep, at("made"), (Wide, WideStandIn)) if todo or film_ else []; os.makedirs(at("made"), exist_ok=True)
    try:
        refs, page = {}, {}
        if by:
            if "people" in have: sh = {n[6:-4]: at(n) for n in os.listdir(wd) if re.fullmatch(r"sheet_[A-Z0-9_]+\.png", n)}
            else:
                _clock(PICTURES_MIN); _pays(p, ep, whole, len(film_), sec, have=have); sh = {}
                try: drawn = people(p, ep, wd, by)
                except PICS.Held as x:
                    if not p.get("alone"): raise
                    _no_people(p, ep, wd, scrub(x))
                for i, f in drawn.items():
                    with Image.open(f) as im: im.convert("RGB").save(at(f"sheet_{i}.png")); sh[i] = at(f"sheet_{i}.png")
                _store(p, "people", wd, [f"sheet_{i}.png" for i in sh]); have["people"] = {}
            for k, x in enumerate(xs, 1):
                key = "-".join(x["figures"])
                if key and key not in page: page[key] = PICS.joined(x["figures"], sh, at(f"cast_{key}.jpg"))
                if key: refs[k] = page[key]
            counted(p, ep, by, todo, film_, sec)      # its people are there: from here every picture and clip is counted against the film's own price
        see = lambda k, f: PICS.look(f, fs, k, refs.get(k), ep, width=1360)
        while todo:
            some = todo[:_batch()]; _clock(PICTURES_MIN); _pays(p, ep, whole, len(film_), sec, have=have); whole -= len(some); tries = max(1, min(3, S("STORY_TRIES", int)))
            got, left = {}, list(some)
            while left:      # one that is "like" an earlier picture comes after it and is drawn from it too, as a Short's is (storypics._drawn)
                now_ = [k for k in left if ST.like(fs, k) not in left]; left = [k for k in left if k not in now_]; page_ = {**refs, **{k: PICS._many(refs.get(k)) + [at(f"p{m:03d}.png")] for k in now_ if (m := ST.like(fs, k)) and os.path.exists(at(f"p{m:03d}.png"))}}
                try: new = PICS._rounds("picture", now_, by, lambda m, want: m.pictures(fs, [(k, w, tries) for k, w in want], page_), lambda m, k: words(fs, k, short=m.name != "machine"), see, ep, tally, must=False); got.update(new)
                except Exception:
                    if had := {k: x[0] for k, x in {**got, **PICS._count(ep)["picture"]}.items() if k in some}: _rescued(p, ep, wd, "picture", had)
                    raise
                for k in new:
                    with Image.open(new[k][0]) as im: im.convert("RGB").save(at(f"p{k:03d}.png"))
            dry = _dry(ep, "picture", some, got); gone = [k for k in some if k not in got and k not in dry]; bad = gone if only else []; gone = [] if only else gone; stop = _lost(xs, lost | set(gone)) if gone else ""
            if stop and not p.get("alone"): raise Held(stop)
            if stop: stop += PICS._off(ep, "png", gone); gone = []      # asked for again by the next start: what came with them is kept
            lost |= set(gone); _store(p, f"pictures{some[0]:03d}" + (f"-{now_utc():%d%H%M%S%f}" if only or anew or stop else ""), wd, [f"p{k:03d}.png" for k in got], {"lost": gone, **({"anew": cell} if anew and not dry else {})}); todo = todo[len(some):]
            if stop: _stays(p, ep, "pictures", stop)
            if dry: _no_money(p, ep, len(dry) * by[-1]._price(by[-1].PICTURE), f"what this film may cost leaves nothing for the picture of shot {', '.join(map(str, dry))}")
        if only: raise Waits(LOOKS + (f"; no faultless one was made for shot {', shot '.join(map(str, bad))}: the next start asks again" if bad else ""))
        for k in sorted(lost): _other_side(fs, k, lost); _fell(ep, "shots that show another shot's picture", k)
        if film_:
            _clock(CLIPS_MIN); _pays(p, ep, 0, len(film_), sec, have=have); c = v["clock"]
            shoot = lambda m, want: m.clips([(k, w, min(PICS.CLIP_MOST_S, c[k - 1]["end"] - c[k - 1]["start"] + 0.2)) for k, w in want], {k: at(f"p{ST.base(fs, k):03d}.png") for k, _w in want})
            try: got = PICS._rounds("clip", film_, by, shoot, lambda m, k: PICS.clip_words(fs, k), see, ep, tally, must=False)
            except Exception:
                if had := {k: x[0] for k, x in PICS._count(ep)["clip"].items() if k in film_}: _rescued(p, ep, wd, "clip", had)
                raise
            for k in got: os.replace(got[k][0], at(f"c{k:03d}.mp4"))
            _store(p, "clips", wd, [f"c{k:03d}.mp4" for k in clips if os.path.exists(at(f"c{k:03d}.mp4"))]); bad = [k for k in film_ if k not in got]
            if dry := _dry(ep, "clip", film_, got): _no_money(p, ep, len(dry) * by[-1]._price(by[-1].CLIPS[0]), f"what this film may cost leaves nothing for the clip of shot {', '.join(map(str, dry))}")
            if bad and p.get("alone"): _stays(p, ep, "clips", f"a fault stays in the clip of shot {', '.join(map(str, bad))}" + PICS._off(ep, "mp4", bad))
            if bad: raise Held(f"a fault stays in the clip of shot {', '.join(map(str, bad))}")
    except PICS.Held as x: raise Held(str(x))
    finally:
        for m in by: m.close()
    _clock(FILM_MIN); _pays(p, ep, 0, 0, sec, have=have); places(p, wd, ep); log(f"set film {ep}: {len(pics)} pictures and {len(clips)} clips are there; {tally['looked']} looks and {tally['again']} made again in this job", "INFO", ep)
    made = film(p, v, ep, wd); made["heard"] = heard(p, made, v, ep, wd); return made, v

def counted(p, ep, by, todo, clips, sec):
    """THE FILM'S OWN MONEY (Job 61): the bought makers count every picture and clip of this film against what its price says the rest may cost (storypics._counted), so the film's stop (StandIn._may) holds and an answer
    that was lost is never bought twice (its "gone"). What earlier jobs made is there already and costs nothing more. When a share was counted as free and is bought after all, the film's own most still holds: less what is
    spent, less the looks and the judge that are to come."""
    from whatifs.core import flush_costs
    xs = ST.shots(p["film"]["script"]); m = by[-1]; again = lambda n: math.ceil(n * (1 + STR.AGAIN))      # at the price its seller books (sellers.usd), never below the price line's: a line that counts low would let it buy more
    PICS._counted(by, p["film"]["script"], ep, {k: [""] for k in SPL.drawn(p["film"]["script"]) if k not in todo}, {k: [""] for k in range(1, len(xs) + 1) if k not in clips})      # every other shot is no clip still to come: the Short's rule (storyshort.filmed) found 90 in a film that has 4, and no second try was ever bought (26 Dec 2026)
    flush_costs(); L = price(len(todo), len(clips), sec, _shown(p, sec), writing=False, spoken=True, ep=ep, **extra(p, ("people",)))["lines"]; left = _most(p) - _spent(ep) - sum(v for k, v in L.items() if k not in ("pictures", "clips"))
    c = PICS._count(ep); c.update(most=round(max(0.0, min(left, again(len(todo)) * m._price(m.PICTURE) + again(len(clips)) * m._price(m.CLIPS[0]))), 2), spent=0.0, asked=True)      # its own stop, from its own price lines: never the Short's (storypics.rest_inr counts a Short's shots)

def _dry(ep, what, want, got):
    """The shots whose first picture (clip) was not ordered because the film's money ended: no fault of theirs, the film waits."""
    return [k for k in want if k not in got and (what, k) in PICS._count(ep).get("dry", ())]

def _lost(xs, lost):
    """What stops the film when these shots have no faultless picture; "" = the shot before each is shown instead."""
    must = [k for k in lost if k == 1 or xs[k - 1]["hero"] or any((x["clip"] or x["back"]) and (i == k or x.get("same") == k) for i, x in enumerate(xs, 1))]
    return f"no faultless picture was made for shot {', '.join(map(str, sorted(must or lost)))}" if must or len(lost) > LOST_MOST else ""

def _other_side(fs, k, lost):
    """Shot k has no picture: it shows the one before it, from another side."""
    xs = ST.shots(fs); n = next(i for i in range(k - 1, 0, -1) if ST.base(fs, i) not in lost and not xs[i - 1]["beside"]); xs[k - 1].update(same=n, view=["left", "right"] if xs[n - 1]["view"][1] != "right" else ["right", "left"])


# ------------------------------------------------------------------ one job
def describe(p, rec):
    """The words under the film: its question, its chapters, its Shorts."""
    yt = [str(r.get("yt_id")) for r in SJ.finished(p["id"]) if str(r.get("yt_id") or "").strip()]
    return "\n".join([p["question"]["ask"], "", *[f"{int(t // 60)}:{int(t % 60):02d} {name}" for t, name in rec["chapters"]], *(["", "The Shorts about the same people:", *[f"https://www.youtube.com/shorts/{v}" for v in yt]] if yt else [])])

def _film(p, now):
    """The long film of a set: made as far as this job carries it, then kept, on record, judged, and handed to the door."""
    from whatifs import publicdoor as DOOR, shorts2 as SH
    ok, why = _alone_may() if p.get("alone") else DOOR.may_start(KIND, now)
    if not ok: return {"ok": False, "skipped": "door", "why": why}
    f = p["film"]; f["jobs"] = int(f.get("jobs") or 0) + 1; f["ep"] = ep = f.get("ep") or f"SF{now:%Y%m%d%H%M}"; script = f["script"]; SPL.keep({k: v for k, v in p.items() if k != "over"}, now); quiet(script)
    from whatifs import governor as G
    try:
        if f["jobs"] > JOBS_MOST: raise Held(f"{JOBS_MOST} jobs did not finish it")
        fs = script; sec = SPL.planned(fs)[-1]["end"]
        if not G.film_holds(ep, price(len(SPL.drawn(fs)), len(SPL.clips(fs)), sec, _shown(p, sec), writing=False, ep=ep, **extra(p))["inr"]): raise Waits("money: another job holds the last of this month's money")
        _FELL.pop(ep, None); made, v = make(p, ep, os.path.join(WORK, ep))
    except Waits as x:
        log(f"set film {ep}: {scrub(x)[:200]}", "INFO", ep); q = SPL.alone() if p.get("alone") else SPL.current()
        if not str(x).endswith("goes on from here"): q["film"].update(jobs=f["jobs"] - 1, **({"after": iso(now + dt.timedelta(hours=REST_H))} if str(x).startswith(("money", "voice", "people", "pictures", "clips")) else {})); SPL.keep({k: v for k, v in q.items() if k != "over"}, now)      # a wait for money, for the voice, for a piece nobody could make or for his Resume is no job lost
        return {"ok": False, "waits": str(x), "id": ep}
    except (Held, ST.Held) as x: return _none(p, scrub(x)[:200], now)
    except Exception as x:
        if our_fault(x):      # a visit our own code broke is no job of the film: after the third it rests a day at a time
            q = SPL.alone() if p.get("alone") else SPL.current(); n = int(f.get("ours") or 0) + 1
            if q: q["film"].update(jobs=f["jobs"] - 1, ours=n, **({"after": iso(now + dt.timedelta(hours=REST_H))} if n >= 3 else {})); SPL.keep({k: v for k, v in q.items() if k != "over"}, now)
        raise
    finally: G.film_over()
    shorts = {n for n, (how, _i) in SPL.standing(p).items() if how == "made"}; rec = SPL.record(p, v["clock"], shorts)
    row = {"ts": iso(now), "id": ep, "kind": KIND, "title": f["title"], "format": ALONE if p.get("alone") else "set", "status": DOOR.NO_VERDICT, "checks": " | ".join(x for x in (SJ.not_proven(), _fallen(ep)) if x), "premise": p["question"]["ask"], "script": "\n".join(u["text"] for u in v["units"]), "sec": round(v["seconds"], 1), "line_map": SPL._js(rec), "yt_id": "", **SH._keep_master(ep, made["path"], made["cover"], now)}
    store().append("Specials", [row]); SPL.end(p, ep, now)      # its paper is closed first: a film whose words could not be kept still finds it (send_private)
    try: _store(p, "words", os.path.dirname(made["srt"]), ["words.srt"])
    except Exception as x: log(f"set film {ep}: its words were not kept, it goes up without them: {scrub(x)[:160]}", "WARN", ep)
    log(f"set film {ep}: {v['seconds']:.0f} s, made", "INFO", ep)
    return dict(row, ok=True, path=made["path"])

def _none(p, why, now):
    """There will be no long film for this set: told once; its Shorts stand by themselves."""
    from whatifs import notify as NT
    SPL.end(p, f"none: {why}", now); log(f"set {p['id']}: no long film: {why}", "WARN")
    try: NT.send("slot_skipped", f"The long film '{p['title']}' was given up: {why}. Nothing more is spent on it." if p.get("alone") else f"The set '{p['title']}' gets no long film: {why}. Its Shorts stand as they are, and nothing more is spent on it.", dedupe_key=f"set_none|{p['id']}")
    except Exception as x: log(f"the line about the set's film was not sent: {scrub(x)[:120]}", "WARN")
    return {"ok": False, "why": why}

MENDS = ("drowned", "missing from the finished file", "voice", "sound", "loud", "heard")      # what a no of its judge names that a second mix mends: nothing else of a finished long film is made again

def again(sid, why):
    """THE ONE MEND of a long film its judge said no to (publicdoor.sweep, as a Short's storyrun.again): when the no is about its sound, it is mixed once more from what is kept, softer under the voices, and its new file is
    handed back to be judged again; "" = nothing to mend, or it was mended once already: the no stands and he gets one plain card."""
    row = next((r for r in store().rows("Specials") if str(r.get("id")) == str(sid) and r.get("kind") == KIND), None); p = next((x for x in SPL.sets() if x.get("over") == sid), None)
    if row and str(row.get("format") or "") == "joined": from whatifs import joinfilm as JF; return JF.again(row, why)      # Job 61: a joined film is mended by its own road
    if not row or not p or "mended" in str(row.get("checks") or "") or not any(m in str(why).lower() for m in MENDS): return ""
    wd = os.path.join(WORK, str(sid)); os.makedirs(wd, exist_ok=True); _back(p, wd)
    with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f: v = json.load(f)
    made = film(p, v, str(sid), wd, under=3.0); heard(p, made, v, str(sid), wd)
    from whatifs import shorts2 as SH
    store().update("Specials", "id", sid, dict(SH._keep_master(str(sid), made["path"], made["cover"], now_utc()), checks=(str(row.get("checks") or "") + " | mended: its sound mixed again, softer under the voices").strip(" |")))
    log(f"set film {sid}: its judge said no ({scrub(why)[:120]}); its sound is mixed again once and it is judged again", "WARN", sid); return made["path"]

def bar(now=None):
    """THE DASHBOARD'S BAR of the long film in the making: {"title", "steps": [{"name", "state"}]} (states as the long videos' bar: done, now, held, ""), or None when no set's film is on its way. Reading only."""
    from whatifs import publicdoor as DOOR
    try: p = SPL.current() or next((x for x in reversed(SPL.sets()) if str(x.get("over") or "").startswith("SF")), None)
    except Exception: return None
    if not p or not SPL.on(): return None
    names = ("planned", "Shorts", "script", "voices", "pictures", "clips", "film", "judged", "public")
    row = next((r for r in store().rows("Specials") if str(r.get("id")) == str(p.get("over") or "") and r.get("kind") == KIND), None); have = set(_rows(p)); how = [x[0] for x in SPL.standing(p).values()]
    at = 1 if "open" in how or "making" in how else 2 if not p["film"]["script"] else 3 if "voice" not in have else 4 if not any(h.startswith("pictures") for h in have) else 5 if "clips" not in have else 6
    held = False
    if row:
        v = DOOR.verdict(str(row["id"]))[0]; at = 8 if str(row.get("yt_id") or "").strip() else 7; held = v == "fail" or str(row.get("status") or "").startswith("FILE_HELD")
        at = 9 if at == 8 else at
    return {"title": p["film"]["title"], "kind": "long", "steps": [{"name": n, "state": "done" if i < at else ("held" if held else "now") if i == at else ""} for i, n in enumerate(names)]}

def unsent(now=None):
    """The made long films that their judge passed and that are not on YouTube yet. One whose upload broke waits its day, so that a job still in its upload is left alone and the other films go on."""
    from whatifs import comicfilm as CF, publicdoor as DOOR
    now = now or now_utc()
    def broke(r): t = parse_iso(CF._tried(r["id"]).get("after")); return r.get("status") == SENDING and (not t or now >= t)
    return [r for r in store().rows("Specials") if r.get("kind") == KIND and r.get("format") not in (ALONE, "comic", "hour") and not str(r.get("yt_id") or "").strip() and str(r.get("file") or "").startswith("drive:") and (broke(r) or r.get("status") == DOOR.NO_VERDICT and DOOR.verdict(r["id"])[0] == "pass")]

def _send_unknown(row, now):
    """An upload whose answer never came: a day later the pipeline looks for the film on our own list of uploads (its title and length as they were sent) and takes it; he is asked only when nothing sure is found. Never sent again by itself."""
    from whatifs import comicfilm as CF, notify as NT, publicdoor as DOOR
    fid = row["id"]; t = CF._tried(fid); after = parse_iso(t.get("after")); vid = ""
    if not after:
        CF._try(fid, dict(t, first=t.get("first") or iso(now), after=iso(now + dt.timedelta(hours=CF.RESEND_H))), now); return {"status": SENDING}
    if now < after: return {"status": SENDING}
    try: vid = CF._on_youtube(row, now)
    except GoogleSignInDead: raise
    except Exception as x:
        log(f"set film {fid}: our list of uploads could not be read: {scrub(x)[:160]}", "WARN", fid)
        if now < (parse_iso(t.get("first")) or now) + dt.timedelta(days=CF.FOUND_DAYS): CF._try(fid, dict(t, after=iso(now + dt.timedelta(hours=6))), now); return {"status": SENDING}
    if vid:
        log(f"set film {fid}: it is on YouTube already ({vid}): it is not sent again", "INFO", fid)
        try: DOOR.record_sent(fid, t["sha"], vid) if t.get("sha") else DOOR.record_adopted(fid, vid)
        except Exception as x: log(f"set film {fid}: the door's sent row was not written: {scrub(x)[:120]}", "WARN", fid)
        return _up(row, {"yt_id": vid, "status": "POSTED"})
    why = "HELD (upload unconfirmed)"
    NT.send("slot_skipped", f"The upload of '{row['title']}' may have reached YouTube, and the pipeline did not find it there. Check YouTube Studio before sending the Drive copy. The pipeline has stopped its upload.", episode=row["id"], dedupe_key=f"set_up|{row['id']}")
    store().update("Specials", "id", row["id"], {"status": why})
    return {"status": why}

def upload_words(row):
    """(description, tags) of a set's or a joined film exactly as its upload gets them: send() and the card for an upload by hand (release.by_phone) both ask here."""
    p = next((x for x in SPL.sets() if x["over"] == row["id"]), None)
    desc, tags = (describe(p, SJ.record(row)), p["film"]["topic_words"]) if p else (row["premise"], [])      # a joined film keeps its whole description in this cell
    from whatifs import badsecond as BAD, ladder as LAD
    desc = LAD.with_wish_ask(row["id"], desc)      # K46c: under every long film
    if BAD.on() and not SPL.OLD_NAME.findall(str(row.get("title") or "")): desc, tags = SPL.OLD_NAME.sub("", desc), [t for t in tags if not SPL.OLD_NAME.findall(t)]      # RECHECK K82: the card for his phone reads these words too, so the old name leaves them here
    return desc, tags

def send(row, now=None):
    """A passed long film goes to YouTube: the road every long special goes, with its chapters, its words and its thumbnail. An upload that broke is not tried again by itself (it may be up already): held, told once."""
    from whatifs import comicfilm as CF, drift as DR, notify as NT, release as REL, spinoff as SPO
    now = now or now_utc()
    if row.get("status") == SENDING: return _send_unknown(row, now)
    wd = os.path.join(WORK, str(row["id"])); os.makedirs(wd, exist_ok=True); path, _sha = REL.master(row); desc, tags = upload_words(row)
    from whatifs import badsecond as BAD
    if BAD.on() and not SPL.OLD_NAME.findall(row["title"]): desc, tags = SPL.OLD_NAME.sub("", desc), [t for t in tags if not SPL.OLD_NAME.findall(t)]      # the old show's name leaves the words under it, not the film (cell COVER_OVER_ON)
    if bad := SPL.OLD_NAME.findall("\n".join([row["title"], desc, *tags])):      # NO OLD SHOW (Job 61): a long film whose texts name the old show is never sent; one plain card. Its other words are the planner's to keep out: a finished film is not lost for one (L64)
        store().update("Specials", "id", row["id"], {"status": "FILE_HELD (old show)"})
        try: NT.send("slot_skipped", f"The long film '{SPL.OLD_NAME.sub('...', row['title'])}' is finished and stays private: its words still name the old show. Nothing for you to do.", episode=row["id"], dedupe_key=f"set_old|{row['id']}")
        except Exception as x: log(f"the line about the held long film was not sent: {scrub(x)[:120]}", "WARN")
        log(f"set film {row['id']}: not sent: its texts say {', '.join(bad)}", "WARN", row["id"]); return {"status": "FILE_HELD (old show)"}
    CF._try(row["id"], {"first": iso(now), "after": iso(now + dt.timedelta(hours=CF.RESEND_H)), "title": row["title"], "sec": row.get("sec"), "sha": _sha}, now)      # what is sent, written before it leaves: the look for it needs these
    if not store().update_where("Specials", {"id": row["id"], "status": row["status"]}, {"status": SENDING}):
        return {"status": "the film's row changed before sending"}
    try: got = SPO._publish_long(path, row["title"], desc, row["id"], kind=KIND, tags=tags)
    except GoogleSignInDead: store().update("Specials", "id", row["id"], {"status": row["status"]}); raise      # no request was sent
    except DR.QuotaHeld as x:
        log(f"set film {row['id']}: {scrub(x)[:160]}", "INFO", row["id"])
        store().update("Specials", "id", row["id"], {"status": row["status"]})
        return {"status": row["status"]}
    except Exception as x:
        log(f"set film {row['id']}: its upload failed: {scrub(x)[:160]}", "WARN", row["id"])
        return {"status": SENDING}      # it may be up: looked for after its day (_send_unknown)
    got.pop("premise", None)      # the row keeps the set's question there: the judge's looks are asked about it
    if got["status"] == "HELD":
        try: NT.send("slot_skipped", f"The long film '{row['title']}' passed its check but did not reach YouTube. It is kept in your Drive, and it is not sent again by itself, so that it can never be there twice.", episode=row["id"], dedupe_key=f"set_up|{row['id']}")
        except Exception as x: log(f"the line about the long film's upload was not sent: {scrub(x)[:120]}", "WARN")
    return _up(row, got)

def _up(row, got):
    """The row of a long film says what became of its upload; one that is on YouTube gets its thumbnail and its words."""
    from whatifs import publish as PUB
    wd = os.path.join(WORK, str(row["id"])); os.makedirs(wd, exist_ok=True); p = next((x for x in SPL.sets() if x["over"] == row["id"]), None)
    store().update("Specials", "id", row["id"], got); vid = got.get("yt_id")
    if vid:
        try:
            if str(row.get("cover") or "").startswith("drive:"): PUB.yt_thumbnail(vid, PUB.drive_download(row["cover"][6:], os.path.join(wd, "thumb_up.jpg")))
            if p and _back(p, wd, "words"): PUB.yt_captions(vid, os.path.join(wd, "words.srt"))
        except Exception as x: log(f"set film {row['id']} is up; its thumbnail or its words are not: {scrub(x)[:160]}", "WARN", row["id"])
    return got

_BY_HAND = set()                 # the job that the desk started by hand in his pause, for the one long film the cell LONG_ALONE names (run): nothing else of the sets moves in it
SENDING = "SENDING"              # its upload began: a start that finds this on the row knows that the job died in it
ALONE = "alone"                  # the format of the row of a long film without Shorts (setplan.alone)

def _alone_may():
    """May the one long film without Shorts be made now: as every start, but its judge need not be proven - it goes up private, and the desk looks at it before anybody else."""
    from whatifs import publicdoor as DOOR
    if S("CHANNEL_SHUT_AT"): return False, "YouTube says that our channel is closed"
    said = DOOR.youtube_refuses(); return not said, said or ""

def _alone_up():
    """The made long film without Shorts that is not on YouTube yet, or None. Asked only while the cell LONG_ALONE names one."""
    from whatifs import publicdoor as DOOR
    if not str(S("LONG_ALONE") or "").strip(): return None
    return next((r for r in store().rows("Specials") if r.get("kind") == KIND and r.get("format") == ALONE and not str(r.get("yt_id") or "").strip() and str(r.get("file") or "").startswith("drive:") and r.get("status") in (DOOR.NO_VERDICT, SENDING)), None)

def _alone_due(now, paused=False):
    """What a job would do for the one long film without Shorts: "up" (it is made: to YouTube, private), "alone" (made as far as the job carries it), "" = nothing."""
    from whatifs import contract as CON, launch as LA
    if _alone_up(): return "" if (not LA.uploads_open() if paused else CON._channel_lock()) else "up"      # private: in a pause only the uploads' own lock holds it
    p = SPL.alone(); after = parse_iso(p["film"].get("after")) if p else None
    return "alone" if p and (paused or not (after and now < after)) else ""      # a start by hand asks at once: whoever starts it knows why it waited

def send_private(row):
    """The long film without Shorts goes to YouTube PRIVATE, with its chapters, its words and its thumbnail: only the desk opens it. An upload that broke may be up already: it is held and told once, never sent again by itself."""
    from whatifs import drift as DR, notify as NT, publicdoor as DOOR, publish as PUB, release as REL
    wd = os.path.join(WORK, str(row["id"])); os.makedirs(wd, exist_ok=True); p = next((x for x in SPL.sets() if x["over"] == row["id"]), None)
    if not p and (p := SPL.alone()) and p["film"].get("ep") == row["id"]: SPL.end(p, row["id"])      # the job died between the film's row and its paper
    was = row["status"]; path = "" if was == SENDING else REL.master(row)[0]; words = describe(p, SJ.record(row)), list(p["film"]["topic_words"])
    if was != SENDING and not store().update("Specials", "id", row["id"], {"status": SENDING}): return {"status": was}      # written down before anything is sent
    try:
        if was == SENDING: raise RuntimeError("the job that sent it died before YouTube's answer was written down: it may be up already")
        vid = PUB.yt_upload(path, row["title"], *words, privacy="private", ai_label=REL.ai_answer({"kind": KIND}), category="24")
    except PUB.ByHand as x: got = {"status": "HELD (a person puts it up)"}; store().update("Specials", "id", row["id"], got); log(f"long film {row['id']}: {scrub(x)[:160]}", "INFO", row["id"]); return got      # nothing was sent: it lies in the Drive
    except DR.QuotaHeld as x: store().update("Specials", "id", row["id"], {"status": was}); log(f"long film {row['id']}: {scrub(x)[:160]}", "INFO", row["id"]); return {"status": was}      # no request was sent: the next job asks again
    except Exception as x:
        store().update("Specials", "id", row["id"], {"status": "HELD"}); log(f"long film {row['id']}: its upload failed: {scrub(x)[:160]}", "WARN", row["id"])
        try: NT.send("slot_skipped", f"The long film '{row['title']}' is made, but it is not known whether it reached YouTube. It is kept in your Drive, and it is not sent again by itself, so that it can never be there twice.", episode=row["id"], dedupe_key=f"set_up|{row['id']}")
        except Exception as y: log(f"the line about the long film's upload was not sent: {scrub(y)[:120]}", "WARN")
        return {"status": "HELD"}
    got = {"yt_id": vid, "status": "PRIVATE (the desk looks at it and opens it)"}; store().update("Specials", "id", row["id"], got); log(f"long film {row['id']} is on YouTube, private; {'its first comment stands in its script' if p['film'].get('comment') else 'it has no first comment'}", "INFO", row["id"])
    try:
        DOOR.record_sent(row["id"], REL.sha(path), vid)
        if str(row.get("cover") or "").startswith("drive:"): PUB.yt_thumbnail(vid, PUB.drive_download(row["cover"][6:], os.path.join(wd, "thumb_up.jpg")))
        if not _back(p, wd, "words"): raise RuntimeError("its words were not kept")
        PUB.yt_captions(vid, os.path.join(wd, "words.srt"))
    except Exception as x: store().update("Specials", "id", row["id"], {"checks": f"{row.get('checks') or ''} | its thumbnail or its words are not on YouTube".strip(" |")}); log(f"long film {row['id']} is up; its thumbnail or its words are not: {scrub(x)[:160]}", "WARN", row["id"])
    return got

def _scene_turn(now):
    """Is this job a scene Short's although a film could be carried: one is due and none had such a turn for SCENE_TURN_H hours? With a second film in the making a film is nearly always due."""
    from whatifs import comicfilm as CF, scenecut as SC
    try:
        if CF.due(now) != "film" or not (p := CF.current()): return False
        least = SCENE_TURN_H if CF.asleep(p, now) else SCENE_AWAKE_H      # the job of a younger film is given; the eldest's own only after SCENE_AWAKE_H without a Short: with twenty films a month there is always an eldest at work
        last = parse_iso(next((r.get("ts") for r in ST.rows(TURN)), None))
        return (not last or (now - last).total_seconds() >= least * 3600) and bool(SC.due(now))
    except Exception as x: _swallowed(our_fault(x)); log(f"whether a scene Short is owed its turn was not read: {type(x).__name__}: {scrub(x)[:160]}", "WARN"); return False

def due(now=None):
    """What a job would do now: the sets' own work first, then "scene", an upright Short out of a public film (cell SCENE_ON), "" = nothing. Reading only."""
    from whatifs import comicfilm as CF, scenecut as SC
    from whatifs import makingof as MK
    now = now or now_utc()
    if _scene_turn(now): return "scene"
    return _due(now) or ("scene" if SC.due(now) else "") or ("making" if MK.due(now) else "") or ("line" if CF.line_due(now) else "")      # the making-of and the films ahead are asked last: they delay nothing

def _due(now=None):
    """What a job of the sets would do now, "" = nothing: send a passed film, plan a set, prove the looks of its judge, write or make the long film, or end a set that has too few Shorts. Reading only."""
    now = now or now_utc()
    from whatifs import comicfilm as CF
    if CF.due(now): return "comic"      # Job 74: a comic film (cell COMIC_ON) is made by its own road, before the sets are asked
    from whatifs import hourfilm as HF
    if HF.due(now): return "hour"      # THE TRUE HOUR (cell HOUR_ON): our own long films joined into one, by its own road
    if one := _alone_due(now): return one
    if not SPL.on(): return ""
    if unsent(now):
        from whatifs import contract as CON
        if not CON._channel_lock(): return "send"
    from whatifs import joinfilm as JF
    if JF.due(now): return "join"      # Job 61: each time twelve finished story Shorts stand in no joined film yet, one is made, beside the sets and their month
    p = SPL.current()
    if not p: return "plan" if SPL.may_plan(now) else ""
    how = [x[0] for x in SPL.standing(p).values()]; least = S("SET_SHORTS_MIN", int)
    if len(how) - how.count("lost") < least: return "end"
    st = SPL.standing(p); ok, _why = SPL.go(p, st, now)
    if not ok and SPL.numbers(p, st) is not None: return "end"      # its first Shorts have their numbers and did not pass
    if SJ.proof_due(p["id"], now): return "prove"      # its judge is proven on the set's own Shorts before anything of the long film is paid
    if "open" in how or "making" in how or len(SJ.finished(p["id"])) < least or not ok or SPL.month_room(now) <= 0: return ""
    after = parse_iso(p["film"].get("after"))
    if not SJ.may_start(now)[0] or (after and now < after): return ""
    return "film" if p["film"]["script"] else "write"

def run(now=None, by_hand=False):
    """One job of the sets (python -m whatifs.cli special --kind set). by_hand (--rehearse, only while he is paused): the one long film that LONG_ALONE names and nothing else - made, kept, put up private; its money stop, its ceiling and the month's door
    are the same. Never raises."""
    from whatifs.manage import paused
    now = now or now_utc(); _BY_HAND.clear(); _BY_HAND.update([1] if by_hand else [])
    if not by_hand and not paused():
        from whatifs import baitclip as BC, shorts2 as SH
        try:
            if BC.due(now):      # the job's clock is read only when a clip waits
                left = SH.time_left_min()
                if left is None or left >= BAIT_MIN: BC.tick(now)
                else: log(f"the bait clip waits: {left:.0f} minutes are left of this job, under {BAIT_MIN:.0f}", "INFO")
        except Exception as x: _swallowed(our_fault(x)); log(f"the bait clip in the sets' job broke: {type(x).__name__}: {scrub(x)[:160]}", "WARN")
    from whatifs import comicfilm as CF, scenecut as SCN
    try: owed = not by_hand and SCN.hurried(now)      # K45: a follow-up has a clock: its scene is drawn before the next step of a long film
    except Exception as x: _swallowed(our_fault(x)); owed = False; log(f"whether a follow-up is owed was not read: {type(x).__name__}: {scrub(x)[:160]}", "WARN")
    if owed: return SCN.run(SCN.due(now), now)
    if not by_hand and not paused() and CF.due(now) == "film" and _minutes_held() and _scene(now): return SCN.run(SCN.due(now), now)      # 1 Jan 2027: start() sent this job for the Short, the film waits for its minutes
    turn = not by_hand and not paused() and _scene_turn(now)
    if turn: SPL._row(TURN, "last", now, ts=iso(now), json="{}")      # written before the work: a scene job that breaks never takes the films' next one too
    elif (by_hand and CF.by_hand()) or (not by_hand and not paused() and CF.due(now)): return CF.run(now, hand=by_hand)      # Job 74: the comic film's own road (by hand: LONG_ALONE "comic", up private)
    what = _alone_due(now, paused=True) if by_hand else "" if paused() else "scene" if turn else due(now); p = SPL.current() if what else None; ep = f"SF{now:%Y%m%d%H%M}"
    try:
        if what == "scene": from whatifs import scenecut as SC; return SC.run(SC.due(now), now)
        if what == "hour": from whatifs import hourfilm as HF; return HF.run(now)
        if what == "making": from whatifs import makingof as MK; return MK.run(now)
        if what == "line": return CF.line_ahead(now)
        if what == "alone": return _film(SPL.alone(), now)
        if what == "up": r = send_private(_alone_up()); return {"ok": bool(r.get("yt_id")), "did": what, "id": r.get("yt_id") or ""}
        if what == "send": return {"ok": True, "did": what, "sent": [send(r, now).get("status") for r in unsent(now)[:1]]}
        if what == "join": from whatifs import joinfilm as JF; r = JF.run(now); return {"ok": bool(r.get("ok")), "did": what, "film": r.get("id") or r.get("why") or r.get("waits")}
        if what == "plan": q = SPL.plan(ep, now); return {"ok": bool(q), "did": what}
        if what == "prove": r = SJ.prove(p["id"]); return {"ok": r["status"] == "pass", "did": what, "proof": r["status"]}
        if what == "end": st = SPL.standing(p); return _none(p, f"fewer than {S('SET_SHORTS_MIN', int)} of its Shorts could be made" if SPL.go(p, st, now)[0] or SPL.numbers(p, st) is None else SPL.go(p, st, now)[1], now)
        if what == "write":
            if SPL.write_film(p, ep, now): return {"ok": True, "did": what}
            return _none(p, f"its script was not good enough after {SPL.SCRIPT_TRIES} tries", now) if p["film"]["tries"] >= SPL.SCRIPT_TRIES else {"ok": False, "did": what}
        if what == "film": return _film(p, now)
    except Exception as x: _swallowed(our_fault(x)); log(f"sets: the job broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200]}
    return {"ok": False, "skipped": "nothing is due"}

def _minutes_held():
    """Why no long film's job may begin now, "" = it may: it never takes the minutes of a private repository that the releases and the clock need."""
    from whatifs import machine_time as MT
    if not MT._private(): return ""
    ok, why = MT.room("produce"); return "" if ok else why or "no machine time"

def _scene(now):
    """"scene" when a film has a Short to be made now."""
    from whatifs import scenecut as SC
    return "scene" if S("SCENE_ON", bool) and SC.due(now) else ""

def start(now=None):
    """The tick: one job of special.yml when something is due, never while he is paused, GAP_H apart (the workflow holds these jobs in a queue of their own). True when started."""
    from whatifs import baitclip as BC, builds as BLD, manage as MG, notify as NT, publicdoor as DOOR
    now = now or now_utc(); last = parse_iso(S("SET_LAST_DISPATCH"))
    if S("COMIC_ON", bool) and not MG.paused() and (said := DOOR.youtube_refuses()) and said != DOOR.YOUTUBE_MUTE:
        NT.send("uploads_private", DOOR.YOUTUBE_LINE.format(said=said), tier="now", urgent=True, default="no new film is started; the pipeline asks YouTube again at every check", dedupe_key=DOOR.YOUTUBE_KEY)
    if MG.paused() or (last and (now - last).total_seconds() < GAP_H * 3600): return False
    work = (S("SET_ON", bool) or S("COMIC_ON", bool) or S("SCENE_ON", bool) or str(S("LONG_ALONE") or "").strip()) and due(now)
    from whatifs import comicfilm as CF, machine_time as MT
    if work in ("film", "write", "line") or work == "comic" and CF.due(now) == "film":      # JOB K22: only the making of a long film is held, never the sending of a finished one
        if BLD.his_key_expired(): work = ""      # its job could not start the drawing machines: everything paid for it would be lost (the key's own card tells him)
        elif why := _minutes_held(): MT.held("produce", why); work = _scene(now)      # the film alone is held: a Short is not asked for these minutes
    if not (work or BC.due(now)) or not BLD.dispatch("special.yml", {"kind": "set"}): return False
    set_setting("SET_LAST_DISPATCH", iso(now)); return True
