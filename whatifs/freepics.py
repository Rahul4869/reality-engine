"""The door for pictures drawn free outside the pipeline: one empty archive placed in Drive, his new version of it taken as pictures made ahead. See docs/CURRENT/SYSTEM.md."""
# JOB 77 part 1 (board row L58). The pipeline's Drive key sees only the files the pipeline itself made: so `place` makes one empty archive free_<story>.zip, a person uploads the pictures
# as a NEW VERSION of that same file (paid_<shot>.png, 9:16; sheet_<ID>.png for a person; picture 1 also as first.png), and `take` brings them home exactly as storypics.ahead keeps what it
# made (back first, then _note_paid and save): the film that comes later pays for its clips and voices only. Each picture is looked at by the film's OWN look (storypics._eyed); only the looks
# are paid, at most FREE_LOOKS_INR a story, asked before each look. Nothing here ever orders a picture.
from __future__ import annotations
import json, os, re, shutil, sys, zipfile
from whatifs import core
from whatifs.core import flush_costs, log, safe_rows, scrub

MOST_INR = 60.0                 # the looks of one story's free pictures cost at most so much, over all its takes
RATIO, ROOM = 9 / 16, 0.02      # an upright picture: its width over its height, and how far from it a hand-drawn one may be
NAMES = re.compile(r"(?:paid_(\d{1,2})|sheet_([A-Z0-9_]{1,40})|(first))\.png")      # the only files taken out of the archive; any other name is foreign and left in it


def name(story): return f"free_{re.sub(r'[^A-Za-z0-9_-]', '-', str(story))}.zip"
def episode(story): return "FREE" + re.sub(r"[^A-Za-z0-9]", "", str(story))[:30]


def _story(story):
    """The story that waits by this id (the first list, then the shelf), or None."""
    from whatifs import storyshort as ST
    try: return next((st for st, _had in ST._films() if st.get("id") == story), None) or next((st for st in ST.first_list() if st.get("id") == story), None)
    except Exception as e: log(f"the stories that wait were not read ({scrub(e)[:120]})", "WARN"); return None


def _found(story):
    from whatifs import storymask as MASK
    return next(iter(MASK._in_store(name(story))), "")


def place(story):
    """The empty archive of this story, once: one that Drive already holds by its name means nothing is made. {made, name, id}."""
    from whatifs import publish as PUB
    if not _story(story): return {"made": False, "name": name(story), "id": "", "why": "no story of that id waits"}
    try:
        if fid := _found(story): return {"made": False, "name": name(story), "id": str(fid), "why": "it is there already"}
    except Exception as e: return {"made": False, "name": name(story), "id": "", "why": f"Drive was not asked ({scrub(e)[:120]})"}
    wd = os.path.join(core.WORK, episode(story)); os.makedirs(wd, exist_ok=True); z = os.path.join(wd, name(story))
    try:
        with zipfile.ZipFile(z, "w"): pass
        fid = str(PUB.drive_upload(z, name(story))[0])
    finally:
        if os.path.exists(z): os.remove(z)
    log(f"the empty archive {name(story)} for the free pictures of a story that waits is in Drive: upload its pictures as a new version of it"); return {"made": True, "name": name(story), "id": fid, "why": ""}


def _whole(path):
    """"" = the picture opens to its end and stands upright at 9:16; else why not."""
    from PIL import Image
    try:
        with Image.open(path) as im: im.verify()
        with Image.open(path) as im: im.load(); w, h = im.size
    except Exception: return "not whole: it does not open as a picture"
    if not (h > w and abs(w / h - RATIO) <= ROOM): return f"not upright at 9:16 ({w}x{h})"
    return ""


def _spent(ep):
    """Rupees of the looks this story's takes have paid, as Cost_Log knows them."""
    from whatifs import storypics as SP
    flush_costs(); return sum(float(r.get("inr") or 0) for r in safe_rows("Cost_Log") if str(r.get("episode_id")) == ep and str(r.get("role") or "").startswith(SP.MARK + ":"))


class _Stop(RuntimeError): pass

def _door(ep, state):
    """A look that would take the story past MOST_INR is never asked: it raises (the look takes that for no answer), the stop is noted, and what it was to look at is not kept. Asked before every call of a look:
    its second look and its one more try too. state: {calls: asked so far in this take, stop: why the door shut}."""
    from whatifs import models as M, storyrun as STR
    was, base = M.ask_vision, _spent(ep)
    def ask(*a, **k):
        price = STR.look_inr(); paid = base + max(_spent(ep) - base, state["calls"] * price)
        if paid + price > MOST_INR + 1e-9: state["stop"] = f"the Rs {MOST_INR:.0f} stop of its looks (Rs {paid:.2f} paid)"; raise _Stop(state["stop"])
        state["calls"] += 1; return was(*a, **k)
    return was, ask


def _out(f, wd):
    """{file name: where it now lies} of the names this door takes; foreign names stay in the archive."""
    got = {}
    for n in f.namelist():
        if not NAMES.fullmatch(n): continue
        box = os.path.join(wd, "free"); os.makedirs(box, exist_ok=True); p = os.path.join(box, n)
        with f.open(n) as a, open(p, "wb") as b: shutil.copyfileobj(a, b)
        got[n] = p
    return got


