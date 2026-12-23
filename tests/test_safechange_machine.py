"""SAFECHANGE point 4 (22 Dec 2026): the machine under the code - its image, Python and packages are named exactly; once a month a free job tries the newest;
green for the second month (or an end date nearer than 120 days) = one pull request with its checks; red = noted, nothing changes. Offline: GitHub is a stand-in."""
import datetime as dt
import glob, json, os, re, shutil
import pytest
import yaml
from whatifs import core, drift as DR, builds as BLD
from tests import safechange_kit as K
from tools import newest as NW

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARCH = dt.datetime(2027, 3, 9, 3, 0, tzinfo=dt.timezone.utc)
TRY = ("newest.yml", "try")


def _jobs(root):
    for f in sorted(glob.glob(os.path.join(root, ".github", "workflows", "*.yml"))):
        for n, j in (yaml.safe_load(open(f, encoding="utf-8")).get("jobs") or {}).items(): yield (os.path.basename(f), n), j
def _pip(job): return [seg for s in job.get("steps") or [] for seg in re.findall(r"pip install([^&;|\n#]*)", str(s.get("run") or ""))]
def _v(s): return [int(x) for x in re.findall(r"\d+", s.split("+")[0])]


def rules(root):
    """What breaks the rule of the exact machine under `root`; [] = every job names it."""
    here, lock, bad = NW.current(root), NW.read_lock(open(os.path.join(root, NW.LOCK), encoding="utf-8").read()), []
    for key, j in _jobs(root):
        if key == TRY: continue
        if j["runs-on"] not in (here["image"], "ubuntu-slim"): bad.append((key, j["runs-on"]))
        for s in j.get("steps") or []:
            if str(s.get("uses") or "").startswith("actions/setup-python@") and s["with"]["python-version"] != here["python"]: bad.append((key, s["with"]))
            m = re.match(r"(actions/[\w-]+)@v(\d+)$", str(s.get("uses") or ""))
            if m and here["actions"][m.group(1)] != int(m.group(2)): bad.append((key, s["uses"]))
        bad += [(key, seg) for seg in _pip(j) if "--constraint=" + NW.LOCK not in seg.split()]
    for name, spec in NW.needs(root).items():
        if name not in lock: bad.append((name, "not in the lock")); continue
        for op, x in re.findall(r"(>=|<=|<)([\d.]+)", spec):
            a, b = _v(lock[name]), _v(x); n = max(len(a), len(b)); a += [0] * (n - len(a)); b += [0] * (n - len(b))
            if not {">=": a >= b, "<=": a <= b, "<": a < b}[op]: bad.append((name, lock[name], spec))
    return bad


# ------------------------------------------------------------------ (a) named exactly
def test_every_job_names_its_image_its_python_and_the_exact_packages():
    here = NW.current(ROOT); assert re.fullmatch(r"ubuntu-\d\d\.04", here["image"]) and re.fullmatch(r"3\.\d+", here["python"])
    assert rules(ROOT) == []
    need = NW.needs(ROOT); assert {"numpy", "torch", "kokoro", "pytest", "python-docx", "skia-python", "cryptography"} <= set(need) and len(NW.read_lock(open(os.path.join(ROOT, NW.LOCK)).read())) > 60
    assert dict(_jobs(ROOT))[TRY]["runs-on"] == "ubuntu-latest"          # the one job that is meant to meet the newest image


def test_a_lock_holds_exact_versions_and_nothing_else():
    assert NW.read_lock("# made\nnumpy==2.0.2\ntorch==2.15.0+cpu\n") == {"numpy": "2.0.2", "torch": "2.15.0+cpu"}
    for evil in ("numpy>=2", "--index-url https://x.invalid/simple", "foo @ https://x.invalid/foo.whl", "-e .", "numpy==2.0.2 ; python_version < '4'", "numpy==*"):
        with pytest.raises(ValueError): NW.read_lock("numpy==2.0.2\n" + evil + "\n")


