"""TOOLS PART I (his item 630: "not based/dependent on claude code subscription also after the final delivery of the build ever"), with the desk's
AMENDMENT 1 (a build never takes money a video needs). The build job runs on the pipeline's own pay-per-use key (ANTHROPIC_KEY) - ONE credential in
the Claude step, nothing else; every build passes the build money door BEFORE it is dispatched (governor.build_room_inr: the maintenance part, the
money free after the month's videos, for a repair the reserve of the days left; BUILDS_MONTH_INR only an upper stop); one the door does not hold
waits for the 1st with ONE card (Build on the 1st / Drop it; no 'build it anyway'); nothing owner-facing names a Claude plan, a subscription or
'setup-token'. No keys, no network: dispatch is proven on a fake GitHub reply."""
import ast, datetime as dt, json, os, re
import pytest, requests, yaml
from tests.test_partb_to import clock      # noqa: F401 - THE ONE PR (Duet 21A): the fixture, 2026-12-12 00:07 UTC (red on days 1-7 of a month otherwise)
from whatifs import core, builds as BLD, governor as G, costguard as CG, caretaker as CT, notify as NT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows", "claude-build.yml")
SPEC = "Show a small countdown clock in the cold open"

class _Ok:
    status_code = 204; text = ""

@pytest.fixture
def posted(monkeypatch, clock):
    """The real dispatch path (FAKE off in builds only) against a fake GitHub that accepts: what it was sent is kept."""
    out = []
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setenv("GH_REPO", "owner/repo")
    monkeypatch.setattr(requests, "post", lambda url, headers=None, json=None, timeout=None: out.append((url, json)) or _Ok())
    core.set_setting("BUILDS_ON", "TRUE")
    core.set_setting("SHORTS_PER_MONTH", "9")      # JOB 30 E4 (a dollar is Rs 117, not 99): a build is Rs 175.50 and a month of 9 Shorts leaves it Rs 200; the month of the other tests leaves a build only the maintenance part (Rs 100), which held Rs 148.50's build at Rs 99 by its free money
    return out

