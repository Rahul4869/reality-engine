"""THE TRUE HOUR: our own long films joined into one film of about an hour: the best one starts it at once, a new bridge stands between two films and a new end after the last. See docs/CURRENT/SYSTEM.md."""
# Called by setfilm.due / setfilm.run (special --kind set), after the comic films were asked. comicfilm.py is the model: every step is kept in his Drive (setfilm._store) before the next is paid, a paid call
# says so on the paper first (p["out"]), and the next job on an empty disk goes on from there. Its row on Specials is a long film's ("setfilm"), format "hour": its check is code (setjudge -> verdict), and it goes
# to YouTube by comicfilm.send (the door, the declaration, the hour of posting, one long film a day). Waits = the next job goes on; Held = one card, never again.
from __future__ import annotations
import datetime as dt, itertools, json, math, os, re, subprocess

from whatifs.core import GoogleSignInDead, S, WORK, _swallowed, disk_full, iso, log, now_utc, our_fault, parse_iso, scrub, store
from whatifs import comicfilm as CF, setfilm as SF, setplan as SPL, storyshort as ST

PAPER, FORMAT, MARK = "hourfilm", "hour", "HR"      # its papers on tab Stories, the format of its row, its id's beginning
KIND = SF.KIND
Held, Waits = SF.Held, SF.Waits
class CheckNo(Held): """The check of the finished file said no: the door told him (publicdoor._set_failed), so no second card."""
TAKE_MOST = 9                   # seven (cell HOUR_FILMS) to nine films
AGE_DAYS, APART_DAYS = 3, 28    # a film stands so long on YouTube first; so long between two joined films
BRIDGE_S, END_S = (5.0, 9.0), 15.0      # no new part before the first film: who clicked its cover gets it at once
BLINK_S, PAD_S = 0.4, 0.4       # the black before and after a bridge; a new picture stays so much longer than its words
FAST_MOST = 1.2                 # words that run over their seconds are spoken so much faster at most: never bought again
WORDS = {"bridge": (12, 20), "end": (16, 34)}      # spoken words of each new part (comicwrite: 2.8 a second)
NAME_MOST = 19                  # letters of a story's name in the title: two of them always fit into TITLE_MOST
TITLE_MOST = 90
TRIES = 3                       # tries of the one writing call
JOBS_MOST = 30                  # the jobs one joined film gets: more than it has kept steps (of nine films: words, nine voices, nine pictures, covers, record)
WAITS_HOURLY, WAITS_MOST = 12, 30      # waits in a row (money apart) with no step kept between them: so many hour by hour, then one try a day and he is told; at the last it is given up
REST_H = 24.0                   # after a job that found no money for it
LETTERS = 2000                  # the letters of its voice, as the estimate reckons them
WRITE_INR = 8                   # the writing call at its usual size
MINUTES = {"words": 10, "voice": 5, "pictures": 10, "join": 45}      # what the job must still have for the step: an ESTIMATE, no such film was made yet
SIZE, FPS, RATE = (1920, 1080), 25, 48000      # our stage's own picture and frames
PLACE, SPOT = "hill", "rail_mid"      # the quiet place of the stage at night: nobody else is there (stagerows.LIFE)


# ------------------------------------------------------------------ its papers
def _list(v):
    try: d = json.loads(v or "[]"); return d if isinstance(d, list) else []
    except (TypeError, ValueError): return []

def papers(): return [(r, CF._js(r)) for r in ST.rows(PAPER)]
def current(): return next((d for r, d in papers() if not str(r.get("short_id") or "").strip()), None)
def _keep(p, now=None): SPL._row(PAPER, p["id"], now, json=SPL._js(p))
def _close(p, how, now): p["closed"] = iso(now); SPL._row(PAPER, p["id"], now, short_id=str(how)[:200], json=SPL._js(p))
def _sent(p, what): p["out"] = what; _keep(p)      # a paid call goes out now: the paper says so first
def _back_in(p): p.pop("out", None); _keep(p)
def used(): return {f for r, d in papers() if str(r.get("short_id") or "").startswith("made") for f in d.get("films") or []}
def _special(fid): return next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None)
def _row(row): store().append("Specials", [row])


# ------------------------------------------------------------------ when, which films, in what order
def _public(rows):
    """Those of these films that are public on YouTube by its own record (spinoff._on_youtube), flagged by nobody and not taken back by him."""
    from whatifs import publicdoor as DOOR, spinoff as SPO
    from whatifs.org import risk as RISK
    flagged = {str(r.get("new")) for r in RISK._rows(store()) if r.get("key") == "platform_flag"}
    rows = [r for r in rows if str(r.get("yt_id")) not in flagged and not DOOR.his_refusal(r["id"], str(r.get("status") or ""))]
    return SPO._on_youtube(rows)[0] if rows else []

def _still_public(rows):
    """Are they all still public? Waits when not one came back: then YouTube was not read, and nothing is given up for that."""
    got = len(_public(rows))
    if not got: raise Waits("YouTube's record of its films could not be read")
    return got == len(rows)

def figures(row, life):
    """(is a minutes figure kept, minutes watched for a view, views) of one long film by what the tabs keep: tab Lifetime's days [day, views, engaged, views times share watched, ...], else the views alone."""
    from whatifs import lifetime as LIFE
    mine = [r for r in life if str(r.get("video_key")) == str(row.get("id")) or str(r.get("yt_id")) == str(row.get("yt_id"))]
    days = [d for r in mine for d in _list(r.get("days"))]; v, w = sum(d[1] for d in days), sum(d[3] for d in days); sec = float(row.get("sec") or 0)
    views = max([float(LIFE.counted(r)) for r in mine] + [float(re.sub(r"[^\d.]", "", str(row.get("views_7d") or "")) or 0)])
    return (1, w / v * sec / 60, views) if v > 0 and sec > 0 and LIFE.share_ok(v) else (0, 0.0, views)

