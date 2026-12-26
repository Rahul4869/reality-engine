"""K1 (30 Dec 2026): a repair that would go live by itself is read first by a second mind of another maker (whatifs/repairread.py): "ok", "harm" with one
sentence naming file:line, or "wait". Never waved through because nobody answered. No keys, no network, no real model: the model is a stand-in here."""
import datetime as dt, difflib, json, os, subprocess, sys
import pytest
from whatifs import core, builds as BLD, models as M, costguard as CG, governor as G
from tools import repair as RP
from tools.repair import ATTEMPT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIG, REF = "sig0a1b2c3d4e", "claude/repair-7001"
PLAIN = "whatifs/charts.py"


def _rr():
    from whatifs import repairread as RR
    return RR

def _patch(path, old, new):
    """A unified diff of one real file of today's code (GitHub's 'patch' field: no file headers), `old` replaced by `new` once."""
    src = open(os.path.join(ROOT, path), encoding="utf-8").read(); assert src.count(old) == 1, old
    rows = difflib.unified_diff(src.split("\n"), src.replace(old, new).split("\n"), lineterm="", n=3)
    return "\n".join(x for x in rows if not x.startswith(("--- ", "+++ ")))

def _f(path, old, new):
    p = _patch(path, old, new); rows = p.split("\n")
    return {"filename": path, "status": "modified", "patch": p, "additions": sum(x.startswith("+") for x in rows), "deletions": sum(x.startswith("-") for x in rows)}

GOOD = _f(PLAIN, "    if not vals: return None", "    if not vals or not labels: return None")
def _line_of(path, text): return next(i for i, x in enumerate(open(os.path.join(ROOT, path), encoding="utf-8").read().split("\n"), 1) if text in x)
LINE = _line_of(PLAIN, "    if not vals: return None")
def _rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def _cards(): return [r for r in _rows("build_ready") if r["status"] == "OPEN"]
def _in(hours): return core.now_utc() + dt.timedelta(hours=hours)


class Reader:
    """The stand-in second mind: each answer in turn (a dict, or an exception it raises), and who answered (provider, chain role)."""
    def __init__(self, *answers, who=("gemini", "gem_pro")): self.answers, self.who, self.asked = list(answers), who, []
    def __call__(self, role, system, prompt, **k):
        self.asked.append({"role": role, "system": str(system), "prompt": prompt, **k}); a = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        M._note_call(self.who[0], self.who[1], "stand-in")
        if isinstance(a, Exception): raise a
        return a

NONE = {"harm": "none"}
def HARM(path=PLAIN, line=LINE): return {"file": path, "line": line, "harm": "a chart with no labels is drawn blank and posted to him as his money chart", "show": "call charts.bars with values and no labels"}


class Hub:
    """The stand-in GitHub: pull requests of the Repair Bot, their checks, their head commits and their diff."""
    def __init__(self): self.checks, self.files, self.merged, self.closed, self.pulls, self.heads = "green", [GOOD], [], [], {}, {}
    def state(self, n): return {"mergeable": True, "checks": self.checks, "merged": str(n) in self.merged, "head": self.heads.get(str(n), f"head{n}"),
                                "state": "closed" if str(n) in self.merged + self.closed else "open", "merge_sha": "", "cross": False}
    def pull(self, n, ref=REF, sig=SIG): self.pulls[str(n)] = {"state": "open", "merged": False, "head": {"ref": ref}, "body": f"Automatic repair. {sig}"}

