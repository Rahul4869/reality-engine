"""1 Jan 2027, nobody is asked to put a film up (POST_BY_HAND_ON FALSE): no film waits for a person, and one passed film that cannot be sent holds no other; a film opened by hand in Studio counts as public. No key, no network."""
import datetime as dt
import pytest
from whatifs import comicfilm as CF, core, publicdoor as DOOR, publish as PUB, release as REL, scenecut as CUT, shorts2 as SH, shown as SHOWN
from tests.test_comicfilm import NOW, bought_drawings, paper, road, row, script      # road, bought_drawings: fixtures

H = lambda n: dt.timedelta(hours=n)
told = lambda: [r for r in core.store().rows("Owner_Actions") if "could not be sent to YouTube for more than a day" in str(r.get("text"))]


def passed(road, monkeypatch, setting, now=NOW):
    """A film made and passed that did not get onto YouTube in its own job."""
    for k, v in (("POST_BY_HAND_ON", "FALSE"), ("YT_CHANNEL_MARK", "x" * 16), ("PAUSED", "FALSE"), ("PAINT_FIRST_PRIVATE", "FALSE")): setting(k, v)
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: "")
    real = CF.send; monkeypatch.setattr(CF, "send", lambda r, private, now=None: {"status": r["status"]})
    fid = CF.run(now)["id"]; monkeypatch.setattr(CF, "send", real)
    assert row(fid)["status"] == DOOR.NO_VERDICT and not road.up
    return fid


def stuck(monkeypatch, *ids):
    """These films cannot be sent; every other goes up. -> the films asked, in order."""
    real, asked = CF.send, []
    monkeypatch.setattr(CF, "send", lambda r, private, now=None: asked.append(r["id"]) or ({"status": r["status"]} if r["id"] in ids else real(r, private, now)))
    return asked


def test_the_next_film_is_made_and_the_stuck_one_is_tried_again_and_told_once(road, monkeypatch, setting):
    fid = passed(road, monkeypatch, setting); asked = stuck(monkeypatch, fid); late = core.now_utc()
    r = CF.run(late + H(25)); assert r.get("ok") and r["id"] != fid and row(r["id"])["yt_id"], r      # the next film is made and goes up
    assert asked[0] == fid and row(fid)["status"] == DOOR.NO_VERDICT and len(told()) == 1
    for n in (27, 50, 80): CF.run(late + H(n))
    assert asked.count(fid) == 4 and len(told()) == 1, asked      # tried by every job, told once


def test_a_second_passed_film_goes_up_although_the_first_is_stuck(road, monkeypatch, setting):
    a = passed(road, monkeypatch, setting); late = core.now_utc()
    core.store().append("Specials", [dict(row(a), id="SC9", title="The Second One", sha="s9")]); DOOR.record("SC9", "pass", {}, "s9")
    went = []; monkeypatch.setattr(CF, "send", lambda r, private, now=None: went.append(r["id"]) or ({"status": r["status"]} if r["id"] == a else (core.store().update("Specials", "id", r["id"], {"yt_id": "v9", "status": "POSTED"}), {"yt_id": "v9", "status": "POSTED"})[1]))
    CF.run(late + H(25)); assert went == [a, "SC9"] and row("SC9")["yt_id"] == "v9"


def test_a_send_that_breaks_holds_no_other_up_either(road, monkeypatch, setting):
    fid = passed(road, monkeypatch, setting); real = CF.send
    def send(r, private, now=None):
        if r["id"] == fid: raise RuntimeError("its file is not read")
        return real(r, private, now)
    monkeypatch.setattr(CF, "send", send)
    r = CF.run(core.now_utc() + H(25)); assert r.get("ok") and r["id"] != fid and len(told()) == 1, r


def test_with_the_cell_false_nobody_is_waited_for_not_even_the_first_day(road, monkeypatch, setting):
    fid = passed(road, monkeypatch, setting); asked = stuck(monkeypatch, fid)
    r = CF.run(core.now_utc() + H(1)); assert r.get("ok") and r["id"] != fid and asked[0] == fid and told() == [], r


