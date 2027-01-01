"""K32 (30 Dec 2026): no job of a retired road can begin. The retired roads are the older weekly long video, a 3D story Short, a set of stories, a special, a case file and a cast reel (and with them
the month's compilation, the old script preview and the old cast's portraits). One week is walked with today's switches, as core.DEFAULTS ships them, and PAUSED FALSE: every schedule of .github/workflows
at its hour, every job those runs start, and every workflow a person starts by hand with its inputs left as they stand. Every other door is held open (the judge, the money, the uploads, the machines'
time), so only the roads' own switches stand in the way. The last test turns those switches on and walks again: the same walk then does begin them, so it can see them."""
import contextlib, datetime as dt, io, json, os, re, sys

import pytest, yaml

from whatifs import core

SHIPPED = {k: v[0] for k, v in core.DEFAULTS.items()}      # read before any fixture of the older tests touches them
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = dt.datetime(2027, 1, 11, 0, 7, tzinfo=dt.timezone.utc)      # a Monday; the week holds Saturday's old long slot and the reel day of the 16th
DAYS = 7
SWITCHES = ("STORY_ON", "STORY_3D_ON", "SET_ON", "SPECIALS_ON", "CASEFILES_ON", "COMPILATION_ON", "SHORTS_TRACK_ON", "SALVO_ON", "PREPROD_ON", "LADDER_ON", "COMIC_ON", "PAINTED_ON", "SCENE_ON", "PAUSED", "JOINED_ON", "DEEP_TRIAL_ON", "BAIT_CLIP_ON")
# where each retired road begins its real work, after its own gates
BEGINNINGS = (("the older weekly long video", "whatifs.room", "run_room"), ("the older weekly long video", "whatifs.sampler", "draw"),
              ("a 3D story Short", "whatifs.storyrun", "_run"), ("a 3D story Short's pictures", "whatifs.freepics", "place"),
              ("a set of stories", "whatifs.setplan", "plan"), ("a set of stories", "whatifs.setplan", "write_film"), ("a set of stories", "whatifs.setfilm", "_film"), ("a joined film", "whatifs.joinfilm", "run"),
              ("a special or a cast reel", "whatifs.specials", "concept"), ("a case file or the month's compilation", "whatifs.spinoff", "_on_youtube"),
              ("the old cast's portraits", "whatifs.sheets", "style_samples"), ("the old cast's portraits", "whatifs.sheets", "run"))
NEVER_STARTED = {"preview.yml", "sheets.yml"}
OLD_KINDS = {"cast_intro", "special", "casefiles", "compilation", "short"}


class Began(BaseException):
    """A retired road got past its gates (BaseException: no job's own catch may swallow it)."""


def _workflows():
    out = {}
    for name in sorted(os.listdir(os.path.join(ROOT, ".github", "workflows"))):
        with open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8") as f: doc = yaml.safe_load(f)
        out[name] = doc.get("on", doc.get(True))
    return out


def _cron_hits(expr, at):
    """The five fields of a GitHub cron (lists and * only, as this repository writes them), UTC."""
    fields = expr.split(); now = (at.minute, at.hour, at.day, at.month, (at.weekday() + 1) % 7)
    assert len(fields) == 5 and all(re.fullmatch(r"\*|\d+(,\d+)*", f) for f in fields), expr
    return all(f == "*" or v in [int(x) for x in f.split(",")] for f, v in zip(fields, now))


# what each scheduled workflow runs on the whatifs command line (its yaml says the same: test_every_schedule_is_walked)
SCHEDULED = {"pipeline.yml": [["tick"]], "learn.yml": [["learn"]], "trends.yml": [["trends"]], "brief.yml": [["brief"]]}
NO_COMMAND = {"keepalive.yml", "lookahead.yml"}      # they run tests and git, no job of a road


