"""THE LONG FILM OF A SET: wide, drawn, voiced and scored by the story road's own parts, over as many jobs as it needs; its money, its film file and its way to the public. See docs/CURRENT/SYSTEM.md."""
# Called by cli (special --kind set); the tick starts that job (start). Everything ships off (cell SET_ON). ONE JOB does one thing: plan a set, write its long film, or make the film as far as the clock carries it. What is made
# is kept in his Drive at once (rows of kind "setmade" on tab Stories), so the next job on an empty disk goes on from there. Every picture is drawn wide, also one whose moment a Short shows: a Short's picture is upright and
# never goes into this film, and a Short is never cut out of a wide one (that needs a picture of 3414 x 1920, and no maker of the road draws one). Nothing is bought before the whole rest of the film fits the money.
from __future__ import annotations
import datetime as dt, json, math, os, re, subprocess, zipfile

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, quiet, scrub, set_setting, store
from whatifs import setjudge as SJ, setplan as SPL, storypics as PICS, storyrun as STR, storyshort as ST, storysound as SS

KIND, MADE = SJ.KIND, "setmade"
W, H, FPS = 1920, 1080, 30
BATCH = 36                      # so many pictures are made and kept in one go
PICTURES_MIN, CLIPS_MIN, FILM_MIN = 40, 35, 30      # minutes the job must still have for the next pictures, for the clips, for the film with its look: an ESTIMATE from the Shorts' figures, no film was made yet
VOICE_S = 50.0                  # so much of the film is spoken in one piece (storyvoice.speak holds what runs over 59.5 s)
LOST_MOST = 3                   # so many pictures may stay without a faultless one: the picture before it is shown instead, from another side; never the first, a hero or a clip
JOBS_MOST = 12                  # the jobs one long film gets
GAP_H = 2.0                     # between two jobs of a set
REST_H = 24.0                   # after a job that found no money for the film
ZOOM = {"whole": (1.0, 0.5), "left": (1.4, 0.36), "middle": (1.4, 0.5), "right": (1.4, 0.64)}      # a view: how near the camera stands, and where the middle of what it sees lies from left to right

class Held(RuntimeError): pass


# ------------------------------------------------------------------ the money
def price(pics, clips, sec, shown, writing=True, spoken=False, ep=""):
    """What such a film costs him in rupees: {"inr", "lines", "machine_usd", "credit_inr"}. A share of its pictures and clips is made on the free machine, as far as one film's stop (cell SET_FILM_USD) and this month's free
    dollars reach; the rest is bought. credit_inr = what the free share would cost: it is no money of his and is said beside the sum. Wide clips are not measured on the machine (cloud_motion.GEN)."""
    from whatifs import costguard as CG, freemotion as FM, looks as LK, models as MDL, samplekinds as SK
    u = S("USD_INR", float); p, c = math.ceil(pics * (1 + STR.AGAIN)), math.ceil(clips * (1 + STR.AGAIN)); w, h = Wide.EDIT; e = FM.CP.MODELS["edit"]
    usd = (FM.CP.pictures_s("edit", [{"w": w, "h": h, "tries": 1, "refs": [1]}] * p) + (math.ceil(pics / BATCH) - 1) * FM.CP.pictures_s("edit", [])) * e["usd_s"] if p else 0.0
    usd += FM.CM.RATE * FM.CM.takes_s([{"w": Wide.CLIP[0], "h": Wide.CLIP[1], "n": 125, "tries": 1}] * c, False) if c else 0.0; free = 0.0
    if FM.on() and usd:
        try: had = sum(FM._n(r.get("usd"), 1.0) for r in FM._rows() if ep and str(r.get("ep")) == ep); free = max(0.0, min(1.0, (S("SET_FILM_USD", float) - had) / usd, (FM.free_usd() - FM.used_usd()) / usd))
        except Exception as x: log(f"set film: the free machines' month was not read ({scrub(x)[:100]}): every picture and clip is counted as bought", "WARN")
    m = MDL.prices("sonnet"); words = 2 * math.ceil(sec / SPL.SCRIPT_S)
    L = {"pictures": (1 - free) * p * LK.plan_usd() * u, "clips": (1 - free) * c * SK.KINDS["clip_heygen_768_5s"]["bound"] * u, "looks at them": (p + c) * STR.look_inr(), "voices": 0.0 if spoken else CG._voice_line(STR.FORM, sec)["inr"], "judge": SJ.looks_inr(shown),
         "script": words * (SPL.SCRIPT_TOK[0] * float(m["in"]) + SPL.SCRIPT_TOK[1] * float(m["out"])) / 1e6 * u if writing else 0.0}
    return {"inr": round(sum(L.values()), 1), "lines": {k: round(v, 1) for k, v in L.items()}, "machine_usd": round(usd * free, 2), "credit_inr": round(usd * free * u, 1)}

