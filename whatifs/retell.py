"""The stranger's retelling of the opening, before a voice or a picture is bought. See docs/CURRENT/SYSTEM.md."""
import json, os

FIELDS = ("who", "can", "rule", "how", "foe", "loss", "wait")      # the seven fields a stranger tells back
MEANINGS = {"who": "who acts and why", "can": "what he can do", "rule": "its rule in one sentence",
            "how": "what was SEEN to do it", "foe": "who is against him and what he wants",
            "loss": "what the hero stands to lose", "wait": "what must happen next"}
GUESS = "GUESS"      # what a stranger writes where he would have to guess
FIRST60_S = 60       # the opening the strangers read: the lines of the first 60 seconds
MAX_CHANGED_LINES = 8       # the one mend may change at most this many lines of the first 60 seconds
LENGTH_TOL = 0.15    # a changed line's words and seen together stay within this share of its length
SECOND_MEND_ORDER = "The second mend order: say it outright in one plain sentence, in the first 45 seconds."
PERSONAS = ("You are an adult who clicked the film because of its title. You know nothing of this story but what the lines show.",
            "You are a person whose second language this is. You work every word out.")
PLAIN_LAW = ("PLAIN: while the first deed happens, one plain line says who is in danger and what he is to the hero; "
              "this is no explanation. By second 15 one sentence a ten year old can repeat says the RULE. "
              "By second 45 one sentence says what is coming and why the power may not be enough. "
              "A line says one plain thing; no 'it', 'that', 'there' whose meaning stands in another line; "
              "no riddle where a fact is needed.")
MEND_ORDER = ("STEP: THE RETELL MEND. A stranger did not understand some of the opening. Mend ONLY the lines named; "
              "change nothing else, keep every plant, pay and mark, and keep every count of the law. Only the fields say and seen of a line may change. "
              f"Change at most {MAX_CHANGED_LINES} lines of the first 60 seconds; a changed line's say and seen together stay within "
              f"{LENGTH_TOL * 100:g}% of the original. Answer ONLY with this JSON: "
              '{"lines": [{"i": line number, "to": [the ONE line that stands there now]}]}')


def _order(fields=FIELDS):
    schema = "{" + ", ".join(f'"{k}": {MEANINGS[k]}' for k in fields) + ', "unclear": [line numbers from 0]}'
    return ("Answer ONLY with this JSON: " + schema + ". "
            "Only what the film made clear; where you would have to guess, write GUESS.")


RETELL_ORDER = _order(FIELDS)


ROOM = None      # set by the film's writing (comicfilm.retell_room): do so many rupees more still leave the rest of the film its room? None = no film's money to hold


def _paid(book, step):
    """Is this step's money gone already: its result kept, or its order out?"""
    import glob
    return book.has(step) or bool(glob.glob(glob.escape(book.file(step, ".")) + "*.order.json"))


def _room(book, steps):
    """May these steps be asked? Only what is not paid yet is weighed: a kept result, or an order that is out, is always read."""
    from whatifs import comicwrite as CW
    due = [s for s in steps if not _paid(book, s)]
    return not due or ROOM is None or ROOM(sum(CW.inr(CW.usual(s)) for s in due))


def on():
    """Is the retell step on (the cell RETELL_ON)?"""
    from whatifs.core import S
    return S("RETELL_ON", bool)

def save_result(book, record):
    """Keep the retell record with the film's work so a later visit still has spine['retell'] even after the shots are planned."""
    p = book.file("retell_result", ".json")
    with open(p + ".part", "w", encoding="utf-8") as f: json.dump(record, f)
    os.replace(p + ".part", p)


def saved_result(book):
    """The kept retell record, else None."""
    p = book.file("retell_result", ".json")
    if not os.path.exists(p): return None
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception:
        return None


def _say(l):
    return " ".join(str((l or {}).get("say") or "").split())


def _seconds(lines):
    from whatifs import comicwrite as CW
    T, end = CW.times(CW.estimate(lines))
    return [T[i][0] if 0 <= i < len(T) else end for i in range(len(lines))]