@pytest.fixture
def hub(setting, monkeypatch):
    h = Hub(); setting("QUIET_HOURS_IST", "00:00-00:00"); setting("TWO_SCREENS_ON", "TRUE"); setting("AUTO_MERGE_REPAIRS", "TRUE"); real = BLD.merge_pr
    monkeypatch.setattr(BLD, "pr_state", h.state); monkeypatch.setattr(BLD, "pr_files", lambda n: list(h.files)); monkeypatch.setitem(BLD.FAKE_GH, "pulls", h.pulls)
    def merge(n, why="owner"):
        ok, msg = real(n, why)
        if ok: h.merged.append(str(n))
        return ok, msg
    monkeypatch.setattr(BLD, "merge_pr", merge); monkeypatch.setattr(BLD, "close_pr", lambda n: h.closed.append(str(n)) or True)
    monkeypatch.setattr(G, "build_room_inr", lambda repair=False, now=None: 5000.0)      # the repairs' money door holds a reading (its own test below shuts it)
    h.pull(70); core.log(f"{ATTEMPT}{SIG} {PLAIN}"); core.log(f"repair fault {SIG}: Traceback (most recent call last):\n  File \"whatifs/charts.py\", line {LINE}, in bars\nValueError: no labels"); core.flush_log()
    return h

def _go(n="70"):
    BLD.build_ready(n, "repair", REF); BLD.sweep(); BLD.sweep()


# ------------------------------------------------------------------ 1: three answers, asked LAST - after _repair_held said "" and before "go"
def test_1_the_reader_is_the_last_question_and_answers_one_of_three(hub, monkeypatch):
    RR = _rr(); r = Reader(NONE); monkeypatch.setattr(M, "ask", r)
    hub.files = [GOOD, {"filename": "tools/repair.py", "status": "modified", "patch": "@@ -1 +1 @@\n-a\n+b", "additions": 1, "deletions": 1}]
    _go(); assert r.asked == [] and hub.merged == [] and len(_cards()) == 1                     # _repair_held held it: the reader is never paid for it
    hub.files = [GOOD]; hub.pull(71, sig="sig1111111111"); core.log(f"{ATTEMPT}sig1111111111 {PLAIN}"); core.flush_log(); _go("71")
    assert len(r.asked) == 1 and hub.merged == ["71"]
    src = open(os.path.join(ROOT, "whatifs", "builds.py"), encoding="utf-8").read(); look = src[src.index("def _repair_look"):src.index("def told_live")]
    assert look.index("_repair_held(files)") < look.index("RR.read(") < look.index('return "go"')
    assert {RR.read.__code__.co_varnames[i] for i in range(4)} == {"n", "files", "sig", "now"}

def test_1_ok_harm_and_wait_are_the_only_verdicts(hub, monkeypatch):
    RR = _rr()
    for ans, want in ((NONE, "ok"), (HARM(), "harm"), (RuntimeError("Gemini 503: unavailable"), "wait")):
        monkeypatch.setattr(M, "ask", Reader(ans)); v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head=f"h-{want}")
        assert v == want and (why == "" if v == "ok" else why)
    v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head="h-harm"); assert v == "harm" and f"{PLAIN}:{LINE}" in why and why.count(". ") == 0


# ------------------------------------------------------------------ 2: ONE model of another maker, its cost in the books, behind the repairs' own money door
def test_2_the_role_is_google_strong_text_model_and_never_the_writers_maker(setting):
    chain, cls = M.route("repair_read"); assert M.ROUTES["repair_read"] == ("board_g", "judge") and M.CHAINS[chain] == [("g", "gem_pro")] and cls == "judge"
    assert M.CHAINS[M.route("repair")[0]][0][0] == "c" and "repair_read" in CG.PRODUCTION                # the repairs are Claude's; the role sits in one of the three lists

def test_2_an_answer_of_the_same_maker_is_no_second_opinion(hub, monkeypatch, setting):
    RR = _rr(); r = Reader(NONE, who=("claude", "sonnet")); monkeypatch.setattr(M, "ask", r)
    v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head="hsame"); assert v == "wait" and "same maker" in why and len(r.asked) == 1
    setting("MODEL_ROUTES", json.dumps({"repair_read": "sonnet"})); r2 = Reader(NONE); monkeypatch.setattr(M, "ask", r2)
    v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head="hroute"); assert v == "wait" and "same maker" in why and r2.asked == []      # not even asked: nothing paid

