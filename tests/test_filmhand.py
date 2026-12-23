"""The cheaper hand (FILM_AGENT_BUILD order 8, 23 Dec 2026): the same script twice, once with each hand; the look at the joined draft stays with the dear one; the two runs side by side in numbers. All offline."""
import json, os
import pytest
import yaml
from whatifs import core, filmagent as FA, filmrun as FR, models as M
from tests.test_filmagent_api import CUT, EYE_SAYS, SCRIPT, Claude, Clock, GoodWall, Kit, NoWall, priced      # noqa: F401 (fixtures)
from tests import test_filmagent_api as API
from tests.test_filmagent_loop import DONE, JOIN, LINES, SAVE, clean
from tests.test_filmrun import HAND, ROOT, _judges, _kit, _loop, _made, _own, film, handed, opened      # noqa: F401 (fixtures)


@pytest.fixture
def open_road(setting, monkeypatch): opened(setting, monkeypatch)
def _out(p): return dict(l.split("=", 1) for l in p.read_text().splitlines())


# ------------------------------------------------------------------ which hand
def test_the_form_names_the_hand_and_the_eye_stays_with_the_dear_one(open_road, setting, monkeypatch, tmp_path):
    out = tmp_path / "o"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); got = {}
    for h in ("", "dear", "cheap"): out.write_text(""); monkeypatch.setenv("FILM_HAND", h); assert FR.main(["before", "quicksand"]) == 0; got[h] = _out(out)
    dear, cheap = M.model("opus"), M.model("sonnet"); c = {h: json.loads(g["cells"]) for h, g in got.items()}; p = {h: json.loads(g["price"]) for h, g in got.items()}
    assert dear != cheap and [c[h]["FILM_AGENT_MODEL"] for h in ("", "dear", "cheap")] == [dear, dear, cheap] and {c[h]["FILM_AGENT_EYE_MODEL"] for h in c} == {dear}
    assert p["dear"] == {dear: M.prices("opus", dear)} and p["cheap"] == {cheap: M.prices("sonnet", cheap), dear: M.prices("opus", dear)} and p["cheap"][cheap]["out"] < p["cheap"][dear]["out"]
    setting("FILM_AGENT_EYE_MODEL", cheap); out.write_text(""); assert FR.main(["before", "quicksand"]) == 0 and json.loads(_out(out)["cells"])["FILM_AGENT_EYE_MODEL"] == cheap          # a cell of its own


def test_a_hand_nobody_knows_begins_nothing(open_road, monkeypatch, capsys):
    monkeypatch.setenv("FILM_HAND", "best"); assert FR.main(["before", "quicksand"]) == 1 and "NOT BEGUN: hand." in capsys.readouterr().out


def test_the_hands_job_knows_the_price_of_both(monkeypatch, handed, film):
    row = lambda i, o: {"in": i, "out": o, "read": .1, "w5": 1.25, "w1h": 2.0}; got = {}
    monkeypatch.setenv("FILM_PRICE", json.dumps({"fake-sonnet": row(2.0, 10.0), "fake-opus": row(4.0, 20.0)})); monkeypatch.setenv("FILM_CELLS", json.dumps(dict(json.loads(HAND["FILM_CELLS"]), FILM_AGENT_MODEL="fake-sonnet", FILM_AGENT_EYE_MODEL="fake-opus")))
    def run(job, tools):
        import whatifs.filmagent as F
        got.update(p=dict(F.PRICES), hand=core.FORCED["FILM_AGENT_MODEL"], eye=core.FORCED["FILM_AGENT_EYE_MODEL"]); return _made(job, film)
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 0 and {k: v["out"] for k, v in got["p"].items()} == {"fake-sonnet": 10.0, "fake-opus": 20.0} and (got["hand"], got["eye"]) == ("fake-sonnet", "fake-opus")


# ------------------------------------------------------------------ in the loop
def _film(tmp_path, monkeypatch, cells):
    return API.film(tmp_path, [LINES, JOIN, SAVE, DONE], monkeypatch, cells=cells)

def test_the_look_at_the_draft_is_asked_of_the_eyes_model_and_counted_at_its_price(tmp_path, monkeypatch):
    r, c, _k = _film(tmp_path, monkeypatch, {"FILM_AGENT_MODEL": "fake-sonnet", "FILM_AGENT_EYE_MODEL": "fake-opus"}); clean(c); eye = [(b, u) for b, u in zip(c.bodies, c.usages) if not b.get("tools")]; hand = [(b, u) for b, u in zip(c.bodies, c.usages) if b.get("tools")]
    assert r["ok"] and r["stop"] == "finished" and {b["model"] for b, _u in eye} == {"fake-opus"} and {b["model"] for b, _u in hand} == {"fake-sonnet"} and r["model"] == "fake-sonnet"
    assert r["usd_eye"] > 0 and r["usd_eye"] == pytest.approx(sum(FA.usd_of(u, "fake-opus") for _b, u in eye), abs=1e-3) and r["usd_api"] - r["usd_eye"] == pytest.approx(sum(FA.usd_of(u, "fake-sonnet") for _b, u in hand), abs=1e-3)
    d = json.load(open(os.path.join(_k.wd, "agent_ledger.json"), encoding="utf-8")); assert d["usd_eye"] == r["usd_eye"]


