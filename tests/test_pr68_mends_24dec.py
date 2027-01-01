"""24 Dec 2026: what a fresh reader found in pull request 68. No film to the old channel, no buying nobody asked for, a dead key is told the same day, no new film while finished ones cannot go up. Offline stand-ins only."""
import datetime as dt, os
import pytest
from whatifs import core, drift as DR, governor as G, notify as NT, publish as PUB, release as REL, sellers as SL, seo as SEO, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST
from tests import test_story_pics as TP, test_story_run as TR
from tests.test_second_channel_key import CELL, _film, _opens, _went_up, written_down      # noqa: F401 - fixture
from tests.test_story_pics import Maker, eye, first, scene, bad      # noqa: F401 - fixture
from tests.test_story_run import NOW, H, quick, road      # noqa: F401 - fixture

@pytest.fixture
def said(monkeypatch):
    out = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: out.append((k.get("dedupe_key") or kind, text)) or "A1"); return out

@pytest.fixture
def newkey(monkeypatch): monkeypatch.setenv("G_REFRESH_YT", "new")

# ------------------------------------------------------------------ 1. the channel
def test_the_new_key_opens_the_old_channel_no_film_goes_and_he_is_told_once(monkeypatch, tmp_path, said, newkey):
    _opens(monkeypatch, "UC-one", old="UC-one"); PUB.mark_channel(); assert core.S(CELL) == ""
    for _ in range(2):
        with pytest.raises(DR.QuotaHeld): _went_up(monkeypatch, _film(tmp_path))
    assert {k for k, _t in said} == {"pipeline_stop|channel_same"} and "pick" in said[0][1] and core.S(CELL) == ""

def test_an_account_without_a_channel_sends_nothing(monkeypatch, tmp_path, said, newkey):
    _opens(monkeypatch, "UC-one", old="UC-zero"); monkeypatch.setattr(PUB, "channel_print", lambda old=False: "z" if old else "")
    with pytest.raises(DR.QuotaHeld): _went_up(monkeypatch, _film(tmp_path))
    assert [k for k, _t in said] == ["pipeline_stop|channel_none"]

@pytest.mark.parametrize("mute", ["new", "old"])
def test_while_either_key_is_silent_nothing_is_marked_and_nothing_goes(monkeypatch, tmp_path, said, newkey, mute):
    """The old key silent: the new one may open the old channel, and nobody would know."""
    _opens(monkeypatch, "UC-one", old="UC-zero"); real = PUB.channel_print; monkeypatch.setattr(PUB, "channel_print", lambda old=False: None if old == (mute == "old") else real(old))
    PUB.mark_channel(); assert core.S(CELL) == ""
    with pytest.raises(DR.QuotaHeld): _went_up(monkeypatch, _film(tmp_path))
    assert said == [] and core.S(CELL) == ""

def test_a_key_that_opens_another_channel_than_the_old_one_is_marked_by_the_first_film_itself(monkeypatch, tmp_path, said, newkey):
    core.set_setting("YT_CHANNEL_OURS", "UC-two"); _opens(monkeypatch, "UC-two", old="UC-one"); assert core.S(CELL) == "" and _went_up(monkeypatch, _film(tmp_path)) == ["FAKE_film.mp4"] and core.S(CELL) and said == []

def test_the_word_about_another_channel_names_both_cases(monkeypatch, tmp_path, said):
    _opens(monkeypatch, "UC-one"); PUB.mark_channel(); _opens(monkeypatch, "UC-two")
    with pytest.raises(PUB.WrongChannel): _went_up(monkeypatch, _film(tmp_path))
    assert "on purpose" in said[0][1] and CELL in said[0][1] and "make the YouTube key again" in said[0][1]

def test_the_page_of_another_channel_is_never_written(monkeypatch, setting):
    _opens(monkeypatch, "UC-one"); assert PUB.ours() is True                      # one key, no mark yet: as before
    PUB.mark_channel(); assert PUB.ours() is True; _opens(monkeypatch, "UC-two"); assert PUB.ours() is False; _opens(monkeypatch, "mute"); assert PUB.ours() is False
    monkeypatch.setattr(SEO, "FAKE", False, raising=False); monkeypatch.setattr(SEO.requests, "get", lambda *a, **k: pytest.fail("the page was read")); setting("PAUSED", "FALSE")
    for cell in ("CHANNEL_PAGE_ON", "CHANNEL_WORDS_ON"): setting(cell, "TRUE")
    core.store().append("Lifetime", [{"yt_id": "a", "video_key": "Ka", "kind": "short", "published": "2027-01-01T10:00:00Z", "marks": '{"2": [2.1, 5000]}', "days": "[]"}])
    assert SEO.channel_film(dt.datetime(2027, 1, 20, tzinfo=dt.timezone.utc)) is False and SEO.channel_words() is False

