"""SECRETS AND HOLES, EVERY MONTH (the last rows, order 9, 23 Dec 2026): the month's public job logs and stored files are read for keys and private details. What is printed is the file, the line and the
NAME of the pattern, never the match; a find is one card with what to do, no find is nothing. The words of his own name come from a secret or not at all. The workflows are read for holes on every
change (zizmor, offline, pinned; a tool that cannot be fetched only warns). The planted "keys" are put together here: none stands in the repository. Offline."""
import inspect
import io
import json
import os
import re
import zipfile

import pytest
import yaml

from tools import logscan as LS
from whatifs import caretaker as CTK, core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
X = "Ab3" * 20
PLANTED = {"google_api_key": "AI" + "za" + X[:35], "google_token": "ya" + "29." + X[:30], "google_refresh": "1/" + "/0" + X[:40], "openai_key": "s" + "k-" + X[:30], "claude_key": "s" + "k-ant-" + X[:20],
           "github_token": "gh" + "p_" + X[:36], "meta_token": "E" + "AA" + X[:40], "private_key": "-----BEGIN RSA " + "PRIVATE KEY-----", "email": "some.body" + "@" + "mail-host.org",
           "sheet": "spreadsheets/" + "d/" + X[:44], "drive": "drive.google" + ".com/file/d/" + X[:33], "phone": "+91 98" + "765 43210"}
QUIET = ["+" + "@" + "pytest.fixture", "git" + "@" + "github.com:some/repo", "41898282+github-actions[bot]" + "@" + "users.noreply.github.com", "someone@example.com", "commit 0123456789abcdef0123456789abcdef01234567", "2026-12-23T05:10:11.1234567Z ok", "drive:x", "sk-learn", "run 20481234567"]


@pytest.mark.parametrize("name", sorted(PLANTED))
def test_each_kind_is_found_and_never_printed(name, tmp_path, capsys):
    f = tmp_path / "job.txt"; f.write_text("a line\nkey = " + PLANTED[name] + " end\n"); assert LS.main([str(f)]) == 1
    out = capsys.readouterr().out; assert "job.txt:2: " in out and name in out and PLANTED[name] not in out and PLANTED[name][5:20] not in out


def test_ordinary_lines_are_quiet_and_his_name_comes_from_a_secret_only(tmp_path, monkeypatch, capsys):
    f = tmp_path / "job.txt"; f.write_text("\n".join(QUIET) + "\nmade by Zork Quux\n"); monkeypatch.delenv("LOGSCAN_WORDS", raising=False); assert LS.main([str(f)]) == 0
    monkeypatch.setenv("LOGSCAN_WORDS", "zork quux, blip"); assert LS.main([str(f)]) == 1; out = capsys.readouterr().out; assert f":{len(QUIET) + 1}: his_word" in out and "zork" not in out.lower()