class Week:
    def __init__(self, monkeypatch, tmp_path, switches):
        from whatifs import builds, contract, ladder, launch, machine_time, publicdoor, shorts2, cli
        self.mp, self.cli, self.began, self.started, self.answers, self.clock = monkeypatch, cli, [], [], [], [START]
        self.output = tmp_path / "out.txt"
        core._store = core.LocalStore(str(tmp_path / "week.json")); core._store.ensure_tabs(); core._settings_cache = None
        for k in SWITCHES: monkeypatch.setitem(core.DEFAULTS, k, (SHIPPED[k], core.DEFAULTS[k][1]))
        for k, v in (("PAUSED", "FALSE"), ("SCENE_FELT_OK", "TRUE"), ("GEMINI_FUNDED_USD", "1000"), ("API_AUDIT_STATUS", "approved"), ("VOICE", "A")): core.set_setting(k, v)
        now = lambda: self.clock[0]
        for m in list(sys.modules.values()):
            if str(getattr(m, "__name__", "")).startswith("whatifs") and callable(getattr(m, "now_utc", None)): monkeypatch.setattr(m, "now_utc", now)
        for mod, name, answer in ((publicdoor, "judge_ready", lambda *a, **k: (True, "")), (publicdoor, "felt_lock", lambda *a, **k: ""), (publicdoor, "youtube_refuses", lambda *a, **k: ""),
                                  (launch, "uploads_open", lambda *a, **k: True), (launch, "lock_state", lambda *a, **k: "off"), (launch, "due_check", lambda *a, **k: False),
                                  (contract, "_channel_lock", lambda *a, **k: ""), (machine_time, "room", lambda *a, **k: (True, "")),
                                  (ladder, "gate", lambda *a, **k: (True, "", None)), (shorts2, "masters_ready", lambda *a, **k: True)):
            monkeypatch.setattr(mod, name, answer)
        def dispatch(workflow, inputs, ref="main"):
            self.started.append((workflow, dict(inputs))); return True
        monkeypatch.setattr(builds, "dispatch", dispatch)
        from whatifs import spinoff      # enough old films lie there for a countdown and a compilation, so that only the switches refuse them
        cases = [{"episode_id": f"EP{i}", "slot_et": "2026-12-05T16:00:00Z", "yt_id": f"y{i}", "title": f"t{i}", "status": "LIVE"} for i in range(12)]
        for name in ("eligible", "month_cases", "pick_cases"): monkeypatch.setattr(spinoff, name, lambda *a, **k: list(cases))
        import importlib
        for road, module, name in BEGINNINGS:
            def begin(*a, _road=road, _at=f"{module}.{name}", **k):
                raise Began(f"{_road} began at {_at}")
            monkeypatch.setattr(importlib.import_module(module), name, begin)
        for job in ("tick", "learn"): self.run([job])      # a Sheet's one-time moves run with its first tick and its first daily job; what the case sets is set after them
        for k, v in switches.items(): core.set_setting(k, v)
        del self.began[:], self.started[:]

    def run(self, argv):
        """One job of the command line, as a workflow runs it; a retired road that gets past its gates is written down. Returns what the job handed on (GITHUB_OUTPUT)."""
        self.mp.setattr(sys, "argv", ["whatifs.cli", *argv]); self.mp.setenv("GITHUB_OUTPUT", str(self.output)); self.output.write_text("", encoding="utf-8")
        core._settings_cache = None
        try: self.cli.main()
        except Began as x: self.began.append((str(x), " ".join(argv), core.iso(self.clock[0])))
        except SystemExit: pass
        return dict(line.split("=", 1) for line in self.output.read_text(encoding="utf-8").splitlines() if "=" in line)

    def follow(self, done, seen):
        """Every job the clock started is run too, once for each kind a day."""
        while done < len(self.started):
            workflow, inputs = self.started[done]; done += 1
            key = (workflow, json.dumps(inputs, sort_keys=True), self.clock[0].date())
            if key in seen: continue
            seen.add(key)
            if workflow == "special.yml": self.run(["special", "--kind", inputs.get("kind") or "special"])
            elif workflow == "preprod.yml": self.run(["preprod"])
            elif workflow == "trends.yml": self.run(["trends"])
            elif workflow == "preview.yml": self.run(["preview"])
            elif workflow == "sheets.yml": self.run(["sheets"])
        return done

    def walk(self, days=DAYS):
        flows = _workflows(); crons = {w: [c["cron"] for c in (on or {}).get("schedule") or []] for w, on in flows.items() if isinstance(on, dict)}
        done, seen, at, end = 0, set(), START, START + dt.timedelta(days=days)
        while at < end:
            for workflow, argvs in SCHEDULED.items():
                if any(_cron_hits(c, at) for c in crons[workflow]):
                    self.clock[0] = at
                    for argv in argvs:
                        if "--check" not in argv:
                            got = self.run(argv)
                            if got.get("slot"): self.run(["produce", got["slot"]])      # pipeline.yml's own next job
                            continue
                        said = io.StringIO()      # the small machine's look: the reel's own job runs only when it says yes
                        with contextlib.redirect_stdout(said): self.run(argv)
                        self.answers.append((said.getvalue().strip().splitlines() or [""])[-1])
                        if self.answers[-1] == "yes": self.run([a for a in argv if a != "--check"])
                    done = self.follow(done, seen)
            at += dt.timedelta(minutes=1)
        return self


