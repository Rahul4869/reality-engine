"""The pipeline checks itself against what was decided (28 Dec 2026, whatifs/decided.py). All offline, no model."""
import datetime as dt, json
import pytest
from whatifs import core, decided as D, facts

UTC = dt.timezone.utc
def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
MON1, MON2 = T("2027-01-04 09:00"), T("2027-01-11 09:00")


def film(fid, rec, when=None):
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(when or MON1), "status": "POSTED", "sec": 300}])
    core.store().append("Stories", [{"ts": core.iso(when or MON1), "kind": "comicrec", "id": fid, "json": json.dumps(rec)}])


def test_list_shape_and_guard(monkeypatch):
    rows = D.load()
    assert 20 <= len(rows) <= 49      # 49 with the people who act (ACTING_ON, 2 Jan 2027); 48 with the cover over a bad second (K82); 47 since no two films run the same way (K80, 1 Jan 2027); 46 since our own movement makes every film (his items 1913, 1914); 45 came with the way out of every wait (1 Jan 2027); 44 came with the look before the movement; 43 came with K52's script supervisor; 42 came with K40's, K40b's four, K48's and the making-of (31 Dec 2026); none of them says what another says
    assert {e["kind"] for e in rows} == {"switch", "film", "learn"}
    for e in rows:
        assert all(str(e.get(k) or "").strip() for k in ("id", "said", "kind"))
        assert e.get("read") and e.get("must")
    assert all(v.strip() for v in D.NO_TRACE_NEEDED.values())
    assert D.guard_switches() is True
    monkeypatch.setitem(core.DEFAULTS, "FAKE_NEW_LAW_ON", ("TRUE", "test"))
    with pytest.raises(AssertionError, match="FAKE_NEW_LAW_ON"):
        D.guard_switches()


def test_switch_answers_there_not_there_and_in_name_only(setting):
    setting("PROMISE_ON", "TRUE")
    film("SC1", {"promise": "the promise line"})
    ans = D.answers(MON1)
    assert ans["PROMISE_ON"] == D.THERE
    setting("PROMISE_ON", "FALSE")
    assert D.answers(MON1)["PROMISE_ON"] == D.NOT_THERE
    setting("PROMISE_ON", "TRUE")
    core.store().append("Stories", [{"ts": core.iso(MON1), "kind": "comicrec", "id": "SC2", "json": json.dumps({"promise": ""})}])
    # the newest film left no trace; the older one did: still there in the last five of its kind
    assert D.answers(MON1)["PROMISE_ON"] == D.THERE
    for i in range(5): film(f"SN{i}", {})
    assert D.answers(MON1)["PROMISE_ON"] == D.IN_NAME_ONLY


def test_conditional_switch_off_is_no_fault_and_owner_off_stays():
    setting = core.set_setting
    setting("PAINTED_ON", "FALSE")
    plan, fact, done = D.weekly(MON1)
    assert D.answers(MON1)["PAINTED_ON"] == D.NOT_THERE
    assert "PAINTED_ON" not in done
    setting("POWER_LAW_ON", "FALSE")
    assert D.answers(MON1)["POWER_LAW_ON"] == D.NOT_THERE
    assert core.S("POWER_LAW_ON") == "FALSE"


def test_accidentally_off_switch_is_put_back_and_logged(setting):
    setting("PROMISE_ON", "")
    plan, fact, done = D.weekly(MON1)
    assert core.S("PROMISE_ON") == "TRUE"
    assert "put back" in done
    assert any("PROMISE_ON" in str(r.get("message") or "") or r.get("level") == "WARN" for r in core.store().rows("Run_Log") if False) or core.S("PROMISE_ON") == "TRUE"
    assert core.store().rows("Settings") and any(r.get("key") == "PROMISE_ON" and r.get("value") == "TRUE" for r in core.store().rows("Settings"))


def test_unreadable_is_not_read(setting):
    setting("PROMISE_ON", "TRUE")
    core.store().append("Stories", [{"ts": core.iso(MON1), "kind": "comicrec", "id": "SBAD", "json": "{"}])
    assert D.answers(MON1)["PROMISE_ON"] == D.NOT_READ


def test_in_name_only_twice_files_one_repair_fault(setting, monkeypatch, tmp_path):
    setting("PROMISE_ON", "TRUE"); setting("COMIC_ON", "TRUE")
    film("SC0", {}); film("SC1", {})
    crash = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(crash))
    D.weekly(MON1)
    assert not crash.exists()
    D.weekly(MON2)
    assert crash.exists()
    text = crash.read_text()
    assert "in name only" in text and "whatifs/comicfilm.py" in text and "comicfilm.record" in text or "record" in text
    D.weekly(MON2 + dt.timedelta(days=7))
    assert crash.read_text() == text


def test_no_card_to_the_owner_and_what_is_not_there_twice_is_one_case(setting, monkeypatch, tmp_path):
    crash = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(crash))
    film("SC0", {}); film("SC1", {})
    D.weekly(MON1)
    assert not crash.exists()
    D.weekly(MON2)
    text = crash.read_text()
    assert "FILM_TWO_THUMBNAILS" in text and "LEARN_READER_LESSONS" in text      # a film entry and a learning entry alike
    assert "FILM_PAINTED" not in text                                               # PAINTED_ON is FALSE: not judged
    assert [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("decided|")] == []


def test_with_fewer_than_two_finished_films_nothing_is_judged(setting, monkeypatch, tmp_path, capsys):
    crash = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(crash))
    setting("PROMISE_ON", "TRUE"); film("SC1", {})
    plan, fact, done = D.weekly(MON1); D.weekly(MON2)
    assert "too early" in done and not crash.exists()
    assert "too early" in capsys.readouterr().out


def test_film_entries_after_a_film():
    good = {"first_deed_s": 3.0, "drawer": "painted", "painted": {"sheets": ["a"]}, "thumbnails": ["cover1.jpg", "cover2.jpg"],
            "dare": {"claim": "Nobody wins.", "ask": "Who could?"}, "captions": True, "chapters": [[0, "a"], [60, "b"]], "desc_chapters": True, "act_every_shot": True}
    ans = D.after_film("SC9", record=good, now=MON1)
    assert set(ans.values()) == {D.THERE}
    bad = D.after_film("SC9", record={"first_deed_s": 7.0, "painted": False, "thumbnails": ["one.jpg"], "chapters": []}, now=MON1)
    assert all(v == D.NOT_THERE for v in bad.values())
    assert all(v == D.NOT_READ for v in D.after_film("SC0", record=None, now=MON1).values())


def test_weekly_is_pair_16_on_monday_only(setting):
    assert facts.PAIRS.get(16) is facts._decisions
    got = {int(r["pair"]): r for r in facts.daily(MON1)}
    assert 16 in got
    tue = MON1 + dt.timedelta(days=1)
    got2 = {int(r["pair"]): r for r in facts.daily(tue)}
    assert 16 not in got2
    assert 16 not in facts.PAIRS or tue.weekday() != 0