def long_in_hand(now):
    """Is a long film in the making, at its check, on its way, or waiting for its hour?"""
    from whatifs import governor as G, publicdoor as DOOR
    if CF.current() or CF.unsent(now) or G.begun_films(): return True
    for r in store().rows("Specials"):
        if r.get("kind") != KIND or r.get("format") == SF.ALONE: continue
        at = parse_iso(CF._tried(str(r.get("id"))).get("at"))
        if at and at > now: return True
        if not str(r.get("yt_id") or "").strip() and r.get("status") in (DOOR.NO_VERDICT, CF.SENDING): return True
    return False

def lately(now):
    """Was the last joined film, made or given up, less than APART_DAYS ago?"""
    t = [parse_iso(x) for _r, d in papers() for x in (d.get("closed"), CF._tried(str(d.get("id"))).get("at")) if x]
    return bool(t) and now - max(t) < dt.timedelta(days=APART_DAYS)

def ready(now):
    """The films a new joined film would take, the best first; [] = none is to be made now. Reading only."""
    from whatifs import shown as SHOWN
    if lately(now) or long_in_hand(now): return []
    stage = {d.get("id") for _r, d in CF.papers() if d.get("pictures_all") == 0}      # our stage buys no picture (comicfilm.wanted)
    gone = used(); least = max(S("SET_PARTS_MIN", int), S("HOUR_FILMS", int))      # never fewer than the chapters its check asks (setjudge.chapters)
    got = [r for r, t in SHOWN.long_films(now) if r.get("format") == CF.FORMAT and r["id"] in stage and r["id"] not in gone and now - t >= dt.timedelta(days=AGE_DAYS)]
    got = _public(got) if len(got) >= least else []
    if len(got) < least: return []
    from whatifs import lifetime as LIFE
    life = store().rows(LIFE.TAB)
    return sorted(got, key=lambda r: figures(r, life), reverse=True)[:TAKE_MOST]

def arrange(best):
    """best = the films, the best first. Best first, second best second, the weakest in the middle, a strong one last; the others fall to the middle and rise again."""
    n = len(best)
    if n < 4: return list(best)
    mid = n // 2; out = [None] * n; out[0], out[1], out[-1], out[mid] = best[0], best[1], best[2], best[-1]
    ends = itertools.zip_longest(range(n - 2, mid, -1), range(2, mid))
    for at, x in zip([a for pair in ends for a in pair if a is not None], best[3:-1]): out[at] = x
    return out

