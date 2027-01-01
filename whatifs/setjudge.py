"""The judge of a set's long film: code first (Rs 0), then two looks at its opening, its joins and its last minute that only name faults; proven on planted copies before such a film may pass. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
# A SET is one long wide film planned together with its 5 or 6 Shorts (whatifs/setplan.py). The film is a row of tab Specials of kind "setfilm"; its shot list lies in the row's column line_map:
# {"shots": [[from s, to s, "3.7" = beat 7 of Short 3 shows this moment too | "" = new, the number of its picture], ...], "chapters": [[s, name], ...]}. The film judge of the Shorts (filmjudge.py) hands a film of this kind to
# verdict() here and is itself not changed; the word "long" stays out of publicdoor.JUDGED_KINDS, so the ordinary long video, the monthly compilation and Case Files stay shut (tests/test_set_judge.py
# asks each road). WHAT IT IS: it stops broken films. It says nothing about whether a film will be watched, and every text of it that he can read says so (SAYS).
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
from whatifs.core import S, log, now_utc, parse_iso, scrub, set_setting, store, cost_mark
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

KIND = "setfilm"
FEATURE, EP = "set_judge_proof", "JUDGE-setfilm"      # the proof's row on tab Feature_Ledger (stage public_door): a name of its own, so the Shorts' door never reads it
SAYS = "this check stops broken films, it says nothing about hits"
SIZE = "1920x1080"
CHAPTER_S = 10.0                                       # YouTube's own rule for chapters: the first at 0:00, each ten seconds or longer
BAR_SHARE, BAR_DARK, BAR_EDGE = 0.05, 20, 40           # a bar: both edges at least this share of the frame, no pixel over BAR_DARK, and right beside it at least half of the line over BAR_EDGE (a straight edge)
NEW_S = 30.0                                           # so long, at most, without a picture that was not there before: asked of the shot list and of the file itself, never of a look
AGAIN_S, AGAIN_D = 5, 1.5                              # a second of the film is one seen before when a frame at least so many seconds earlier is the same within so many grey steps
OPEN_S, SIDE_S, LAST_S, GREY_S = 45.0, 8.0, 60.0, 1.0  # what a look is shown: the opening, so much on both sides of every join between two parts, the last minute; a plain grey second between two pieces
ROWS = {      # what each look is asked, one word each, and only about the seconds it is shown; a film passes on a settled yes on every row
    "words_match": "yes|no (in every piece: do the pictures show what the voice tells at that very moment; no = they run late or early, or show something else)",
    "same_people": "yes|no (does every person look the same in all pieces: face, hair, clothes, build)",
    "drawn_ok": "yes|no (is it drawn without errors: no melted or doubled face or hand, no garbled letters, nothing that changes shape by mistake)",
    "voice_ok": "yes|no (do the voices sound like people, clear and natural)",
    "joins_ok": "yes|no (in the middle of each piece between the first and the last, one part of the story goes over into the next: does it go on without a cut word, a jump in the sound, or somebody who is there for no reason)",
    "answered": "yes|no (is this question answered in the last piece: {asked})",
    "ends_whole": "yes|no (does the last piece come to the end of the story; no = it stops in the middle of a sentence, a scene or the music)"}
PROVEN_ON = ("words_match", "ends_whole")              # the rows a planted copy touches: only these are asked in the proof
LATE_S, CUT_S = 20.0, 25.0                             # the plants: every picture this much late | the film stops in the middle of what is said, about this long before its end
BASE_S, BASE_FILMS = 150.0, 4                          # the proof's film: finished Shorts one after another, until it is at least this long, so many at the most
PROOF_TRIES, PROOF_REST_H = 2, 24.0                      # a proof that could not look is tried so many times a version, once a day
PROOF_MOST_INR = 80.0                                  # the hard stop of all tries of one version together, held before every look: six looks and three third looks at their usual price, and the dearest one more look
COPY_MIB = 14.0                                        # the copy a look gets, picture and sound: under what goes inline in one request (models.INLINE_MAX less the third that base64 adds)
COPY = (640, 8)                                        # its longer side and its frames a second (Google reads one frame a second)

def on(): return S("SET_ON", bool)

def question(rows, asked=""):
    form = ", ".join(f'"{k}": "' + ROWS[k].replace("{asked}", asked or "the one it opens with") + '"' for k in rows)
    return ("You are a stranger who watches PIECES of ONE film, with their sound: the first piece is its opening, the last one is its end, and a plain grey second without a sound stands between two pieces (that second is no fault). "
            "Say only what you saw and heard in these pieces. Answer ONLY with this JSON: {" + form + ', "why": "<one sentence: the first fault, with its minute and second; none = none>"}')

def version():
    """What the looks' proof is good for: the questions, the model and its room, the pieces it is shown and the plants. The Shorts' judge has its own (filmjudge.version)."""
    from whatifs import filmjudge as FJ
    body = json.dumps([ROWS, question(ROWS), PROVEN_ON, LATE_S, CUT_S, OPEN_S, SIDE_S, LAST_S, GREY_S, COPY, COPY_MIB, FJ.SYSTEM, FJ.LOOK_ROLE, FJ._model(), FJ.ANSWER_TOK, FJ.THINK_TOK], sort_keys=True)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]


# ------------------------------------------------------------------ the code half: Rs 0, first
def record(row):
    try: r = json.loads(str(row.get("line_map") or "{}")); return r if isinstance(r, dict) else {}
    except ValueError: return {}

def share_new(shots, seconds):
    """How much of the film the Shorts do not own, by its shot list."""
    return sum(s[1] - s[0] for s in shots if not s[2]) / seconds if seconds > 0 else 0.0

def nothing_new(shots):
    """The longest stretch, in seconds, in which no picture comes that was not there before, by the shot list."""
    seen, last, most = set(), 0.0, 0.0
    for a, _b, _f, pic in shots:
        if pic not in seen: seen.add(pic); most = max(most, a - last); last = a
    return max(most, shots[-1][1] - last) if shots else 0.0

def seen_before(path):
    """The longest stretch of the file, in seconds, whose every second looks like an earlier one: a part that is played a second time."""
    import numpy as np
    w, h = 32, 18; raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"fps=1,scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=900).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, w * h).astype(np.float32); most = run = 0
    for i in range(len(f)):
        run = run + 1 if i >= AGAIN_S and np.abs(f[:i - AGAIN_S + 1] - f[i]).mean(axis=1).min() < AGAIN_D else 0; most = max(most, run)
    return most

def openings(shots):
    """The set's films each have an opening of their own: the long film does not start on a Short's first shot, and none of them comes back twice inside it."""
    firsts = [str(x[2]).split(".")[0] for i, x in enumerate(shots) if re.fullmatch(r"\d+\.1", str(x[2])) and (not i or shots[i - 1][2] != x[2])]; out = []      # shots of one moment that follow each other are one time
    if shots and re.fullmatch(r"\d+\.1", str(shots[0][2])): out.append(f"opening: the film opens on the opening of Short {firsts[0]}")
    return out + [f"opening: the opening of Short {k} is shown {firsts.count(k)} times" for k in sorted(set(firsts)) if firsts.count(k) > 1]

def chapters(ch, seconds, least=None):      # least = a film that may have fewer (the full story of two parts)
    least = S("SET_PARTS_MIN", int) if least is None else least
    if len(ch) < least: return [f"chapters: {len(ch)}, at least {least} are needed"]
    t = [float(c[0]) for c in ch]
    if t[0] != 0: return ["chapters: the first does not start at 0:00"]
    if min(b - a for a, b in zip(t, t[1:] + [seconds])) < CHAPTER_S: return [f"chapters: one is shorter than {CHAPTER_S:.0f} s"]
    return []

def bars(path):
    """How many of the film's seconds (one frame each) stand between two black bars, at the sides or above and below."""
    import numpy as np
    w, h = 160, 90; n = 0
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"fps=1,scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    def two(f):      # f: lines from edge to edge; the dark lines at both ends, and what stands right beside them
        dark = f.max(axis=1) <= BAR_DARK
        if dark.all(): return False
        a, b = int(dark.argmin()), int(dark[::-1].argmin()); need = BAR_SHARE * len(f)
        return min(a, b) >= need and all((f[i] > BAR_EDGE).mean() >= 0.5 for i in (a + 1, len(f) - b - 2))
    with p.stdout:
        while len(raw := p.stdout.read(w * h)) == w * h: f = np.frombuffer(raw, np.uint8).reshape(h, w); n += two(f) or two(f.T)
    if p.wait() != 0: raise RuntimeError("the film's frames could not be read")
    return n