def _opening(lines):
    sec = _seconds(lines)
    return [i for i in range(len(lines)) if (sec[i] if i < len(sec) else FIRST60_S) < FIRST60_S]


def numbered(lines):
    """The lines of the first 60 seconds, each with its second, who speaks, seen and say, numbered from 0."""
    out = []
    sec = _seconds(lines)
    for i, l in enumerate(lines):
        s = sec[i] if i < len(sec) else FIRST60_S
        if s < FIRST60_S:
            say = _say(l)
            seen = str(l.get("seen") or "").strip()
            who = str(l.get("who") or "").strip() or "narrator"
            out.append(f"{i}. second {s:g} s, {who}: {say}" + (f" [seen: {seen}]" if seen else ""))
    return out


def lines_text(lines):
    return "THE LINES OF THE FIRST 60 SECONDS (each with its second, its who, its seen and its say, numbered from 0):\n" + "\n".join(numbered(lines))


def _foe(spine):
    f = (spine or {}).get("foe")
    if isinstance(f, dict):
        name = str(f.get("name") or f.get("who") or "").strip()
        want = str(f.get("want") or "").strip()
        return " ".join(x for x in (name, want) if x)
    return str(f or "").strip()


def truth_of(spine, title=""):
    """The paper's own truth: hero, wish or rule, foe from the spine's own field, ways out, the loss, how, what next and the promise of the title."""
    spine = spine or {}
    people = spine.get("people") or []
    hero = str((people[0] or {}).get("name") or "hero").strip()
    ways = [str(w.get("way") or "").strip() for w in (spine.get("ways_out") or []) if isinstance(w, dict) and str(w.get("way") or "").strip()]
    rule = str(spine.get("rule") or spine.get("want") or "").strip()
    loss = str(((spine.get("gives_up") or {}).get("what")) or "").strip()
    uses = [u for u in (spine.get("uses") or []) if isinstance(u, dict)]
    how = str(uses[0].get("result") or "").strip() if uses else ""
    scenes = [s for s in (spine.get("scenes") or []) if isinstance(s, dict)]
    wait = str(scenes[1].get("what") or "").strip() if len(scenes) > 1 else ""
    return {"hero": hero, "wish": str(spine.get("want") or "").strip(), "can": str(spine.get("can") or rule).strip(),
            "rule": rule, "foe": _foe(spine), "ways_out": ways, "loss": loss, "how": how, "wait": wait,
            "promise": str(title or "").strip()}


def asked_of(truth):
    """The fields the spine's truth can answer: a field without truth is not asked of the strangers."""
    truth = truth or {}
    pairs = (("who", "hero"), ("can", "can"), ("rule", "rule"), ("how", "how"), ("foe", "foe"), ("loss", "loss"), ("wait", "wait"))
    return [f for f, k in pairs if str(truth.get(k) or "").strip()]


def read_stranger(d, fields=FIELDS):
    """A stranger's answer: the asked fields and the line numbers he named unclear."""
    if not isinstance(d, dict): raise ValueError("a stranger's answer is not an object")
    out = {}
    for k in fields:
        v = d.get(k)
        if not isinstance(v, str) or not v.strip(): raise ValueError(f"a stranger's {k} is not text")
        out[k] = " ".join(v.split())
    if "unclear" not in d: raise ValueError("a stranger's answer has no unclear")
    u = d["unclear"]
    if not isinstance(u, list): raise ValueError("unclear is not a list")
    for x in u:
        if isinstance(x, bool) or not isinstance(x, int): raise ValueError("unclear is not a list of line numbers")
    out["unclear"] = sorted(set(x for x in u if x >= 0))
    return out


def read_marks(d, n=2, fields=FIELDS):
    """The judge's marks: per stranger, per field, right, wrong or guess."""
    if not isinstance(d, dict) or not isinstance(d.get("marks"), list): raise ValueError("the judge's answer has no marks")
    marks = [dict() for _ in range(n)]
    for x in d["marks"]:
        if not isinstance(x, dict): raise ValueError("a mark is not an object")
        s, f, v = x.get("s"), x.get("f"), x.get("v")
        if isinstance(s, bool) or s not in range(n) or f not in fields or v not in ("right", "wrong", "guess"):
            raise ValueError(f"a mark is not {s} {f} {v}")
        marks[s][f] = v
    return {"marks": {s: marks[s] for s in range(n)}}


