"""THE VIEWER (27 Dec 2026): a tired viewer at midnight, a stranger without words and code beside them name what tells nothing in a long film; those rows go back to the rows writer, the rest is mended on the stage itself, and what stays is written down, never a hold. See docs/CURRENT/SYSTEM.md."""
import base64, collections, copy, math, re, subprocess

import numpy as np

from whatifs.core import S, iso, log, scrub, store
from whatifs import direction as DIR

QUESTION = ("You clicked this film because of its title and have seen the biggest hits of its kind; a hundred others wait one tap away. For each stretch: would you stay? "
            "Name every stretch where you would swipe: from second, to second, and why in five words: dark, empty, "
            "same picture too long, nothing happens, cannot read it, face missing, ugly, confusing, made for children. Do not be kind. "
            "Name also the three strongest seconds.")
SYSTEM = "You judge the pictures of a film as a viewer would who has seen the biggest hits of this kind. Answer with JSON only, naming only what you see."
WHYS = ("dark", "empty", "same picture too long", "nothing happens", "cannot read it", "face missing", "ugly", "confusing", "made for children")
MEND_WHYS = frozenset(("dark", "empty", "cannot read it", "face missing", "made for children"))
TELLS_WHYS = frozenset(("nothing happens", "confusing", "same picture too long"))      # TELLS (27 Dec 2026): these go back to the rows writer to tell something, never to a line of text for the drawer
STRIP_QUESTION = ("You know nothing of this film. For each numbered strip: what does the person want, what does he do, what changes? "
                  "If you can only say that somebody stands, talks or moves his arms, answer NOTHING.")
STRIP_SYSTEM = "You judge three pictures of a film you know nothing of, without any words. Answer with JSON only, naming only what you see."
DAY_MAX, NIGHT_MAX, SAME_MAX_S, SAME_DIFF_MAX = 70.0, 45.0, 3.5, 3.0      # neighbouring thumbs nearer than SAME_DIFF_MAX mean difference are the same picture (an exact hash never is, in a drawn film)
PER_SHEET, SAMPLE_FPS, STRIPS_PER_SHEET = 48, 2, 16
THUMB = (240, 135)
COLS, ROWS = 8, 6
INS = {"dark": "brighter, in bright daylight with strong light and big clear shapes",
       "empty": "fuller, with at least two people and two things plainly seen in it",
       "cannot read it": "readable at a glance, with large clear shapes and nothing small or faint",
       "face missing": "with the faces plainly seen and looking at us",
       "made for children": "grown-up: grown bodies, dry and knowing looks, quiet colours and one clear light",
       "ugly": "pleasing to look at, clean and clear"}


def on():
    """The switch VIEWER_ON: TRUE = the viewer looks at every drawn long film (whatifs/comicfilm.py); FALSE = nobody looks."""
    return S("VIEWER_ON", bool)


def rounds():
    """At most so many rounds of drawing the lame stretches again (VIEWER_MENDS_MOST)."""
    try: return max(0, int(S("VIEWER_MENDS_MOST", int)))
    except Exception: return 2


LONG_S, OPEN_S, CHARS_A_SECOND = 120.0, 30.0, 20      # L357: in a film over LONG_S the tired viewer gets one picture a second after OPEN_S


def shown(n):
    """L357: which of the n pictures (SAMPLE_FPS a second) the tired viewer is shown."""
    if n / SAMPLE_FPS <= LONG_S: return list(range(n))
    return [i for i in range(n) if i / SAMPLE_FPS < OPEN_S or i % SAMPLE_FPS == 0]


def look_inr(images, chars, role=None):
    """The most one look on one road can cost: its words and sheets in, its answer and low thinking out."""
    from whatifs import models as M
    role = role or M.VISION_ROLES[0]
    pin, pout = M._gem_prices(role, M.model(role))[:2]
    tin = M._gem_in_most(SYSTEM, "x" * int(chars), images=[("image/jpeg", "")] * int(images))
    return (tin * float(pin) + (4000 + M.THINK_ROOM_BY_EFFORT["low"]) * float(pout)) / 1e6 * S("USD_INR", float)


