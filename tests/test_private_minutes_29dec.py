"""M11 - once the code is private every machine minute costs. The check of a repair or a build is then the tests its change bites (one machine), the whole
suite only from spare money, and no repair, build, look-ahead or hit study takes what the month's films and Shorts still need. No keys, no network."""
import datetime as dt, json, os, re, subprocess, sys, types

import pytest
import time_machine
import yaml

from whatifs import builds as BLD, core, machine_time as MT, notify as NT, takeback as TK
from tests.test_job63_repairs import GOOD_FIX, _cards, _f, _patch, _run, hub  # noqa: F401  (hub is a fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UTC = dt.timezone.utc
NOW = dt.datetime(2027, 1, 12, 12, 0, tzinfo=UTC)
FULL = "guard_and_rehearsal"


def _wf(name): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))


def _count(setting, used, now=NOW, private=True, avg=None):
    """A fresh count as the tick leaves it, `used` USD this month, two whole days of USD 0.10 each behind it."""
    setting("REPO_VISIBILITY", "private" if private else "public")
    day = {"base": 0.1, "prod": 0.0, "test": 0.0, "stage": 0.0}
    setting("MACHINE_TIME_STATE", json.dumps({"m": now.strftime("%Y-%m"), "day": now.date().isoformat(), "done": {}, "usd": {"base": used, "prod": 0.0, "test": 0.0, "stage": 0.0},
                                              "days": {(now - dt.timedelta(days=2)).date().isoformat(): day, (now - dt.timedelta(days=1)).date().isoformat(): day},
                                              "live": 0.0, "avg": avg or {"produce": [], "short": [], "checks": [], "stage": []}, "at": core.iso(now - dt.timedelta(minutes=10)),
                                              "behind": False, "err": "", "last": {}}))


def _planned(monkeypatch, films, shorts):
    from whatifs import governor as G, makeup as MU, shorts2 as SH2
    monkeypatch.setattr(G, "long_kept", lambda *a, **k: films)
    monkeypatch.setattr(MU, "on", lambda: True); monkeypatch.setattr(MU, "month_count", lambda *a, **k: shorts)
    monkeypatch.setattr(SH2, "made_this_month", lambda *a, **k: 0)


def _held(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "machine_time" and "|held|" in str(r.get("dedupe_key"))]


# ------------------------------------------------------------------ 2: the two roads of Checks, as GitHub reads the file
def _says(expr, private, road="", seen="", event="push"):
    e = str(expr).strip()
    e = e[3:-2] if e.startswith("${{") else e
    for old, new in (("!cancelled()", "True"), ("needs.already_green.outputs.seen", repr(seen)), ("github.event.repository.private", repr(private)), ("github.event_name", repr(event)),
                     ("inputs.road", repr(road)), ("&&", " and "), ("||", " or ")): e = e.replace(old, new)
    return bool(eval(re.sub(r"!(?!=)", " not ", e).strip()))


@pytest.mark.parametrize("private, road, seen, full, bitten", [
    (False, "", "", True, False), (False, "", "yes", False, False), (False, "full", "", True, False),
    (True, "", "", False, True), (True, "", "yes", False, False), (True, "full", "", True, False), (True, "full", "yes", True, False),
], ids=["public", "public-tested", "public-asked", "private", "private-tested", "private-money", "private-money-after-bitten"])
def test_checks_runs_exactly_one_road(private, road, seen, full, bitten):
    jobs = _wf("checks.yml")["jobs"]
    assert _says(jobs[FULL]["if"], private, road, seen) is full and _says(jobs["bitten"]["if"], private, road, seen) is bitten