def _judge_system(n, asked):
    return ("You are the judge of a film's retelling. You compare each stranger's retelling of the first 60 seconds with the film's own truth. "
            "You mark only what the truth says: right when the answer says what the truth says, wrong when it says something else, "
            "guess when it writes GUESS or names a line unclear. You never ask for what the first 60 seconds cannot tell. "
            f"There are {n} stranger answer(s). Answer ONLY with this JSON: "
            '{"marks": [{"s": ' + " or ".join(str(i) for i in range(max(1, n))) + ', "f": one of ' + ", ".join(asked) + ', "v": "right" or "wrong" or "guess"}]}')


def _judge_prompt(answers, truth, asked, title=""):
    n = len(answers)
    parts = [f"THE {'TWO' if n == 2 else 'ONE'} ANSWERS (the strangers read only the lines of the first 60 seconds)"]
    parts += [json.dumps(a) for a in answers]
    parts.append("THE TRUTH (the paper's own: hero, wish or rule, foe, ways out, the loss, what was SEEN, what must happen next, the promise of the title)")
    parts.append(json.dumps(truth))
    if title:
        parts.append("THE PROMISE OF THE TITLE: " + str(title))
    parts.append(f"Mark each of the {len(asked)} asked fields ({', '.join(asked)}) of each stranger: right when it is what the truth says, wrong when it is not, guess when it says GUESS or names a line unclear.")
    parts.append('Answer ONLY with this JSON: {"marks": [{"s": 0 to ' + str(max(0, n - 1)) + ', "f": one of ' + ", ".join(asked) + ', "v": right, wrong or guess}]}')
    return "\n\n".join(parts)


def _line_len(l):
    return len((_say(l).split() + str((l or {}).get("seen") or "").split()))


def _mend_prompt(lines, lost, answers, truth, opening=None):
    opening = _opening(lines) if opening is None else opening
    shown = "THE LINES OF THE FIRST 60 SECONDS\n" + json.dumps([dict(lines[i], i=i) for i in opening])
    named = "WHAT THE STRANGERS NAMED\n" + "\n\n".join(json.dumps(a) for a in answers)
    truths = "THE TRUTH\n" + json.dumps(truth)
    lost_s = "THE LOST FIELDS\n" + (", ".join(f"{f} ({MEANINGS[f]})" for f in lost) if lost else "none")
    cons = ("CHANGE AT MOST " + str(MAX_CHANGED_LINES) + " LINES OF THE FIRST 60 SECONDS; "
            "ONLY say AND seen OF A CHANGED LINE MAY CHANGE; ITS TOTAL WORDS OF say AND seen TOGETHER STAY WITHIN "
            + str(LENGTH_TOL * 100).rstrip("0").rstrip(".") + "% OF THE ORIGINAL; CHANGE NOTHING ELSE. "
            'Answer ONLY with this JSON: {"lines": [{"i": line number, "to": [the ONE line that stands there now]}]}')
    return "\n\n".join([shown, named, truths, lost_s, "THE LAW OF THE LINES\n" + PLAIN_LAW, cons])


def _paper_faults(lines, spine, title="", chapters=None):
    from whatifs import comicwrite as CW, filmlaws as FL
    p = FL.named(lines)
    if (spine or {}).get("people"): p["people"] = spine.get("people")
    if "dare" in (spine or {}): p["dare"] = spine.get("dare")
    if (spine or {}).get("one_place"): p["one_place"] = True
    return CW.ends(lines, chapters or [], title or "") + CW.counts(lines, CW.estimate(lines), spine=spine) + FL.faults(p, "long")