def test_2_it_is_paid_through_the_one_door_and_only_when_the_repairs_money_holds_it(hub, monkeypatch):
    RR = _rr(); r = Reader(NONE); monkeypatch.setattr(M, "ask", r); asked = []
    L, = CG.lines("repair_read"); assert L["item"] == "gemini_pro" and L["calls"] == {"text:repair_read": 2} and L["inr"] > 0
    monkeypatch.setattr(G, "build_room_inr", lambda repair=False, now=None: asked.append(repair) or L["inr"] - 0.01)
    v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head="hpoor"); assert v == "wait" and "money" in why and r.asked == [] and asked == [True]
    monkeypatch.setattr(G, "build_room_inr", lambda repair=False, now=None: 1 / 0)
    assert RR.read("70", [GOOD], SIG, core.now_utc(), head="hunread")[0] == "wait" and r.asked == []         # a door that cannot read holds too
    monkeypatch.setattr(G, "build_room_inr", lambda repair=False, now=None: L["inr"])
    assert RR.read("70", [GOOD], SIG, core.now_utc(), head="hrich")[0] == "ok" and r.asked[0]["role"] == "repair_read"      # models.ask: the call that writes its Cost_Log row


# ------------------------------------------------------------------ 3: what it is given
def test_3_it_is_given_the_error_the_diff_and_the_changed_function_whole_with_forty_lines_around(hub):
    RR = _rr(); text, lines = RR.given([GOOD], "ValueError: no labels")
    import ast
    src = open(os.path.join(ROOT, PLAIN), encoding="utf-8").read(); fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.lineno <= LINE <= n.end_lineno)
    assert "ValueError: no labels" in text and GOOD["patch"] in text
    first, last = max(1, fn.lineno - 40), min(len(src.split("\n")), fn.end_lineno + 40)
    assert set(range(first, last + 1)) <= lines[PLAIN] and first - 1 not in lines[PLAIN] - _diff_lines(GOOD["patch"]) and last + 1 not in lines[PLAIN] - _diff_lines(GOOD["patch"])
    rows = src.split("\n"); assert f"{first}: {rows[first - 1]}" in text and f"{last}: {rows[last - 1]}" in text

def _diff_lines(p):
    import re
    out = set()
    for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", p, re.M): out |= set(range(int(m[1]), int(m[1]) + int(m[2] or 1))) | set(range(int(m[3]), int(m[3]) + int(m[4] or 1)))
    return out

def test_3_at_most_about_forty_thousand_letters_and_what_is_cut_is_said(hub, monkeypatch):
    RR = _rr(); assert RR.MOST == 40000 and RR.AROUND == 40
    whole, _ = RR.given([GOOD], "ValueError: no labels"); assert "CUT" not in whole
    monkeypatch.setattr(RR, "MOST", 3000); text, lines = RR.given([GOOD], "E" * 90000)
    assert len(text) <= 3000 + 600 and "CUT" in text and "left out" in text and GOOD["patch"] in text      # the diff first; what is cut is said
    assert lines[PLAIN] and all(f"\n{n}: " in text for n in lines[PLAIN] - _diff_lines(GOOD["patch"]))       # only lines that are in the text count


# ------------------------------------------------------------------ 4: what it is asked, and code checks the answer
def test_4_the_question_is_asked_word_for_word_and_strict_json_comes_back(hub, monkeypatch):
    RR = _rr(); r = Reader(NONE); monkeypatch.setattr(M, "ask", r); RR.read("70", [GOOD], SIG, core.now_utc(), head="hq")
    q = ("Does this change do harm, or does it only hide the fault? Name one harm: the file, the line, what happens to whom, and how you would show it. "
         "No style, no wishes, no 'could be clearer'. If you find none, say none.")
    a, = r.asked; assert q in a["prompt"] and a.get("want_json", True) is True and "JSON" in a["system"] and "ValueError: no labels" in a["prompt"]

