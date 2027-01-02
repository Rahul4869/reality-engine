"""K84: the strangers' line is used or not paid, and constraints.txt renews itself once a month. No keys, no network."""
import os, types
import pytest, yaml
from whatifs import comicwrite as CW
from tests.test_comicwrite import IDEA, LOSS, RULE, Writer, spine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TELL = ("A mother had one night left with her boy. The river lord wanted him by dawn. So the boy walked into the water and told it to stand. "
        "It stood. The lord stepped back, and the whole river ran up the hill.")
OK = {"retell": "a man and a kettle", "rule": RULE, "loss": LOSS, "leave": 0, "next": ""}
FIRST, SECOND = dict(OK, leave=4, next="why the kettle"), dict(OK, next="who owns the kettle at the end")
STOP = {"stop": "It stood.", "why": "nothing happens", "know": "does he win"}
NONE = {"stop": "", "why": "", "know": "what next"}


@pytest.fixture(autouse=True)
def _told(monkeypatch, setting):
    from whatifs import telling as TL
    setting("TELLING_ON", "TRUE"); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0); monkeypatch.setattr(TL, "first", lambda *a: "")      # the road that plots before it tells
    monkeypatch.setattr(CW, "_in_cast", lambda name: None)      # the made-up plot's people are not our small stage's, which matters only while not painted
    monkeypatch.setattr(TL, "paper", lambda text, spine, purse, ask, book: (TL.fit(text, [{"say": text, "who": "", "place": "river", "seen": "water"}]), []))


def write(tmp_path, setting, painted, reader, second=SECOND):
    setting("PAINTED_ON", painted); asked = []
    class Told(Writer):
        def __call__(self, role, prompt, **kw):
            asked.append((kw.get("step"), prompt))
            if kw.get("step") == "telling": self.log.append((role, "telling")); return {"telling": TELL}
            if kw.get("step") == "telling_reader": self.log.append((role, "telling_reader")); return dict(reader)
            if kw.get("step") == "telling_mend": self.log.append((role, "telling_mend")); return {"old": "It stood.", "new": "It stood like a wall."}
            return super().__call__(role, prompt, **kw)
    w = Told(strangers=[FIRST, FIRST, second, second])
    CW.write(IDEA, "E1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    return [s for _r, s in w.log], asked


def prompts(asked, step): return [p for s, p in asked if s == step]


def test_not_painted_the_second_look_goes_into_the_tellings_one_mend(tmp_path, setting):
    steps, asked = write(tmp_path, setting, "FALSE", STOP)
    assert steps.count("strangers") == 4 and "who owns the kettle at the end" in prompts(asked, "telling_mend")[0]
    second = [k for k, s in enumerate(steps) if s == "strangers"][2]
    assert steps.index("telling_reader") < second < steps.index("telling_mend")      # asked only as the mend is bought


def test_not_painted_and_no_mend_the_second_look_is_not_paid(tmp_path, setting):
    steps, _asked = write(tmp_path, setting, "FALSE", NONE)
    assert steps.count("strangers") == 2 and "telling_mend" not in steps


def test_a_second_look_that_cannot_be_read_holds_nothing(tmp_path, setting):
    steps, asked = write(tmp_path, setting, "FALSE", STOP, second={"retell": ""})
    assert "telling_mend" in steps and "ALSO STUMBLED" not in prompts(asked, "telling_mend")[0]


def test_a_second_look_ordered_at_half_price_is_waited_for(tmp_path, setting, monkeypatch):
    from whatifs import models as M
    setting("STORY_HALF_PRICE_ON", "TRUE"); setting("BATCH_ON", "TRUE")
    def out(*a, **k): raise M.BatchLater("the order is out")
    monkeypatch.setattr(M, "ask_batch", out)
    purse = CW.Purse("E1", spent=lambda ep: 0.0, keep=0.0, stop=9999.0); book = CW.Book("E1", work=str(tmp_path))
    with CW.half_price("p1"), pytest.raises(M.BatchLater):      # swallowed, the order is paid and the mend goes out without its notes
        CW.second_look(spine(), purse, lambda role, prompt, **kw: dict(SECOND), book, "E1")
    assert not book.has("strangers2")


def test_painted_is_as_before_the_teller_reads_the_second_look(tmp_path, setting):
    steps, asked = write(tmp_path, setting, "TRUE", NONE)
    assert steps.count("strangers") == 4 and "who owns the kettle at the end" in prompts(asked, "telling")[0]


# ------------------------------------------------------------------ constraints.txt
def workflow():
    with open(os.path.join(ROOT, ".github", "workflows", "lookahead.yml"), "rb") as f: raw = f.read()
    assert b"\r" not in raw and raw.isascii()
    return yaml.safe_load(raw)


def test_one_monthly_job_that_proves_before_it_offers_and_raises_no_alarm():
    y = workflow(); assert list(y["jobs"]) == ["ahead", "renew"] and y[True]["schedule"] == [{"cron": "40 2 3 * *"}] and "workflow_dispatch" in y[True]
    j = y["jobs"]["renew"]; runs = "\n".join(s.get("run", "") for s in j["steps"])
    assert j["continue-on-error"] is True and "private" in j["if"] and "refs/heads/main" in j["if"]
    order = [runs.index(x) for x in ("renew make", "--constraint=constraints.txt", "lock.py speak", "lock.py hear", "cli rehearsal", "renew offer")]
    assert order == sorted(order) and "||" not in runs[order[1] - 200:order[2]]      # no way out to other versions
    assert "merge" not in runs and "secrets." not in str(j) and "last_error" not in str(j)
    assert [s["run"] for s in j["steps"] if "GH_TOKEN" in (s.get("env") or {})] == ["gh auth setup-git\npython -m tools.renew offer\n"]


def offer(monkeypatch, tmp_path, green, open_pr):
    from tools import renew as R, repair as REP
    did = []
    def run(*a, check=True):
        did.append(a)
        return types.SimpleNamespace(returncode=0, stdout=f"{open_pr}\n" if a[:3] == ("gh", "pr", "list") else "", stderr="")
    monkeypatch.setattr(R, "_run", run); monkeypatch.setattr(REP, "_suite_green", lambda br, wait: did.append(("suite", br)) or green)
    monkeypatch.setattr(R, "today", lambda: {"av": "1.0"}); monkeypatch.setattr(R.L, "kept", lambda *a: {"av": "2.0"})
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "record")); monkeypatch.setenv("GITHUB_RUN_ID", "7")
    return R.offer(), did