def room(clips, sec):
    """The most pictures, those that a Short shows too with the new ones, that a film of so many clips and seconds may have inside SET_COST_MAX_INR at today's prices. The writer is told it before it writes."""
    most = S("SET_COST_MAX_INR", float); shown = min(sec, SJ.OPEN_S + SJ.LAST_S + 2 * SJ.SIDE_S * 9); n = 0
    while n < 200 and price(n + 1, clips, sec, shown)["inr"] <= most: n += 1
    return n

def _spent(ep): return sum(float(r.get("inr") or 0) for r in store().rows("Cost_Log") if r.get("episode_id") == ep and r.get("basis") != "summary")

def _pays(p, ep, pics, clips, sec, spoken=True):
    """THE MONEY STOP, asked before the voices, the people, every batch of pictures, before the clips and before the film: what was spent on it and all that is still to come stay under SET_COST_MAX_INR, and the month's own door
    has room for the rest. Raises Waits; told once."""
    from whatifs import governor as G, notify as NT
    from whatifs.core import flush_costs
    flush_costs(); had, rest = _spent(ep), price(pics, clips, sec, _shown(p, sec), writing=False, spoken=spoken, ep=ep)["inr"]; most = S("SET_COST_MAX_INR", float)
    ok, why = (False, f"Rs {had:.0f} are spent on it and Rs {rest:.0f} are to come; Rs {most:.0f} is the most") if had + rest > most else G.extras_allowed(rest, kind="spinoff")
    if ok: return
    try: NT.send("slot_skipped", f"The long film of the set '{p['title']}' waits for money: Rs {rest:.0f} are needed for the rest of it. Nothing of it is lost, and the Shorts go on.", episode=ep, dedupe_key=f"set_money|{p['id']}")
    except Exception as x: log(f"the line about the waiting long film was not sent: {scrub(x)[:120]}", "WARN")
    raise Waits(f"money: {why}")

class Waits(RuntimeError): pass

def _shown(p, sec): return SJ.shown_s(SJ.pieces(SPL.record(p)["chapters"], sec))

def _clock(need):
    """Is there time in this job for the next step? And is he paused?"""
    from whatifs import shorts2 as SH
    from whatifs.manage import paused
    left = SH.time_left_min()
    if paused(): raise Waits("the engine is paused")
    if left is not None and left < need: raise Waits(f"{left:.0f} minutes are left of this job, the next step needs {need}: the next job goes on from here")


# ------------------------------------------------------------------ what is made stays made
def _rows(p): return {r["id"].split("|", 1)[1]: r for r in ST.rows(MADE) if r["id"].startswith(p["id"] + "|")}