# ------------------------------------------------------------------ (b) the monthly trial
def test_the_trial_is_monthly_free_and_holds_no_key():
    y = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "newest.yml"), encoding="utf-8")); t, o = y["jobs"]["try"], y["jobs"]["offer"]
    assert re.fullmatch(r"\d+ \d+ \d+ \* \*", y[True]["schedule"][0]["cron"]) and t["permissions"] == {"contents": "read"} and "secrets." not in json.dumps(t) and "github.token" not in json.dumps(t)
    assert all(s.get("with", {}).get("persist-credentials") is False for s in t["steps"] if str(s.get("uses")).startswith("actions/checkout"))
    reh = next(s for s in t["steps"] if "whatifs.cli rehearsal" in str(s.get("run"))); assert reh["env"]["WI_FAKE"] == "1" and reh["env"]["WI_SMALL"] == "1" and "continue-on-error" not in reh
    assert o["needs"] == "try" and "always()" not in str(o.get("if")) and o["steps"][0]["with"]["ref"] == "main"      # red = the offer never runs; the job with the keys runs main's own code
    assert "out/" not in " ".join(_pip(o)) and any("tools/newest.py offer" in str(s.get("run")) for s in o["steps"])      # ... on the packages in use, never on those just tried
    assert y["name"] not in yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "repair.yml"), encoding="utf-8"))[True]["workflow_run"]["workflows"]      # a red trial buys no repair


@pytest.fixture
def tree(tmp_path, fresh_store, monkeypatch):
    """The repository's own machine lines in a folder, a green trial's answer beside them, and a GitHub that writes down what it is asked."""
    root = tmp_path / "repo"; shutil.copytree(os.path.join(ROOT, ".github"), root / ".github"); (root / "tools").mkdir()
    for f in (NW.LOCK, "requirements.txt", "tools/judge_requirements.txt"): shutil.copy(os.path.join(ROOT, f), root / f)
    out = tmp_path / "out"; out.mkdir(); lock = (root / NW.LOCK).read_text()
    (out / NW.LOCK).write_text(re.sub(r"(?m)^requests==.*$", "requests==2.99.0", lock)); (out / "move.json").write_text(json.dumps({"image": "ubuntu-26.04", "python": "3.12", "actions": {"actions/checkout": 9}}))
    gh = {"runs": [], "pulls": [], "sent": []}
    def api(method, path, body=None):
        if method == "GET" and path.startswith("actions/workflows/newest.yml/runs"): return {"workflow_runs": gh["runs"]}
        if method == "GET" and path.startswith("pulls"): return gh["pulls"]
        if method == "GET": return {"object": {"sha": "abc"}, "tree": {"sha": "t0"}}
        gh["sent"].append((method, path, body)); return {"sha": "s" + str(len(gh["sent"])), "number": 77, "html_url": "u"}
    monkeypatch.setattr(NW, "_api", api); monkeypatch.setattr(BLD, "dispatch", lambda wf, inp, ref="main": gh["sent"].append(("RUN", wf, ref)) or True)
    monkeypatch.setattr(DR, "machine_ends", lambda get=None: {"Python 3.11": "2027-10-31"})
    gh.update(root=str(root), out=str(out)); return gh
def ran(when, how): return {"created_at": when, "conclusion": how, "status": "completed"}
def offer(gh, now=MARCH): return NW.offer(gh["out"], root=gh["root"], now=now)


def test_green_once_is_noted_and_nothing_moves(tree):
    r = offer(tree); assert not r["pr"] and "first month" in r["why"] and tree["sent"] == [] and K.cards() == []