def test_the_private_road_is_one_machine_of_at_most_sixty_minutes_and_holds_no_key():
    wf = _wf("checks.yml"); job = wf["jobs"]["bitten"]; runs = " ; ".join(str(s.get("run", "")) for s in job["steps"])
    assert job["runs-on"] == "ubuntu-latest" and job["timeout-minutes"] <= 60 and "strategy" not in job and "secrets." not in json.dumps(job)
    for word in ("tools/plan_guard.py", "tools/bitten.py", "whatifs.cli rehearsal"): assert word in runs, word
    assert "road" in wf[True]["workflow_dispatch"]["inputs"]
    guard = wf["jobs"][FULL]
    assert guard["needs"] == ["already_green", "bitten"]          # its "skipped" shows only once the bitten job has ended: a missing check is never read as the tree rule
    mail = wf["jobs"]["ready_mail"]
    reader = wf["jobs"]["reader"]      # 1 Jan 2027 (9ae32e5f): a third job hears two seconds of speech with the locked libraries: never on a private repository, no key, and a red one holds the mail
    assert "!github.event.repository.private" in reader["if"] and reader["timeout-minutes"] <= 60 and "strategy" not in reader and "secrets." not in json.dumps(reader)
    assert mail["needs"] == [FULL, "bitten", "reader"] and "needs.bitten.result == 'success'" in mail["if"] and "!failure()" in mail["if"]


# ------------------------------------------------------------------ 2: which tests a change bites
def test_the_choice_holds_the_walks_the_money_stops_the_look_aheads_list_and_what_names_the_change():
    from tools import bitten as BT
    must, more = BT.choose(["whatifs/takeback.py", "tests/test_split_suite.py", "docs/CURRENT/SYSTEM.md"], ROOT)
    look = _wf("lookahead.yml")["jobs"]["ahead"]["env"]["BITTEN"].split()
    assert set(BT.WALKS) | set(BT.MONEY) | {BT.PAPERS, "tests/test_split_suite.py"} <= set(must)
    assert all(f in must + more or f.split("::")[0] in must + more for f in look)          # the look ahead's own choice, read from its file
    assert "tests/test_realwalk_28dec.py" in BT.WALKS and "tests/test_long_road.py" in BT.WALKS
    assert "tests/test_ow25_takeback.py" in must + more and "tests/test_kids.py" not in must
    assert all(os.path.isfile(os.path.join(ROOT, f.split("::")[0])) for f in must + more) and not set(must) & set(more)
    _m, yml = BT.choose([".github/workflows/merge.yml"], ROOT)
    assert "tests/test_pr10_machine_time.py" in _m + yml          # a workflow is named by its file name


def test_a_choice_that_does_not_fit_says_so_and_a_change_that_cannot_be_read_is_red(capsys):
    from tools import bitten as BT
    ran, clock = [], [0.0]

    def run(files):
        ran.append(list(files)); clock[0] += 20 * 60; return 0

    assert BT.main(["x"], run=run, clock=lambda: clock[0], listed=lambda path: ["whatifs/core.py"]) == 0
    said = capsys.readouterr().out
    assert len(ran) == 2 and "Bitten tests left out" in said and set(BT.MONEY) <= set(ran[0])
    assert BT.main(["x"], run=lambda f: 1 if "tests/test_docs_current.py" in f else 0, clock=lambda: 0.0, listed=lambda path: []) == 1
    assert BT.main(["no-such-list"], run=run, clock=lambda: 0.0) == 1          # nothing is taken for green


def _repo(path, files):
    path.mkdir(parents=True, exist_ok=True)
    for name, text in files.items(): (path / name).write_text(text, encoding="ascii")
    for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t", "commit", "-qm", "c"]):
        subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True)


def test_the_change_is_read_without_a_token_from_a_second_checkout(tmp_path):
    from tools import bitten as BT
    root = tmp_path / "now"
    _repo(root, {"same.py": "a\n", "mended.py": "new\n", "added.py": "x\n"})
    _repo(root / ".base", {"same.py": "a\n", "mended.py": "old\n", "gone.py": "y\n"})
    assert BT.changed(".base", str(root)) == ["added.py", "gone.py", "mended.py"]
    assert BT.changed("HEAD^", str(root)) is None          # one commit: it cannot be read
    (root / "empty").mkdir(); assert BT.changed("empty", str(root)) is None
    steps = _wf("checks.yml")["jobs"]["bitten"]["steps"]; outs = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout")]
    assert len(outs) == 2 and all(s["with"]["persist-credentials"] is False for s in outs) and outs[1]["with"]["path"] == ".base" and "'main'" in outs[1]["with"]["ref"]
    runs = [str(s.get("run", "")) for s in steps]; read = next(i for i, r in enumerate(runs) if "bitten.py --changed" in r)
    assert "rm -rf .base" in runs[read] and read < next(i for i, r in enumerate(runs) if "plan_guard" in r or "docx" in r)          # gone before anything reads the tree


