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
    for k in FR.NOT_HIS + ("GITHUB_OUTPUT", "GITHUB_EVENT_PATH", "FILM_EP", "FILM_USED"): monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("MODAL_TOKEN_ID", "ak-x" * 5); monkeypatch.setenv("MODAL_TOKEN_SECRET", KEY); monkeypatch.setenv("GITHUB_RUN_ID", "777")


@pytest.fixture
def open_road(setting, monkeypatch):
    setting("SCENE_FELT_OK", "TRUE"); setting("FREE_MOTION_PROOF", "2026-12-23T10:00:00Z pass USD 0.80 felt"); setting("FREE_MOTION_ON", "TRUE"); setting("BUDGET_TOTAL_INR", "20000")
    monkeypatch.setattr(SF, "look", lambda sc, t, ep, role="research": {"ok": True, "why": "", "bad": []})


@pytest.fixture(scope="session")
def film(tmp_path_factory):
    """Four pictures of 1.5 s that move, with real cuts between them, and a sound from its first frame."""
    p = str(tmp_path_factory.mktemp("film") / "a.mp4"); n = 4; look = ("color=0xF0E8D8", "color=0x203050", "color=0xE8F0F0", "color=0x902020"); box = ("0:0:iw/2:ih:0x303030", "0:0:iw:ih/2:0xF0F0D0", "iw/2:0:iw/2:ih:0x204020", "0:ih/2:iw:ih/2:0xF0F0F0")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + [x for c, d in zip(look, box) for x in ("-f", "lavfi", "-i", f"{c}:s=540x960:r=30:d=1.5,drawbox={d}:fill,noise=alls=40:allf=t,crop=500:900:x='20+18*sin(9*t)':y='20+18*cos(7*t)',scale=540:960")]
                   + ["-f", "lavfi", "-i", "sine=330:d=6", "-filter_complex", "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]", "-map", "[v]", "-map", f"{n}:a", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", p], check=True); return p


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


def test_the_question_before_it_hands_on_only_a_word_a_name_and_a_number(open_road, monkeypatch, tmp_path):
    out = tmp_path / "out.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); core.store().append(FM.TAB, [{"run": "r1", "month": FM.month(), "ep": "X", "usd": 7.25}])
    assert FR.main(["before", "quicksand"]) == 0; got = dict(l.split("=", 1) for l in out.read_text().split()); assert set(got) == {"go", "ep", "used"} and got["go"] == "true" and got["ep"].startswith("SHA") and float(got["used"]) == 7.25


def test_what_the_questions_cost_is_in_the_book_when_they_end(open_road, monkeypatch):
    monkeypatch.setattr(SF, "look", lambda sc, t, ep, role="research": (core.cost("research", "google", 1, 0.02, episode=ep), {"ok": True, "why": "", "bad": []})[1]); assert FR.main(["before", "quicksand"]) == 0
    assert [float(r["inr"]) for r in core.store().rows("Cost_Log") if str(r["episode_id"]).startswith("SHA")] == [round(0.02 * core.S("USD_INR", float), 2)]


def test_a_look_that_found_no_source_is_asked_once_of_the_other_makers_search(open_road, monkeypatch):
    asked = []; monkeypatch.setattr(SF, "look", lambda sc, t, ep, role="research": asked.append(role) or {"ok": None if role == "research" else True, "why": "blind", "bad": []})
    assert FR.main(["before", "quicksand"]) == 0 and asked == ["research", SF.SECOND]; from whatifs import costguard as CG; assert {l["key"]: l["n"] for l in CG.lines("film")}["facts_second"] == 2
    asked.clear(); monkeypatch.setattr(SF, "look", lambda sc, t, ep, role="research": asked.append(role) or {"ok": False, "why": "wrong", "bad": []}); assert FR.main(["before", "quicksand"]) == 1 and asked == ["research"]          # a no is a no: nobody else is asked


# ------------------------------------------------------------------ the agent's job
def _loop(monkeypatch, run):
    import whatifs
    m = types.ModuleType("whatifs.filmagent"); m.run = run; monkeypatch.setitem(sys.modules, "whatifs.filmagent", m); monkeypatch.setattr(whatifs, "filmagent", m, raising=False)


@pytest.mark.parametrize("key", ["SHEET_ID", "G_REFRESH", "G_REFRESH_DRIVE", "WA_TOKEN", "GH_TOKEN", "FAL_KEY", "META_PAGE_KEY"])
def test_the_agent_is_not_started_where_a_key_that_posts_tells_or_buys_lies_about(monkeypatch, capsys, key):
    _loop(monkeypatch, lambda job: pytest.fail("the agent was started")); monkeypatch.setenv(key, "x" * 12); assert FR.main(["agent", "quicksand"]) == 1; assert key in capsys.readouterr().out


def test_a_job_started_over_does_not_spend_a_second_time_on_an_old_count(monkeypatch, capsys):
    _loop(monkeypatch, lambda job: pytest.fail("the agent was started")); monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "2"); assert FR.main(["agent", "quicksand"]) == 1 and "start the workflow anew" in capsys.readouterr().out


