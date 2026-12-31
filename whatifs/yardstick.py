"""Every new long script read blind beside our best film (28 Dec 2026): the measure film, the blind reading, its one mend and the lesson-book line. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import json
import os
import re

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, store

AGE_DAYS = 7
BOOK_PREFIX = "against our best film:"
VIEWER = ("You are twenty-two. You love this kind of film and have seen its biggest hits. "
          "Below are the words only of two films, nothing else: no pictures and no titles. "
          "You do not know which film is which, and they were not made to impress you. "
          "Read both as that viewer. Say honestly which one you would finish, where your thumb would move on to the next film (the number of the line), "
          "and how strongly each film grips you: thrill, fear, wonder, love, laughter, whatever it promises.")
ASK = """Answer ONLY with this JSON: {"finish": "A or B: the one you would finish", "thumb_a": [the numbers of the lines in film A where you would move on], "thumb_b": [the same for film B], "power_a": a number 0 to 10: how strongly film A grips you, "power_b": the same for film B, "next_a": a number 0 to 10: how much you want the next part of film A, "next_b": the same for film B, "lacks": "what the weaker one has not, at most 20 words"}"""
MEND_ASK = """STEP: THE YARDSTICK MEND. A viewer who loves such films read these lines beside a stronger film and would have moved on where named below; what the weaker one lacks is named too. Mend ONLY the lines named, one line for one line, so the film holds him: keep every plant, pay and mark, and every count of the law; change nothing else.
Answer ONLY with this JSON: {"lines": [{"i": line number, "to": [the ONE line that stands there now]}]}
""" + "THE FORM OF A LINE"  # replaced by comicwrite.LINE_FORM where the mend is asked (see run)


def on():
    return bool(S("YARDSTICK_ON", bool))


def new_first(ep):
    """True when the sum of the new film's id is even: the new script is shown first (film A)."""
    return sum(map(ord, str(ep or ""))) % 2 == 0


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _norm(raw):
    out = []
    for l in raw if isinstance(raw, list) else []:
        if isinstance(l, dict) and str(l.get("say") or "").strip():
            out.append({"say": " ".join(str(l["say"]).split()), "who": " ".join(str(l.get("who") or "").split())})
    return out


def lines_from_text(text):
    """A kept script text as lines: an optional speaker before a colon, bracketed tags left out, headings never spoken."""
    out = []
    for raw in str(text or "").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        s = re.sub(r"^\[[^\]]{1,30}\]\s*", "", s)
        who, say = "", s
        m = re.match(r"^([A-Za-z][A-Za-z ]{0,19}):\s*(.+)$", s)
        if m:
            who, say = m.group(1).strip(), m.group(2).strip()
        say = " ".join(re.sub(r"\[[^\]]{1,30}\]", " ", say).split())
        if say:
            out.append({"say": say, "who": who})
    return out


def _from_json(d):
    if isinstance(d, dict):
        for k in ("lines",):
            if isinstance(d.get(k), list):
                return _norm(d[k])
        paper = d.get("paper") if isinstance(d.get("paper"), dict) else {}
        if isinstance(paper.get("lines"), list):
            return _norm(paper["lines"])
        script = d.get("script") if isinstance(d.get("script"), dict) else {}
        if isinstance(script.get("lines"), list):
            return _norm(script["lines"])
    return _norm(d if isinstance(d, list) else [])


def words_of(fid, st=None, work=None):
    """The finished script's words of one of OUR films, from where it is kept: tab Specials' script, a script.json, or the film's paper. [] = none kept. Never logged."""
    st = st or store(); fid = str(fid or "")
    if not fid:
        return []
    for r in st.rows("Specials"):
        if str(r.get("id") or "") == fid and str(r.get("script") or "").strip():
            got = lines_from_text(r["script"])
            if got:
                return got
    roots = [x for x in (work, os.path.join(WORK, fid), os.path.join(WORK, "comic", fid)) if x]
    for root in roots:
        p = os.path.join(root, fid, "script.json") if root == work else os.path.join(root, "script.json")
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as h:
                    got = _from_json(json.load(h))
                if got:
                    return got
            except Exception:
                pass
    try:
        from whatifs import comicfilm as CF
        paper = CF.paper_of(fid)
        if paper:
            got = _from_json(paper)
            if got:
                return got
    except Exception:
        pass
    return []


