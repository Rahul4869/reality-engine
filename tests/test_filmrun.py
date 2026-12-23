"""FILM_AGENT (23 Dec 2026), PART K: THE RUN of a film the agent makes (calibrate.yml, modes filmagent and filmdoor). The question before it, the agent's job without a posting key, the sealed way between the
jobs, the door that judges every finished film whoever made it. The loop, the machines and the judges are stand-ins, Rs 0."""
import json, os, re, subprocess, sys, types, zipfile
import pytest, yaml
from whatifs import core, felt as FELT, filmrun as FR, freemotion as FM, packaging as PK, publish as PUB, shortfacts as SF, shorts2 as SH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "as-0123456789abcdefghijkl"
LINE = "The sand cannot swallow you: it is twice as dense as you."


@pytest.fixture(autouse=True)
def _own(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "FORCED", {}); monkeypatch.setattr(core, "WORK", str(tmp_path / "work")); os.makedirs(tmp_path / "work")
    for k in FR.NOT_HIS + ("GITHUB_OUTPUT", "GITHUB_EVENT_PATH", "FILM_EP", "FILM_CELLS", "FILM_PRICE"): monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MODAL_TOKEN_ID", "ak-x" * 5); monkeypatch.setenv("MODAL_TOKEN_SECRET", KEY); monkeypatch.setenv("GITHUB_RUN_ID", "777")


def opened(setting, monkeypatch):
    setting("SCENE_FELT_OK", "TRUE"); setting("FREE_MOTION_PROOF", "2026-12-23T10:00:00Z pass USD 0.80 felt"); setting("FREE_MOTION_ON", "TRUE"); setting("BUDGET_TOTAL_INR", "20000")
    monkeypatch.setattr(SF, "look", lambda sc, t, ep, role="research": {"ok": True, "why": "", "bad": []})


@pytest.fixture
def open_road(setting, monkeypatch): opened(setting, monkeypatch)


