"""THE FILM'S TEASER: every upright Short cut out of a long film ends with 3 to 5 seconds that make a stranger want that whole film. See docs/CURRENT/SYSTEM.md."""
# JOB 109 (1 Jan 2027, the owner's order): today a Short simply stops and nobody learns that a whole film exists. Here, after the little story's own end (never shortened for it), comes a teaser of
# SCENE_TEASER_S seconds: a scene of the same film the Short did not show, the film's own sound coming up under the story's last ring, at most one sentence the film's narrator already speaks in the
# finished film (cut whole at word borders, never a bought voice), and one line FULL FILM: and the channel's name. Then the last picture turns into the first one as before (scenecut.join, back).
# It buys no painting, no clip and no voice; its one cheap look (role flash, at most LOOK_TOKENS, booked in the film's own stop) picks the sentence once and is kept on the Short's paper (p["tease"]),
# so a job killed at any second makes the same teaser again without a second look. Only while the film is public; a Short of a story of its own (storyshort.py) has no film and gets none.
# The ways of its picture, in this order: "a" an upright moving scene made for another Short of the film, "b" a tall painting of another one with the program's slow push (paintshot.film),
# "c" the film's own moving scene WHOLE across the width as a window, the same scene large, blurred and dark behind it. Never a wide scene cropped to upright.
from __future__ import annotations
import json, os, re, subprocess

from whatifs.core import S, iso, log, now_utc, parse_iso, scrub

LEAST_S, MOST_S, LEARNED_S = 3.0, 5.0, 2.0      # the teaser: 3 to 5 seconds; less than LEAST_S left under TOTAL_MOST = none; LEARNED_S where strangers leave at its first second
TOTAL_MOST = 58.0                                 # story and teaser together at most so long
SAY_S = (1.2, 4.5)                                # the narrator's sentence, by the voices' clock
EARLY = 0.8                                       # nothing of the teaser from the film's last fifth (its answer lives there)
LEAD_S, TAIL_S = 0.4, 0.3                         # the sentence begins so long into the teaser and ends at least so long before its end
RING_S = 0.25                                     # the film's sound comes up so long before the story's last frame, under its ring
BED_DB, BED_ALONE_DB = -14.0, -4.0                # the film's own sound under the sentence; where no sentence is said
LOOK_ROLE, LOOK_TOKENS, LOOK_MOST = "flash", 300, 5
MOVE_LEAST = 1.5                                  # mean change of grey level between pictures a quarter second apart: under it the window does not move clearly (ESTIMATED on drawn test pictures)
LEAVE_N, LEAVE_SHARE = 5, 0.5                     # five shown Shorts in a row where most who reached the teaser left within its first second: it becomes LEARNED_S
WORDS_Y, WORDS_PX = 1285, 96                      # the one line's foot row and its largest size: under a face, over the captions, inside the free width
LEARN_KIND, LEARN_ID = "filmteaser", "length"     # its row on tab Stories: {"short": true, "since": the hour it was said}
DANGER = frozenset("danger dangerous trap fire burn burning crash fall falling collapse explode explosion drown drowning dying die dies dead kill killed storm flood poison bomb monster hunt hunted chase chased caught lost trapped alone dark sink sinking".split())
SOLVED = frozenset("safe saved solved fixed over finally rescued escaped survived answer because".split())
PRONOUN = frozenset("he she it that him her his its they them their this".split())
LOOK_SYS = ("From numbered lines a film's narrator speaks, pick the ONE that makes a stranger who never saw the film want to see it: understood alone, a question or a danger it does not solve. "
            'Answer ONLY with JSON: {"pick": the number, or null when none is good}.')


def on(): return S("SCENE_TEASER_ON", bool)


def _narrator(who):
    from whatifs import breath as BR
    return BR._narrator(who)