# ------------------------------------------------------------------ 3: BUILD's judge knows both roads
def _check(name, c="success"): return {"name": name, "status": "completed" if c else "in_progress", "conclusion": c or None}


def _runs_of(monkeypatch, runs):
    import requests
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setenv("GH_REPO", "o/r")
    monkeypatch.setattr(requests, "get", lambda url, **k: types.SimpleNamespace(status_code=200, text="", json=lambda: {"check_runs": runs}))


PARTS = [_check(f"{FULL} ({i})") for i in range(1, BLD.SUITE_SHARDS + 1)]
BITTEN_ROAD = [_check("already_green"), _check("bitten"), _check(FULL, "skipped")]


@pytest.mark.parametrize("runs, want", [
    (BITTEN_ROAD, "green"),
    ([_check("already_green"), _check("bitten", "failure"), _check(FULL, "skipped")], "red"),
    ([_check("already_green"), _check("bitten", "")], "pending"),
    ([_check("already_green"), _check("bitten")], "pending"),
    ([_check("already_green"), _check("bitten", "neutral"), _check(FULL, "skipped")], "pending"),
    ([_check("already_green"), _check("bitten", "cancelled"), _check(FULL, "skipped")], "red"),
    ([_check("already_green"), _check("bitten", "skipped")] + PARTS, "green"),
    ([_check("already_green"), _check("bitten", "skipped")] + PARTS[:5], "pending"),
    ([_check("already_green"), _check("bitten")] + PARTS[:5], "pending"),
    ([_check("already_green"), _check("bitten", "skipped"), _check(FULL, "skipped")], "green"),
])
def test_commit_state_on_both_roads(monkeypatch, runs, want):
    _runs_of(monkeypatch, runs); assert BLD.commit_state("abc") == want


@pytest.mark.parametrize("runs, want", [
    (BITTEN_ROAD, "green"),
    ([_check("bitten", "failure"), _check(FULL, "skipped")], "red"),
    ([_check("bitten", "")], ""),
    (PARTS + [_check("bitten", "skipped")], "green"),
])
def test_the_take_back_reads_the_bitten_road_too(monkeypatch, runs, want):
    monkeypatch.setattr(TK, "_api", lambda *a, **k: {"check_runs": runs})
    assert TK._tests("abc") == want


@pytest.mark.parametrize("name", ["whatifs/publish.py", "whatifs/governor.py", "whatifs/builds.py", "whatifs/takeback.py", "whatifs/machine_time.py",
                                  "tools/bitten.py", ".github/workflows/checks.yml"])
def test_a_repair_of_money_publishing_or_the_repair_road_asks_him_when_only_the_bitten_tests_ran(monkeypatch, hub, name):
    _runs_of(monkeypatch, BITTEN_ROAD); hub.checks = BLD.commit_state("abc"); monkeypatch.setattr(BLD, "FAKE", True)
    assert hub.checks == "green"
    _run(hub, [_f(name, _patch("-    return out", "+    return out or None"))])
    assert hub.merged == [] and len(_cards()) == 1 and "did not go in by itself" in _cards()[0]["text"], _cards()


def test_the_bot_never_merges_the_file_that_chooses_the_tests_and_a_plain_repair_still_goes_in(hub):
    from tools.repair import PROTECTED
    assert "tools/bitten.py" in PROTECTED
    _run(hub, [GOOD_FIX]); assert [n for n, _h in hub.merged] == ["63"]


