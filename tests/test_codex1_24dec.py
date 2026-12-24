"""An outside reader's 13 faults of 24 Dec 2026 (NOTES/HELP_DESK/CODEX_HUNT_1_24DEC.md), each seen red here first: one film public twice, a film that is not
ours passed, an order paid twice, a clock that stops without a word. No keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core, publish as PUB, publicdoor as DOOR, release as REL
from tests import duet_outage_kit as K
from tests.test_duet_outage_youtube import live, _up, _yt, UPL, SESSION      # noqa: F401 (the fixture)

NOW = dt.datetime(2026, 12, 24, 8, 0, tzinfo=dt.timezone.utc)

def _rows(): return [str(r.get("yt_id")) for r in core.store().rows("Upload_Hashes")]
def _question(kw): return str(kw["headers"].get("Content-Range", "")).startswith("bytes */")
def _alarms(): return [r for r in K.owner_rows() if r.get("kind") == "pipeline_stop"]

# ------------------------------------------------------------------ 1. one film never goes up twice
@pytest.mark.parametrize("code", [500, 503, 429, 401, 403, 400])
def test_an_unclear_answer_about_an_open_upload_never_starts_a_second_one(live, monkeypatch, code):
    """The film was taken, its answer lost; asked how much it has, YouTube says `code`: nobody knows - the same session is asked again, he is told once."""
    net = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(code, {"error": {}}) if _question(kw) else K.cut())); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): _up(live)
    assert net.count(UPL, "POST") == 1 and len(_alarms()) == 1 and [x.split(" ")[0] for x in _rows()] == [PUB.UNKNOWN_UP] and SESSION in _rows()[0]

def test_a_session_that_is_gone_after_its_last_byte_left_is_not_taken_for_an_empty_one(live, monkeypatch):
    net = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(404, {}) if _question(kw) else K.cut())); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): _up(live)
    assert net.count(UPL, "POST") == 1 and len(_alarms()) == 1

def test_a_film_youtube_refuses_may_be_sent_in_a_new_session(live, monkeypatch):
    """A plain no to the bytes themselves (400): no film was made of them - its row is settled, the next session is a new one."""
    seen = []
    def put(kw): seen.append(1); return K.Resp(400, {"error": {}}) if len(seen) == 1 else K.Resp(200, {"id": "VID1"})
    net = K.install(monkeypatch, _yt(put=put)); K.waits(monkeypatch)
    assert _up(live) == "VID1" and net.count(UPL, "POST") == 2 and sorted(_rows()) == ["", "VID1"]

def test_the_address_of_an_upload_is_on_record_before_its_first_byte(live, monkeypatch):
    saw = []
    def put(kw): saw.append(_rows()); return K.Resp(200, {"id": "VID1"})
    K.install(monkeypatch, _yt(put=put)); assert _up(live) == "VID1"
    assert saw == [[f"{PUB.UNKNOWN_UP} 4096 {SESSION}"]] and _rows() == ["VID1"] and _alarms() == []

def test_no_byte_leaves_while_its_address_cannot_be_written_down(live, monkeypatch):
    real = core.store().append
    monkeypatch.setattr(type(core.store()), "append", lambda self, tab, rows, *a, **k: (_ for _ in ()).throw(RuntimeError("the Sheet is down")) if tab == "Upload_Hashes" else real(tab, rows, *a, **k))
    net = K.install(monkeypatch, _yt()); K.waits(monkeypatch)
    with pytest.raises(RuntimeError): _up(live)
    assert net.count(SESSION, "PUT") == 0

class Killed(BaseException): """The job is killed in the middle of its upload."""

@pytest.mark.parametrize("has, found", [("all", "VID1"), ("part", "")])
def test_a_killed_upload_is_asked_for_by_the_next_run(live, monkeypatch, has, found):
    def put(kw): raise Killed()
    K.install(monkeypatch, _yt(put=put))
    with pytest.raises(Killed): _up(live)
    net = K.install(monkeypatch, _yt(put=lambda kw: K.Resp(200, {"id": "VID1"}) if has == "all" else K.Resp(308, {}, {"Range": "bytes=0-9"})))
    assert PUB.orphan("sha-script-1") == found and net.count(UPL, "POST") == 0 and _rows() == [found]

# ------------------------------------------------------------------ 2. a film found by its title alone is nobody's proof
from tests.test_fm1_one_sender import _an_empty_channel, _ready, _clock, _during, Cut, NONE, ONE      # noqa: F401,E402
from tests.test_v12_release import _row, _recs, _no_faults, _checked_shorts      # noqa: F401,E402
from tests.test_m9_public_door import _door_on      # noqa: F401,E402

def test_a_film_found_by_its_title_never_gets_our_files_fingerprint(monkeypatch, setting):
    """The run died and left no address behind; a film with this title stands on the channel. It is kept, never sent again and never made public: which file it is, nobody knows."""
    setting("ANTI_MYTH_ON", "TRUE"); n = _ready(monkeypatch, setting, "SHCX1"); real = PUB._ledger_done
    def killed(*a, **k): raise Cut()
    monkeypatch.setattr(PUB, "_ledger_done", killed); from whatifs import specials as SP
    with pytest.raises(Cut): SP.approve("SHCX1")
    monkeypatch.setattr(PUB, "_ledger_done", real)
    for r in core.store().rows("Upload_Hashes"): core.store().update("Upload_Hashes", "yt_id", r["yt_id"], {"yt_id": "", "file_sha": "", "script_sha": ""})
    REL.settle(_clock(monkeypatch, 361)); y = _recs("SHCX1")["youtube"]
    assert n["youtube"] == 1 and y["native_id"] == "FAKE_SHCX1.mp4" and DOOR.sent_digest("SHCX1", y["native_id"]) == ""
    ok, why = DOOR.may_go_public("SHCX1", "R4", None, "short", NOW, vid=y["native_id"]); assert not ok and "another cut" in why
    assert [r["file_sha"] for r in core.store().rows("Upload_Hashes") if r["yt_id"] == y["native_id"]] == [""]
    assert len([r for r in K.owner_rows() if r.get("kind") == "ledger_miss"]) == 1

# ------------------------------------------------------------------ 3. a long film's pass is for the very video that goes public
@pytest.mark.parametrize("road", ["approve", "after a pause", "HD"])
def test_every_road_of_a_long_film_names_its_video_to_the_door(monkeypatch, setting, road):
    from whatifs import contract as CT, manage as MG, hdgate as HG
    asked = []; monkeypatch.setattr(DOOR, "may_go_public", lambda fid, r, path=None, kind="short", now=None, vid="": asked.append((fid, vid)) or (False, "no"))
    slot = core.iso(core.now_utc() + dt.timedelta(minutes=50)); core.store().append("Episodes", [{"episode_id": "EPCX3", "yt_id": "vidCX3", "slot_et": slot, "title": "T", "status": {"approve": "AWAITING_APPROVAL", "after a pause": "HELD", "HD": "SCHEDULED"}[road]}])
    if road == "approve": CT.approve("EPCX3")
    elif road == "after a pause": monkeypatch.setattr(MG, "_held_young", lambda h, st: h); MG.resume_held()
    else:
        setting("HD_GATE_ON", "TRUE"); monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "private", "hd": False}); monkeypatch.setattr(HG, "window", lambda *a, **k: None)
        monkeypatch.setattr(HG, "long_step", lambda *a, **k: ("push", core.now_utc())); HG.long_tick(core.now_utc())
    assert asked == [("EPCX3", "vidCX3")]

def test_a_row_that_names_no_video_vouches_for_none_that_is_named(setting):
    DOOR.record("EPCX4", "pass", {"marks": [5]}, "dig1", "j1"); DOOR.record_sent("EPCX4", "dig1"); setting("GROWTH_MAX_LONG_PER_MONTH", "9")
    assert DOOR.may_go_public("EPCX4", "R6", None, "long", NOW, vid="v9") == (False, DOOR.may_go_public("EPCX4", "R6", None, "long", NOW, vid="v9")[1]) and DOOR.sent_digest("EPCX4", "v9") == ""
    DOOR.record_sent("EPCX4", "dig1", "v9"); assert DOOR.sent_digest("EPCX4", "v9") == "dig1"
