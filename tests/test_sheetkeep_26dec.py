"""A REFUSED CHARACTER SHEET (26 Dec 2026, run 51868404902): five new people were ordered, one was refused, the four that came were paid and lost, the film was closed for it, and nobody could read why. Fake mode, no keys, no network."""
import json, shutil
import pytest
from whatifs import core, samplekinds as SK, setfilm as SF, setplan as SPL, storypics as PICS
from tests.test_alonelong_25dec import job, one, paper, steps      # noqa: F401 - fixtures
from tests.test_set_film import made      # noqa: F401 - fixture
from tests.test_story_run import road      # noqa: F401 - fixture

@pytest.fixture
def leaf(road):
    """The paper of the other tests with one more person nobody has a sheet of."""
    r = paper(); f = json.loads(json.dumps(r["figures"][0])); f.update(id="OTTO", who="the lamplighter", words="The lamplighter: a tall man of forty with a red scarf and a long brown coat, a brass pole in his right hand.", voice=""); r["figures"].append(f)
    x = [x for part in r["film"]["parts"] for b in part["beats"] for x in b["shots"] if not x.get("same")][-1]; x["start"] += ", OTTO behind her"; x["figures"] = ["MIRA", "OTTO"]; return r

LOOK = "the-photo 3000 look 1,6"

def _refuses(monkeypatch, who, times, code=""):
    """The maker refuses the sheet of `who` so many times (nothing is billed), and brings everything else."""
    left = [times]; asked = []
    from whatifs import sellers as SL
    real = SL.buy
    def door(kind, text, ep, path, **k):
        key = str(path).rsplit("bought_", 1)[-1].rsplit("_", 1)[0]
        if kind == "pic_google":
            asked.append(key)
            if key == who and left[0] > 0: left[0] -= 1; SK._SAID.why = code; raise RuntimeError("pic_google: Google refused the request (400) - nothing billed")
        return real(kind, text, ep, path, **k)
    monkeypatch.setattr(SL, "buy", door); return asked

def _new():
    kept = {c["id"]: c["words"] for c in SF.ST.cast()}; fs = SPL.alone()["film"]["script"]; on = {i for x in SF.ST.shots(fs) for i in x["figures"]}
    return [f["id"] for f in fs["figures"] if f["id"] in on and kept.get(f["id"]) != f["words"]]

def _clean(tmp_path): shutil.rmtree(tmp_path / "job1", ignore_errors=True)

def _start(tmp_path): _clean(tmp_path); return job(by_hand=True)

def test_a_refused_sheet_is_asked_once_more_in_the_same_start(one, monkeypatch, tmp_path):
    one("LONG_ALONE", LOOK); new = _new(); assert len(new) >= 2; asked = _refuses(monkeypatch, new[0], 1); r = _start(tmp_path)
    assert "the desk looks" in r["waits"], r; assert asked.count(new[0]) == 2 and all(asked.count(i) == 1 for i in new[1:])

def test_a_sheet_refused_twice_ends_no_film_and_the_others_are_not_paid_again(one, monkeypatch, tmp_path):
    one("LONG_ALONE", LOOK); new = _new(); asked = _refuses(monkeypatch, new[0], 2); a = _start(tmp_path); assert a.get("waits", "").startswith("people:") and SPL.alone() and SPL.alone()["film"]["jobs"] == 0, a
    asked.clear(); b = _start(tmp_path); assert "the desk looks" in b["waits"] and b["id"] == a["id"], b; assert asked == [new[0]], asked      # she alone

def test_it_is_told_once_and_a_job_of_the_clock_does_not_ask_every_hour(one, monkeypatch, tmp_path):
    one("LONG_ALONE", LOOK); new = _new(); _refuses(monkeypatch, new[0], 99); from whatifs import notify as NT; told = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: told.append((k.get("dedupe_key"), text)) or "id")
    _start(tmp_path); mine = [t for k, t in told if str(k).startswith("set_people|")]; assert len(mine) == 1 and "waits" in mine[0] and "given up" not in str(told); assert SF.due(SF.now_utc()) == "" or SF.parse_iso(SPL.alone()["film"]["after"])

def test_a_sheet_that_is_there_is_not_counted_as_still_to_pay(one, monkeypatch, tmp_path):
    one("LONG_ALONE", LOOK); new = _new(); p = SPL.alone(); assert SF.extra(p)["sheets"] == len(new) and SF.extra(p, {"sheets": {"who": new[1:]}})["sheets"] == 1 and SF.extra(p, {"people": {}})["sheets"] == 0