def _store(p, what, wd, names, note=None):
    """The named files as one archive in his Drive, and its row. A step that could not be kept is made again by the next job, so it stops the film here."""
    from whatifs import publish as PUB
    z = os.path.join(wd, f"{p['id']}_{what}.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
        for n in names: f.write(os.path.join(wd, n), n)
    SPL._row(MADE, f"{p['id']}|{what}", short_id=str(PUB.drive_upload(z, os.path.basename(z))[0]), json=SPL._js(note or {})); os.remove(z)

def _back(p, wd, only=""):
    """Everything earlier jobs made (or that one thing), on this job's disk: {what: its note}."""
    from whatifs import publish as PUB
    out = {}
    for what, r in _rows(p).items():
        if only and what != only: continue
        z = os.path.join(wd, "back.zip"); PUB.drive_download(r["short_id"], z)
        with zipfile.ZipFile(z) as f: f.extractall(wd)
        os.remove(z); out[what] = json.loads(r.get("json") or "{}")
    return out


# ------------------------------------------------------------------ the makers, wide
class Wide(PICS.Machine):
    EDIT, SCENE, CLIP = (1360, 768), (2048, 1152), (1280, 720)
    def most(self): return S("SET_FILM_USD", float)

class WideStandIn(PICS.StandIn):
    PICTURE = "pic_google_wide"

def words(st, k, short=False): return PICS.picture_words(st, k, short).replace("vertical 9:16", "wide 16:9")

def people(p, ep, wd, by):
    """{figure: its sheet}: the kept people's own, those the set's Shorts were drawn from (their private archives), a new one only for somebody no Short has."""
    lad = {str(r.get("id")): r for r in store().rows("Ladder")}; fs = p["film"]["script"]; have = {}; say = {f["id"]: f["words"] for f in p["figures"]}
    for n, (how, sid) in SPL.standing(p).items():
        if how != "made" or all(f["id"] in have for f in p["figures"]): continue
        got, st = PICS.kept(str((lad.get(sid) or {}).get("footage") or ""), os.path.join(wd, f"kept{n}")); had = {f["id"]: f["words"] for f in st.get("figures") or []}
        have.update({i: f for i, f in got.items() if i not in have and had.get(i) == say.get(i)})
    return PICS.sheets(fs, ep, wd, by, have=have)


# ------------------------------------------------------------------ the voices
def speak(p, ep, wd):
    """The whole film spoken by the story road's voices, VOICE_S at a time and joined: {"seconds", "clock", "units"} and voice.wav. Its length is asked here, before any picture is paid."""
    import numpy as np, soundfile as sf
    from whatifs import storyvoice as SV
    fs = p["film"]["script"]; runs, t = [[]], 0.0
    for b in fs["beats"]:
        s = max(ST.beat_s(b), ST.mute_s(b) + ST.beat_words(b) / ST.WPS)
        if runs[-1] and t + s > VOICE_S: runs.append([]); t = 0.0
        runs[-1].append(b); t += s
    clock, units, waves, at, n, rate = [], [], [], 0.0, 0, 0
    for i, run in enumerate(runs):
        v = SV.speak(dict(fs, beats=run), ep, os.path.join(wd, f"voice{i}")); x, rate = sf.read(v["wav"], dtype="float32"); x = x if x.ndim == 1 else x.mean(1); size = int(round(v["seconds"] * rate)); waves.append(np.pad(x[:size], (0, max(0, size - len(x)))))
        clock += [{"beat": c["beat"] + n, "start": SS.frame(at + c["start"]), "end": SS.frame(at + c["end"])} for c in v["clock"]]
        for u in v["timeline"]["units"]: units.append(dict(u, i=len(units), beat=u["beat"] + n, start=round(u["start"] + at, 3), end=round(u["end"] + at, 3), words=[dict(w, s=round(w["s"] + at, 3), e=round(w["e"] + at, 3)) for w in u["words"]]))
        n += len(run); at = SS.frame(at + v["seconds"])
    sf.write(os.path.join(wd, "voice.wav"), np.concatenate(waves), rate); lo, hi = S("SET_FILM_MIN_S", float), S("SET_FILM_MAX_S", float)
    if not lo <= at <= hi: raise Held(f"its voices make it {at:.0f} s long, and it must run {lo:.0f} to {hi:.0f}: held before any picture")
    return {"seconds": at, "clock": clock, "units": units}


# ------------------------------------------------------------------ the pictures, the clips, the film
def moved(img, out, secs, view, k):
    """A picture that is not filmed: the camera goes from one view of it to the other, slowly, or breathes on one; nobody in it is moved."""
    import cv2, numpy as np
    im = cv2.imread(img); h, w = im.shape[:2]; n = max(2, round(secs * FPS)); (za, xa), (zb, xb) = (ZOOM[v] for v in view); fit = max(W / w, H / h)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *CODE, out], stdin=subprocess.PIPE)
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
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-i", b, "-filter_complex", f"[0:v]{half},pad=966:1080:0:0:color=0xF3E3C8[l];[1:v]{half}[r];[l][r]hstack=shortest=1[v]", "-map", "[v]", *CODE, out], check=True, timeout=300)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-frames:v", "1", os.path.join(wd, f"p{k:03d}.png")], check=True, timeout=60)
    return gone