def _staying(st, ep, now):
    """Our long public films at least AGE_DAYS old, best stayed share first: the kept share is tab Analytics' avg_view_pct, the public list is shown's and the Episodes rows' own."""
    pub = {}
    try:
        from whatifs import shown as SHOWN
        for r, t in SHOWN.long_films(now):
            if r.get("format") in ("joined", "alone", "hour"): continue      # a joined film has no telling of its own to measure by
            pub[str(r.get("id"))] = (str(r.get("yt_id") or ""), t)
    except Exception:
        pass
    for e in st.rows("Episodes"):
        fid, yt = str(e.get("episode_id") or ""), str(e.get("yt_id") or "").strip()
        if fid and yt and str(e.get("status") or "").upper() in ("LIVE", "LIVE1"):
            t = parse_iso(e.get("public_at")) or parse_iso(e.get("slot_et"))
            if t:
                pub.setdefault(fid, (yt, t))
    ana, views = {}, {}
    for a in st.rows("Analytics"):
        v = _num(a.get("avg_view_pct"))
        if v is not None:
            ana[str(a.get("episode_id") or "")] = v; ana[str(a.get("yt_id") or "")] = v
            views[str(a.get("episode_id") or "")] = _num(a.get("views")) or 0.0
    out = []
    for fid, (yt, t) in pub.items():
        if fid == str(ep) or now - t < dt.timedelta(days=AGE_DAYS):
            continue
        v = ana.get(fid, ana.get(yt))
        if v is not None and v > 0:
            out.append((v, views.get(fid, 0.0), t, fid))
    return [fid for _v, _w, _t, fid in sorted(out, reverse=True)]


def _desk(st, ep):
    """The newest films the desk's paper made (tab Stories, kind comicfilm, a desk paper), newest first."""
    out = []
    for r in st.rows("Stories"):
        if str(r.get("kind") or "") != "comicfilm":
            continue
        try:
            d = json.loads(r.get("json") or "{}")
        except (TypeError, ValueError):
            continue
        fid = str(d.get("id") or r.get("id") or "")
        if fid and fid != str(ep) and d.get("desk"):
            out.append((str(r.get("ts") or ""), fid))
    return [fid for _t, fid in sorted(out, reverse=True)]


def measure_id(ep, st=None, now=None):
    """The measure film's id: the cell's film, else the best-stayed long public film, else the desk's newest; the first of those whose finished script is kept. "" = none."""
    st = st or store(); now = now or now_utc()
    cell = str(S("YARDSTICK_FILM") or "").strip()
    cands = ([cell] if cell and cell != str(ep) else []) + _staying(st, ep, now) + _desk(st, ep)
    seen = set()
    for fid in cands:
        if fid and fid not in seen and fid != str(ep):
            seen.add(fid)
            if words_of(fid, st=st):
                return fid
    return ""


def _end(lines):
    from whatifs import comicwrite as CW
    return CW.times(CW.estimate(lines))[1] if lines else 0.0


def equal_cut(new, old):
    """Both scripts cut to the shorter one's length in seconds (whole lines only)."""
    if not new or not old:
        return [], []
    from whatifs import comicwrite as CW
    limit = min(_end(new), _end(old))
    def cut(ls):
        T, _e = CW.times(CW.estimate(ls))
        out = [l for l, (_t0, t1) in zip(ls, T) if t1 <= limit + 1e-9]
        return out or ls[:1]
    return cut(list(new)), cut(list(old))


def _who(l):
    w = str((l or {}).get("who") or "").strip().lower()
    return "HERO" if w == "hero" else "NARRATOR" if w in ("", "narrator") else "OTHER"


def _shown(lines):
    return "\n".join(f"{i}. {_who(l)}: {l['say']}" for i, l in enumerate(lines, 1))