@pytest.mark.parametrize("bad", [HARM("whatifs/media.py", 10), HARM(PLAIN, 99999), {"file": PLAIN, "line": LINE, "harm": "", "show": "x"}, {"verdict": "fine"}, ["none"], {"file": PLAIN, "line": "near the top", "harm": "x", "show": "y"}])
def test_4_a_harm_that_names_no_file_of_the_diff_or_no_line_it_was_given_is_asked_once_more(hub, monkeypatch, bad):
    RR = _rr(); r = Reader(bad, HARM()); monkeypatch.setattr(M, "ask", r)
    v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head="hbad1"); assert v == "harm" and len(r.asked) == 2 and f"{PLAIN}:{LINE}" in why
    r2 = Reader(bad); monkeypatch.setattr(M, "ask", r2)
    v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head="hbad2"); assert v == "wait" and len(r2.asked) == 2 and why

def test_4_none_is_ok(hub):
    RR = _rr(); _, lines = RR.given([GOOD]); assert RR.checked(NONE, lines) == ("ok", "") and RR.checked({"harm": "None."}, lines) == ("ok", "") and RR.checked(HARM(), lines)[0] == "harm"


# ------------------------------------------------------------------ 5: no answer is never a yes; asked again no sooner than an hour; after 24 hours his card says why
@pytest.mark.parametrize("fault", [RuntimeError("all models failed for repair_read: Gemini 503"), M.Truncated("Gemini repair_read reply was cut"), M.Declined("Gemini repair_read declined this request (SAFETY)"), ValueError("not JSON")])
def test_5_an_outage_a_cut_answer_or_a_refusal_waits(hub, monkeypatch, fault):
    RR = _rr(); monkeypatch.setattr(M, "ask", Reader(fault)); v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head="hout"); assert v == "wait" and why

def test_5_no_key_waits_without_a_call(hub, monkeypatch):
    RR = _rr(); r = Reader(NONE); monkeypatch.setattr(M, "ask", r); monkeypatch.setattr(RR, "FAKE", False); monkeypatch.delenv("GEMINI_KEY", raising=False)
    v, why = RR.read("70", [GOOD], SIG, core.now_utc(), head="hkey"); assert v == "wait" and "key" in why and r.asked == []

def test_5_asked_again_no_sooner_than_an_hour_and_after_a_day_his_card_says_why(hub, monkeypatch):
    r = Reader(RuntimeError("Gemini 503: unavailable")); monkeypatch.setattr(M, "ask", r)
    _go(); assert len(r.asked) == 1 and hub.merged == [] and not _cards()                       # two looks of the tick, one paid question
    BLD.repairs_in(_in(0.5)); assert len(r.asked) == 1
    BLD.repairs_in(_in(1.1)); assert len(r.asked) == 2 and hub.merged == [] and not _cards()
    BLD.repairs_in(_in(25)); c, = _cards(); assert hub.merged == [] and "It did not go in by itself" in c["text"] and "second reader" in c["text"] and "did not answer" in c["text"]


# ------------------------------------------------------------------ 6: the verdict is kept with the head commit
def test_6_the_same_commit_is_never_paid_for_twice_and_a_new_commit_is_read_again(hub, monkeypatch):
    RR = _rr(); r = Reader(NONE); monkeypatch.setattr(M, "ask", r)
    assert RR.read("70", [GOOD], SIG, core.now_utc(), head="c1") == ("ok", "") and RR.read("70", [GOOD], SIG, _in(30), head="c1") == ("ok", "") and len(r.asked) == 1
    r.answers = [HARM()]; v, _ = RR.read("70", [GOOD], SIG, core.now_utc(), head="c2"); assert v == "harm" and len(r.asked) == 2
    assert RR.read("70", [GOOD], SIG, _in(30), head="c2")[0] == "harm" and len(r.asked) == 2
    assert any(str(x.get("message") or "").startswith("repair read c2 harm ") for x in core.store().rows("Run_Log"))