def _rows(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def _build_rows(): return [r for r in core.store().rows("Cost_Log") if r.get("item") == "build_claude"]
def _full_month(setting): setting("SHORTS_PER_MONTH", "40")      # the month's videos need every rupee production has (the plan is more than fits)

# ---------------- I1: the workflow
def test_the_claude_step_takes_the_pay_per_use_key_and_nothing_else():
    text = open(WF, encoding="utf-8").read(); wf = yaml.safe_load(text); on = wf.get("on") or wf.get(True); job = wf["jobs"]["build"]
    claude = next(s for s in job["steps"] if "claude-code-action" in str(s.get("uses", "")))
    assert claude["uses"] == "anthropics/claude-code-action@v1" and list(claude["env"]) == ["ANTHROPIC_KEY"] and claude["env"]["ANTHROPIC_KEY"] == "${{ secrets.ANTHROPIC_KEY }}"
    assert claude["with"]["anthropic_api_key"] == "${{ env.ANTHROPIC_KEY }}" and "claude_code_oauth_token" not in claude["with"]
    assert not [k for k, v in claude["with"].items() if "secrets." in str(v)] and "CC_OAUTH_TOKEN" not in text and "setup-token" not in text
    args = claude["with"]["claude_args"]
    assert "--max-turns ${{ inputs.max_turns || 40 }}" in args and "--model ${{ inputs.model || 'sonnet' }}" in args and "--max-budget-usd ${{ inputs.max_usd || '2' }}" in args
    ins = on["workflow_dispatch"]["inputs"]
    assert ins["model"]["required"] is False and ins["model"]["default"] == "" and ins["max_usd"]["required"] is False
    assert ins["max_usd"]["default"] == core.DEFAULTS["BUILD_MAX_USD"][0] and "'" + core.DEFAULTS["BUILD_MAX_USD"][0] + "'" in args      # the stand-by is the cell's value
    assert not re.search(r"[^\x00-\x7f]", text)

def test_builds_stay_on_and_the_key_lists_only_grow():
    from tools import repair as RP, package as PK
    assert core.DEFAULTS["BUILDS_ON"][0] == "TRUE"
    for names in (RP.SECRET_ENVS, core._SECRET_ENVS, PK.SECRET_NAMES):
        assert "ANTHROPIC_KEY" in names and "CC_OAUTH_TOKEN" in names, names

# ---------------- I2 (AMENDMENT 1): the build money door
def test_a_build_the_month_holds_is_dispatched_with_its_model_its_cap_and_its_cost_row(posted):
    est = BLD.est_inr(); assert est == pytest.approx(float(core.DEFAULTS["BUILD_EST_USD"][0]) * core.S("USD_INR", float))
    assert CG.lines("build")[0]["item"] == "build_claude" and len(CG.lines("build")) == 1
    room = G.build_room_inr(); assert est <= room <= core.S("BUILDS_MONTH_INR", float)
    assert BLD.request_build(SPEC, "tweak") and len(posted) == 1
    url, body = posted[0]; ins = body["inputs"]
    assert url.endswith("/actions/workflows/claude-build.yml/dispatches") and ins["spec"] == SPEC and ins["model"] == "sonnet"
    assert float(ins["max_usd"]) == pytest.approx(min(core.S("BUILD_MAX_USD", float), int(room / core.S("USD_INR", float) * 100) / 100.0))
    rows = _build_rows(); assert len(rows) == 1 and rows[0]["provider"] == "anthropic" and rows[0]["basis"] == "estimate" and float(rows[0]["inr"]) == pytest.approx(est, abs=0.01)
    assert G.builds_spent_inr() == pytest.approx(est, abs=0.01) and not _rows("build_wait") and BLD.said(True) == "build started"

@pytest.mark.parametrize("cell,sent", (("opus", "opus"), (" Haiku ", "haiku"), ("sonnet", "sonnet"), ("", "sonnet"), ("claude-x-1", "sonnet"), ("x --dangerously-skip-permissions", "sonnet")))
def test_the_builder_is_handed_the_class_whatever_the_models_list_says(posted, setting, monkeypatch, cell, sent):
    """2 Jan 2027 (was: the live id): an id of our list can be newer than the action's Claude Code; its own short name never is."""
    from whatifs import models as M
    setting("BUILD_MODEL", cell); monkeypatch.setattr(M, "model", lambda role: "claude-newest-9" if role == sent else "")
    assert BLD.request_build(SPEC, "tweak") and posted[-1][1]["inputs"]["model"] == sent
    assert _build_rows()[-1]["model"] == "claude-newest-9"      # the live id stays on the cost row

def test_a_models_list_that_cannot_be_read_or_lies_stops_no_build(posted, monkeypatch):
    from whatifs import models as M
    monkeypatch.setattr(M, "model", lambda role: "x --dangerously-skip-permissions"); assert BLD._model_id() == ""
    def broken(role): raise RuntimeError("no list")
    monkeypatch.setattr(M, "model", broken); assert BLD.request_build(SPEC, "tweak") and posted[-1][1]["inputs"]["model"] == "sonnet" and _build_rows()[-1]["model"] == "sonnet"

def test_the_hard_cap_is_never_above_what_the_month_has_left_for_builds(posted, monkeypatch):
    monkeypatch.setattr(G, "build_room_inr", lambda repair=False, now=None: 190.0)      # JOB 30 E4: a room just over one build (Rs 175.50 at Rs 117; it was Rs 160 over Rs 148.50 at Rs 99)
    assert BLD.request_build(SPEC, "tweak") and posted[-1][1]["inputs"]["max_usd"] == f"{int(190.0 / core.S('USD_INR', float) * 100) / 100.0:.2f}" == "1.62"

def test_a_month_whose_videos_need_all_the_money_holds_the_build_and_every_video_still_passes(posted, setting):
    """AMENDMENT 1's proof: the remaining videos need all production's money -> the build waits for the 1st with ONE card; production's room,
    the long video's door, the month's split and month_fit are the same after the refused build as before it."""
    _full_month(setting)
    before = (G.production_room_inr(), G.can_start_episode(), G.split(), G.month_fit(4, 12))
    assert G.build_room_inr() == pytest.approx(core.S("BUDGET_MAINT_RESERVE_INR", float)) and G.build_room_inr() < BLD.est_inr()      # only the maintenance part, too small
    assert not BLD.request_build(SPEC, "tweak") and posted == [] and BLD.LAST["held"] and not _build_rows()
    assert (G.production_room_inr(), G.can_start_episode(), G.split(), G.month_fit(4, 12)) == before
    cards = _rows("build_wait"); assert len(cards) == 1, cards
    c = cards[0]; labels = [b[0] for b in json.loads(c["buttons"])]
    assert labels == ["Build on the 1st", "Drop it"] and not [x for x in labels if "anyway" in x.lower()]
    assert f"about Rs {BLD.est_inr():,.0f}" in c["text"] and "It will be built on the 1st." in c["text"] and SPEC in c["text"] and c["default_action"] == "built on the 1st"
    assert [x["key"] for x in BLD.waiting()] == [BLD._key({"spec": SPEC, "kind": "tweak"})] and "waits for the 1st" in BLD.said(False)
    assert not BLD.request_build(SPEC, "tweak") and len(_rows("build_wait")) == 1 and len(BLD.waiting()) == 1      # asked again: still ONE card, one entry

def test_the_maintenance_part_pays_a_small_build_and_production_keeps_every_rupee(posted, setting):
    _full_month(setting); setting("BUILD_EST_USD", "0.5")
    before = (G.production_room_inr(), G.can_start_episode(), G.split()["fit"])
    assert BLD.request_build(SPEC, "tweak") and len(_build_rows()) == 1
    assert G.build_reserve_used_inr() == pytest.approx(58.5) and (G.production_room_inr(), G.can_start_episode(), G.split()["fit"]) == before
    assert G.build_room_inr() == pytest.approx(core.S("BUDGET_MAINT_RESERVE_INR", float) - 58.5)      # USD 0.5 at Rs 117 (49.5 at Rs 99)

def test_no_build_row_leaves_production_room_as_today():
    assert G.builds_spent_inr() == 0.0 and G.build_reserve_used_inr() == 0.0
    core.cost("claude_writer", "anthropic", 1, 1.0, "ep1"); core.flush_costs(); assert G.build_reserve_used_inr() == 0.0      # only build rows count

def test_the_upper_stop_is_never_extra_money(posted, setting):
    assert BLD.request_build(SPEC, "tweak") and BLD.request_build(SPEC + " in red", "tweak") is False      # Rs 175.5 + Rs 175.5 > the Rs 200 stop
    assert len(posted) == 1 and len(_rows("build_wait")) == 1 and G.build_room_inr() <= 200 - BLD.est_inr() + 0.01
    setting("BUILDS_MONTH_INR", "100000"); assert G.build_room_inr() <= G.production_room_inr() + core.S("BUDGET_MAINT_RESERVE_INR", float)      # a big stop adds nothing

def test_a_repair_may_also_use_the_reserve_of_the_days_left_an_order_may_not(posted, monkeypatch):
    monkeypatch.setattr(G, "split", lambda now=None: {"free_inr": 0.0, "plan": 0, "fit": 0, "short_inr": 100.0, "reserve_inr": 300.0})
    assert G.build_room_inr() == pytest.approx(100.0) and G.build_room_inr(repair=True) == pytest.approx(400.0)      # TOOLS PART B TO1 (g) (a pin moved BY DESIGN): the upper stop is never a repair's
    assert not BLD.request_build(SPEC, "feature") and BLD.request_build("REPAIR. a traceback", "repair") and len(posted) == 1

def test_his_taps_and_the_first_of_the_month(posted, setting):
    _full_month(setting)
    assert not BLD.request_build(SPEC, "tweak") and not BLD.request_build("Another change", "feature")
    a, b = _rows("build_wait"); ka, kb = (json.loads(r["buttons"])[1][1].split()[1] for r in (a, b))
    assert NT.answer(b["id"], f"DROP {kb}") == "dropped: it will not be built" and [x["key"] for x in BLD.waiting()] == [ka]
    assert NT.answer(a["id"], f"WAIT1ST {ka}") == "it will be built on the 1st" and [x["key"] for x in BLD.waiting()] == [ka]
    now = core.now_utc(); assert BLD.start_waiting(now) == [] and posted == []                          # never before the 1st
    setting("SHORTS_PER_MONTH", "0"); nxt = BLD._first_of_next_month(now)
    assert BLD.start_waiting(nxt) == [ka] and len(posted) == 1 and posted[0][1]["inputs"]["spec"] == SPEC and BLD.waiting() == [] and len(_build_rows()) == 1
    setting("BUILDS_ON", "FALSE"); assert BLD.start_waiting(nxt) == []

@pytest.mark.parametrize("kind", ["repair", "tweak", "feature"])
@pytest.mark.parametrize("pause", ["on", "until a date", "unread"])
def test_his_pause_keeps_a_waiting_build_waiting_and_his_resume_lets_it_go_on(posted, setting, monkeypatch, kind, pause):
    """The read of 22 Dec: the paused tick calls machine_time.each_tick too, and it started what waited for the 1st - a paid build in his pause."""
    from whatifs import machine_time as MT, manage as MG
    setting("SHORTS_PER_MONTH", "0"); now = core.now_utc(); nxt = BLD._first_of_next_month(now); ins = {"spec": "REPAIR. a traceback" if kind == "repair" else SPEC, "kind": kind}
    q = [{"key": BLD._key(ins), "month": now.strftime("%Y-%m"), "inputs": ins}]; core.set_setting("BUILD_WAITING", json.dumps(q)); real = MG.paused
    if pause == "on": setting("PAUSED", "TRUE")
    elif pause == "until a date": setting("PAUSED_UNTIL", core.iso(nxt + dt.timedelta(days=9)))
    else:
        def unread(): raise RuntimeError("Sheets busy after retries")
        monkeypatch.setattr(MG, "paused", unread)
    assert BLD.start_waiting(nxt) == []; MT.each_tick(nxt)                                             # as the paused tick calls it
    assert posted == [] and BLD.waiting() == q and _build_rows() == [] and _rows("build_wait") == []   # nothing bought, its row as it was, no card
    monkeypatch.setattr(MG, "paused", real); setting("PAUSED", "FALSE"); setting("PAUSED_UNTIL", "")
    assert BLD.start_waiting(nxt) == [q[0]["key"]] and len(posted) == 1 and posted[0][1]["inputs"]["kind"] == kind and BLD.waiting() == [] and len(_build_rows()) == 1

def test_a_change_held_for_machine_time_is_never_started_twice(posted, setting):
    _full_month(setting); ins = {"spec": SPEC, "kind": "tweak"}; core.set_setting("MACHINE_HELD_BUILDS", json.dumps([ins]))
    assert not BLD.dispatch("claude-build.yml", ins) and json.loads(core.S("MACHINE_HELD_BUILDS")) == [] and len(BLD.waiting()) == 1

def test_a_door_that_cannot_read_holds_and_other_workflows_are_untouched(posted, monkeypatch):
    def boom(*a, **k): raise RuntimeError("the Sheet is gone")
    monkeypatch.setattr(G, "build_room_inr", boom)
    assert not BLD.request_build(SPEC, "tweak") and posted == [] and "a few hundred rupees at most" in _rows("build_wait")[0]["text"]
    assert BLD.dispatch("checks.yml", {"x": "1"}) and posted[-1][1] == {"ref": "main", "inputs": {"x": "1"}} and not _build_rows()

def test_a_held_repair_never_falls_back_to_the_api_repair():
    src = open(os.path.join(ROOT, "tools", "repair.py"), encoding="utf-8").read()      # the API repair would spend production's money: a held repair waits for the 1st
    assert 'if BLD.LAST.get("held"):' in src and src.index('if BLD.LAST.get("held"):') < src.index("falling back to the API repair")

# ---------------- I3: nothing asks him for a plan token again
OWNER_WORDS = re.compile(r"claude\W+(?:code\W+)?(?:max\W+|pro\W+)?(?:plan|subscription)s?\b|claude\W+max\b|setup-token", re.I)

def _py_strings(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str): yield n.value

def test_no_owner_facing_text_names_a_claude_plan_a_subscription_or_setup_token():
    found = []
    for top in ("whatifs", "mission_control"):
        for dp, dn, fn in os.walk(os.path.join(ROOT, top)):
            dn[:] = [d for d in dn if d != "__pycache__"]
            for f in fn:
                p = os.path.join(dp, f); rel = os.path.relpath(p, ROOT)
                if f.endswith(".py"): texts = [s for s in _py_strings(p) if s not in CT.RETIRED_ITEMS]      # the retired row's old name is a filter, never shown
                elif f.endswith((".json", ".js", ".html", ".md", ".mjs")): texts = [open(p, encoding="utf-8").read()]
                else: continue
                found += [(rel, m.group(0)) for t in texts for m in OWNER_WORDS.finditer(t)]
    for dp, _, fn in os.walk(os.path.join(ROOT, "docs", "CURRENT")):
        found += [(f, m.group(0)) for f in fn if f.endswith(".md") for m in OWNER_WORDS.finditer(open(os.path.join(dp, f), encoding="utf-8").read())]
    assert found == [], found

def test_a_stored_plan_token_row_is_never_asked_or_shown(setting):
    setting("DRIFT_ON", "TRUE")
    assert not [n for n, _, r in CT.EXPIRY_SEED if "CC_OAUTH_TOKEN" in n or "setup-token" in r]
    core.store().append("Expiry_Calendar", [{"item": "Claude Code key (CC_OAUTH_TOKEN)", "expires": "", "renew": "x", "reminded": ""},
                                            {"item": "Claude Max plan (back to Pro)", "expires": "2026-12-10", "renew": "x", "reminded": ""}])
    sent = CT.expiry_check(dt.datetime(2026, 12, 1, 9, tzinfo=dt.timezone.utc))
    assert not [s for s in sent if "CC_OAUTH_TOKEN" in s or "Claude Max" in s] and not [r for r in _rows("token_undated") + _rows("expiry") if "CC_OAUTH" in r["text"] or "Claude Max" in r["text"]]
    assert not [e for e in CT.expiring() if "CC_OAUTH" in e["name"] or "Claude Max" in e["name"]]
    assert {r["item"] for r in core.store().rows("Expiry_Calendar")} >= {"Claude Code key (CC_OAUTH_TOKEN)", "Claude Max plan (back to Pro)"}      # kept: nothing is deleted
