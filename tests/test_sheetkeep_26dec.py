"""A REFUSED CHARACTER SHEET (26 Dec 2026, run 51868404902): five new people were ordered, one was refused, the four that came were paid and lost, the film was closed for it, and nobody could read why. Fake mode, no keys, no network."""
import json, shutil
import pytest
from whatifs import core, samplekinds as SK, setfilm as SF, setplan as SPL, storypics as PICS
from tests.test_alonelong_25dec import job, one, paper      # noqa: F401 - fixtures
from tests.test_set_film import made      # noqa: F401 - fixture
from tests.test_story_run import road      # noqa: F401 - fixture

@pytest.fixture
def leaf(road):
    """The paper of the other tests with one more person nobody has a sheet of."""
    r = paper(); f = json.loads(json.dumps(r["figures"][0])); f.update(id="OTTO", who="the lamplighter", words="The lamplighter: a tall man of forty with a red scarf and a long brown coat, a brass pole in his right hand.", voice=""); r["figures"].append(f)
    x = [x for part in r["film"]["parts"] for b in part["beats"] for x in b["shots"] if not x.get("same")][-1]; x["start"] += ", OTTO behind her"; x["figures"] = ["MIRA", "OTTO"]; return r

LOOK = "the-photo 3000 look 1,6"

def _refuses(monkeypatch, who, times):
    """The maker refuses the sheet of `who` so many times (nothing is billed), and brings everything else."""
    left = [times]; asked = []
    from whatifs import sellers as SL
    real = SL.buy
    def door(kind, text, ep, path, **k):
        key = str(path).rsplit("bought_", 1)[-1].rsplit("_", 1)[0]
        if kind == "pic_google":
            asked.append(key)
            if key == who and left[0] > 0: left[0] -= 1; raise RuntimeError("pic_google: Google refused the request (400) - nothing billed")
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

@pytest.mark.parametrize("body, said", [({"error": {"code": "image_prohibited_content", "message": "words of the prompt"}}, "image_prohibited_content"), ({"error": {"code": 400, "status": "INVALID_ARGUMENT", "message": "x"}}, "INVALID_ARGUMENT"), ([], ""), (None, ""), ({"error": "no"}, ""), ({"error": {"code": "a b <c>"}}, "")])
def test_the_makers_own_reason_is_kept_and_its_line_stays_as_it_was(monkeypatch, body, said):
    monkeypatch.setattr(SK, "_key", lambda who: "k"); http = type("H", (), {"post": staticmethod(lambda *a, **k: _R(body))})
    assert SK._gem({}, http) == ("failed", None, "Google refused the request (400)") and SK.reason()[0] == said and SK.reason() == ("", "")      # read once: a later no of another seller never carries it
    ok = type("H", (), {"post": staticmethod(lambda *a, **k: type("R", (), {"status_code": 200, "json": lambda self: {}})())}); SK._gem({}, ok); assert SK.reason() == ("", "")

def test_the_public_log_says_the_reason_and_never_the_makers_sentence(one, monkeypatch, tmp_path, capsys):
    one("LONG_ALONE", LOOK); new = _new(); _refuses(monkeypatch, new[0], 9); monkeypatch.setattr(SK, "reason", lambda: ("image_safety", "the prompt says a secret line")); _start(tmp_path)
    out = capsys.readouterr().out; assert "image_safety" in out and "secret line" not in out; core.flush_log(); assert "secret line" in json.dumps(core.store().rows("Run_Log"))

def test_a_film_the_old_code_closed_goes_on_when_the_desk_empties_that_cell(one, monkeypatch, tmp_path):
    """Its row says "none: nobody could draw ...": emptied by hand it is the same film, with its voices, its number and what it has spent."""
    one("LONG_ALONE", LOOK); new = _new(); _refuses(monkeypatch, new[0], 2); a = _start(tmp_path); p = SPL.alone(); SPL.end(p, "none: nobody could draw the mother"); assert SPL.alone() is None
    core.store().update("Stories", "id", p["id"], {"short_id": ""}); spoken = []; speak = SF.speak; monkeypatch.setattr(SF, "speak", lambda *x: spoken.append(1) or speak(*x)); b = _start(tmp_path); assert b["id"] == a["id"] and "the desk looks" in b["waits"] and not spoken, b