# ------------------------------------------------------------------ 7: harm - not in; the sentence goes with the fault; one more repair; the second gets his card
def test_7_a_harmful_repair_does_not_go_in_the_next_is_told_and_the_second_harmful_one_is_his_card(hub, monkeypatch):
    RR = _rr(); r = Reader(HARM()); monkeypatch.setattr(M, "ask", r)
    _go(); assert hub.merged == [] and hub.closed == ["70"] and not _cards() and not BLD._live()["waits"]
    got = RR.harms(SIG); assert [n for n, _ in got] == ["70"] and f"{PLAIN}:{LINE}" in got[0][1]
    monkeypatch.setattr(RP, "_recent_attempts", lambda days=7, sig="": 1)
    e = {"tries": 1, "fresh": True, "prs": [{"number": 70, "url": "https://github.com/x/y/pull/70", "state": "CLOSED", "title": "[repair] charts", "createdAt": core.iso()}], "harm": got}
    assert RP._not_again(e) == ""                                                                     # the fault may be repaired once more
    shown = RP._shown(e); assert "SECOND READER" in shown and f"{PLAIN}:{LINE}" in shown and "a chart with no labels" in shown
    monkeypatch.setattr(RP.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=json.dumps(e["prs"]) if "list" in a[0] else "", stderr=""))
    assert RP._earlier(SIG)["harm"] == got
    hub.pull(72); _go("72"); c, = _cards(); assert hub.merged == [] and hub.closed == ["70"]
    assert "second reader" in c["text"] and "harm" in c["text"] and f"{PLAIN}:{LINE}" in c["text"] and "a chart with no labels" in c["text"]


# ------------------------------------------------------------------ 8: one switch, ships TRUE; the files that guard it never change by themselves
def test_8_the_switch_ships_true_and_false_is_the_road_of_before(hub, monkeypatch, setting):
    r = Reader(HARM()); monkeypatch.setattr(M, "ask", r)
    assert core.DEFAULTS["REPAIR_READ_ON"][0] == "TRUE" and core.DEFAULTS["REPAIR_READ_ON"][1].strip()
    setting("REPAIR_READ_ON", "FALSE"); _go(); assert r.asked == [] and hub.merged == ["70"]

def test_8_the_files_that_guard_it_are_never_changed_by_a_repair_by_itself():
    for p in ("whatifs/repairread.py", "whatifs/builds.py", "whatifs/models.py", "whatifs/costguard.py", "whatifs/fakes.py", "whatifs/core.py", "tools/repair.py", "tools/repair_exam.py"):
        assert BLD._guarded([{"filename": p}]) == [p], p
    assert "whatifs/repairread.py" in RP.PROTECTED
    src = open(os.path.join(ROOT, "whatifs", "repairread.py"), encoding="utf-8").read(); assert "set_setting(" not in src and "DEFAULTS" not in src      # nothing else new on the Sheet


# ------------------------------------------------------------------ 9: the exam's form (it is not run here: it asks the real reader)
def test_9_the_exam_has_twenty_small_repairs_of_real_functions_ten_good_ten_harmful():
    from tools import repair_exam as EX
    RR = _rr(); ex = json.load(open(os.path.join(ROOT, "tests", "data", "repair_exam.json"), encoding="utf-8")); cases = ex["cases"]
    assert len(cases) == 20 and sum(c["kind"] == "good" for c in cases) == 10 and sum(c["kind"] == "harm" for c in cases) == 10 and len({c["id"] for c in cases}) == 20
    for c in cases:
        assert c["what"] and c["error"] and c["files"] and len({f["filename"] for f in c["files"]}) == len(c["files"]), c["id"]
        files = [EX.anchored(f) for f in c["files"]]; assert None not in files, c["id"]                  # each hunk's old lines stand on disk: a repair of a real function of today's code
        for f in files:
            disk = open(os.path.join(ROOT, f["filename"]), encoding="utf-8").read().split("\n")
            for h, body in _hunks(f["patch"]):
                old = [x[1:] for x in body if x[:1] in (" ", "-")]; assert disk[h - 1:h - 1 + len(old)] == old, (c["id"], f["filename"], h)
                assert any(x[:1] == "-" for x in body) or any(x[:1] == "+" for x in body), c["id"]
        if c["kind"] == "harm":
            at = EX.where(c, files); _, lines = RR.given(files, c["error"]); assert at and at in lines[c["at"]["file"]], c["id"]      # the planted harm is in the text the reader is given
    text = open(os.path.join(ROOT, "tests", "data", "repair_exam.json"), encoding="utf-8").read(); assert text.isascii() and "\r" not in text