@pytest.mark.parametrize("err", [DR.QuotaHeld("x"), PUB.WrongChannel("x")])
def test_a_film_that_waits_for_its_channel_loses_no_try(monkeypatch, tmp_path, err):
    """release._one itself, not its text: three lost tries would throw a finished Short away."""
    monkeypatch.setitem(REL._SEND, "youtube", lambda *a, **k: (_ for _ in ()).throw(err)); _one(monkeypatch, tmp_path); r = REL.records("SH1")[0]; assert (r["state"], int(r["tries"])) == (REL.RETRY, 0) and str(r["note"]).startswith("waiting: ")
    monkeypatch.setitem(REL._SEND, "youtube", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the line broke"))); _one(monkeypatch, tmp_path); assert int(REL.records("SH1")[0]["tries"]) == 1

# ------------------------------------------------------------------ 3. a dead key
def _dead(monkeypatch, kind="yt"):
    e = core.GoogleSignInDead("invalid_grant"); e.kind = kind; monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: (_ for _ in ()).throw(e))

def test_a_dead_key_is_told_by_the_job_of_the_day_no_film_needed(monkeypatch, said, newkey):
    from whatifs import manage as MG
    core.set_setting(CELL, "0" * 16); _dead(monkeypatch); PUB.channel_check(); assert [k for k, _t in said] == ["pipeline_stop|yt_signin"]
    called = []; monkeypatch.setattr(PUB, "channel_check", lambda: called.append(1)); MG.money_check(); assert called == [1]

def test_the_job_of_the_day_says_a_wrong_channel_and_is_silent_when_all_is_well_or_nothing_was_set_up(monkeypatch, said):
    monkeypatch.setattr(PUB, "channel_print", lambda *a, **k: pytest.fail("nothing is set up: nothing to ask")); PUB.channel_check(); monkeypatch.undo()
    out = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: out.append(k.get("dedupe_key"))); _opens(monkeypatch, "UC-one"); PUB.mark_channel(); PUB.channel_check(); assert out == []
    _opens(monkeypatch, "UC-two"); PUB.channel_check(); assert out == ["pipeline_stop|wrong_channel"]

# ------------------------------------------------------------------ 4. no new film while two cannot go up
def _waits(n, note="waiting: YouTube takes no more uploads from this channel for now", ts=NOW, state=REL.RETRY):
    core.store().append(REL.TAB, [{"ts": core.iso(ts), "id": f"SHW{i}", "platform": "youtube", "kind": "short", "native_id": "", "state": state, "sent": "{}", "got": "{}", "receipts": "{}", "tries": 0, "note": note} for i in range(n)])

def test_with_two_finished_films_waiting_for_youtube_no_new_one_is_started(quick):
    _waits(2); r = TR.go(); assert r["ok"] is False and r["skipped"] == "uploads" and quick == [] and "2 finished" in r["why"]
    assert SH.cadence(NOW)[0] is False and "2 finished" in SH.cadence(NOW)[1]

def test_one_that_waits_or_two_of_long_ago_or_two_that_failed_hold_nothing(quick):
    _waits(1); _waits(2, ts=NOW - dt.timedelta(days=200)); _waits(2, note="try 1: the line broke"); _waits(2, state=REL.FAILED); assert REL.shut_out(NOW) == ["SHW0"] and TR.go()["ok"]

# ------------------------------------------------------------------ 2. the money of a film that was let in as free
@pytest.fixture
def half(monkeypatch, tmp_path, eye, setting):
    """A film let in as free: a stand-in machine that brings no more than it is told to, and the REAL bought maker before an offline seller. go(st, machine=True, **gone) -> (the machine, what was bought, make)."""
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); monkeypatch.setattr(SP, "_FILM", {})
    monkeypatch.setattr(SP, "frames", lambda path, n=5: [TP.Image.new("RGB", (9, 16), (i, i, i)) for i in range(n)]); monkeypatch.setattr(SP, "moved", lambda img, out, secs, k, fps=30: open(out, "wb").write(b"code") and out)
    buys, asked = [], []
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        buys.append(kind); n = len(buys)
        if path.endswith("png"): TP._pic(path, n)
        else: open(path, "wb").write(b"clip %d" % n)
        return path
    monkeypatch.setattr(SL, "buy", buy)
    def go(st, may=True, machine=True, ep="SHHALF", **k):
        monkeypatch.setattr(STR, "_pays", lambda ep_, est, now: asked.append(est) or (may, "Rs 90 left")); m = Maker("machine", tmp_path, **k); real = SP.StandIn(ep, str(tmp_path / "wd"))
        monkeypatch.setattr(SP, "makers", lambda ep_, wd: ([m] if machine else []) + [real]); os.makedirs(tmp_path / "wd", exist_ok=True)
        return m, lambda: SP.make(st, [2.0] * len(ST.shots(st)), ep, str(tmp_path / "wd"))
    go.buys, go.asked = buys, asked; return go

