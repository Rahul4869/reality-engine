"""The proof of every long comic film, kept in the private Drive, and the appeal film made from up to five proofs. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os, re, shutil, subprocess, tempfile, zipfile
from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, set_setting, store
from whatifs import setfilm as SF, setplan as SPL
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

MAX_MB, STILLS_MAX, KEEP_MONTHS = 40, 12, 24
MIN_S, MAX_S, TARGET_S, MAX_FILMS, ADDRESS_WITHIN_S = 180, 300, 240, 5, 30
W, H = 1280, 720
SKIP_KEYS = ("key", "token", "secret", "password", "credential", "authorization", "header")


CAP3 = "We write more than one version and keep the stronger one."      # what the appeal film says of the choosing (29 Dec 2026)

def _js(row):
    try:
        d = json.loads((row or {}).get("json") or "{}"); return d if isinstance(d, dict) else {}
    except (TypeError, ValueError):
        return {}


def _clean(v):
    """A copy with nothing that could carry a key in it: a field whose name speaks of one is dropped whole."""
    if isinstance(v, dict):
        return {str(k): _clean(x) for k, x in v.items() if not any(s in str(k).lower() for s in SKIP_KEYS)}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if isinstance(v, str):
        return v.encode("ascii", "ignore").decode("ascii")
    return v


def _load(path):
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception:
        return None


def _result(d):
    return d.get("result", d) if isinstance(d, dict) else d


CLIP_S, CLIP_W, TRIPLET_N = 6.0, 1280, 2


def _say_texts(d, out=None):
    """Every spoken line's words in a writing step or script, in order (dicts with a say field)."""
    if out is None: out = []
    if isinstance(d, dict):
        if isinstance(d.get("say"), str) and d.get("say").strip(): out.append(d["say"].strip())
        for v in d.values(): _say_texts(v, out)
    elif isinstance(d, (list, tuple)):
        for v in d: _say_texts(v, out)
    return out


def _line_change(book, script):
    """One line in its first and last wording: the first line that changed between the earliest kept wording and the final script."""
    final = _say_texts(script)
    if not final: return None
    cands = []
    for name in sorted(book or {}):
        texts = _say_texts(_result(book[name] or {}))
        if texts: cands.append(texts)
    for texts in cands:
        for i in range(min(len(texts), len(final))):
            if texts[i] != final[i]: return {"line": i, "first": texts[i], "last": final[i]}
    for texts in cands:
        return {"line": 0, "first": texts[0], "last": final[0]}
    return None


def _faults_mended(paper, comic):
    """Three faults our own check found in this film and what was mended, in plain words (the verdict's faults and mends first, then the film record's)."""
    verdict = paper.get("verdict") if isinstance(paper, dict) else None
    ev = verdict[1] if isinstance(verdict, (list, tuple)) and len(verdict) > 1 and isinstance(verdict[1], dict) else {}
    faults = [str(f).strip(" -") for f in (ev.get("faults") or [])] or [str(f).strip(" -") for f in ((comic or {}).get("faults") or [])]
    mends = [str(m).strip(" -") for m in (ev.get("mend") or [])]
    if not faults:
        missed = (comic or {}).get("missed") or []
        faults = [(f if isinstance(f, str) else str(f.get("why") or f.get("what") or f)) for f in missed]
    out = []
    for i, f in enumerate(faults[:3]):
        f = re.sub(r"\s+", " ", f).strip()[:160]
        m = re.sub(r"\s+", " ", mends[i]).strip()[:160] if i < len(mends) else ""
        if not m and paper.get("rounds") or not m and paper.get("again"):
            m = f"{int(paper.get('rounds') or 0)} mend round(s), {int(paper.get('again') or 0)} time(s) drawn again"
        if f: out.append({"fault": f, "mended": m})
    return out


def _row_action(r):
    """How much happens in one picture row: people doing something, people moving, things (a seller row without people scores its things)."""
    who = r.get("who") or []
    n = 0
    for p in who:
        if not isinstance(p, dict): continue
        if p.get("action") not in (None, "", "idle", "listen", "sit", "talk"): n += 1
        elif p.get("to_spot") and p.get("to_spot") != p.get("spot"): n += 1
        if p.get("holds"): n += 0.5
    return n + 0.5 * len(r.get("things") or []) + 0.25 * len(r.get("beats") or [])


def _motion_score(path):
    """How much moves in a clip: the mean change between two pictures half a second apart (0 when it cannot be looked at)."""
    try:
        from PIL import Image
        import numpy as np
        got = []
        for at in ("1.0", "1.5"):
            dest = path + f".m{at}.jpg"
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", at, "-i", path, "-frames:v", "1", "-vf", "scale=320:-2", dest], capture_output=True, timeout=60)
            if r.returncode or not os.path.isfile(dest): return 0.0
            got.append(np.asarray(Image.open(dest).convert("L"), dtype=float)); os.remove(dest)
        return round(float(np.abs(got[0] - got[1]).mean()), 3)
    except Exception:
        return 0.0


def _cut_clip(film, start, dest):
    """Six seconds of the finished film at 1280 wide, with its sound when the film has one."""
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.3f}", "-i", film, "-t", f"{CLIP_S}", "-vf", TC.lead(film) + "," + f"scale={CLIP_W}:-2,pad={CLIP_W}:720:(ow-iw)/2:(oh-ih)/2,setsar=1", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-ac", "2", "-ar", "44100", dest], capture_output=True, timeout=300)
    return r.returncode == 0 and os.path.isfile(dest) and os.path.getsize(dest) > 0


