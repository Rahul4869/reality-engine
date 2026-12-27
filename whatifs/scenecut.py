"""THE UPRIGHT SCENE: a Short, an Instagram reel and a Facebook reel are one scene of a public film of our stage, drawn again by an upright camera, never cut out of the wide picture. See docs/CURRENT/SYSTEM.md."""
# One scene a film (a second only when the first passed AGAIN_VIEWS). Its words, its voices and its sound are the film's own: nothing is bought and no model writes. The road of one scene, each step kept
# before the next: chosen (tab Stories, kind "scenecut") -> drawn (1080 x 1920, kept in Drive) -> the film's own sound, the spoken words, the cover -> its row on Specials -> the door and Publishing, as every story Short.
from __future__ import annotations
import copy, datetime as dt, json, os, re, shutil, subprocess

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, store
from whatifs import comicshots as CS, comicstage as CG, setfilm as SF, setplan as SPL, stagerows as SR, storyshort as ST

KIND = "scenecut"                      # its rows on tab Stories, one a long film (id = the film's): {"made": [its scenes], "now": the scene in the making, "no": why none can be cut of it}
FPS = SR.FPS
SIZE = (1080, 1920)
TOP, RIGHT, LOW = 180, 120, 390        # nothing the scene hangs on lies in these rows and this column: the apps' own buttons and words stand there
RUN_S = (20.0, 45.0)                   # a scene: a run of lines in one place, by the voices' clock
SHORT_S = (26.5, 59.0)                 # the whole Short: the door holds a story under 26 s (storyshort.HOLD_S) and over 59.5 s
TAIL_S = 2.5                           # it ends at most so long after the answer
WHATIF_PAUSE = 0.25                    # between the film's "What if ..." and the scene
SECOND_BY_S = 2.0                      # a second person or creature is in the picture by then
AGAIN_VIEWS = 1500                     # the first scene of a film passed: a second one may be cut (lifetime.STEP_PASSED)
NOT_PUBLIC = "its film is not public yet"
TRIES = 3                              # so many tries to draw and finish one scene
STRONG = ("scared", "surprised", "angry", "laugh", "sad")
QUIET = (None, "", "idle", "talk", "listen", "sit", "stand_up")      # what is no deed


def on(): return S("SCENE_ON", bool)

def mark(row):
    """(the id of its long film, which scene) of a scene Short, ("", "") for every other row: what its `turns` cell says, "story_scene_of=<id>;story_scene=<n>".
    The one reader is shown.scene_mark (branch desk/longposted-26dec); where that stands, it is asked."""
    from whatifs import shown as SHOWN
    if hasattr(SHOWN, "scene_mark"): return SHOWN.scene_mark(row)
    got = dict(p.split("=", 1) for p in str((row or {}).get("turns") or "").split(";") if "=" in p)
    return got.get("story_scene_of", "").strip(), got.get("story_scene", "").strip()

def scene_of(row): return mark(row)[0]

def long_of(row):
    """The video id of a scene Short's long film (its related video and its first comment lead there), "" = no scene, or the film is not on record."""
    lid = scene_of(row)
    return next((str(r.get("yt_id") or "") for r in store().rows("Specials") if str(r.get("id")) == lid), "") if lid else ""


# ------------------------------------------------------------------ the choice
def places(lines):
    """Which scene of the film each line is in, from 1: the lines in a row with one place are one scene."""
    out, n, last = [], 0, object()
    for l in lines:
        if l.get("place") != last: n, last = n + 1, l.get("place")
        out.append(n)
    return out

def times(voice):
    """{line: (the second its first word starts, the second its last word ends)} by the voices' real clock."""
    return {int(u["line"]): (float(u["words"][0]["s"]), float(u["words"][-1]["e"])) for u in voice["units"] if u.get("words")}

def _said(l): return str(l.get("say") or "").strip().rstrip("\"')]} ")

def _asks(l): return _said(l).endswith("?")

def what_if(lines, at):
    """The line in which the film says its "What if ...", else its first spoken line."""
    spoken = [k for k in range(len(lines)) if k in at]
    return next((k for k in spoken if re.match(r"\W*what if\b", _said(lines[k]), re.I)), spoken[0] if spoken else 0)