class _R:
    status_code, text = 400, ""
    def __init__(self, body): self.body = body
    def json(self):
        if self.body is None: raise ValueError("no json")
        return self.body

@pytest.mark.parametrize("body, said", [({"error": {"code": "image_prohibited_content", "message": "words of the prompt"}}, "image_prohibited_content"), ({"error": {"code": 400, "status": "INVALID_ARGUMENT", "message": "x"}}, "invalid_argument"), ({"error": {"code": "IMAGE_SAFETY"}}, "image_safety"), ([], ""), (None, ""), ({"error": "no"}, ""), ({"error": {"code": "a b <c>"}}, "")])
def test_the_makers_own_reason_is_kept_and_its_line_stays_as_it_was(monkeypatch, body, said):
    monkeypatch.setattr(SK, "_key", lambda who: "k"); http = type("H", (), {"post": staticmethod(lambda *a, **k: _R(body))})
    assert SK._gem({}, http) == ("failed", None, f"declined (400): {said}" if said in SK.BLOCKED else "Google refused the request (400)") and SK.reason() == said and SK.reason() == ""      # read once: a later no of another seller never carries it
    ok = type("H", (), {"post": staticmethod(lambda *a, **k: type("R", (), {"status_code": 200, "json": lambda self: {}})())}); SK._gem({}, ok); assert SK.reason() == ""

def test_the_log_and_the_card_say_the_makers_code_word_and_words_it_refuses_are_not_sent_again(one, monkeypatch, tmp_path, capsys):
    """Google's own page: "When you receive one of these codes, modify your input": the same words once more are a wasted start."""
    from whatifs import notify as NT
    one("LONG_ALONE", LOOK); new = _new(); asked = _refuses(monkeypatch, new[0], 9, "image_recitation"); told = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: told.append(text) or "id"); r = _start(tmp_path)
    assert asked.count(new[0]) == 1 and "image_recitation" in r["waits"] and any("image_recitation" in t for t in told) and "image_recitation" in capsys.readouterr().out

def _all_pictures(monkeypatch, bad):
    monkeypatch.setattr(PICS, "look", lambda f, fs, k, *a, **q: {"faults": [("arm", "a third arm")], "appeal": 2.0, "draw": "two arms"} if k in bad else {"faults": [], "appeal": 7.0, "draw": ""})

def test_a_must_picture_nobody_could_make_waits_and_the_others_of_its_batch_are_kept(one, steps, monkeypatch, tmp_path):
    """Before: the film was closed for it, and the whole batch round it was paid and lost."""
    one("LONG_ALONE", "the-photo 3000"); _all_pictures(monkeypatch, {1}); a = _start(tmp_path); p = SPL.alone(); assert a.get("waits", "").startswith("pictures:") and "shot 1" in a["waits"] and p and p["film"]["jobs"] == 0, a
    drew = {k for kind, k in steps if kind == "pic_google_wide"}; assert len(drew) > 1; steps.clear(); _all_pictures(monkeypatch, set()); b = _start(tmp_path)
    assert b["ok"] and b["id"] == a["id"] and [k for kind, k in steps if kind == "pic_google_wide"] == [1], (b, steps)

def test_a_clip_with_a_fault_waits_too_and_the_whole_ones_are_kept(one, steps, monkeypatch, tmp_path):
    one("LONG_ALONE", "the-photo 3000"); clips = SPL.clips(SPL.alone()["film"]["script"]); assert len(clips) > 1; good = {"faults": [], "appeal": 7.0, "draw": ""}
    monkeypatch.setattr(PICS, "look", lambda f, fs, k, *a, **q: {"faults": [("arm", "a third arm")], "appeal": 2.0, "draw": "two arms"} if k == clips[0] and str(f).endswith(".mp4") else good); a = _start(tmp_path)
    assert a.get("waits", "").startswith("clips:") and SPL.alone(), a; steps.clear(); monkeypatch.setattr(PICS, "look", lambda *a, **q: good); b = _start(tmp_path); assert b["ok"] and {k for _, k in steps} == {clips[0]}, (b, steps)