_FILM = []          # made once a process: a test file asks for no `tmp_path_factory` (test_v12_floor)
@pytest.fixture(scope="session")
def film():
    """Four pictures of 1.5 s that move, with real cuts between them, and a sound from its first frame."""
    if _FILM: return _FILM[0]
    from tests.conftest import _TMP
    p = os.path.join(_TMP, "filmrun_a.mp4"); n = 4; look = ("color=0xF0E8D8", "color=0x203050", "color=0xE8F0F0", "color=0x902020"); box = ("0:0:iw/2:ih:0x303030", "0:0:iw:ih/2:0xF0F0D0", "iw/2:0:iw/2:ih:0x204020", "0:ih/2:iw:ih/2:0xF0F0F0")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + [x for c, d in zip(look, box) for x in ("-f", "lavfi", "-i", f"{c}:s=540x960:r=30:d=1.5,drawbox={d}:fill,noise=alls=40:allf=t,crop=500:900:x='20+18*sin(9*t)':y='20+18*cos(7*t)',scale=540:960")]
                   + ["-f", "lavfi", "-i", "sine=330:d=6", "-filter_complex", "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]", "-map", "[v]", "-map", f"{n}:a", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", p], check=True); _FILM.append(p); return p


def _kit(tmp_path, film, **k):
    """A finished film and what its maker says of it, as either road hands it to the door."""
    d = tmp_path / "kit"; d.mkdir(exist_ok=True); said = dict({"premise": "What if you step in quicksand?", "title": "What If You Step In Quicksand?", "lines": [LINE], "facts": [], "maker": "the agent", "voice": False, "api_usd": 5.5, "usd": 3.1, "calls": 41, "minutes": 70, "stop": "", "cuts": [0, 1.5, 3.0, 4.5]}, **k)
    if film: (d / "film.mp4").write_bytes(open(film, "rb").read())
    (d / "film.json").write_text(json.dumps(said)); return str(d)


# ------------------------------------------------------------------ the script
def test_the_quicksand_script_is_data_with_its_facts_read_at_a_source_and_ends_on_firm_sand():
    t = FR.topic("quicksand"); ls = [b["line"] for b in t["script"]["beats"]]
    assert t["premise"] == "What if you step in quicksand?" and 8 <= len(ls) <= 14 and all(0 < len(l.split()) <= 12 and not PK.ad_risk(l) for l in ls)
    assert len(t["facts"]) >= 4 and all(f["claim"] and f["link"].startswith("https://") and f["source"] for f in t["facts"]) and "firm sand" in t["last"].lower() and "firm sand" in ls[-1].lower()
    assert "tide" in " ".join(ls).lower() and FELT.ordeal(t["script"]) and not any(w in " ".join(ls).lower() for w in ("drown to death", "dead", "dies"))
    assert all(ord(c) < 128 for c in open(FR.TOPICS, encoding="utf-8").read())


# ------------------------------------------------------------------ before a word is paid
@pytest.mark.parametrize("case,code", [("topic", "topic"), ("lock", "his_lock"), ("proof", "machines"), ("month", "machines"), ("money", "money"), ("wrong", "facts"), ("blind", "facts")])
def test_nothing_begins_when_one_of_its_questions_is_a_no(case, code, open_road, setting, monkeypatch, capsys, tmp_path):
    out = tmp_path / "out.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); asked = []
    if case == "lock": setting("SCENE_FELT_OK", "FALSE")
    if case == "proof": setting("FREE_MOTION_PROOF", "")
    if case == "month": core.store().append(FM.TAB, [{"run": "r1", "month": FM.month(), "ep": "X", "usd": 21.5}])
    if case == "money": monkeypatch.setattr("whatifs.governor.production_room_inr", lambda: 900.0)
    if case in ("wrong", "blind"): monkeypatch.setattr(SF, "look", lambda *a, **k: asked.append(1) or {"ok": False if case == "wrong" else None, "why": "the claim " + LINE, "bad": []})
    else: monkeypatch.setattr(SF, "look", lambda *a, **k: pytest.fail("a look was paid"))
    assert FR.main(["before", "nowhere" if case == "topic" else "quicksand"]) == 1; said = capsys.readouterr().out
    assert f"NOT BEGUN: {code}" in said and "swallow" not in said and "go=false" in out.read_text()


def test_the_question_before_it_hands_on_only_names_and_numbers(open_road, setting, monkeypatch, tmp_path):
    """The agent's job has no Sheet: what his Sheet says of the stops, and which model is the newest at what price, travels as names and numbers."""
    out = tmp_path / "out.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); setting("FILM_AGENT_API_USD", "7.5"); setting("FREE_MOTION_USD_MONTH", "22"); setting("FILM_AGENT_CALLS", "55")
    assert FR.main(["before", "quicksand"]) == 0; got = dict(l.split("=", 1) for l in out.read_text().splitlines()); assert set(got) == {"go", "ep", "cells", "price", "models"} and got["go"] == "true" and got["ep"].startswith("SHA")
    from whatifs import models as M
    c, p = json.loads(got["cells"]), json.loads(got["price"]); assert set(c) == set(FR.HANDED) and (c["FILM_AGENT_API_USD"], c["FREE_MOTION_USD_MONTH"], c["FILM_AGENT_CALLS"], c["FILM_AGENT_MODEL"]) == ("7.5", "22", "55", M.model("opus")) and p == {M.model("opus"): M.prices("opus")}
    assert json.loads(got["models"]) == {f: M.model(f) for f in M.CLAUDE_FAMILIES} and len(json.loads(got["models"])["sonnet"]) > 3          # the looks at pictures are asked of these too: with no list the first look would have to find one
    setting("FILM_AGENT_MODEL", "fake-sonnet"); out.write_text(""); assert FR.main(["before", "quicksand"]) == 0; got = dict(l.split("=", 1) for l in out.read_text().splitlines()); assert json.loads(got["cells"])["FILM_AGENT_MODEL"] == "fake-sonnet" and json.loads(got["price"]) == {M.model("sonnet"): M.prices("sonnet"), M.model("opus"): M.prices("opus")}          # his own choice


def test_what_the_questions_cost_is_in_the_book_when_they_end(open_road, monkeypatch):
    monkeypatch.setattr(SF, "look", lambda sc, t, ep, role="research": (core.cost("research", "google", 1, 0.02, episode=ep), {"ok": True, "why": "", "bad": []})[1]); assert FR.main(["before", "quicksand"]) == 0
    assert [float(r["inr"]) for r in core.store().rows("Cost_Log") if str(r["episode_id"]).startswith("SHA")] == [round(0.02 * core.S("USD_INR", float), 2)]


def test_a_look_that_found_no_source_is_asked_once_of_the_other_makers_search(open_road, monkeypatch):
    asked = []; monkeypatch.setattr(SF, "look", lambda sc, t, ep, role="research": asked.append(role) or {"ok": None if role == "research" else True, "why": "blind", "bad": []})
    assert FR.main(["before", "quicksand"]) == 0 and asked == ["research", SF.SECOND]; from whatifs import costguard as CG; assert {l["key"]: l["n"] for l in CG.lines("film")}["facts_second"] == 2
    asked.clear(); monkeypatch.setattr(SF, "look", lambda sc, t, ep, role="research": asked.append(role) or {"ok": False, "why": "wrong", "bad": []}); assert FR.main(["before", "quicksand"]) == 1 and asked == ["research"]          # a no is a no: nobody else is asked


# ------------------------------------------------------------------ the agent's job
def _loop(monkeypatch, run):
    """A loop of the shape of the real one: run(job, tools) and what it returns (whatifs/filmagent.py)."""
    import whatifs
    m = types.ModuleType("whatifs.filmagent"); m.run = run; m.PRICES = {}; monkeypatch.setitem(sys.modules, "whatifs.filmagent", m); monkeypatch.setattr(whatifs, "filmagent", m, raising=False)


@pytest.mark.parametrize("key", ["SHEET_ID", "G_REFRESH", "G_REFRESH_DRIVE", "WA_TOKEN", "GH_TOKEN", "FAL_KEY", "META_PAGE_KEY"])
def test_the_agent_is_not_started_where_a_key_that_posts_tells_or_buys_lies_about(monkeypatch, capsys, key):
    _loop(monkeypatch, lambda job, tools: pytest.fail("the agent was started")); monkeypatch.setenv(key, "x" * 12); assert FR.main(["agent", "quicksand"]) == 1; assert key in capsys.readouterr().out


def test_a_job_started_over_does_not_spend_a_second_time_on_an_old_count(monkeypatch, capsys):
    _loop(monkeypatch, lambda job, tools: pytest.fail("the agent was started")); monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2"); assert FR.main(["agent", "quicksand"]) == 1 and "start the workflow anew" in capsys.readouterr().out


def test_without_its_loop_it_says_so_and_nothing_is_begun(monkeypatch, capsys):
    import whatifs
    monkeypatch.setitem(sys.modules, "whatifs.filmagent", None); monkeypatch.delattr(whatifs, "filmagent", raising=False)      # gone also where a test before this one has loaded it
    assert FR.main(["agent", "quicksand"]) == 1; assert "filmagent" in capsys.readouterr().out


CUT = {"cuts": [{"file": "takes/t.mp4", "from": 0, "to": 1.5}], "sounds": [], "captions": [{"text": "The sand has you.", "from": 0, "to": 1.4}, {"text": "It holds.", "from": 1.5, "to": 2.5}]}
def _made(job, film, **k):
    os.makedirs(os.path.join(job.wd, "takes"), exist_ok=True); open(os.path.join(job.wd, "takes", "t.mp4"), "wb").write(b"take"); p = os.path.join(job.wd, "film.mp4"); open(p, "wb").write(open(film, "rb").read())
    return dict({"ok": True, "film": p, "saved": CUT, "usd_api": 5.5, "usd_machine": 3.1, "calls": 40, "minutes": 61.0, "tokens_a_call": 1, "stop": "finished", "join": "joined", "model": "fake-opus", "ledger": []}, **k)
HAND = {"FILM_EP": "SHA202612241200", "FILM_CELLS": json.dumps({"FILM_AGENT_API_USD": "8", "FILM_AGENT_MINUTES": "120", "FILM_AGENT_CALLS": "60", "FILM_AGENT_MODEL": "fake-opus", "FILM_AGENT_EFFORT": "high", "FREE_MOTION_USD_MONTH": "22", "FREE_MOTION_WAIT_MIN": "0.5", "SCENE_FELT_OK": "TRUE"}), "FILM_PRICE": json.dumps({"fake-opus": {"in": 4.0, "out": 20.0, "read": 0.05, "w5": 1.25, "w1h": 2.0}}), "FILM_MODELS": json.dumps({"opus": "fake-opus", "sonnet": "fake-sonnet-his", "odd": "x"})}
@pytest.fixture
def handed(monkeypatch): [monkeypatch.setenv(k, v) for k, v in HAND.items()]


def test_the_agents_job_asks_no_list_of_models_for_its_looks(monkeypatch, handed, film):
    """It has no Sheet, and a list that does not come would stop every look, and with it every clip."""
    from whatifs import models as M
    monkeypatch.setattr(M, "_models", None); monkeypatch.setattr(M, "discover_models", lambda *a, **k: pytest.fail("the live list was asked")); got = {}
    _loop(monkeypatch, lambda job, tools: got.update(look=M.model(M.CHAINS[M.ROUTES["picture_check"][0]][0][1]), odd=M._models.get("odd")) or _made(job, film)); assert FR.main(["agent", "quicksand"]) == 0 and got == {"look": "fake-sonnet-his", "odd": None}


def test_the_agents_job_gets_the_script_the_tools_and_what_the_job_before_handed_on(monkeypatch, handed, film, capsys, tmp_path):
    got = {}; import whatifs.filmtools as T
    def run(job, tools):
        import whatifs.filmagent as FA
        got.update(ep=job.ep, left=job.left_usd, topic=job.topic, lines=[b["line"] for b in job.script["beats"]], facts=job.script["facts"], on=core.S("FILM_AGENT_ON", bool), machines=FM.on(), tools=list(tools), api=float(core.FORCED["FILM_AGENT_API_USD"]), month=FM.stop_usd(), wait=FM._wait_s("clip"), model=core.FORCED["FILM_AGENT_MODEL"], price=FA.PRICES["fake-opus"], lock=core.FORCED.get("SCENE_FELT_OK")); print(" ".join(got["lines"]))
        return _made(job, film)
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 0
    t = FR.topic("quicksand"); assert got["ep"] == "SHA202612241200" and got["left"] == 4.0 and got["topic"] == t["premise"] and got["lines"] == [b["line"] for b in t["script"]["beats"]] and got["facts"] and got["on"] and got["machines"] and got["tools"] == list(T.TOOLS)
    assert got["wait"] == 30 and got["month"] == 22 and got["model"] == "fake-opus" and got["price"]["out"] == 20.0 and got["lock"] is None          # only the names on the list are taken from the job before: his lock is his
    assert got["api"] == pytest.approx(8 - FR.LOOKS_USD)          # the looks at the pictures are paid out of the same stop: the loop, which does not count them, gets the rest
    assert "swallow" not in capsys.readouterr().out          # whatever the loop prints of the film, the public log does not say it
    assert FR.main(["seal"]) == 0; s = os.path.join(core.WORK, FR.SEALED); raw = open(s, "rb").read(); assert b"sand has you" not in raw and b"ftyp" not in raw[:4096] and b"PK\x03\x04" not in raw[:64]
    d = str(tmp_path / "there"); FR.unseal(s, d); said = json.load(open(os.path.join(d, "film.json"))); assert said["lines"] == ["The sand has you.", "It holds."] and said["cuts"] == CUT["cuts"] and (said["api_usd"], said["usd"], said["stop"], said["maker"]) == (5.5, 3.1, "finished", "the agent")
    assert os.path.getsize(os.path.join(d, "film.mp4")) == os.path.getsize(film) and os.path.isfile(os.path.join(d, "takes", "t.mp4"))
    rows = json.load(open(os.path.join(d, "rows.json"))); assert [(r["item"], float(r["inr"])) for r in rows["Cost_Log"]] == [("film_agent", round(5.5 * core.S("USD_INR", float), 2))] and [(r["ep"], float(r["usd"]), float(r["used"] or 0)) for r in rows[FM.TAB]] == [("SHA202612241200", 3.1, 0.0)]


def test_the_looks_at_pictures_are_counted_and_have_their_own_end(monkeypatch, handed, film):
    """whatifs/filmtools.py says what a look cost (api_usd); the loop does not read it. Here it is counted, and no look is bought past its share."""
    import whatifs.filmtools as T; asked = []; monkeypatch.setitem(T.TOOLS, "clips", dict(T.TOOLS["clips"], fn=lambda job, **a: asked.append(len(a["orders"])) or {"ok": True, "usd": 0.3, "files": [], "note": "", "api_usd": 0.36}))
    def run(job, tools):
        r = [tools["clips"]["fn"](job, orders=[{"name": "a"}] * 3, seeds=1) for _i in range(4)]; assert [x["ok"] for x in r] == [True, True, False, False] and "looks" in r[-1]["note"] and r[-1]["usd"] == 0.0 and r[-1]["files"] == []; return _made(job, film)
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 0 and asked == [3, 3]; assert json.load(open(os.path.join(core.WORK, "said.json")))["api_usd"] == pytest.approx(6.22)


def test_flags_on_pictures_never_use_up_the_money_of_the_looks_a_clip_needs(monkeypatch, handed, film):
    import whatifs.filmtools as T; asked = []; monkeypatch.setitem(T.TOOLS, "check", dict(T.TOOLS["check"], fn=lambda job, **a: asked.append(1) or {"ok": True, "usd": 0.0, "files": [], "note": "", "api_usd": 0.03})); monkeypatch.setitem(T.TOOLS, "clips", dict(T.TOOLS["clips"], fn=lambda job, **a: {"ok": True, "usd": 0.3, "files": [], "note": "", "api_usd": 0.03 * len(a["orders"])}))
    def run(job, tools):
        r = [tools["check"]["fn"](job, picture="p.png", order="x") for _i in range(30)]; assert 12 <= len(asked) < 30 and not r[-1]["ok"] and "flag" in r[-1]["note"]; assert tools["clips"]["fn"](job, orders=[{"name": "a"}] * 12, seeds=1)["ok"]; return _made(job, film)
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 0


def test_the_loop_is_offered_every_tool_of_the_list(monkeypatch, handed, film):
    import whatifs.filmtools as T; got = {}
    def run(job, tools): got.update(seam=sys.modules["whatifs.filmagent"].SEAM, tools=list(tools)); return _made(job, film)
    _loop(monkeypatch, run); monkeypatch.setattr(sys.modules["whatifs.filmagent"], "SEAM", ("pictures", "sheet", "join"), raising=False); assert FR.main(["agent", "quicksand"]) == 0 and got["seam"][:3] == ("pictures", "sheet", "join") and set(got["seam"]) == set(T.TOOLS) == set(got["tools"])


def test_the_films_machines_are_let_go_and_their_last_wait_is_on_the_bill(monkeypatch, handed, film):
    monkeypatch.setattr(FM, "FILMS", {}); shut = []
    def run(job, tools): FM.film(job).close = lambda: shut.append(1) or {"ok": True, "usd": 0.07, "files": [], "note": ""}; return _made(job, film)
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 0 and shut == [1]; assert json.load(open(os.path.join(core.WORK, "said.json")))["usd"] == pytest.approx(3.17)
    def dies(job, tools): FM.film(job); raise RuntimeError(LINE)
    _loop(monkeypatch, dies); monkeypatch.setattr(FM, "FILMS", {}); monkeypatch.setattr(FM, "Film", lambda ep, wd, left: types.SimpleNamespace(close=lambda: shut.append(2) or {"ok": True, "usd": 0.5, "files": [], "note": ""})); assert FR.main(["agent", "quicksand"]) == 1 and shut == [1, 2]


@pytest.mark.parametrize("how", ["falls over", "is cut off"])
def test_a_loop_that_ends_badly_still_hands_on_what_it_spent(monkeypatch, handed, tmp_path, how):
    """The loop writes its count after every turn (agent_ledger.json): that is what is booked when nothing else was said."""
    def run(job, tools):
        with open(os.path.join(job.wd, "agent_ledger.json"), "w") as f: json.dump({"rows": [], "usd_api": 2.25, "usd_machine": 1.2, "calls": 9, "minutes": 14.0}, f)
        raise RuntimeError(LINE)
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 1
    if how == "is cut off": os.remove(os.path.join(core.WORK, "said.json"))
    assert FR.main(["seal"]) == 0; d = str(tmp_path / "there"); FR.unseal(os.path.join(core.WORK, FR.SEALED), d); assert not os.path.exists(os.path.join(d, "film.mp4")); said, rows = json.load(open(os.path.join(d, "film.json"))), json.load(open(os.path.join(d, "rows.json")))
    assert said["stop"] == "crash" and [float(r["usd"]) for r in rows[FM.TAB]] == [1.2] and [float(r["inr"]) for r in rows["Cost_Log"]] == [round(2.25 * core.S("USD_INR", float), 2)]


def test_the_machines_dollars_are_sealed_once_whoever_booked_them(monkeypatch, handed, film, tmp_path):
    """The machines book every ask themselves (freemotion.Film); what the loop counted beyond it - an ask that broke without its bill - is booked by the seal, and nothing twice."""
    _loop(monkeypatch, lambda job, tools: FM.book(job.ep, 1.0) or FM.book(job.ep, 1.8) or _made(job, film)); assert FR.main(["agent", "quicksand"]) == 0 and FR.main(["seal"]) == 0; d = str(tmp_path / "x"); FR.unseal(os.path.join(core.WORK, FR.SEALED), d)
    assert sorted(float(r["usd"]) for r in json.load(open(os.path.join(d, "rows.json")))[FM.TAB]) == pytest.approx([0.3, 1.0, 1.8])


def test_the_line_a_film_owes_the_makers_of_its_sounds_stands_on_its_row(open_road, monkeypatch, handed, film, tmp_path):
    from whatifs import realsounds as RS
    def run(job, tools): json.dump(["man1-fast-breath"], open(os.path.join(job.wd, "sounds_used.json"), "w")); return _made(job, film)
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 0; said = json.load(open(os.path.join(core.WORK, "said.json"))); assert said["credit"] == RS.SET["credit"]
    _judges(monkeypatch); FR.door(_kit(tmp_path, film, credit=said["credit"]), "SHC1"); assert json.loads(next(r for r in core.store().rows("Specials") if r["id"] == "SHC1")["steps"])["credit"] == RS.SET["credit"]
    FR.door(_kit(tmp_path, film), "SHC2"); assert "credit" not in json.loads(next(r for r in core.store().rows("Specials") if r["id"] == "SHC2")["steps"])


def test_a_film_whose_saved_list_holds_no_words_or_no_list_is_still_said(monkeypatch, handed, film):
    _loop(monkeypatch, lambda job, tools: _made(job, film, saved=[], join="joined_before")); assert FR.main(["agent", "quicksand"]) == 0; said = json.load(open(os.path.join(core.WORK, "said.json"))); assert said["lines"] == [] and said["cuts"] == [] and said["film"]


# ------------------------------------------------------------------ the way between the jobs
def test_what_is_sealed_opens_only_with_the_same_key_the_same_run_and_unchanged(tmp_path, monkeypatch):
    p = tmp_path / "z"; p.mkdir(); (p / "film.json").write_text("{}"); s = str(tmp_path / "s"); FR.seal_dir(str(p), s); FR.unseal(s, str(tmp_path / "ok")); assert os.path.isfile(tmp_path / "ok" / "film.json")
    b = bytearray(open(s, "rb").read()); b[len(b) // 2] ^= 1; (tmp_path / "bad").write_bytes(b)
    with pytest.raises(FR.Shut): FR.unseal(str(tmp_path / "bad"), str(tmp_path / "x1"))
    monkeypatch.setenv("GITHUB_RUN_ID", "778")
    with pytest.raises(FR.Shut): FR.unseal(s, str(tmp_path / "x2"))
    monkeypatch.setenv("GITHUB_RUN_ID", "777"); monkeypatch.setenv("MODAL_TOKEN_SECRET", "another-secret-of-another-one")
    with pytest.raises(FR.Shut): FR.unseal(s, str(tmp_path / "x3"))
    monkeypatch.delenv("MODAL_TOKEN_SECRET")
    with pytest.raises(FR.Shut): FR.seal_dir(str(p), str(tmp_path / "open"))
    assert not os.path.exists(tmp_path / "open") and not os.path.exists(tmp_path / "x1" / "film.json")          # without a key nothing is written, open or half


def test_a_package_that_leads_out_of_its_folder_is_refused(tmp_path):
    z = str(tmp_path / "a.zip")
    with zipfile.ZipFile(z, "w") as f: f.writestr("../out.txt", "x"); f.writestr("film.json", "{}")
    with pytest.raises(FR.Shut): FR.unpack(z, str(tmp_path / "in"))
    assert not os.path.exists(tmp_path / "out.txt")


# ------------------------------------------------------------------ the door
def _judges(monkeypatch, **k):
    from whatifs import contract as CON, filmjudge as FJ, stranger as ST
    from whatifs.org import look as LOOK
    seen = []; say = lambda n, v: (lambda *a, **q: seen.append(n) or v)
    monkeypatch.setattr(SF, "look", say("facts", k.get("facts", {"ok": True, "why": "", "bad": []}))); monkeypatch.setattr(SH, "_stills_look", say("stills", k.get("stills", ({"ok": True, "noes": [], "named": []}, ""))))
    monkeypatch.setattr(ST, "look", say("stranger", {"status": "pass", "why": ""})); monkeypatch.setattr(LOOK, "run", say("look", {"status": "pass"}))
    monkeypatch.setattr(CON, "run", say("file", k.get("file", {"ok": True, "failed": [], "rows": [{"feature": "short_first", "status": "PASS", "evidence": ""}]}))); monkeypatch.setattr(FJ, "film_verdict", say("judge", k.get("judge", ("pass", {})))); return seen


GATES = {"his_lock", "costguard", "words", "likeness", "slop", "facts", "stills", "stranger", "look", "file", "film_judge"}


def test_every_gate_is_asked_by_name_and_a_film_that_passes_them_all_goes_to_the_private_folder_and_nowhere_else(open_road, monkeypatch, film, tmp_path, capsys):
    seen = _judges(monkeypatch); [monkeypatch.setattr(PUB, f, lambda *a, **k: pytest.fail("it was published")) for f in ("yt_upload", "ig_reel", "fb_reel")]; went = []; up = PUB.drive_upload
    monkeypatch.setattr(PUB, "drive_upload", lambda p, n, public=False, parent=None: went.append((n, public)) or up(p, n, public, parent)); r = FR.door(_kit(tmp_path, film), "SHA1")
    assert set(r["gates"]) == GATES and set(seen) == {"facts", "stills", "stranger", "look", "file", "judge"} and r["filed"] and went and all(n.startswith("SHA1") and not pub for n, pub in went)
    assert {g: w for g, (w, _y) in r["gates"].items() if w != "pass"} == {"slop": "cannot judge"} and not r["held"]          # the slop score reads the shot list and the voice of a long video: it says so by name
    row = next(x for x in core.store().rows("Specials") if x["id"] == "SHA1"); assert row["status"] == "FILE_HELD (film_door)" and not row["made"] and row["sha"] and row["format"] == "D"
    assert not SH._made(row) and "SHA1" not in [x["id"] for x in SH.history()]; out = capsys.readouterr().out; assert "GATE film_judge: pass" in out and "swallow" not in out and "quicksand" not in out.lower()


@pytest.mark.parametrize("gate,k", [("facts", {"facts": {"ok": False, "why": "x", "bad": []}}), ("stills", {"stills": ({"ok": False, "noes": ["figure"], "named": []}, "")}), ("film_judge", {"judge": ("fail", {"why": "x"})}),
                                    ("file", {"file": {"ok": False, "failed": [("short_first", "dark")], "rows": [{"feature": "short_first", "status": "FAIL", "evidence": "dark"}]}})])
def test_a_no_holds_the_film_and_it_is_still_filed_privately_with_the_reason(open_road, monkeypatch, film, tmp_path, gate, k):
    _judges(monkeypatch, **k); r = FR.door(_kit(tmp_path, film), "SHA1"); assert r["gates"][gate][0] == "no" and gate in r["held"] and r["filed"]


@pytest.mark.parametrize("gate,k", [("facts", {"facts": {"ok": None, "why": "blind", "bad": []}}), ("stills", {"stills": (None, "slow")}), ("film_judge", {"judge": ("void", {"why": "no proven judge"})}),
                                    ("file", {"file": {"ok": False, "failed": [("short_sound", "no voice timeline reached the gate")], "rows": [{"feature": "short_sound", "status": "FAIL", "evidence": "no voice timeline reached the gate"}]}})])
def test_a_gate_that_cannot_judge_it_says_so_by_name_and_is_no_pass(open_road, monkeypatch, film, tmp_path, gate, k):
    _judges(monkeypatch, **k); r = FR.door(_kit(tmp_path, film), "SHA1"); assert r["gates"][gate][0] == "cannot judge" and r["gates"][gate][1] and gate in r["blind"] and not r["held"]


def test_the_real_gates_take_the_film_as_they_are_called(open_road, film, tmp_path):
    """No stand-in for a gate: every one is the pipeline's own (offline replies). A wrong call of one would read as 'cannot judge' for ever and hold every film: here it is seen."""
    r = FR.door(_kit(tmp_path, film), "SHA1"); assert set(r["gates"]) == GATES and r["filed"]; bad = {g: y for g, (w, y) in r["gates"].items() if re.match(r"[A-Z]\w*(Error|Exception)\b", y) or "crashed" in y}; assert not bad, bad
    assert r["gates"]["film_judge"] == ("cannot judge", r["gates"]["film_judge"][1]) and "no proven judge" in r["gates"]["film_judge"][1] and {g for g in ("facts", "stills", "look", "stranger") if r["gates"][g][1] == "money"} == set(), r["gates"]
    assert r["gates"]["file"][0] == "cannot judge" and "short_type" in r["gates"]["file"][1] and "short_bed" in r["gates"]["file"][1] and "no voice" in r["gates"]["file"][1] and "short_scenes" not in r["gates"]["file"][1], r["gates"]["file"]          # what needs a voice says so; what needs none has judged it
    led = [x for x in core.store().rows("Feature_Ledger") if x["episode_id"] == "SHA1"]; assert {"short_first", "short_moving", "short_sound", "short_variety"} <= {x["feature"] for x in led}


@pytest.mark.parametrize("cuts,word,why", [([0, 1.5, 3.0, 4.5], "cannot judge", ""), ([0, 1.5, 2.2, 3.0, 4.5], "cannot judge", ""), ([0, 3.0, 4.5], "no", "short_scenes"), (None, "cannot judge", "short_scenes"),
                                           ([{"file": "a.mp4", "from": 0, "to": 3, "speed": 2}, {"file": "b.mp4", "to": 1.5}, {"file": "c.mp4", "from": .5, "to": 2}, {"file": "d.mp4", "from": 1, "to": 2.5}], "cannot judge", "")])
def test_the_files_jumps_are_held_against_its_makers_own_cut_list(open_road, film, tmp_path, cuts, word, why):
    """A jump the maker did not plan is a no; a join nobody sees (a clip that goes on from the one before) is none; without a cut list nobody can say."""
    w, y = FR.door(_kit(tmp_path, film, cuts=cuts), "SHA1")["gates"]["file"]; assert w == word and (("short_scenes" in y) == bool(why)), (w, y)


def test_a_silent_film_is_a_no_even_when_it_has_no_voice(open_road, monkeypatch, film, tmp_path):
    _judges(monkeypatch, file={"ok": False, "failed": [("short_sound", "x")], "rows": [{"feature": "short_sound", "status": "FAIL", "evidence": "the Short is silent in its first second and a half; no voice timeline reached the gate"}]})
    assert FR.door(_kit(tmp_path, film), "SHA1")["gates"]["file"][0] == "no"


def test_the_ice_film_meets_the_same_gates_and_its_own_bill(open_road, monkeypatch, film, tmp_path):
    _judges(monkeypatch); a = FR.door(_kit(tmp_path, film, maker="by hand", usd=4.3), "SHA1"); assert set(a["gates"]) == GATES and a["gates"]["costguard"][0] == "no"          # USD 4.30 of the machines is over a film's stop of 4.00, whoever made it
    b = FR.door(_kit(tmp_path, film, maker="by hand", usd=None, api_usd=None), "SHA2"); assert b["gates"]["costguard"][0] == "cannot judge"


def test_his_lock_and_the_months_money_are_asked_before_a_judge_is_paid(open_road, setting, monkeypatch, film, tmp_path):
    seen = _judges(monkeypatch); setting("SCENE_FELT_OK", "FALSE"); r = FR.door(_kit(tmp_path, film), "SHA1"); assert r["gates"]["his_lock"][0] == "no" and "his_lock" in r["held"]
    setting("SCENE_FELT_OK", "TRUE"); seen.clear(); monkeypatch.setattr("whatifs.governor.production_room_inr", lambda: 10.0); r = FR.door(_kit(tmp_path, film), "SHA2"); assert seen == ["file"] and r["filed"] and all(r["gates"][g] == ("cannot judge", "money") for g in ("facts", "stills", "stranger", "look", "film_judge"))


def test_the_agents_money_is_written_once_into_the_real_book_and_only_its_own(open_road, monkeypatch, film, tmp_path):
    _judges(monkeypatch); d = _kit(tmp_path, film); c = lambda inr, ep="SHA1", **k: dict({"ts": "2026-12-24T10:00:00Z", "episode_id": ep, "item": "film_agent", "provider": "anthropic", "units": 1, "inr": inr, "basis": "metered"}, **k)
    json.dump({"Cost_Log": [c(300), c(343.5), c(1, "SOMEBODY"), c(-500), c("lots")], FM.TAB: [{"run": "r1", "month": FM.month(), "ts": "t", "ep": "SHA1", "usd": 3.1, "usd_most": 3.6}, {"run": "r2", "month": FM.month(), "ep": "OTHER", "usd": -9}], "Settings": [{"key": "SCENE_FELT_OK", "value": "TRUE"}]}, open(os.path.join(d, "rows.json"), "w"))
    book = lambda: ([r["inr"] for r in core.store().rows("Cost_Log") if r["episode_id"] == "SHA1"], [float(r["usd"]) for r in core.store().rows(FM.TAB) if r["ep"] == "SHA1"], len(core.store().rows("Cost_Log")), len(core.store().rows(FM.TAB)))
    n = len(core.store().rows("Cost_Log")); s = core.settings().get("SCENE_FELT_OK"); FR.door(d, "SHA1"); one = book(); assert sorted(map(float, one[0])) == [300, 343.5] and one[1] == [3.1] and one[2] == n + 2 and one[3] == 1; FR.door(d, "SHA1"); assert book() == one and core.settings().get("SCENE_FELT_OK") == s


def test_no_film_is_said_its_money_is_booked_and_no_gate_is_asked(open_road, monkeypatch, tmp_path, capsys):
    seen = _judges(monkeypatch); d = _kit(tmp_path, None, stop="modal"); json.dump({"Cost_Log": [], FM.TAB: [{"run": "r1", "month": FM.month(), "ep": "SHA1", "usd": 3.9}]}, open(os.path.join(d, "rows.json"), "w"))
    r = FR.door(d, "SHA1"); assert not seen and not r["filed"] and r["why"] == "no film: modal" and FM.used_usd() == 3.9 and not [x for x in core.store().rows("Specials") if x["id"] == "SHA1"]


def test_an_empty_claude_balance_is_one_card_to_him(open_road, monkeypatch, tmp_path):
    from whatifs import steward as STW
    told = []; monkeypatch.setattr(STW, "tell_account", lambda who, e: told.append((who, STW.account_fault(e)))); _judges(monkeypatch); FR.door(_kit(tmp_path, None, stop="no_credit"), "SHA1"); assert told == [("claude", "money")]


def test_a_job_whose_package_never_came_counts_the_film_at_its_most(open_road, capsys):
    os.environ["FILM_EP"] = "SHA7"
    try: assert FR.main(["door"]) == 1
    finally: del os.environ["FILM_EP"]
    assert FM.used_usd() == 4.0 and sum(float(r["inr"]) for r in core.store().rows("Cost_Log") if r["episode_id"] == "SHA7") == pytest.approx(9.0 * core.S("USD_INR", float)) and "at its most" in capsys.readouterr().out


def test_the_filmdoor_takes_one_link_from_the_event_file_and_prints_nothing_of_it(open_road, monkeypatch, film, tmp_path, capsys):
    d = _kit(tmp_path, film, maker="by hand"); z = str(tmp_path / "ice.zip")
    with zipfile.ZipFile(z, "w") as f: [f.write(os.path.join(d, n), n) for n in ("film.mp4", "film.json")]
    ev = tmp_path / "event.json"; ev.write_text(json.dumps({"inputs": {"film": z}})); monkeypatch.setenv("GITHUB_EVENT_PATH", str(ev)); seen = _judges(monkeypatch); assert FR.main(["filmdoor"]) == 0
    out = capsys.readouterr().out; assert "judge" in seen and "GATE film_judge: pass" in out and "ice.zip" not in out and str(tmp_path) not in out
    ev.write_text(json.dumps({"inputs": {"film": ""}})); assert FR.main(["filmdoor"]) == 1 and "no film was given" in capsys.readouterr().out


# ------------------------------------------------------------------ the money's table, the cells, the workflow
def test_its_most_stands_in_the_one_table_and_off_no_other_line_moves(setting):
    from whatifs import costguard as CG
    L = {l["key"]: l for l in CG.lines("film")}; assert L["film_agent"]["inr"] == pytest.approx(9.0 * core.S("USD_INR", float)) and {"film_agent", "film_judge", "short_facts", "stranger"} <= set(L) and "film_agent" not in {l["key"] for l in CG.lines("short", fmt="D")}
    setting("FILM_AGENT_API_USD", "3"); assert {l["key"]: l for l in CG.lines("film")}["film_agent"]["inr"] == pytest.approx(3.0 * core.S("USD_INR", float))


def test_the_cells_ship_off_and_the_stops_are_the_papers():
    assert core.DEFAULTS["FILM_AGENT_ON"][0] == "FALSE" and core.DEFAULTS["FILM_AGENT_API_USD"][0] == "9.0" and FR.CELLS["FELT_FILM_USD"] == "4.0" and "SCENE_FELT_OK" not in FR.CELLS


def _flow():
    with open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8") as f: return yaml.safe_load(f)


def test_the_workflow_keeps_the_agent_from_every_key_but_two_and_nothing_open_leaves_it():
    w = _flow(); j = w["jobs"]; on = w.get("on") or w[True]; assert {"filmagent", "filmdoor"} <= set(on["workflow_dispatch"]["inputs"]["mode"]["options"]) and w["permissions"] == {"contents": "read"}
    a = j["film_agent"]; keys = {k for k, v in a["env"].items() if "secrets." in str(v)}; assert keys == {"ANTHROPIC_KEY", "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"} and a["needs"] == "film_before" and "go == 'true'" in a["if"] and a.get("permissions", {"contents": "read"}) == {"contents": "read"}
    assert not any("secrets." in str(s) or "github.token" in str(s) for s in a["steps"]) and next(s for s in a["steps"] if "checkout" in str(s.get("uses")))["with"]["persist-credentials"] is False
    up = [s for s in a["steps"] if "upload-artifact" in str(s.get("uses"))]; assert len(up) == 1 and up[0]["if"] == "always()" and up[0]["with"]["path"] == "film_work/" + FR.SEALED
    seal = next(s for s in a["steps"] if s.get("run") == "python -m whatifs.filmrun seal"); assert seal["if"] == "always()"
    b = j["film_door"]; assert "always()" in b["if"] and set(b["needs"]) == {"film_before", "film_agent"} and "SHEET_ID" in b["env"] and "MODAL_TOKEN_SECRET" in b["env"] and not any("filmrun agent" in str(s.get("run")) for s in b["steps"] + j["film_before"]["steps"])
    assert not any("upload-artifact" in str(s.get("uses")) for s in b["steps"]) and not re.search(r"inputs\.film\b(?!_)", open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8").read())          # the link is read from the event file by the code
    assert all("film" not in str(j[x]["if"]) or "!startsWith(inputs.mode, 'film')" in j[x]["if"] for x in ("calibrate", "felt")) and "!startsWith(inputs.mode, 'film')" in j["calibrate"]["if"]


def test_the_workflow_hands_on_what_the_code_reads_and_gives_the_loop_its_time_and_its_wall():
    import inspect
    from whatifs import filmagent as FA
    j = _flow()["jobs"]; a, b = j["film_agent"], j["film_before"]; src = inspect.getsource(FR); outs = set(b["outputs"]); assert outs == {"go", "ep", "cells", "price", "models", "voice"} and all(f"{o}=" in src for o in outs)
    env = {k: str(v) for k, v in a["env"].items() if "needs.film_before" in str(v)}; assert env == {"FILM_EP": "${{ needs.film_before.outputs.ep }}", "FILM_CELLS": "${{ needs.film_before.outputs.cells }}", "FILM_PRICE": "${{ needs.film_before.outputs.price }}", "FILM_MODELS": "${{ needs.film_before.outputs.models }}", "FILM_VOICE": "${{ needs.film_before.outputs.voice }}"} and all(f'"{k}"' in src for k in env)
    step = next(s for s in a["steps"] if "filmrun agent" in str(s.get("run"))); most = FA.MINUTES + FA.JOIN_S / 60; assert step["timeout-minutes"] >= most + 3 and a["timeout-minutes"] >= step["timeout-minutes"] + 25          # the runner's last join is not cut off, nor the seal after it
    n = a["steps"].index(step); before = a["steps"][:n]; assert any("bubblewrap" in str(s.get("with", {}).get("extra")) for s in before) and any("apparmor_restrict_unprivileged_userns=0" in str(s.get("run")) for s in before)          # the wall round the agent's shell (filmagent.Wall): without it there is no shell


def test_the_checks_can_run_every_test_of_the_film():
    """There a skipped test is a failure (tests/skip_policy.py): the wall's tests need bubblewrap let in, the ten days of the live rehearsal their switch."""
    with open(os.path.join(ROOT, ".github", "workflows", "checks.yml"), encoding="utf-8") as f: j = yaml.safe_load(f)["jobs"]["guard_and_rehearsal"]
    st = j["steps"]; n = next(i for i, s in enumerate(st) if "pytest tests" in str(s.get("run"))); assert any("bubblewrap" in str(s.get("with", {}).get("extra")) for s in st[:n]) and any("apparmor_restrict_unprivileged_userns=0" in str(s.get("run")) for s in st[:n])
    assert all(str(s["env"].get("LIVESIM_SHORT")) == "1" for s in st if "pytest tests" in str(s.get("run")))
