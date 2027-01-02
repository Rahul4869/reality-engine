"""THE JOINED FILMS: our own long films as one: the NIGHT film to fall asleep to (the best first, softer sound), and the FULL STORY of a film and the part that goes on from it. See docs/CURRENT/SYSTEM.md."""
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
TAKE_MOST = 9                   # five (cell HOUR_FILMS) to nine films
NIGHT, STORY, DAY = "night", "story", "hour"      # the kinds of a joined film (p["kind"]): to fall asleep to; the parts of one story; the hour of before (cell HOUR_NIGHT_ON FALSE). A paper without a kind is of before
CARD_S, NIGHT_END_S = 4.0, 8.0  # a card between two films (the next one's own widest painting, its title on it); the good night after the last
REST_S, FADE_S = 1.2, 1.0       # so long a film stands after its last word before it goes, if nothing is said there; so long it fades at most, never over a word
NIGHT_LUFS, NIGHT_BAND = -18.0, (-19.5, -16.5)      # how loud the night film is: well under the -14 of a day film; the file may stand so far off
NIGHT_JUMP, NIGHT_HIT = 1.5, 9.0      # LU: how far one film in it may stand from the whole; how far its loudest moment (0.4 s) may stand over the whole
NIGHT_CHAIN = "acompressor=threshold=-24dB:ratio=4:attack=4:release=300:knee=6,treble=g=-3:f=6000,alimiter=limit=0.35:attack=5:release=80:level=disabled"      # a blow is held down, the edge taken off
NIGHT_OVER = 5.0                # LU: louder than this over its film no moment is left (_hold); under NIGHT_HIT, for the final gain and the coding
CARD_UNDER = 8.0                # LU a card's music lies under the films
WIDE_BEFORE = 0.6               # a card's painting comes from the first part of its film where one is there: never the end told before
STORY_MOST = 100                # YouTube's own length of a title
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
def used(): return {f for r, d in papers() if str(r.get("short_id") or "").startswith("made") and d.get("kind") != STORY for f in d.get("films") or []}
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
    """Was the last joined film, made or given up, less than APART_DAYS ago? (A full story does not count.)"""
    t = [parse_iso(x) for _r, d in papers() if d.get("kind") != STORY for x in (d.get("closed"), CF._tried(str(d.get("id"))).get("at")) if x]
    return bool(t) and now - max(t) < dt.timedelta(days=APART_DAYS)

def shut(now):
    """Is it before the day in the cell HOUR_NOT_BEFORE? Then no joined film of any kind is made or sent (an application to the Partner Programme is being decided). A cell that holds something else than a date shuts too: a film that went public in the wrong week cannot be taken back."""
    from whatifs import ypp as YPP
    if YPP.in_review(now): return True      # 1 Jan 2027: a film joined of films already public is what a reviewer calls repetitious; the review ends by itself (ypp.in_review)
    raw = str(S("HOUR_NOT_BEFORE") or "").strip()
    if not raw: return False
    try: day = dt.date.fromisoformat(raw[:10])
    except ValueError: log("the cell HOUR_NOT_BEFORE holds no date like 2027-02-01: no joined film is made until it does or is empty", "WARN"); return True
    return now.date() < day

def _painted(): return {str(r.get("id")) for r in ST.rows(CF.REC) if '"painted"' in str(r.get("json") or "")}      # as comicfilm._first_painted reads it
def _ours(): return _painted() | {str(d.get("id")) for _r, d in CF.papers() if d.get("pictures_all") == 0}      # painted by us, or drawn by our stage, which buys no picture (comicfilm.wanted)

def goes_on():
    """{film: the earlier film of ours its story goes on from}: the field goes_on of the idea it was made of."""
    ideas = {str(r.get("id")): CF._js(r).get("goes_on") for r in ST.rows(CF.IDEA)}; name = {str(r.get("yt_id")): str(r.get("id")) for r in store().rows("Specials") if r.get("yt_id")}; out = {}
    for _r, d in CF.papers():
        plan = d.get("plan") if isinstance(d.get("plan"), dict) else {}
        was = str(ideas.get(str(d.get("idea") or d.get("idea_back") or "")) or plan.get("goes_on") or "").strip(); was = name.get(was, was); fid = str(d.get("id") or "")
        if fid and was and was != fid: out[fid] = was
    return out

def whole_story(now):
    """The films of one story, the first part first, once its last part stands AGE_DAYS on YouTube and they were not joined yet; [] = none. Reading only. Never by the 28 days of the night film."""
    from whatifs import shown as SHOWN
    if not S("FULL_STORY_ON", bool) or not (on := goes_on()) or long_in_hand(now): return []
    mine = _ours(); public = {str(r["id"]): (r, t) for r, t in SHOWN.long_films(now) if r.get("format") == CF.FORMAT and str(r["id"]) in mine}; had = [list(d.get("films") or []) for _r, d in papers() if d.get("kind") == STORY]; got = []
    for fid, (_row_, t) in public.items():
        parts = [fid]
        while on.get(parts[0]) in public and on[parts[0]] not in parts: parts.insert(0, on[parts[0]])
        if len(parts) < 2 or on.get(parts[0]) or now - t < dt.timedelta(days=AGE_DAYS): continue      # a part of it is not public: no full story
        if [public[x][1] for x in parts] != sorted(public[x][1] for x in parts) or any(h[:len(parts)] == parts for h in had): continue
        got.append(parts)
    for parts in sorted(got, key=lambda x: (-len(x), public[x[-1]][1])):      # the longest first: a third part takes the first two with it
        rows = [public[x][0] for x in parts]
        if len(_public(rows)) == len(rows): return rows
    return []

def ready(now):
    """The films a new joined film would take, the best first; [] = none is to be made now. Reading only."""
    from whatifs import shown as SHOWN
    if lately(now) or long_in_hand(now): return []
    mine = _ours(); gone = used() | set(goes_on())      # a part that goes on from another film is no story of its own
    gone |= {f for r, d in papers() if d.get("kind") == STORY and str(r.get("short_id") or "").startswith("made") for f in d.get("films") or []}      # nor is one shown a third time after its FULL STORY
    least = max(S("SET_PARTS_MIN", int), S("HOUR_FILMS", int))      # never fewer than the chapters its check asks (setjudge.chapters)
    got = [r for r, t in SHOWN.long_films(now) if r.get("format") == CF.FORMAT and r["id"] in mine and r["id"] not in gone and now - t >= dt.timedelta(days=AGE_DAYS)]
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