def inr(seconds, rows=0, only_s=None):
    """L357: the most the viewer's first road can cost, exactly the looks measure() asks: the tired viewer's two halves of the film, each one question with its sheets, and one look of the stranger without words over all strips; only_s = a second round: one look over so many mended seconds."""
    try:
        seconds = max(0.0, float(seconds))
        head = len(DIR.text())      # V1: the direction at the head of each of the tired viewer's questions
        if not sheets_on():      # RULES 24: the silent looks hold no money; the one look at the strips is all that is asked
            return look_inr(math.ceil(rows / STRIPS_PER_SHEET), 1000) if rows and only_s is None else 0.0
        if only_s is not None:
            n = len(shown(math.ceil(max(0.0, float(only_s)) * SAMPLE_FPS))) if only_s > 0 else 0
            return look_inr(math.ceil(n / PER_SHEET), 1000 + head + only_s * CHARS_A_SECOND) if n else 0.0
        all_ = shown(math.ceil(seconds * SAMPLE_FPS))
        first = sum(1 for i in all_ if i / SAMPLE_FPS < seconds / 2)
        most = sum(look_inr(math.ceil(n / PER_SHEET), 1000 + head + seconds / 2 * CHARS_A_SECOND) for n in (first, len(all_) - first) if n)
        if rows: most += look_inr(math.ceil(rows / STRIPS_PER_SHEET), 1000)
        return most
    except Exception: return 0.0


def intervals_of(rows, clock):
    """[(from, to, row)] of the rows on the voices' clock."""
    try:
        from whatifs import wholelook as WL
        out = [(a, b, i) for i, (a, b) in enumerate(WL._intervals(rows, clock))]
        if len(out) != len(rows): raise ValueError("row intervals do not match the rows")
        return out
    except Exception:
        total = float(((clock or {}).get("words") or [{}])[-1].get("t1") or 0.0); step = total / max(1, len(rows))
        return [(i * step, (i + 1) * step, i) for i in range(len(rows))]


def _asker(more=None):
    """The viewer's road: the first of models.VISION_ROLES; the second only where the first brought nothing and more(its price) says there is room."""
    from whatifs import models as M
    def ask(system, prompt, images, episode):
        think = M.THINK_ROOM_BY_EFFORT["low"]
        with M.cost_as("viewer"):
            a = M.ask_vision(system, prompt, images, episode=episode, roles=M.VISION_ROLES[:1], think=think)
            if a is None and more and M.VISION_ROLES[1:2] and more(look_inr(len(images), len(system) + len(prompt), M.VISION_ROLES[1])):
                a = M.ask_vision(system, prompt, images, episode=episode, roles=M.VISION_ROLES[1:2], think=think)
        return a
    return ask


def instruction(why):
    """What was missing, told to the drawer in the words of the why."""
    return INS.get(str(why or "").strip().lower(), "brighter and fuller, with its people and things plainly seen")


# ------------------------------------------------------------------ code beside the viewer
def mean_of(frame):
    """The mean brightness (0 to 255) of one picture, grey or colour, array or image."""
    import numpy as np
    a = np.asarray(frame, dtype=np.float64)
    if a.ndim == 3: a = a.mean(axis=2)
    return float(a.mean()) if a.size else 0.0


def seen_of(row):
    """How many things or people the row shows: its people, its things, a crowd, its animals and a plate."""
    row = row if isinstance(row, dict) else {}
    n = sum(1 for p in row.get("who") or [] if isinstance(p, dict) and p.get("person"))
    n += sum(1 for t in row.get("things") or [] if isinstance(t, dict) and t.get("what"))
    n += 1 if row.get("crowd") else 0
    n += len(row.get("animals") or [])
    plate = row.get("insert") if isinstance(row.get("insert"), dict) else None
    n += len([1]) if plate and str(plate.get("text") or "").strip() else 0
    return n