CODE = ("-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-video_track_timescale", "15360", "-an")      # every piece alike, so they are joined without another loss

def _cut(p, k, clock, pulses, wd):
    """Shot k as a piece of the film, to its very frame: its clip (forwards or backwards) or its moved picture; where we are inside a body the picture swells with the heart, as in the Shorts."""
    fs = p["film"]["script"]; x = ST.shots(fs)[k - 1]; a, z = clock[k - 1]["start"], clock[k - 1]["end"]; n = max(1, round(z * FPS) - round(a * FPS)); out, src = os.path.join(wd, f"s{k:03d}.mp4"), os.path.join(wd, f"c{x['same'] if x['back'] else k:03d}.mp4")
    swell = STR.swell([t - a for t in pulses if a - 0.2 <= t < z], W, H)
    if not (x["clip"] or x["back"] or x["beside"]): src = moved(os.path.join(wd, f"p{ST.base(fs, k):03d}.png"), os.path.join(wd, "m.mp4"), n / FPS, x["view"], k); slow = 1.0
    else: slow = max(1.0, n / FPS / max(0.1, STR._long(src)))
    vf = ",".join(t for t in ("reverse" if x["back"] else "", f"setpts={slow:.4f}*(PTS-STARTPTS)", f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=6,trim=end_frame={n}", swell) if t)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", vf, *CODE, out], check=True, timeout=600); return out