def _on(kind): return S("FULL_STORY_ON" if kind == STORY else "HOUR_ON", bool)
def _kind(row):
    """The kind of a made joined film, from its row."""
    try: return json.loads(row.get("line_map") or "{}").get("kind") or DAY
    except (TypeError, ValueError, AttributeError): return DAY

def wanted(now):
    """(kind, its films) of the joined film to begin now; the films [] = none."""
    if rows := whole_story(now): return STORY, rows
    return (NIGHT if S("HOUR_NIGHT_ON", bool) else DAY), ready(now) if S("HOUR_ON", bool) else []

def begin(now):
    """A new paper: its films in their order, and where the two best stand in it. None = nothing is to be made."""
    kind, got = wanted(now)
    if not got: return None
    ids = [r["id"] for r in got]; cards = kind != DAY or bool(set(ids) & _painted())      # cards = its joins are made of the films' own paintings: no word is written, no voice and no picture bought
    if kind != DAY: p = {"id": f"{MARK}{now:%Y%m%d%H%M%S}", "kind": kind, "cards": True, "films": ids, "best": [0, 1], "jobs": 0, "tries": 0}; _keep(p, now); return p      # the night: the best first, who falls asleep has heard the best; a story: part by part
    words = {r.get("id"): CF._js(r) for r in ST.rows(CF.REC)}; best = [r["id"] for r in got]; order = apart(arrange(best), words)
    p = {"id": f"{MARK}{now:%Y%m%d%H%M%S}", "films": order, "best": [order.index(best[0]), order.index(best[1])], "jobs": 0, "tries": 0, "kind": DAY, **({"cards": True} if cards else {})}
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

def _picture_piece(src, out, frames, fps=FPS, fade=0.0):
    """So many frames of a film or a new picture, in the one shape every piece of the joined film has."""
    from whatifs import comicshots as CS
    w, h = SIZE
    from whatifs import truecolour as TC
    _ff("-i", src, "-an", "-vf", f"{TC.lead(src)},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},tpad=stop_mode=clone:stop_duration=10,"
        + (f"fade=t=out:st={frames / fps - fade:.3f}:d={fade:.3f}," if fade else "") + TC.CODED, "-frames:v", str(frames), *CS._code(fps), out)

