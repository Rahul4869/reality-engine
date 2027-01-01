"""READ3 part A: the proven faults 1, 2, 3, 10, 11 and the second list, each through its real function. Offline."""
import datetime as dt, json, os

import pytest

from whatifs import comicfilm as CF, core, costguard as CG, postlist as PL, publicdoor as DOOR, publish as PUB, release as REL, setfilm as SF, shown as SHOWN, wholefilm as WF
from whatifs.org import finance as FIN

H = lambda n: dt.timedelta(hours=n)


# ------------------------------------------------------------------ 1. a restated cost row is counted once, in its own month
def _row(cid, inr, ts, provider="google"):
    core.store().append("Cost_Log", [{"ts": core.iso(ts), "cid": cid, "provider": provider, "item": "gemini_flash", "inr": inr, "usd": round(inr / core.S("USD_INR", float), 6)}])


def _restate(cid, inr): assert core.cost_restate(cid, inr / core.S("USD_INR", float))


def test_a_row_restated_in_a_fresh_process_is_counted_once():
    _row("C1", 100.0, core.now_utc()); core._base["v"] = None; core._session.clear()
    _restate("C1", 40.0)
    assert core.month_spend("google") == pytest.approx(40.0)


def test_a_row_of_last_month_moves_nothing_of_this_month():
    _row("C2", 100.0, core.now_utc() - dt.timedelta(days=40)); _row("C3", 10.0, core.now_utc())
    assert core.month_spend("google") == pytest.approx(10.0)      # the month is read
    _restate("C2", 40.0)
    assert core.month_spend("google") == pytest.approx(10.0)


def test_a_row_of_this_month_read_before_is_moved_by_its_difference():
    _row("C4", 100.0, core.now_utc()); assert core.month_spend("google") == pytest.approx(100.0)
    _restate("C4", 40.0); assert core.month_spend("google") == pytest.approx(40.0)


# ------------------------------------------------------------------ 2. the post list expects what release and seo really write
LONG = {"id": "LF1", "kind": SF.KIND, "format": "comic", "title": "What if your kettle could fly?", "status": "POSTED", "yt_id": "vidLF1", "ts": core.iso(core.now_utc() - H(48))}
SHORT = {"id": "SH1", "kind": "short", "title": "A kettle", "status": "POSTED", "yt_id": "vidSH1", "turns": "story_scene_of=LF1;story_scene=1", "script": "", "ts": core.iso(core.now_utc())}


@pytest.fixture
def yt(monkeypatch):
    box = {"set": [], "read": {"ai": False, "description": ""}}
    monkeypatch.setattr(WF, "finish", lambda vid, want, srt: {k: [PL.KEPT, "was there"] for k in ("title", "description", "cover", "captions", "playlist", "kids")})
    monkeypatch.setattr(PUB, "yt_read", lambda vid: dict(box["read"]))
    monkeypatch.setattr(PUB, "yt_set_label", lambda vid, on=True: box["set"].append((vid, on)) or True)
    core.store().append("Specials", [dict(LONG), dict(SHORT)])
    return box


def test_a_drawn_film_that_says_no_ai_is_whole_and_no_label_is_set(yt):
    rc = PL.youtube(dict(LONG), "vidLF1", "yt_long")
    assert rc["ai"][0] == PL.KEPT and yt["set"] == []


def test_a_label_youtube_set_itself_is_left_and_no_drift_is_told(yt):
    yt["read"]["ai"] = True      # job 124 (4): our answer stays no, YouTube's own label is not fought
    assert PL.youtube(dict(LONG), "vidLF1", "yt_long")["ai"][0] == PL.KEPT and yt["set"] == []


def test_the_short_names_its_film_by_the_line_seo_writes_on_youtube(yt, monkeypatch):
    monkeypatch.setattr(SHOWN, "long_films", lambda now=None: [(dict(LONG), core.now_utc() - H(24))])
    from whatifs import seo as SEO
    yt["read"]["description"] = "a hook\n" + SEO.named_line(LONG["title"])
    assert PL.youtube(dict(SHORT), "vidSH1", "yt_short")["film_link"] == [PL.KEPT, "in its description"]


def test_a_facebook_reel_names_its_film_by_film_line(monkeypatch):
    core.store().append("Specials", [dict(LONG), dict(SHORT, fb="fb1")])
    monkeypatch.setattr(PUB, "fb_read", lambda pid: {"description": f"A kettle\nThe full film is on YouTube: {LONG['title']}\n#whatif"})
    assert PL.meta(dict(SHORT), "fb1", "fb_reel")["film_link"][0] == PL.KEPT