def zipped(**files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for k, v in files.items(): z.writestr(k.replace("__", "/"), v)
    return b.getvalue()


class Hub:
    """GitHub as the reader asks it: two runs, one of them with a broken log, one stored file and one film too big to be a text."""
    def __init__(self, line="all is well"): self.line, self.asked = line, []
    def private(self): return self.line == "private"
    def runs(self, since): return [{"id": 11, "name": "Pipeline", "created_at": "2026-12-20T05:00:00Z"}, {"id": 12, "name": "Special", "created_at": "2026-12-19T05:00:00Z"}]
    def artifacts(self, since): return [{"id": 5, "run": 12, "name": "record", "size": 2000}, {"id": 6, "run": 12, "name": "film", "size": 9 * 10 ** 8}]
    def get(self, path):
        self.asked.append(path)
        return {"/actions/runs/11/logs": zipped(**{"0_tick.txt": self.line, "film.mp4": b"\0\1" + self.line.encode()}), "/actions/runs/12/logs": b"no zip", "/actions/artifacts/5/zip": zipped(**{"a__note.json": "x\n" + self.line})}[path]


def test_the_month_is_read_run_by_run_and_a_broken_file_stops_nothing(tmp_path, capsys):
    out = tmp_path / "finds.json"; hub = Hub("k=" + PLANTED["github_token"]); LS.month(str(out), hub, pace=0); d = json.load(open(out))
    assert sorted((f["run"], f["name"], f["line"]) for f in d["finds"]) == [(11, "github_token", 1), (12, "github_token", 2)] and d["read"] == 2 and d["unread"] == 1 and "/actions/artifacts/6/zip" not in hub.asked
    said = capsys.readouterr().out; assert "2" in said and "note.json" not in said and PLANTED["github_token"] not in said + open(out).read()      # that job's own log is public too: the places stand on his card only
    hub = Hub("private"); LS.month(str(out), hub, pace=0); assert hub.asked == [] and json.load(open(out))["finds"] == []      # a private repository's logs are open to nobody: nothing is read, no machine time is spent


def card(tmp_path, *finds, month="2026-12"):
    p = tmp_path / "f.json"; p.write_text(json.dumps({"month": month, "read": 3, "unread": 0, "finds": [dict(f) for f in finds]})); return CTK.log_card(str(p))


def test_a_find_is_one_card_with_what_to_do_and_no_find_is_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("GH_REPO", "some/repo"); assert card(tmp_path) == "" and core.store().rows("Owner_Actions") == []
    a, b = {"run": 11, "file": "0_tick.txt", "line": 4, "name": "google_api_key"}, {"run": 12, "file": "note.json", "line": 2, "name": "email"}; card(tmp_path, a, a, b); card(tmp_path, a)
    r, = core.store().rows("Owner_Actions"); t = r["text"]; assert r["kind"] == "log_look" and "Google" in t and "e-mail" in t and "https://github.com/some/repo/actions/runs/11" in t and "Delete all logs" in t and "new key" in t
    card(tmp_path, b, month="2027-01"); t = core.store().rows("Owner_Actions")[-1]["text"]; assert "new key" not in t and "Delete all logs" in t      # only a private detail: no key to change
    assert set(LS.PATTERNS) | {"his_word"} == set(LS.PLAIN) and all(v[1] in ("key", "private") for v in LS.PLAIN.values())


def flow(name): return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))


def test_the_monthly_job_holds_no_key_while_it_reads():
    w = flow("logscan.yml"); on = w.get("on") or w.get(True); assert re.fullmatch(r"\d+ \d+ \d+ \* \*", on["schedule"][0]["cron"]) and w["permissions"] == {"contents": "read", "actions": "read"}
    job, = w["jobs"].values(); read = next(s for s in job["steps"] if "tools/logscan.py" in str(s.get("run"))); tell = next(s for s in job["steps"] if "logcard" in str(s.get("run")))
    assert set(read["env"]) == {"GH_TOKEN", "LOGSCAN_WORDS"} and "SHEET_ID" in tell["env"] and "env" not in job and "SHEET_ID" not in read["env"] and "upload-artifact" not in json.dumps(job)
    assert job["timeout-minutes"] >= 1 + LS.MOST * LS.PACE_S / 60 + 20 and 3600 / LS.PACE_S <= 600            # its own pace leaves the hourly job its part of GitHub's 1,000 requests an hour


def test_no_stored_file_is_kept_longer_than_two_weeks_and_the_holes_are_looked_for_on_every_change():
    for n in os.listdir(os.path.join(ROOT, ".github", "workflows")):
        for d in re.findall(r"retention-days:\s*(\d+)", open(os.path.join(ROOT, ".github", "workflows", n), encoding="utf-8").read()): assert int(d) <= 14, n
    job = flow("checks.yml")["jobs"]["guard_and_rehearsal"]; step, = [x for x in job["steps"] if "zizmor" in str(x.get("run"))]; run = step["run"]; assert "matrix.shard == 1" in step["if"] and "env" not in step
    assert re.search(r"zizmor==\d+\.\d+\.\d+", run) and "--offline" in run and "--min-severity high" in run and "::warning::" in run and "exit 0" in run and "--config zizmor.yml .github/" in run
    cfg = yaml.safe_load(open(os.path.join(ROOT, "zizmor.yml"), encoding="utf-8")); assert cfg["rules"]["unpinned-uses"]["config"]["policies"]["*"] == "hash-pin" and set(cfg["rules"]) == {"unpinned-uses", "dangerous-triggers"}
    b, p = flow("claude-build.yml"), flow("preview.yml"); assert b["permissions"] == {} and p["permissions"] == {"contents": "read"} and "permissions" not in p["jobs"]["preview"] and p["jobs"]["decide"]["permissions"]["issues"] == "write"
    assert all("permissions" in j for j in b["jobs"].values()) and b["jobs"]["build"]["permissions"]["pull-requests"] == "write"
    assert "month(" in inspect.getsource(LS.main)