# ------------------------------------------------------------------ when it is true
def true_now(long_, now=None, short_at=None, status=None):
    """The teaser's words are true: the film is public now, or its public hour lies before the Short's. A film taken back or held: never."""
    st = str((long_ or {}).get("status") or "").upper()
    if any(w in st for w in ("HELD", "TAKEN", "REMOVED", "DELETED", "BACK")): return False
    try:
        from whatifs import publish as PUB
        yt = status if status is not None else (PUB.yt_status(long_["yt_id"]) if str(long_.get("yt_id") or "").strip() else "")
    except Exception: yt = ""
    if yt == "public": return True
    at, then = parse_iso((long_ or {}).get("publish_at")), parse_iso(short_at) if isinstance(short_at, str) else short_at
    return bool(yt in ("private", "unlisted", "") and at and then and at <= then and "publish_at" in long_)


# ------------------------------------------------------------------ how long
def length(now=None):
    """The teaser's seconds: cell SCENE_TEASER_S (2 to 5), or LEARNED_S once strangers were seen to leave at its first second."""
    try: s = float(S("SCENE_TEASER_S", float) or 4.0)
    except (TypeError, ValueError): s = 4.0
    s = min(MOST_S, max(LEARNED_S, s))
    return LEARNED_S if learned_short(now) else s


def leaves(held):
    """From one Short's reading of where people leave ({"tease": [second, share there, share a second later]}): True = most who reached the teaser left within its first second, None = not read."""
    try: d = json.loads(held) if isinstance(held, str) else (held or {})
    except Exception: return None
    t = d.get("tease") if isinstance(d, dict) else None
    if not isinstance(t, list) or len(t) < 3 or t[1] is None or t[2] is None: return None
    try: at, after = float(t[1]), float(t[2])
    except (TypeError, ValueError): return None
    return at > 0 and after < LEAVE_SHARE * at


def learned_short(now=None, rows=None):
    """TRUE when the last LEAVE_N shown Shorts with a teaser each lost most of its viewers in its first second; said once in the log, never a card."""
    from whatifs import lifetime as LIFE
    from whatifs.core import safe_rows
    try: rows = rows if rows is not None else [r for r in safe_rows(LIFE.TAB) if r.get("kind") == "short"]
    except Exception: rows = []
    got = [(str(r.get("published") or ""), leaves(r.get("held"))) for r in rows]
    got = [x for x in sorted(got) if x[1] is not None][-LEAVE_N:]
    short = len(got) >= LEAVE_N and all(x[1] for x in got)
    try:
        from whatifs import setplan as SPL, storyshort as ST
        was = next((json.loads(r.get("json") or "{}") for r in ST.rows(LEARN_KIND) if str(r.get("id")) == LEARN_ID), {})
        if bool(was.get("short")) != short:
            SPL._row(LEARN_KIND, LEARN_ID, now or now_utc(), json=json.dumps({"short": short, "since": iso(now or now_utc())}))
            if short: log(f"Shorts: in the last {LEAVE_N} shown Shorts most who reached the teaser left within its first second: the teaser is now {LEARNED_S:g} seconds", "INFO")
    except Exception: pass
    return short


def start(video_key):
    """The second a Short's teaser begins, from its row (turns tease_at), 0 = it has none."""
    try:
        from whatifs.core import safe_rows
        r = next((r for r in safe_rows("Specials") if str(r.get("id")) == str(video_key)), {})
        m = re.search(r"(?:^|;)tease_at=([0-9.]+)", str(r.get("turns") or ""))
        return float(m[1]) if m else 0.0
    except Exception: return 0.0


# ------------------------------------------------------------------ the sentence
def _words(t): return re.findall(r"[A-Za-z']+", str(t or ""))


def alone(text, names=()):
    """Understood without the film: no he, she, it or that before its person is named in it."""
    w = _words(text); named = {str(n).lower() for n in names if n}
    from whatifs import scenecut as SC
    for i, x in enumerate(w):
        lw = x.lower()
        if lw in PRONOUN and not any(y.lower() in SC.PERSON_WORDS or y.lower() in named or (k > 0 and y[:1].isupper() and y.lower() not in PRONOUN) for k, y in enumerate(w[:i])): return False
    return True


def opens_up(line):
    """It ends on a question, or on a danger it does not solve."""
    said = str(line.get("say") or "").strip().rstrip("\"')]} ")
    if line.get("answer") or line.get("pay"): return False
    if said.endswith("?"): return True
    w = {x.lower() for x in _words(said)}
    return bool((w & DANGER or line.get("danger")) and not w & SOLVED)