def code_half(path, rec):
    """(the faults in plain words, what was measured) of one made film and its shot list. A film that cannot be read raises: never a pass."""
    from whatifs import qc as QC
    shots, ch = [list(s) for s in rec.get("shots") or []], rec.get("chapters") or []; ends = float(shots[-1][1]) if shots else 0.0
    _ok, q = QC.check_video(str(path), ends); sec = q["duration"][1]; lo, hi, new = S("SET_FILM_MIN_S", float), S("SET_FILM_MAX_S", float), S("SET_NEW_MIN", float); nb = bars(path); own = share_new(shots, sec); old, twice = nothing_new(shots), seen_before(path); bad = []
    if sec <= 0: raise RuntimeError("the film has no length")
    if not lo <= sec <= hi: bad.append(f"length: {sec:.0f} s, a set's film runs {lo:.0f} to {hi:.0f} s")
    if q["has_video"][1] != SIZE: bad.append(f"size: {q['has_video'][1]}, not {SIZE}")
    if nb >= 2: bad.append(f"bars: {nb} s of the film stand between black bars")
    for k, w in (("no_long_black", "black: the picture is black for"), ("no_frozen_picture", "standing: the picture stands still for"), ("no_long_silence", "silent: nothing is heard for")):
        if not q[k][0]: bad.append(f"{w} {', '.join(str(x) for x in q[k][1])} s")
    if not q["has_audio"][0]: bad.append("silent: there is no sound")
    elif not q["loudness"][0]: bad.append(f"loudness: {q['loudness'][1]} LUFS")
    elif not q["true_peak"][0]: bad.append(f"loudness: its peak is {q['true_peak'][1]} dB")
    if not shots: bad.append("shot list: there is none")
    elif not q["duration"][0]: bad.append(f"shot list: it is {ends:.0f} s long, the film {sec:.0f} s")
    elif own < new: bad.append(f"new: {own:.0%} of the film is new, at least {new:.0%} must be")
    if old > NEW_S: bad.append(f"nothing new: {old:.0f} s without a picture that was not there before, by its shot list")
    elif twice >= NEW_S: bad.append(f"nothing new: {twice:.0f} s of the film look like seconds before them")
    bad += openings(shots) + chapters(ch, sec)
    m = {"seconds": sec, "size": q["has_video"][1], "new": round(own, 3), "bars_s": nb, "nothing_new_s": round(old, 1), "seen_before_s": twice, "lufs": q["loudness"][1], "chapters": len(ch), "questions": sum(str(c[1]).strip().endswith("?") for c in ch)}
    log(f"set judge: {m['seconds']:.0f} s, {m['new']:.0%} new, {m['chapters']} chapters ({m['questions']} named as a question: counted, never a fault), {m['lufs']} LUFS")
    return bad, m