def test_without_a_name_for_the_eye_it_is_the_hands_own_as_before(tmp_path, monkeypatch):
    r, c, _k = _film(tmp_path, monkeypatch, {}); assert r["ok"] and {b["model"] for b in c.bodies} == {"fake-opus"}


def test_an_eye_without_a_price_starts_no_film(tmp_path, monkeypatch): r, c, _k = _film(tmp_path, monkeypatch, {"FILM_AGENT_EYE_MODEL": "fake-nobody"}); assert r["stop"] == "no_price" and not c.bodies


# ------------------------------------------------------------------ the report of a run, two side by side
def test_clips_asked_and_clips_kept_are_counted_through_every_tool(monkeypatch, handed, film):
    """Kept = the takes of clips a piece of the saved cut comes from, whatever was drawn on them on the way."""
    import whatifs.filmtools as T
    n = [0]
    def fake(names):
        def fn(job, **a): n[0] += 1; return {"ok": True, "usd": 0.0, "files": [x.format(n=n[0]) for x in names], "note": ""}
        return fn
    for name, names in (("clips", ["takes/c{n}__pull_s1.mp4", "takes/c{n}__pull_s2.mp4", "takes/c{n}__out_s1.mp4", "takes/c{n}__out_s2.mp4"]), ("mark", ["made/m{n}.mp4"]), ("sharpen", ["takes/sh{n}.mp4"])): monkeypatch.setitem(T.TOOLS, name, dict(T.TOOLS[name], fn=fake(names)))
    def run(job, tools):
        a = tools["clips"]["fn"](job, orders=[{"name": "pull"}, {"name": "out"}], seeds=2)["files"]; m = tools["mark"]["fn"](job, file=a[0], kind="wet")["files"][0]; s = tools["sharpen"]["fn"](job, files=[m])["files"][0]
        return _made(job, film, saved={"cuts": [{"file": s}, {"file": a[2]}, {"file": a[2], "from": 1}, {"file": "made/black_1.mp4"}], "sounds": [], "captions": []})
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 0; said = json.load(open(os.path.join(core.WORK, "said.json"))); assert (said["clips_asked"], said["clips_kept"]) == (4, 2)


NUMBERS = {"calls": 41, "tokens_a_call": 38000, "usd_eye": 0.4, "looks_usd": 0.3, "clips_asked": 18, "clips_kept": 9}
def test_two_runs_on_one_script_stand_side_by_side_and_the_second_is_not_held_for_being_like_the_first(open_road, monkeypatch, film, tmp_path, capsys):
    _judges(monkeypatch); FR.door(_kit(tmp_path, film, hand="dear", api_usd=6.0, usd=3.0, **NUMBERS), "SHA1"); one = capsys.readouterr().out; r = FR.door(_kit(tmp_path, film, hand="cheap", api_usd=3.1, usd=2.5, **dict(NUMBERS, calls=55, clips_kept=7)), "SHA2"); two = capsys.readouterr().out
    assert r["gates"]["likeness"][0] == "pass" and "SIDE BY SIDE" in one and "SIDE BY SIDE" in two; t = {l.split("|")[0].strip(): [x.strip() for x in l.split("|")[1:]] for l in two[two.index("SIDE BY SIDE"):].splitlines() if "|" in l}
    assert t["hand"] == ["cheap", "dear"] and t["calls"] == ["55", "41"] and t["tokens a call"] == ["38000", "38000"] and t["USD hand"] == ["2.40", "5.30"] and t["USD eye"] == ["0.40", "0.40"] and t["USD looks at pictures"] == ["0.30", "0.30"] and t["USD machines"] == ["2.50", "3.00"] and t["minutes"] == ["70", "70"] and t["clips asked"] == ["18", "18"] and t["clips kept"] == ["7", "9"]
    assert "quicksand" not in two.lower(); s = json.loads(next(x for x in core.store().rows("Specials") if x["id"] == "SHA2")["steps"]); assert s["run"]["hand"] == "cheap" and s["run"]["clips_kept"] == 7


def test_a_film_whose_maker_left_no_numbers_says_so_and_nothing_breaks(open_road, monkeypatch, film, tmp_path, capsys):
    _judges(monkeypatch); FR.door(_kit(tmp_path, film, maker="by hand", calls=None, minutes="many", api_usd=None, usd=None), "SHA3"); t = capsys.readouterr().out; assert "SIDE BY SIDE" in t and "calls | ?" in " ".join(t.split())


# ------------------------------------------------------------------ the workflow
def test_the_form_has_the_hand_with_the_dear_one_as_it_ships():
    w = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8")); q = (w.get("on") or w[True])["workflow_dispatch"]["inputs"]["hand"]
    assert q["type"] == "choice" and q["options"] == ["dear", "cheap"] and q["default"] == "dear" and w["jobs"]["film_before"]["env"]["FILM_HAND"] == "${{ inputs.hand }}" and core.DEFAULTS["FILM_AGENT_EYE_MODEL"][0] == "" and len((w.get("on") or w[True])["workflow_dispatch"]["inputs"]) <= 10