def read_reading(d):
    """One reader's answers as code holds them: finish A or B, his thumbs, his powers and nexts clamped to 0-10, lacks at most 20 words."""
    if not isinstance(d, dict):
        raise ValueError("the yardstick reading is not an object")
    finish = str(d.get("finish") or "").strip().upper()[-1:]
    if finish not in ("A", "B"):
        raise ValueError("the yardstick reading names no finish")
    def nums(k):
        v = d.get(k)
        out = []
        for x in v if isinstance(v, list) else []:
            f = _num(x)
            if f is not None:
                out.append(f)
        return out
    def score(k):
        f = _num(d.get(k))
        return int(round(min(10.0, max(0.0, f)))) if f is not None else 0
    return {"finish": finish, "thumb_a": nums("thumb_a"), "thumb_b": nums("thumb_b"),
            "power_a": score("power_a"), "power_b": score("power_b"), "next_a": score("next_a"), "next_b": score("next_b"),
            "lacks": " ".join(str(d.get("lacks") or "").split()[:20])}


def _mapped(rd, new_is_a):
    """A reading by A/B as (the new side, the old side), each {"finish", "power", "next", "thumb"}."""
    a, b = ("new", "old") if new_is_a else ("old", "new")
    side = {a: {"power": rd["power_a"], "next": rd["next_a"], "thumb": rd["thumb_a"]},
            b: {"power": rd["power_b"], "next": rd["next_b"], "thumb": rd["thumb_b"]}}
    fin = "new" if (rd["finish"] == "A") == new_is_a else "old"
    return fin, side["new"], side["old"]


def _score(fin_side, side):
    return (1 if fin_side else 0, side["power"] + side["next"])


def _reading_call(purse, ask, book, key, new_lines, old_lines, first_new):
    from whatifs import comicwrite as CW
    a_lines, b_lines = (new_lines, old_lines) if first_new else (old_lines, new_lines)
    prompt = CW._prompt(f"FILM A\n{_shown(a_lines)}", f"FILM B\n{_shown(b_lines)}")
    return book.get(key, purse, lambda: CW.ask_read(purse, ask, "readers", VIEWER + "\n" + ASK, prompt, read_reading, role=CW.ROLE["readers"][1]))


def _named(lines, thumbs):
    """The new script's line numbers the reader named (line numbers, or seconds past the last line number)."""
    from whatifs import comicwrite as CW
    T, _e = CW.times(CW.estimate(lines)); out = []
    for v in thumbs or []:
        if len(lines) >= int(v) >= 1 and float(v) == int(v):
            i = int(v) - 1
        elif v >= 0:
            i = next((k for k, (t0, t1) in enumerate(T) if t1 > v), len(T) - 1)
        else:
            continue
        if 0 <= i < len(lines) and i not in out:
            out.append(i)
    return out


def book_lines(st=None, n=2):
    """The last n yardstick lines of the lesson book (tab Lessons), oldest first."""
    st = st or store()
    got = [str(r.get("lesson") or "") for r in st.rows("Lessons") if str(r.get("lesson") or "").startswith(BOOK_PREFIX)]
    return got[-max(0, n):] if n else []


def _book(result, st, now):
    line = (f"{BOOK_PREFIX} the new script was {'finished' if result['finish'] == 'new' else 'not finished'} "
            f"(beside it: power {result['power_new']}/{result['power_old']}, next {result['next_new']}/{result['next_old']}"
            f"{', mended once' if result.get('mended') else ''}); lacks: {result['lacks'] or 'nothing named'}")
    try:
        st.append("Lessons", [{"ts": iso(now), "lesson": line, "evidence": f"yardstick:{result['film']}", "applies_to": "writer"}])
    except Exception as e:
        log(f"yardstick: the lesson-book line was not written ({scrub(e)[:100]})", "WARN")
    return line


