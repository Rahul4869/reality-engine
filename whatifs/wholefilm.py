"""A film counts as posted only when every part of it was read back from YouTube; a film that is up already is finished without a hand. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os
from whatifs import publish as PUB
from whatifs.release import KEPT, FIXED, DRIFT, REFUSED, WAITING

FIELDS = ("description", "tags", "category", "language", "audio_language", "kids", "ai")      # one call sets them all (publish.yt_finish)
PARTS = ("title", *FIELDS, "cover", "captions", "playlist")


def finish(vid, want, cover="", srt=""):
    """His item 1200 (23 Dec 2026): give the film `vid` on the channel every part it still lacks, and say what YouTube then shows: {part: [state, words]} in the release sheet's own words.
    want = {description, tags, category, playlist, ai}; cover and srt = our files. What is there already is left as it is: his title, his words, his cover. Nothing is sent to a film YouTube does not show."""
    got = PUB.yt_read(vid)
    if not got: return {k: [WAITING, "YouTube did not show the film"] for k in PARTS}
    todo = PUB.finish_fields(got, want)
    if todo and PUB.yt_finish(vid, want) is not None: got = PUB.yt_read(vid) or got
    left = PUB.finish_fields(got, want); rc = {"title": [KEPT, "never changed here"]}
    for k in FIELDS: rc[k] = [DRIFT, "still not as it should be"] if k in left else [FIXED, "set and read back"] if k in todo else [KEPT, "was right"]
    name = str(want.get("playlist") or ""); has = PUB.yt_has(vid, name)

    def part(there, ours, send, again):
        """One part that is a file or a list: there = kept; not read = it waits; none made = missing; else sent once and read back."""
        if there: return [KEPT, "was there"]
        if there is None: return [WAITING, "YouTube did not say whether it is there"]
        if not ours: return [REFUSED, "it was never made"]
        if not send(): return [REFUSED, "YouTube refused it"]
        now = again(); return [FIXED, "set and read back"] if now else [WAITING, "sent; YouTube does not show it yet"]

    made = lambda p: bool(p) and os.path.exists(p)
    rc["cover"] = ([WAITING, "YouTube is still working on the film"] if not got.get("cover") and made(cover) and not got.get("processed")
                   else part(got.get("cover"), made(cover), lambda: PUB.yt_thumbnail(vid, cover), lambda: PUB.yt_read(vid).get("cover")))
    rc["captions"] = part(has["captions"], made(srt), lambda: PUB.yt_captions(vid, srt), lambda: PUB.yt_has(vid)["captions"])
    rc["playlist"] = part(has["playlist"], name, lambda: PUB.yt_playlist(vid, name), lambda: PUB.yt_has(vid, name)["playlist"])
    return rc


def whole(rc):
    """(ok, [the parts that are not there]): a film is posted only when YouTube shows every part."""
    left = [k for k in PARTS if (rc.get(k) or [""])[0] not in (KEPT, FIXED)]
    return not left, left
