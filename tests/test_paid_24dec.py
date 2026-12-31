"""24 Dec 2026, row 36: a film that was stopped after its pictures were paid starts again from them: only what is missing is made and counted. Stand-in makers only: no key, no network, no money."""
import json, os
import pytest
from whatifs import core, costguard as CG, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import Maker, bad, eye, first, fine, scene      # noqa: F401 - fixture
from tests import test_story_pics as TP, test_story_run as TR
from tests.test_story_run import quick, road, spoken      # noqa: F401 - fixture

pics = TP.road

def _asked(by, what): return [w[0] for m in by for a, want in m.asked if a == what for w in want]
def _stop(pics, eye, tmp_path, st, broken):
    """The first try: the pictures of `broken` keep a third arm, so the film is held; what was whole is kept."""
    for k in broken: eye.says(f'The scene: "{scene(st, k)}"\n', bad("arm", "a third arm"))
    by, go = pics(st)
    with pytest.raises(SP.Held): go()
    SP.save(st, "SHST", str(tmp_path / "wd")); eye.next.clear(); return by

def test_the_next_try_draws_only_what_was_not_whole(pics, eye, tmp_path):
    st = first(); own = ST.pictures(st); broken = own[1:4]; _stop(pics, eye, tmp_path, st, broken); new = tmp_path / "wd2"; new.mkdir()
    SP.back(st, str(new)); by, _go = pics(st); r = SP.make(st, [2.0] * len(ST.shots(st)), "SHS2", str(new)); drawn = set(_asked(by, "pictures"))
    assert set(broken) <= drawn and drawn - set(broken) <= {k for k in own if ST.like(st, k) in broken} and len(r["pictures"]) == len(ST.shots(st)) and all(os.path.isfile(p) for p in r["pictures"] + r["clips"])

def test_a_shot_whose_words_were_changed_is_drawn_anew_and_a_film_that_was_made_leaves_nothing(pics, eye, tmp_path):
    st = first(); own = ST.pictures(st); _stop(pics, eye, tmp_path, st, own[1:4]); k = next(k for k in own[4:] if not ST.like(st, k)); ST.shots(st)[k - 1]["start"] += ", a red balloon on the left"
    new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); got = SP.paid(st, [2.0] * len(ST.shots(st)), str(new))[0]; assert k not in got and set(got) and 1 in got
    SP.spent(st); empty = tmp_path / "wd3"; empty.mkdir(); SP.back(st, str(empty)); assert os.listdir(empty) == [] and SP.paid(st, [2.0] * len(ST.shots(st)), str(empty)) == ({}, {})

def test_a_clip_is_used_again_when_it_is_long_enough_for_the_new_voices(pics, eye, tmp_path):
    st = first(); n = len(ST.shots(st)); by, go = pics(st); go(); wd = str(tmp_path / "wd"); SP.save(st, "SHST", wd); new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); clips = SP.paid(st, [2.1] * n, str(new))[1]
    free = [k for k in range(1, n + 1) if not ST.shots(st)[k - 1].get("reverse") and not ST.turned(st, k)]; assert sorted(clips) == free and SP.paid(st, [3.0] * n, str(new))[1] == {}
    by, _go = pics(st); r = SP.make(st, [2.1] * n, "SHS2", str(new)); assert not _asked(by, "pictures") and not set(_asked(by, "clips")) & set(free) and all(os.path.isfile(p) for p in r["clips"])

def test_the_first_picture_of_the_earlier_try_is_shown_again_and_not_bought_again(pics, eye, tmp_path, monkeypatch):
    from whatifs import stranger as STRG
    monkeypatch.setattr(STRG, "first", lambda path, st, ep: {"status": "pass", "why": ""}); st = first(); wd = str(tmp_path / "wd"); by, _go = pics(st); SP.frame_zero(st, "SHST", wd); assert _asked(by, "pictures") == [1]
    _stop(pics, eye, tmp_path, st, ST.pictures(st)[1:4]); new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); by, _go = pics(st); same, said = SP.frame_zero(st, "SHS2", str(new)); assert _asked(by, "pictures") == [] and same is st and said["status"] == "pass"

def test_a_first_picture_that_no_archive_brought_is_drawn_anew(pics, eye, tmp_path, monkeypatch):
    from whatifs import stranger as STRG
    monkeypatch.setattr(STRG, "first", lambda path, st, ep: {"status": "pass", "why": ""}); st = first(); by, _go = pics(st)
    for _k in (1, 2): SP.frame_zero(st, "SHST", str(tmp_path / "wd"))
    assert _asked(by, "pictures") == [1, 1]

