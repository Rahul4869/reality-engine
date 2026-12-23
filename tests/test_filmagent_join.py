"""FILM_AGENT (23 Dec 2026), THE JOIN: one film of the agent from the start of its job to the private folder, with no stand-in for any code of ours. Real: the run (whatifs/filmrun.py), the loop
(whatifs/filmagent.py), its tools (whatifs/filmtools.py), the client and the code of the machines (freemotion, cloud_pictures, cloud_motion), the sealed way, the door. Stand-ins: the service (a scripted
Claude as strict as the real one), the rented machines and their models (tests/fake_modal), the look at a picture and the judges' answers. No key, no network, no money."""
import json, os, re, subprocess
import pytest
from whatifs import core, filmagent as FA, filmrun as FR, freemotion as FM, models as M, publish as PUB
from tests.test_feltm_film import film                                     # noqa: F401 - fixture: the machines
from tests.test_feltm_takes import free                                    # noqa: F401 - fixture
from tests.test_filmagent_api import Claude, Clock
from tests.test_filmrun import HAND, KEY, _own, handed, opened             # noqa: F401 - fixtures
from tests.test_freemotion import _starts, cloud                           # noqa: F401 - fixture

LINES = [b["line"] for b in FR.topic("quicksand")["beats"]]
def _files(body, word): return [f for m in body["messages"] for b in m["content"] if b.get("type") in ("tool_result", "text") for t in ([b.get("text", "")] if b["type"] == "text" else [x.get("text", "") for x in b["content"]]) for f in re.findall(r"[a-z]+/[\w.\-]+", t) if word in f]


def _maker(stop=None):
    """What a maker would ask for, step by step, with the files the tools really gave: plan and pictures, a look, an edit and the clips, a look, code, a joined draft, saved, the end. stop = the step after which the service refuses."""
    held = {}
    def step(body, n):
        for w in ("__hold_", "__up_", "pull-move_", "__slide_", "_shake_", "_strain_", "low-hit_", "heart_", "look_"): f = _files(body, w); held.setdefault(w.strip("_").replace("-move", ""), f[0]) if f else None
        if stop is not None and n > stop: return {"status": 400, "error": "Your credit balance is too low to access the Anthropic API."}
        if n == 0: return {"use": [("ledger", {"table": [{"shot": f"{i} | 4 s", "does": w, "answer": "the wet sand holds", "where": "beside the red rock", "faces": "left, to the sea", "deep": d, "wet": "wet to the waist", "view": v, "take": "", "faults": ""} for i, (w, v, d) in enumerate((("he steps in", "home", "shin"), ("he drops", "home", "waist"), ("he pulls one leg", "act", "waist"), ("he presses his hands down", "act", "waist"), ("he strains", "home", "chest"), ("he leans back", "whole body", "free")), 1)]}), ("pictures", {"orders": [{"name": "hold", "words": "A young man held to the waist by wet brown sand, seen from two metres. No other person, no writing. Photo."}, {"name": "up", "words": "First person, looking down at his own hands on wet sand. No other person. Photo."}], "seeds": 1})]}
        if n == 1: return {"use": [("sheet", {"files": [held["hold"], held["up"]]}), ("check", {"picture": held["hold"], "order": "A young man held to the waist by wet brown sand."}), ("look", {"file": held["hold"], "crop": [0.2, 0.1, 0.8, 0.5]})]}
        if n == 2: return {"use": [("sheet", {"files": [held["look"]]}), ("ledger", {"lines": [{"take": held["hold"], "line": "a man in sand, right"}], "pin": held["hold"]}), ("clips", {"orders": [{"name": "pull", "first": held["hold"], "words": "From the very first frame the wet sand drags him down, his arms jerk. The camera goes slowly in.", "frames": 97, "goes_on": ["He sinks on, his arms go up.", "The sand packs hard round him, he strains."]}], "seeds": 1})]}
        if n == 3: return {"use": [("sheet", {"files": [held["pull"]]}), ("ledger", {"lines": [{"take": held["pull"], "line": "the same man in the same place to its end"}]}), ("clips", {"orders": [{"name": "slide", "first": held["up"], "words": "Wet sand slides over his hands.", "frames": 57}], "seeds": 1})]}
        if n == 4: return {"use": [("sheet", {"files": [held["slide"]]}), ("shake", {"file": held["hold"], "seconds": 2.5, "strength": 1, "zoom": [1.0, 1.3], "hit": 0.5}), ("strain", {"file": held["pull"], "start": 0.5, "seconds": 2.0}), ("sound", {"name": "low-hit", "seconds": 1}), ("sound", {"name": "heart", "seconds": 20})]}
        cuts = [{"file": held[f], "from": a, "to": b} for f, a, b in (("pull", 0, 5.0), ("strain", 0, 2.0), ("slide", 0, 2.2), ("pull", 3.0, 8.0), ("shake", 0, 2.5), ("slide", 0, 2.2), ("strain", 0, 2.0), ("pull", 1.0, 7.0))]; T = sum(c["to"] for c in cuts); d = T / len(LINES)
        cut = {"cuts": cuts, "sounds": [{"file": held["low-hit"], "at": 1.0}, {"file": held["heart"], "at": 0.0, "db": -6}], "captions": [{"text": l, "from": round(i * d, 2), "to": round((i + 1) * d - .05, 2)} for i, l in enumerate(LINES)]}
        return {"use": [("join", cut)]} if n == 5 else {"use": [("save", cut)]} if n == 6 else {"use": [("finish", {})]}
    return step