def run(lines, ep, purse, ask, book, st=None, now=None, work=None):
    """The yardstick for one new script: (the lines to go on with, its result or None). Never a hold: no measure, no money, or no reading leaves the lines as they were, said in one log line."""
    from whatifs import comicwrite as CW
    if not on():
        return lines, None
    st = st or store(); now = now or now_utc()
    try:
        mid = measure_id(ep, st=st, now=now)
        old = words_of(mid, st=st, work=work) if mid else []
    except Exception as e:
        log(f"yardstick: the measure film could not be read ({scrub(e)[:100]}): skipped", "WARN", ep); return lines, None
    if not mid or not old or mid == str(ep):
        log("yardstick: no measure film of ours with its script kept: skipped", "INFO", ep); return lines, None
    try:
        new_cut, old_cut = equal_cut(lines, old)
        if not new_cut or not old_cut:
            raise ValueError("a script is empty")
        first_new = new_first(ep)
        rd = _reading_call(purse, ask, book, "yardstick", new_cut, old_cut, first_new)
        fin, me, them = _mapped(rd, first_new)
        result = {"film": mid, "finish": fin, "power_new": me["power"], "power_old": them["power"],
                  "next_new": me["next"], "next_old": them["next"], "lacks": rd["lacks"], "mended": False, "kept": "original", "second": None}
        if fin == "new" or abs((me["power"] + me["next"]) - (them["power"] + them["next"])) <= 1:
            _book(result, st, now)
            log(f"yardstick: the new script stood beside film {mid}", "INFO", ep)
            return lines, result
        named = _named(lines, me["thumb"])
        if not named:
            _book(result, st, now)
            log(f"yardstick: the old film was finished beside film {mid}, but no line was named: no mend", "INFO", ep)
            return lines, result
        notes = [f"line {i}: the reader would move on here" for i in named]
        if rd["lacks"]:
            notes.append("what the weaker one lacks: " + rd["lacks"])
        mend_prompt = CW._prompt("THE LINES\n" + json.dumps([dict(l, i=i) for i, l in enumerate(lines)]),
                                 "WHAT THE READER NAMED\n" + "\n".join(notes))
        got = book.get("yardstick_mend", purse, lambda: CW.ask_read(purse, ask, "mend", CW._system(MEND_ASK + "\n" + CW.LINE_FORM), mend_prompt, CW.read_mends(len(lines))))
        mended = list(lines)
        for i in named:
            to = got.get(str(i)) or []
            if len(to) == 1 and str(to[0].get("say") or "").strip():
                mended[i] = to[0]
        if mended == list(lines):
            _book(result, st, now)
            log(f"yardstick: the one mend beside film {mid} changed no line: the script as it was goes on", "INFO", ep)
            return lines, result
        result["mended"] = True
        m_cut, o_cut = equal_cut(mended, old)
        rd2 = _reading_call(purse, ask, book, "yardstick2", m_cut, o_cut, first_new)      # the same order as the first: which film stands first moves the points, so only then do the two readings compare
        fin2, me2, them2 = _mapped(rd2, first_new)
        result["second"] = {"finish": fin2, "power_new": me2["power"], "power_old": them2["power"], "next_new": me2["next"], "next_old": them2["next"], "lacks": rd2["lacks"]}
        if _score(fin2 == "new", me2) >= _score(fin == "new", me):
            result["kept"] = "mended"; out = mended
        else:
            out = lines
        _book(result, st, now)
        log(f"yardstick: beside film {mid} the {'mended' if out is mended else 'first'} version goes on", "INFO", ep)
        return out, result
    except (CW.Held, CW.Away) as e:
        log(f"yardstick: skipped beside the measure film ({scrub(e)[:120]}): the script goes on as it was", "WARN", ep); return lines, None
    except Exception as e:
        log(f"yardstick: skipped beside the measure film ({scrub(e)[:120]}): the script goes on as it was", "WARN", ep); return lines, None


def prices():
    """The yardstick calls' usual and most rupees at today's prices, on the steps they are paid through: [(what, usual, most)] - the reading on the readers' step (one of its two calls' share, its small model), the mend on the mend step."""
    from whatifs import comicwrite as CW
    out = []
    for what, step, role in (("the blind reading", "readers", CW.ROLE["readers"][1]), ("the one mend", "mend", CW.ROLE["mend"][0])):
        rs = CW.inr(CW.usual(step)) / CW.CALLS.get(step, 1)
        out.append((what, round(rs, 2), round(CW.most(role, VIEWER, "", CW.sized(role, rs, VIEWER, "")), 2)))
    return out