def sentences(script, voice, p, used=(), film_s=None, most=SAY_S[1]):
    """The narrator's lines a teaser may say, best first (at most LOOK_MOST): [{"line", "t0", "t1", "text"}]."""
    from whatifs import scenecut as SC
    lines = script.get("lines") or []; at = SC.times(voice)
    end = film_s if film_s else max([b for _a, b in at.values()] or [0.0])
    mine = set(range(int(p.get("i", 0)), int(p.get("j", -1)) + 1)) | ({p["w"]} if p.get("pre") and isinstance(p.get("w"), int) else set())
    names = [x for l in lines for x in [l.get("who")] if x and not _narrator(x)] + list((script.get("names") or []))
    out = []
    for k, (a, b) in sorted(at.items()):
        if k >= len(lines) or k in mine or k in set(used): continue
        l = lines[k]
        if not _narrator(l.get("who")) or not SAY_S[0] <= b - a <= min(SAY_S[1], most) or b > EARLY * end: continue
        if not opens_up(l) or not alone(l.get("say"), names): continue
        out.append({"line": k, "t0": round(a, 3), "t1": round(b, 3), "text": str(l.get("say") or "").strip()})
    out.sort(key=lambda c: (not c["text"].rstrip("\"')]} ").endswith("?"), -len({x.lower() for x in _words(c["text"])} & DANGER), c["t0"]))
    return out[:LOOK_MOST]


def look(cands, lid, long_title="", ask=None):
    """ONE cheap look picks the best sentence or none: (line or None, asked). Booked in the film's own stop; no room or a failed call = none."""
    if not cands: return None, False
    from whatifs import comicfilm as CF, comicwrite as CW, governor as G, models as M, scenecut as SC
    prompt = f"Film: {long_title or 'untitled'}\n" + "\n".join(f"[{n}] {c['text'][:200]}" for n, c in enumerate(cands))
    try: need = CW.most(LOOK_ROLE, LOOK_SYS, prompt, LOOK_TOKENS)
    except Exception: need = CW.price(LOOK_ROLE, LOOK_TOKENS)
    if CF._had(lid) + need > SC._film_stop(lid) + 1e-9: log(f"teaser of {lid}: no room in the film's stop for its look: no sentence", "INFO", lid); return None, False
    ok, why = G.extras_allowed(need, kind="film", ref=lid)
    if not ok: log(f"teaser of {lid}: no look ({scrub(why)[:100]}): no sentence", "INFO", lid); return None, False
    try:
        raw = ask(LOOK_ROLE, LOOK_SYS, prompt) if ask else M.ask(LOOK_ROLE, LOOK_SYS, prompt, want_json=True, max_tokens=LOOK_TOKENS, temperature=0.2, episode=lid, fake_key="filmteaser_look")
        d = M.parse_json(raw) if isinstance(raw, str) else raw; n = d.get("pick") if isinstance(d, dict) else None
        return (cands[n]["line"] if isinstance(n, int) and not isinstance(n, bool) and 0 <= n < len(cands) else None), True
    except Exception as x:
        log(f"teaser of {lid}: its look failed ({type(x).__name__}: {scrub(x)[:100]}): no sentence", "WARN", lid); return None, True


# ------------------------------------------------------------------ the picture
def motion(path, a, b, vf=None):
    """How clearly the picture moves from second a to b: the largest mean grey change between pictures a quarter second apart (0 = still or unreadable)."""
    import numpy as np
    frames = []; t = a
    while t < b - 1e-6 and len(frames) < 12:
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", (vf + "," if vf else "") + "scale=96:96,format=gray", "-f", "rawvideo", "-"], capture_output=True, timeout=120)
        if len(r.stdout) == 96 * 96: frames.append(np.frombuffer(r.stdout, np.uint8).astype(float))
        t += 0.25
    return max([float(np.abs(x - y).mean()) for x, y in zip(frames, frames[1:])] or [0.0])