def apart(order, words):
    """Two films with the same "engine" and "palette" are never neighbours while another order avoids it. Among such orders: the fewest films moved off the four named places, then the fewest neighbours
    that share one of the two words, then the order nearest the plain one. words = {film: {"engine", "palette"}}."""
    n = len(order); same = lambda a, b, k: bool(words.get(a, {}).get(k)) and words.get(a, {}).get(k) == words.get(b, {}).get(k)
    pair = {(a, b): (same(a, b, "engine") and same(a, b, "palette"), same(a, b, "engine") or same(a, b, "palette")) for a in order for b in order}
    if not any(pair[x][1] for x in zip(order, order[1:])): return list(order)
    home = {x: i for i, x in enumerate(order)}; named = (0, 1, n // 2, n - 1)
    def cost(o):
        near = [pair[x] for x in zip(o, o[1:])]
        return sum(b for b, _a in near), sum(o[i] != order[i] for i in named), sum(a for _b, a in near), sum(abs(i - home[x]) for i, x in enumerate(o))
    return list(min(itertools.permutations(order), key=cost))

def begin(now):
    """A new paper: its films in their order, and where the two best stand in it. None = nothing is to be made."""
    got = ready(now)
    if not got: return None
    words = {r.get("id"): CF._js(r) for r in ST.rows(CF.REC)}; best = [r["id"] for r in got]; order = apart(arrange(best), words)
    p = {"id": f"{MARK}{now:%Y%m%d%H%M%S}", "films": order, "best": [order.index(best[0]), order.index(best[1])], "jobs": 0, "tries": 0}
    _keep(p, now); return p


# ------------------------------------------------------------------ the money
def draw_inr():
    """The drawing minutes: GitHub draws free while the code is public (machine_time); else a quarter of one long film's drawing (stagejob.JOB_USD)."""
    from whatifs import stagejob as SJ
    return 0.0 if str(S("REPO_VISIBILITY") or "").strip().lower() == "public" else SJ.JOB_USD["machines"] / 4 * S("USD_INR", float)

def writing_inr():
    """The writing call at its usual size and price."""
    from whatifs import comicwrite as CW
    role, system = CW.ROLE["words"][0], CW._system(ASK)
    return CW.price(role, (CW._in(system, ""), CW.sized(role, WRITE_INR, system, "")))

def voice_inr(letters):
    """So many letters spoken, at the long films' price (comicfilm.voice_inr, by the seconds they take)."""
    from whatifs import eleven as EL
    return CF.voice_inr(letters / EL.chars(1.0))

def _pays(p, what, need, rest=0.0):
    """THE MONEY STOP (this film is none of the long films the month owes, so each of them keeps its money: owed=False) before every paid call, and once before the first for the whole estimate: what is spent and ordered for this film + this + what is still to come stays under HOUR_MAX_INR; then the month's
    own door (governor.extras_allowed), as for every film."""
    from whatifs import governor as G
    had, most = CF._had(p["id"]), S("HOUR_MAX_INR", float)
    if had + need + rest > most + 1e-9: raise Held(f"money: Rs {had:.0f} are spent or out, {what} costs Rs {need:.0f} and Rs {rest:.0f} are still to come; Rs {most:.0f} is the most")
    ok, why = G.extras_allowed(need + rest, kind="film", ref=p["id"], owed=False)
    if not ok: raise Waits(f"money: {why}")


# ------------------------------------------------------------------ the new words: one call of the comic writer's role, in its prompt style, three tries at most
ASK = """STEP: THE TRUE HOUR. %(n)d of our films are joined into one film of about an hour, in the order below. Write ONLY the new words between them; the narrator speaks all of them. Answer ONLY with this JSON:
{"bridges": [[lines], ... %(b)d of them], "end": [lines], "choice": [a, b], "names": ["story %(one)d in a few words", "story %(two)d in a few words"]}
The film starts with story 1 itself: no word stands before it.
- bridge k, between story k and story k+1: %(bridge)s words; it carries one thing or thought out of story k into the first picture of story k+1, where the hero stands beside the thing named there. The FIRST bridge also promises something of story %(n)d, the LAST one, that one wants to wait for.
- "end": %(end)s words; it keeps the first bridge's promise, and its last line asks the viewer one choice between two of the stories, "... this or that?"; "choice" names the two by number.
- "names": stories %(one)d and %(two)d as a title would call them, at most %(name)d letters each.
- Plain and clear. No greeting; no request to subscribe, like, comment or share."""

def thing_of(rec):
    """One thing of a film's own pictures, the first that can stand somewhere else (no fixture of a room), else its carrier."""
    from whatifs import stagerows as SR
    fixed = {x for e in SR.catalogue().values() for x in (*e["things"], *e["put"], *e["walls"], *e["spots"])}
    return next((t["what"] for r in rec.get("rows") or [] for t in r.get("things") or [] if t.get("what") and t["what"] not in fixed), "") or str((rec.get("paper") or {}).get("carrier") or "note")

def _told(films):
    out = ["THE STORIES, in the order the film shows them:"]
    for n, f in enumerate(films, 1):
        said = [str(l.get("say") or "") for l, (t, _e) in zip(f["rec"]["lines"], f["times"]) if t < f["cut"]]
        out.append(f"STORY {n}: '{f['row'].get('title')}'. Its first line: \"{(said or [''])[0]}\" Its last lines: \"{' '.join(said[-3:])}\" Its carrier: {(f['rec'].get('paper') or {}).get('carrier') or 'none'}."
                   + (f" The picture before it: the hero beside this thing: {f['thing']}." if n > 1 else ""))
    return "\n".join(out)

def word_faults(w, n):
    """[why] the new words may not be spoken; [] = they may. The word checks are those of the other films (comicwrite.counts): the words of a line, machine phrases, nothing unsafe."""
    from whatifs import clickrules as CK, comicwrite as CW, filmlaws as FL, wordcheck as WC
    if not isinstance(w, dict): return ["the answer is no JSON object"]
    br = w.get("bridges")
    if not isinstance(br, list) or len(br) != n - 1:
        got = len(br) if isinstance(br, list) else 0
        return [f"there must be {n - 1} bridges, you gave {got}: " + (f"bridge {got + 1} to {n - 1} are missing" if got < n - 1 else f"{got - n + 1} too many")]
    F, every = [], []
    for what, lines in [*[("bridge", x) for x in br], ("end", w.get("end"))]:
        if not isinstance(lines, list) or not lines or not all(isinstance(x, str) and x.strip() for x in lines): F.append(f"the {what} is not a list of lines"); continue
        lo, hi = WORDS[what]; c = sum(len(x.split()) for x in lines); every += lines
        if not lo <= c <= hi: F.append(f"a {what} of {c} words, not {lo} to {hi}")
    names = w.get("names"); ch = w.get("choice")
    if not (isinstance(names, list) and len(names) == 2 and all(isinstance(x, str) and 0 < len(x.strip()) <= NAME_MOST for x in names) and names[0] != names[1]): F.append(f"\"names\" must be two different names of at most {NAME_MOST} letters")
    else: every += names
    F += [f"slop: '{s}'" for x in every for s in ST.slop(x)]
    F += [f"unsafe: {kind}, {where}" for kind, where in WC.hard({"title": "", "beats": [{"line": x} for x in every]})]
    F += [f"a greeting or a request to the viewer: '{x[:40]}'" for x in every if FL.ASK.search(x) or CK.GREETING.search(x) or CK.REQUEST.search(x)]
    F += [f"a word of the old show: {x}" for x in SPL.old_show(*every)] + [f"not plain ASCII: '{x[:40]}'" for x in every if not x.isascii()]
    end = w.get("end")
    if isinstance(end, list) and end and not (str(end[-1]).rstrip().endswith("?") and " or " in str(end[-1])): F.append("the end's last line must ask one choice: \"... this or that?\"")
    if not (isinstance(ch, list) and len(ch) == 2 and ch[0] != ch[1] and all(type(x) is int and 1 <= x <= n for x in ch)): F.append("\"choice\" must be two different story numbers")
    return F

def _write(p, films):
    """The new words. Each try is paid once and counted on the paper before it goes out; after TRIES the join is given up."""
    from whatifs import comicwrite as CW, drift as DR, models as M
    n = len(films); one, two = (i + 1 for i in p["best"]); role = CW.ROLE["words"][0]; prompt = _told(films)
    system = CW._system(ASK % dict({k: "%d to %d" % v for k, v in WORDS.items()}, n=n, b=n - 1, one=one, two=two, name=NAME_MOST))
    from whatifs import tellkind as TK
    system = TK.for_step(system, "hour", None, prompt)      # the one viewer with his age
    w = None
    while int(p.get("tries") or 0) < TRIES:
        SF._clock(MINUTES["words"]); msg = prompt + (CW.AGAIN.format(why=p["why"]) if p.get("why") else "")
        if int(p.get("tries") or 0) == TRIES - 1:      # the third asking: the exact list of what is missing, not the same words again
            got = len(w["bridges"]) if isinstance(w, dict) and isinstance(w.get("bridges"), list) else 0
            missing = [f"bridge {k}" for k in range(got + 1, n)] or [f"bridge {n} onwards is one too many"]
            msg += "\nWHAT IS MISSING, exactly: " + ", ".join(missing) + "."
        mt = CW.sized(role, WRITE_INR, system, msg)
        _pays(p, "its new words", CW.most(role, system, msg, mt), voice_inr(LETTERS) + draw_inr())
        p["tries"] = int(p.get("tries") or 0) + 1; _sent(p, "words")
        try: w = CW._json(CW._door(role, msg, system=system, max_tokens=mt, episode=p["id"], step="hour")); bad = word_faults(w, n)
        except (M.Truncated, ValueError) as e: w = None; bad = [scrub(e)[:160]]
        except RuntimeError as e:
            if DR.away(e) or isinstance(e, M.LaneClosed) or re.search(r"monthly budget cap|\bno \w+ today\b", str(e), re.I): p["tries"] -= 1; _back_in(p); raise Waits(f"the writer did not answer ({scrub(e)[:120]})")
            w = None; bad = [scrub(e)[:160]]
        if not bad: return w
        p["why"] = "; ".join(bad)[:300]; _back_in(p)
    raise Held(f"its new words did not pass the word checks in {TRIES} tries ({str(p.get('why'))[:160]})")


# ------------------------------------------------------------------ the voice and the pictures
def _voice(p, k, lines, wd, have, later):
    """Part k spoken by the narrator of the films, kept at once: ({"seconds", "units"}, its wave). later = the letters still to be spoken after it."""
    import shutil
    from whatifs import storyvoice as SV, voice as V
    js, wav = (os.path.join(wd, f"voice{k}.{e}") for e in ("json", "wav"))
    if f"voice{k}" not in have:
        SF._clock(MINUTES["voice"]); _pays(p, "its voice", CF.voice_inr(sum(len(x.split()) for x in lines) / ST.WPS, most=True), voice_inr(later) + draw_inr())
        _sent(p, f"voice{k}")
        try: v = SV.speak(CF._story([{"say": x, "who": ""} for x in lines]), p["id"], os.path.join(wd, f"say{k}"))
        except V.NewVoiceOnce as e: _back_in(p); raise Waits(f"the voice seller did not answer ({scrub(e)[:120]})")
        except ST.Held as e: _back_in(p); raise Held(f"its voice: {scrub(e)[:160]}")
        if v.get("left_out"): raise Held("a line of its new words was not spoken")
        shutil.copyfile(v["wav"], wav)
        with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump({"seconds": v["seconds"], "units": v["timeline"]["units"]}, f)
        SF._store(p, f"voice{k}", wd, [os.path.basename(js), os.path.basename(wav)]); _back_in(p)
    with open(js, encoding="utf-8") as f: return json.load(f), wav

def _fit(sec, lo, hi):
    """(frames of a new picture, how much faster its words are spoken) so that it lasts lo to hi seconds."""
    fast = max(1.0, sec / (hi - PAD_S))
    if fast > FAST_MOST: raise Held(f"its new words take {sec:.0f} s, over the {hi:.0f} s they may")
    return round(max(lo, sec / fast + PAD_S) * FPS), fast

def shot(thing):
    """The one shot under a new part: the hero in the quiet place at night, the camera coming slowly nearer; at a bridge the next film's thing beside him."""
    return {"line": 0, "word": 0, "kind": "scene", "place": PLACE, "set": PLACE, "light": "night", "camera": {"view": "front", "on": "hero", "size": "whole", "move": "push_in"},
            "who": [{"person": "hero", "spot": SPOT, "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}],
            "things": [{"what": thing, "at": SPOT, "state": "", "text": ""}] if thing else [], "insert": None, "beats": [], "wants": "the night is quiet and he thinks", "sound": ""}

def _clock_of(units, fast, sec):
    """comicstage's clock of a new part: the voice's words, and a wordless last one at the picture's end."""
    clock = CF.clock_of([{"who": "", "words": [{"w": w["w"], "s": w["s"] / fast, "e": w["e"] / fast} for w in u["words"]]} for u in units])
    clock["words"].append({"w": "", "t0": sec, "t1": sec}); return clock

def _picture(p, k, thing, clock, wd, have):
    from whatifs import comicstage as CG
    out = os.path.join(wd, f"pic{k}.mp4")
    if f"pic{k}" not in have:
        SF._clock(MINUTES["pictures"])
        try: CG.film([shot(thing)], {}, clock, out)
        except CG.NotDrawn as e: raise Waits(f"its pictures were not drawn ({scrub(e)[:160]})")
        SF._store(p, f"pic{k}", wd, [os.path.basename(out)])
    return out


# ------------------------------------------------------------------ the cut and the join
def cut_at(lines, clock):
    """Where a film ends inside the joined one: at the start of the line that asks the viewer (marked "ask", or a request by the film's law 8), else at the end of the line that answers its question.
    Only a line after the answer counts: the field "ask" also marks the joke question in the first half of the story; with no answer marked, only one of the last three lines. On a whole picture: never into the word that is cut off, never out of the last one heard."""
    from whatifs import comicwrite as CW, filmlaws as FL
    T, end = CW.times(clock); answer = max((i for i, l in enumerate(lines[:len(T)]) if l.get("answer")), default=None)
    for i, l in enumerate(lines[:len(T)]):
        asks = FL.ASK.search(str(l.get("say") or "")) or FL.ASK.search(str(l.get("shown") or ""))
        if answer is not None and i > answer and (l.get("ask") or asks) or answer is None and asks and i >= len(T) - 3: return math.floor(T[i][0] * FPS + 1e-6) / FPS
    return math.ceil(T[answer][1] * FPS - 1e-6) / FPS if answer is not None else end

def _ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True, timeout=1800)

def _probe(path, what="format=duration"):
    return subprocess.run(["ffprobe", "-v", "error", *([] if what.startswith("format") else ["-select_streams", "v:0"]), "-show_entries", what, "-of", "csv=s=x:p=0", path], capture_output=True, text=True, timeout=120).stdout.strip()

def _picture_piece(src, out, frames):
    """So many frames of a film or a new picture, in the one shape every piece of the joined film has."""
    from whatifs import comicshots as CS
    w, h = SIZE
    _ff("-i", src, "-an", "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=10,format=yuv420p", "-frames:v", str(frames), *CS._code(FPS), out)

def _sound_piece(src, out, frames, fast=1.0, *, pad=False):
    """Its sound to the sample, at the loudness the films have (storysound.loud, then shortab.master)."""
    import numpy as np, soundfile as sf
    from whatifs import shortab as AB, storysound as SS
    _ff("-i", src, "-vn", "-ac", "2", "-ar", str(RATE), *(["-af", f"atempo={fast:.4f}"] if fast > 1 else []), out)
    x = sf.read(out, dtype="float32", always_2d=True)[0]; n = frames * (RATE // FPS)
    if not pad and n - len(x) > 2 * (RATE // FPS):
        raise Held(f"a source film's sound ends {(n - len(x)) / RATE:.1f} seconds before its picture is cut")
    x = np.pad(x[:n], ((0, max(0, n - len(x))), (0, 0)))
    sf.write(out, x, RATE); SS.loud(out); AB.master(out, [])

def _black(wd):
    import numpy as np, soundfile as sf
    n = round(BLINK_S * FPS); v, a = os.path.join(wd, "black.mp4"), os.path.join(wd, "black.wav")
    from whatifs import comicshots as CS
    _ff("-f", "lavfi", "-i", f"color=c=black:s={SIZE[0]}x{SIZE[1]}:r={FPS}", "-frames:v", str(n), *CS._code(FPS), v); sf.write(a, np.zeros((n * (RATE // FPS), 2), np.float32), RATE)
    return {"kind": "black", "video": v, "sound": a, "frames": n}

def join(seq, out):
    """The pieces in their order: the pictures joined without coding again, the sound laid under them as one, so that nothing drifts over an hour."""
    import soundfile as sf
    from whatifs import shorts2 as SH
    lst, whole = out + ".list.txt", out + ".wav"
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x['video'])}'\n".replace("\\", "/") for x in seq))
    with sf.SoundFile(whole, "w", RATE, 2) as f:
        for x in seq: f.write(sf.read(x["sound"], dtype="float32", always_2d=True)[0])
    _ff("-f", "concat", "-safe", "0", "-i", lst, "-i", whole, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", *SH.CLEAN, "-movflags", "+faststart", out); os.remove(whole)
    from whatifs import shortab as AB
    AB.level(out, (*SH.CLEAN, "-movflags", "+faststart"))      # RULES 7: the hour is measured on its own file, not on its films


# ------------------------------------------------------------------ the title, the words under it, the cover
def span(sec):
    """A film's length in words, never longer than it is."""
    if sec < 60: return f"{int(sec)} Seconds"
    h, m = divmod(int(sec // 60), 60)
    if not h: return f"{m} Minute{'s' if m > 1 else ''}"
    m -= m % 5
    return f"{h} Hour{'s' if h > 1 else ''}" + (f" {m} Minutes" if m >= 10 else "")

def title(sec, one, two):
    head = f"{span(sec)} of What If Stories"
    return next(head + x for x in (f" ({one}, {two} and More)", f" ({one} and More)", "") if len(head + x) <= TITLE_MOST)

def _stamp(t): t = int(t); return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"

def describe(sec, chapters, films):
    """The words under the film: its chapters, then each film in it with its link."""
    return "\n".join([f"{span(sec)} of our What If stories, one after another.", "", *[f"{_stamp(t)} {n}" for t, n in chapters], "", "The films:",
                      *[f"{f['row'].get('title')}: https://www.youtube.com/watch?v={f['row'].get('yt_id')}" for f in films]])

def covers(p, best, sec, wd):
    """Two covers as long films get theirs (clickrules: drawn by our stage from the best film's own order) with the words "1 HOUR"; where that cannot be, the best film's cover with these words."""
    from PIL import Image, ImageDraw
    from whatifs import clickrules as CK, comicwrite as CW, drawn as DR, publish as PUB
    words = "1 HOUR" if sec >= 3600 else span(sec).upper(); out = [os.path.join(wd, f"cover{k}.jpg") for k in (1, 2)]; rec = best["rec"]
    try:
        if not CK.on(): raise RuntimeError("the covers are not drawn for themselves")
        paper = rec.get("paper") or {}; order = CK.mend_order(rec.get("cover_order"), rec["lines"], rec["clock"], CW.cast(rec["lines"], paper), best["row"].get("title") or "", paper.get("carrier") or "")[0]
        for k, key in enumerate(("a", "b")): Image.open(CK.draw_cover(dict(order[key], words=words), CK.WALLS[k], os.path.join(wd, f"cover_{key}"))[0]).convert("RGB").save(out[k], quality=93)
        return out
    except Exception as x: log(f"joined film {p['id']}: its cover is the best film's: {scrub(x)[:160]}", "WARN", p["id"])
    base = os.path.join(wd, "cover_base.png")
    try: base = PUB.drive_download(best["row"]["cover"][6:], base)
    except Exception: _ff("-ss", "1", "-i", best["path"], "-frames:v", "1", base)
    im = Image.open(base).convert("RGB").resize((1280, 720)); font = DR.font(190)
    ImageDraw.Draw(im).text((50, 30), words, font=font, fill=(255, 210, 63), stroke_width=12, stroke_fill=(23, 15, 28))
    for f in out: im.save(f, quality=92)
    return out


# ------------------------------------------------------------------ one film, step by step
def _source(fid):
    """One film of the join: its row, its finished paper (comicfilm.paper_of), its master from Drive, where it is cut."""
    from whatifs import comicwrite as CW, release as REL
    row = _special(fid)
    try:
        rec = CF.paper_of(fid); path = REL.master(row)[0]
    except REL.Unread as e: raise Waits(f"Google Drive could not be read ({scrub(e)[:120]})")
    except Exception as e:
        from whatifs import drift as DR
        if DR.away(e) or disk_full(e): raise
        raise Held(f"a film of it ({(row or {}).get('title') or fid}) could not be had: {scrub(e)[:120]}")
    if not rec or rec.get("drawer") != "stage": raise Held(f"a film of it ({row.get('title') or fid}) has no record of our stage")
    return {"row": row, "rec": rec, "path": path, "cut": min(cut_at(rec["lines"], rec["clock"]), float(_probe(path) or 0)), "times": CW.times(rec["clock"])[0]}

def _build(p, wd, now):
    """Words, voice, pictures, the file, the cover: each paid step kept before the next. Ends with the film's row on Specials."""
    from whatifs import publicdoor as DOOR, shorts2 as SH
    have = SF._back(p, wd); out = p.get("out")      # A KILLED JOB PAYS NOTHING TWICE: what went out with it and was not kept
    if out and out in have: _back_in(p)
    elif out: raise Held(f"a paid call ({out}) went out with a job that was killed and was not kept: it is not paid twice")
    if not have: _pays(p, "the whole film", writing_inr() + voice_inr(LETTERS) + draw_inr())      # the estimate, before anything is paid
    films = [_source(f) for f in p["films"]]
    if not _still_public([f["row"] for f in films]): raise Held("a film of it is not public on YouTube any more")
    for k, f in enumerate(films): f["thing"] = thing_of(f["rec"]) if k else ""
    js = os.path.join(wd, "words.json")
    if "words" not in have:
        w = _write(p, films)
        with open(js, "w", encoding="utf-8", newline="\n") as h: json.dump(w, h)
        SF._store(p, "words", wd, ["words.json"]); _back_in(p)
    with open(js, encoding="utf-8") as h: w = json.load(h)
    n = len(films); says = [*w["bridges"], w["end"]]      # part k is said after film k
    spoken = [_voice(p, k, lines, wd, have, sum(len(x) for part in says[k + 1:] for x in part)) for k, lines in enumerate(says)]
    new = []
    for k, (v, wav) in enumerate(spoken):
        kind, lo, hi = ("end", 0.0, END_S) if k == n - 1 else ("bridge", *BRIDGE_S)
        frames, fast = _fit(v["seconds"], lo, hi); clock = _clock_of(v["units"], fast, frames / FPS)
        new.append({"kind": kind, "frames": frames, "fast": fast, "wav": wav, "clock": clock, "lines": says[k], "video": _picture(p, k, films[k + 1]["thing"] if kind == "bridge" else "", clock, wd, have)})
    SF._clock(MINUTES["join"]); black = _black(wd); seq, lines, words, marks, chapters, t = [], [], [], [], [], 0

    def heard(clock, says_, cut):
        """The captions: each line that is heard, at its second in the joined film."""
        for say, c in zip(says_, clock["lines"]):
            got = [dict(x, t0=round(x["t0"] + t / FPS, 3), t1=round(x["t1"] + t / FPS, 3)) for x in clock["words"][c["first"]:c["last"] + 1] if x["w"] and x["t0"] < cut - 1e-6]
            if got: lines.append({"say": say}); marks.append({"first": len(words), "last": len(words) + len(got) - 1, "who": ""}); words.extend(got)

    def put(piece):
        nonlocal t
        seq.append(piece); t += piece["frames"]

    def put_new(x, k):
        v, a = os.path.join(wd, f"n{k}.mp4"), os.path.join(wd, f"n{k}.wav")
        _picture_piece(x["video"], v, x["frames"]); _sound_piece(x["wav"], a, x["frames"], x["fast"], pad=True); heard(x["clock"], x["lines"], x["frames"] / FPS)
        put({"kind": x["kind"], "video": v, "sound": a, "frames": x["frames"]})

    for k, f in enumerate(films):
        if k: put(black); put_new(new[k - 1], k - 1); put(black)
        frames = round(f["cut"] * FPS); v, a = os.path.join(wd, f"f{k}.mp4"), os.path.join(wd, f"f{k}.wav")
        _picture_piece(f["path"], v, frames); _sound_piece(f["path"], a, frames); chapters.append([round(t / FPS, 2), str(f["row"].get("title") or f"Story {k + 1}")])
        heard(f["rec"]["clock"], [str(l.get("say") or "") for l in f["rec"]["lines"]], f["cut"]); put({"kind": "film", "video": v, "sound": a, "frames": frames})
    put_new(new[-1], n - 1)
    fid = p["id"]; path = os.path.join(wd, f"{fid}.mp4"); join(seq, path); sec = float(_probe(path))
    name = title(sec, *[x.strip() for x in w["names"]]); best = films[p["best"][0]]
    if "covers" in have: cv = [os.path.join(wd, f"cover{k}.jpg") for k in (1, 2)]
    else: cv = covers(p, best, sec, wd); SF._store(p, "covers", wd, [os.path.basename(c) for c in cv])
    with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8", newline="\n") as h:      # what comicfilm.send reads: the words under it, the chapters, the captions
        json.dump({"id": fid, "title": name, "wish": "", "seconds": sec, "chapters": chapters, "lines": lines, "clock": {"words": words, "lines": marks}, "desc": describe(sec, chapters, films)}, h)
    if "rec" not in have: SF._store(p, "rec", wd, ["comic.json"])
    kept = SH._keep_master(fid, path, cv[0], now)
    if not kept.get("file"): raise Waits("Drive did not keep the finished film: the next job tries again")
    rec = {"films": p["films"], "parts": [[x["kind"], x["frames"]] for x in seq], "chapters": chapters}
    _row({"ts": iso(now), "id": fid, "kind": KIND, "format": FORMAT, "title": name, "status": DOOR.NO_VERDICT, "checks": "code: size, length, sound, chapters, title", "premise": "our own long films, joined into one",
          "sec": round(sec, 1), "script": "\n".join(x for part in says for x in part), "line_map": SPL._js(rec), "yt_id": "", **kept})

def make(p, wd, now):
    """The film as far as this job carries it: built once, then judged by the door. Returns its row."""
    from whatifs import publicdoor as DOOR
    os.makedirs(wd, exist_ok=True)
    if not _special(p["id"]): _build(p, wd, now)
    if DOOR.verdict(p["id"])[0] == "void": DOOR.sweep(now, only=p["id"])
    said, row = DOOR.verdict(p["id"])[0], _special(p["id"])
    if said == "fail": raise CheckNo("its check said no")
    if str(row.get("status") or "").startswith("FILE_HELD"): raise Held("its check gave no verdict for too long")
    if said != "pass": raise Waits("its check gave no verdict yet: the next job asks again")
    return row


# ------------------------------------------------------------------ its check: code alone (each film in it passed its own)
def measured(path, rec, name):
    """[fault] of the finished file: its size, its length against its parts, its loudness, its chapters, and that its title names no longer time than it has."""
    from whatifs import joinfilm as JF, setjudge as SJ, shortab as AB
    size = _probe(path, "stream=width,height"); sec = float(_probe(path) or 0); want = sum(n for _k, n in rec["parts"]) / FPS; lu = AB.loudness(path)[0]; bad = []
    if size != f"{SIZE[0]}x{SIZE[1]}": bad.append(f"it is {size or 'no picture'}, not {SIZE[0]}x{SIZE[1]}")
    if abs(sec - want) > 0.5: bad.append(f"it runs {sec:.1f} s and its parts {want:.1f} s")
    if S("SHORT_LUFS", float) < 0 and (lu is None or not JF.LUFS[0] <= lu <= JF.LUFS[1]): bad.append(f"it is {lu if lu is not None else 'not'} LUFS loud; {JF.LUFS[0]:g} to {JF.LUFS[1]:g}")
    said = re.match(r"(?:(\d+) Hours? ?)?(?:(\d+) Minutes? )?(?:(\d+) Seconds? )?", name)
    if sum(int(x or 0) * k for x, k in zip(said.groups(), (3600, 60, 1))) > sec: bad.append("its title names a longer time than it has")
    return bad + SJ.chapters(rec["chapters"], sec)

def verdict(row, path=None):
    """(status, evidence) of a joined long film (setjudge.verdict, format "hour"): pass or fail by code, Rs 0; void when its master cannot be had or measured."""
    from whatifs import release as REL, setjudge as SJ
    fid = str(row.get("id") or "")
    try: p, digest = REL.master(row, path)
    except Exception as e: return "void", {"why": scrub(f"its master could not be had: {e}")[:160], "version": SJ.version()}
    try: bad = measured(p, json.loads(row.get("line_map") or "{}"), str(row.get("title") or ""))
    except Exception as e: return "void", {"why": scrub(f"its master could not be measured: {type(e).__name__}: {e}")[:160], "version": SJ.version(), "digest": digest}
    ev = {"digest": digest, "version": SJ.version(), "check": "code: size, length, sound, chapters, title"}
    if bad: log(f"joined film {fid} fails: {'; '.join(bad)}", "WARN", fid); return "fail", dict(ev, why="; ".join(bad)[:240])
    return "pass", ev


# ------------------------------------------------------------------ one job
def unsent(now=None):
    """The made joined film that passed its check and is not on YouTube yet, or None (comicfilm.unsent's rule)."""
    from whatifs import publicdoor as DOOR
    now = now or now_utc()
    def waits(r):
        if r.get("status") == CF.SENDING: t = parse_iso(CF._tried(r["id"]).get("after")); return not t or now >= t
        return r.get("status") == DOOR.NO_VERDICT and DOOR.verdict(r["id"])[0] == "pass" and not CF.held_for_turn(r["id"])      # JOB K16
    return next((r for r in store().rows("Specials") if r.get("kind") == KIND and r.get("format") == FORMAT and not str(r.get("yt_id") or "").strip() and str(r.get("file") or "").startswith("drive:") and waits(r)), None)

def due(now=None):
    """What a job would do now: "send" a passed joined film, "film" (begin or go on), "" = nothing. Reading only. Only while comic films are on, never in his pause."""
    from whatifs import manage as MG, publicdoor as DOOR
    now = now or now_utc()
    if not (S("HOUR_ON", bool) and S("COMIC_ON", bool)) or MG.paused() or S("CHANNEL_SHUT_AT"): return ""
    p = current(); after = parse_iso((p or {}).get("after"))
    what = "send" if unsent(now) else ("" if after and now < after else "film") if p else "film" if ready(now) else ""
    return "" if what and DOOR.youtube_refuses() else what

def _tell(p, line, key="hour_none"):
    from whatifs import notify as NT
    try: NT.send("slot_skipped", line, episode=p["id"], dedupe_key=f"{key}|{p['id']}")
    except Exception as x: log(f"the line about the joined film was not sent: {scrub(x)[:120]}", "WARN")

def run(now=None):
    """One job of the joined long films. Never raises."""
    now = now or now_utc()
    try:
        what = due(now)
        if what == "send":
            row = unsent(now); films = [_special(f) for f in json.loads(row.get("line_map") or "{}").get("films") or []]
            if row.get("status") != CF.SENDING and not (all(films) and _still_public(films)):      # read again just before its upload (spinoff._cases_left)
                store().update("Specials", "id", row["id"], {"status": "HELD (a film in it left the channel)"})
                _tell(row, "The joined film of our long films stays private: a film in it left the channel. It is kept in your Drive."); return {"ok": False, "why": "a film in it left the channel", "id": row["id"]}
            r = CF.send(row, False, now); return {"ok": bool(r.get("yt_id")), "did": what, "id": r.get("yt_id") or ""}
        if what == "film": return _film(now)
    except GoogleSignInDead: raise
    except Waits as x: log(f"joined film: {scrub(x)[:200]}", "INFO"); return {"ok": False, "waits": str(x)}
    except Exception as x: _swallowed(our_fault(x)); log(f"joined film: the job broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200]}
    return {"ok": False, "skipped": "nothing is due"}

def _gives_up(p, why, now):
    _close(p, f"none: {why}", now); log(f"joined film {p['id']}: given up: {why}", "WARN", p["id"])
    _tell(p, f"The joined film of our long films was given up: {why}. Nothing more is spent on it."); return {"ok": False, "why": why, "id": p["id"]}

def _waits(p, why, now):
    """A job that could not go on is no used-up job. For money it rests a day. For anything else the next hour tries again, but never for ever: the open paper stands before every other long film's step (setfilm._due)."""
    if why.startswith("money"): p["jobs"] -= 1; p["after"] = iso(now + dt.timedelta(hours=REST_H))
    elif not why.endswith("goes on from here"):
        p["jobs"] -= 1; kept = len(SF._rows(p)); n = p["waits"] = int(p.get("waits") or 0) + 1 if p.get("waits_at") == kept else 1; p["waits_at"] = kept
        if n >= WAITS_MOST: return _gives_up(p, f"{n} tries in a row waited for the same step ({why[:120]})", now)
        if n >= WAITS_HOURLY:
            p["after"] = iso(now + dt.timedelta(hours=REST_H))
            _tell(p, f"The joined film of our long films waits: {why[:120]}. It is tried once a day now; the other films go on.", "hour_waits")
    _keep(p, now); return {"ok": False, "waits": why, "id": p["id"]}

def _film(now):
    from whatifs import drift as DR, governor as G
    p = current() or begin(now)
    if not p: return {"ok": False, "skipped": "nothing is due"}
    p["jobs"] = int(p.get("jobs") or 0) + 1; p.pop("after", None); _keep(p, now)
    try:
        if p["jobs"] > JOBS_MOST: raise Held(f"{JOBS_MOST} jobs did not finish it")
        if not G.film_holds(p["id"], max(0.0, S("HOUR_MAX_INR", float) - CF._had(p["id"]))): raise Waits("money: another job holds the last of this month's money")
        row = make(p, os.path.join(WORK, p["id"]), now)
    except Waits as x:
        log(f"joined film {p['id']}: {scrub(x)[:200]}", "INFO", p["id"])
        return _waits(p, str(x), now)
    except CheckNo as x: _close(p, f"none: {x}", now); return {"ok": False, "why": str(x), "id": p["id"]}
    except Held as x: return _gives_up(p, scrub(x)[:200], now)
    except Exception as x:
        if not (disk_full(x) or not p.get("out") and (DR.away(x) or "drive" in str(x).lower())):
            if our_fault(x):      # a visit our own code broke is no job of the film: after the third it rests a day at a time, the other films go on
                p["jobs"] -= 1; n = p["ours"] = int(p.get("ours") or 0) + 1; p.update({"after": iso(now + dt.timedelta(hours=REST_H))} if n >= CF.OURS_MOST else {}); _keep(p, now)
            raise
        return _waits(p, scrub(x)[:160], now)
    finally: G.film_over()
    _close(p, f"made: {p['id']}", now); log(f"joined film {p['id']}: {float(row.get('sec') or 0):.0f} s of {len(p['films'])} films, made", "INFO", p["id"])
    sent = CF.send(row, False, now)
    return dict(row, ok=True, sent=sent.get("status") or "")