def test_every_schedule_is_walked():
    """A workflow that gets a clock of its own is added to the walk, and each command walked is the one its yaml runs."""
    clocked = {w for w, on in _workflows().items() if isinstance(on, dict) and on.get("schedule")}
    assert clocked == set(SCHEDULED) | NO_COMMAND
    for workflow, argvs in SCHEDULED.items():
        with open(os.path.join(ROOT, ".github", "workflows", workflow), encoding="utf-8") as f: text = f.read()
        for argv in argvs: assert "python -m whatifs.cli " + " ".join(argv) in text, (workflow, argv)


ROADS_TODAY = [{}, {"COMIC_ON": "TRUE", "PAINTED_ON": "TRUE", "SCENE_ON": "TRUE"}]


@pytest.mark.parametrize("switches", ROADS_TODAY, ids=["as it ships", "the painted films switched on"])
def test_a_week_of_the_clock_begins_no_retired_road(monkeypatch, tmp_path, switches):
    w = Week(monkeypatch, tmp_path, switches)
    from whatifs import comicfilm, scenecut      # today's road is not walked into: its own tests draw its films
    monkeypatch.setattr(comicfilm, "run", lambda *a, **k: {"ok": False}); monkeypatch.setattr(comicfilm, "write_ahead", lambda *a, **k: {})
    monkeypatch.setattr(scenecut, "run", lambda *a, **k: {"ok": False})
    w.walk()
    assert w.began == []
    assert not [x for x in w.started if x[0] == "special.yml" and x[2:] and x[2] == "schedule"] and set(w.answers) <= {"no"}, "no clock starts the films job"
    assert not [x for x in w.started if x[0] in NEVER_STARTED]
    assert not [x for x in w.started if x[0] == "special.yml" and x[1].get("kind") in OLD_KINDS], w.started
    st = core.store()
    assert st.rows("Episodes") == [], "the older weekly long video has a row for every film it begins"
    assert [r for r in st.rows("Specials") if r.get("kind") in ("special", "cast_intro", "casefiles", "compilation") or (r.get("kind") == "setfilm" and r.get("format") != "comic")] == []


BY_HAND = [("special.yml", None), ("preview.yml", ["preview"]), ("sheets.yml", ["sheets"]), ("pipeline.yml", ["produce", "2027-01-16T16:00:00Z"])]


@pytest.mark.parametrize("workflow, argv", BY_HAND, ids=[w for w, _a in BY_HAND])
def test_a_job_started_by_hand_with_its_inputs_left_as_they_stand_begins_no_retired_road(monkeypatch, tmp_path, workflow, argv):
    w = Week(monkeypatch, tmp_path, {})
    if argv is None:
        kind = _workflows()[workflow]["workflow_dispatch"]["inputs"]["kind"]["default"]
        argv = ["special", "--kind", kind]
        assert kind not in OLD_KINDS
    w.run(argv)
    assert w.began == []


@pytest.mark.parametrize("argv", [["special", "--kind", k] for k in ("cast_intro", "special", "casefiles", "compilation", "short")] + [["freepics", "place take-back"]], ids=lambda a: a[-1])
def test_a_retired_kind_asked_for_by_name_begins_nothing(monkeypatch, tmp_path, argv):
    w = Week(monkeypatch, tmp_path, {})
    w.run(argv)
    assert w.began == []


def test_the_walk_does_see_a_retired_road_when_its_switch_is_on(monkeypatch, tmp_path):
    """The same walk with the older roads switched on begins them: a walk that could begin nothing would prove nothing."""
    from whatifs import publicdoor      # the older long kinds have a second lock, the judge's own list: it is opened here alone
    monkeypatch.setattr(publicdoor, "JUDGED_KINDS", publicdoor.JUDGED_KINDS + publicdoor.OLD_LONGS)
    w = Week(monkeypatch, tmp_path, {"STORY_ON": "FALSE", "SPECIALS_ON": "TRUE", "CASEFILES_ON": "TRUE", "LADDER_ON": "FALSE"}).walk()
    roads = {b.split(" began at ")[0] for b, _argv, _at in w.began}
    assert {"the older weekly long video", "a case file or the month's compilation"} <= roads, (roads, w.started[:12], w.answers)


def test_the_walk_does_see_a_3d_story_and_a_set_when_their_switches_are_on(monkeypatch, tmp_path):
    from whatifs import setplan; monkeypatch.setattr(setplan, "from_file", lambda: {"id": "set-one"})      # the two sets in files are too dear since storyrun.LOOK_TOK, measured on 1 Jan 2027: a look had been counted at a third of its price; what a set costs has its own tests
    w = Week(monkeypatch, tmp_path, {"STORY_3D_ON": "TRUE", "SET_ON": "TRUE"}).walk(days=1)      # one day: with sets on, every tick reads the set's papers
    roads = {b.split(" began at ")[0] for b, _argv, _at in w.began}
    assert {"a 3D story Short", "a set of stories"} <= roads, (roads, w.started[:12])