def two_passed(road, monkeypatch, setting, cell="TRUE"):
    """Two passed films that cannot be sent, the second one passed 20 hours after the first; the film work is only noted."""
    a = passed(road, monkeypatch, setting); setting("POST_BY_HAND_ON", cell); t = CF.passed_since(a)
    core.store().append("Specials", [dict(row(a), id="SC9", title="The Second One", sha="s9")]); DOOR.record("SC9", "pass", {}, "s9")
    core.store().update("Feature_Ledger", "episode_id", "SC9", {"ts": core.iso(t + H(20))}); work = []
    monkeypatch.setattr(CF, "_film", lambda now, private: work.append(now) or {"ok": True}); monkeypatch.setattr(CF, "_film_due", lambda now: "film")
    return a, t, work, stuck(monkeypatch, a, "SC9")


def test_with_the_cell_true_the_first_day_is_waited_once_and_not_again_for_the_next_film(road, monkeypatch, setting):
    a, t, work, asked = two_passed(road, monkeypatch, setting)
    CF.run(t + H(23)); assert asked == [a] and work == []
    DOOR.record(a, "pass", {}, "s1"); CF.run(t + H(25)); assert asked == [a, a, "SC9"] and work == [t + H(25)]      # a second pass begins no new day, and the second film begins none of its own


def test_the_wait_begins_at_a_pass_that_follows_a_no(setting):
    for s in ("pass", "fail", "pass", "pass"): DOOR.record("SC5", s, {}, "d")
    rows = DOOR._rows("SC5", DOOR.VERDICT); assert CF.passed_since("SC5") == core.parse_iso(rows[2]["ts"]) and CF.passed_since("SC6") is None
    DOOR.record("SC5", "fail", {}, "d"); assert CF.passed_since("SC5") is None


def test_while_his_phone_is_asked_the_line_is_not_said_a_second_time(road, monkeypatch, setting):
    fid = passed(road, monkeypatch, setting); stuck(monkeypatch, fid); setting("POST_BY_HAND_ON", "TRUE")
    CF.run(core.now_utc() + H(25)); assert told() == []


# ------------------------------------------------------------------ opened by hand in Studio
def private(monkeypatch, setting, seen, **kw):
    """A film of ours that lies private on the channel; `seen` = what YouTube says of it, call by call (the last stays)."""
    for k, v in (("PAUSED", "FALSE"), ("ANTI_MYTH_ON", "TRUE"), ("YT_CHANNEL_MARK", "x" * 16)): setting(k, v)
    core.store().append("Specials", [dict({"ts": core.iso(NOW), "id": "SC1", "kind": "setfilm", "format": "comic", "title": "Title One", "yt_id": "vidPRIV", "sha": "s1", "status": "PRIVATE (the desk looks at it and opens it)"}, **kw)])
    CF._try("SC1", {"private": True}, NOW); PUB._ledger_add("vidPRIV", "long", "s1", "", NOW); asked = []
    def status(v): asked.append(v); return {"privacyStatus": seen[min(len(asked), len(seen)) - 1]} if seen[min(len(asked), len(seen)) - 1] else {}
    monkeypatch.setattr(PUB, "yt_status_full", status)
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: pytest.fail("nothing is sent again"))
    return asked


def test_a_film_opened_in_studio_counts_as_public_from_that_hour(monkeypatch, setting):
    asked = private(monkeypatch, setting, ["private", "public"]); CF.by_hand_tick(NOW + H(1))
    assert row("SC1")["status"].startswith("PRIVATE") and SHOWN.long_films(NOW + H(1)) == [] and CUT.films(NOW + H(1)) == []
    CF.by_hand_tick(NOW + H(1.5)); assert asked == ["vidPRIV"]      # one question an hour
    CF.by_hand_tick(NOW + H(3)); t = NOW + H(3)
    assert asked == ["vidPRIV"] * 2 and row("SC1")["status"] == "POSTED" and row("SC1")["yt_id"] == "vidPRIV"
    assert [(r["id"], at) for r, at in SHOWN.long_films(t)] == [("SC1", t)] and [r["id"] for r in CUT.films(t)] == ["SC1"]      # its Shorts and the learning see it
    short = {"id": "SS1", "turns": "story_scene_of=SC1;story_scene=0"}; monkeypatch.setattr(PUB, "yt_status", lambda v: "public")
    assert CUT.post_wait(short, t) != "its long film is not public" and CUT.post_wait(short, t + H(25)) == ""      # its first Short goes some hours later
    assert not CF.held_on_purpose(row("SC1")) and not CF.meant_private("SC1") and DOOR.sent_digest("SC1", "vidPRIV") == "s1"
    assert next(r for r in core.store().rows(PUB.LEDGER) if r["yt_id"] == "vidPRIV")["public_at"] == core.iso(t)
    CF.by_hand_tick(NOW + H(9)); assert len(asked) == 2      # never asked again


