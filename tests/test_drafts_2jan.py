"""2 Jan 2027, the draft road of PROGRAM_UPLOADS_ON = EARNED: a film the owner published from a draft is never touched again; a draft stays one whatever the step is; an old refusal is no new one. No key, no network, no money."""
import datetime as dt, json

import pytest

from tests.test_ag8_earned import D, T0, _draft_cards, _earned, _long, _short, _told
from whatifs import comicfilm as CF, core, handback as HB, hdgate as HG, launch as LA, ladder as LAD, lifetime as LIFE, publicdoor as DOOR, publish as PUB, release as REL, setplan as SPL

TX = {"youtube": {"title": "My Draft", "description": "Desc", "tags": ["t"], "category": "24"}}
ROW = {"id": "SH50", "kind": "short", "title": "My Draft", "script": "Hello world.", "made": core.iso(T0), "file": "drive:x"}


@pytest.fixture
def up(tmp_path, setting, monkeypatch):
    """One draft Short on the channel, private; what YouTube says of it is read from `says`."""
    _earned(setting, ANTI_MYTH_ON="FALSE"); setting("POST_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 300, "film": "SH50", "trials": ["SH50"]}))
    f = tmp_path / "draft.mp4"; f.write_bytes(b"mp4data"); says = {"privacyStatus": "private"}; locks = []
    monkeypatch.setattr(DOOR, "ask", lambda *a, **k: None); monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: None); monkeypatch.setattr(REL, "_extras_youtube", lambda vid, rc, *a, **k: rc)
    monkeypatch.setattr(LA, "lock_detected", lambda *a, **k: locks.append(a)); monkeypatch.setattr(PUB, "yt_status_full", lambda vid: dict(says))
    core.store().append("Specials", [dict(ROW, status="POSTED", yt_id="")]); vid, _b, _g, _rc = REL._youtube(ROW, str(f), "sha", "", TX, {}, T0); core.store().update("Specials", "id", "SH50", {"yt_id": vid})
    read = PUB.yt_read; monkeypatch.setattr(PUB, "yt_read", lambda v: dict(read(v) or {}, privacy=says["privacyStatus"]))
    return {"vid": vid, "file": str(f), "says": says, "locks": locks, "again": lambda: REL._youtube(ROW, str(f), "sha", "", TX, {r["platform"]: r for r in REL.records("SH50")}["youtube"], T0 + D(2))}


def test_a_draft_he_published_is_never_touched_again(up, monkeypatch):
    up["says"]["privacyStatus"] = "public"; sent = []
    for name in ("yt_set_privacy", "yt_schedule", "yt_dress", "yt_upload"): monkeypatch.setattr(PUB, name, lambda *a, _n=name, **k: sent.append(_n))
    _v, _b, _g, rc = up["again"]()
    assert not sent and not up["locks"] and "public" in rc["privacy"][1] and not HB.is_draft("SH50") and not [r for r in core.store().rows(HG.TAB) if r.get("vid") == up["vid"]]
    assert all(c["status"] != "OPEN" for c in _draft_cards("SH50")) and core.store().rows("Specials")[0]["status"] == "POSTED"
    up["again"](); assert not sent and not up["locks"] and not core.store().rows(HG.TAB), "nor on any later pass"


def test_the_daily_look_sees_him_publish_it_and_its_days_count_from_then(up, monkeypatch):
    went = []; monkeypatch.setattr(LAD, "went_public", lambda sid, yt, now=None: went.append((sid, now)) or True); seen = lambda: [k for k, *_x in LIFE._public()]
    assert "SH50" not in seen(); HB.daily(T0 + D(1)); assert HB.is_draft("SH50") and not went and [c["status"] for c in _draft_cards("SH50")] == ["OPEN"], "still private: it is asked for again, never opened by us"
    up["says"]["privacyStatus"] = "public"; HB.daily(T0 + D(3)); assert went == [("SH50", T0 + D(3))] and not HB.is_draft("SH50") and _draft_cards("SH50")[0]["status"] != "OPEN" and "SH50" in seen()


@pytest.mark.parametrize("mode", ["hand", "program", "draft"])
@pytest.mark.parametrize("cell", ["EARNED", "FALSE", "TRUE"])
def test_a_draft_stays_a_draft_whatever_the_step_or_the_switch_is(up, setting, mode, cell):
    setting("PROGRAM_UPLOADS_ON", cell); setting("POST_BY_HAND_STATE", json.dumps(dict(HB.state(), mode=mode, film="")))
    _v, _b, _g, rc = up["again"](); assert HB.is_draft("SH50") and not up["locks"] and not core.store().rows(HG.TAB) and "waits" in rc["privacy"][1]


def test_a_draft_film_he_opened_is_no_draft_any_more(setting, monkeypatch):
    _earned(setting); setting("LONG_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 100, "film": "LF7", "trials": ["LF7"]})); _long(7, T0); core.store().update("Specials", "id", "LF7", {"status": "PRIVATE (draft waiting for you to publish)"})
    row = next(r for r in core.store().rows("Specials") if r["id"] == "LF7"); monkeypatch.setattr(PUB, "yt_status_full", lambda v: {"privacyStatus": "public"}); monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: None)
    assert HB.is_draft("LF7", "long") and CF._opened(row, T0 + D(1)) and not HB.is_draft("LF7", "long") and core.store().rows("Specials")[0]["status"] == "POSTED"


@pytest.mark.parametrize("day, back", [("2027-01-02", False), ("2027-01-10", False), ("2027-01-12", True)])
def test_only_a_refusal_after_the_program_began_sends_it_back(setting, day, back):
    _earned(setting, YT_REFUSED_ON=day); setting("POST_BY_HAND_STATE", json.dumps({"mode": "program", "base": 300, "program_from": core.iso(T0), "trials": []}))
    assert HB.daily(T0 + D(3)) == ("back" if back else "") and HB.step("short") == (1 if back else 3)