def _mend_try(lines, got, spine=None, title="", chapters=None):
    opening = set(_opening(lines))
    out = list(lines); changed = []; dropped = []
    for k, to in (got or {}).items():
        if not isinstance(k, str) or not k.isdigit() or not 0 <= int(k) < len(lines):
            dropped.append(f"line {k}: not a line of the first 60 seconds"); continue
        i = int(k)
        if i not in opening:
            dropped.append(f"line {i}: outside the first 60 seconds"); continue
        if not isinstance(to, list) or len(to) != 1:
            dropped.append(f"line {i}: it did not give one line"); continue
        cand = to[0]
        if not isinstance(cand, dict):
            dropped.append(f"line {i}: the changed line is not an object"); continue
        old = lines[i]
        say = " ".join(str(cand.get("say") or "").split())
        if not say:
            dropped.append(f"line {i}: the changed line has no say"); continue
        seen = " ".join(str(cand.get("seen") or "").split())
        if say == _say(old) and seen == " ".join(str(old.get("seen") or "").split()): continue
        old_len, new_len = _line_len(old), len(say.split()) + len(seen.split())
        if old_len and abs(new_len - old_len) > LENGTH_TOL * old_len:
            dropped.append(f"line {i}: words and seen changed from {old_len} to {new_len}, over 15%"); continue
        new = dict(old, say=say)
        if seen or "seen" in old: new["seen"] = seen
        if new == old: continue
        out[i] = new; changed.append(i)
    if len(changed) > MAX_CHANGED_LINES:
        dropped.append(f"{len(changed)} lines changed, over {MAX_CHANGED_LINES}")
        return list(lines), [], dropped
    if spine is not None and changed:
        before = _paper_faults(lines, spine, title, chapters)
        after = _paper_faults(out, spine, title, chapters)
        if len(after) > len(before):
            dropped.append("the mend added law faults")
            return list(lines), [], dropped
    return out, changed, dropped


def _lost_of(asked, marks):
    return [f for f in asked if not any(marks.get(s, {}).get(f) == "right" for s in marks)]


def _judge(answers, truth, asked, title, purse, ask, book, key, n):
    from whatifs import comicwrite as CW
    system = _judge_system(n, asked)
    prompt = _judge_prompt(answers, truth, asked, title)
    rd = lambda d: read_marks(d, n, asked)
    got = book.get(key, purse, lambda: CW.ask_read(purse, ask, key, system, prompt, rd, role="story_reader"))
    return got.get("marks") if isinstance(got, dict) else {}


def _log_dropped(dropped, ep):
    if not dropped: return
    from whatifs.core import log
    log("retell mend left lines out: " + "; ".join(dropped), "WARN", ep)


def keep_lesson(record, ep):
    """Write the retell lesson into the store's Lessons row so the next process reads it."""
    line = lesson_line(record)
    if not line: return ""
    from whatifs.core import store, log, scrub, iso, now_utc
    ev = f"retell:{ep}"
    try:
        st = store()
        if any(str(r.get("evidence") or "") == ev and str(r.get("lesson") or "") == line for r in st.rows("Lessons")): return line
        st.append("Lessons", [{"ts": iso(now_utc()), "lesson": line, "evidence": ev, "applies_to": "writer"}])
    except Exception as e:
        log(f"retell lesson was not saved ({scrub(e)[:100]})", "WARN", ep)
    return line