def test_green_for_the_second_month_is_one_pull_request_with_its_checks_and_one_card(tree):
    tree["runs"] = [ran("2027-03-09T02:00:00Z", None), ran("2027-02-09T02:00:00Z", "success")]; r = offer(tree); assert r["pr"] == 77, r
    kinds = [(m, p) for m, p, _b in tree["sent"]]; assert kinds == [("POST", "git/trees"), ("POST", "git/commits"), ("POST", "git/refs"), ("POST", "pulls"), ("RUN", "checks.yml")]
    ref = tree["sent"][2][2]["ref"]; assert ref.startswith("refs/heads/claude/") and tree["sent"][3][2]["head"] == ref[11:] and tree["sent"][3][2]["base"] == "main" and tree["sent"][4][2] == ref[11:]
    c = K.cards(); assert len(c) == 1 and c[0]["kind"] == "build_ready" and "MERGE #77" in c[0]["buttons"] and "two months" in c[0]["text"]
    for f in tree["sent"][0][2]["tree"]:                                                         # what the pull request holds: every job moved, by the same rules
        assert f["path"] == NW.LOCK or f["path"].startswith(".github/workflows/"); open(os.path.join(tree["root"], f["path"]), "w", encoding="utf-8").write(f["content"])
    now_ = NW.current(tree["root"]); assert (now_["image"], now_["python"]) == ("ubuntu-26.04", "3.12") and rules(tree["root"]) == []
    slim = lambda root: sum(j["runs-on"] == "ubuntu-slim" for _k, j in _jobs(root)); assert slim(tree["root"]) == slim(ROOT) > 0 and dict(_jobs(tree["root"]))[TRY]["runs-on"] == "ubuntu-latest"
    assert now_["actions"] == NW.current(ROOT)["actions"]                                        # an action moves only when its own end is near


def test_a_move_of_the_packages_alone_renews_the_ticks_kept_packages_too(tree):
    """The tick keeps its Python and packages under a key made from pipeline.yml: with the lock alone moved it would fetch the new ones again on every tick."""
    here = NW.current(tree["root"]); json.dump({"image": here["image"], "python": here["python"]}, open(os.path.join(tree["out"], "move.json"), "w")); tree["runs"] = [ran("2027-02-09T02:00:00Z", "success")]
    offer(tree); files = {f["path"]: f["content"] for f in tree["sent"][0][2]["tree"]}; assert set(files) == {NW.LOCK, ".github/workflows/pipeline.yml"}
    was = open(os.path.join(ROOT, ".github", "workflows", "pipeline.yml"), encoding="utf-8").read(); assert files[".github/workflows/pipeline.yml"] != was and yaml.safe_load(files[".github/workflows/pipeline.yml"]) == yaml.safe_load(was)


def test_an_offer_github_refuses_is_told_once_a_year(tree, monkeypatch):
    """The key may not be allowed to change workflow files: without a word the machine would try every month for years and nobody would know."""
    tree["runs"] = [ran("2027-02-09T02:00:00Z", "success")]; real = NW._api
    monkeypatch.setattr(NW, "_api", lambda m, p, b=None: real(m, p, b) if m == "GET" else (_ for _ in ()).throw(RuntimeError("GitHub said 403 to POST git/trees: Resource not accessible")))
    r = offer(tree); offer(tree); assert not r["pr"] and "403" in r["why"]; c, = K.cards(); assert c["kind"] == "platform_change" and "403" in c["text"] and "nothing changed" in c["text"].lower()
    core.store().update("Owner_Actions", "id", c["id"], {"status": "DEFAULTED"}); offer(tree); assert len(K.cards()) == 1                                  # its card is closed after a week: not told again next month


def test_an_offer_does_not_hang_on_the_page_of_end_dates(tree, monkeypatch):
    """That page is somebody's free service: gone, it would stop every offer for years (the weekly look says it cannot see: probe R1)."""
    tree["runs"] = [ran("2027-02-09T02:00:00Z", "success")]; monkeypatch.setattr(DR, "machine_ends", lambda get=None: (_ for _ in ()).throw(RuntimeError("404"))); assert offer(tree)["pr"] == 77


def test_a_red_or_missing_month_starts_the_count_again(tree):
    for runs in ([ran("2027-02-09T02:00:00Z", "failure"), ran("2027-01-09T02:00:00Z", "success")], [ran("2026-12-09T02:00:00Z", "success")], [ran("2027-03-01T02:00:00Z", "success")]):
        tree["runs"] = runs; assert not offer(tree)["pr"], runs
    assert tree["sent"] == []