def test_what_is_there_is_not_counted_again(setting):
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_PROOF", "")      # every picture is bought
    st = first(); pl = STR.plan(st, spoken(st)); key = lambda shots: {x["key"]: x["inr"] for x in CG.lines("short", fmt="D", shots=shots, seconds=48)}; full = key(pl["shots"])
    for s in pl["shots"]: s["had"] = ["picture", "clip"]
    none = key(pl["shots"]); assert none["pictures"] < full["pictures"] / 4 and none["hero_clips"] == 0 < full["hero_clips"] and {k: x for k, x in none.items() if k not in ("pictures", "hero_clips", "story_looks")} == {k: x for k, x in full.items() if k not in ("pictures", "hero_clips", "story_looks")}

def test_the_road_keeps_what_was_paid_and_the_same_story_goes_on_from_it(quick, monkeypatch):
    kept, back, gone = [], [], []; make = SP.make; monkeypatch.setattr(SP, "save", lambda st, ep, wd, **k: kept.append(ST._name(st, ep))); monkeypatch.setattr(SP, "back", lambda st, wd: back.append(ST._name(st, ""))); monkeypatch.setattr(SP, "spent", lambda st: gone.append(ST._name(st, "")))
    name = first()["id"]; monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(SP.Spoilt("shot 3: a third arm"))); assert TR.go()["ok"] is False and kept == [name]
    monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(OSError("the line broke"))); monkeypatch.setattr(ST, "FIRST_TRIES", 9); TR.go(now=TR.NOW + TR.H(24)); assert kept == [name] * 2
    monkeypatch.setattr(SP, "make", make); r = TR.go(now=TR.NOW + TR.H(48)); assert r["ok"] and back == [name] * 3 and gone == [name] and kept == [name] * 2

def test_a_new_story_whose_pictures_are_paid_waits_on_the_shelf_and_goes_first(road, tmp_path):
    st = dict(first(1), title="What If The Rain Knew Your Name?"); st.pop("id"); other = dict(first(2), title="What If Stairs Could Talk?"); other.pop("id"); ST.keep(other, "", kind="ahead"); wd = tmp_path / "w"; wd.mkdir()
    TP._pic(wd / "a.png"); (wd / "paid.json").write_text(json.dumps({"pictures": {"2": [str(wd / "a.png"), fine(), "x"]}, "clips": {}})); ST.keep(st, "SHX"); SP.save(st, "SHX", str(wd)); assert [x["id"] for x in ST.shelf()] == ["what-if-the-rain-knew-your-name", "what-if-stairs-could-talk"]
    SP.save(ST.shelf()[0], "SHY", str(wd)); assert len(ST.shelf()) == 2 and len(ST.rows("paid")) == 1

# ------------------------------------------------------------------ 24 Dec: a film that stops between its first picture and the others (its voice, the money, the time) paid for the first picture twice
def test_a_first_picture_that_was_understood_is_kept_alone_and_not_drawn_again(pics, eye, tmp_path, monkeypatch):
    from whatifs import stranger as STRG
    monkeypatch.setattr(STRG, "first", lambda path, st, ep: {"status": "pass", "why": ""}); st = first(); wd = str(tmp_path / "wd"); by, _go = pics(st); SP.frame_zero(st, "SHST", wd); assert _asked(by, "pictures") == [1]
    SP.save(st, "SHST", wd, shelf=False); new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); by, _go = pics(st); r = SP.make(st, [2.0] * len(ST.shots(st)), "SHST", str(new)); asked = _asked(by, "pictures")
    assert 1 not in asked and set(asked) == set(ST.pictures(st)) - {1} and os.path.isfile(r["pictures"][0])

def test_nothing_is_kept_where_nothing_was_drawn(pics, tmp_path):
    wd = tmp_path / "wd"; wd.mkdir(); SP.save(first(), "SHST", str(wd), shelf=False); assert ST.rows("paid") == []

def test_a_story_that_waits_for_its_voice_is_not_laid_onto_the_shelf_too(road, tmp_path):
    st = dict(first(1), title="What If The Rain Knew Your Name?"); st.pop("id"); ST.keep(st, "SHX"); wd = tmp_path / "w"; wd.mkdir(); TP._pic(wd / "first.png"); (wd / f"{SP.FIRST}.json").write_text("{}"); os.replace(wd / "first.png", wd / f"{SP.FIRST}.png")
    SP.save(st, "SHX", str(wd), shelf=False); assert ST.shelf() == [] and len(ST.rows("paid")) == 1