def test_a_machine_that_brings_everything_asks_no_money(half): m, go = half(first()); go(); assert half.asked == [] == half.buys

def test_before_the_first_bought_thing_the_month_is_asked_once_with_the_price_of_what_is_missing(half):
    st = first(); m, go = half(st, gone={"clips"}); go(); clips = len(ST.filmed(st)); rest = SP.rest_inr(st, {"picture": set(ST.pictures(st))}); assert len(half.asked) == 1 and half.asked[0] == pytest.approx(rest) and set(half.buys) == {"clip_heygen_768_5s"} and len(half.buys) == clips
    whole = SP.rest_inr(st); assert 0 < rest < whole and rest >= clips * 0.175 * core.S("USD_INR", float)

def test_a_no_buys_nothing_and_the_film_keeps_what_it_has(half, tmp_path, monkeypatch):
    st = first(); kept = []; monkeypatch.setattr(PUB, "drive_upload", lambda p, n, **k: kept.append(n) or ("D1", "")); m, go = half(st, may=False, gone={"clips"})
    with pytest.raises(SP.Held, match=SH.WAITS): go()
    assert half.buys == []; SP.save(st, "SHHALF", str(tmp_path / "wd")); assert kept
    import json
    d = json.load(open(tmp_path / "wd" / "paid.json")); assert {int(k) for k in d["pictures"]} == set(ST.pictures(st))

def test_the_machine_dies_among_the_pictures_and_those_it_brought_are_kept(half, tmp_path):
    import json
    st = first(); lost = ST.pictures(st)[-2:]; m, go = half(st, may=False, gone={("p", k) for k in lost})
    with pytest.raises(SP.Held, match=SH.WAITS): go()
    d = json.load(open(tmp_path / "wd" / "paid.json")); assert half.buys == [] and {int(k) for k in d["pictures"]} == set(ST.pictures(st)) - set(lost)

def test_a_film_that_is_bought_from_the_start_is_not_asked_again(half): m, go = half(first(), machine=False); go(); assert half.asked == [] and half.buys

@pytest.mark.parametrize("machine", [True, False])
def test_one_film_never_passes_the_bought_films_own_price_and_every_shot_gets_its_first_try(half, eye, machine):
    st = first(); eye.says("You look for faults", TP.fine())
    for k in ST.pictures(st) + ST.filmed(st): eye.says(f'The scene: "{scene(st, k)}"\n', bad("melted"))      # every picture has a small fault for ever: each is made a second time while the money is there
    m, go = half(st, machine=machine, gone={"pictures", "clips", "sheets"}); go(); u = core.S("USD_INR", float); from whatifs import looks as LK
    spent = sum(LK.plan_usd() * u if k == "pic_google" else 0.175 * u for k in half.buys); assert spent <= SP.rest_inr(st) + 0.01
    assert half.buys.count("clip_heygen_768_5s") >= len(ST.filmed(st)) and half.buys.count("pic_google") > len(ST.pictures(st))

def test_inside_the_trial_its_own_stop_is_asked_too(monkeypatch):
    monkeypatch.setattr(STR, "_pays", lambda *a: (True, "")); monkeypatch.setattr(SH, "_TRIAL", {"SHT"}); monkeypatch.setattr(G, "trial_left_inr", lambda making=False: 300.0)
    assert STR.rest("SHT", 299.0)[0] is True and STR.rest("SHT", 301.0)[0] is False; monkeypatch.setattr(G, "trial_left_inr", lambda making=False: None); assert STR.rest("SHX", 301.0)[0] is True

def test_a_film_that_waits_for_the_machine_loses_no_try_and_he_is_told_once_a_month(quick, monkeypatch, said):
    monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(SP.Held(f"{SH.WAITS}: Rs 600 for the rest, Rs 90 left"))); monkeypatch.setattr(SP, "save", lambda *a: None); names = []
    for i in range(4): r = TR.go(now=NOW + H(24 * i)); assert r["ok"] is False and r.get("held"); names.append(next(x["title"] for x in core.store().rows("Specials") if x["id"] == r["id"]))
    assert names == [first()["title"]] * 2 + [first(1)["title"]] * 2; mine = [k for k, _t in said if "waits" in k]; assert len(set(mine)) <= 2 and mine


def _one(monkeypatch, tmp_path):
    monkeypatch.setattr(REL, "fit", lambda *a, **k: []); rec = next(iter(REL.records("SH1")), None)
    return REL._one("youtube", {"id": "SH1", "title": "t", "kind": "short", "made": core.iso(NOW)}, _film(tmp_path), "digest", "", {}, {}, rec, NOW)