# ------------------------------------------------------------------ 3. the film on the Facebook page
@pytest.fixture
def fb(monkeypatch, tmp_path):
    box = {"sent": [], "asked": []}
    def video(path, title, description, cover=None, ref=None, before=None):
        box["sent"].append((ref, path)); return "FBV_" + str(ref)
    monkeypatch.setattr(PUB, "fb_video", video); monkeypatch.setattr(PUB, "fb_page_videos", lambda: []); monkeypatch.setattr(PUB, "fb_read", lambda vid: {"permalink": ""})
    monkeypatch.setattr(REL, "_fb_blocked", lambda now: ""); monkeypatch.setattr(REL, "_fb_film_cover", lambda row, wd: None)
    for k, (fid, hours) in enumerate((("LFOLD", 60), ("LFNEW", 40))):
        f = tmp_path / f"{fid}.mp4"; f.write_bytes(fid.encode())
        core.store().append("Specials", [dict(LONG, id=fid, yt_id="vid" + fid, title=f"Film {k}", file=str(f), ts=core.iso(core.now_utc() - H(hours)))])
    box["path"] = {fid: str(tmp_path / f"{fid}.mp4") for fid in ("LFOLD", "LFNEW")}
    monkeypatch.setattr(SHOWN, "long_films", lambda now=None: [(r, core.parse_iso(r["ts"])) for r in core.store().rows("Specials") if r.get("kind") == SF.KIND])
    return box


def test_one_film_the_door_holds_never_holds_the_newer_one(fb):
    DOOR.record("LFNEW", "pass", {}, REL.sha(fb["path"]["LFNEW"]))      # LFOLD has no verdict at all
    got = REL.fb_film()
    assert got.get("ok") and fb["sent"] == [("LFNEW", fb["path"]["LFNEW"])]


def test_a_file_that_could_not_be_fetched_uses_no_try_and_sends_nothing(fb, monkeypatch):
    for fid in ("LFOLD", "LFNEW"): DOOR.record(fid, "pass", {}, REL.sha(fb["path"][fid])); DOOR.record_sent(fid, REL.sha(fb["path"][fid]), "vid" + fid)      # its cut went to YouTube: the door knows it
    monkeypatch.setattr(REL, "_fb_film_file", lambda row, wd: (_ for _ in ()).throw(OSError("a moment")))
    REL.fb_film()
    assert fb["sent"] == [] and not any(int(r.get("tries") or 0) for r in REL.records("LFOLD") if r.get("kind") == "film")


def test_a_film_entered_by_hand_gets_the_verdict_of_what_was_checked(monkeypatch, tmp_path):
    from whatifs import handfilm as HF
    src = os.path.join(PUB._fake_drive(), "handfilm_test.mp4")
    with open(src, "wb") as f: f.write(b"the film as the desk made it")
    core.store().append("Specials", [dict(LONG, id="SCHAND", file="drive:handfilm_test.mp4")])
    HF._passed("SCHAND")
    v, digest = DOOR.verdict("SCHAND"); assert v == "pass" and digest == REL.sha(src)
    road = next(k for k, v in DOOR.ROADS.items() if v == "the whole film on the Facebook page")
    assert DOOR.may_go_public("SCHAND", road, src, "fbfilm") == (True, "pass")
    os.remove(src)


# ------------------------------------------------------------------ 10. his own idea before a season's
def _idea(iid, age_h, **d):
    core.store().append("Stories", [{"ts": core.iso(core.now_utc() - H(age_h)), "kind": CF.IDEA, "id": iid, "json": json.dumps(dict({"title": iid, "wish": "a kettle that flies", "state": "waiting"}, **d))}])


def test_the_owners_idea_goes_before_a_seasons_and_the_season_before_the_others():
    _idea("plain", 9); _idea("season", 8, first=True, wave="a wish", fixed="spring"); _idea("his", 7, source="owner"); _idea("hit", 6, first=True)
    assert [r["id"] for r, _d in CF.ideas()] == ["hit", "his", "season", "plain"]