@pytest.mark.parametrize("stop", ["voice", "money"])
def test_the_road_keeps_the_first_picture_when_it_stops_before_the_others(quick, monkeypatch, stop):
    from whatifs import storyvoice as SV, voice as VO
    kept = []; monkeypatch.setattr(SP, "save", lambda st, ep, wd, shelf=True: kept.append((ST._name(st, ep), shelf)))
    if stop == "voice": monkeypatch.setattr(SV, "speak", lambda *a, **k: (_ for _ in ()).throw(VO.NewVoiceOnce("busy")))
    else:
        real, n = STR._pays, []; monkeypatch.setattr(STR, "_pays", lambda ep, est, now: (n.append(est), real(ep, est, now) if len(n) == 1 else (False, "the month is full"))[1]); most = SH.est_inr; monkeypatch.setattr(SH, "est_inr", lambda f, pl=None, **k: most(f, pl, **k) + (500 if pl else 0))
    TR.go(); assert kept == [(first()["id"], stop == "money")]      # its voice waits: its draft holds the story; the money or the time said no: a new story goes onto the shelf, else what it paid for is never found again

# ------------------------------------------------------------------ 24 Dec: one look that got no answer stopped the film and forgot the good clips of the same order: the next try bought them again (one story: six clips, Rs 143)
@pytest.mark.parametrize("silence", [{}, OSError("the line broke")], ids=["no answer", "a broken line"])
def test_a_look_that_gets_no_answer_costs_none_of_the_other_clips_of_its_order(pics, eye, tmp_path, monkeypatch, silence):
    from whatifs import models as M
    st = first(); n = len(ST.shots(st)); k = ST.filmed(st)[0]; mark = ST.seen(ST.shots(st)[k - 1]).replace('"', "'"); look = M.ask_vision
    def out(system, prompt, images, **kw):
        if "faults in one clip" not in prompt or mark not in prompt: return look(system, prompt, images, **kw)
        if isinstance(silence, Exception): raise silence
        return silence
    monkeypatch.setattr(M, "ask_vision", out); by, go = pics(st)
    with pytest.raises(Exception): go()
    bought = set(_asked(by, "clips")); assert len(bought) > 2; SP.save(st, "SHST", str(tmp_path / "wd")); monkeypatch.setattr(M, "ask_vision", look)
    new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); by, _go = pics(st); r = SP.make(st, [2.0] * n, "SHS2", str(new)); again = set(_asked(by, "clips"))
    assert k in again and again & bought <= {j for j in bought if ST.seen(ST.shots(st)[j - 1]).replace('"', "'") == mark} and all(os.path.isfile(p) for p in r["clips"])

@pytest.mark.parametrize("how", ["broken", "gone", "no answer", "no list in it"])
def test_an_archive_that_cannot_be_read_ends_the_run_before_anything_is_paid(quick, monkeypatch, how):
    """What was paid is not bought a second time because Drive has a bad minute: that start ends like any other stop from outside (after two of them the other stories go first)."""
    from whatifs import publish as PUB
    name = first()["id"]; quick.clear(); core.store().append(ST.TAB, [{"ts": core.iso(TR.NOW), "kind": SP.PAID, "id": f"{name}|{SP.PAID}", "short_id": "SHOLD_paid.zip", "note": "kept", "json": "{}"}])
    if how == "broken": open(os.path.join(PUB._fake_drive(), "SHOLD_paid.zip"), "wb").write(b"half an archive")
    if how == "no list in it":
        import zipfile
        with zipfile.ZipFile(os.path.join(PUB._fake_drive(), "SHOLD_paid.zip"), "w") as z: z.writestr("paid_1.png", b"x")
    if how == "no answer": monkeypatch.setattr(PUB, "drive_download", lambda fid, path: (_ for _ in ()).throw(OSError("503")))
    r = TR.go(); assert r["ok"] is False and r["skipped"] == "paid_unread" and [k for k, _x in quick] == ["story"]
    row = TR._shorts()[0]; assert row["status"].startswith("FAILED (") and not SH.story_no(row) and next(x for x in ST.rows(SP.PAID))["short_id"] == "SHOLD_paid.zip"
    core.store().update(ST.TAB, "id", f"{name}|{SP.PAID}", {"short_id": ""}); quick.clear(); assert TR.go(now=TR.NOW + TR.H(24))["ok"] and "pictures" in [k for k, _x in quick]