def moments(script):
    """The line numbers of the paper's big moments (field "moments": numbers, or {"line": number}), when the paper names them."""
    got = script.get("moments") or (script.get("paper") or {}).get("moments") or []
    out = [m.get("line") if isinstance(m, dict) else m for m in got] if isinstance(got, list) else []
    return {v for v in out if isinstance(v, int) and not isinstance(v, bool)}

def deeds(rows):
    """How much is done in these shots: every person's deed that is more than standing and talking."""
    return sum(a not in QUIET for r in rows for a in [p.get("action") for p in r.get("who") or []] + [b.get("action") for b in r.get("beats") or []])

def _people(r): return {p.get("person") for p in r.get("who") or [] if p.get("person")}

def strongest(rows, ks):
    """The shot that stands under the film's "What if ..." and on the cover: two in the picture first, nobody walking, a strong face, much done, near."""
    def rank(k):
        r = rows[k]; who = r.get("who") or []
        return (r.get("kind") == "scene" and bool(who), len(_people(r)) >= 2, not any(p.get("to_spot") for p in who), any(p.get("face") in STRONG for p in who) or any(b.get("face") in STRONG for b in r.get("beats") or []),
                deeds([r]), (r.get("camera") or {}).get("size") in ("waist", "face"), -k)
    return max(ks, key=rank)

def _spans(script, voice): return CS.spans(script["rows"], voice["clock"], FPS)

def _within(sp, a, b): return [k for k, (x, y) in enumerate(sp) if y > a and x < b and y > x]

def _answer(lines, i, j):
    """The question the run i..j holds with its answer at its end: a line that asks, answered by line j, or a thing planted in the run that line j pays. "" = none."""
    if _asks(lines[j - 1]) and not _asks(lines[j]): return _said(lines[j - 1])
    pay = str(lines[j].get("pay") or "").strip()
    return next((_said(lines[k]) for k in range(i, j) if pay and str(lines[k].get("plant") or "").strip() == pay), "")

def candidates(script, voice, taken=()):
    """Every run of lines that may be a Short, each {"i", "j", "scene", "t0", "t1", "pre", "s", "seconds", "question", "score"}. taken = the numbers of the film's scenes a Short was cut from already (places)."""
    lines, rows = script["lines"], script["rows"]; at = times(voice); sp = _spans(script, voice); big = moments(script); w = what_if(lines, at)
    wlen = at[w][1] - at[w][0] + WHATIF_PAUSE if w in at else 0.0
    kept = {k for k, l in enumerate(lines) if l.get("answer")} | {len(lines) - 1}      # the film's answer and its end stay for the long film
    scene = places(lines)
    out = []
    for i in range(len(lines)):
        if i not in at or i in kept or scene[i] in taken: continue
        for j in range(i + 1, len(lines)):
            if j in kept or lines[j].get("place") != lines[i].get("place"): break
            if j not in at: continue
            t0, end = at[i][0], at[j][1]; after = min((v[0] for k, v in at.items() if k > j), default=end + TAIL_S)
            t1 = end + min(TAIL_S, max(0.0, after - 0.05 - end))
            if t1 - t0 > RUN_S[1]: break
            ask = _answer(lines, i, j)
            if t1 - t0 < RUN_S[0] or not ask: continue
            a, b = round(t0 * FPS), round(t1 * FPS); ks = _within(sp, a, b)
            if not ks or len({rows[k].get("set") or rows[k].get("place") for k in ks}) != 1: continue      # one room
            pre = i != w and w in at; total = (wlen if pre else 0.0) + t1 - t0
            if not SHORT_S[0] <= total <= SHORT_S[1]: continue
            s = strongest(rows, ks)
            early = [rows[s]] if pre else [rows[k] for k in ks if sp[k][0] < a + SECOND_BY_S * FPS]
            if len(set().union(*[_people(r) for r in early])) < 2 or rows[s].get("kind") != "scene": continue
            big_one = any(i <= k <= j for k in big)
            out.append({"i": i, "j": j, "scene": scene[i], "t0": round(t0, 3), "t1": round(t1, 3), "pre": pre, "w": w, "s": s, "seconds": round(total, 2), "question": ask,
                        "score": (big_one, deeds([rows[k] for k in ks]), -abs(total - 35.0))})
    return out

def choose(script, voice, taken=()):
    """The one scene to cut, or None: one that holds a big moment before every other, then the one with the most deeds, then the one nearest 35 s; of equals the earliest."""
    got = candidates(script, voice, taken)
    return max(got, key=lambda c: (c["score"], -c["i"], -c["j"])) if got else None