def make(lines, spine, purse, ask, book, title="", chapters=None):
    """The retell step: two strangers, one judge, one mend, one more stranger and a judge, a second mend when a field is still lost."""
    from whatifs import comicwrite as CW
    ep = getattr(purse, "ep", "")
    title = str(title or (spine or {}).get("promise") or (spine or {}).get("title") or "").strip()
    truth = truth_of(spine, title)
    asked = asked_of(truth)
    order = _order(asked)
    if not _room(book, ("retell_a", "retell_b", "retell_judge")):
        return {"lines": lines, "retell": {"note": "the opening was not retold: the rest of the film has no room for it"}}
    two = []
    for k, (role, step) in enumerate((("story_retell", "retell_a"), ("story_retell", "retell_b"))):
        system = PERSONAS[k] + "\n" + order
        prompt = lines_text(lines) + "\n" + order
        rd = lambda d, f=tuple(asked): read_stranger(d, f)
        two.append(book.get(step, purse, lambda r=role, s=step, sy=system, p=prompt, rdf=rd: CW.ask_read(purse, ask, s, sy, p, rdf, role=r)))
    marks = _judge(two, truth, asked, title, purse, ask, book, "retell_judge", 2)
    lost = _lost_of(asked, marks)
    unclear = sorted(set(two[0].get("unclear") or []) & set(two[1].get("unclear") or []))
    if not lost and not unclear:
        return {"lines": lines, "retell": {}}
    if not _paid(book, "retell_mend") and not _room(book, ("retell_mend", "retell_c", "retell_judge2", "retell_mend2")):      # a tight film: a note, not a second ask
        return {"lines": lines, "retell": _noted({"lost": lost, "unclear": unclear}, ep, "the rest of the film has no room for a mend")}
    system_m = MEND_ORDER + "\n\n" + CW.LINE_FORM
    prompt_m = _mend_prompt(lines, lost, two, truth)
    got_m = book.get("retell_mend", purse, lambda: CW.ask_read(purse, ask, "retell_mend", system_m, prompt_m, CW.read_mends(len(lines)), role="story_writer"))
    lines2, _changed, dropped1 = _mend_try(lines, got_m, spine, title, chapters)
    _log_dropped(dropped1, ep)
    system_c = PERSONAS[0] + "\n" + order
    prompt_c = lines_text(lines2) + "\n" + order
    rd_c = lambda d: read_stranger(d, asked)
    again = book.get("retell_c", purse, lambda: CW.ask_read(purse, ask, "retell_c", system_c, prompt_c, rd_c, role="story_retell"))
    marks2 = _judge([again], truth, asked, title, purse, ask, book, "retell_judge2", 1)
    still = [f for f in asked if (marks2.get(0) or marks2.get("0") or {}).get(f) != "right"]      # "0": the kept verdict read back after a restart
    unclear = sorted(set(unclear) & set(again.get("unclear") or []))
    lines3 = lines2
    dropped2 = []
    if still and _room(book, ("retell_mend2",)):
        prompt2 = _mend_prompt(lines2, still, [again], truth) + "\n" + SECOND_MEND_ORDER
        try:
            got2 = book.get("retell_mend2", purse, lambda: CW.ask_read(purse, ask, "retell_mend2", system_m, prompt2, CW.read_mends(len(lines2)), role="story_writer"))
        except (CW.Held, CW.Away) as e:
            from whatifs.core import log, scrub
            reason = scrub(e)[:160]
            log(f"retell second mend swallowed: {reason}", "WARN", ep)
            dropped2.append(f"second mend not read: {reason}")
            got2 = None
        if got2 is not None:
            lines3, _changed2, dropped2 = _mend_try(lines2, got2, spine, title, chapters)
            _log_dropped(dropped2, ep)
    record = {"lost": still, "unclear": unclear}
    dropped = dropped1 + dropped2
    if dropped: record["dropped"] = dropped
    return {"lines": lines3, "retell": _noted(record, ep)}


def _noted(record, ep, why=""):
    """What stayed lost or unclear, in words on the record; a lost field also as the lesson."""
    still, unclear, notes = record["lost"], record["unclear"], []
    if still: notes.append("the retelling of the opening stayed lost on: " + ", ".join(still))
    if unclear: notes.append("the retelling of the opening stayed unclear at line(s): " + ", ".join(str(i) for i in unclear))
    if why: notes.append(why)
    if notes: record["note"] = "; ".join(notes)
    if still:
        record["lesson"] = lesson_line(record)
        keep_lesson(record, ep)
    return record


def lesson_line(record):
    """The one line the lesson road gets for what stayed lost."""
    lost = (record or {}).get("lost") or []
    if not lost: return ""
    return "the retell of the opening: " + ", ".join(lost) + " stayed lost, said in one plain sentence in the first 45 seconds"