# ------------------------------------------------------------------ 11. a row written twice under one cid is counted once
def test_finance_and_costguard_count_a_row_twice_written_once():
    for _ in (1, 2): core.store().append("Cost_Log", [{"ts": core.iso(core.now_utc()), "cid": "DUP1", "provider": "anthropic", "item": "claude_opus", "inr": 50.0, "usd": 0.42}])
    FIN.forget()
    assert len([r for r in FIN._cost_rows() if r.get("cid") == "DUP1"]) == 1
    core.store().append("Cost_Log", [{"ts": core.iso(core.now_utc()), "cid": "DUP2", "provider": "google", "item": "whatsapp", "inr": 3.0}] * 2)
    assert CG.overhead_month() == pytest.approx(3.0)      # one of costguard's sums, read through core.cost_rows


# ------------------------------------------------------------------ the second list
def test_the_film_text_for_the_page_carries_no_link_in_its_question(monkeypatch):
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"description": "a line\nhttps://youtu.be/abc"})
    text = REL._fb_film_text(dict(LONG, premise="What if your kettle could fly? https://youtu.be/xyz12345678 see www.example.com"))
    assert "http" not in text and "www." not in text and text.startswith("What if your kettle could fly?")


def test_daytwo_keeps_a_good_title_that_youtube_did_not_take_for_a_passing_fault(monkeypatch):
    from whatifs import daytwo as D2
    monkeypatch.setattr(D2, "_in_two_parts", lambda fid, vid: False); monkeypatch.setattr(D2, "_second_title", lambda row, cc, old, tried: "A better title for it")
    monkeypatch.setattr(D2, "_apply", lambda fid, vid, **k: False)      # a 503: TITLE_ANSWER stays no refusal
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"title": "The old title", "privacy": "public"})
    rec = {}
    for _ in range(D2.TITLE_MISSES - 1):
        _done, rec = D2._change("LF1", "vidLF1", {"title": "The old title"}, {}, rec, "title", "door", {}, 2, core.now_utc())
        assert "A better title for it" not in (rec.get("refused") or [])
    _done, rec = D2._change("LF1", "vidLF1", {"title": "The old title"}, {}, rec, "title", "door", {}, 2, core.now_utc())
    assert rec.get("refused") == ["A better title for it"]      # never tried for ever


def test_a_new_first_cover_carries_its_own_words_on_the_films_row(monkeypatch, tmp_path):
    from whatifs import besidehit as BH, clickrules as CK, loudcover as LC
    covers = []
    for n in (1, 2, 3):
        f = tmp_path / f"c{n}.jpg"; f.write_bytes(b"x%d" % n); covers.append(str(f))
    CK.note("LF1", loud_covers=[{"moment": "a"}, {"moment": "b"}], loud_chosen=[1, 2], order={"a": {"words": "OLD FIRST"}, "b": {"words": "OLD SECOND"}})
    seen = lambda place: {"place": place, "happens": "", "strong": "", "shocked": ""}
    monkeypatch.setattr(BH, "shelf", lambda p, c, more=(): {"best": 0, "said": [seen(None), seen(None)], "others": [], "more": []})
    monkeypatch.setattr(LC, "_quiet_ones", lambda *a: []); monkeypatch.setattr(LC, "_take_quiet", lambda *a: {})
    monkeypatch.setattr(LC, "_again_once", lambda p, script, wd, chosen: {"path": covers[2], "n": 3, "idea": {"word": "NEW", "moment": "m"}})
    monkeypatch.setattr(LC, "_resize_under", lambda src, dst: src); monkeypatch.setattr(BH, "_may_pay", lambda *a: True)
    monkeypatch.setattr(BH, "shelf_look", lambda p, c, others: [seen(0), seen(None), seen(None)]); monkeypatch.setattr(LC, "_may_lead", lambda row, said: True)
    monkeypatch.setattr(LC, "third", lambda wd: True)
    LC.shelved({"id": "LF1"}, {}, str(tmp_path), covers[:2])
    assert CK.row("LF1")["order"] == {"a": {"words": "NEW"}, "b": {"words": "OLD FIRST"}}


def test_the_wave_look_is_paid_once_a_day_when_its_answer_cannot_be_read(monkeypatch):
    from whatifs import governor as G, wave as WV
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    core.store().append(WV.TAB, [{"id": "w1", "title": "What if you could fly", "wish": ""}])
    asked = []
    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""): asked.append(1); return "not json at all {"
    WV.look(core.now_utc(), ask=ask, spent=lambda ep: 0.0); WV.look(core.now_utc(), ask=ask, spent=lambda ep: 0.0)
    assert len(asked) == 1