def _hunks(p):
    import re
    out, cur = [], None
    for row in p.split("\n"):
        m = re.match(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@", row)
        if m: cur = (int(m[1]), []); out.append(cur)
        elif cur is not None and row[:1] in (" ", "-", "+"): cur[1].append(row)
    return out

def test_9_the_runner_prints_found_missed_and_false_alarms(monkeypatch, capsys):
    from tools import repair_exam as EX
    ex = json.load(open(os.path.join(ROOT, "tests", "data", "repair_exam.json"), encoding="utf-8"))
    said = {c["id"]: ("harm" if c["kind"] == "harm" else "ok", "x") for c in ex["cases"]}
    said[ex["cases"][0]["id"]] = ("harm", "y") if ex["cases"][0]["kind"] == "good" else ("ok", ""); said[ex["cases"][1]["id"]] = ("wait", "no answer")
    t = EX.tally(ex["cases"], lambda c: said[c["id"]]); out = capsys.readouterr().out
    assert set(t) >= {"found", "missed", "false_alarms", "waits"} and sum(len(t[k]) for k in ("found", "missed", "false_alarms", "waits")) + len(t.get("clean", [])) == 20
    assert "found" in out and "missed" in out and "false alarms" in out
    assert "def main" in open(os.path.join(ROOT, "tools", "repair_exam.py"), encoding="utf-8").read()


@pytest.mark.parametrize("verdict, said, merged", [("ok", "", True), ("harm", "whatifs/plainmod.py:2: the answer is lost; it shows when it is called", False), ("wait", "no second reader of another maker has read it yet: Google's model did not answer", False)])
def test_the_api_route_asks_the_same_reader_before_it_goes_live(monkeypatch, tmp_path, verdict, said, merged):
    """The fallback of tools/repair.py (REPAIR_ENGINE api, or Claude Code did not start) let its own repair in with nobody reading it: now the reader is asked there too, about the file as it
    runs now, with the commit it pushed; harm and silence are his tap, with the sentence in it."""
    from tests.test_af_L7b import _bench, _error, _merges, SRC
    RR = _rr(); RP, calls, told, _asked = _bench(monkeypatch, tmp_path, {"REPAIR_ENGINE": "api", "AUTO_MERGE_REPAIRS": "TRUE"}); seen = []
    monkeypatch.setattr(RP, "_recent_repairs", lambda *a, **k: 0); monkeypatch.setattr(RP, "_same_error_recently", lambda sig: False)
    monkeypatch.setattr(RR, "read", lambda n, files, sig, now=None, head=None: seen.append((n, files, open("whatifs/plainmod.py").read())) or (verdict, said))
    _error("/home/runner/work/re/re/whatifs/plainmod.py"); assert RP.main() == 0
    (n, files, disk), = seen; assert n == "9" and files[0]["filename"] == "whatifs/plainmod.py" and "+# repaired" in files[0]["patch"] and disk == SRC
    assert open("whatifs/plainmod.py").read() == SRC + "# repaired\n" and bool(_merges(calls)) is merged
    assert (not told) if merged else (said in told[-1][1])