def _sound_piece(src, out, frames, fast=1.0, *, pad=False, fps=FPS, fade=0.0, night=False):
    """Its sound to the sample, at the loudness the films have (storysound.loud, then shortab.master); for the night film by _soft."""
    import numpy as np, soundfile as sf
    from whatifs import shortab as AB, storysound as SS
    _ff("-i", src, "-vn", "-ac", "2", "-ar", str(RATE), *(["-af", f"atempo={fast:.4f}"] if fast > 1 else []), out)
    x = sf.read(out, dtype="float32", always_2d=True)[0]; n = frames * (RATE // fps)
    if not pad and n - len(x) > 2 * (RATE // fps):
        raise Held(f"a source film's sound ends {(n - len(x)) / RATE:.1f} seconds before its picture is cut")
    x = np.pad(x[:n], ((0, max(0, n - len(x))), (0, 0)))
    if fade: k = min(n, round(fade * RATE)); x[n - k:] *= np.linspace(1.0, 0.0, k, dtype=np.float32)[:, None]
    sf.write(out, x, RATE)
    if night: _soft(out)
    else: SS.loud(out); AB.master(out, [])

def _hold(path, most):
    """No 0.4 s of it louder than about `most` LUFS: only those moments are turned down, sliding in and out."""
    import numpy as np, soundfile as sf
    from numpy.lib.stride_tricks import sliding_window_view
    near = lambda y, n, edge: sliding_window_view(np.pad(y, (n // 2, n - 1 - n // 2), mode=edge), n)      # each hundredth of a second with the n around it
    x = sf.read(path, dtype="float32", always_2d=True)[0]; hop = RATE // 100; m = -(-len(x) // hop)
    p = np.pad((x ** 2).sum(1), (0, m * hop - len(x))).reshape(m, hop).mean(1); loud = 10 * np.log10(near(p.astype(np.float64), 40, "constant").mean(1).clip(1e-12)) - 0.7
    g = near(near(np.minimum(0.0, most - loud), 60, "edge").min(1), 20, "edge").mean(1); g = np.interp(np.arange(len(x)), np.arange(m) * hop + hop / 2, g)
    sf.write(path, x * (10 ** (g / 20)).astype(np.float32)[:, None], RATE, subtype="FLOAT")

def _soft(path, want=NIGHT_LUFS):
    """The night sound, in place and as long as it was: brought to `want`, blows held down, the edge taken off, then set to `want` once more; so every film in it is as loud as the next."""
    import numpy as np, soundfile as sf
    from whatifs import shortab as AB
    n = sf.info(path).frames; lu = AB.loudness(path)[0]; tmp = path + ".soft.wav"
    if lu is None or lu < -60: return
    for k, chain in enumerate((NIGHT_CHAIN, "alimiter=limit=0.5:attack=5:release=80:level=disabled")):
        _ff("-i", path, "-af", f"volume={want - lu:.2f}dB,{chain}", "-ar", str(RATE), "-c:a", "pcm_f32le", tmp); os.replace(tmp, path); lu = AB.loudness(path)[0]
        for _again in range(0 if k else 2):      # what still stands far over the talking is turned down by hand: a compressor alone lets a blow in a quiet film through
            if lu is not None and lu > -60: _hold(path, lu + NIGHT_OVER); lu = AB.loudness(path)[0]
        if lu is None or lu < -60: raise Held("its night sound could not be measured")
    x = sf.read(path, dtype="float32", always_2d=True)[0][:n] * 10 ** (min(want - lu, 1.0) / 20); sf.write(path, np.pad(x, ((0, n - len(x)), (0, 0))), RATE)

def _black(wd, fps=FPS):
    import numpy as np, soundfile as sf
    n = round(BLINK_S * fps); v, a = os.path.join(wd, "black.mp4"), os.path.join(wd, "black.wav")
    from whatifs import comicshots as CS
    _ff("-f", "lavfi", "-i", f"color=c=black:s={SIZE[0]}x{SIZE[1]}:r={fps}", "-frames:v", str(n), *CS._code(fps), v); sf.write(a, np.zeros((n * (RATE // fps), 2), np.float32), RATE)
    return {"kind": "black", "video": v, "sound": a, "frames": n}

def join(seq, out, night=False):
    """The pieces in their order: the pictures joined without coding again, the sound laid under them as one, so that nothing drifts over an hour."""
    import soundfile as sf
    from whatifs import shorts2 as SH
    lst, whole = out + ".list.txt", out + ".wav"
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x['video'])}'\n".replace("\\", "/") for x in seq))
    with sf.SoundFile(whole, "w", RATE, 2) as f:
        for x in seq: f.write(sf.read(x["sound"], dtype="float32", always_2d=True)[0])
    from whatifs import filefix as FIX
    pics = out + ".pics.mp4"; FIX.join([x["video"] for x in seq], pics, lst)      # K86: copied only with the very same headers
    _ff("-i", pics, "-i", whole, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", *SH.CLEAN, "-movflags", "+faststart", out); os.remove(whole); os.remove(pics)
    if night: return      # every piece of it stands at its own, softer level already (_soft); its check measures the file
    from whatifs import shortab as AB
    AB.level(out, (*SH.CLEAN, "-movflags", "+faststart"))      # RULES 7: the hour is measured on its own file, not on its films
    FIX.finish(out)      # K86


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

def night_title(sec, had=()):
    """The night film's title with its true length; a second one of the same length says that it is another night."""
    head = f"{span(sec)} of What If Stories to Fall Asleep To"; n = sum(str(t or "").startswith(head) for t in had)
    return head + (f" (Night {n + 1})" if n else "")

def story_title(first, n=2):
    """The first part's title plus FULL STORY; of three parts and more it says how many."""
    end = " FULL STORY" + (f" ({n} Parts)" if n > 2 else ""); t = " ".join(str(first or "").split())
    while len(t) + len(end) > STORY_MOST: t = t.rpartition(" ")[0].rstrip(" ,;:-") or t[:STORY_MOST - len(end)]
    return t + end

def _stamp(t): t = int(t); return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"

def describe(sec, chapters, films, kind=DAY):
    """The words under the film: first that it is joined and of what, then its chapters, then each film in it with its link."""
    n = len(films); first = {NIGHT: f"{span(sec)} of our What If stories to fall asleep to: {n} films of this channel joined into one, with softer sound for the night.",
                             STORY: f"The full story in one film: {n} parts that also stand on this channel one by one, joined."}.get(kind, f"{span(sec)} of our What If stories: {n} films of this channel joined into one.")
    return "\n".join([first, "", *[f"{_stamp(t)} {n}" for t, n in chapters], "", "The films:",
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


# ------------------------------------------------------------------ the films' own paintings: the cards between them, the covers of the night
def wide_fields(rec):
    """The names of a painted film's own wide paintings, the widest first: seen from very far, then any painted scene; of those the ones before its last part first. [] = it has none (a film of our stage)."""
    from whatifs import flowplan as FP
    painted = rec.get("painted") if isinstance(rec.get("painted"), dict) else {}; fields = painted.get("fields") or {}; shots = [s for s in painted.get("shots") or [] if isinstance(s, dict)]
    tall = {str(f.get("name")) for sh in painted.get("sheets") or [] if isinstance(sh, dict) and (sh.get("flow") in ("tall", "cast") or sh.get("kind") not in (None, "", "place")) for f in sh.get("fields") or [] if isinstance(f, dict)}      # upright ones, people, things
    got = []
    for i, s in enumerate(shots):
        name = next((str(x["place"]) for x in s.get("layers") or [] if isinstance(x, dict) and x.get("place")), "")
        if name in tall or not (fields.get(name) or {}).get("pic"): continue
        flow = s.get("flow") if isinstance(s.get("flow"), dict) else {}
        got.append((not FP.AFAR.search(str(flow.get("view") or "")), i >= WIDE_BEFORE * len(shots), i, name))
    return list(dict.fromkeys(name for *_x, name in sorted(got)))

def painting(f, wd, k):
    """Film k's widest painting as a file here: out of the store its paintings are kept in for good (setfilm.sweep_old), else its sheet's archive, else a frame of the film itself. Nothing is bought."""
    from PIL import Image
    from whatifs import paintfilm as PF, skins as SK
    rec, fid, out = f["rec"], str(f["row"].get("id")), os.path.join(wd, f"wide{k}.png")
    painted = rec.get("painted") if isinstance(rec.get("painted"), dict) else {}
    def good(path):
        try:
            with Image.open(path) as im: im.load(); return im.width > im.height
        except Exception: return False
    names = wide_fields(rec)
    for name in names[:4]:
        pic = str(painted["fields"][name]["pic"])
        try:
            if SK._fetch(os.path.basename(pic), out) and good(out): _keep_faces(out, painted["fields"][name]); return out
        except Exception as x: log(f"joined film: a painting of {fid} did not come from the store: {scrub(x)[:100]}", "WARN", fid)
        for sh in painted.get("sheets") or []:
            if not isinstance(sh, dict) or name not in [str(x.get("name")) for x in sh.get("fields") or [] if isinstance(x, dict)]: continue
            sub = os.path.join(wd, f"sheet{k}"); os.makedirs(sub, exist_ok=True)
            try: SF._back({"id": fid}, sub, f"paint-{sh.get('id')}")
            except Exception as x: log(f"joined film: a painted sheet of {fid} did not come down: {scrub(x)[:100]}", "WARN", fid); continue
            if good(os.path.join(sub, pic)): _keep_faces(os.path.join(sub, pic), painted["fields"][name]); return os.path.join(sub, pic)
    at = 0.25 * f["cut"]
    if names:
        spans = PF.shot_times(rec, rec); shots = painted.get("shots") or []
        at = next((sum(spans[i]) / 2 for i, s in enumerate(shots) if i < len(spans) and isinstance(s, dict) and any(isinstance(x, dict) and x.get("place") == names[0] for x in s.get("layers") or [])), at)
    log(f"joined film: no kept painting of {fid}: a frame of the film stands in", "WARN", fid)
    _ff("-ss", f"{min(at, max(0.0, f['cut'] - 0.2)):.3f}", "-i", f["path"], "-frames:v", "1", out); return out

def question(name):
    """A film's title as its card says it: without what stands in brackets behind it; a what-if is a question."""
    t = " ".join(re.sub(r"\s*[\(\[][^)\]]*[\)\]]\s*$", "", str(name or "")).split())
    return t.rstrip(" .!") + "?" if re.match(r"what if\b", t, re.I) and not t.endswith("?") else t

def _wide(path, w, h):
    """A picture cut to the screen's shape round its middle, never pressed."""
    from PIL import Image, ImageOps
    with Image.open(path) as im: return ImageOps.fit(im.convert("RGB"), (w, h), Image.LANCZOS)

def lettered(size, words, *, tall=0.46, wide=0.84, at=(0.5, 0.5), ink=(255, 244, 214), most=0.17):
    """The words in the films' own lettering (drawn.font) on nothing: as large as they fit into the share `tall` and `wide` of the picture, in one to four lines round `at`, no letter taller than `most` of it."""
    from PIL import Image, ImageDraw
    from whatifs import drawn as DR
    w, h = size; im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im); ws = words.split(); best = (0, 0, [words])
    for n in range(1, min(4, len(ws)) + 1):
        for cuts in itertools.combinations(range(1, len(ws)), n - 1):
            ls = [" ".join(ws[a:b]) for a, b in zip((0, *cuts), (*cuts, len(ws)))]; f = DR.font(100); px = int(100 * min(wide * w / max(d.textlength(x, font=f) for x in ls), tall * h / (1.25 * 100 * n), most * h / 100))
            if (px, even := -max(d.textlength(x, font=f) for x in ls)) > best[:2]: best = (px, even, ls)      # of two that are as large, the one whose lines are as long as each other
    px, _even, ls = best; f = DR.font(max(8, px)); step = 1.25 * px; x, y = at[0] * w, at[1] * h - step * (len(ls) - 1) / 2
    for i, t in enumerate(ls): d.text((x, y + i * step), t, font=f, fill=(*ink, 255), anchor="mm", stroke_width=max(1, px // 14), stroke_fill=(23, 15, 28, 255))
    return im

def _keep_faces(pic, field):
    """The faces the first look named in a painting, kept beside its file for the card that writes on it."""
    from whatifs import facewhole as FW
    faces = [[float(v) for v in q[:3]] for q in field.get("eyes") or field.get("faces") or [field.get("face"), field.get("face2")] if isinstance(q, (list, tuple)) and len(q) >= 2]
    with open(pic + FW.SEEN, "w", encoding="utf-8", newline="\n") as f: json.dump(faces, f)

CARD_ROWS = ((0.46, 0.5), (0.36, 0.25), (0.36, 0.76), (0.24, 0.17), (0.24, 0.84), (0.15, 0.12), (0.15, 0.89))      # (share of the picture's height, the middle of the words): as large as ever in the middle, else the sky, else the ground, else smaller
def _eyes_in(pic, size, zooms=(1.0,)):
    """The boxes of everybody's brows and eyes in a painting laid out to this size, at each of these zooms: from the look, and by our people's own colour. Cannot be read = none."""
    import numpy as np
    from whatifs import facewhole as FW, shortread as RD
    w, h = size; E = []
    try:
        im = np.asarray(_wide(pic, 960, round(960 * h / w)))[..., ::-1]; E = [(x, y, r) for x, y, r in FW.rounds(np.ascontiguousarray(im), 175)]
        if os.path.exists(pic + FW.SEEN):
            with open(pic + FW.SEEN, encoding="utf-8") as f: E = FW._both(E, json.load(f), h / w)
    except Exception as x: log(f"a card's faces are not known ({scrub(x)[:100]}): its words stand where they always did", "WARN")
    grow = lambda v, s: 0.5 + (v - 0.5) * s; B = [[(grow(x, s) - RD.EYE_X * r * s) * w, grow(y, s) * h - RD.EYE_UP * r * s * w, (grow(x, s) + RD.EYE_X * r * s) * w, grow(y, s) * h + RD.EYE_DOWN * r * s * w] for x, y, r in E for s in zooms]; return B

def _over(im, B):
    a = im.getbbox() or (0, 0, 0, 0); return sum(max(0, min(a[2], q[2]) - max(a[0], q[0])) * max(0, min(a[3], q[3]) - max(a[1], q[1])) for q in B)

def off_the_eyes(pic, words, size):
    """1 Jan 2027: a card's words where nobody's eyes are, over the whole slow movement of its painting. A painting of nobody, or one that cannot be read = the middle, as before."""
    B = _eyes_in(pic, size, (1.0, 1.1)); best = None
    for tall, y in CARD_ROWS:
        im = lettered(size, words, tall=tall, at=(0.5, y)); over = _over(im, B)
        if best is None or over < best[0]: best = (over, im)
        if not over: break
    return best[1]

def _card(pic, words, out, frames, fps, light=1.0, close=False):
    """A painting in slow motion with the words on it, out of the dark and into the dark; close = the last one, going dark over its whole second half."""
    import cv2, numpy as np
    from whatifs import comicshots as CS
    w, h = SIZE; W, H_ = round(w * 1.2), round(h * 1.2); base = np.ascontiguousarray(np.asarray(_wide(pic, W, H_)))
    let = np.asarray(off_the_eyes(pic, words, (w, h)), np.float32); ink, a = let[..., :3], let[..., 3:] / 255
    from whatifs import truecolour as TC
    err = open(out + ".log", "w+b")
    pr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", TC.CODED, *CS._code(fps), out], stdin=subprocess.PIPE, stderr=err)
    try:
        for n in range(frames):
            u = n / max(1, frames - 1); t, left = n / fps, (frames - 1 - n) / fps; s = (1.0 + 0.10 * u) / 1.2; cx, cy = W * (0.5 + 0.03 * (u - 0.5) * u), H_ / 2      # it begins with the whole painting and goes slowly in
            im = cv2.warpAffine(base, np.float32([[s, 0, w / 2 - s * cx], [0, s, h / 2 - s * cy]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) * light
            b = a * min(1.0, max(0.0, (t - 0.3) / 0.4)); dark = min(1.0, t / 0.5, left / (frames / fps / 2 if close else 0.5))
            pr.stdin.write(((im * (1 - b) + ink * b) * dark).clip(0, 255).astype(np.uint8).tobytes())
        pr.stdin.close(); code = pr.wait()
    except BrokenPipeError: code = pr.wait() or 1
    finally: err.close()
    if code:
        with open(out + ".log", encoding="utf-8", errors="replace") as e: raise RuntimeError(f"a card was not drawn: {e.read()[-200:]}")

def _card_sound(out, frames, fps, want, name):
    """A card's sound: our own quiet piano made by code (storysound.tune), well under the films, coming and going softly."""
    import numpy as np, soundfile as sf
    from whatifs import shortab as AB, storysound as SS
    n = frames * (RATE // fps); y = SS.tune("TENDER", int(n * SS._SR / RATE) + 1, SS._rng(name, "card")); y = np.interp(np.arange(n) * SS._SR / RATE, np.arange(len(y)), y)
    y *= np.clip(np.minimum(np.arange(n) / (0.4 * RATE), (n - np.arange(n)) / (0.9 * RATE)), 0, 1); sf.write(out, np.repeat(y[:, None], 2, 1).astype(np.float32), RATE, subtype="FLOAT")
    lu = AB.loudness(out)[0]; g = 10 ** ((want - CARD_UNDER - lu) / 20) if lu is not None and lu > -60 else 0.3
    sf.write(out, np.repeat((y * g).clip(-0.5, 0.5)[:, None], 2, 1).astype(np.float32), RATE)

COVER_ROWS = ((0.42, 0.34, 0.25, 0.71), (0.30, 0.17, 0.20, 0.88), (0.30, 0.17, 0.16, 0.40), (0.30, 0.62, 0.20, 0.88), (0.22, 0.13, 0.14, 0.91), (0.22, 0.68, 0.14, 0.90), (0.22, 0.13, 0.12, 0.30))      # the length: its share of the height, its middle; the words under it: the same
def _cover_letters(pic, size, a, b):
    """The two lines of a joined film's cover off everybody's eyes: as ever, else sky and ground, else both in the sky or both low, smaller only at the end."""
    B = _eyes_in(pic, size); best = None
    for t1, y1, t2, y2 in COVER_ROWS:
        one = lettered(size, a, tall=t1, wide=0.9, at=(0.5, y1), ink=(255, 210, 63), most=0.32); two = lettered(size, b, tall=t2, wide=0.8 if y2 < 0.8 else 0.68, at=(0.5, y2), most=0.2); over = _over(one, B) + _over(two, B)      # low in the picture the time stands on the right
        if best is None or over < best[0]: best = (over, one, two)
        if not over: break
    return best[1:]

def night_covers(p, pics, sec, wd, night=True):
    """The joined film's two covers: a painting of each of its two best films with the true length on it; for the night gone dark and blue."""
    import numpy as np
    from PIL import Image
    w, h = 1280, 720; Y, X = np.mgrid[0:h, 0:w]; edge = 1 - 0.55 * np.clip(np.hypot((X / w - 0.5) / 0.75, (Y / h - 0.5) / 0.75), 0, 1)[..., None]; out = []
    for k, pic in enumerate(pics[:2], 1):
        im = np.asarray(_wide(pic, w, h), np.float32); grey = im.mean(2, keepdims=True); im = (0.6 * im + 0.4 * grey) * np.float32([0.42, 0.50, 0.72]) * edge if night else im * edge
        im = Image.fromarray(im.clip(0, 255).astype(np.uint8)).convert("RGBA")
        for let in _cover_letters(pic, (w, h), span(sec).upper(), "TO FALL ASLEEP" if night else "WHAT IF STORIES"): im.alpha_composite(let)
        out.append(os.path.join(wd, f"cover{k}.jpg")); im.convert("RGB").save(out[-1], quality=93)
    return out

def story_covers(p, films, pics, wd):
    """The full story's two covers: the first part's own cover and the last part's, each with a band that says FULL STORY."""
    from PIL import Image, ImageDraw
    from whatifs import drawn as DR, publish as PUB
    out = []
    for k, (f, pic) in enumerate(((films[0], pics[0]), (films[-1], pics[-1])), 1):
        base = os.path.join(wd, f"was{k}.img")
        try: PUB.drive_download(str(f["row"].get("cover") or "")[6:], base) if str(f["row"].get("cover") or "").startswith("drive:") else None; im = _wide(base, 1280, 720)
        except Exception as x: log(f"joined film {p['id']}: a part's cover could not be read, its painting stands in: {scrub(x)[:100]}", "WARN", p["id"]); im = _wide(pic, 1280, 720)
        d = ImageDraw.Draw(im); d.rectangle((0, 596, 1280, 720), fill=(23, 15, 28)); d.rectangle((0, 590, 1280, 598), fill=(255, 210, 63)); d.text((40, 660), "FULL STORY", font=DR.font(104), fill=(255, 210, 63), anchor="lm")      # left: YouTube's time stands lower right
        out.append(os.path.join(wd, f"cover{k}.jpg")); im.save(out[-1], quality=93)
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
    from whatifs import paintfilm as PF
    if not rec or not (rec.get("drawer") in ("stage", "kit3d") or PF.is_painted(rec)): raise Held(f"a film of it ({row.get('title') or fid}) has no record of our stage or our painters")
    return {"row": row, "rec": rec, "path": path, "cut": min(cut_at(rec["lines"], rec["clock"]), float(_probe(path) or 0)), "times": CW.times(rec["clock"])[0]}

def _build(p, wd, now):
    """The joined film's file and its row, by the road its paper names."""
    return (_build_cards if p.get("cards") else _build_words)(p, wd, now)

def _build_words(p, wd, now):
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
        new.append({"kind": kind, "frames": frames, "fast": fast, "wav": wav, "clock": clock, "lines": [u.get("text") or s for u, s in zip(v["units"], says[k])], "video": _picture(p, k, films[k + 1]["thing"] if kind == "bridge" else "", clock, wd, have)})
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

def ending(f, fps, whole=False):
    """(its frames in the joined film, the seconds it fades). It goes in the quiet after its last word: at most REST_S after it, never into the next word; whole = it runs to its own end."""
    full = float(_probe(f["path"]) or 0); W = [w for w in f["rec"]["clock"]["words"] if w.get("w")]
    if whole: return math.floor(full * fps + 1e-6), 0.04
    cut = f["cut"]; last = max((w["t1"] for w in W if w["t0"] < cut - 1e-6), default=cut); nxt = min((w["t0"] for w in W if w["t0"] >= cut - 1e-6), default=full)
    n = math.floor(min(full, max(cut, min(nxt, last + REST_S))) * fps + 1e-6); return n, round(min(FADE_S, max(0.04, n / fps - last)), 3)

def _pace(films, kind):
    """Pictures a second of the joined film: the films' own, so nothing stutters; half of it in the night film (a calm picture, half the machine time)."""
    def rate(path):
        a, _, b = (_probe(path, "stream=r_frame_rate") or "").partition("/")
        try: return round(float(a) / float(b or 1))
        except (ValueError, ZeroDivisionError): return 0
    top = max(rate(f["path"]) for f in films); top = top if top in (25, 30, 50, 60) else 30
    return {50: 25, 60: 30}.get(top, top) if kind == NIGHT else top

def _chapters(films, starts, lengths, kind):
    """[[second, name]]: one a film, named by its title; in a full story each part's own chapters."""
    from whatifs import setjudge as SJ
    if kind != STORY: return [[round(t, 2), str(f["row"].get("title") or f"Story {k}")] for k, (f, t) in enumerate(zip(films, starts), 1)]
    out = []
    for k, (f, t, sec) in enumerate(zip(films, starts, lengths), 1):
        try: own = CF.chapters(f["rec"], f["rec"]["clock"])
        except Exception as x: log(f"joined film: the chapters of part {k} could not be read: {scrub(x)[:100]}", "WARN"); own = []
        own = [c for c in own if c[0] <= sec - SJ.CHAPTER_S]
        if not own or own[0][0] > 0: own = [[0.0, str(f["row"].get("title") or "")], *own]
        while out and k > 1 and t - out[-1][0] < SJ.CHAPTER_S: out.pop()
        for i, (s, name) in enumerate(own):
            if i and t + s - out[-1][0] < SJ.CHAPTER_S: continue
            out.append([round(t + s, 2), f"Part {k}: {name}" if not i else str(name)])
    return out

JOIN_S, JOINS_MOST, SOFT_S, JOIN_OUT = 3.0, 9, 1.2, (400, 1200)      # so much of each side of a join is shown, so many joins; a join that hurts is made so soft; the look's answer and thinking in tokens
JOIN_ASK = ("You see and hear the JOINS of one long film made of finished films that follow each other%s. Each join is shown with the last seconds of the one and the first seconds of the next. You are a viewer who is %s. "
            "For each join say what would hurt you there: cut (a sentence is cut off), loud (the next one begins far too loud), sudden (picture or sound break off hard), lost (one does not understand that another %s begins), "
            'or none. Most joins are none.\nAnswer ONLY with this JSON: {"joins": [{"n": <the join, from 1>, "fault": "none|cut|loud|sudden|lost"}]}')

def joins_seen(p, seq, wd, fps, ask=None):
    """A joined film's joins are looked at ONCE by a viewer, before the pieces are laid together: every film in it was judged, their joins by code alone. A join that is sudden or loud is made softer, once; a sentence cut off
    or a join nobody understands is a note. {"joins": n, "faults": {join: fault}, "softer": [..]} or {"unjudged": why}. It holds nothing and raises nothing."""
    from whatifs import governor as G, models as M
    if not S("LAST_MENDS_ON", bool): return {}
    try:
        films = [i for i, x in enumerate(seq) if x["kind"] == "film"]; at = list(zip(films, films[1:]))[:JOINS_MOST]
        if not at: return {}
        if (was := p.get("joins")) is not None: return _mend_joins(was["faults"], at, seq, fps) if "faults" in was else {"unjudged": "a job was cut while they were looked at"}      # built anew by a later job: nothing is asked twice
        parts, secs = [], 0.0
        def small(x, k, head, tail):
            """The first or last seconds of a piece, small, with its sound."""
            nonlocal secs
            n = x["frames"] / fps; a = 0.0 if head or not tail else max(0.0, n - JOIN_S); d = min(n, JOIN_S) if head or tail else n; out = os.path.join(wd, f"join{k}.mp4"); secs += d
            _ff("-ss", f"{a:.3f}", "-i", x["video"], "-ss", f"{a:.3f}", "-i", x["sound"], "-t", f"{d:.3f}", "-map", "0:v", "-map", "1:a", "-vf", "scale=360:-2,fps=10,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "32", "-c:a", "aac", "-b:a", "48k", "-ac", "1", "-ar", "24000", out); parts.append(out)
        rows = []
        for j, (i, k) in enumerate(at, 1):
            t = secs; small(seq[i], f"{j}a", False, True)
            for q in range(i + 1, k): small(seq[q], f"{j}b{q}", False, False)
            small(seq[k], f"{j}c", True, False); rows.append(f"join {j}: from {t:.0f} to {secs:.0f} s")
        lst, whole = os.path.join(wd, "joins.txt"), os.path.join(wd, "joins.mp4")
        with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") for x in parts))
        _ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", whole)
        for x in parts: os.remove(x)
        inr = join_inr(secs); ok, why = G.extras_allowed(inr, kind="film", ref=p["id"])
        if not ok: return {"unjudged": "no room in the month's money"}
        p["joins"] = {}; _keep(p)      # written down before the money goes
        night = p.get("kind") == NIGHT; system = JOIN_ASK % ((", to fall asleep to", "falling asleep in the dark", "story") if night else (": the parts of one story", "in the middle of the story", "part") if p.get("kind") == STORY else ("", "watching on", "story"))
        got = (ask or (lambda s, t, f: M.ask_video(s, t, f, episode=p["id"], role="gem_flash", fake={"joins": []}, max_tokens=JOIN_OUT[0], think=JOIN_OUT[1], low=True)))(system, "\n".join(rows), whole); os.remove(whole)
        if not isinstance(got, dict) or not isinstance(got.get("joins"), list): return {"unjudged": "no answer"}
        p["joins"]["faults"] = faults = {str(x["n"]): str(x.get("fault")).strip().lower() for x in got["joins"] if isinstance(x, dict) and type(x.get("n")) is int and 1 <= x["n"] <= len(at) and str(x.get("fault")).strip().lower() in ("cut", "loud", "sudden", "lost")}; _keep(p)
        return _mend_joins(faults, at, seq, fps)
    except Exception as e: log(f"joined film {p.get('id')}: its joins were not looked at ({type(e).__name__}: {scrub(e)[:100]})", "WARN", p.get("id")); return {"unjudged": type(e).__name__}

def _mend_joins(faults, at, seq, fps):
    softer = []
    for j, fault in sorted(faults.items()):
        if fault not in ("loud", "sudden") or not 1 <= int(j) <= len(at): continue
        i, k = at[int(j) - 1]
        if fault == "sudden": _softer(seq[i], fps, True)
        _softer(seq[k], fps, False); softer.append(int(j))
    return {"joins": len(at), "faults": dict(faults), "softer": softer}

def join_inr(secs):
    """The most one look at the joins costs: small pictures and their sound in, a short answer and a little thinking out (the watcher's price cells)."""
    from whatifs import models as M
    i, o = M._flash_cells(); return round((secs * S("STRANGER_VIDEO_TOK_S", float) * i + sum(JOIN_OUT) * o) / 1e6 * S("USD_INR", float), 2)

def _softer(x, fps, out):
    """One side of a join made softer in place: the sound slides out at a film's end, or in at the next one's beginning; an end's picture goes to black with it. As long as it was."""
    import numpy as np, soundfile as sf
    a, r = sf.read(x["sound"], dtype="float32", always_2d=True); k = min(len(a) // 2, int(SOFT_S * r)); ramp = np.linspace(0.0, 1.0, k, dtype=np.float32)[:, None]
    if out: a[len(a) - k:] *= ramp[::-1]
    else: a[:k] *= 0.25 + 0.75 * ramp      # its first words stay to be heard
    sf.write(x["sound"], a, r)
    if out:
        v = x["video"] + ".soft.mp4"; _picture_piece(x["video"], v, x["frames"], fps, min(SOFT_S, x["frames"] / fps / 2)); os.replace(v, x["video"])

def night_tags(titles):
    """The joined films' own words, at most eight (2 Jan 2027: no fixed phrases)."""
    from whatifs import release as REL
    return list(dict.fromkeys(w for t in titles for w in REL.topic_words({"title": t}, 2)))[:8]

def _build_cards(p, wd, now):
    """A joined film out of what we have: no word is written, no voice and no picture bought. The films, each softly gone after its last word; between two of them the next one's widest painting with its title question
    (in a full story only a breath of dark); at the end of the night film a good night. Everything is made again by a job that comes after a killed one: it costs only minutes."""
    from whatifs import publicdoor as DOOR, shorts2 as SH
    kind, night = p.get("kind") or DAY, p.get("kind") == NIGHT
    if (inr := draw_inr()) > 0: _pays(p, "its machine minutes", inr)
    SF._clock(MINUTES["join"]); films = [_source(f) for f in p["films"]]; n = len(films)
    if not _still_public([f["row"] for f in films]): raise Held("a film of it is not public on YouTube any more")
    fps = _pace(films, kind); pics = [painting(f, wd, k) for k, f in enumerate(films)]; want = NIGHT_LUFS if night else S("SHORT_LUFS", float); want = want if want < 0 else -14.0
    seq, lines, words, marks, starts, lengths, t = [], [], [], [], [], [], 0

    def card(k, pic, text, sec, close=False):
        nonlocal t
        v, a, m = os.path.join(wd, f"c{k}.mp4"), os.path.join(wd, f"c{k}.wav"), round(sec * fps)
        _card(pic, text, v, m, fps, 0.7 if night else 1.0, close); _card_sound(a, m, fps, want, f"{p['id']}|{k}"); seq.append({"kind": "end" if close else "bridge", "video": v, "sound": a, "frames": m}); t += m

    for k, f in enumerate(films):
        if k and kind == STORY: b = _black(wd, fps); seq.append(b); t += b["frames"]
        elif k: card(k, pics[k], question(f["row"].get("title")), CARD_S)
        frames, fade = ending(f, fps, kind == STORY and k == n - 1); v, a = os.path.join(wd, f"f{k}.mp4"), os.path.join(wd, f"f{k}.wav")
        _picture_piece(f["path"], v, frames, fps, fade); _sound_piece(f["path"], a, frames, fps=fps, fade=fade, night=night); starts.append(t / fps); lengths.append(frames / fps)
        for say, c in zip((str(l.get("say") or "") for l in f["rec"]["lines"]), f["rec"]["clock"]["lines"]):      # the captions: each line that is heard, at its second here
            got = [dict(x, t0=round(x["t0"] + t / fps, 3), t1=round(x["t1"] + t / fps, 3)) for x in f["rec"]["clock"]["words"][c["first"]:c["last"] + 1] if x["w"] and x["t0"] < frames / fps - 1e-6]
            if got: lines.append({"say": say}); marks.append({"first": len(words), "last": len(words) + len(got) - 1, "who": ""}); words.extend(got)
        seq.append({"kind": "film", "video": v, "sound": a, "frames": frames}); t += frames; os.remove(f["path"])      # this machine's copy only: nine films and their pieces fill its disk
    if night: card(n, pics[-1], "Good night", NIGHT_END_S, close=True)
    seen = joins_seen(p, seq, wd, fps)
    fid = p["id"]; path = os.path.join(wd, f"{fid}.mp4"); join(seq, path, night=night); sec = float(_probe(path)); titles = [str(f["row"].get("title") or "") for f in films]; chapters = _chapters(films, starts, lengths, kind)
    had = [r.get("title") for r in store().rows("Specials") if r.get("format") == FORMAT and str(r.get("id")) != fid]
    name = night_title(sec, had) if night else story_title(titles[0], n) if kind == STORY else f"{span(sec)} of What If Stories"
    cv = story_covers(p, films, pics, wd) if kind == STORY else night_covers(p, [pics[i] for i in p["best"]], sec, wd, night)
    SF._store(p, "covers", wd, [os.path.basename(c) for c in cv])
    with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8", newline="\n") as h:      # what comicfilm.send reads
        json.dump({"id": fid, "title": name, "wish": "", "seconds": sec, "chapters": chapters, "lines": lines, "clock": {"words": words, "lines": marks}, "desc": describe(sec, chapters, films, kind), **({"tags": night_tags(titles)} if night else {})}, h)
    SF._store(p, "rec", wd, ["comic.json"]); kept = SH._keep_master(fid, path, cv[0], now)
    if not kept.get("file"): raise Waits("Drive did not keep the finished film: the next job tries again")
    rec = {"kind": kind, "fps": fps, "films": p["films"], "parts": [[x["kind"], x["frames"]] for x in seq], "chapters": chapters, **({"joins": seen} if seen else {})}
    _row({"ts": iso(now), "id": fid, "kind": KIND, "format": FORMAT, "title": name, "status": DOOR.NO_VERDICT, "checks": "code: size, length, sound, chapters, title", "premise": "the parts of one story, joined" if kind == STORY else "our own long films, joined into one",
          "sec": round(sec, 1), "script": "\n".join(titles), "line_map": SPL._js(rec), "yt_id": "", **kept})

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
def loud_walk(path):
    """[(second, how loud the 0.4 s before it are)] of a finished file, ten a second (ffmpeg's EBU R128 meter)."""
    said = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, timeout=1800).stderr
    return [(float(t), float(m)) for t, m in re.findall(r"\bt:\s*([\d.]+)\s+TARGET:\s*\S+ LUFS\s+M:\s*(-?[\d.]+)", said)]

def uneven(walk, rec, whole):
    """[fault] of the night film's sound: a film in it that stands off the whole, a moment that would wake somebody."""
    if not walk: return ["its sound could not be walked through"]
    fps, t, k, bad = rec.get("fps", FPS), 0, 0, []
    for what, n in rec["parts"]:
        a, b = t / fps + 0.4, (t + n) / fps; t += n
        if what != "film": continue
        k += 1; m = [10 ** (x / 10) for s, x in walk if a <= s <= b and x > -70]
        if not m: bad.append(f"film {k} of it cannot be heard"); continue
        gate = sum(m) / len(m) / 10; m = [x for x in m if x >= gate]; lu = 10 * math.log10(sum(m) / len(m))      # as the meter counts a whole: what lies 10 LU under it is a pause
        if abs(lu - whole) > NIGHT_JUMP: bad.append(f"film {k} of it stands {lu - whole:+.1f} LU off the whole, {NIGHT_JUMP:g} is the most")
    s, top = max(walk, key=lambda x: x[1])
    if top - whole > NIGHT_HIT: bad.append(f"at {s:.0f} s it is {top - whole:.1f} LU over the whole, {NIGHT_HIT:g} is the most")
    return bad

def measured(path, rec, name):
    """[fault] of the finished file: its size, its length against its parts, its loudness, its chapters, and that its title names no longer time than it has; of the night film also that no film in it is louder than the others and nothing in it is loud."""
    from whatifs import joinfilm as JF, setjudge as SJ, shortab as AB
    size = _probe(path, "stream=width,height"); sec = float(_probe(path) or 0); want = sum(n for _k, n in rec["parts"]) / rec.get("fps", FPS); kind = rec.get("kind") or DAY; band = NIGHT_BAND if kind == NIGHT else JF.LUFS; lu = AB.loudness(path)[0]; bad = []
    if size != f"{SIZE[0]}x{SIZE[1]}": bad.append(f"it is {size or 'no picture'}, not {SIZE[0]}x{SIZE[1]}")
    if abs(sec - want) > 0.5: bad.append(f"it runs {sec:.1f} s and its parts {want:.1f} s")
    if S("SHORT_LUFS", float) < 0 and (lu is None or not band[0] <= lu <= band[1]): bad.append(f"it is {lu if lu is not None else 'not'} LUFS loud; {band[0]:g} to {band[1]:g}")
    if kind == NIGHT and lu is not None: bad += uneven(loud_walk(path), rec, lu)
    if kind == STORY: return bad + SJ.chapters(rec["chapters"], sec, len(rec["films"]))      # its title is the first part's and names no time; two parts may have two chapters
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
    if not ((_on(DAY) or _on(STORY)) and S("COMIC_ON", bool)) or MG.paused() or S("CHANNEL_SHUT_AT") or shut(now): return ""
    p = current(); after = parse_iso((p or {}).get("after")); up = unsent(now)
    what = "send" if up and _on(_kind(up)) else ("" if after and now < after or not _on(p.get("kind")) else "film") if p else "film" if wanted(now)[1] else ""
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
        most = draw_inr() if p.get("cards") else max(0.0, S("HOUR_MAX_INR", float) - CF._had(p["id"]))      # a film of cards buys nothing: only its machine minutes are held for it
        if most and not G.film_holds(p["id"], most): raise Waits("money: another job holds the last of this month's money")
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
