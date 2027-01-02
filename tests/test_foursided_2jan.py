"""Four findings of a reading of round two (2 Jan 2027), and their sisters: a claimed draft Short truly goes up as a draft; long films uploaded the ordinary way are watched too; a draft's days count from the hour it was published; a reel's closing
line passes the word check; a long video asks for the long films' step. No key, no network, no money, made-up words only."""
import datetime as dt, json

import pytest

from tests import test_story_run as TR
from tests.test_ag8_earned import D, H, T0, _earned, _long, _told
from tests.test_drafts_2jan import up      # noqa: F401 - a fixture
from tests.test_ownhand_24dec import LATER, cards, judge, row      # noqa: F401 - fixtures
from tests.test_story_run import quick, road      # noqa: F401 - fixtures
from whatifs import comicfilm as CF, core, handback as HB, ladder as LAD, makingof as MK, publicdoor as DOOR, publish as PUB, reelclose as RC, release as REL, shorts2 as SH, shown as SHOWN, storyshort as ST


def steps(setting, short="hand", long="hand", **more):
    setting("PROGRAM_UPLOADS_ON", "EARNED"); setting("POST_BY_HAND_ON", "TRUE"); setting("LONG_BY_HAND", "public")
    for cell, mode in (("POST_BY_HAND_STATE", short), ("LONG_BY_HAND_STATE", long)): setting(cell, json.dumps({"mode": mode, "base": 300, "film": "", "trials": [], **more}))


@pytest.fixture
def sends(quick, judge, monkeypatch, setting):      # noqa: F811
    setting("QUIET_HOURS_IST", "00:00-00:00"); setting("HD_GATE_ON", "TRUE"); setting("PAUSED", "FALSE"); monkeypatch.setattr(PUB, "story_waits", lambda: ""); monkeypatch.setattr(REL, "probe", lambda p: {"w": 360, "h": 640, "sec": 40.0, "fps": 30.0}); monkeypatch.setattr(PUB, "uploads", lambda *a, **k: []); sent = []; real = PUB.yt_upload
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: sent.append(k.get("privacy")) or real(*a, **k)); return sent


# ------------------------------------------------------------------ 1: the claimed draft goes the whole release road
def test_a_claimed_short_goes_up_as_a_private_draft_by_the_whole_release_road(sends, setting):
    steps(setting, short="draft"); r = TR.go(); sid = r["id"]; assert HB.drafted(sid) and row(sid)["status"] != SH.HAND_WAITS, r
    DOOR.sweep(TR.NOW, only=sid); REL.short(sid, now=LATER); assert sends == ["private"], row(sid)
    y = next(x for x in REL.records(sid) if x["platform"] == "youtube"); assert y["native_id"] and PUB.yt_read(y["native_id"])["privacy"] == "private" and HB.is_draft(sid)
    c, = cards(sid); assert c["dedupe_key"] == f"draft|{sid}" and y["native_id"] in c["text"]
    REL.short(sid, now=LATER + dt.timedelta(hours=1)); assert sends == ["private"], "never a second copy"


def test_a_claimed_short_whose_step_fell_back_before_it_went_up_is_a_persons(sends, setting):
    steps(setting, short="draft"); sid = TR.go()["id"]; assert HB.drafted(sid) and not sends
    setting("POST_BY_HAND_STATE", json.dumps(dict(HB.state(), mode="hand"))); DOOR.sweep(TR.NOW, only=sid); REL.short(sid, now=LATER); assert not sends and row(sid)["status"] == SH.HAND_WAITS


# ------------------------------------------------------------------ 2: step 3 of the long films is watched
def test_long_films_sent_the_ordinary_way_take_step_3_back_on_a_drop(setting):
    _earned(setting); setting("LONG_BY_HAND_STATE", json.dumps({"mode": "program", "base": 150, "program_from": core.iso(T0), "trials": []}))
    for j in range(3): _long(70 + j, T0 + D(1 + j), src_views=(10, 5, 5), by="")      # no hand record, as comicfilm.send leaves it; 20 < 50
    assert HB.long_daily(T0 + D(12)) == "back" and HB.step("long") == 1 and _told("long_back")


