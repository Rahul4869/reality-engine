"""A film that is up already is finished without a hand, and counts as whole only when YouTube shows every part of it (his items 1195, 1200). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os
from whatifs import publish as PUB
from whatifs.core import iso, log, now_utc, scrub, store
from whatifs.release import KEPT, FIXED, DRIFT, REFUSED, WAITING

FIELDS = ("description", "tags", "language", "audio_language")      # filled in when empty, all with one call (publish.yt_finish)
PARTS = ("title", *FIELDS, "category", "kids", "cover", "captions", "playlist")
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
STAGE, TRIES = "whole_post", 3          # its rows on the tab Feature_Ledger; a film that stays unfinished is tried on three days, once a day


def finish(vid, want, srt=""):
    """Give the film `vid` on the channel what is EMPTY on it, and say what YouTube then shows: {part: [state, words]} in the release sheet's own words. want = {description, tags, category, playlist};
    srt = our caption file. The title, the cover, the category and the audience are read and named, never touched (help desk 4, 23 Dec 11:45Z). Nothing is sent to a film YouTube does not show."""
    got = PUB.yt_read(vid)
    if not got: return {k: [WAITING, "YouTube did not show the film"] for k in PARTS}
    todo = PUB.finish_fields(got, want)
    if todo and PUB.yt_finish(vid, want) is not None: got = PUB.yt_read(vid) or got
    left = PUB.finish_fields(got, want); rc = {"title": [KEPT, "never changed here"]}
    for k in FIELDS: rc[k] = [DRIFT, "still empty"] if k in left else [FIXED, "set and read back"] if k in todo else [KEPT, "was there" if got.get(k) else "empty; left as it is"]
    cat = str(got.get("category") or ""); rc["category"] = [KEPT, "is right"] if cat == str(want.get("category") or cat) else [DRIFT, f"is {cat}, not {want['category']}; left as it is"]
    rc["kids"] = [DRIFT, "is set to made for kids; left as it is"] if got.get("kids") else [KEPT, "not made for kids"]
    rc["cover"] = {True: [KEPT, "was there"], None: [WAITING, "YouTube did not say whether it is there"]}.get(got.get("cover"), [DRIFT, "none of our own; left as it is"])
    name = str(want.get("playlist") or ""); has = PUB.yt_has(vid, name)

    def part(there, ours, send, again):
        """There = kept; not read = it waits; none made = missing; else sent once and read back."""
        if there: return [KEPT, "was there"]
        if there is None: return [WAITING, "YouTube did not say whether it is there"]
        if not ours: return [REFUSED, "it was never made"]
        if not send(): return [REFUSED, "YouTube refused it"]
        return [FIXED, "set and read back"] if again() else [WAITING, "sent; YouTube does not show it yet"]

    rc["captions"] = part(has["captions"], bool(srt) and os.path.exists(srt), lambda: PUB.yt_captions(vid, srt), lambda: PUB.yt_has(vid)["captions"])
    rc["playlist"] = part(has["playlist"], name, lambda: PUB.yt_playlist(vid, name), lambda: PUB.yt_has(vid, name)["playlist"])
    return rc


def whole(rc):
    """(ok, [the parts that are not as they should be]): a film is whole only when YouTube shows every part."""
    left = [k for k in PARTS if (rc.get(k) or [""])[0] not in (KEPT, FIXED)]
    return not left, left


def hand_films():
    """The films made and put up by hand before his Resume (data/hand_films.json), each with its caption file's place, or none."""
    with open(os.path.join(DATA, "hand_films.json"), encoding="utf-8") as f: return [dict(x, srt=os.path.join(DATA, "hand_films", x["srt"]) if x.get("srt") else "") for x in json.load(f)["films"]]


def hand(now=None):
    """Every tick that is not paused (manage): each film of that list is found on the channel by its exact title and finished, once. One that stays unfinished is tried once a day, TRIES days, and its
    row says what is missing. Returns how many were asked."""
    from whatifs import handback as HB
    if HB.hands_off(): return 0      # QUIET1: a film a person put up is not finished by a program
    now = now or now_utc(); rows = [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE]; n = 0
    for f in hand_films():
        mine = [r for r in rows if r.get("episode_id") == f["title"]]
        if any(r.get("status") == "whole" for r in mine) or len(mine) >= TRIES or any(str(r.get("ts"))[:10] == iso(now)[:10] for r in mine): continue
        n += 1; vid = ""; ok, ev = False, {"missing": ["the film"], "why": "not on the channel under this exact title"}
        try:
            vid = PUB.on_channel(f["title"])
            if vid: rc = finish(vid, f, f["srt"]); ok, left = whole(rc); ev = {"missing": left, "parts": rc}
        except Exception as e: ev = {"missing": ["not read"], "why": scrub(e)[:160]}
        store().append("Feature_Ledger", [{"ts": iso(now), "episode_id": f["title"], "stage": STAGE, "feature": "hand_film", "status": "whole" if ok else "open", "evidence": json.dumps(dict(ev, yt_id=vid))[:2000], "promise": ""}])
        log(f"a film put up by hand {'is whole' if ok else 'still lacks: ' + ', '.join(ev['missing'])}", "INFO" if ok else "WARN")
    return n