# ------------------------------------------------------------------ the paper of the upright drawing, its words, its sound
def paper(script, voice, c):
    """What the drawer needs: the film's own shot rows of the run, counted from its first frame; before them the strongest shot, as long as the film's "What if ..." is spoken, everybody in the picture."""
    rows, clock = script["rows"], voice["clock"]; sp = _spans(script, voice); at = times(voice)
    a, b = round(c["t0"] * FPS), round(c["t1"] * FPS); lead = round((at[c["w"]][1] - at[c["w"]][0] + WHATIF_PAUSE) * FPS) if c["pre"] else 0
    shots = [dict(copy.deepcopy(rows[k]), row=k, **{"from": max(sp[k][0], a) - a + lead, "to": min(sp[k][1], b) - a + lead}) for k in _within(sp, a, b)]
    if len(shots) > 1 and shots[0]["to"] - shots[0]["from"] < FPS // 3: shots[1]["from"] = shots[0]["from"]; del shots[0]      # a sliver of a shot at either end goes into its neighbour
    if len(shots) > 1 and shots[-1]["to"] - shots[-1]["from"] < FPS // 3: shots[-2]["to"] = shots[-1]["to"]; del shots[-1]
    if lead:
        first = copy.deepcopy(rows[c["s"]]); cam = dict(first.get("camera") or {}, move="still")
        if len(_people(first)) > 1: cam.update(on="all", size="waist")
        shots.insert(0, dict(first, row=c["s"], camera=cam, **{"from": 0, "to": lead}))
    said = []; cuts = ([(at[c["w"]][0], at[c["w"]][1] + 0.05, 0.0)] if lead else []) + [(c["t0"], c["t1"], lead / FPS)]      # the film's "What if ..." first, then the run
    for x, y, base in cuts:
        for w, ln in zip(clock.get("words") or [], CS._line_of(clock)):
            who = None if ln is None else clock["lines"][ln].get("who")
            if who and w["t1"] > x and w["t0"] < y: said.append({"who": who, "w": w.get("w") or "", "t0": round(max(w["t0"], x) - x + base, 3), "t1": round(min(w["t1"], y) - x + base, 3)})
    return {"fps": FPS, "place": rows[c["s"]].get("set") or rows[c["s"]].get("place"), "frames": b - a + lead, "t0": a / FPS, "shots": shots, "said": said, "leads": 1 if S("LIGHT_LEADS_ON", bool) else 0}

def pieces(voice, c):
    """[(from, to, seconds it fills)] of the film's sound the Short is made of: its "What if ...", then the run, to the frame."""
    at = times(voice); a, b = round(c["t0"] * FPS) / FPS, round(c["t1"] * FPS) / FPS; out = []
    if c["pre"]: x, y = at[c["w"]]; out.append((x, y + 0.05, round((y - x + WHATIF_PAUSE) * FPS) / FPS))
    return out + [(a, b, b - a)]

def units(script, voice, c):
    """The Short's lines on its own clock: [{"line", "who", "text", "start", "end", "words": [{"w", "s", "e"}]}]."""
    by = {int(u["line"]): u for u in voice["units"] if u.get("words")}; cut = pieces(voice, c); base = 0.0; out = []
    for n, k in enumerate(([c["w"]] if c["pre"] else []) + list(range(c["i"], c["j"] + 1))):
        if c["pre"] and n == 1: base = cut[0][2]
        if k not in by: continue
        shift = base - (cut[0][0] if c["pre"] and n == 0 else cut[-1][0])
        words = [{"w": w["w"], "s": round(w["s"] + shift, 3), "e": round(w["e"] + shift, 3)} for w in by[k]["words"]]
        out.append({"line": k, "who": by[k].get("who") or "", "text": str(script["lines"][k]["say"]), "start": words[0]["s"], "end": words[-1]["e"], "words": words})
    return out