def test_a_list_that_lies_there_from_another_archive_makes_no_archive_readable(tmp_path):
    """25 Dec 2026: the list of an earlier archive in the same folder was read for the list of the one that has none, so its paid pictures would have been bought again."""
    import zipfile
    from whatifs import publish as PUB
    for n, what in (("SHLIST_paid.zip", {}), ("SHLIST2_paid.zip", {SP.BACK: '{"pictures": {}, "clips": {}}'})):
        with zipfile.ZipFile(os.path.join(PUB._fake_drive(), n), "w") as z: [z.writestr(k, v) for k, v in {"paid_1.png": "x", **what}.items()]
    (tmp_path / SP.BACK).write_text('{"pictures": {}, "clips": {}}'); assert SP._unpacked("SHLIST_paid.zip", str(tmp_path)) is False and not (tmp_path / "paid_1.png").exists() and SP._unpacked("SHLIST2_paid.zip", str(tmp_path)) is True

@pytest.mark.parametrize("turn", [1, 2])
def test_no_test_finds_the_list_another_one_left_in_a_film_s_folder(turn):
    """A film's id is a minute long: two tests of one minute, or of one fixed clock, share its folder. The first turn leaves a list there, the second must not see it."""
    p = os.path.join(core.WORK, "SHLEFT", SP.BACK); assert not os.path.exists(p); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write("{}")

def test_after_two_such_starts_another_story_is_made_and_after_five_this_one_is_passed_over(quick, monkeypatch):
    """The whole road, start after start: its archive in Drive is never to be read again."""
    st = first(); quick.clear(); core.store().append(ST.TAB, [{"ts": core.iso(TR.NOW), "kind": SP.PAID, "id": f"{st['id']}|{SP.PAID}", "short_id": "SHOLD_paid.zip", "note": "kept", "json": "{}"}])
    for i in range(2): assert ST.first(TR.NOW + TR.H(24 * 6))["id"] == st["id"] and TR.go(now=TR.NOW + TR.H(24 * i))["skipped"] == "paid_unread"
    assert ST.first(TR.NOW + TR.H(24 * 6))["id"] != st["id"]; monkeypatch.setattr(ST, "first_list", lambda: [st])      # nothing else lies ready: it is taken again
    for i in range(2, ST.MOST_TRIES): assert ST.first(TR.NOW + TR.H(24 * 6))["id"] == st["id"] and TR.go(now=TR.NOW + TR.H(24 * i))["skipped"] == "paid_unread"
    assert ST.first(TR.NOW + TR.H(24 * 6)) is None and [k for k, _x in quick if k != "story"] == []

def test_pictures_made_ahead_are_not_bought_again_when_the_archive_cannot_be_read(pics, eye, tmp_path, monkeypatch):
    st = first(); by, _go = pics(st); monkeypatch.setattr(SP, "StandIn", lambda ep, wd: by[0]); monkeypatch.setattr(SP, "back", lambda *a: False)
    assert SP.ahead(st, "SHA1", str(tmp_path / "wd")) == 0 and _asked(by, "pictures") == []

def test_a_wrong_piece_is_dropped_under_the_number_it_was_paid_for(tmp_path, monkeypatch):
    """AG11 find 7: a shot before it was left out, so the pieces lie one number later: the broken one was kept and the healthy one beside it bought again. SHOES' second run is that case."""
    monkeypatch.setattr(SP, "picture_words", lambda st, k, short=False: f"picture {k}"); monkeypatch.setattr(SP, "clip_words", lambda st, k: f"clip {k}"); monkeypatch.setattr(ST, "shots", lambda st: [{}] * 5); monkeypatch.setattr(ST, "pictures", lambda st: [1, 2, 3, 4, 5])
    was = lambda what, now: {str(n): [f"{what}{n}", "", f"{what} {k}", 5.0][: 4 if what == "clip" else 3] for n, k in now.items()}; now = {1: 1, 2: 2, 3: 3, 5: 4, 6: 5}      # the paid number: today's
    put = lambda: (tmp_path / SP.BACK).write_text(json.dumps({"pictures": was("picture", now), "clips": was("clip", now)})); left = lambda: {w: sorted(map(int, json.loads((tmp_path / SP.BACK).read_text())[w])) for w in ("pictures", "clips")}
    put(); SP._dropped({}, {("clip", 5): "x"}, str(tmp_path)); assert left() == {"pictures": [1, 2, 3, 5, 6], "clips": [1, 2, 3, 5]}
    put(); SP._dropped({}, {("clip", 4): "x", ("picture", 5): "y", ("clip", 2): "z"}, str(tmp_path)); assert left() == {"pictures": [1, 2, 3, 5], "clips": [1, 3, 6]}