def take(story):
    """His pictures out of the archive's newest version, each read, upright and whole, looked at by the film's own look; the whole ones kept exactly as storypics.ahead keeps them. A picture that is kept is never
    overwritten, a faulty one is left out and named with its fault, an empty or foreign file changes nothing. {kept: [shots], left: {file: why}, looks, inr, stopped}."""
    from whatifs import models as M, publish as PUB, stagefilm as SF, storypics as SP, storyshort as ST
    out = {"kept": [], "left": {}, "looks": 0, "inr": 0.0, "stopped": ""}
    st = _story(story)
    if not st: return dict(out, stopped="no story of that id waits")
    ep = episode(story); wd = os.path.join(core.WORK, ep); os.makedirs(wd, exist_ok=True); z = os.path.join(wd, "free_in.zip")
    try:
        fid = _found(story)
        if not fid: return dict(out, stopped=f"Drive holds no {name(story)}: place it first")
        PUB.drive_download(fid, z)
        with zipfile.ZipFile(z) as f: got = _out(f, wd)
    except zipfile.BadZipFile: return dict(out, stopped="the file in Drive is no archive: nothing changes")
    except Exception as e: return dict(out, stopped=f"the archive was not read ({scrub(e)[:120]})")
    finally:
        if os.path.exists(z): os.remove(z)
    if not got: return dict(out, stopped="the archive holds no picture: nothing changes")
    SP._FILM.pop(ep, None)
    if SP.back(st, wd) is False: return dict(out, stopped="what an earlier try paid for could not be read: nothing is taken over it")
    secs = [x["seconds"] for x in ST.shots(st)]; had, clips = SP.paid(st, secs, wd); had.update(SP._whole(st, wd)); new, own = {}, set(ST.pictures(st)); left = out["left"]
    for n, p in sorted(got.items()):                                       # the people's sheets first: the looks need them
        if not (m := NAMES.fullmatch(n))[2]: continue
        why = _whole(p); there = os.path.join(wd, n)
        if m[2] not in {x["id"] for x in st["figures"]}: left[n] = "nobody of that id is in the story"
        elif why: left[n] = why
        elif os.path.exists(there): left[n] = "kept already: the sheet there stays"
        else: shutil.copyfile(p, there)
    one = got.get("first.png") or got.get("paid_1.png"); todo = ([(1, one, "first.png" if "first.png" in got else "paid_1.png")] if one else []) + sorted((int(m[1]), p, n) for n, p in got.items() if (m := NAMES.fullmatch(n))[1] and int(m[1]) != 1)
    state = {"calls": 0, "stop": ""}; was, ask = _door(ep, state); M.ask_vision = ask
    try:
        for k, p, n in todo:
            if k not in own: left[n] = f"shot {k} has no picture of its own"; continue
            if k in had: left[n] = "kept already: it is never overwritten"; continue
            if out["stopped"]: left[n] = f"not looked at: {out['stopped']}"; continue
            if why := _whole(p): left[n] = why; continue
            try: refs = SP._pages(st, ep, wd, [], [k])
            except SP.Held as e: left[n] = f"not looked at: {scrub(e)[:120]}"; continue
            calls = state["calls"]
            try: said = SP._eyed(st, k, p, refs, ep)
            except SP.Held as e: said = None; state["stop"] = state["stop"] or f"the look gave no answer ({scrub(e)[:100]})"      # nothing passes unseen, and nothing more is paid for (storypics.look)
            finally: out["looks"] += state["calls"] > calls
            if state["stop"]: out["stopped"] = state["stop"]; left[n] = f"not looked at to its end: {out['stopped']}"; continue
            if said["faults"]: left[n] = "; ".join(f"{a}: {b}" for a, b in said["faults"]); continue
            mine = os.path.join(wd, f"free_{k}.png"); shutil.copyfile(p, mine); new[k] = (mine, said)
            if k == 1:                                                     # picture 1 waits for the film as frame_zero leaves it: the stranger still sees it there
                shutil.copyfile(p, os.path.join(wd, SP.FIRST + ".png"))
                with open(os.path.join(wd, SP.FIRST + ".json"), "w") as f: json.dump({"start": SF.start(st), "said": said, "tally": {"looked": 1, "again": 0}}, f)
    finally:
        M.ask_vision = was
        if new or SP._sheets_new(wd): SP._note_paid(st, wd, {**had, **new}, clips, secs, SP._paid_by(wd)); SP.save(st, ep, wd)
        SP._FILM.pop(ep, None)
    out["kept"] = sorted(new); out["inr"] = round(max(_spent(ep), state["calls"] * _price()), 2)
    log(f"the free pictures of story {story}: {len(new)} kept, {len(left)} left out ({'; '.join(f'{a}: {b}' for a, b in sorted(left.items()))[:300]}), {out['looks']} looks" + (f"; stopped: {out['stopped']}" if out["stopped"] else ""))
    return out


def _price():
    from whatifs import storyrun as STR
    return STR.look_inr()


def main(argv):
    if len(argv) != 2 or argv[0] not in ("place", "take"):
        print("usage: python -m whatifs.freepics place <story> | take <story>"); return 2
    r = (place if argv[0] == "place" else take)(argv[1]); core.flush_log(); print(json.dumps(r, default=str)); return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