@pytest.mark.parametrize("said", ["private", "unlisted", ""])
def test_private_unlisted_or_no_answer_changes_nothing(monkeypatch, setting, said):
    asked = private(monkeypatch, setting, [said])
    for n in (1, 2, 3): CF.by_hand_tick(NOW + H(n))
    assert len(asked) == 3 and row("SC1")["status"].startswith("PRIVATE") and CF.meant_private("SC1") and SHOWN.long_films(NOW + H(9)) == []
    for n in range(24 * 15, 24 * 16, 2): CF.by_hand_tick(NOW + H(n))
    assert len(asked) == 4      # an old one once a day


def test_a_question_that_breaks_stops_no_tick_and_opens_nothing(monkeypatch, setting):
    private(monkeypatch, setting, ["private"]); monkeypatch.setattr(PUB, "yt_status_full", lambda v: 1 / 0)
    CF.by_hand_tick(NOW + H(1)); assert row("SC1")["status"].startswith("PRIVATE")


# ------------------------------------------------------------------ the day the cell is set to FALSE: what still waits for a person
def waiting_short(sid, made, **kw):
    core.store().append("Specials", [dict({"ts": core.iso(made), "id": sid, "kind": "short", "title": "A Short", "status": SH.HAND_WAITS, "made": core.iso(made), "file": "drive:f", "yt_id": "", "sec": "40", "slate": "story:x"}, **kw)]); DOOR.record(sid, "pass", {}, "d" + sid)


@pytest.mark.parametrize("hours", ["24", "0"])
def test_a_short_that_waited_for_a_person_goes_to_the_queue_at_once_the_oldest_first(monkeypatch, setting, hours):
    from whatifs import notify as NT
    for k, v in (("PAUSED", "FALSE"), ("POST_BY_HAND_ON", "TRUE"), ("POST_BY_HAND_H", hours)): setting(k, v)
    monkeypatch.setattr(SH, "_past", lambda r, now=None: False); sent = []; monkeypatch.setattr(NT, "send", lambda kind, *a, **k: sent.append(kind))
    waiting_short("SS2", NOW - H(1)); waiting_short("SS1", NOW - H(2)); both = {"SS1", "SS2"}
    assert SH._too_late(both, NOW) is None      # a person may still put it up
    setting("POST_BY_HAND_ON", "FALSE"); assert SH._too_late(both, NOW)["id"] == "SS1" and SH._too_late({"SS2"}, NOW)["id"] == "SS2" and SH._too_late(set(), NOW) is None      # only what is surely not on the channel
    assert SH.hand_cards(NOW) == 0 and sent == []      # and no card asks anybody
    setting("PAUSED", "TRUE"); assert SH._too_late(both, NOW) is None


def test_a_long_film_he_put_up_before_is_still_found_and_no_card_goes_out(monkeypatch, setting):
    setting("PAUSED", "FALSE"); setting("POST_BY_HAND_ON", "FALSE"); seen = [""]
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SC1", "kind": "setfilm", "format": "comic", "title": "Title One", "status": SH.HAND_WAITS, "yt_id": "", "file": "drive:f"},
                                     {"ts": core.iso(NOW), "id": "SC2", "kind": "setfilm", "format": "comic", "title": "Title Two", "status": "HELD (its upload broke 4 times)", "yt_id": "", "file": "drive:g"}]); DOOR.record("SC2", "pass", {}, "d")
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: seen[0] if title == "Title One" else ""); monkeypatch.setattr(PUB, "yt_status", lambda v: "public")
    assert REL.by_phone(NOW + H(99)) == 0 and row("SC1")["status"] == SH.HAND_WAITS
    seen[0] = "vidHIM"; assert REL.by_phone(NOW + H(99)) == 0 and row("SC1")["status"] == "POSTED" and row("SC1")["yt_id"] == "vidHIM"
    assert row("SC2")["status"].startswith("HELD") and core.store().rows("Owner_Actions") == []