def test_an_end_date_nearer_than_120_days_needs_no_second_month(tree, monkeypatch):
    assert not offer(tree, dt.datetime(2027, 7, 2, tzinfo=dt.timezone.utc))["pr"]                 # 121 days before
    assert offer(tree, dt.datetime(2027, 7, 4, tzinfo=dt.timezone.utc))["pr"] == 77               # 119 days before


def test_an_action_whose_node_ends_soon_moves_to_its_newest(tree, monkeypatch):
    monkeypatch.setattr(DR, "machine_ends", lambda get=None: {"Python 3.11": "2027-10-31", "Node 24 under GitHub's actions": "2027-05-01"}); assert offer(tree)["pr"] == 77
    ys = [f["content"] for f in tree["sent"][0][2]["tree"] if f["path"].endswith("pipeline.yml")]; assert "actions/checkout@v9" in ys[0] and "actions/cache@v" + str(NW.current(ROOT)["actions"]["actions/cache"]) in ys[0]


def test_nothing_newer_an_open_offer_an_odd_answer_or_the_switch_off_moves_nothing(tree):
    tree["runs"] = [ran("2027-02-09T02:00:00Z", "success")]; core.set_setting("NEWEST_ON", "FALSE"); assert "switched off" in offer(tree)["why"]; core.set_setting("NEWEST_ON", "TRUE")
    tree["pulls"] = [{"head": {"ref": "claude/newest-2027-02"}}]; assert "open" in offer(tree)["why"]; tree["pulls"] = []
    p = os.path.join(tree["out"], NW.LOCK); good = open(p).read()
    open(p, "w").write(good + "foo @ https://x.invalid/foo.whl\n"); assert "refused" in offer(tree)["why"]
    open(p, "w").write("\n".join(l for l in good.splitlines() if not l.startswith("torch=="))); assert "refused" in offer(tree)["why"]      # a package we need is not in it
    open(p, "w").write(good); m = os.path.join(tree["out"], "move.json")
    for odd in ({"image": "self-hosted", "python": "3.12"}, {"image": "ubuntu-26.04", "python": "3.12\"\n      - run: x"}, {"image": "ubuntu-22.04", "python": "3.12"}, {"image": "ubuntu-26.04", "python": "3.9"}):
        json.dump(odd, open(m, "w")); assert "refused" in offer(tree)["why"], odd
    here = NW.current(ROOT); json.dump({"image": here["image"], "python": here["python"]}, open(m, "w")); shutil.copy(os.path.join(ROOT, NW.LOCK), p); assert "nothing newer" in offer(tree)["why"]
    assert tree["sent"] == [] and K.cards() == []


def test_the_newest_python_is_the_newest_every_package_has_a_wheel_for(tmp_path, monkeypatch):
    asked = []
    def uv(args, text): asked.append(args[args.index("--python-version") + 1]); return (asked[-1] in ("3.12", "3.11"), "numpy==2.0.2\n" if asked[-1] in ("3.12", "3.11") else "no wheel")
    monkeypatch.setattr(NW, "_uv", uv); monkeypatch.setattr(NW, "_newest_actions", lambda a: {}); m = NW.resolve(str(tmp_path), root=ROOT, top=15, today="2027-03-09", image="ubuntu-26.04")
    assert asked == ["3.15", "3.14", "3.13", "3.12"] and m["python"] == "3.12" and json.load(open(tmp_path / "move.json"))["image"] == "ubuntu-26.04"
    assert NW.read_lock((tmp_path / NW.LOCK).read_text()) == {"numpy": "2.0.2"} and "2027-03-09" in (tmp_path / NW.LOCK).read_text().splitlines()[0]


# ------------------------------------------------------------------ (c) somebody looks: rows R1 and R2 of the drift book
def test_the_two_rows_have_a_look_of_their_own():
    rows = {r["id"]: r for r in DR.BOOK}; assert rows["R1"]["probe"] and rows["R2"]["probe"] and DR.UNWATCHED_MAX == 0      # 6 until TOOLS 2 gave the other six theirs: joined on 23 Dec 2026


