"""The door of a long film in the flat 2D look: the code half (black, frozen, silent, loudness, pace, places, chapters), then the owner's own Approve - never his silence. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import ast, functools, hashlib, json, os
from whatifs.core import log, scrub, store, now_utc, parse_iso

CARD = "long_eye"                       # the kind of his card: it has no clock (notify.WAITS), so his silence can do nothing
HALF = "long_code_half"                 # the code half's row on tab Feature_Ledger, for ONE cut (its digest)
BESIDE = "KOHG4Ik5Hdk"                  # the hit he holds a film beside (Hypo Room)
FILE_CODES = ("no_video", "no_audio", "duration_mismatch", "black", "frozen", "silence", "loudness", "true_peak")      # qc.check_video on the finished file
ROWS = ("flat_film", "chapters")        # the measured checks of the final gate that belong to it
PROVEN = "3d510427e2cb"                 # the version() under which tests/test_long_eye_door.py caught every planted copy and passed the clean film: write a new one only after that test's copies are caught
SILENCE = "it stays private; no next long video is paid for until you answer"
TOLD_KEY = "longdoor|told"
TOLD = (f"The first 3 long videos wait for your Approve, each beside Hypo Room's {BESIDE}; your silence holds one, never posts it, and no next long video is paid while one waits. "
        "The machine checks stop broken films; no machine can yet tell a good long film from a weak one. After those 3 it stays so until one can.")

def _draw(e):
    d = (e or {}).get("draw_json")
    try: return d if isinstance(d, dict) else json.loads(d or "{}")
    except ValueError: return {}

def _row(ep): return next((r for r in store().rows("Episodes") if str(r.get("episode_id") or "") == str(ep)), None) or {}

def of(ep): return held(_row(ep))

def on():
    from whatifs import flat2d as FL
    return FL.on()

# ------------------------------------------------------------------ the code half (ruling 2.4)
def code_half(problems, rows):
    """(ok, [(check, why)]): the finished file's own problems (qc.full_check) and the final gate's rows (contract.run). A check that did not run is a fault."""
    if problems is None: return False, [("file", "the finished file was not checked")]
    bad = [(p.get("code"), str(p.get("detail") or "")) for p in problems if p.get("code") in FILE_CODES]
    for f in ROWS:
        r = next((r for r in rows or [] if r.get("feature") == f), None)
        if not r or r.get("status") != "PASS": bad.append((f, str((r or {}).get("evidence") or "it was not measured")))
    return not bad, bad

CODE = (("qc", "BLACKDETECT FREEZEDETECT check_video file_problems"), ("motion", "READ_FPS _read"), ("flat2d", "shown asks"), ("contract", "p_flat p_chapters"), ("longdoor", "FILE_CODES ROWS code_half"),
        ("flatfilm", "FIRST_S CHANGE_MAX_S FROZEN_MAX_S GAP STILL_MAX CUT_MIN PLACES_MIN PLACE_SHARE_MAX MB_MAX MB_SEC report _place"))      # the bars and the code that measures, by name: file, names

@functools.lru_cache(maxsize=1)
def version():
    """12 hex digits of everything that makes the code half THIS code half: its bars and the code that measures. A change of any is unproven. Their TEXT is read,
    nothing is loaded: the small hourly job asks this too, and it has no ffmpeg. A name that is not found raises: nothing is proven then (may_start)."""
    here = os.path.dirname(os.path.abspath(__file__)); out = []
    for mod, names in CODE:
        src = open(os.path.join(here, mod + ".py"), encoding="utf-8").read(); want = set(names.split()); got = {}
        for n in ast.parse(src).body:
            mine = {n.name} if isinstance(n, ast.FunctionDef) else {t.id for t in n.targets if isinstance(t, ast.Name)} if isinstance(n, ast.Assign) else set()
            for k in mine & want: got[k] = ast.get_source_segment(src, n)
        if set(got) != want: raise LookupError(f"{mod}.py: {', '.join(sorted(want - set(got)))} not found")
        out.append([mod, got])
    return hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()[:12]

def record_half(ep, digest):
    """The code half passed on THIS cut: without this row his Approve passes nothing."""
    from whatifs import publicdoor as DOOR
    DOOR._put(ep, HALF, "pass", {"digest": str(digest or ""), "version": version()})

# ------------------------------------------------------------------ who waits for him
def held(e):
    """A finished flat film kept private for his word. The film judge's sweeps never rename it, never judge it and never lose it: only his tap moves it."""
    from whatifs import flat2d as FL
    return str((e or {}).get("status") or "") == "AWAITING_APPROVAL" and FL.is_flat(_draw(e))

def waits(e):
    """Such a film he has not answered: neither his Approve nor his Don't publish is on record."""
    from whatifs import publicdoor as DOOR
    return held(e) and DOOR.verdict(e.get("episode_id"))[0] == "void"