@pytest.mark.parametrize("open_pr, verb", [("", "create"), ("12", "edit")])
def test_green_opens_one_pull_request_and_next_month_updates_it(monkeypatch, tmp_path, open_pr, verb):
    rc, did = offer(monkeypatch, tmp_path, True, open_pr); gh = [a[2] for a in did if a[:2] == ("gh", "pr")]
    assert rc == 0 and gh == ["list", verb] and ("git", "push", "--force", "origin", "HEAD:refs/heads/lock/renew") in did
    assert did.index(("suite", "lock-try-7")) < did.index(("git", "push", "--force", "origin", "HEAD:refs/heads/lock/renew"))
    assert did[-1] == ("git", "push", "origin", "--delete", "lock-try-7") and not any("merge" in a for a in did)


def test_red_keeps_todays_list_and_names_the_library_in_one_line(monkeypatch, tmp_path):
    rc, did = offer(monkeypatch, tmp_path, False, "")
    assert rc == 1 and not [a for a in did if a[:1] == ("gh",) or "--force" in a] and did[-1][:4] == ("git", "push", "origin", "--delete")
    said = (tmp_path / "record").read_text(encoding="utf-8").splitlines(); assert len(said) == 1 and "av 1.0 -> 2.0" in said[0]


def test_a_list_that_cannot_be_made_names_the_library_and_changes_nothing(monkeypatch, tmp_path):
    from tools import renew as R
    monkeypatch.setattr(R.subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=1, stdout="", stderr="ERROR: No matching distribution found for abc==9\n"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "record")); before = R.L.kept()
    assert R.make(str(tmp_path)) == 1 and R.L.kept() == before and "abc==9" in (tmp_path / "record").read_text(encoding="utf-8")


def test_torch_stays_at_todays_number(monkeypatch, tmp_path):
    from tools import lock as L
    said = []
    monkeypatch.setattr(L, "_room", lambda at: "py"); monkeypatch.setattr(L, "_run", lambda *a, **k: said.append(a)); monkeypatch.setattr(L, "_freeze", lambda py: {})
    L.make(str(tmp_path), keep_torch=True); want = "torch==" + L.kept()["torch"]
    assert want in said[0] and want in said[1]