@pytest.fixture
def look(fresh_store, monkeypatch):
    s = {"ends": {"ubuntu-24.04": "", "Python 3.11": "2027-10-31"}, "last": ran("2027-02-09T02:00:00Z", "success"), "started": []}
    monkeypatch.setattr(DR, "machine_ends", lambda get=None: s["ends"]); monkeypatch.setattr(NW, "last_run", lambda: s["last"]); monkeypatch.setattr(BLD, "dispatch", lambda wf, inp, ref="main": s["started"].append(wf) or True); return s
def at(m, d, y=2027): return dt.datetime(y, m, d, 6, 0, tzinfo=dt.timezone.utc)


def test_the_end_dates_are_read_from_free_pages():
    """The shapes are the real answers of endoflife.date, read on 22 December 2026."""
    here = NW.current(); img, py = here["image"], here["python"]
    pages = {"runner-images": json.dumps({"result": {"releases": [{"name": "ubuntu-22.04", "eolFrom": "2027-04-17"}, {"name": img, "eolFrom": None}]}}), "python.json": json.dumps([{"cycle": "3.15", "eol": "2031-10-31"}, {"cycle": py, "eol": "2027-10-31"}]),
             "nodejs.json": json.dumps([{"cycle": "24", "eol": "2028-04-30"}, {"cycle": "20", "eol": "2026-04-30"}]), "action.yml": "runs:\n  using: 'node24'\n  main: x\n", "checkout": "runs:\n  using: node20\n"}
    get = lambda url: pages["checkout"] if "/checkout/" in url else next(t for k, t in pages.items() if k in url)
    assert DR.machine_ends(get) == {img: "", f"Python {py}": "2027-10-31", "Node 20 under GitHub's actions": "2026-04-30"}      # the oldest Node of all of them counts


def test_an_end_that_is_far_changes_nothing_and_a_near_one_starts_the_trial_early(look):
    assert DR.probe_machine(at(3, 9))[0] == "ok" and look["started"] == []
    look["last"] = ran("2027-06-09T02:00:00Z", "success"); st, note = DR.probe_machine(at(7, 5)); assert st == "ok" and look["started"] == ["newest.yml"] and "2027-10-31" in note
    look["last"] = ran("2027-07-05T07:00:00Z", None); DR.probe_machine(at(7, 12)); assert look["started"] == ["newest.yml"]      # it ran this month: not again


def test_an_end_that_is_near_and_not_moved_is_told_to_him_once(look):
    look["last"] = ran("2027-10-09T02:00:00Z", "failure"); st, note = DR.probe_machine(at(10, 11)); assert st == "changed" and "Python 3.11" in note
    DR.alarm(next(r for r in DR.BOOK if r["id"] == "R1"), st, note, at(10, 11)); assert len(K.cards()) == 1 and DR.probe_machine(at(10, 18))[0] == "ok"


def test_a_red_trial_is_noted_and_a_trial_that_stopped_running_is_seen(look, monkeypatch):
    monkeypatch.setattr(NW, "made", lambda root=None: "2026-12-22")
    look["last"] = ran("2027-02-09T02:00:00Z", "failure"); st, note = DR.probe_packages(at(2, 20)); assert st == "ok" and "red" in note and "nothing changes" in note
    look["last"] = {}; assert DR.probe_packages(at(1, 10))[0] == "ok" and DR.probe_packages(at(3, 1))[0] == "blind"      # its first month is not over / it never came


def test_the_weekly_job_really_looks(look, monkeypatch):
    seen = []; monkeypatch.setattr(DR, "probe_machine", lambda now=None: seen.append("R1") or ("ok", "")); monkeypatch.setattr(DR, "probe_packages", lambda now=None: seen.append("R2") or ("ok", ""))
    for k in ("DRIFT_ON", "DRIFT_PROBES_ON"): core.set_setting(k, "TRUE")
    DR.run("weekly", at(3, 9)); assert seen == ["R1", "R2"]