def test_without_its_loop_it_says_so_and_nothing_is_begun(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "whatifs.filmagent", None); assert FR.main(["agent", "quicksand"]) == 1; assert "filmagent" in capsys.readouterr().out


def test_the_agents_job_gets_the_script_as_data_its_stops_and_what_the_month_has_used(monkeypatch, film, capsys, tmp_path):
    got = {}
    def run(job):
        got.update(ep=job.ep, left=job.left_usd, topic=job.topic, lines=[b["line"] for b in job.script["beats"]], facts=job.script["facts"], on=core.S("FILM_AGENT_ON", bool), machines=FM.on(), used=FM.used_usd(), api=core.S("FILM_AGENT_API_USD", float)); print(" ".join(got["lines"]))
        os.makedirs(os.path.join(job.wd, "takes")); open(os.path.join(job.wd, "takes", "t.mp4"), "wb").write(b"take"); p = os.path.join(job.wd, "film.mp4"); open(p, "wb").write(open(film, "rb").read())
        core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": job.ep, "item": "film_agent", "provider": "anthropic", "inr": 643.5, "basis": "metered"}])
        return {"film": "film.mp4", "lines": [LINE], "stop": "", "calls": 40, "minutes": 61, "api_usd": 5.5, "usd": 3.1}
    _loop(monkeypatch, run); monkeypatch.setenv("FILM_EP", "SHA202612241200"); monkeypatch.setenv("FILM_USED", "7.25"); assert FR.main(["agent", "quicksand"]) == 0
    t = FR.topic("quicksand"); assert got["ep"] == "SHA202612241200" and got["left"] == 4.0 and got["api"] == 9.0 and got["topic"] == t["premise"] and got["lines"] == [b["line"] for b in t["script"]["beats"]] and got["facts"] and got["on"] and got["machines"] and got["used"] == 7.25
    assert "swallow" not in capsys.readouterr().out          # whatever the loop prints of the film, the public log does not say it
    assert FR.main(["seal"]) == 0; s = os.path.join(core.WORK, FR.SEALED); raw = open(s, "rb").read(); assert LINE.encode() not in raw and b"ftyp" not in raw[:4096] and b"PK\x03\x04" not in raw[:64]
    d = str(tmp_path / "there"); FR.unseal(s, d); said = json.load(open(os.path.join(d, "film.json"))); assert said["lines"] == [LINE] and said["maker"] == "the agent" and os.path.getsize(os.path.join(d, "film.mp4")) == os.path.getsize(film) and os.path.isfile(os.path.join(d, "takes", "t.mp4"))
    rows = json.load(open(os.path.join(d, "rows.json"))); assert [float(r["inr"]) for r in rows["Cost_Log"]] == [643.5] and not rows[FM.TAB]          # what the month had used before is not written a second time


def test_a_loop_that_falls_over_still_hands_on_what_it_spent(monkeypatch, tmp_path):
    def run(job): core.store().append(FM.TAB, [{"run": "r9", "month": FM.month(), "ep": job.ep, "usd": 1.2}]); raise RuntimeError(LINE)
    _loop(monkeypatch, run); monkeypatch.setenv("FILM_EP", "SHA1"); assert FR.main(["agent", "quicksand"]) == 1 and FR.main(["seal"]) == 0
    d = str(tmp_path / "there"); FR.unseal(os.path.join(core.WORK, FR.SEALED), d); assert not os.path.exists(os.path.join(d, "film.mp4")) and json.load(open(os.path.join(d, "rows.json")))[FM.TAB][0]["usd"] in (1.2, "1.2") and json.load(open(os.path.join(d, "film.json")))["stop"] == "crash"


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