def test_a_film_the_old_code_closed_goes_on_when_the_desk_empties_that_cell(one, monkeypatch, tmp_path):
    """Its row says "none: nobody could draw ...": emptied by hand it is the same film, with its voices, its number and what it has spent."""
    one("LONG_ALONE", LOOK); new = _new(); _refuses(monkeypatch, new[0], 2); a = _start(tmp_path); p = SPL.alone(); SPL.end(p, "none: nobody could draw the mother"); assert SPL.alone() is None
    core.store().update("Stories", "id", p["id"], {"short_id": ""}); spoken = []; speak = SF.speak; monkeypatch.setattr(SF, "speak", lambda *x: spoken.append(1) or speak(*x)); b = _start(tmp_path); assert b["id"] == a["id"] and "the desk looks" in b["waits"] and not spoken, b

def test_a_faulty_picture_of_a_long_film_gets_its_second_try(one, steps, monkeypatch, tmp_path):
    """Run 51870381754: "no second picture is bought for 5: the film has used what a bought film may cost", after Rs 33 of 976. The Short's rule (a person seen for longer than ALONE_S is a clip) counted 90 clips as still owed to a film that has 4."""
    from whatifs import storyshort as ST
    one("LONG_ALONE", LOOK); monkeypatch.setattr(ST, "ALONE_S", 0.0); fs = SPL.alone()["film"]["script"]; assert len(ST.filmed(fs)) > len(SPL.clips(fs)) + 2; seen = []
    monkeypatch.setattr(PICS, "look", lambda f, fs, k, *a, **q: seen.append(k) or ({"faults": [("arm", "a third arm")], "appeal": 2.0, "draw": "two arms"} if k == 6 and seen.count(6) == 1 else {"faults": [], "appeal": 7.0, "draw": ""})); r = _start(tmp_path)
    assert seen.count(6) == 2 and "shot 6" not in r["waits"], (r, seen)

def test_a_changed_paper_counts_as_a_whole_also_in_the_last_start(one, steps, leaf, tmp_path):
    """26 Dec 2026: the words of a place and of a person were changed while the desk looked; the last start, without "look", read the old ones again: some sixty pictures would have been ordered by them."""
    one("LONG_ALONE", LOOK); a = _start(tmp_path); was = SPL.alone(); leaf["places"][0]["words"] = "a wide beach, the fallen wheel flat on its side"; leaf["figures"][0]["words"] += ", bald"
    (tmp_path / "alone" / "the-photo.json").write_text(json.dumps(leaf), encoding="utf-8"); _start(tmp_path); one("LONG_ALONE", "the-photo 3000"); p = SPL.alone(); fs = p["film"]["script"]
    assert fs["places"][0]["words"] == "a wide beach, the fallen wheel flat on its side" and fs["figures"][0]["words"].endswith(", bald") and p["places"] == fs["places"]
    assert p["film"]["ep"] == was["film"]["ep"] == a["id"] and p["film"]["jobs"] == was["film"]["jobs"] and p["over"] == ""

def test_no_judge_takes_the_film_the_desk_looks_at_and_no_money_waits_for_one(one, steps, tmp_path):
    """It goes to nobody before the desk has seen it (setfilm._alone_may): its price held Rs 58 for looks that never come, and after his Resume the door would have paid them."""
    from whatifs import publicdoor as DOOR
    p = SPL.alone(); sec = SPL.planned(p["film"]["script"])[-1]["end"]; q = dict(p, alone=False); line = lambda x: SF.price(5, 2, sec, SF._shown(x, sec))["lines"]["judge"]
    assert line(p) == 0 and line(q) > 0
    row = {"kind": SF.KIND, "status": DOOR.NO_VERDICT, "yt_id": ""}; core.store().append("Specials", [dict(row, id="SF1", format="alone"), dict(row, id="SF2", format="set")]); assert [f[0] for f in DOOR.waiting()] == ["SF2"]

def test_a_refusal_in_a_sentence_is_said_in_our_own_word_and_never_in_its_words(monkeypatch):
    """The sentence may repeat the order's words; the reason must still be read: likeness is mended by other looks, not by asking again."""
    monkeypatch.setattr(SK, "_key", lambda who: "k"); body = {"error": {"code": 400, "status": "INVALID_ARGUMENT", "message": "THE SECRET ORDER could not be drawn due to interests of third-party content providers"}}
    s, _j, why = SK._gem({}, type("H", (), {"post": staticmethod(lambda *a, **k: _R(body))})); assert s == "failed" and SK.declined(why) and "SECRET" not in why and SK.reason() == "third-party" and "third-party" in why