def unanswered():
    """The title of the flat film he has not answered yet, or ''. A launch pair's film whose Approve is kept for its Part 2 (salvo.keep_tap) is answered."""
    from whatifs.org import appetite as APP
    for e in store().rows("Episodes"):
        if waits(e) and "approved by him" not in str((APP.plan_row(e["episode_id"]) or {}).get("note") or ""): return str(e.get("title") or "a long video")
    return ""

def may_start():
    """(ok, why): a long film may be paid for - the look is on (asked before), the code half is proven, no long film waits for his word."""
    try: v = version()
    except Exception as x: return False, f"the code half of the long film's door could not be read ({scrub(x)[:120]})"
    if v != PROVEN: return False, f"the code half of the long film's door is not proven ({v})"
    t = unanswered()
    if t: return False, f"the long video '{t}' waits for your Approve or your Don't publish"
    _tell(); return True, "his own Approve is the door of a long film"

def _tell():
    """The two lines of ruling 2.3, once for ever."""
    from whatifs import notify as NT
    try:
        if not any(r.get("dedupe_key") == TOLD_KEY for r in store().rows("Owner_Actions")): NT.send("long_rule", TOLD, dedupe_key=TOLD_KEY)
    except Exception as x: log(f"the line on how long videos are approved was not sent: {scrub(x)[:120]}", "WARN")

def first_film():
    """R3: with the look on and no flat film made yet, the first one needs no promoted Short."""
    from whatifs import flat2d as FL
    return on() and not any(str(e.get("yt_id") or "").strip() and FL.is_flat(_draw(e)) for e in store().rows("Episodes"))

# ------------------------------------------------------------------ his card and his two taps
def card(ep, vid, slot_iso, said=""):
    """(text, buttons) of his card, in plain words."""
    from whatifs import notify as NT
    t = parse_iso(slot_iso); when = f"on {NT.his_time(t)}, or at the next free time after it" if t and t > now_utc() else "at the next free time"
    said = f" One thing to know: {str(said).strip()[:300]}" if str(said or "").strip() else ""
    return (f"Your long video '{_row(ep).get('title') or 'the new one'}' is ready and nobody else can see it. Watch it with the sound on: https://studio.youtube.com/video/{vid}/edit . "
            f"Then hold it beside this hit: https://www.youtube.com/watch?v={BESIDE} (Hypo Room). Would you stay with ours as long?{said} "
            f"Approve: it goes public {when}. Don't publish: it stays private for good, and one tap can say why. If you do nothing it stays private, and no next long video is made or paid for. "
            "The machine found nothing broken in it (no black, frozen or silent stretch, the loudness, the pace and the places are right); it cannot tell a good long film from a weak one.",
            [("Approve", f"APPROVE {ep}"), ("Don't publish", f"HOLDREVIEW {ep}")])

def yes(ep):
    """(ok, why): his Approve is the pass of the very cut the code half passed and YouTube holds - never of another one; the door itself writes it."""
    from whatifs import publicdoor as DOOR
    return DOOR.his_pass(ep)

def approved(ep):
    """HIS OWN tap (or his kept one) on a film, handed on: a flat film's is said to be his - only then is it a pass (yes); any other film's goes as before."""
    from whatifs import contract as CON
    return CON.approve(ep, his=True) if of(ep) else CON.approve(ep)

def no(ep, why=""):
    """His Don't publish, kept as the film's verdict - with his reason once he taps one: the first real examples of a rejected long film."""
    from whatifs import publicdoor as DOOR
    DOOR.record(ep, "fail", {"by": "him", "why": str(why or "")}, DOOR.sent_digest(ep), "his Don't publish")

def refused(ep):
    """Is this a long film whose newest verdict is his Don't publish?"""
    from whatifs import publicdoor as DOOR
    rs = DOOR._rows(ep, DOOR.VERDICT); return bool(rs and _row(ep) and str(rs[-1].get("status")) == "fail" and DOOR._ev(rs[-1]).get("by") == "him")

def tapped(row, ep, say):
    """His tap on a film that waits for him. An Approve that could not be done leaves his card open; a Don't publish asks once, if he likes, why."""
    from whatifs import contract as CON, notify as NT, touches as TO
    from whatifs.core import S
    if say == "HOLDREVIEW":
        out = CON.hold_review(ep); no(ep)
        NT.send("short_why", "Not published: this long video stays private. If you like, one tap says why - the writers learn from it.", [(l, f"SHORT WHY {ep} {k}") for l, k, _w in TO.WHY],
                tier="week", episode=ep, expires_h=S("DESK_ASK_KEEP_H", float), dedupe_key=f"short_why|{ep}")
        return out
    try: ans = str(approved(ep))
    except Exception as x: ans = f"not approved yet: {type(x).__name__}: {scrub(x)[:120]}"
    if not ans.startswith("approved") and (row or {}).get("id"):
        store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""}); ans += ". Your Approve stays open: tap it again later."
    return ans