# ------------------------------------------------------------------ the looks
def pieces(chapters, seconds):
    """[(from s, to s)] of the film that a look is shown: its opening, SIDE_S on both sides of every join between two parts, its last LAST_S; pieces that touch are one."""
    out = []
    for a, b in [(0.0, OPEN_S)] + [(float(c[0]) - SIDE_S, float(c[0]) + SIDE_S) for c in chapters[1:]] + [(seconds - LAST_S, seconds)]:
        a, b = max(0.0, a), min(float(seconds), b)
        if out and a <= out[-1][1]: out[-1] = (min(out[-1][0], a), max(out[-1][1], b))
        else: out.append((a, b))
    return out

def shown_s(spans): return sum(b - a for a, b in spans) + GREY_S * (len(spans) - 1)

def rate_kbps(seconds): return max(40, min(400, int(COPY_MIB * 1024 * 1024 * 8 / 1000 / float(seconds) * 0.94) - 48))      # the picture's room beside 48 kbit of sound, 6% kept for the file's own needs

def copy_of(parts, out):
    """The small copy a look is shown: parts = [(file, from s, to s)], each made small with its sound, a plain grey second between two; the first file's shape is every piece's."""
    side, fps = COPY; w, h = _size(parts[0][0]); k = side / max(w, h); w, h = 2 * round(w * k / 2), 2 * round(h * k / 2); rate = rate_kbps(shown_s([p[1:] for p in parts])); base = os.path.splitext(str(out))[0]; files = []
    form = ("-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-b:v", f"{rate}k", "-maxrate", f"{rate}k", "-bufsize", f"{2 * rate}k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "48k", "-ac", "1", "-ar", "48000", "-video_track_timescale", "12800")
    run = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True, timeout=1200, capture_output=True)
    run("-f", "lavfi", "-i", f"color=gray:size={w}x{h}:rate={fps}:duration={GREY_S}", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono:d={GREY_S}", *form, "-shortest", base + "_grey.mp4")
    for i, (f, a, b) in enumerate(parts):
        p = f"{base}_{i}.mp4"; run("-ss", f"{a:.3f}", "-i", f, "-t", f"{b - a:.3f}", "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:gray,setsar=1", *form, p); files += [base + "_grey.mp4", p] if i else [p]
    with open(base + ".txt", "w", encoding="utf-8", newline="\n") as t: t.write("".join(f"file '{os.path.abspath(p)}'\n".replace("\\", "/") for p in files))
    run("-f", "concat", "-safe", "0", "-i", base + ".txt", "-c", "copy", "-movflags", "+faststart", out); return str(out)

def _size(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=60).stdout.strip().split(",")
    return int(r[0]), int(r[1])

def _clean(a, rows=None):
    """One word a row; a row that says neither yes nor no stays without an answer. None = not one row was answered: the look was not read."""
    from whatifs import filmjudge as FJ
    if isinstance(a, list) and len(a) == 1: a = a[0]
    if not isinstance(a, dict): return None
    got = {k: FJ._YES.get(FJ._word(a.get(k))) for k in (rows or ROWS)}
    return dict(got, why=scrub(str(a.get("why") or ""))[:120]) if any(v is not None for v in got.values()) else None

def look(small, rows, asked="", episode=None):
    """ONE look at the pieces, sent inline; None = void (filmjudge._asked: its caps, its one strong model, its reasons)."""
    from whatifs import filmjudge as FJ
    q = question(rows, asked)
    return FJ._asked(str(small), q, lambda: {"parts": [FJ._inline(small), {"text": q}], "video": (None, 0, "low")}, lambda: dict.fromkeys(rows, "yes") | {"why": "offline stand-in"}, lambda a: _clean(a, rows), episode)

def settle(looks, rows):
    """('pass', []) = every row a settled yes; ('fail', rows) = a settled no; else ('hold', rows). As filmjudge.publish_rows counts a Short's looks."""
    from whatifs import filmjudge as FJ
    got = {k: FJ.settled(looks, k) for k in rows}; bad = [k for k, v in got.items() if v is False]; still = [k for k, v in got.items() if v is None]
    return ("fail", bad) if bad else ("hold", still) if still else ("pass", [])

def price_inr(seconds):
    """What ONE look at so many seconds usually costs: the measured price of a look at a Short (filmjudge._look_inr) and the tokens of the seconds past one minute."""
    from whatifs import filmjudge as FJ
    return FJ._look_inr() + max(0.0, float(seconds) - 60.0) * (FJ._worst_inr(120) - FJ._worst_inr(60)) / 60.0

def looks_inr(seconds):
    """The most one film's looks can cost: two and a third, at so many seconds shown."""
    from whatifs import filmjudge as FJ
    return (FJ.LIVE_LOOKS + FJ.LIVE_THIRD) * FJ._worst_inr(seconds)

def not_proven(): return "not proven: " + ", ".join(k for k in ROWS if k not in PROVEN_ON)      # what stands on the row of every film of a set

def verdict(film_id, path=None):
    """(status, evidence) of ONE made film of a set: "pass", "fail" or "void" (no verdict: it stays private and is looked at again, at most filmjudge.LIVE_TRIES times). Never raises."""
    from whatifs import filmjudge as FJ, governor as G, publicdoor as PD, release as REL
    fid, v = str(film_id or ""), version()
    def void(why, **ev): log(f"set judge: {fid} is not judged - {scrub(str(why))[:160]}", "WARN", fid, public=f"set judge: {fid} is not judged (the reason is in the run log)"); return "void", dict(ev, why=scrub(str(why))[:160], version=v)
    row = next((r for r in store().rows("Specials") if str(r.get("id") or "") == fid and r.get("kind") == KIND), None)
    if not row: return void("no long film of a set has this id")
    if str(row.get("format") or "") == "joined":      # Job 61: a joined film of our Shorts, each judged already: its joins, opening, end, loudness and length are checked by code (joinfilm.verdict)
        from whatifs import joinfilm as JF; return JF.verdict(row, path)
    if str(row.get("format") or "") == "comic":       # Job 73: a comic film: code on its file and record first, then two looks that ask only what is broken (comiccheck.verdict)
        from whatifs import comiccheck as CC; return CC.verdict(row, path)
    if str(row.get("format") or "") == "hour":        # THE TRUE HOUR: our own long films joined, each checked already: code alone (hourfilm.verdict)
        from whatifs import hourfilm as HF; return HF.verdict(row, path)
    ok, why = ready()
    if not ok: return void(f"NOT CHECKED: {why} ({SAYS})")
    try: p, digest = REL.master(row, path)
    except Exception as e: return void(f"its master could not be had: {e}")
    try: bad, m = code_half(p, record(row))
    except Exception as e: return void(f"its master could not be measured: {type(e).__name__}: {e}", digest=digest)
    ev = {"digest": digest, "version": v, "not_proven": [k for k in ROWS if k not in PROVEN_ON], "measures": m}
    if bad: log(f"set judge: {fid} fails: {'; '.join(bad)}", "WARN", fid); return "fail", dict(ev, why="; ".join(bad)[:240] + f" ({SAYS})")
    tries = len(PD._rows(fid, FJ.TRIED))
    if tries >= FJ.LIVE_TRIES: return void(f"{tries} tries ended void: nobody looks again", digest=digest)
    spans = pieces(record(row)["chapters"], m["seconds"]); most, room = looks_inr(shown_s(spans)), G.production_room_inr()
    if room < most: return void(f"the money door said no: Rs {most:.2f} for the looks, Rs {room:.0f} of production money left this month", digest=digest)
    work = tempfile.mkdtemp(prefix="set_judge_"); looks = []
    try:
        small = copy_of([(p, a, b) for a, b in spans], os.path.join(work, "look.mp4")); ev["shown_s"] = round(shown_s(spans), 1)
        with cost_mark(FJ.LIVE_MARK):
            for _i in range(FJ.LIVE_LOOKS):
                looks.append(look(small, ROWS, str(row.get("premise") or ""), fid))
                if looks[-1] is None: break
            if FJ.third_due(looks, ROWS): looks.append(look(small, ROWS, str(row.get("premise") or ""), fid))
    except Exception as e: return void(f"the looks could not be made: {type(e).__name__}: {e}", digest=digest)
    finally: shutil.rmtree(work, ignore_errors=True)
    word, rows = settle(looks, ROWS); ev.update(rows=word, said=[a["why"][:80] for a in looks if a])
    if word == "pass": log(f"set judge: {fid} passes (every row a settled yes): {SAYS}", "INFO", fid); return "pass", dict(ev, why=f"no fault found ({SAYS})")
    if word == "fail": said = ", ".join(f"{k} is a no" for k in rows); log(f"set judge: {fid} fails its rows: {said}", "WARN", fid); return "fail", dict(ev, why=f"the rows: {said} ({SAYS})"[:300])
    code = (FJ._VOID["why"] or "unread") if looks[-1] is None else "unsettled"; PD._put(fid, FJ.TRIED, "void", {"why": code, "version": v, "try": tries + 1})
    return void((f"a look was void ({code})" if looks[-1] is None else f"its looks did not settle {', '.join(rows)}") + f", try {tries + 1} of {FJ.LIVE_TRIES}", digest=digest)


# ------------------------------------------------------------------ the proof of the looks, and the door
def _proofs():
    from whatifs import publicdoor as PD
    return [r for r in PD._rows(EP, FEATURE) if str(r.get("status") or "").lower() in ("pass", "fail")]      # a run that could not look (void) says nothing

def ready():
    """(ok, why) - the newest proof of the looks is a pass, for this version of the questions and this model."""
    from whatifs import publicdoor as PD
    rs = _proofs()
    if not rs: return False, "the looks at a set's long film are not proven yet"
    if str(PD._ev(rs[-1]).get("version") or "") != version(): return False, "the judge of a set's long film changed since its proof"
    if str(rs[-1].get("status")).lower() != "pass": return False, "the newest proof of the looks at a set's long film did not pass"
    return True, "the looks at a set's film are proven"

def may_start(now=None):
    """(ok, why) - publicdoor.may_start's own question for the long film of a set: switched on, its looks proven, YouTube takes our channel's films."""
    from whatifs import publicdoor as PD
    ok, why = ready() if on() else (False, "the long films of the sets are switched off (the cell SET_ON)")
    if ok and (said := PD.youtube_refuses()): ok, why = False, said if said == PD.YOUTUBE_MUTE else f"{PD.YOUTUBE_WHY} ({said})"
    if not ok: log(f"{KIND}: not started - {why}", "WARN")
    return ok, why

def finished(set_id):
    """The set's Shorts that are made and passed by the film judge, in the order they were told: their rows of tab Specials."""
    from whatifs import publicdoor as PD, storyshort as STY
    sp = {str(r.get("id") or ""): r for r in store().rows("Specials") if r.get("kind") == "short"}; out = []
    for r in STY.rows():
        s = sp.get(str(r.get("short_id") or ""))
        try: mine = str(json.loads(r.get("json") or "{}").get("set") or "") == str(set_id)
        except ValueError: mine = False
        if mine and s and s not in out and str(s.get("sha") or "") and PD.verdict(s["id"])[0] == "pass": out.append(s)
    return out

def _base(set_id):
    """The proof's films: the set's own finished Shorts, else Shorts of ours that lie in Drive and in which the stranger who sees every Short found nothing to hold (Feature_Ledger, check short_stranger)."""
    clean = {str(r.get("episode_id") or "") for r in store().rows("Feature_Ledger") if r.get("feature") == "short_stranger" and str(r.get("status")) == "PASS"}
    own = finished(set_id); return own + [r for r in reversed(store().rows("Specials")) if r.get("kind") == "short" and str(r.get("id")) in clean and str(r.get("file") or "").startswith("drive:") and str(r.get("sha") or "") and r not in own]

def _loudest(path, a, b):
    """The moment between a and b at which most is said: a film that stops there stops in the middle of a word."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{a:.2f}", "-i", str(path), "-t", f"{b - a:.2f}", "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True, timeout=120).stdout
    x = np.frombuffer(raw, "<i2").astype(np.float64); n = len(x) // 1600; return a + 0.2 * int(np.argmax((x[:n * 1600].reshape(n, 1600) ** 2).mean(axis=1))) + 0.1 if n else (a + b) / 2

def plant(path, kind, out):
    """One planted copy of one film: "late" = every picture LATE_S after its words (the last ones stand first); "cut" = it stops about CUT_S before its end, in the middle of what is said."""
    from whatifs import filmjudge as FJ
    L = FJ._duration(str(path)); c = L - LATE_S
    how = (["-filter_complex", f"[0:v]split[p][q];[p]trim=start={c:.3f},setpts=PTS-STARTPTS[x];[q]trim=end={c:.3f},setpts=PTS-STARTPTS[y];[x][y]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-map", "0:a"] if kind == "late"
           else ["-t", f"{_loudest(path, L - CUT_S - 3, L - CUT_S + 3):.3f}"])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), *how, "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", str(out)], check=True, timeout=600, capture_output=True)
    return str(out)

def proof_inr(seconds=BASE_S + 20):
    """(what the proof usually costs, the most it can): two looks at each of three copies, the clean one, the late one and the one that stops."""
    return 6 * price_inr(seconds), PROOF_MOST_INR

def prove(set_id=""):
    """THE PROOF, a command of its own (python -m whatifs.setjudge prove [set]): finished Shorts shown as a look is shown a long film (pieces, a grey second between two), and two planted copies of it: every
    picture 20 s late, and a last piece that stops in the middle of what is said. Each copy is asked the row its fault touches, the clean one both; two looks each and a third where they differ. Both plants caught
    and the clean one clean = the pass row of this version. It stops before a look that could take all tries of this version past PROOF_MOST_INR. A version that failed, or was tried PROOF_TRIES times, is not asked again.
    WHAT IT PROVES: that these looks see pictures that do not belong to the words and a film that has no end. It proves nothing about the other rows (written on its row), and nothing about hits."""
    from whatifs import filmjudge as FJ, governor as G, notify as NT, publicdoor as PD, release as REL
    v = version(); spent, dearest, n, stopped, used = 0.0, 0.0, 0, False, []; had, over, tried = _tried(v)
    def row(status, why):
        PD._put(EP, FEATURE, status, {"version": v, "why": why[:300], "rupees": round(spent, 2), "looks": n, "films": used, "money_stop": stopped, "set": str(set_id), "proven_rows": list(PROVEN_ON), "not_proven_rows": [k for k in ROWS if k not in PROVEN_ON]}); set_setting("SET_PROOF_BEGUN", "")
        log(f"set judge: the proof of the looks: {status} - {why}", "INFO" if status == "pass" else "WARN")
        if status == "fail" or (status == "void" and _tried(v)[1]):      # not passed, and not asked again: one line a version
            try: NT.send("judge_void", f"The long films of the sets wait: the check that looks at them {'did not pass its own test' if status == 'fail' else 'could not be tried out'} ({SAYS}). None is made or paid for meanwhile, the Shorts go on. Nothing to do.", dedupe_key=f"{PD.VOID_KEY}|{KIND}|{v}")
            except Exception as x: log(f"the line that the sets' long films wait was not sent: {scrub(x)[:120]}", "WARN")
        return PD._rows(EP, FEATURE)[-1]
    old = [r for r in _proofs() if str(PD._ev(r).get("version") or "") == v]
    if old or over: return (old or tried)[-1]
    lost = S("SET_PROOF_BEGUN").split("|")
    if lost[0] == v: spent, n = float(lost[1]), int(lost[2]); return row("void", "an earlier run was cut off: what it had asked for is counted, nothing was asked now")
    work = tempfile.mkdtemp(prefix="set_proof_"); files, sec = [], 0.0; at = lambda name: os.path.join(work, name)
    try:
        for r in _base(set_id):
            if sec >= BASE_S or len(files) >= BASE_FILMS: break
            try: files.append(REL.master(r)[0]); sec += FJ._duration(files[-1]); used.append(r["id"])
            except Exception as e: log(f"set judge: a Short's master was not read for the proof ({scrub(e)[:100]}): the next one is taken", "WARN")
        if sec < BASE_S: return row("void", f"fewer than {BASE_S:.0f} s of finished Shorts could be read ({sec:.0f} s): nothing was asked")
        usual, most = proof_inr(sec); print(f"the proof of the looks: about Rs {usual:.0f} (6 looks), it stops at Rs {most:.0f}")
        ok, why = G.extras_allowed(most - had, kind="extra")
        if not ok: log(f"set judge: the money door said no: {why}", "WARN", public="set judge: the money door said no (the reason is in the run log)"); return row("void", "the money door said no: nothing was asked")
        whole = lambda fs: [(f, 0.0, FJ._duration(f)) for f in fs]
        copies = {"late": copy_of(whole([plant(f, "late", at(f"l{i}.mp4")) for i, f in enumerate(files)]), at("late.mp4")), "cut": copy_of(whole(files[:-1] + [plant(files[-1], "cut", at("c.mp4"))]), at("cut.mp4")), "clean": copy_of(whole(files), at("clean.mp4"))}
        class Stop(Exception): pass
        def ask(path):
            nonlocal spent, dearest, n, stopped
            s = FJ._duration(path)
            for again in (0, 1):      # one more try of a look that was lost on the way
                if had + spent + max(FJ._worst_inr(s), dearest) > most: stopped = True; raise Stop(f"money: one more look could pass Rs {most:.0f} (Rs {had + spent:.2f} spent, {n} looks in this try)")      # THE MONEY STOP
                if again: FJ._wait(FJ.RETRY_WAIT_S)
                set_setting("SET_PROOF_BEGUN", f"{v}|{spent + max(FJ._worst_inr(s), dearest):.2f}|{n + 1}"); a = look(path, PROVEN_ON); c = FJ._spent_inr()      # on the Sheet before it is asked: a job that dies hides no money
                if a is None and FJ._VOID["why"] == "lost": c = max(c, FJ._worst_inr(s))
                spent += c; dearest = max(dearest, c); n += 1
                if a is not None or FJ._VOID["why"] not in ("transport", "lost"): break
            if a is None: raise Stop(f"a look was void ({FJ._VOID['why'] or 'unread'})")
            return a
        try:
            with cost_mark(FJ.COST_MARK):
                for k, touched, want in (("late", PROVEN_ON[:1], f"pictures {LATE_S:.0f} s late"), ("cut", PROVEN_ON[1:], "a film that stops in the middle"), ("clean", PROVEN_ON, "the clean one")):
                    ls = [ask(copies[k]), ask(copies[k])]
                    if FJ.third_due(ls, touched): ls.append(ask(copies[k]))
                    word, rows = settle(ls, touched)
                    if word == ("pass" if k == "clean" else "fail"): continue
                    if word == "hold": raise Stop(f"{want}: its looks did not settle {', '.join(rows)}")
                    return row("fail", f"{want}: " + (", ".join(f"{x} is a no" for x in rows) if k == "clean" else "not caught"))
        except Stop as e: return row("void", str(e))
        try: NT.close_key(f"{PD.VOID_KEY}|{KIND}|", "the looks are proven", prefix=True)
        except Exception: pass
        return row("pass", f"both planted copies caught, the clean one clean ({n} looks): {SAYS}")
    except Exception as e: return row("void", f"the proof broke: {type(e).__name__}: {scrub(str(e))[:200]}")
    finally: shutil.rmtree(work, ignore_errors=True)

def _tried(v):
    """What this version's proofs that could not look cost: (rupees spent, over, their rows). A try is one that asked or spent something; over = PROOF_TRIES of them, or the money stop was reached."""
    from whatifs import publicdoor as PD
    rs = [r for r in PD._rows(EP, FEATURE) if str(r.get("status") or "").lower() == "void" and str(PD._ev(r).get("version") or "") == v]; ev = [PD._ev(r) for r in rs]; paid = [float(e.get("rupees") or 0) for e in ev]
    return sum(paid), any(e.get("money_stop") for e in ev) or sum(1 for e, p in zip(ev, paid) if p > 0 or e.get("looks")) >= PROOF_TRIES, rs

def proof_due(set_id, now=None):
    """Does the road of the sets (setfilm.due) start the proof by itself now? Switched on and not paused, this version neither proven, failed nor tried out, no try today, BASE_S of finished Shorts of the set, and the money door
    has room for what is left of its hard stop."""
    from whatifs import governor as G, manage as MG, publicdoor as PD
    v = version()
    if not on() or MG.paused() or any(str(PD._ev(r).get("version") or "") == v for r in _proofs()): return False
    had, over, rows = _tried(v); last = max((parse_iso(r.get("ts")) for r in rows if parse_iso(r.get("ts"))), default=None)
    if over or (last and ((now or now_utc()) - last).total_seconds() < PROOF_REST_H * 3600): return False
    return sum(float(r.get("sec") or 0) for r in finished(set_id)[:BASE_FILMS]) >= BASE_S and G.extras_allowed(PROOF_MOST_INR - had, kind="extra")[0]

if __name__ == "__main__":      # python -m whatifs.setjudge price | prove [the set's id]
    from whatifs.core import flush_costs, flush_log
    try:
        if sys.argv[1:2] == ["price"]: print("the proof of the looks at a set's film: about Rs {:.2f}, never more than Rs {:.0f}".format(*proof_inr()))
        elif sys.argv[1:2] == ["prove"] and len(sys.argv) <= 3: r = prove(*sys.argv[2:]); print(r["status"]); sys.exit(0 if r["status"] == "pass" else 1)
        else: print("usage: python -m whatifs.setjudge price | prove [the set's id]"); sys.exit(2)
    finally: flush_costs(); flush_log()