# ------------------------------------------------------------------ 4: posting comes first
def test_no_repair_build_look_ahead_or_study_takes_what_the_posts_need(setting, monkeypatch):
    _planned(monkeypatch, films=10, shorts=5)
    _count(setting, 0.0); r = MT.reading(NOW)
    post, films, shorts = MT.posting_need(r, NOW)
    assert (films, shorts) == (10, 5)
    assert post == pytest.approx(r["reserve"] + 10 * (r["need"]["produce"] + r["need"]["stage"]) + 5 * r["need"]["short"])
    for kind in ("repair", "build", "lookahead", "study", "suite"):
        need = MT.reading(NOW)["need"]["build" if kind == "repair" else kind]
        _count(setting, 12.0 - post - need + 0.02)
        ok, why = MT.room(kind, NOW)
        assert not ok and "posting comes first" in why and "10 long films and 5 Shorts" in why, (kind, why)
        _count(setting, max(0.0, 12.0 - post - need - 0.02)); setting("MACHINE_LIMIT_USD", "12")
        if 12.0 - post - need - 0.02 > 0: assert MT.room(kind, NOW)[0], kind
    _count(setting, 6.0); assert MT.room("produce", NOW)[0] and MT.room("short", NOW)[0]          # the posts themselves are as before
    _count(setting, 0.0, private=False); assert MT.room("repair", NOW)[0] and MT.room("build", NOW)[0]          # public: a machine costs nothing, the posts hold nothing back


def test_more_used_than_the_limit_starts_no_repair_when_private(setting, monkeypatch):
    _planned(monkeypatch, films=1, shorts=0); _count(setting, 13.0)
    assert MT.room("produce", NOW)[0] and not MT.room("repair", NOW)[0] and not MT.room("build", NOW)[0]


def test_he_is_told_once_in_plain_words(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); _planned(monkeypatch, films=10, shorts=5); went = []
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: went.append(a) or True)
    with time_machine.travel(NOW, tick=False):
        _count(setting, 9.0)
        assert not BLD.request_build("REPAIR. boom", "repair") and not BLD.request_build("bigger titles", "tweak")
        for kind in ("repair", "lookahead", "study"): MT.held(kind, MT.room(kind, NOW)[1])
    rows = _held()
    assert went == [] and len(rows) == 1 and "Posting comes first" in rows[0]["text"] and "USD 3.00" in rows[0]["text"], rows
    assert [k["spec"] for k in json.loads(core.S("MACHINE_HELD_BUILDS"))] == ["bigger titles"]          # his order waits


def test_a_waiting_build_meets_the_same_door(setting, monkeypatch):
    _planned(monkeypatch, films=10, shorts=5); monkeypatch.setattr(BLD, "_priced", lambda i: (i, None))
    with time_machine.travel(NOW, tick=False):
        _count(setting, 9.0); assert BLD.dispatch("claude-build.yml", {"spec": "x", "kind": "feature"}) is False and BLD.LAST["held"]
        _count(setting, 0.0); setting("MACHINE_LIMIT_USD", "40"); assert BLD.dispatch("claude-build.yml", {"spec": "x", "kind": "feature"}) is True


def test_a_hit_study_is_not_started_when_the_posts_need_the_time(setting, monkeypatch):
    from whatifs import models as M, outlier_lab as OL
    _planned(monkeypatch, films=10, shorts=5); setting("HIT_TEACHES_ON", "TRUE")
    monkeypatch.setattr(OL, "_kept_film", lambda hit: {"video_id": hit, "length_s": 100}); monkeypatch.setattr(OL, "_studied", lambda hit: None)
    monkeypatch.setattr(M, "ask_video", lambda *a, **k: pytest.fail("a study was started"))
    with time_machine.travel(NOW, tick=False):
        _count(setting, 9.0); assert OL.study_hit({"hit": "abc"}) is None