def code_stretches(samples):
    """What code alone names, per row: [{row, why, from, to, place}] -- mean brightness under DAY_MAX by day or NIGHT_MAX by night, fewer than two things or people seen, the same picture for over SAME_MAX_S."""
    samples = sorted((s for s in samples or [] if isinstance(s, dict)), key=lambda s: float(s.get("t") or 0.0))
    out, i = [], 0
    while i < len(samples):
        row = samples[i].get("row"); j = i
        while j < len(samples) and samples[j].get("row") == row: j += 1
        grp = samples[i:j]; a, b = float(grp[0].get("t") or 0.0), float(grp[-1].get("t") or 0.0) + 1.0 / SAMPLE_FPS
        light = str(grp[0].get("light") or "day").strip().lower(); place = str(grp[0].get("place") or "")
        mean = sum(float(s.get("mean") or 0.0) for s in grp) / max(1, len(grp))
        if mean < (NIGHT_MAX if light == "night" else DAY_MAX):
            out.append({"row": row, "why": "dark", "from": round(a, 3), "to": round(b, 3), "place": place})
        if min(int(s.get("seen") or 0) for s in grp) < 2:
            out.append({"row": row, "why": "empty", "from": round(a, 3), "to": round(b, 3), "place": place})
        i = j
    i = 0
    while i < len(samples):
        j = i + 1
        while j < len(samples) and samples[j].get("diff") is not None and float(samples[j]["diff"]) < SAME_DIFF_MAX: j += 1
        if (j - i) / SAMPLE_FPS > SAME_MAX_S + 1e-9:
            a, b = float(samples[i].get("t") or 0.0), float(samples[j - 1].get("t") or 0.0) + 1.0 / SAMPLE_FPS
            for row in dict.fromkeys(s.get("row") for s in samples[i:j]):
                place = next((str(s.get("place") or "") for s in samples[i:j] if s.get("row") == row), "")
                out.append({"row": row, "why": "same picture too long", "from": round(a, 3), "to": round(b, 3), "place": place})
        i = j
    return sorted(out, key=lambda x: (x["from"], str(x["why"]), x["row"] if isinstance(x["row"], int) else 0))


# ------------------------------------------------------------------ the viewer's answer, and what is drawn again
def _why(v):
    t = " ".join(re.sub(r"[^a-z ]", " ", str(v or "").lower()).split())
    for w in ("same picture too long", "cannot read it", "face missing", "nothing happens", "dark", "empty", "ugly", "confusing"):
        if w in t: return w
    if "too long" in t or "same picture" in t: return "same picture too long"
    if "unreadable" in t or "cannot read" in t or "read it" in t: return "cannot read it"
    if "face" in t: return "face missing"
    return t[:40]


def _num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


def said_of(answer):
    """{"swipe": [{from, to, why}], "strongest": [seconds]} of one answer, however it was worded; unreadable pieces are left out."""
    if isinstance(answer, list) and len(answer) == 1: answer = answer[0]
    if not isinstance(answer, dict): return {"swipe": [], "strongest": []}
    raw = next((answer[k] for k in ("swipe", "swipes", "leave", "stretches", "broken") if isinstance(answer.get(k), list)), [])
    out = []
    for x in raw:
        if not isinstance(x, dict): continue
        a = _num(x.get("from", x.get("from_second", x.get("at", x.get("second", x.get("start"))))))
        b = _num(x.get("to", x.get("to_second", x.get("end"))))
        if a is None: continue
        if b is None or b < a: b = a + 0.5
        out.append({"from": round(max(0.0, a), 3), "to": round(max(a, b), 3), "why": _why(x.get("why", x.get("what", x.get("reason", ""))))})
    strong = next((answer[k] for k in ("strongest", "best", "strong") if isinstance(answer.get(k), list)), [])
    return {"swipe": out, "strongest": [round(float(v), 3) for v in strong if _num(v) is not None]}


def _place(rows, i):
    r = rows[i] if isinstance(rows, list) and isinstance(i, int) and 0 <= i < len(rows) and isinstance(rows[i], dict) else {}
    return str(r.get("place") or r.get("set") or "")