def film(p, v, ep, wd):
    """The finished file from its pictures, clips and voices: one sound under the whole film, every shot cut to its frame, joined; its words as a file of their own; its thumbnail from its own picture."""
    from whatifs import art as ART, growth as GR, render as RN, shortab as AB
    fs, clock, total, at = p["film"]["script"], v["clock"], v["seconds"], lambda n: os.path.join(wd, n)
    t = SS.track(fs, clock, total, ep, at("bed.wav"), voice=at("voice.wav")); snd = AB.mix(t["path"], at("voice.wav"), at("mix.wav"), under_db=SS.UNDER_DB); SS.loud(snd); AB.master(snd, v["units"])
    pieces = [_cut(p, k, clock, t["score"]["pulses"], wd) for k in range(1, len(clock) + 1)]
    with open(at("list.txt"), "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") for x in pieces))
    out = at(f"{ep}.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", at("list.txt"), "-i", snd, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", out], check=True, timeout=900)
    RN.srt({"units": v["units"]}, at("words.srt")); k = STR.cover_of(fs)[0]
    try: cover = ART.compose_thumbnail(at(f"p{ST.base(fs, k):03d}.png"), wd, GR.thumb_words(p["film"]["title"]))[0]
    except Exception as x: cover = ""; log(f"the thumbnail of {ep} was not drawn ({scrub(x)[:100]})", "WARN", ep)
    return {"path": out, "cover": cover, "srt": at("words.srt")}

def make(p, ep, wd):
    """The film as far as this job carries it: its voices, its people, its pictures BATCH by BATCH, its clips, the file. Each step is kept before the next is paid. Raises Waits (the next job goes on) or Held (there will be none)."""
    from PIL import Image
    os.makedirs(wd, exist_ok=True); fs = p["film"]["script"]; xs = ST.shots(fs); have = _back(p, wd); pics, clips = SPL.drawn(fs), SPL.clips(fs); at = lambda n: os.path.join(wd, n); sec = SPL.planned(fs)[-1]["end"]; tally = {"looked": 0, "again": 0}
    if "voice" not in have:
        _pays(p, ep, len(pics), len(clips), sec, spoken=False); v = speak(p, ep, wd)
        with open(at("voice.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(v, f)
        _store(p, "voice", wd, ["voice.wav", "voice.json"])
    with open(at("voice.json"), encoding="utf-8") as f: v = json.load(f)
    pairs = [k for k, x in enumerate(xs, 1) if x["beside"]]
    if pairs and "beside" not in have: have["beside"] = {"drawn": beside(p, wd, pairs)}; _store(p, "beside", wd, [f"{a}{k:03d}.{b}" for k in pairs if k not in have["beside"]["drawn"] for a, b in (("c", "mp4"), ("p", "png"))], have["beside"])
    for k in have.get("beside", {}).get("drawn") or []: xs[k - 1]["beside"] = ""
    pics = SPL.drawn(fs); sec = v["seconds"]; lost = {int(k) for note in have.values() for k in note.get("lost") or []}; todo = [k for k in pics if k not in lost and not os.path.exists(at(f"p{k:03d}.png"))]; film_ = [k for k in clips if not os.path.exists(at(f"c{k:03d}.mp4"))]
    by = PICS.makers(ep, at("made"), (Wide, WideStandIn)) if todo or film_ else []; os.makedirs(at("made"), exist_ok=True)
    try:
        refs, page = {}, {}
        if by:
            if "people" in have: sh = {n[6:-4]: at(n) for n in os.listdir(wd) if re.fullmatch(r"sheet_[A-Z0-9_]+\.png", n)}
            else:
                _clock(PICTURES_MIN); _pays(p, ep, len(todo), len(film_), sec); sh = {}
                for i, f in people(p, ep, wd, by).items():
                    with Image.open(f) as im: im.convert("RGB").save(at(f"sheet_{i}.png")); sh[i] = at(f"sheet_{i}.png")
                _store(p, "people", wd, [f"sheet_{i}.png" for i in sh])
            for k, x in enumerate(xs, 1):
                key = "-".join(x["figures"])
                if key and key not in page: page[key] = PICS.joined(x["figures"], sh, at(f"cast_{key}.jpg"))
                if key: refs[k] = page[key]
        see = lambda k, f: PICS.look(f, fs, k, refs.get(k), ep, width=1360)
        while todo:
            some = todo[:BATCH]; _clock(PICTURES_MIN); _pays(p, ep, len(todo), len(film_), sec); tries = max(1, min(3, S("STORY_TRIES", int)))
            got = PICS._rounds("picture", some, by, lambda m, want: m.pictures(fs, [(k, w, tries) for k, w in want], refs), lambda m, k: words(fs, k, short=m.name != "machine"), see, ep, tally, must=False)
            for k in got:
                with Image.open(got[k][0]) as im: im.convert("RGB").save(at(f"p{k:03d}.png"))
            gone = [k for k in some if k not in got]; lost |= set(gone); _lost(xs, lost); _store(p, f"pictures{some[0]:03d}", wd, [f"p{k:03d}.png" for k in got], {"lost": gone}); todo = todo[BATCH:]
        for k in sorted(lost): _other_side(fs, k, lost)
        if film_:
            _clock(CLIPS_MIN); _pays(p, ep, 0, len(film_), sec); c = v["clock"]
            shoot = lambda m, want: m.clips([(k, w, min(PICS.CLIP_MOST_S, c[k - 1]["end"] - c[k - 1]["start"] + 0.2)) for k, w in want], {k: at(f"p{ST.base(fs, k):03d}.png") for k, _w in want})
            got = PICS._rounds("clip", film_, by, shoot, lambda m, k: PICS.clip_words(fs, k), see, ep, tally, must=False)
            for k in got: os.replace(got[k][0], at(f"c{k:03d}.mp4"))
            _store(p, "clips", wd, [f"c{k:03d}.mp4" for k in clips if os.path.exists(at(f"c{k:03d}.mp4"))]); bad = [k for k in film_ if k not in got]
            if bad: raise Held(f"a fault stays in the clip of shot {', '.join(map(str, bad))}")
    except PICS.Held as x: raise Held(str(x))
    finally:
        for m in by: m.close()
    _clock(FILM_MIN); _pays(p, ep, 0, 0, sec); log(f"set film {ep}: {len(pics)} pictures and {len(clips)} clips are there; {tally['looked']} looks and {tally['again']} made again in this job", "INFO", ep)
    return film(p, v, ep, wd), v

def _lost(xs, lost):
    must = [k for k in lost if k == 1 or xs[k - 1]["hero"] or any((x["clip"] or x["back"]) and (i == k or x.get("same") == k) for i, x in enumerate(xs, 1))]
    if must or len(lost) > LOST_MOST: raise Held(f"no faultless picture was made for shot {', '.join(map(str, sorted(must or lost)))}")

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
    ok, why = DOOR.may_start(KIND, now)
    if not ok: return {"ok": False, "skipped": "door", "why": why}
    f = p["film"]; f["jobs"] = int(f.get("jobs") or 0) + 1; f["ep"] = ep = f.get("ep") or f"SF{now:%Y%m%d%H%M}"; script = f["script"]; SPL.keep({k: v for k, v in p.items() if k != "over"}, now); quiet(script)
    try:
        if f["jobs"] > JOBS_MOST: raise Held(f"{JOBS_MOST} jobs did not finish it")
        made, v = make(p, ep, os.path.join(WORK, ep))
    except Waits as x:
        log(f"set film {ep}: {scrub(x)[:200]}", "INFO", ep); q = SPL.current()
        if not str(x).endswith("goes on from here"): q["film"].update(jobs=f["jobs"] - 1, **({"after": iso(now + dt.timedelta(hours=REST_H))} if str(x).startswith("money") else {})); SPL.keep({k: v for k, v in q.items() if k != "over"}, now)      # a wait for money or for his Resume is no job lost
        return {"ok": False, "waits": str(x), "id": ep}
    except (Held, ST.Held) as x: return _none(p, scrub(x)[:200], now)
    shorts = {n for n, (how, _i) in SPL.standing(p).items() if how == "made"}; rec = SPL.record(p, v["clock"], shorts)
    row = {"ts": iso(now), "id": ep, "kind": KIND, "title": f["title"], "format": "set", "status": DOOR.NO_VERDICT, "checks": SJ.not_proven(), "premise": p["question"]["ask"], "script": "\n".join(u["text"] for u in v["units"]), "sec": round(v["seconds"], 1), "line_map": SPL._js(rec), "yt_id": "", **SH._keep_master(ep, made["path"], made["cover"], now)}
    store().append("Specials", [row]); _store(p, "words", os.path.dirname(made["srt"]), ["words.srt"]); SPL.end(p, ep, now); log(f"set film {ep}: {v['seconds']:.0f} s, made", "INFO", ep)
    return dict(row, ok=True, path=made["path"])

def _none(p, why, now):
    """There will be no long film for this set: told once; its Shorts stand by themselves."""
    from whatifs import notify as NT
    SPL.end(p, f"none: {why}", now); log(f"set {p['id']}: no long film: {why}", "WARN")
    try: NT.send("slot_skipped", f"The set '{p['title']}' gets no long film: {why}. Its Shorts stand as they are, and nothing more is spent on it.", dedupe_key=f"set_none|{p['id']}")
    except Exception as x: log(f"the line about the set's film was not sent: {scrub(x)[:120]}", "WARN")
    return {"ok": False, "why": why}

def unsent():
    """The made long films that their judge passed and that are not on YouTube yet."""
    from whatifs import publicdoor as DOOR
    return [r for r in store().rows("Specials") if r.get("kind") == KIND and not str(r.get("yt_id") or "").strip() and str(r.get("file") or "").startswith("drive:") and r.get("status") == DOOR.NO_VERDICT and DOOR.verdict(r["id"])[0] == "pass"]

def send(row):
    """A passed long film goes to YouTube: the road every long special goes, with its chapters, its words and its thumbnail. An upload that broke is not tried again by itself (it may be up already): held, told once."""
    from whatifs import drift as DR, notify as NT, publish as PUB, release as REL, spinoff as SPO
    wd = os.path.join(WORK, str(row["id"])); os.makedirs(wd, exist_ok=True); p = next((x for x in SPL.sets() if x["over"] == row["id"]), None); path, _sha = REL.master(row)
    try: got = SPO._publish_long(path, row["title"], describe(p, SJ.record(row)) if p else row["premise"], row["id"], kind=KIND, tags=p["film"]["topic_words"] if p else [])
    except DR.QuotaHeld as x: log(f"set film {row['id']}: {scrub(x)[:160]}", "INFO", row["id"]); return {"status": row["status"]}      # no request was sent: the next job asks again
    except Exception as x: got = {"status": "HELD"}; log(f"set film {row['id']}: its upload failed: {scrub(x)[:160]}", "WARN", row["id"])
    got.pop("premise", None)      # the row keeps the set's question there: the judge's looks are asked about it
    if got["status"] == "HELD":
        try: NT.send("slot_skipped", f"The long film '{row['title']}' passed its check but did not reach YouTube. It is kept in your Drive, and it is not sent again by itself, so that it can never be there twice.", episode=row["id"], dedupe_key=f"set_up|{row['id']}")
        except Exception as x: log(f"the line about the long film's upload was not sent: {scrub(x)[:120]}", "WARN")
    store().update("Specials", "id", row["id"], got); vid = got.get("yt_id")
    if vid:
        try:
            if str(row.get("cover") or "").startswith("drive:"): PUB.yt_thumbnail(vid, PUB.drive_download(row["cover"][6:], os.path.join(wd, "thumb_up.jpg")))
            if p and _back(p, wd, "words"): PUB.yt_captions(vid, os.path.join(wd, "words.srt"))
        except Exception as x: log(f"set film {row['id']} is up; its thumbnail or its words are not: {scrub(x)[:160]}", "WARN", row["id"])
    return got

def due(now=None):
    """What a job of the sets would do now, "" = nothing: send a passed film, plan a set, prove the looks of its judge, write or make the long film, or end a set that has too few Shorts. Reading only."""
    if not SPL.on(): return ""
    if unsent():
        from whatifs import contract as CON
        if not CON._channel_lock(): return "send"
    p = SPL.current(); now = now or now_utc()
    if not p: return "plan" if SPL.may_plan(now) else ""
    how = [x[0] for x in SPL.standing(p).values()]; least = S("SET_SHORTS_MIN", int)
    if len(how) - how.count("lost") < least: return "end"
    st = SPL.standing(p); ok, _why = SPL.go(p, st, now)
    if not ok and SPL.numbers(p, st) is not None: return "end"      # its first Shorts have their numbers and did not pass
    if SJ.proof_due(p["id"], now): return "prove"      # its judge is proven on the set's own Shorts before anything of the long film is paid
    if "open" in how or "making" in how or len(SJ.finished(p["id"])) < least or not ok or SPL.filmed(f"{now:%Y%m}") >= S("SET_FILMS_MONTH", int): return ""
    after = parse_iso(p["film"].get("after"))
    if not SJ.may_start(now)[0] or (after and now < after): return ""
    return "film" if p["film"]["script"] else "write"

def run(now=None):
    """One job of the sets (python -m whatifs.cli special --kind set). Never raises."""
    from whatifs.manage import paused
    now = now or now_utc(); what = "" if paused() else due(now); p = SPL.current() if what else None; ep = f"SF{now:%Y%m%d%H%M}"
    try:
        if what == "send": return {"ok": True, "did": what, "sent": [send(r).get("status") for r in unsent()[:1]]}
        if what == "plan": q = SPL.plan(ep, now); return {"ok": bool(q), "did": what}
        if what == "prove": r = SJ.prove(p["id"]); return {"ok": r["status"] == "pass", "did": what, "proof": r["status"]}
        if what == "end": st = SPL.standing(p); return _none(p, f"fewer than {S('SET_SHORTS_MIN', int)} of its Shorts could be made" if SPL.go(p, st, now)[0] or SPL.numbers(p, st) is None else SPL.go(p, st, now)[1], now)
        if what == "write":
            if SPL.write_film(p, ep, now): return {"ok": True, "did": what}
            return _none(p, f"its script was not good enough after {SPL.SCRIPT_TRIES} tries", now) if p["film"]["tries"] >= SPL.SCRIPT_TRIES else {"ok": False, "did": what}
        if what == "film": return _film(p, now)
    except Exception as x: log(f"sets: the job broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200]}
    return {"ok": False, "skipped": "nothing is due"}

def start(now=None):
    """The tick: one job of special.yml when something is due, never while he is paused, never beside another run of that workflow, GAP_H apart. True when started."""
    from whatifs import builds as BLD, manage as MG
    now = now or now_utc(); last = parse_iso(S("SET_LAST_DISPATCH"))
    if not S("SET_ON", bool) or MG.paused() or (last and (now - last).total_seconds() < GAP_H * 3600) or not due(now): return False
    if any(r.get("status") != "completed" for r in (MG._gh("/actions/workflows/special.yml/runs?per_page=20") or {}).get("workflow_runs") or []): return False
    if not BLD.dispatch("special.yml", {"kind": "set"}): return False
    set_setting("SET_LAST_DISPATCH", iso(now)); return True