@pytest.fixture
def job(film, handed, monkeypatch, tmp_path):
    """The agent's own job: the makers' keys, no Sheet, the machines of tests/fake_modal, a scripted Claude."""
    c, _make = film; c.on(); monkeypatch.setattr(FM, "FILMS", {}); monkeypatch.setattr(M, "ask_watch", lambda role, *a, **k: (core.cost("look", "anthropic", 1, 0.02, episode=k.get("episode")), {x: {"evidence": "his left hand: six fingers", "verdict": "fail" if x == "body" else "pass"} for x in ("first_sight", "body", "foreign", "direction", "paint", "man")} if role == "picture_check" else {"seen": "a man", "yes": []})[1])
    def go(stop=None):
        clk = Clock(); svc = Claude(_maker(stop), clk); monkeypatch.setattr(FA, "Api", lambda: svc); return svc, FR.main(["agent", "quicksand"])
    go.cloud = c; yield go
    for f in FM.FILMS.values(): f.close()


def _next_job(monkeypatch, tmp_path):
    """The door's job: another machine, the Sheet, the same secret; of the first job only the sealed file is there."""
    s = os.path.join(core.WORK, FR.SEALED); w = tmp_path / "second"; w.mkdir(); os.rename(s, w / FR.SEALED); monkeypatch.setattr(core, "WORK", str(w)); monkeypatch.setattr(core, "FORCED", {}); monkeypatch.setattr(FM, "store", core.store)
    core._store = core.LocalStore(str(w / "sheet.json")); core._store.ensure_tabs(); core._settings_cache = None


def test_one_film_from_the_agents_start_to_the_private_folder(job, monkeypatch, tmp_path, printed, setting):
    said_ = printed()
    svc, rc = job(); said = said_.readouterr().out; assert svc.faults == [], svc.faults[:2]
    assert rc == 0 and "THE AGENT: a film, stop finished" in said, said[-1500:]
    assert not any(l.lower() in said.lower() for l in LINES) and "wet sand" not in said.lower()          # the public log: turns, names, seconds, money, codes
    one = json.load(open(os.path.join(core.WORK, "said.json"))); assert one["lines"] == LINES and len(one["cuts"]) == 8 and one["usd"] > 0 and one["api_usd"] > 0.04 and one["looks_usd"] == pytest.approx(0.06, abs=2e-3)
    heard = json.dumps(svc.bodies); assert "FLAG body: his left hand: six fingers" in heard and "whole" in heard and {t["name"] for t in svc.bodies[0]["tools"]} >= {"look", "check"}          # the two that came after the loop was written are offered by it and answer
    assert len(_starts(job.cloud)) == 2 and all(not f.m for f in FM.FILMS.values())          # one start of each machine it used, and none is up when the job ends
    monkeypatch.setattr(FM, "store", core.store); assert FR.main(["seal"]) == 0; _next_job(monkeypatch, tmp_path); opened(setting, monkeypatch)
    up = []; monkeypatch.setattr(PUB, "drive_upload", lambda p, n, *a, **k: up.append((n, k.get("public"))) or ("fid", "")); seen = {}; real = FR._gates; monkeypatch.setattr(FR, "_gates", lambda p, m, ep, wd: seen.update(real(p, m, ep, wd)) or seen); monkeypatch.setenv("FILM_EP", one["ep"])
    assert FR.main(["door"]) == 0; out = said_.readouterr().out; row = next(r for r in core.store().rows("Specials") if r["id"] == one["ep"]); assert row["status"] == FR.STATUS and [n for n, _p in up] == [f"{one['ep']}.mp4", f"{one['ep']}_takes.zip"] and not any(p for _n, p in up)
    assert seen["costguard"][0] == seen["words"][0] == seen["facts"][0] == seen["his_lock"][0] == "pass", seen
    assert sum(float(r["usd"]) for r in core.store().rows(FM.TAB) if r["ep"] == one["ep"]) == pytest.approx(one["usd"], abs=2e-3) and {r["item"] for r in core.store().rows("Cost_Log") if r["episode_id"] == one["ep"]} >= {"film_agent", "look"}
    assert "Nothing was published" in out and not any(l.lower() in out.lower() for l in LINES)
    film = os.path.join(core.WORK, "in", "film.mp4"); T = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", film], capture_output=True, text=True).stdout); assert 25 <= T <= 35


def test_no_credit_in_the_middle_is_one_card_and_the_money_is_booked(job, monkeypatch, tmp_path, printed, setting):
    said_ = printed()
    svc, rc = job(stop=2); assert rc == 1; one = json.load(open(os.path.join(core.WORK, "said.json"))); assert one["stop"] == "no_credit" and not one["film"] and one["usd"] > 0          # nothing was saved: no film
    monkeypatch.setattr(FM, "store", core.store); assert FR.main(["seal"]) == 0; _next_job(monkeypatch, tmp_path); opened(setting, monkeypatch); monkeypatch.setenv("FILM_EP", one["ep"])
    from whatifs import steward as STW
    cards = []; monkeypatch.setattr(STW, "tell_account", lambda who, e, *a, **k: cards.append(who)); assert FR.main(["door"]) == 1 and cards == ["claude"] and sum(float(r["usd"]) for r in core.store().rows(FM.TAB) if r["ep"] == one["ep"]) == pytest.approx(one["usd"], abs=2e-3)