def _marks(script, voice, a, b):
    """What the film's paper marks in seconds a to b: deeds of its shots, strong faces, lines of danger or deed; -1 where its answer lies."""
    from whatifs import scenecut as SC
    lines = script.get("lines") or []; at = SC.times(voice); score = 0.0
    for k, (x, y) in at.items():
        if y <= a or x >= b or k >= len(lines): continue
        l = lines[k]
        if l.get("answer") or l.get("pay") or l.get("climax"): return -1.0
        score += 2 * bool(l.get("danger") or l.get("strike") or l.get("hurt")) + (str(l.get("tone") or "").lower() in SC.HOT_TONES)
    try:
        rows = script.get("rows") or []; sp = SC._spans(script, voice) if rows else []
        for k in SC._within(sp, round(a * SC.FPS), round(b * SC.FPS)):
            r = rows[k]; score += SC.deeds([r]) + 2 * any(q.get("face") in SC.STRONG for q in r.get("who") or [])
    except Exception: pass
    return score


def film_windows(script, voice, p, L, film_s, taken=()):
    """[(score, start)] of windows of the film L seconds long, best first: outside this Short and the spans in `taken`, inside the first four fifths, never where its answer lies."""
    from whatifs import scenecut as SC
    at = SC.times(voice); spans = [(float(p["t0"]), float(p["t1"]))] + [tuple(x) for x in taken]; out = []
    for x in sorted({round(v[0], 2) for v in at.values()}):
        a = max(0.0, x); b = a + L
        if b > EARLY * film_s or any(b > u and a < v for u, v in spans): continue
        s = _marks(script, voice, a, b)
        if s >= 0: out.append((s, a))
    return sorted(out, key=lambda z: (-z[0], z[1]))


def choose_picture(lid, st, p, script, voice, src, L, film_s, fetch=None, moves=None):
    """Where the teaser's picture comes from: {"way": "a", "ep", "skip", "film_at"} | {"way": "b", "pic", "film_at"} | {"way": "c", "film_at"} | None."""
    from whatifs import setfilm as SF
    moves = moves or motion
    others = [x for x in st.get("made") or [] if x.get("ep") != p.get("ep") and not x.get("failed") and isinstance(x.get("kept"), dict)]
    others.sort(key=lambda x: -_marks(script, voice, float(x["kept"].get("t0", 0)), float(x["kept"].get("t1", 0))))
    for x in others:      # (a) an upright moving scene made for another Short of this film
        k = x["kept"]; t0, t1 = float(k.get("t0", 0)), float(k.get("t1", 0))
        try: there = "silent" in SF._rows({"id": x["ep"]})
        except Exception: there = False
        if not there: continue
        path = (fetch or _fetch_silent)(x["ep"], src)
        if not path: continue
        tries = sorted(((s, o) for o in [n * 1.0 for n in range(0, max(1, int(t1 - t0 - L) + 1))] if t0 + o + L <= EARLY * film_s and (s := _marks(script, voice, t0 + o, t0 + o + L)) >= 0), key=lambda z: (-z[0], z[1]))
        for _s, o in tries[:4]:
            if moves(path, o, o + L) >= MOVE_LEAST: return {"way": "a", "ep": x["ep"], "skip": round(o, 3), "film_at": round(t0 + o, 3), "path": path}
    for x in others:      # (b) a tall painting of another Short, with the slow push the program already has
        k = x["kept"]; t0 = float(k.get("t0", 0))
        if t0 + L > EARLY * film_s: continue
        pics = list(((k.get("flow_up") or {}).get("fields") or {}).values())
        for pic in pics:
            path = os.path.join(src, pic)
            if not os.path.isfile(path) and fetch is None:
                try:
                    from whatifs import skins as SK
                    os.makedirs(os.path.dirname(path), exist_ok=True); SK._fetch(os.path.basename(pic), path)
                except Exception: pass
            if os.path.isfile(path): return {"way": "b", "pic": pic, "film_at": round(t0, 3), "ep": x["ep"]}
    film = os.path.join(src, "film.mp4"); taken = [(float(x["kept"]["t0"]), float(x["kept"]["t1"])) for x in others if "t0" in x["kept"]]
    for _s, a in film_windows(script, voice, p, L, film_s, taken)[:6]:      # (c) the film's own moving scene, whole, as a window
        if moves(film, a, a + L) >= MOVE_LEAST: return {"way": "c", "film_at": round(a, 3)}
    return None


