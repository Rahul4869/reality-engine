"""The listener's proof: does the real model name what was planted in a told story, and leave the story as it is when nothing was? Without --go it asks nobody and only names its price. See docs/CURRENT/SYSTEM.md."""
# python -m tools.listener_proof IDEA_ID OTHER_ID [--go]
# IDEA_ID: an idea of the Sheet that holds a finished telling; OTHER_ID: another one, whose first passage is the opening that does not fit. A third one of ours is the measure, chosen as for a film.
# Six asks: the story untouched three times, once with a dull minute, once with its end told early, once with the strange opening. THE RULE, settled before any run: it holds when at least 2 of the 3 untouched readings send nothing back AND all 3 planted faults are named at their place; a reading without an answer = no verdict. No reading is asked again.
# Printed are only the numbers of the stretches and yes or no: the log is public and the story is not out.
import sys

DULL = ("You walk down the street for a while. The street is long and the houses on it are the same as the houses on the next one. You look at some of the windows. There are curtains in most of them. You think about what you had for lunch, and then you think about the weather, which is neither good nor bad. "
        "You turn left, and then you turn right, because that is the way one goes. Somebody says good evening, and you say good evening too. There is a bench, and you sit down on it for some minutes, and then you get up again. You look at your shoes. They are the shoes you always wear. "
        "After that you walk on, and the street goes on as well, and nothing much is said, and nothing much is done, and after some time you have come to where you were going anyway.")
EARLY = "And I can tell you now already how it ends, so that you need not wonder."
STOP_INR = 60.0      # of the whole proof, its own stop: no cell, no film's money


def variants(text, other):
    """[(name, the story, {the stretches one of which he has to name})]; nothing planted = an empty set."""
    from whatifs import telling as TL
    parts = TL._stretches(text); n = len(parts); at, k = n * 6 // 10, n // 4; end = " ".join(TL._sentences(text)[-4:])
    def planted(story, piece):      # the stretches the planted words lie in
        i = story.index(piece); new, pos, out = TL._stretches(story), 0, set()
        for m, p in enumerate(new, 1):
            if pos < i + len(piece) and pos + len(p) > i: out.add(m)
            pos += len(p) + 1
        return out
    dull = " ".join(parts[:at] + [DULL] + parts[at:]); tell = f"{EARLY} {end}"; early = " ".join(parts[:k] + [tell] + parts[k:]); first = TL._cut_passage(other)[0]; strange = f"{first} {TL._cut_passage(text)[1]}"
    return [("untouched", text, set())] * 3 + [("dull minute", dull, planted(dull, DULL)), ("end told early", early, planted(early, tell)), ("strange opening", strange, {1})]


def judge(read, text, planted):
    """(passed, the numbers of the stretches the code would have told anew): named by number or by a copied place."""
    from whatifs import telling as TL
    lines, named, _free = TL._named(read, text); of = TL._backed(read, TL._stretches(text)); parts = TL._stretches(text)
    at = {int(k) for k in of.get("stretches") or {}} | {k for p in (of.get("stop"), of.get("me"), of.get("opens"), of.get("told_early"), (of.get("weak") or {}).get("place") if (of.get("weak") or {}).get("felt") else "") if p and (k := TL._at(p, parts))}
    return (bool(at & planted) if planted else not lines), sorted(at | {int(k) for k in named})      # a title that comes true late also tells stretch 1 anew, but names no planted fault


def run(idea_id, other_id, go=False, ask=None, spent=None, work=None):
    import tempfile
    from whatifs import comicwrite as CW, telling as TL, tellexample as EX, tellkind as TK
    rows = EX._told_rows(); kind, title, d, text = rows[idea_id]; other = rows[other_id][3]; idea = dict(d, title=title, tell_kind=kind or TK.of(d))
    if not go: print(f"six asks of the listener, about Rs {6 * CW.inr(CW.MORE_INR['telling_reader']):.0f}, never over Rs {STOP_INR:.0f}; --go asks them"); return None
    ep = "LISTENER-PROOF"; purse = CW.Purse(ep, spent, 0, STOP_INR); mid = EX.pick(dict(idea, told=text), {}, ep); mid = next((i for i in rows if i not in (idea_id, other_id)), "") if mid not in rows or mid in (idea_id, other_id) else mid; door = ask or CW._door; CW._quiet(text); CW._quiet(other); good = bad = mute = clean = found = 0
    if not (TK.one(idea, be=True) and EX.measure(mid) and TL.ready(dict(idea, told=text)) and CW.painted_told()): print("nobody is asked: the cells of the told road are off, or there is no measure or no finished telling"); return None

    class Heard(Exception): pass
    for no, (name, story, planted) in enumerate(variants(text, other), 1):
        box = []
        def once(role, prompt, system="", step="", **k):      # only the first listener is asked: what he says is the proof, nobody writes anything
            if box: raise Heard
            box.append(door(role, prompt, system=system, step=step, **k)); return box[0]
        book = CW.Book(f"{ep}-{no}", work or tempfile.mkdtemp())
        try: TL.listen(idea, {}, story, purse, once, book, mid, given=True)
        except Heard: pass
        read = book.get("telling_read", purse, None) if book.has("telling_read") else None
        if not read: print(f"{no}. {name}: NO ANSWER"); bad += 1; mute += 1; continue
        ok, at = judge(read, story, planted); good += ok; bad += not ok; clean += ok and not planted; found += ok and bool(planted); print(f"{no}. {name}: {'yes' if ok else 'NO'}; told anew would be {at or 'nothing'}" + (f", planted in {sorted(planted)}" if planted else ""))
    print(f"untouched {clean} of 3, planted {found} of 3: " + ("NO VERDICT" if mute else "HOLDS" if clean >= 2 and found == 3 else "DOES NOT HOLD")); return good, bad


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 2: sys.exit(__doc__)
    run(a[0], a[1], "--go" in sys.argv)