def test_the_look_ahead_of_a_private_repository_is_started_by_the_tick_and_only_with_room(setting, monkeypatch):
    job = _wf("lookahead.yml")["jobs"]["ahead"]
    assert not _says(job["if"], True, event="schedule") and _says(job["if"], False, event="schedule") and _says(job["if"], True, event="workflow_dispatch")
    went = []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": went.append(wf) or True); _planned(monkeypatch, films=2, shorts=0)
    third = NOW.replace(day=3)
    with time_machine.travel(third.replace(day=10), tick=False):
        _count(setting, 1.0, third.replace(day=10)); MT.look_ahead(third.replace(day=10))
    with time_machine.travel(third, tick=False):
        setting("MACHINE_TIME_STATE", ""); MT.look_ahead(third)          # not counted: nobody knows what is left
    assert went == [] and _held() == []
    with time_machine.travel(third, tick=False):
        _count(setting, 11.9, third); MT.look_ahead(third); assert went == []
        _count(setting, 1.0, third); MT.look_ahead(third); MT.look_ahead(third); assert went == ["lookahead.yml"]
    _count(setting, 1.0, third.replace(day=2)); MT.look_ahead(third.replace(day=2))
    _count(setting, 1.0, third, private=False); setting("MACHINE_WARN_SENT", ""); MT.look_ahead(third)
    assert went == ["lookahead.yml"]          # not before the 3rd, and never when public: the schedule does it


# ------------------------------------------------------------------ 2: the whole suite from spare money only
def test_the_whole_suite_is_asked_only_when_the_posts_are_held_back_first(setting, monkeypatch):
    _planned(monkeypatch, films=10, shorts=5); posted = []
    import requests
    monkeypatch.setattr(requests, "post", lambda url, **k: posted.append(k["json"]) or types.SimpleNamespace(status_code=204, text=""))
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setenv("GH_REPO", "o/r")
    with time_machine.travel(NOW, tick=False):
        for used, limit, private, road in ((0.0, "12", True, {}), (0.0, "40", True, {"road": "full"}), (30.0, "40", True, {}), (0.0, "40", False, {})):
            _count(setting, used, private=private); setting("MACHINE_LIMIT_USD", limit)
            assert MT.suite_full(NOW) is bool(road); assert BLD.dispatch("checks.yml", {}, ref="br") and posted[-1] == {"ref": "br", "inputs": road}
    _count(setting, 0.0); setting("MACHINE_LIMIT_USD", "40"); setting("MACHINE_TIME_STATE", ""); assert MT.suite_full(NOW) is False          # not counted: no


def test_the_build_asks_for_its_road():
    run = _wf("claude-build.yml")["jobs"]["report"]["steps"][-1]["run"]
    at = run.index("gh workflow run checks.yml")
    assert "whatifs.cli check_road" in run[:at] and '${ROAD:+-f "$ROAD"}' in run[at:].split("\n", 1)[0]


@pytest.mark.parametrize("may, line", [(True, "road=full"), (False, "road=bitten")])
def test_the_command_the_build_reads_prints_one_plain_line(monkeypatch, capsys, may, line):
    from whatifs import caretaker, cellmoves, cli, unwatched
    for mod, name in ((caretaker, "guard_settings"), (cellmoves, "first_job"), (unwatched, "check_spend")): monkeypatch.setattr(mod, name, lambda *a, **k: None)
    monkeypatch.setattr(MT, "suite_full", lambda *a: may); monkeypatch.setattr(sys, "argv", ["cli", "check_road"])
    cli.main()
    assert line in capsys.readouterr().out.split("\n")


def test_the_count_keeps_the_bitten_road_apart_from_the_whole_suite(setting, monkeypatch):
    setting("REPO_VISIBILITY", "private"); setting("MACHINE_COUNT_FROM", "2027-01-01T00:00:00Z")

    def job(name, mins, c="success"):
        return {"name": name, "started_at": "2027-01-12T01:00:00Z", "completed_at": core.iso(dt.datetime(2027, 1, 12, 1, tzinfo=UTC) + dt.timedelta(minutes=mins)),
                "labels": ["ubuntu-latest"], "runner_group_name": "GitHub Actions" if c != "skipped" else None, "status": "completed", "conclusion": c}

    jobs = {"1": [job("bitten", 45), job(FULL, 0, "skipped")], "2": [job(f"{FULL} ({i})", 150) for i in range(1, 7)] + [job("bitten", 0, "skipped")]}
    runs = [{"id": int(i), "name": "Checks", "status": "completed", "conclusion": "success", "created_at": "2027-01-12T01:00:00Z"} for i in jobs]
    monkeypatch.setattr(MT, "FAKE", False); monkeypatch.setattr(MT, "_VIS", [])
    monkeypatch.setattr(MT, "_get", lambda path, **p: {"private": True} if path == "" else
                        {"workflow_runs": runs if p.get("created") == "2027-01-12" else []} if path == "/actions/runs" else {"jobs": jobs[path.split("/")[3]]})
    monkeypatch.setenv("GH_REPO", "o/r"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "planted-not-a-token")
    st = MT.count(NOW)
    assert st["avg"]["bitten"] == [0.27] and st["avg"]["checks"] == [5.4]
    need = MT.reading(NOW)["need"]
    assert need["checks"] == pytest.approx(0.27) and need["build"] == pytest.approx(0.54 + 0.27) and need["suite"] == pytest.approx(5.4)