def _fetch_silent(ep, src):
    from whatifs import setfilm as SF
    d = os.path.join(src, f"tease_{ep}"); os.makedirs(d, exist_ok=True)
    try: SF._back({"id": ep}, d, "silent")
    except Exception as x: log(f"teaser: the upright scene of {ep} did not come down ({type(x).__name__})", "WARN", ep); return ""
    f = os.path.join(d, "silent.mp4"); return f if os.path.isfile(f) else ""


def _rate(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
        n, d = (int(x) for x in r.stdout.strip().split("/")); return n / d if d else 30.0
    except Exception: return 30.0


WINDOW_VF = ("[0:v]split[b][f];[b]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:2,eq=brightness=-0.28:saturation=0.8[bb];"
             "[f]scale=1080:-2[ff];[bb][ff]overlay=0:(H-h)/2-140,format=yuv420p,fps={fps}[v]")      # the window sits a little above the middle: the captions and the one line stand under it


def draw(t, src, wd, fps, draw_painting=None):
    """The teaser's silent picture, 1080 x 1920, t["s"] seconds at the story's rate: its path."""
    out = os.path.join(wd, "tease.mp4"); L = float(t["s"]); way = t["way"]
    enc = ["-t", f"{L:.3f}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out]
    if way == "a":
        path = t.get("path") if t.get("path") and os.path.isfile(t["path"]) else _fetch_silent(t["ep"], src)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t['skip']:.3f}", "-i", path, "-vf", f"scale=1080:1920,tpad=stop_mode=clone:stop_duration={L + 1:.2f},fps={fps:g}", *enc], check=True, timeout=600)
    elif way == "b":
        if draw_painting: draw_painting(t, src, out, fps)
        else:
            from whatifs import flowplan as FP, paintcut as PC, paintshot as PS
            Q = PS.film([PS.place(t["pic"])], secs=L, camera={"push": [1, 1]}, w=1080, h=1920, fps=round(fps) or 30)      # as flowplan.short stands an upright painting: set down, slowly pushed in
            Q["layers"][0]["shift"] = [0, FP._lower(os.path.join(src, t["pic"]))]
            PC.draw([Q], src, wd, out)
    else:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t['film_at']:.3f}", "-i", os.path.join(src, "film.mp4"), "-filter_complex", WINDOW_VF.format(fps=f"{fps:g}") + f";[v]tpad=stop_mode=clone:stop_duration={L + 1:.2f}[o]", "-map", "[o]", *enc], check=True, timeout=600)
    return out