def tells_back(rows, intervals, strips, said, shares):
    """TELLS sent back to the rows writer: [{row, why, saw, from, to, place}] for every row over 1.2 s
    that the stranger without words answered NOTHING, that the tired viewer named nothing happens,
    confusing or same picture too long, or whose own share (moves.measure) is under half of MOVE_MIN
    with no deed named. Rows with still_why and frozen rows never go back."""
    from whatifs import moves as MV
    told = (strips or {}).get("told") or {}
    nothing = set()
    for r in (strips or {}).get("nothing") or []:
        try: nothing.add(int(r))
        except (TypeError, ValueError): pass
    saw_of = (strips or {}).get("saw") or {}
    tired = {}
    for x in (said or {}).get("swipe") or []:
        if not isinstance(x, dict) or str(x.get("why") or "") not in TELLS_WHYS: continue
        for a, b, i in intervals or []:
            if float(x.get("from") or 0) < b and a < float(x.get("to") or 0): tired.setdefault(i, x["why"])
    frozen = MV.frozen_rows(rows)
    out = []
    for a, b, i in intervals or []:
        if b - a <= 1.2 or not (0 <= i < len(rows or [])): continue
        r = rows[i] if isinstance(rows[i], dict) else {}
        if str(r.get("still_why") or "").strip() or (i < len(frozen) and frozen[i]): continue
        share = shares[i] if isinstance(shares, (list, tuple)) and i < len(shares) else None
        named = i in told and str(told.get(i) or "").strip()
        if i in nothing:
            saw = str(saw_of.get(i) or "").strip() or "NOTHING"
        elif i in tired:
            saw = f"{tired[i]}" + (f" ({str(saw_of.get(i) or '').strip()})" if str(saw_of.get(i) or "").strip() else "")
        elif share is not None and not named:
            try: low = float(share) < MV.min_share() / 2 - 1e-9
            except Exception: low = False
            if not low: continue
            saw = "hardly anything moves in it"
        else: continue
        out.append({"row": i, "why": "tells", "saw": saw, "from": round(float(a), 3), "to": round(float(b), 3), "place": _place(rows, i)})
    return out


def stage_mend(row, why):
    """TELLS: the stage mend of one row for one why, changing what is really drawn (a copy; the row
    as written where nothing on the stage can mend it). Dark: the light one step brighter, or another
    light of the place. Empty: a thing the stage has in this set, else a crowd. Face missing: the
    camera on a person, size face (waist where his hands must be seen). Cannot read it: the camera
    one size nearer. Text in "wants" mends nothing on the stage."""
    if not isinstance(row, dict): return row
    from whatifs import stagerows as SR
    r = copy.deepcopy(row); why = str(why or "").strip().lower()
    cam = r.get("camera") if isinstance(r.get("camera"), dict) else {}
    persons = [p.get("person") for p in r.get("who") or [] if isinstance(p, dict) and p.get("person")]
    if why == "dark":
        step = {"night": "evening", "evening": "day", "rain": "day"}
        if str(r.get("light") or "") in step: r["light"] = step[str(r["light"])]
        else:
            e = SR.catalogue().get(r.get("set") or r.get("place") or "") or {}
            if "morning" in (e.get("lights") or []): r["light"] = "morning"
    elif why == "empty":
        e = SR.catalogue().get(r.get("set") or r.get("place") or "") or {}
        have = {str(t.get("what") or "") for t in r.get("things") or [] if isinstance(t, dict)}
        ats = list(e.get("put") or []) + list(e.get("walls") or [])
        cand = next((w for w in e.get("things") or [] if w not in have), None)
        if cand and ats: r["things"] = list(r.get("things") or []) + [{"what": cand, "at": ats[0], "state": "", "text": ""}]
        elif not r.get("crowd"): r["crowd"] = [{"n": 2, "deed": "stand"}]
    elif why == "face missing" and persons:
        on = str(cam.get("on") or "") if str(cam.get("on") or "") in persons else persons[0]
        cam["on"] = on; cam["size"] = "waist" if SR.hands(r, on) else "face"
        for k in ("from", "whose", "past", "over"): cam.pop(k, None)
        r["camera"] = cam
    elif why == "cannot read it":
        nearer = {"room": "whole", "whole": "waist", "waist": "face"}
        nxt = nearer.get(str(cam.get("size") or ""))
        if nxt and not (nxt == "face" and persons and SR.hands(r, str(cam.get("on") or "") if str(cam.get("on") or "") in persons else persons[0])):
            cam["size"] = nxt; r["camera"] = cam
    return r