def _has_audio(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
        return bool((r.stdout or "").strip())
    except Exception:
        return False


def _clips(film, rows, clock):
    """The three kept pieces of the finished film: one from the first minute, the one at the row with the most action, one from the last minute."""
    dur = _duration(film) if film and os.path.isfile(film) else None
    if not dur or dur < CLIP_S: return [], dur
    def clamp(x): return max(0.0, min(float(x), max(0.0, dur - CLIP_S)))
    starts = {"first_minute": clamp(5.0 if dur > 12 else 0.0), "last_minute": clamp(dur - 66.0)}
    row_at, best = None, -1.0
    try:
        from whatifs import comicshots as CS, stagerows as SR
        spans = CS.spans(rows, clock, SR.FPS) if rows and clock and (clock.get("words") or []) else []
        for i, r in enumerate(rows or []):
            a = _row_action(r)
            if a > best: best, row_at = a, (i, spans[i][0] / SR.FPS if i < len(spans) else 0.0)
    except Exception:
        spans = []
    if row_at is not None: starts["most_action"] = clamp(max(0.0, row_at[1] - 1.0))
    else: starts["most_action"] = clamp(max(0.0, dur / 2 - CLIP_S / 2))
    if dur > 20 and any(abs(starts["most_action"] - v) < 2.0 for k, v in starts.items() if k != "most_action"):
        starts["most_action"] = clamp(starts["most_action"] + 12.0)   # the same piece twice proves nothing twice
    return starts, dur


def _triplets(wd_rows, clock, script, stage):
    """Two moments as they were drawn: finished still and plain grey stills from the stage's own paper (free, local; never a paid call), with the row's words."""
    from whatifs import comicstage as CG
    from whatifs import comicshots as CS
    rows = wd_rows or []
    if not rows or not clock or not (clock.get("words") or []): raise ValueError("no stage clock or rows")
    if not any(isinstance(r, dict) and isinstance(r.get("who"), list) for r in rows): raise ValueError("the rows carry no people the stage drew")
    from whatifs import stagerows as SR
    spans = CS.spans(rows, clock, SR.FPS); scenes = CG.scenes(rows)
    def _close(i):
        return 2.0 if str((rows[i].get("camera") or {}).get("size") or "") in ("waist", "face", "eyes", "close") else 0.0
    order = sorted(range(len(rows)), key=lambda i: -(_row_action(rows[i]) + _close(i)))
    lines = script.get("lines") or []
    out = []
    for i in order:
        if len(out) >= TRIPLET_N: break
        k = next((k for k, g in enumerate(scenes) if i in g), None)
        if k is None: continue
        p = CG.paper(rows, clock, k)
        shot = next((s for s in p["shots"] if s.get("row") == i), None)
        if not shot: continue
        frame = CG.out_index(p, int((shot["from"] + shot["to"]) // 2))
        dests = {}
        for tag, more in (("finished", (f"at={frame}",)), ("plain", (f"at={frame}", "plain=1"))):
            tmp = os.path.join(stage, f"_trip{i}_{tag}"); os.makedirs(tmp, exist_ok=True)
            sheet = os.path.join(tmp, "paper.json")
            with open(sheet, "w", encoding="utf-8", newline="\n") as f: json.dump(p, f)
            CG.run_draw(sheet, os.path.join(tmp, "frames"), frame, frame + 1, procs=1, size=(CLIP_W, 720), more=more)
            src = os.path.join(tmp, "frames", f"f{frame:05d}.jpg")
            if not os.path.isfile(src): raise ValueError(f"the stage gave no picture for row {i}")
            dest = os.path.join(stage, "triplets", f"moment{len(out)}_{tag}.jpg"); os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(src, dest); dests[tag] = f"triplets/{os.path.basename(dest)}"
        r = rows[i]; li = int(r.get("line") or 0) if str(r.get("line") or "").isdigit() else 0
        say = (lines[li].get("say") if li < len(lines) and isinstance(lines[li], dict) else "") or ""
        if re.match(r"\s*silence", say, re.I): say = ""
        words = r.get("wants") or say or r.get("words") or r.get("draw") or ""
        out.append({"row": i, "start": round(spans[i][0] / SR.FPS, 2) if i < len(spans) else 0.0, "words": str(words)[:200],
                    "plain": dests["plain"], "finished": dests["finished"]})
    return out


def keep_until(now):
    """The day 24 months from now (29 February falls back to 28 February)."""
    try: return now.replace(year=now.year + 2)
    except ValueError: return now.replace(year=now.year + 2, day=28)


def channel_address():
    """The channel's address as text for the appeal film: cell CHANNEL_URL, else the id in YT_CHANNEL_OURS, else the channel's name alone."""
    url = str(S("CHANNEL_URL") or "").strip()
    if url.lower().startswith(("http://", "https://")): return url
    cid = str(S("YT_CHANNEL_OURS") or "").strip()
    if cid.startswith("UC"): return f"https://www.youtube.com/channel/{cid}"
    from whatifs.core import channel_name
    return channel_name()


def _fetch(pid, what, dest):
    """One kept archive of this film out of Drive into dest; dest/what, or None (named in the manifest, never invented)."""
    from whatifs import publish as PUB
    row = (SF._rows({"id": pid}) or {}).get(what)
    if not row or not row.get("short_id"): return None
    out = os.path.join(dest, str(what).replace("/", "_")); os.makedirs(out, exist_ok=True)
    z = os.path.join(out, "back.zip")
    try:
        PUB.drive_download(row["short_id"], z)
        with zipfile.ZipFile(z) as f: f.extractall(out)
        os.remove(z); return out
    except Exception as e:
        log(f"proof of {pid}: the kept {what} was not fetched ({scrub(e)[:100]})", "WARN", pid); return None


def _when(path):
    try: return iso(dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc))
    except Exception: return ""


def _step_word(name):
    n = name[:-5] if name.endswith(".json") else name
    words = {"spine": "a plot (spine) was written", "choose_spine": "the plots were chosen between, blind",
             "readers": "the readers gave their notes", "strangers": "the strangers looked at the plot",
             "mend": "the plot was mended after the strangers notes", "weak": "the weak windows were written again",
             "shots": "the shot table was written", "reshoot": "a shot was written again"}
    return words.get(n, f"writing step {n} was kept") if n not in ("act1", "act2", "act3") else f"the words for act {n[-1]} were written"


def _stills_from(paths, stage, wd):
    """At most twelve stills, early to final, as small copies (the drawings themselves are never remade)."""
    from PIL import Image
    paths = [p for p in paths if os.path.isfile(p)]
    if not paths: return []
    pick = list(dict.fromkeys(paths[i] for i in ([round(k * (len(paths) - 1) / min(STILLS_MAX, len(paths))) for k in range(min(STILLS_MAX, len(paths)))] if len(paths) > STILLS_MAX else list(range(len(paths))))))
    out = []
    os.makedirs(os.path.join(stage, "stills"), exist_ok=True)
    for n, p in enumerate(pick[:STILLS_MAX]):
        name = f"still{n:02d}_{os.path.basename(p)}"; name = re.sub(r"\.[^.]+$", ".jpg", name); dest = os.path.join(stage, "stills", name)
        try:
            with Image.open(p) as im:
                im = im.convert("RGB"); im.thumbnail((640, 640), Image.LANCZOS); im.save(dest, quality=72)
        except Exception:
            if os.path.getsize(p) > 4 * 1024 * 1024: continue
            shutil.copyfile(p, dest)
        out.append({"file": f"stills/{name}", "source": os.path.basename(p)})
    film = os.path.join(wd, "film.mp4")
    if out and os.path.isfile(film):
        end = _duration(film) or 0.0
        if end > 2:
            dest = os.path.join(stage, "stills", f"still{len(out):02d}_finalframe.jpg")
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{end * 0.8:.3f}", "-i", film, "-frames:v", "1", "-vf", "scale=640:-2", dest], capture_output=True, timeout=120)
            if r.returncode == 0 and os.path.isfile(dest):
                if len(out) >= STILLS_MAX:
                    old = out.pop(); p0 = os.path.join(stage, old["file"])
                    if os.path.isfile(p0): os.remove(p0)
                out.append({"file": f"stills/{os.path.basename(dest)}", "source": "a frame of the finished film"})
    return out


def _duration(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
        return float(r.stdout.strip())
    except Exception:
        return None


def _waveform(wd, voice, stage):
    """The voice waveform as one small picture, from the voice file when it is here, else from the voice timings."""
    from PIL import Image, ImageDraw
    dest = os.path.join(stage, "waveform.png"); im = Image.new("RGB", (1280, 240), (24, 24, 32)); dr = ImageDraw.Draw(im)
    peaks = []
    wav = os.path.join(wd, "voice.wav")
    if os.path.isfile(wav):
        try:
            import numpy as np, soundfile as sf
            x, _r = sf.read(wav, dtype="float32"); x = x if x.ndim == 1 else x.mean(1)
            n = 160; peaks = [float(np.max(np.abs(x[i * len(x) // n:(i + 1) * len(x) // n])) if len(x) else 0.0) for i in range(n)]
        except Exception:
            peaks = []
    if not peaks:
        units = (voice or {}).get("units") or []
        peaks = [min(1.0, len(str(u.get("text") or u.get("words") or "")) / 40.0) for u in units] or [0.2]
    top = max(peaks) if peaks else 0.0
    if top > 0: peaks = [min(1.0, abs(x) / top) for x in peaks]
    step = max(1, 1240 // len(peaks))
    for i, p in enumerate(peaks):
        h = max(3, int(104 * min(1.0, abs(p)))); dr.rectangle([20 + i * step, 120 - h, 22 + i * step, 120 + h], fill=(230, 230, 240))
    im.save(dest); return "waveform.png"


def make(pid, wd=None, now=None):
    """Gather the proof of one finished long film into one zip in the private Drive beside its own files. None while PROOF_ON is off."""
    if not S("PROOF_ON", bool): return None
    from whatifs import publish as PUB
    now = now or now_utc(); wd = wd or os.path.join(WORK, str(pid)); os.makedirs(wd, exist_ok=True)
    st = store(); rows = st.rows("Stories")
    paper_row = next((r for r in rows if r.get("kind") == "comicfilm" and str(r.get("id")) == str(pid)), {})
    paper = _js(paper_row); title = str(paper.get("title") or paper_row.get("title") or pid)
    idea_row = next((r for r in rows if r.get("id") == str(paper.get("idea") or "")), {})
    idea = dict(_js(idea_row), **({"title": idea_row.get("title")} if idea_row.get("title") and "title" not in _js(idea_row) else {}))
    if not idea: idea = {"title": title, "wish": (paper.get("plan") or {}).get("wish") or "", "source": "the film paper on tab Stories"}
    script = _load(os.path.join(wd, "script.json")) or {}
    comic = _load(os.path.join(wd, "comic.json")) or {}
    if not script and "rec" in (SF._rows({"id": pid}) or {}):
        got = _fetch(pid, "rec", tempfile.mkdtemp(prefix="proofrec_"))
        if got: script = _load(os.path.join(got, "script.json")) or script; comic = _load(os.path.join(got, "comic.json")) or comic
    write_dir = os.path.join(wd, "write"); book = {}
    if os.path.isdir(write_dir):
        book = {n: _load(os.path.join(write_dir, n)) for n in sorted(os.listdir(write_dir)) if n.endswith(".json") and not n.endswith(".order.json")}
    if not book and "write" in (SF._rows({"id": pid}) or {}):
        got = _fetch(pid, "write", tempfile.mkdtemp(prefix="proofwrite_"))
        if got:
            src = os.path.join(got, "write")
            for n in sorted(os.listdir(src if os.path.isdir(src) else got)):
                if n.endswith(".json") and not n.endswith(".order.json"): book[n] = _load(os.path.join(src if os.path.isdir(src) else got, n))
    plots, readers, blind, versions = [], [], None, []
    for name, d in sorted(book.items()):
        if d is None: continue
        res = _result(d); when = _when(os.path.join(write_dir, name)) if os.path.isdir(write_dir) and os.path.exists(os.path.join(write_dir, name)) else iso(now)
        versions.append({"file": f"write/{name}", "date": when, "changed": _step_word(name)})
        if "spine" in name and name != "choose_spine.json": plots.append({"file": f"write/{name}", "date": when, "plot": _clean(res)})
        if name.startswith("choose"): blind = _clean(res)
        if any(k in name for k in ("reader", "stranger", "mend")): readers.append({"file": f"write/{name}", "date": when, "notes": _clean(res)})
    if script:
        versions.append({"file": "script.json", "date": _when(os.path.join(wd, "script.json")) or iso(now),
                         "changed": f"the final script after {int(paper.get('rounds') or 0)} mend round(s) and {int(paper.get('again') or 0)} time(s) drawn again"})
    voice = _load(os.path.join(wd, "voice.json")) or {}
    if not voice and os.path.isfile(os.path.join(wd, "voice0.json")): voice = {"units": (_load(os.path.join(wd, "voice0.json")) or {}).get("units") or []}
    prices = {"rows": [], "total_inr": 0.0, "total_usd": 0.0}
    for r in st.rows("Cost_Log"):
        if str(r.get("episode_id") or "") != str(pid): continue
        def num(k):
            try: return float(str(r.get(k) or "0").replace(",", ""))
            except ValueError: return 0.0
        prices["rows"].append({"ts": r.get("ts"), "item": r.get("item"), "provider": r.get("provider"), "units": r.get("units"), "inr": num("inr"), "usd": num("usd")})
        prices["total_inr"] += num("inr"); prices["total_usd"] += num("usd")
    prices["total_inr"] = round(prices["total_inr"], 2); prices["total_usd"] = round(prices["total_usd"], 6)
    picture_rows = _clean(script.get("rows") or comic.get("rows") or [])
    from whatifs import kit3d as KT, paintfilm as PF
    # who really drew it: a painted film's script still says "stage", and a 3D film is neither. The appeal's claim reads the words "own drawing program", which only the stage's films may carry
    drew = "painted" if PF.is_painted(script) or comic.get("drawer") == "painted" else "kit3d" if KT.is_kit(script) or comic.get("drawer") == KT.DRAWER else "stage" if (script.get("drawer") or comic.get("drawer")) == "stage" else "seller"
    staged = drew == "stage"
    drawer = {"stage": "our own drawing program (the stage)", "painted": "an AI picture maker (painted scenes)", "kit3d": "our own 3D drawing tools (the kit)", "seller": "the wide picture seller"}[drew]
    who = {"drawer": drew, "by": drawer, "pictures": [{"file": (p.get("file") or ""), "by": drawer} for p in (script.get("pictures") or [])],
           "painted_covers": list(paper.get("painted_paid") or [])}
    try:
        from whatifs import publicdoor as DOOR
        door = _clean([DOOR.word(pid), DOOR.verdict(pid)[1]])      # the word as written: a covered film is kept as covered, never as a pass the judge did not give (K82)
    except Exception:
        door = None
    checks = {"verdict": _clean(paper.get("verdict")), "door": door, "rounds": int(paper.get("rounds") or 0), "again": int(paper.get("again") or 0),
              "missed": _clean(comic.get("missed")), "faults": _clean(comic.get("faults") or []),
              "mended": (f"{int(paper.get('rounds') or 0)} mend round(s), {int(paper.get('again') or 0)} time(s) drawn again" if paper.get("rounds") or paper.get("again") else "no mend round was needed")}
    missing = []
    if not paper: missing.append("the film paper (no comicfilm row for this film on tab Stories)")
    if not blind: missing.append("the blind choice between the plots (no choose step in the writing book)")
    if not plots: missing.append("the plots before the choice (no spine in the writing book)")
    if not readers: missing.append("the readers notes (no readers step in the writing book)")
    if len(versions) < 2: missing.append("the script versions before the final one (only the final script was kept)")
    if not picture_rows: missing.append("the picture list (no rows in the script or the film record)")
    if not voice: missing.append("the voice orders (no voice record was kept)")
    with tempfile.TemporaryDirectory(prefix="proof_") as stage:
        os.makedirs(os.path.join(stage, "write"), exist_ok=True)
        for name, d in sorted(book.items()):
            if d is not None:
                with open(os.path.join(stage, "write", name), "w", encoding="utf-8", newline="\n") as f: json.dump(_clean(d), f)
        script_path = os.path.join(stage, "script.json")
        with open(script_path, "w", encoding="utf-8", newline="\n") as f: json.dump(_clean(script), f)
        with open(os.path.join(stage, "comic.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(_clean(comic), f)
        imgs = sorted(os.path.join(wd, n) for n in os.listdir(wd) if n.lower().endswith((".png", ".jpg", ".jpeg")) and not n.startswith("cover")) if os.path.isdir(wd) else []
        if not imgs:
            for whatkey in sorted(k for k in (SF._rows({"id": pid}) or {}) if k.startswith("pic-"))[:STILLS_MAX]:
                got = _fetch(pid, whatkey, tempfile.mkdtemp(prefix="proofpic_"))
                if got: imgs += sorted(os.path.join(got, n) for n in os.listdir(got) if n.lower().endswith((".png", ".jpg", ".jpeg")))
        stills = _stills_from(imgs, stage, wd)
        if not stills: missing.append("early stills (no drawn picture file was kept)")
        wave = _waveform(wd, voice, stage) if voice else None
        clock = comic.get("clock") or voice.get("clock") or {}
        stage_rows = comic.get("rows") or script.get("rows") or []
        clip_starts, film_s = _clips(os.path.join(wd, "film.mp4"), stage_rows, clock)
        clips = []
        if clip_starts:
            os.makedirs(os.path.join(stage, "clips"), exist_ok=True)
            for kind, start in clip_starts.items():
                dest = os.path.join(stage, "clips", f"{kind}.mp4")
                if _cut_clip(os.path.join(wd, "film.mp4"), start, dest):
                    clips.append({"file": f"clips/{kind}.mp4", "kind": kind, "start": round(start, 2), "seconds": CLIP_S,
                                  "width": CLIP_W, "motion": _motion_score(dest)})
            if not clips: missing.append("the film pieces (no piece of the finished film could be cut)")
            elif not _has_audio(os.path.join(wd, "film.mp4")):
                missing.append("the sound in the film pieces (the finished film has no sound track)")
        else:
            missing.append("the film pieces (no finished film file was kept)")
        triplets = []
        if staged and stage_rows and (clock.get("words") or []):
            if os.environ.get("WI_FAKE") == "1" and os.environ.get("WI_SMALL") == "1":
                missing.append("the plain grey drawings (not drawn in the practice run)")
            else:
                try:
                    triplets = _triplets(stage_rows, clock, script, stage)
                except Exception as e:
                    log(f"proof of {pid}: the plain grey drawings were not made ({scrub(e)[:120]})", "WARN", pid)
            if not triplets and not any("plain grey" in m for m in missing):
                missing.append("the plain grey drawings (the stage paper of this film could not be drawn again here)")
        else:
            missing.append("the plain grey drawings (a film of our own 3D kit has none: they are the stage's)" if drew == "kit3d" else "the plain grey drawings (this film was not drawn by our own drawing program, or its stage clock was not kept)")
        change = _line_change(book, script)
        if not change: missing.append("one line in its first and last wording (no earlier wording of a line was kept)")
        fmended = _faults_mended(paper, comic)
        if not fmended: missing.append("three faults and what was mended (our check named no fault in this film)")
        try:
            from whatifs import samestory as SAME
            its_own = SAME.proof_lines(pid)      # K80: that every film has its own story
        except Exception as e: its_own = []; log(f"proof of {pid}: how it runs was not read ({scrub(e)[:100]})", "WARN", pid)
        manifest = {"id": str(pid), "its_own_story": its_own, "title": title, "made": iso(now), "keep_until": iso(keep_until(now)),
                    "idea": _clean(idea), "plots": plots, "blind_choice": blind, "readers": readers,
                    "script_versions": versions, "picture_rows": picture_rows, "stills": stills,
                    "clips": clips, "triplets": triplets, "line_change": change, "faults_mended": fmended,
                    "who_drew": _clean(who), "voice_orders": _clean(voice), "waveform": wave,
                    "checks": checks, "prices": prices, "missing": missing}
        with open(os.path.join(stage, "manifest.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(manifest, f)
        root = f"{pid}_proof"; zpath = os.path.join(wd, f"{pid}_proof.zip")
        def build():
            with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
                for dp, _dn, fn in os.walk(stage):
                    for n in fn:
                        full = os.path.join(dp, n); z.write(full, os.path.join(root, os.path.relpath(full, stage)))
            return os.path.getsize(zpath)
        size = build()
        while size > MAX_MB * 1024 * 1024 and (manifest["stills"] or manifest.get("clips") or manifest.get("triplets")):
            if manifest["stills"]:
                gone = manifest["stills"].pop(); p0 = os.path.join(stage, gone["file"])
            elif manifest.get("clips"):
                gone = manifest["clips"].pop(); p0 = os.path.join(stage, gone["file"])
            else:
                gone = manifest["triplets"].pop(); p0 = os.path.join(stage, gone.get("plain") or "")
                p1 = os.path.join(stage, gone.get("finished") or "")
                if os.path.isfile(p1): os.remove(p1)
            if os.path.isfile(p0): os.remove(p0)
            with open(os.path.join(stage, "manifest.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(manifest, f)
            size = build()
        fid, link = PUB.drive_upload(zpath, os.path.basename(zpath))
        summary = {"bytes": size, "keep_until": manifest["keep_until"], "missing": missing, "title": title, "drive_id": str(fid)}
        SPL._row(SF.MADE, f"{pid}|proof", now, short_id=str(fid), json=SPL._js(summary))
        try: os.remove(zpath)
        except OSError: pass
        log(f"proof of {pid}: kept in Drive ({size} bytes, until {manifest['keep_until'][:10]}; missing: {len(missing)})", "INFO", pid)
        return {"ok": True, "id": str(pid), "drive_id": str(fid), "link": link, "bytes": size, "zip": f"{pid}_proof.zip",
                "keep_until": manifest["keep_until"], "missing": missing, "manifest": manifest}


# ------------------------------------------------------------------ the appeal film
def _proof_rows(ids=None):
    rows = [r for r in store().rows("Stories") if r.get("kind") == SF.MADE and str(r.get("id") or "").endswith("|proof") and r.get("short_id")]
    by = {}
    for r in rows: by[str(r["id"])[:-6]] = r
    if ids: return [(str(i), by[str(i)]) for i in ids if str(i) in by]
    newest = sorted(by.items(), key=lambda kv: str(kv[1].get("ts") or ""), reverse=True)[:MAX_FILMS]
    return [(pid, r) for pid, r in sorted(newest, key=lambda kv: str(kv[1].get("ts") or ""))]



AW, AH, TARGET_S = 1920, 1080, 245


def _wrap(dr, text, font, width):
    lines, cur = [], ""
    for w in str(text).split():
        t = f"{cur} {w}".strip()
        if cur and dr.textlength(t, font=font) > width: lines.append(cur); cur = w
        else: cur = t
    if cur: lines.append(cur)
    return lines


def _plain_words(s, limit=170):
    """Plain words only: no JSON braces or quote marks, no doubled spaces, cut at a sentence end inside the limit."""
    s = re.sub(r"[{}\[\]\"`\\]", " ", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip(" -")
    if len(s) > limit:
        cut = s.rfind(". ", 0, limit)
        s = s[:cut + 1] if cut > 40 else s[:limit].rsplit(" ", 1)[0]
        if s and not s.endswith("."): s += "."
    return s.strip()


def _find_text(d, keys, depth=0):
    if depth > 4: return ""
    if isinstance(d, dict):
        for k in keys:
            v = d.get(k)
            if isinstance(v, str) and len(v.strip()) >= 12: return v.strip()
        for v in d.values():
            got = _find_text(v, keys, depth + 1)
            if got: return got
    elif isinstance(d, (list, tuple)):
        for v in d:
            got = _find_text(v, keys, depth + 1)
            if got: return got
    return ""


def _plot_sentence(entry, idea=None):
    plot = (entry or {}).get("plot") if isinstance(entry, dict) else entry
    got = _find_text(plot, ("logline", "premise", "pitch", "summary", "hook", "wish", "title", "engine", "beat", "text"))
    if not got and idea: got = _find_text(idea, ("wish", "logline", "premise", "pitch", "title"))
    return _plain_words(got)


def _blind_why(blind):
    if not isinstance(blind, dict): return "", None
    won = blind.get("won")
    winner = None
    try: winner = int(won) - 1
    except (TypeError, ValueError): winner = None
    for r in blind.get("reads") or []:
        if not isinstance(r, dict): continue
        why = r.get("why")
        if isinstance(why, dict) and str(won) in why: return _plain_words(str(why[str(won)]), 140), winner
        if isinstance(why, str) and why.strip(): return _plain_words(why, 140), winner
    return _plain_words(str(blind.get("why") or ""), 140), winner


def _caption_bar(dr, caption, y0=AH - 190):
    from whatifs import media as MED
    f = MED.font(42, bold=False); lines = _wrap(dr, caption, f, AW - 120)[:3]
    h = 36 + 54 * len(lines)
    dr.rounded_rectangle([36, y0 - h + 150, AW - 36, y0 + 150], 18, fill=(0, 0, 0))
    y = y0 - h + 172
    for wl in lines:
        dr.text((64, y), wl, font=f, fill=(255, 255, 255)); y += 54
    return y0 + 150


def _card(path, title, panels, caption, body=(), ph=None):
    """One appeal card at 1920x1080: a gold title, picture panels side by side with their labels, body lines, and the caption in large words at the foot."""
    from PIL import Image, ImageDraw
    from whatifs import media as MED
    im = Image.new("RGB", (AW, AH), (22, 24, 38)); dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, AW, 10], fill=(212, 164, 55))
    if title:
        f = MED.font(66)
        for wl in _wrap(dr, title, f, AW - 120)[:2]: dr.text((60, 34), wl, font=f, fill=(255, 225, 150))
    if ph is None: ph = 400 if any(pp[2] for pp in panels) else 540
    y_used = 150 + ph + 24
    if panels:
        n = len(panels); gap = 36; total_w = AW - 120 - gap * (n - 1); pw = total_w // n
        top = 150
        for i, (img, label, text) in enumerate(panels):
            x0 = 60 + i * (pw + gap); x1 = x0 + pw
            dr.rounded_rectangle([x0 - 4, top - 4, x1 + 4, top + ph + 4], 12, outline=(120, 124, 150), width=3)
            if img and os.path.isfile(img) and "waveform" in str(img):
                with Image.open(img) as s:
                    s = s.convert("RGB"); s.thumbnail((pw, ph), Image.LANCZOS)
                    im.paste(s, (x0 + (pw - s.width) // 2, top + (ph - s.height) // 2))
            elif img and os.path.isfile(img):
                with Image.open(img) as s:
                    s = s.convert("RGB")
                    k = max(pw / s.width, ph / s.height)
                    s = s.resize((round(s.width * k), round(s.height * k)), Image.LANCZOS)
                    box = ((s.width - pw) // 2, (s.height - ph) // 2, (s.width + pw) // 2, (s.height + ph) // 2)
                    im.paste(s.crop(box), (x0, top))
            else:
                dr.rectangle([x0, top, x1, top + ph], fill=(44, 46, 64))
            if label:
                y = top + ph + 14
                for wl in _wrap(dr, label, MED.font(36, bold=False), pw - 16)[:2]: dr.text((x0 + 8, y), wl, font=MED.font(36, bold=False), fill=(255, 225, 150)); y += 44
            if text and (not img or not os.path.isfile(img)):
                f = MED.font(40, bold=False); y = top + 28
                for wl in _wrap(dr, text, f, pw - 48)[:8]: dr.text((x0 + 24, y), wl, font=f, fill=(235, 235, 245)); y += 52
            elif text:
                f = MED.font(38, bold=False); y = top + ph + 16 + (88 if label else 0)
                for wl in _wrap(dr, text, f, pw - 16)[:3]: dr.text((x0 + 8, y), wl, font=f, fill=(235, 235, 245)); y += 48
                y_used = max(y_used, y)
            elif label:
                y_used = max(y_used, top + ph + 102)
    y = y_used if panels else 170
    for line in body:
        f = MED.font(44, bold=False)
        for wl in _wrap(dr, line, f, AW - 120)[:3]: dr.text((60, y), wl, font=f, fill=(240, 240, 245)); y += 56
        y += 12
    _caption_bar(dr, caption)
    im.save(path); return path


def _overlay_png(path, top_lines, caption, banner=False):
    """A clear picture with large words over a moving piece: gold lines at the top (one dark banner across the width when banner), the caption bar at the foot."""
    from PIL import Image, ImageDraw
    from whatifs import media as MED
    im = Image.new("RGBA", (AW, AH), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    if banner and top_lines:
        dr.rectangle([0, 0, AW, 252], fill=(8, 9, 16, 218))
        dr.rectangle([0, 252, AW, 262], fill=(212, 164, 55, 255))
    y = 44
    for text, size, colour in top_lines:
        f = MED.font(size)
        for wl in _wrap(dr, text, f, AW - 160)[:3]:
            w = dr.textlength(wl, font=f)
            if not banner: dr.rounded_rectangle([(AW - w) // 2 - 18, y - 8, (AW + w) // 2 + 18, y + size + 14], 14, fill=(0, 0, 0, 165))
            dr.text(((AW - w) // 2, y), wl, font=f, fill=colour); y += size + 26
    f = MED.font(38, bold=False); lines = _wrap(dr, caption, f, AW - 120)[:3]; h = 34 + 48 * len(lines)
    y0 = AH - 40 - h
    dr.rounded_rectangle([36, y0, AW - 36, y0 + h], 18, fill=(0, 0, 0, 200))
    y = y0 + 16
    for wl in lines: dr.text((64, y), wl, font=f, fill=(255, 255, 255)); y += 54
    im.save(path); return path


def _seg_card(img, out, dur, wav=None):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", img, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    if wav and os.path.isfile(wav): cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", img, "-i", wav]
    cmd += ["-t", f"{dur}", "-vf", f"scale={AW}:{AH},fade=t=in:st=0:d=0.4,fade=t=out:st={max(0.0, dur - 0.4):.2f}:d=0.4,format=yuv420p", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "20", "-r", "25", "-c:a", "aac", "-ac", "2", "-ar", "44100", "-shortest", out]
    r = subprocess.run(cmd, capture_output=True, timeout=600)
    if r.returncode: raise RuntimeError(f"appeal card segment failed: {r.stderr.decode('utf-8', 'ignore')[-300:]}")


def _seg_clip(clip, out, dur, overlay=None, wav=None):
    """One moving piece at 1920x1080 with its sound (ducked under the spoken voice when there is one), a clear overlay picture over it, cut or looped to dur seconds."""
    base = f"[0:v]scale={AW}:{AH}:force_original_aspect_ratio=increase,crop={AW}:{AH},fps=25,format=yuv420p"
    aud = _has_audio(clip)
    extra, ai = [], 2 if overlay else 1
    if overlay: extra += ["-loop", "1", "-i", overlay]
    if wav and os.path.isfile(wav): extra += ["-i", wav]
    elif not aud: extra += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    vid = base + "[vbase];[{}:v]format=rgba,scale={}:{}[ov];[vbase][ov]overlay=0:0[vout]".format(1, AW, AH) if overlay else base + "[vout]"
    if wav and os.path.isfile(wav) and aud:
        au = f"[0:a]volume=0.22,apad[ca];[{ai}:a]volume=1.0,apad[va];[ca][va]amix=inputs=2:duration=first:normalize=0[aout]"
    elif wav and os.path.isfile(wav):
        au = f"[{ai}:a]apad[aout]"
    elif aud:
        au = "[0:a]apad[aout]"
    else:
        au = f"[{ai}:a]apad[aout]"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", clip] + extra + ["-filter_complex", vid + ";" + au, "-map", "[vout]", "-map", "[aout]", "-t", f"{dur}", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-ac", "2", "-ar", "44100", "-shortest", out]
    r = subprocess.run(cmd, capture_output=True, timeout=600)
    if r.returncode: raise RuntimeError(f"appeal clip segment failed: {r.stderr.decode('utf-8', 'ignore')[-400:]}")
    if wav and os.path.isfile(wav):
        try:
            from whatifs import voiceheard as VH
            VH.duck_media(out, wav)      # the clip's own sound under the voice to VOICE_OVER_DB, as in every film
        except Exception as e: log(f"an appeal segment's clip sound could not be ducked under its voice ({scrub(e)[:120]})", "WARN")


def _fit(durs):
    """Segment seconds stretched or squeezed to the target length, none under five seconds."""
    if not durs: return []
    total = sum(durs); f = TARGET_S / total if total else 1.0
    out = [max(5.0, d * f) for d in durs]
    while sum(out) > 268:
        i = max(range(len(out)), key=lambda k: out[k])
        if out[i] <= 6.0: break
        out[i] -= 1.0
    while sum(out) < 205:
        i = max(range(len(out)), key=lambda k: durs[k])
        out[i] += 2.0
    return [round(x, 2) for x in out]


def _speak(sentences, wd_seg):
    """The appeal's spoken voice through the long films narrator order (comicfilm.speak), under the money door (governor): None when there is no room or no voice."""
    words = sum(len(str(s).split()) for s in sentences)
    if not words: return None
    try:
        from whatifs import comicfilm as CF, governor as G
        est = CF.voice_inr(words / 2.5)
        ok, why = G.extras_allowed(est, ref="appeal")
        if not ok:
            log(f"appeal film: no spoken voice, the money door says: {why}", "WARN"); return None
        os.makedirs(wd_seg, exist_ok=True)
        p = {"id": "appeal", "title": "Appeal film", "step": "voice", "flags": {}}
        CF.speak(p, [{"say": str(s), "who": ""} for s in sentences], wd_seg)
        wav = os.path.join(wd_seg, "voice.wav")
        return wav if os.path.isfile(wav) else None
    except Exception as e:
        log(f"appeal film: no spoken voice ({scrub(e)[:120]})", "WARN"); return None


def appeal(ids=None, wd=None, now=None, voice=False):
    """The appeal film, 200 to 270 seconds at 1920x1080, from the proofs of up to five films: moving pieces wherever a proof has one, plain words from the proofs only, captions always (an .srt beside it and large words in the picture); a spoken voice only when voice=True asks for it through the narrator order and the money door; kept in Drive and never sent anywhere."""
    from whatifs import publish as PUB
    from whatifs.core import channel_name
    now = now or now_utc(); found = _proof_rows(ids)
    if not found: raise ValueError("no saved proof to make the appeal film from")
    wd = wd or os.path.join(WORK, "appeal"); os.makedirs(wd, exist_ok=True)
    addr = channel_address(); cname = channel_name()
    films = []
    td = os.path.join(wd, "proofs"); os.makedirs(td, exist_ok=True)
    if True:
        for pid, row in found:
            dest = os.path.join(td, pid.replace("/", "_")); os.makedirs(dest, exist_ok=True)
            PUB.drive_download(row["short_id"], os.path.join(dest, "proof.zip"))
            with zipfile.ZipFile(os.path.join(dest, "proof.zip")) as z: z.extractall(dest)
            man_p = next((os.path.join(dp, n) for dp, _dn, fn in os.walk(dest) for n in fn if n == "manifest.json"), None)
            man = _load(man_p) if man_p else {}
            base = os.path.dirname(man_p or dest)
            keep = lambda rel: os.path.join(base, str(rel or "")) if rel and os.path.isfile(os.path.join(base, str(rel))) else None
            clips = []
            for c in man.get("clips") or []:
                pth = keep(c.get("file"))
                if pth: clips.append(dict(c, path=pth))
            trips = []
            for t in man.get("triplets") or []:
                trips.append(dict(t, plain_path=keep(t.get("plain")), finished_path=keep(t.get("finished"))))
            trips = [t for t in trips if t.get("plain_path") and t.get("finished_path")]
            stills = [keep(s.get("file")) for s in (man.get("stills") or [])]
            films.append({"id": pid, "man": man, "base": base, "stills": [s for s in stills if s], "clips": clips, "triplets": trips})
    def strongest():
        best, key = None, -1.0
        for f in films:
            for c in f["clips"]:
                if float(c.get("motion") or 0) > key: best, key = (f, c), float(c.get("motion") or 0)
        return best
    def a_clip(f, kind=None, near=None):
        cs = f["clips"] if f else []
        if kind:
            got = [c for c in cs if c.get("kind") == kind]
            if got: return got[0]
        if near is not None and cs:
            inside = [c for c in cs if float(c.get("start") or 0) <= near < float(c.get("start") or 0) + float(c.get("seconds") or CLIP_S)]
            if inside: return inside[0]
        return max(cs, key=lambda c: float(c.get("motion") or 0)) if cs else None
    shots = []  # {kind, dur, caption, spoken, make(wav)->path}
    def add(kind, dur, caption, spoken, make):
        shots.append({"kind": kind, "dur": dur, "caption": caption, "spoken": spoken, "make": make})
    # 1: the strongest moving piece at once, then the channel name and address in large letters
    cap1 = f"{addr} This is our channel. Here is how we make our films."
    st = strongest()
    if st:
        f0, c0 = st
        def make_open(wav=None, wd=wd, c=c0):
            ov = _overlay_png(os.path.join(wd, "open_overlay.png"),
                              [(cname, 104, (255, 225, 150)), (addr, 64, (255, 255, 255))], cap1, banner=True)
            return (ov, wav)
        add("open_moving", 15.0, cap1, [cap1], ("clip", c0["path"], make_open))
    else:
        still0 = next((s for f in films for s in f["stills"]), None)
        def make_open_card(wav=None, still0=still0):
            pth = os.path.join(wd, "open_card.png")
            return _card(pth, cname, [(still0, "", "")] if still0 else [], cap1, body=[addr])
        add("open", 15.0, cap1, [cap1], ("card", None, lambda wav: make_open_card(wav)))
    # 2: the titles and one picture of up to five films side by side
    grid = [(f["stills"][0], _plain_words(f["man"].get("title") or f["id"], 60), "") for f in films if f["stills"]]
    if grid:
        cap2 = "Every film tells one story of our own."
        def make_grid(wav=None, grid=grid):
            return _card(os.path.join(wd, "films_grid.png"), "Our films", grid, cap2,
                         body=["Different stories, different places, different endings."])
        add("films_side_by_side", 30.0, cap2, [cap2], ("card", None, lambda wav: make_grid(wav)))
    # 3: two plots, one blind choice
    for f in films:
        man = f["man"]; plots = [_plot_sentence(p, man.get("idea")) for p in (man.get("plots") or [])]
        plots = [p for p in plots if p]
        if len(plots) < 2 or not man.get("blind_choice"): continue
        why, winner = _blind_why(man.get("blind_choice"))
        cap3 = CAP3
        panels = [(f["stills"][0] if f["stills"] else None, "First story" + (" - this one won" if winner == 0 else " - this one lost" if winner == 1 else ""), plots[0]),
                  (f["stills"][-1] if f["stills"] else None, "Second story" + (" - this one won" if winner == 1 else " - this one lost" if winner == 0 else ""), plots[1])]
        def make_plots(wav=None, panels=panels, cap3=cap3, f=f):
            return _card(os.path.join(wd, f"{f['id']}_plots.png"), "Two stories, one choice", panels, cap3)
        add("blind_choice", 40.0, cap3, [cap3], ("card", None, lambda wav: make_plots(wav)))
        break
    # 4: first wording against last wording of one line, the changed words marked
    for f in films:
        ch = f["man"].get("line_change") or {}
        if not ch.get("first") or not ch.get("last"): continue
        cap4 = "First wording against last wording of one line."
        def make_change(wav=None, ch=ch, cap4=cap4, f=f):
            from PIL import Image, ImageDraw
            from whatifs import media as MED
            import difflib
            im = Image.new("RGB", (AW, AH), (22, 24, 38)); dr = ImageDraw.Draw(im)
            f1 = MED.font(66); dr.text((60, 34), "One line, written twice", font=f1, fill=(255, 225, 150))
            a, b = str(ch.get("first") or "").split(), str(ch.get("last") or "").split()
            ops = difflib.SequenceMatcher(None, a, b).get_opcodes()
            keep_b, keep_a = set(), set()
            for tag, i1, i2, j1, j2 in ops:
                if tag == "equal": keep_b.update(range(j1, j2)); keep_a.update(range(i1, i2))
            still = f["stills"][0] if f["stills"] else None
            tw = AW - 760 if still else AW - 120
            if still and os.path.isfile(still):
                with Image.open(still) as s0:
                    s0 = s0.convert("RGB"); k = max(640 / s0.width, 620 / s0.height)
                    s0 = s0.resize((round(s0.width * k), round(s0.height * k)), Image.LANCZOS)
                    bx = ((s0.width - 640) // 2, (s0.height - 620) // 2, (s0.width + 640) // 2, (s0.height + 620) // 2)
                    im.paste(s0.crop(bx), (AW - 700, 170))
                dr.rounded_rectangle([AW - 704, 166, AW - 56, 794], 12, outline=(120, 124, 150), width=3)
            f2 = MED.font(52, bold=False); y = 210
            dr.text((60, y), "First wording:", font=MED.font(44), fill=(170, 174, 196)); y += 68
            cut_lines, cur = [[]], []
            for j, w in enumerate(a):
                if dr.textlength(" ".join([x[0] for x in cur] + [w]), font=f2) > tw - 20 and cur: cut_lines.append([]); cur = []
                cur.append((w, j in keep_a))
            if cur and not cut_lines[-1]: cut_lines[-1] = cur
            elif cur: cut_lines.append(cur)
            for ln in cut_lines[:3]:
                x = 60
                for w, same in ln:
                    dr.text((x, y), w, font=f2, fill=(180, 184, 200) if same else (255, 196, 64))
                    if not same: dr.rectangle([x - 2, y + 62, x + dr.textlength(w, font=f2) + 2, y + 68], fill=(255, 196, 64))
                    x += dr.textlength(w + " ", font=f2)
                y += 66
            y += 44; dr.text((60, y), "Last wording:", font=MED.font(44), fill=(255, 225, 150)); y += 68
            x, words_lines = 60, [[]]
            for j, w in enumerate(b):
                if dr.textlength(" ".join([x[0] for x in words_lines[-1]] + [w]), font=f2) > tw - 20 and words_lines[-1]: words_lines.append([])
                words_lines[-1].append((w, j in keep_b))
            for ln in words_lines[:4]:
                x = 60
                for w, same in ln:
                    col = (240, 240, 245) if same else (255, 196, 64)
                    dr.text((x, y), w, font=f2, fill=col)
                    if not same: dr.rectangle([x - 2, y + 62, x + dr.textlength(w, font=f2) + 2, y + 68], fill=(255, 196, 64))
                    x += dr.textlength(w + " ", font=f2)
                y += 66
            _caption_bar(dr, cap4); im.save(os.path.join(wd, f"{f['id']}_line.png")); return os.path.join(wd, f"{f['id']}_line.png")
        add("line_change", 35.0, cap4, [cap4], ("card", None, lambda wav: make_change(wav)))
        break
    # 5: row, plain drawing, finished picture, then the same moment moving; twice
    for f in films:
        who = f["man"].get("who_drew") or {}
        if not (who.get("drawer") == "stage" or "own drawing program" in str(who.get("by") or "")): continue
        cap5 = "Our people and places are designed by us and drawn by our own drawing program."
        for n, t in enumerate(f["triplets"][:TRIPLET_N]):
            panels = [(None, "The row, in words", _plain_words(t.get("words"), 240)),
                      (t.get("plain_path"), "The plain drawing", ""),
                      (t.get("finished_path"), "The finished picture", "")]
            def make_trip(wav=None, panels=panels, cap5=cap5, f=f, n=n):
                return _card(os.path.join(wd, f"{f['id']}_trip{n}.png"), "From words to a picture", panels, cap5)
            add(f"triplet_{n}", 14.0, cap5, [cap5] if n == 0 else [], ("card", None, lambda wav: make_trip(wav)))
            c = a_clip(f, near=float(t.get("start") or 0))
            if c:
                def make_trip_clip(wav=None, c=c, cap5=cap5):
                    ov = _overlay_png(os.path.join(wd, f"trip_overlay_{c['kind']}.png"), [], cap5)
                    return (ov, wav)
                add(f"triplet_moving_{n}", 10.0, cap5, [], ("clip", c["path"], make_trip_clip))
        break
    # 6: the voice, as words, its wave, and the piece with its sound
    for f in films:
        units = ((f["man"].get("voice_orders") or {}).get("units") or [])
        line = ""
        for u in units:
            if isinstance(u, dict) and u.get("text"): line = str(u["text"]); break
            if isinstance(u, dict) and u.get("words"): line = " ".join(str(w.get("w") or "") for w in u["words"] if isinstance(w, dict)); break
        if not line.strip(): continue
        cap6 = "We make the voice line by line, then lay it over the picture."
        wave_p = None
        if f["man"].get("waveform") and os.path.isfile(os.path.join(f["base"], str(f["man"]["waveform"]))): wave_p = os.path.join(f["base"], str(f["man"]["waveform"]))
        still_v = f["stills"][0] if f["stills"] else None
        def make_voice(wav=None, line=line, wave_p=wave_p, still_v=still_v, cap6=cap6, f=f):
            panels = [(still_v, "The line, as words", _plain_words(line, 240))]
            if wave_p: panels.append((wave_p, "Its wave", ""))
            return _card(os.path.join(wd, f"{f['id']}_voice.png"), "The voice", panels, cap6)
        add("voice_card", 18.0, cap6, [cap6], ("card", None, lambda wav: make_voice(wav)))
        c = a_clip(f, kind="most_action") or a_clip(f)
        if c:
            def make_vpiece(wav=None, c=c, cap6=cap6):
                ov = _overlay_png(os.path.join(wd, f"voice_overlay_{c['kind']}.png"), [], cap6)
                return (ov, wav)
            add("voice_piece", 12.0, cap6, [], ("clip", c["path"], make_vpiece))
        break
    # 7: three faults and what we mended
    for f in films:
        fm = [x for x in (f["man"].get("faults_mended") or []) if x.get("fault")][:3]
        if not fm: continue
        cap7 = "Before a film goes up we check it ourselves."
        body = [f"Fault: {_plain_words(x.get('fault'), 120)} Mended: {_plain_words(x.get('mended') or 'mended and drawn again', 120)}" for x in fm]
        def make_faults(wav=None, body=body, cap7=cap7, f=f):
            return _card(os.path.join(wd, f"{f['id']}_faults.png"), "Checked before it goes up", [(s, "", "") for s in f["stills"][:1]], cap7, body=body, ph=300)
        add("checks", 30.0, cap7, [cap7], ("card", None, lambda wav: make_faults(wav)))
        break
    # 8: YouTube monetization policies held against the channel, each with a picture
    evident = [f for f in films if (f["man"].get("plots") or f["man"].get("picture_rows"))]
    if evident:
        cap8 = ("Inauthentic and repeated content: every film has its own story, places and ending. "
                "Reused content: no footage, picture or story of another channel is in our films. "
                "We use AI tools to help us write, speak and paint. The stories, the characters, the rules and the checks are ours.")
        pic_l = next((f["stills"][0] for f in evident if f["stills"]), None)
        pic_r = next((f["stills"][-1] for f in evident if f["stills"]), None) or pic_l
        def make_pol(wav=None, pic_l=pic_l, pic_r=pic_r, cap8=cap8):
            return _card(os.path.join(wd, "policies.png"), "How we follow the rules",
                         [(pic_l, "Inauthentic and repeated content", "Every film has its own story, places and ending."),
                          (pic_r, "Reused content", "No footage, picture or story of another channel is in our films.")],
                         cap8, body=["We use AI tools to help us write, speak and paint. The stories, the characters, the rules and the checks are ours."], ph=380)
        add("policies", 30.0, cap8, [cap8], ("card", None, lambda wav: make_pol(wav)))
    # 9: the address once more
    cap9 = f"{addr} This is our channel."
    def make_close(wav=None):
        from PIL import Image, ImageDraw
        from whatifs import media as MED
        im = Image.new("RGB", (AW, AH), (22, 24, 38)); dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, AW, 10], fill=(212, 164, 55))
        y = 330
        for text, size, colour in ((cname, 118, (255, 225, 150)), (addr, 62, (255, 255, 255)), ("This is our channel.", 54, (200, 204, 224))):
            f = MED.font(size)
            for wl in _wrap(dr, text, f, AW - 160)[:2]:
                w = dr.textlength(wl, font=f); dr.text(((AW - w) // 2, y), wl, font=f, fill=colour); y += size + 34
        _caption_bar(dr, cap9); im.save(os.path.join(wd, "close.png")); return os.path.join(wd, "close.png")
    add("close", 12.0, cap9, [cap9], ("card", None, lambda wav: make_close(wav)))
    for s, d in zip(shots, _fit([s["dur"] for s in shots])): s["dur"] = d
    spoken_words = 0
    for s in shots:
        keep_s = []
        for sent in s["spoken"]:
            w = len(str(sent).split())
            if spoken_words + w <= 450: keep_s.append(sent); spoken_words += w
        s["spoken"] = keep_s
    parts, plan, at = [], [], 0.0; made_words = 0
    for i, s in enumerate(shots):
        wav = None
        if voice and s["spoken"]:
            wav = _speak(s["spoken"], os.path.join(wd, f"voice_seg{i}"))
            if wav: made_words += sum(len(str(x).split()) for x in s["spoken"])
        kind_spec = s["make"]
        out = os.path.join(wd, f"seg{i:03d}.mp4")
        if kind_spec[0] == "clip":
            ov, w2 = kind_spec[2](wav)
            _seg_clip(kind_spec[1], out, s["dur"], overlay=ov, wav=w2)
        else:
            _seg_card(kind_spec[2](wav), out, s["dur"], wav=wav)
        parts.append(out)
        plan.append({"kind": s["kind"], "caption": s["caption"], "start": round(at, 1), "end": round(at + s["dur"], 1), "seconds": round(s["dur"], 1)}); at += s["dur"]
    lst = os.path.join(wd, "concat.txt")
    with open(lst, "w", encoding="utf-8", newline="\n") as fl:
        for p in parts: fl.write(f"file '{p}'\n")
    final = os.path.join(wd, "appeal_film.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", final], capture_output=True, timeout=1200)
    if r.returncode:   # the pieces did not all share one shape: code them together once
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ac", "2", "-ar", "44100", "-movflags", "+faststart", final], capture_output=True, timeout=1200)
    if r.returncode: raise RuntimeError(f"appeal film failed: {r.stderr.decode('utf-8', 'ignore')[-300:]}")
    def ts(x):
        h, m, sec = int(x // 3600), int(x % 3600 // 60), int(round(x % 60)); return f"{h:02d}:{m:02d}:{sec:02d},000"
    srt = os.path.join(wd, "appeal_film.srt")
    with open(srt, "w", encoding="utf-8", newline="\n") as fl:
        for i, s in enumerate(plan, 1): fl.write(f"{i}\n{ts(s['start'])} --> {ts(s['end'])}\n{s['caption']}\n\n")
    name = f"appeal_film_{now:%Y%m%d%H%M}.mp4"; fid, link = PUB.drive_upload(final, name)
    PUB.drive_upload(srt, name[:-4] + ".srt")
    secs = _duration(final) or round(at, 1)
    set_setting("APPEAL_FILM", json.dumps({"link": link, "drive_id": str(fid), "at": iso(now), "films": [f["id"] for f in films],
                                           "seconds": round(secs, 1), "file": name, "voice": bool(made_words)}))
    log(f"appeal film made from {len(films)} proof(s): {secs:.0f} s in Drive, never sent", "INFO")
    return {"ok": True, "path": final, "link": link, "drive_id": str(fid), "seconds": float(secs), "films": [f["id"] for f in films],
            "voice": ({"words": made_words} if made_words else None), "audio": "voice" if made_words else "captions",
            "segments": plan}