def _join_picture(story, tease, fps, out):
    """The story's silent picture, then the teaser's: one file, no black between them."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", story, "-i", tease, "-filter_complex", f"[0:v]fps={fps:g},setsar=1,format=yuv420p[a];[1:v]fps={fps:g},scale=1080:1920,setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]",
                    "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True, timeout=900)
    return out


# ------------------------------------------------------------------ the sound
def _pieces(t, total):
    """[(from, to, seconds)] of the film's sound: the teaser's sentence after LEAD_S, filled to its length."""
    if t.get("line") is None: return [(0.0, 0.0, t["s"])]
    return [(0.0, 0.0, LEAD_S), (t["t0"], t["t1"], round(t["s"] - LEAD_S, 4))]


def sound(src, parts, t, wd, total):
    """(mix, voices): the story's own pieces, then the teaser's sentence; the film's own sound of the teaser's scene comes up RING_S under the story's end. The whole at the Shorts' loudness."""
    from whatifs import scenecut as SC
    film, vo = os.path.join(src, "film.mp4"), os.path.join(src, "voice.wav")
    talk = SC.cut_sound(film, list(parts) + _pieces(t, total), os.path.join(wd, "tease_talk.wav"))
    a = max(0.0, float(t["film_at"]) - RING_S); bed = SC.cut_sound(film, [(0.0, 0.0, round(total - RING_S, 4)), (a, a + t["s"] + RING_S, round(t["s"] + RING_S, 4))], os.path.join(wd, "tease_bed.wav"))
    db = BED_DB if t.get("line") is not None else BED_ALONE_DB; raw = os.path.join(wd, "tease_mix.raw.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", talk, "-i", bed, "-filter_complex",
                    f"[1:a]volume={db:g}dB,afade=t=in:st={max(0.0, total - RING_S):.3f}:d={RING_S + 0.3:.3f}[b];[0:a][b]amix=inputs=2:normalize=0:duration=first,aresample=48000[o]", "-map", "[o]", raw], check=True, timeout=600)
    mix = SC.cut_sound(raw, [(0.0, total + t["s"], total + t["s"])], os.path.join(wd, "mix.wav"), loud=True)
    voices = SC.cut_sound(vo, list(parts) + _pieces(t, total), os.path.join(wd, "voice.wav"))
    for f in (talk, bed, raw):
        try: os.remove(f)
        except OSError: pass
    return mix, voices


def unit(t, voice, script, total):
    """The teaser's sentence on the Short's clock, as scenecut.units gives a line; None = none is said."""
    if t.get("line") is None: return None
    u = next((u for u in voice["units"] if int(u["line"]) == int(t["line"]) and u.get("words")), None)
    if not u: return None
    shift = total + LEAD_S - float(t["t0"]); words = [{"w": w["w"], "s": round(w["s"] + shift, 3), "e": round(w["e"] + shift, 3)} for w in u["words"]]
    return {"line": int(t["line"]), "who": u.get("who") or "", "text": str(script["lines"][int(t["line"])]["say"]), "start": words[0]["s"], "end": words[-1]["e"], "words": words}


def words_line(t, total):
    """The one line on screen, as scenecut.captions takes a small writing: (from, to, words, x, y, anchor)."""
    name = " ".join(str(S("CHANNEL_NAME") or "").split()); text = f"FULL FILM: {name.upper()}" if name else "FULL FILM ON YOUTUBE"
    from whatifs import scenecut as SC, shortab as AB
    W, H = SC.SIZE; px = AB._fit(text, WORDS_PX, W - 2 * SC.EDGE, W, H, AB.measure(H))      # one line inside the free width: the right 15 per cent holds the apps' buttons
    return (round(total, 3), round(total + t["s"], 3), f"{{\\fs{px}\\b1\\1a&H00&\\3a&H00&\\bord5}}{text}", 540, WORDS_Y, 2)


def turns(p):
    """What the row keeps of it in its turns: ;tease=a|b|c;tease_at=its start second;tease_line=the film's line used ('' = none)."""
    t = (p or {}).get("tease") or {}
    if not t.get("way"): return ""
    return f";tease={t['way']};tease_at={t['at']:.2f};tease_line={'' if t.get('line') is None else t['line']}"


def small(p):
    """The one line on screen, in the list scenecut.captions takes ([] = no teaser)."""
    t = (p or {}).get("tease") or {}
    return [words_line(t, float(t["at"]))] if t.get("way") else []


def extra(p):
    """The seconds a Short's teaser adds to its story (0 = none)."""
    t = (p or {}).get("tease") or {}
    return float(t.get("s") or 0) if t.get("way") else 0.0