# ------------------------------------------------------------------ a practice month in private mode
FILM_DAYS = [1, 2, 4, 5, 7, 8, 10, 11, 13, 14, 16, 17, 19, 20, 22, 23, 25, 26, 28, 30]          # 20 long films
SHORT_DAYS = [1, 3, 6, 9, 12, 15, 18, 21, 24, 27, 29, 31]          # 12 Shorts
REPAIR_DAYS, BUILD_DAY = (6, 18), 12


class Month:
    """January 2027, private: GitHub's runs and jobs as they pile up, read by the real count; every gate is the pipeline's own."""
    def __init__(self, monkeypatch, setting, limit, film_min, clock_min, asks):
        self.runs, self.jobs, self.n, self.std, self.slim, self.films, self.shorts, self.went, self.took = {}, {}, 0, 0, 0, 0, 0, [], 0
        self.film_min, self.clock_min, self.asks, self.day, self.m = film_min, clock_min, asks, None, monkeypatch
        setting("TWO_SCREENS_ON", "TRUE"); setting("MACHINE_LIMIT_USD", limit); setting("MACHINE_COUNT_FROM", "2027-01-01T00:00:00Z"); setting("BUILDS_ON", "TRUE")
        from whatifs import governor as G, makeup as MU, shorts2 as SH2
        monkeypatch.setattr(G, "long_kept", lambda *a, **k: len(FILM_DAYS) - self.films)
        monkeypatch.setattr(MU, "on", lambda: True); monkeypatch.setattr(MU, "month_count", lambda *a, **k: len(SHORT_DAYS))
        monkeypatch.setattr(SH2, "made_this_month", lambda *a, **k: self.shorts)
        monkeypatch.setattr(MT, "FAKE", False); monkeypatch.setattr(MT, "_VIS", []); monkeypatch.setattr(MT, "_get", self.get)
        monkeypatch.setenv("GH_REPO", "o/r"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "planted-not-a-token"); monkeypatch.delenv("GH_MERGE_TOKEN", raising=False)
        monkeypatch.setattr(BLD, "_priced", lambda i: (i, None))          # the build's rupees have their own tests
        real = BLD.dispatch

        def dispatch(wf, inputs, ref="main"):
            ok = real(wf, inputs, ref)
            if ok: self.went.append((wf, self.day.day))
            return ok

        monkeypatch.setattr(BLD, "dispatch", dispatch)

    def get(self, path, **p):
        if path == "": return {"private": True, "visibility": "private"}
        if path == "/actions/runs": return {"workflow_runs": self.runs.get(p["created"], []) if p.get("page", 1) == 1 else []}
        return {"jobs": self.jobs[path.split("/")[3]]}

    def add(self, wf, *jobs):
        """One run: jobs as (name, minutes, on the small machine)."""
        self.n += 1; day = self.day.date().isoformat(); start = self.day.replace(hour=1)
        self.runs.setdefault(day, []).append({"id": self.n, "name": wf, "status": "completed", "conclusion": "success", "created_at": core.iso(start)})
        self.jobs[str(self.n)] = [{"name": name, "started_at": core.iso(start), "completed_at": core.iso(start + dt.timedelta(minutes=mins)), "runner_group_name": "GitHub Actions",
                                   "labels": ["ubuntu-slim" if slim else "ubuntu-latest"], "status": "completed", "conclusion": "success"} for name, mins, slim in jobs]
        for _n, mins, slim in jobs:
            if slim: self.slim += mins
            else: self.std += mins

    def change(self, repair):
        """What one repair or build that starts really takes: the bot's look, the builder, its report and the bitten check."""
        if repair: self.add("Repair Bot", ("repair", 3, False))
        self.add("Claude build", ("build", 35, False), ("report", 2, False)); self.add("Checks", ("already_green", 1, True), ("bitten", 45, False))
        self.took += (3 if repair else 0) + 35 + 2 + 45

    def live(self):
        for d in range(1, 32):
            self.day = dt.datetime(2027, 1, d, 12, 0, tzinfo=UTC)
            with time_machine.travel(self.day, tick=False):
                self.add("Pipeline", ("tick", 48, True), ("release", self.clock_min, False))
                seen = len(self.went); MT.each_tick(self.day)
                for wf, _d in self.went[seen:]:
                    if wf == "lookahead.yml": self.add("Look Ahead", ("ahead", 17, False)); self.took += 17
                    if wf == "claude-build.yml": self.change(False)
                MT.count(self.day)
                if self.asks and (d in REPAIR_DAYS or d == BUILD_DAY):
                    repair = d in REPAIR_DAYS
                    if BLD.request_build("REPAIR. boom" if repair else "a bigger title", "repair" if repair else "tweak"):
                        self.change(repair); MT.count(self.day)
                for days, kind, wf, job, mins, what in ((FILM_DAYS, "produce", "Pipeline", "produce", self.film_min, "films"), (SHORT_DAYS, "short", "Films", "special", 6, "shorts")):
                    if d in days and MT.room(kind, self.day)[0]:
                        self.add(wf, (job, mins, False)); setattr(self, what, getattr(self, what) + 1); MT.count(self.day)
        self.usd = round(self.std * 0.006 + self.slim * 0.002, 2); self.rs = round(self.usd * 117)
        started = [(wf, day) for wf, day in self.went if wf in ("claude-build.yml", "lookahead.yml")]
        print(f"practice month: 2-core {self.std} min, small {self.slim} min, USD {self.usd}, Rs {self.rs}; films {self.films}/20, Shorts {self.shorts}/12; "
              f"repairs and build took {self.took} 2-core min; started {started}; told {len(_held())}")
        return self