def test_a_persons_films_with_their_ledger_line_say_nothing_about_the_program(setting):
    _earned(setting); setting("LONG_BY_HAND_STATE", json.dumps({"mode": "program", "base": 150, "program_from": core.iso(T0), "trials": []}))
    for j in range(3):
        _long(70 + j, T0 + D(1 + j), src_views=(10, 5, 5)); core.store().append("Upload_Hashes", [{"ts": core.iso(T0), "yt_id": f"YL{70 + j:09d}", "kind": "long", "file_sha": "x", "script_sha": "y", "public_at": ""}])
    assert HB.long_daily(T0 + D(12)) == "" and HB.step("long") == 3


# ------------------------------------------------------------------ 3: the hour he published it
@pytest.mark.parametrize("said, want", [(T0 + D(2) + H(3), T0 + D(2) + H(3)), (T0 + D(9), T0 + D(3)), (None, T0 + D(3))])
def test_a_drafts_days_count_from_youtubes_own_hour(up, monkeypatch, said, want):      # noqa: F811
    went = []; monkeypatch.setattr(LAD, "went_public", lambda sid, yt, now=None: went.append((sid, now)) or True)
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"snippet": {"publishedAt": core.iso(said)}} for v in ids} if said else None)
    up["says"]["privacyStatus"] = "public"; HB.daily(T0 + D(3)); assert went == [("SH50", want)] and not HB.is_draft("SH50")


def test_a_long_film_he_opened_counts_from_youtubes_own_hour_too(setting, monkeypatch):
    _earned(setting); setting("LONG_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 100, "film": "LF7", "trials": ["LF7"]})); _long(7, T0); core.store().update("Specials", "id", "LF7", {"status": "PRIVATE (draft waiting for you to publish)"})
    monkeypatch.setattr(PUB, "yt_status_full", lambda v: {"privacyStatus": "public"}); monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: None); monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"snippet": {"publishedAt": core.iso(T0 + H(5))}} for v in ids})
    assert CF._opened(next(r for r in core.store().rows("Specials") if r["id"] == "LF7"), T0 + D(1)) and core.parse_iso(CF._tried("LF7")["at"]) == T0 + H(5)


# ------------------------------------------------------------------ 4: the closing line is read like the telling
def test_a_closing_line_with_a_forbidden_word_is_never_voiced(setting):
    setting("MIX_ON", "TRUE"); good = "The kettle is cold, and nobody asks who drank the tea."
    paper = {"mix": {"n": 2}, "reels": [{"close": c} for c in ("And so the baker was murdered.", "Find the rest on www.made-up.example.", good, good)]}
    assert RC.closes(paper) == [good] and RC.closes({"mix": {"n": 2}, "reels": [{"close": "And so the baker was murdered."}]}) == []


# ------------------------------------------------------------------ the sisters: a long video asks for the long films' step
def test_a_making_of_film_waits_for_the_long_films_step(setting, monkeypatch):
    steps(setting, short="program"); assert HB.program() and not HB.program("long"); monkeypatch.setattr(MK, "_by_hand", lambda row, note, now: "a card")
    assert MK.send({"id": "MO1", "kind": MK.KIND, "title": "How it was made", "status": MK.MADE}, T0) == "a card"


def test_the_first_painted_film_is_held_back_only_where_the_program_uploads_long_films(setting, monkeypatch):
    setting("PAINT_FIRST_PRIVATE", "TRUE"); monkeypatch.setattr(ST, "rows", lambda kind=None, *a, **k: [{"id": "LF1", "json": '{"drawer": "painted"}'}])
    steps(setting, short="program"); assert not CF._first_painted("LF1")
    steps(setting, short="hand", long="program"); assert CF._first_painted("LF1")