# ------------------------------------------------------------------ the whole
def plan(lid, st, p, long_, script, voice, src, total, keep=None, now=None, ask=None, fetch=None, moves=None, status=None):
    """The teaser of this Short, decided once and kept on its paper (p["tease"]): {"way", "s", "at", "film_at", "line", "t0", "t1", ...} or {"no": why}."""
    if not on(): return {"no": "off"}
    if not true_now(long_, now, status=status): return {"no": "its film is not public"}      # asked every time, never kept: a film taken back or held has no teaser from then on
    room = TOTAL_MOST - total
    if room < LEAST_S: return {"no": f"only {max(0.0, room):.1f} s are left under {TOTAL_MOST:g} s"}
    t = p.get("tease") if isinstance(p.get("tease"), dict) else {}
    if t.get("no"): return t
    if t.get("way"):      # made before (a job killed after it, or a mend): the same teaser, on this story's own clock
        s = round(min(float(t["s"]), room), 3); line = t.get("line") if t.get("line") is not None and float(t["t1"]) - float(t["t0"]) + LEAD_S + TAIL_S <= s + 1e-6 else None
        p["tease"] = t = dict(t, at=round(total, 3), s=s, **({} if line is not None else {"line": None, "t0": None, "t1": None}))
        return t
    def no(why): p["tease"] = dict(t, no=why); keep and keep(); log(f"Short {p.get('ep')}: no teaser: {why}", "INFO", p.get("ep")); return p["tease"]
    from whatifs import scenecut as SC
    at = SC.times(voice); film_s = max([b for _a, b in at.values()] or [0.0])
    L = min(length(now), room, MOST_S); learned = L <= LEARNED_S
    if "look" not in t:      # ONE look a Short, kept before anything else: a job killed after it never asks again
        used = [x["kept"]["tease"]["line"] for x in st.get("made") or [] if isinstance(x.get("kept"), dict) and isinstance(x["kept"].get("tease"), dict) and x["kept"]["tease"].get("line") is not None]
        cands = sentences(script, voice, p, used, film_s, most=min(room, MOST_S) - LEAD_S - TAIL_S if not learned else L - LEAD_S - TAIL_S)
        k, asked = look(cands, lid, str(long_.get("title") or ""), ask=ask)
        c = next((c for c in cands if c["line"] == k), None)
        t = dict(t, look={"asked": asked, "of": len(cands)}, line=k if c else None, t0=c["t0"] if c else None, t1=c["t1"] if c else None)
        p["tease"] = t; keep and keep()
    if t.get("line") is not None and not learned: L = min(room, MOST_S, max(L, float(t["t1"]) - float(t["t0"]) + LEAD_S + TAIL_S))
    if t.get("line") is not None and float(t["t1"]) - float(t["t0"]) + LEAD_S + TAIL_S > L + 1e-6: t = dict(t, line=None, t0=None, t1=None)
    pic = choose_picture(lid, st, p, script, voice, src, L, film_s, fetch=fetch, moves=moves)
    if not pic: return no("no scene of the film that this Short did not show moves clearly")
    t = dict(t, **{k: v for k, v in pic.items() if k != "path"}, s=round(L, 3), at=round(total, 3))
    p["tease"] = t; keep and keep()
    if pic.get("path"): t = dict(t, path=pic["path"])
    return t


def add(lid, st, p, long_, script, voice, wd, src, silent, mix, voices, said, parts, total, keep=None, now=None):
    """scenecut._finish's one step between the story's sound and its join: (silent, mix, voices, said, total) with the teaser, or unchanged where there is none. Never raises."""
    try:
        t = plan(lid, st, p, long_, script, voice, src, total, keep=keep, now=now)
        if not t.get("way"):
            if isinstance(p.get("tease"), dict): p["tease"].pop("way", None)      # a film taken back since, or a story grown too long: its row and its words name no teaser it does not have; the look is kept
            return silent, mix, voices, said, total
        fps = _rate(silent); pic = draw(t, src, wd, fps)
        joined = _join_picture(silent, pic, fps, os.path.join(wd, "silent_teased.mp4"))
        mix, voices = sound(src, parts, t, wd, total)
        u = unit(t, voice, script, total)
        return joined, mix, voices, [*said, u] if u else said, round(total + float(t["s"]), 3)
    except Exception as x:
        log(f"Short {p.get('ep')}: its teaser was left out ({type(x).__name__}: {scrub(x)[:120]})", "WARN", p.get("ep"))
        if isinstance(p.get("tease"), dict): p["tease"].pop("way", None); p["tease"]["no"] = f"it broke: {type(x).__name__}"
        keep and keep()
        from whatifs import scenecut as SC
        return silent, SC.cut_sound(os.path.join(src, "film.mp4"), parts, os.path.join(wd, "mix.wav"), loud=True), SC.cut_sound(os.path.join(src, "voice.wav"), parts, os.path.join(wd, "voice.wav")), said, total