def cut_sound(src, parts, out, loud=False):
    """The named pieces of a recording, one after another, each filled with silence to its length; a short fade at every seam. loud = brought to the Shorts' loudness."""
    f = [f"[0:a]atrim={x:.4f}:{y:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(0.0, y - x - 0.06):.4f}:d=0.06,apad=whole_dur={n:.4f},atrim=0:{n:.4f}[a{k}]" for k, (x, y, n) in enumerate(parts)]
    f.append("".join(f"[a{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1" + (",loudnorm=I=-14:TP=-1.5:LRA=11" if loud else "") + ",aresample=48000[out]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter_complex", ";".join(f), "-map", "[out]", out], check=True, timeout=600)
    return out

def captions(said, path):
    """The spoken words as today's story Shorts carry them (two or three, large, the spoken one lit), between the free column and its mirror, low: just above the apps' own rows, under a face."""
    from whatifs import shortab as AB
    W, H = SIZE; m = AB.measure(H); cap = AB.sizes(H, m)["Cap"]; edge = max(3, cap // 9); room = W - 2 * RIGHT; least = AB.least_size(H, m)
    foot = LOW + 40; lit = AB.lit_colour() if S("SHORT_CAPTION_LIT_ON", bool) else ""; ev = []
    for a, e, words, starts in AB.caption_groups(said, 2, lambda t: AB._width(t, least, W, H, m) / room, times=True):
        s = AB._fit(words, cap, room, W, H, m)
        ev.append(f"Dialogue: 1,{AB._ts(a)},{AB._ts(e)},Cap,,0,0,0,,{AB._fs(s, cap)}{AB.lit_words(words, starts, a, e, lit) if lit else words}")
    head = (f"[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n" + AB._STYLE_FMT
            + f"Style: Cap,{AB.FONT},{cap},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,{edge},3,2,{RIGHT},{RIGHT},{foot},1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(head + "\n".join(ev) + "\n")
    return path

def join(silent, sound, ass, out, seconds):
    """The drawn picture, the words on it and the sound: the Short's file."""
    from whatifs import shortab as AB, shorts2 as SH
    fd = AB.fonts_dir()
    if os.name == "nt": ass, fd = ("'" + x.replace("\\", "/").replace(":", "\\:") + "'" for x in (ass, fd))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", sound, "-vf", f"ass={ass}:fontsdir={fd}", "-map", "0:v", "-map", "1:a", "-t", f"{seconds:.3f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", *SH.CLEAN, "-movflags", "+faststart", out], check=True, timeout=900)
    return out

def cover_words(title):
    """Two or three words of the film's title, without its "What if you could"."""
    from whatifs import growth as GR
    core = re.sub(r"(?i)^\s*what\s+(if|happens\s+if|would\s+happen\s+if)\s+((you|your)\s+)?((could|can|were|was|woke\s+up\s+and)\s+)?", "", str(title or "")).strip(" ?!.") or str(title or "")
    w = GR.thumb_words(core, 3).split()
    return " ".join(w if len(w) >= 2 else str(title or "").strip(" ?!.").split()[-2:]).upper()

def cover(frame, title, path):
    """The strongest frame with two or three words on two lines at most, low in the picture and under the face, all between row 260 and row 1660 and inside the free width."""
    from PIL import Image, ImageDraw, ImageEnhance
    from whatifs import drawn as DR
    W, H = SIZE; im = ImageEnhance.Color(Image.open(frame).convert("RGB").resize(SIZE, Image.LANCZOS)).enhance(1.15); dr = ImageDraw.Draw(im); w = cover_words(title).split(); size = 240
    if len(w) > 2: w = [" ".join(w[:2]), w[2]] if len(w[0] + w[1]) <= len(w[1] + w[2]) else [w[0], " ".join(w[1:])]
    wide = lambda: max(dr.textlength(x, font=DR.font(size)) + 2 * (size // 14) for x in w)
    while size > 70 and (wide() > W - 2 * RIGHT or int(size * 1.12) * len(w) > 480): size -= 6
    from whatifs import clickrules as CK
    font = DR.font(size); step = int(size * 1.12); y = 1620 - step * len(w); lo, hi = CK.UPRIGHT_BAND[0] * H / CK.UPRIGHT_SIZE[1], CK.UPRIGHT_BAND[1] * H / CK.UPRIGHT_SIZE[1]
    while w:
        sw = size // 14; ys = [dr.textbbox(((W - dr.textlength(x, font=font)) / 2, y + i * step), x, font=font, stroke_width=sw) for i, x in enumerate(w)]
        box = [min(b[0] for b in ys), min(b[1] for b in ys), max(b[2] for b in ys), max(b[3] for b in ys)]
        if not CK.upright_faults((W, H), [("the words", box)]): break
        if box[3] > hi: y -= int(box[3] - hi) + 1
        elif box[1] < lo: y += int(lo - box[1]) + 1
        if (box[3] - box[1]) > (hi - lo) and size > 70: size = max(70, size - 6); font = DR.font(size); step = int(size * 1.12)
    for x in w:
        dr.text(((W - dr.textlength(x, font=font)) / 2, y), x, font=font, fill=(255, 210, 63), stroke_width=size // 14, stroke_fill=(23, 15, 28)); y += step
    im.save(path, quality=92); return path

def draw(sheet, wd, out):
    """The paper drawn upright (draw.mjs) and coded as one silent film."""
    frames = os.path.join(wd, "frames"); shutil.rmtree(frames, ignore_errors=True); js = os.path.join(wd, "paper.json")
    with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump(sheet, f)
    CG.run_draw(js, frames, 0, sheet["frames"], size=SIZE)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{sheet['fps']:g}", "-i", os.path.join(frames, "f%05d.jpg"), "-vf", CG.SHAPE, *CS._code(sheet["fps"]), out], check=True, timeout=1800)
    shutil.rmtree(frames, ignore_errors=True)
    return out


# ------------------------------------------------------------------ which film is next
def _state(lid):
    r = next((r for r in ST.rows(KIND) if r.get("id") == lid), None)
    try: d = json.loads((r or {}).get("json") or "{}")
    except ValueError: d = {}
    return {"made": d.get("made") or [], "now": d.get("now"), "no": d.get("no") or ""}

def _keep(lid, st, now=None): SPL._row(KIND, lid, now, json=SPL._js(st))

def films(now=None):
    """Our long films of the stage's road that are public on YouTube by now, the newest first."""
    from whatifs import shown as SHOWN
    now = now or now_utc()
    out = [r for r in store().rows("Specials") if r.get("kind") == SF.KIND and r.get("format") == "comic" and str(r.get("yt_id") or "").strip() and r.get("status") == "POSTED" and (t := SHOWN.public_hour(r, now)) is not None and t <= now]
    return sorted(out, key=lambda r: str(r.get("ts") or ""), reverse=True)

def views(ep):
    """The public views of that Short, 0 while none are on record."""
    from whatifs import lifetime as LIFE
    row = next((r for r in store().rows("Specials") if str(r.get("id")) == ep), None) or {}; vid = str(row.get("yt_id") or "").strip()
    seen = [LIFE.counted(r) for r in store().rows(LIFE.TAB) if vid and str(r.get("yt_id")) == vid]
    try: seen.append(float(row.get("views_7d") or 0))
    except ValueError: pass
    return max(seen, default=0)

def due(now=None, but=()):
    """The long film a scene job would work on now, "" = none. Reading only: the scene in the making; else the newest public film without one; else one whose only scene passed AGAIN_VIEWS.
    A film that waits for its hour keeps no other from its Short; but = the films this job found not public."""
    if not on(): return ""
    from whatifs import manage as MG
    if MG.paused(): return ""
    all_ = {str(r.get("id")) for r in ST.rows(KIND)}; got = [str(r["id"]) for r in films(now) if str(r["id"]) not in but]      # films(now) = those public by now
    begun = next((i for i in all_ if i not in but and _state(i)["now"]), "")
    if begun: return begun
    for lid in got:
        st = _state(lid)
        if not st["no"] and not any(not x.get("failed") for x in st["made"]) and len(st["made"]) < 2: return lid
    for lid in got:
        st = _state(lid); good = [x for x in st["made"] if not x.get("failed")]
        if not st["no"] and len(good) == 1 and views(good[0]["ep"]) >= AGAIN_VIEWS: return lid
    return ""


# ------------------------------------------------------------------ one scene, step by step
def run(lid, now=None, but=()):
    """The scene of film `lid` as far as this job carries it; a job that breaks off is taken up by the next. Never raises."""
    now = now or now_utc()
    if not on(): return {"ok": False, "skipped": "off"}
    try:
        out = _run(lid, now)
        if out.get("skipped") == NOT_PUBLIC and (other := due(now, (*but, lid))): return run(other, now, (*but, lid))      # one that is private or taken away keeps no other from its Short
        return out
    except Exception as x:
        log(f"scene of {lid}: the job broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200], "id": lid}

def _load(path):
    with open(path, encoding="utf-8") as f: return json.load(f)

def _run(lid, now):
    from whatifs import publicdoor as DOOR, publish as PUB, shorts2 as SH, storyrun as STR
    long_ = next((r for r in films(now) if str(r["id"]) == lid), None)
    if not long_: return {"ok": False, "skipped": "no public film of this id", "id": lid}
    if PUB.yt_status(long_["yt_id"]) != "public": return {"ok": False, "skipped": NOT_PUBLIC, "id": lid}
    st = _state(lid); film = {"id": lid}; wd = os.path.join(WORK, f"{lid}_scene"); src = os.path.join(wd, "film"); os.makedirs(src, exist_ok=True)
    have = SF._back(film, src, "script"); have.update(SF._back(film, src, "voice"))
    if not {"script", "voice"} <= set(have): st.update(no="its script and voices are not kept", now=None); _keep(lid, st, now); return {"ok": False, "why": st["no"], "id": lid}
    script, voice = _load(os.path.join(src, "script.json")), _load(os.path.join(src, "voice.json")); p = st["now"]
    if not p:
        if script.get("drawer") != "stage": st["no"] = "it was not drawn by our stage"
        elif not (c := choose(script, voice, [x["scene"] for x in st["made"]])): st["no"] = "no run of its lines holds a question and its answer with two in the picture" if not st["made"] else "no second scene can be cut of it"
        else: p = st["now"] = dict(c, ep=f"SH{now:%Y%m%d%H%M%S}", tries=0)
        _keep(lid, st, now)
        if not p: log(f"scene of {lid}: no Short can be cut of this film: {st['no']}", "INFO", lid); return {"ok": False, "why": st["no"] or "no second scene can be cut of it", "id": lid}
    ep = p["ep"]
    made_row = next((r for r in store().rows("Specials") if str(r.get("id")) == ep), None)
    if made_row and made_row.get("made"): return _closed(lid, st, p, now, {"ok": True, "id": ep, "did": "was made"})      # its row stands: Publishing and shorts2.hand_again have it from here
    ok, why = DOOR.may_start("short", now, form=STR.FORM)
    if ok: ok, why = SH._budget_ok(0.0, now)      # a scene costs no rupee of its own; the month's room for a Short is asked as for every Short
    if not ok: log(f"scene of {lid}: no room for a Short now: {scrub(why)[:200]}", "INFO", lid); return {"ok": False, "skipped": "no room", "why": str(why)[:200], "id": ep}
    if p["tries"] >= TRIES: return _closed(lid, st, p, now, {"ok": False, "id": ep, "why": f"{TRIES} tries did not finish it"}, failed=True)
    p["tries"] += 1; _keep(lid, st, now)
    one = {"id": ep}; silent = os.path.join(wd, "silent.mp4")
    if "silent" in SF._rows(one): SF._back(one, wd, "silent")
    else:
        draw(paper(script, voice, p), wd, silent); SF._store(one, "silent", wd, ["silent.mp4"])
    return _finish(lid, st, p, long_, script, voice, wd, src, silent, now)

def _closed(lid, st, p, now, out, failed=False):
    st["made"].append({"ep": p["ep"], "scene": p["scene"], "at": iso(now), **({"failed": str(out.get("why"))[:120]} if failed else {})}); st["now"] = None; _keep(lid, st, now)
    try: SF.clean(p["ep"])
    except Exception as x: log(f"scene of {lid}: its steps stay on the Drive: {scrub(x)[:120]}", "WARN", p["ep"])
    log(f"scene of {lid}: {out.get('why') or out.get('did') or 'made'} ({p['ep']})", "WARN" if failed else "INFO", p["ep"])
    return out

def title_of(long_title, p):
    """The Short's own title, never its long film's (two uploads under one title are taken for copies): the scene's question, when it is one."""
    q = " ".join(str(p.get("question") or "").split()).strip("\"' ")
    if q.endswith("?") and 12 <= len(q) <= 90 and q.lower() != str(long_title).strip().lower(): return q[0].upper() + q[1:]
    return f"{' '.join(str(long_title).split())[:80]} (one moment)"

def _shape(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
    return r.stdout.strip()

def _finish(lid, st, p, long_, script, voice, wd, src, silent, now):
    """The sound, the words, the cover, the checks of the file, its row, the door."""
    from whatifs import comicfilm as CF, ladder as LAD, publicdoor as DOOR, shorts2 as SH, storyrun as STR
    ep = p["ep"]; SF._back({"id": lid}, src, "film")
    said = units(script, voice, p); parts = pieces(voice, p); total = sum(n for _a, _b, n in parts)
    mix = cut_sound(os.path.join(src, "film.mp4"), parts, os.path.join(wd, "mix.wav"), loud=True)
    voices = cut_sound(os.path.join(src, "voice.wav"), parts, os.path.join(wd, "voice.wav"))
    out = join(silent, mix, captions(said, os.path.join(wd, "captions.ass")), os.path.join(wd, f"{ep}.mp4"), total)
    title = title_of(long_["title"], p); shot = os.path.join(wd, "cover.png")
    sheet = paper(script, voice, p); k = next((k for k, r in enumerate(sheet["shots"]) if r["row"] == p["s"]), 0); mid = (sheet["shots"][k]["from"] + sheet["shots"][k]["to"]) / 2 / FPS      # the middle of the strongest shot
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{mid:.3f}", "-i", silent, "-frames:v", "1", shot], check=True, timeout=300)
    cov = cover(shot, long_["title"], os.path.join(wd, "cover.jpg"))
    text = "\n".join(u["text"] for u in said)
    rec = {"ts": iso(now), "id": ep, "kind": "short", "title": title, "format": STR.FORM, "ask": "", "yt_id": "", "ig": "", "fb": "", "status": "MADE", "views_7d": "", "file": "", "premise": str(long_["title"])[:300], "hook": "story",
           "script": text, "sec": round(total, 2), "slate": f"{ST.MARK}{lid}.{p['scene']}", "turns": f"story_scene_of={lid};story_scene={p['scene']}",
           "line_map": json.dumps([[round(u["start"], 2), round(u["end"], 2), u["line"], "", False, u["text"][:40]] for u in said], separators=(",", ":"))}
    g = STR.gate(ep, "short", [("story_script", "", f"a scene of the public film {lid}, lines {p['i']} to {p['j']}, in the words its voices spoke", "a scene of ours that is whole and cut once")])
    from whatifs import handback as HB
    bad, found = STR.seen({"path": out}, text, ep)
    lost = CF.missed(out, voices, said)
    size = _shape(out); wrong = bad or ("" if size == f"{SIZE[0]},{SIZE[1]}" else f"its picture is {size or 'not read'}, not upright")
    gf = STR.gate(ep, "short_file", [("story_film", wrong, found, "an upright film of a story's length that moves and does not end in the dark"),
                                     ("story_sound", f"lines {lost} are not heard in the file" if lost else "", "every line is heard", "every spoken line is heard")])
    DOOR.record_stills(ep, "void", {"why": "NOT CHECKED: drawn by our stage, no model looked at these stills", "judge_looks": True, "long": lid})      # nobody looked, so no pass is written: the door's paid judge looks at the figures too
    rec.update(SH._keep_master(ep, out, cov, now))
    if not SH._not_checked((g, gf)): rec["checks"] = "pass"
    if not str(rec.get("file") or ""): return {"ok": False, "id": ep, "why": "its file was not kept in Drive: the next job makes it again"}      # no row: the drawn pictures are kept, only this step is made again
    SH._put(rec)
    try: LAD.enter(rec, hook_line=said[0]["text"] if said else "")      # 27 Dec 2026: without its step a file a person put up was passed over and its numbers were never read
    except Exception as x: log(f"Short {ep}: its ladder step was not written ({scrub(x)[:120]}) - the Short is kept", "WARN", ep)
    if not gf["ok"]: rec.update(SH._file_hold(rec, gf, True)); SH._put(rec)
    elif HB.by_hand(rec): rec["status"] = SH.HAND_WAITS; SH._put(rec)
    else:
        reviewed = sum(1 for r in SH._rows() if not SH._unmade(r) and not SH._kept(r))
        rec.update(SH._hand_over(rec, {"title": title, "beats": [{"line": u["text"]} for u in said]}, out, cov, reviewed, now, gates=(g, gf)))
    return _closed(lid, st, p, now, {"ok": True, "id": ep, "path": out, "status": rec.get("status"), "seconds": rec["sec"]})