def plan(code, said, intervals, rows, strips=None, shares=None):
    """{"mend": [{rows, why, from, to, place}], "lame": [{why, row, place, from, to}], "back": [...]}: drawn again are the stretches code and the viewer both name, and every stretch the viewer names dark, empty, cannot read it or face missing; TELLS rows (nothing happens, confusing, same picture too long, NOTHING, or too little motion with no deed named) go back to the rows writer instead; lame is everything either named, one line a row and a why."""
    intervals = [(float(a), float(b), int(r)) for a, b, r in intervals or []]
    by = {}
    for x in code or []:
        if isinstance(x, dict) and isinstance(x.get("row"), int):
            by.setdefault((x["row"], str(x.get("why") or "")), dict(x, place=str(x.get("place") or _place(rows, x["row"]))))
    model = []
    for x in (said or {}).get("swipe") or []:
        rs = [r for a, b, r in intervals if b > float(x["from"]) and a < float(x["to"])]
        if not rs and intervals: rs = [min(intervals, key=lambda z: abs(z[0] - float(x["from"])))[2]]
        for r in rs: model.append({"row": r, "why": x["why"], "from": float(x["from"]), "to": float(x["to"]), "place": _place(rows, r)})
    for x in model: by.setdefault((x["row"], x["why"]), x)
    mend = {}
    for x in model:
        if x["why"] in TELLS_WHYS: continue      # TELLS: these are sent back to the writer to tell something; a line for the drawer never tells
        both = any((x["row"] == c.get("row") and float(x["from"]) < float(c.get("to") or 0) and float(c.get("from") or 0) < float(x["to"]))
                   for c in code or [] if isinstance(c, dict))
        if both or x["why"] in MEND_WHYS:
            g = mend.setdefault((x["row"], x["why"]), {"rows": [x["row"]], "why": x["why"], "from": x["from"], "to": x["to"], "place": x["place"]})
            g["from"], g["to"] = min(g["from"], x["from"]), max(g["to"], x["to"])
    lame = [{"why": x["why"], "row": x["row"], "place": x["place"], "from": round(float(x.get("from") or 0.0), 3), "to": round(float(x.get("to") or 0.0), 3)}
            for x in by.values()]
    return {"mend": sorted(mend.values(), key=lambda g: (g["from"], g["rows"][0], g["why"])),
            "back": tells_back(rows, intervals, strips, said, shares),
            "lame": sorted(lame, key=lambda x: (x["from"], x["row"], x["why"]))}


def begins_in(second, lame):
    """Does this second fall in a named stretch? (The stretch's own first second counts, its last does not.)"""
    try: s = float(second)
    except (TypeError, ValueError): return False
    for x in lame or []:
        if isinstance(x, dict) and _num(x.get("from")) is not None and _num(x.get("to")) is not None and float(x["from"]) <= s < float(x["to"]): return True
    return False


def lame_lines(items):
    """The lame stretches as lines for the record and the lesson book: "lame: why, row, place"."""
    return [f"lame: {x.get('why') or '?'}, row {x.get('row')}, {x.get('place') or '?'}" for x in items or [] if isinstance(x, dict)]


def note(fid, items):
    """What stays lame into the lesson book (tab Lessons, applies_to the drawer), one row a stretch."""
    lines = lame_lines(items)
    if lines: store().append("Lessons", [{"ts": iso(), "lesson": ln, "evidence": str(fid or "")[:80], "applies_to": "drawer"} for ln in lines])
    return lines


def commonest(n=3, lessons=None):
    """The n commonest lame whys ever written in the lesson book, commonest first."""
    if lessons is None:
        try: lessons = store().rows("Lessons")
        except Exception: lessons = []
    c = collections.Counter()
    for r in lessons or []:
        t = str((r or {}).get("lesson") or "")
        if t.startswith("lame: "): c[t[6:].split(", row", 1)[0].strip()] += 1
    return [w for w, _n in c.most_common(max(0, int(n)))]


def drawer_note(lessons=None):
    """The three commonest lame stretches, told to the next film's drawer; "" while the viewer is off or nothing was ever lame."""
    if not on(): return ""
    top = commonest(3, lessons)
    return f"Avoid the viewer's lame stretches: {', '.join(top)}." if top else ""


# ------------------------------------------------------------------ the pictures, sheet by sheet
def frames_of(path):
    """The film's pictures at two a second, small colour pictures in their order (ffmpeg)."""
    import cv2, numpy as np
    w, h = 480, 270
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", f"fps={SAMPLE_FPS},scale={w}:{h}:flags=area,format=bgr24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    out = []
    with p.stdout:
        while len(raw := p.stdout.read(w * h * 3)) == w * h * 3:
            im = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
            out.append(cv2.resize(im, THUMB).copy())
    if p.wait() != 0 or not out: raise RuntimeError("the film's pictures could not be read")
    return out