@pytest.mark.parametrize("case, limit, starts", [
    ("his budget of Rs 250 on top (USD 14.14)", "14.14", None),
    ("one tap more (USD 17)", "17", 3),
    ("USD 13.00, no room for a change", "13.0", 0),
])
def test_a_practice_month_no_post_is_missed(monkeypatch, setting, case, limit, starts):
    got = Month(monkeypatch, setting, limit, film_min=60, clock_min=10, asks=True).live()
    builds = [w for w, _d in got.went if w == "claude-build.yml"]
    assert (got.films, got.shorts) == (20, 12), case
    assert got.usd <= float(limit), (case, got.usd)
    if starts is None: assert 1 <= len(builds) <= 2 and len(_held()) == 1, (case, builds)
    else: assert len(builds) == starts and len(_held()) == (0 if starts == 3 else 1), (case, builds)


@pytest.mark.parametrize("asks", [False, True], ids=["nothing asked", "two repairs and a build asked"])
def test_the_month_of_the_daily_work_as_counted_the_repairs_take_nothing_from_the_posts(monkeypatch, setting, asks):
    """2,700 to 3,400 two-core minutes of daily work is more than USD 14.14 buys (2,356 minutes): posts are lost to that, and never one to a repair or a build."""
    assert 2700 <= 31 * (48 / 3 + 15) + len(FILM_DAYS) * 100 + len(SHORT_DAYS) * 6 <= 3400          # the planned daily work in two-core minutes
    got = Month(monkeypatch, setting, "14.14", film_min=100, clock_min=15, asks=asks).live()
    assert got.took == 0 and (got.films, got.shorts) == (12, 12), (got.took, got.films, got.shorts)