def sheet_of(thumbs, secs):
    """One sheet: at most PER_SHEET pictures in a grid, each numbered with its second."""
    import cv2, numpy as np
    thumbs = list(thumbs or [])[:PER_SHEET]; secs = list(secs or [])
    sheet = np.full((ROWS * THUMB[1], COLS * THUMB[0], 3), 128, np.uint8)
    for k, im in enumerate(thumbs):
        y, x = (k // COLS) * THUMB[1], (k % COLS) * THUMB[0]
        a = np.asarray(im)
        if a.shape[:2] != (THUMB[1], THUMB[0]):
            a = cv2.resize(a, THUMB) if a.size else np.full((THUMB[1], THUMB[0], 3), 128, np.uint8)
        sheet[y:y + THUMB[1], x:x + THUMB[0]] = a[:, :, :3] if a.ndim == 3 else cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
        s = secs[k] if k < len(secs) else k / SAMPLE_FPS
        label = str(int(s)) if float(s).is_integer() else f"{float(s):.1f}"
        cv2.rectangle(sheet, (x, y), (x + 8 + 10 * len(label), y + 26), (0, 0, 0), -1)
        cv2.putText(sheet, label, (x + 4, y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    return sheet


def _sheet_b64(sheet):
    import cv2
    ok, buf = cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ok: raise RuntimeError("the sheet could not be made")
    return ("image/jpeg", base64.b64encode(buf.tobytes()).decode())


def words_between(clock, a, b):
    """The words spoken between two seconds, by the voices' clock."""
    return " ".join(str(w.get("w") or "") for w in (clock or {}).get("words") or [] if float(w.get("t1") or 0) > a and float(w.get("t0") or 0) < b)


def sheets_on():
    """Is the tired viewer asked sheet by sheet (cell REPEAT_JUDGES_ON)?"""
    return S("REPEAT_JUDGES_ON", bool)


def ask_sheets(thumbs, secs, texts, ep, ask=None):
    """The viewer's answer over one stretch of the film in ONE question (L357): its sheets together, each picture numbered with its second, the words spoken there. `ask(system, prompt, images, episode)` may stand in (a test's fake)."""
    ask = ask or _asker()
    thumbs, secs = list(thumbs), list(secs)
    if not thumbs: return {"swipe": [], "strongest": []}
    images = [_sheet_b64(sheet_of(thumbs[k:k + PER_SHEET], secs[k:k + PER_SHEET])) for k in range(0, len(thumbs), PER_SHEET)]
    text = " ".join(str(t or "") for t in texts or [] if str(t or "").strip())
    prompt = (f"{QUESTION}\nAnswer as JSON: {{\"swipe\": [{{\"from\": <second>, \"to\": <second>, \"why\": \"<why>\"}}], "
              f"\"strongest\": [<second>, <second>, <second>]}}\n"
              f"PICTURES: {len(thumbs)} pictures on {len(images)} sheets in order, each numbered with its second ({secs[0]:g} to {secs[-1]:g} seconds).\n"
              f"WORDS SPOKEN THERE: {text or '(no words)'}")
    from whatifs import tellkind as TK
    try: got = said_of(ask(DIR.head(TK.at_head(SYSTEM, be=True, was=" as a viewer would who has seen the biggest hits of this kind")), prompt, images, ep))
    except Exception as x:
        log(f"viewer: the sheets were not looked at ({scrub(x)[:120]})", "WARN", ep); return {"swipe": [], "strongest": []}
    return {"swipe": got["swipe"], "strongest": got["strongest"][:3]}


# ------------------------------------------------------------------ the viewer without words: three pictures a row
_TRIVIAL_STRIP = frozenset(("stands", "standing", "talks", "talking", "sits", "sitting", "waits", "looks", "moves", "move",
                            "his", "her", "arms", "arm", "somebody", "someone", "he", "she", "they", "only", "person"))


def strip_sheet(strips):
    """One sheet of strips: each strip is three small pictures in a line (first, middle, last), numbered by its row."""
    import cv2, numpy as np
    strips = list(strips or [])
    sheet = np.full((max(1, len(strips)) * THUMB[1], 3 * THUMB[0], 3), 128, np.uint8)
    for k, (row, thumbs) in enumerate(strips):
        y = k * THUMB[1]
        for j, im in enumerate(list(thumbs or [])[:3]):
            a = np.asarray(im)
            if a.shape[:2] != (THUMB[1], THUMB[0]):
                a = cv2.resize(a, THUMB) if a.size else np.full((THUMB[1], THUMB[0], 3), 128, np.uint8)
            sheet[y:y + THUMB[1], j * THUMB[0]:(j + 1) * THUMB[0]] = a[:, :, :3] if a.ndim == 3 else cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
        label = str(row)
        cv2.rectangle(sheet, (0, y), (8 + 10 * len(label), y + 26), (0, 0, 0), -1)
        cv2.putText(sheet, label, (4, y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    return sheet


def strips_of(answer, given):
    """{"told": {row: "want..; does..; changes.."}, "nothing": [rows], "saw": {row: words}} of one answer,
    however it was worded; a strip with no deed named (nothing, empty, or only standing, talking, moving
    his arms) tells nothing."""
    given = list(given or [])
    if isinstance(answer, list) and len(answer) == 1: answer = answer[0]
    told, nothing, saw = {}, set(), {}
    if not isinstance(answer, dict): return {"told": None, "nothing": [], "saw": saw}      # an answer nobody can read is no answer (K35)
    for r in answer.get("nothing") or []:
        try: nothing.add(int(r))
        except (TypeError, ValueError): pass
    raw = next((answer[k] for k in ("strips", "rows", "told", "answers") if isinstance(answer.get(k), list)), [])
    for pos, x in enumerate(raw):
        if not isinstance(x, dict): continue
        row = next((x[k] for k in ("row", "i", "n", "strip") if x.get(k) is not None), None)
        if isinstance(row, bool): continue
        try: row = int(row)
        except (TypeError, ValueError): continue
        if row not in given:
            if 0 <= row < len(given): row = given[row]
            elif 1 <= row <= len(given): row = given[row - 1]
            else: continue
        vals = {k: str(x.get(k) or "").strip() for k in ("want", "wants", "does", "do", "changes", "changed", "change", "saw", "sees")}
        want, does, changes = vals["want"] or vals["wants"], vals["does"] or vals["do"], vals["changes"] or vals["changed"] or vals["change"]
        extra = " ".join(v for k, v in vals.items() if k not in ("want", "wants", "does", "do", "changes", "changed", "change") and v)
        raw_text = " ".join(v for v in (want, does, changes, extra) if v)
        if raw_text: saw[row] = raw_text
        joined = " ".join(v for v in (want, does, changes, extra) if v and v.upper() != "NOTHING")
        words = re.findall(r"[a-z]+", joined.lower())
        if not joined or set(words) <= _TRIVIAL_STRIP:
            nothing.add(row)
        else:
            told[row] = "; ".join(p for p in (f"want: {want}" if want else "", f"does: {does}" if does else "",
                                              f"changes: {changes}" if changes else "", extra) if p)
    for r in given:
        if r not in told: nothing.add(r)
    return {"told": told, "nothing": sorted(nothing - set(told)), "saw": saw}


def ask_strips(strips, ep, ask=None):
    """The stranger without words over every strip in ONE question (L357): sheets of STRIPS_PER_SHEET
    strips, three pictures in a line a row, numbered, without the spoken words, the title or the story.
    `ask(system, prompt, images, episode)` may stand in (a test's fake)."""
    ask = ask or _asker()
    strips = [(int(r), list(t or [])) for r, t in strips or [] if isinstance(r, int) and t]
    if not strips: return {"told": {}, "nothing": [], "saw": {}}
    given = [r for r, _t in strips]
    images = [_sheet_b64(strip_sheet(strips[k:k + STRIPS_PER_SHEET])) for k in range(0, len(strips), STRIPS_PER_SHEET)]
    prompt = (f"{STRIP_QUESTION}\nAnswer as JSON: {{\"strips\": [{{\"row\": <row>, \"want\": \"...\", \"does\": \"...\", \"changes\": \"...\"}}], "
              f"\"nothing\": [<row>, ...]}}\n"
              f"STRIPS: {len(strips)} numbered strips on {len(images)} sheets, three pictures in a line (first, middle, last), numbered by their row: {', '.join(map(str, given))}.")
    try: return strips_of(ask(STRIP_SYSTEM, prompt, images, ep), given)
    except Exception as x:
        log(f"viewer: the strips were not looked at ({scrub(x)[:120]})", "WARN", ep)
        return {"told": None, "nothing": [], "saw": {}}      # not looked at is not "tells nothing": else no Short could be cut from the film (checker K35)


def measure(path, script, clock, ep, ask=None, only=None, more=None):
    """One look at a drawn and voiced film: the stranger without words (TELLS strips, before the tired
    viewer's question), the tired viewer and code beside them. {"code", "said", "strips", "shares", "mend",
    "back", "lame", "strongest", "seconds"}; mend, back and lame as in plan(). only = the rows of a
    second round (L357): one tired look over those stretches alone, no strips, nothing named outside
    them. more(rupees) -> may the second road be bought."""
    rows = (script or {}).get("rows") or []
    painted = isinstance((script or {}).get("painted"), dict)      # 30 Dec 2026: a painted film's rows are stand-ins without its figures; whether a picture is empty is the viewer's word, not the row's
    ask = ask or _asker(more)
    intervals = intervals_of(rows, clock)
    thumbs = frames_of(path)
    secs = [i / SAMPLE_FPS for i in range(len(thumbs))]
    def row_at(t):
        for a, b, r in intervals:
            if a <= t < b: return r
        return intervals[-1][2] if intervals else 0
    samples, prev = [], None
    for t, im in zip(secs, thumbs):
        r = rows[row_at(t)] if rows and 0 <= row_at(t) < len(rows) else {}
        diff = None if prev is None else float(np.abs(np.asarray(im, dtype=int) - np.asarray(prev, dtype=int)).mean())
        samples.append({"t": t, "mean": mean_of(im), "seen": 2 if painted else seen_of(r), "row": row_at(t),
                        "light": str(r.get("light") or "day").lower(), "place": str(r.get("place") or ""), "diff": diff})
        prev = im
    def thumb_at(t):
        return thumbs[min(len(thumbs) - 1, max(0, int(float(t) * SAMPLE_FPS)))] if thumbs else None
    strips = [(i, [thumb_at(a), thumb_at((a + b) / 2), thumb_at(b - 1.0 / SAMPLE_FPS)])
              for a, b, i in intervals if b - a > 1.2 and thumbs and only is None]
    got_strips = ask_strips(strips, ep, ask=ask) if strips else {"told": {}, "nothing": [], "saw": {}}
    if only is None: got_strips["unasked"] = sorted(i for a, b, i in intervals if b - a <= 1.2)      # too short to be asked about: it speaks neither for nor against a Short
    see = shown(len(thumbs))
    if only is not None: see = [i for i in see if row_at(secs[i]) in only]
    total = len(thumbs) / SAMPLE_FPS
    halves = [see] if only is not None else [[i for i in see if secs[i] < total / 2], [i for i in see if secs[i] >= total / 2]]
    answers = []
    for part in halves if sheets_on() else ():      # V1: the tired viewer repeats the one viewer of the finished film and is silent
        if not part: continue
        ends = [secs[j] for j in part[1:]] + [secs[part[-1]] + 1.0]
        texts = [words_between(clock, secs[i], min(e, secs[i] + 1.0)) for i, e in zip(part, ends)]
        answers.append(ask_sheets([thumbs[i] for i in part], [secs[i] for i in part], texts, ep, ask=ask))
    strong = []
    for k in range(3):
        for a in reversed(answers):      # the second half first: the highest moment sits late
            for x in a["strongest"][k:k + 1]:
                if x not in strong: strong.append(x)
    said = {"swipe": [x for a in answers for x in a["swipe"]], "strongest": strong[:3]}
    code = code_stretches(samples)
    shares, film_move = [None] * len(rows), None
    try:
        from whatifs import moves as MV
        got_m = MV.measure(path, spans=[(a, b) for a, b, _i in intervals], frozen=MV.frozen_rows(rows))
        shares = list(got_m.get("rows") or shares); film_move = {"share": got_m["share"], "moments": got_m["moments"]}
    except Exception as x: log(f"viewer: the rows' own motion was not measured ({scrub(x)[:120]})", "WARN", ep)
    got = plan(code, said, intervals, rows, got_strips, shares)
    if only is not None:
        got = {"mend": [m for m in got["mend"] if set(m["rows"]) & set(only)], "back": [x for x in got["back"] if x["row"] in only],
               "lame": [x for x in got["lame"] if x["row"] in only]}
    return {"code": code, "said": said, "strips": got_strips, "shares": shares, "mend": got["mend"], "back": got["back"],
            "lame": got["lame"], "strongest": said["strongest"], "move": film_move,
            "seconds": len(thumbs) / SAMPLE_FPS}
