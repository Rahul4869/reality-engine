"""THE PROOF OF THE FIRST LOOK (whatifs/firstproof.py, 22 Dec 2026): ten pictures of our own through the live look itself, once; its row names the version it proves; a changed
version is proven again by the pipeline. No key, no network, no money, no workflow."""
import datetime as dt, hashlib, json, os
import pytest, yaml
from tests.test_beat_22dec import CALM, YES
from whatifs import beat as BEAT, builds as BLD, core, filmjudge as FJ, governor as G, manage as MG, models as M, publicdoor as DOOR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW, H = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc), dt.timedelta(hours=1)


@pytest.fixture
def FP(monkeypatch):
    from whatifs import firstproof as FP
    monkeypatch.setattr(FJ, "run_bound", lambda: 600.0); monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok")); return FP

def _reads(FP, wrong=(), void=()):
    """A look that reads every picture as its label says, but those in `wrong` the other way and those in `void` not at all; .seen = the pictures it was shown."""
    want = {os.path.basename(p): w for _n, w, _q, p in FP.pictures()}; seen = []
    def look(path, premise):
        n = os.path.basename(path); seen.append((n, premise))
        if n.split(".")[0] in void: return None
        return BEAT.judged(YES if (want[n] == "event") != (n.split(".")[0] in wrong) else CALM)
    look.seen = seen; return look

def _rows(): return [r for r in core.store().rows("Feature_Ledger") if r.get("feature") == "first_look_proof"]
def _ev(r): return json.loads(r["evidence"])


# ------------------------------------------------------------------ the ten pictures and the verdict
def test_the_set_is_ten_pictures_of_our_own_five_calm_and_five_with_the_event_and_each_is_the_banked_file(FP):
    got = FP.pictures(); by = {w: [n for n, x, _q, _p in got if x == w] for w in ("calm", "event")}
    assert by == {"calm": ["1a", "3a", "4a", "5a", "own3_plain"], "event": ["1b", "2", "3b", "4b", "5b"]}
    slate = {str(r["premise"]) for r in json.load(open(os.path.join(ROOT, "whatifs", "data", "launch_slate.json"), encoding="utf-8"))}
    assert {q for n, _w, q, _p in got if n != "own3_plain"} == slate and all(q.startswith("What if") for _n, _w, q, _p in got)      # each is asked with its own Short's premise
    sums = dict(reversed(x.split()) for x in open(os.path.join(ROOT, "whatifs", "data", "firstpics", "SHA256SUMS"), encoding="utf-8").read().splitlines())
    assert len(sums) == 10 and sorted(sums.values()) == sorted(hashlib.sha256(open(p, "rb").read()).hexdigest() for _n, _w, _q, p in got)
    for _n, _w, _q, p in got: assert b"Exif" not in open(p, "rb").read(4096), p

@pytest.mark.parametrize("wrong,void,status,calm,event", [
    ((), (), "pass", "5/5", "5/5"), (("3a", "4b"), (), "pass", "4/5", "4/5"), (("1a", "3a"), (), "fail", "3/5", "5/5"), (("2", "5b"), (), "fail", "5/5", "3/5"),
    ((), ("1a", "2"), "pass", "4/5", "4/5"), (("1a",), ("3a",), "fail", "3/5", "5/5")])
def test_four_of_five_of_each_kind_read_right_is_a_pass_and_an_unread_picture_is_not_right(FP, wrong, void, status, calm, event):
    look = _reads(FP, wrong, void); row = FP.calibrate(look=look); ev = _ev(row)
    assert row["status"] == status and (ev["read"]["calm"], ev["read"]["event"]) == (calm, event) and ev["version"] == FP.version() and len(look.seen) == 10 and ev["looks"] == 10, ev
    assert FP.proven()[0] is (status == "pass") and _rows() == [row] and core.store().rows("Owner_Actions") == []               # one row; he is told nothing: it stops nothing and asks nothing of him

def test_the_proof_asks_the_live_look_itself_of_the_proven_model_alone(FP, monkeypatch):
    asked = []
    def vision(system, prompt, images, episode=None, roles=M.VISION_ROLES): asked.append((system, prompt, images, roles, core.COST_MARK.name)); return dict(YES)
    monkeypatch.setattr(M, "ask_vision", vision); row = FP.calibrate(); assert row["status"] == "fail" and _ev(row)["read"] == {"calm": "0/5", "event": "5/5"} and len(asked) == 10
    import base64
    for (system, prompt, images, roles, mark), (n, _w, q, p) in zip(asked, FP.pictures()):
        assert prompt == BEAT.FIRST_LOOK.format(premise=q) and system == BEAT.LOOK_SYSTEM and base64.b64decode(images[0][1]) == open(p, "rb").read() and roles == ("gem_flash",) and mark == FJ.COST_MARK, n


# ------------------------------------------------------------------ the money
@pytest.mark.parametrize("why", ["room", "door", "bound", "file"])
def test_every_stop_before_the_first_look_costs_nothing_and_unproves_nothing(FP, monkeypatch, setting, why):
    assert FP.calibrate(look=_reads(FP))["status"] == "pass"; look = _reads(FP)
    if why == "room": monkeypatch.setattr(FJ, "run_bound", lambda: 12.0)
    if why == "door": monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "the month is full"))
    if why == "bound": setting("FIRST_PROOF_MOST_INR", "5")
    if why == "file": monkeypatch.setattr(FP, "SET", FP.SET[:-1] + (("9z",) + FP.SET[-1][1:],))
    row = FP.calibrate(look=look); assert row["status"] == "fail" and _ev(row)["rupees"] == 0 and _ev(row)["why"] and look.seen == [], row
    if why != "file": assert FP.proven()[0]                                                                                        # a run that looked at nothing says nothing about the look

def test_the_same_money_door_is_asked_for_the_proofs_own_small_bound(FP, monkeypatch):
    got = []; monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (got.append((est, kind)), (True, "ok"))[1]); FP.calibrate(look=_reads(FP)); assert got == [(30.0, "extra")]

@pytest.mark.parametrize("times", [1, 2])
def test_ten_looks_and_the_dearest_one_more_fit_the_bound_at_decembers_and_januarys_price(FP, setting, times):
    setting("PRICE_GEM_FLASH_IN", str(0.75 * times)); setting("PRICE_GEM_FLASH_OUT", str(3.75 * times)); n = FP.need_inr(); assert 13 * times < n < 14 * times <= core.S("FIRST_PROOF_MOST_INR", float)

def test_the_run_stops_where_the_dearest_next_look_would_pass_its_bound(FP, monkeypatch):
    from whatifs import stillsproof as SPF
    look = _reads(FP); monkeypatch.setattr(SPF, "_billed", lambda f, src: (f(src, "x"), 8.0)); row = FP.calibrate(look=look); ev = _ev(row)
    assert row["status"] == "fail" and ev["looks"] == 3 == len(look.seen) and ev["rupees"] == 24.0 and "read" not in ev and "money" in ev["why"], ev


# ------------------------------------------------------------------ the version
def test_its_version_moves_with_the_words_the_choices_the_model_and_the_pictures_and_with_nothing_else(FP, monkeypatch, setting):
    v = FP.version(); assert len(v) == 12
    def moved(where, name, x):
        old = getattr(where, name); monkeypatch.setattr(where, name, x); got = FP.version(); monkeypatch.setattr(where, name, old); assert got != v and FP.version() == v, name
    for k, x in (("FIRST_LOOK", BEAT.FIRST_LOOK + " "), ("LOOK_SYSTEM", "Look."), ("FIRST_MOMENTS", ("happening", "before")), ("FIRST_SIZES", ("over a half",)),
                 ("TABLE", dict(BEAT.TABLE, first_picture=dict(BEAT.TABLE["first_picture"], small="over a half")))): moved(BEAT, k, x)
    moved(M, "model", lambda role: "another-model"); moved(FP, "SET", FP.SET[1:]); moved(FP, "NEED", 5)
    for k in ("SHORT_BEAT_ON", "SHORT_FIRST_WORDS_ON", "FIRST_PROOF_MOST_INR"): setting(k, "0"); assert FP.version() == v, k

def test_a_changed_look_and_a_later_failed_run_are_not_proven(FP, monkeypatch):
    assert FP.proven() == (False, "the first look is not proven yet"); FP.calibrate(look=_reads(FP)); assert FP.proven()[0]
    was = BEAT.FIRST_LOOK; monkeypatch.setattr(BEAT, "FIRST_LOOK", was + " "); assert FP.proven()[0] is False; monkeypatch.setattr(BEAT, "FIRST_LOOK", was); assert FP.proven()[0]
    FP.calibrate(look=_reads(FP, wrong=("1a", "3a"))); assert FP.proven()[0] is False

def test_what_the_three_other_proofs_were_given_for_has_not_moved():
    from whatifs import stillsproof as SPF, topicgate as TPG
    assert (FJ.version(), SPF.version(), TPG.version()) == ("6c6385c10ac3", "08c469298573", "fd6dc0647683")                        # printed at be5691f4, before this build

def test_once_proven_the_live_look_is_asked_of_the_proven_model_alone_and_before_that_as_ever(FP, monkeypatch, tmp_path):
    roles = []; monkeypatch.setattr(M, "ask_vision", lambda s, p, i, episode=None, roles=M.VISION_ROLES, _r=roles: (_r.append(roles), dict(YES))[1])
    img = FP.pictures()[0][3]; BEAT.look(img, "What if?", "SHX"); FP.calibrate(look=_reads(FP)); BEAT.look(img, "What if?", "SHX"); assert roles == [M.VISION_ROLES, ("gem_flash",)]


# ------------------------------------------------------------------ the workflow: one more mode, and only its own step runs in it
def test_the_calibrate_workflow_has_the_mode_and_runs_only_this_proof_in_it():
    y = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8")); inp = (y.get("on") or y.get(True))["workflow_dispatch"]["inputs"]["mode"]
    assert inp["options"] == ["door", "design", "stills", "first"] and inp["default"] == "door"
    steps = [s for s in y["jobs"]["calibrate"]["steps"] if "calibrate" in str(s.get("run"))]
    def runs(mode): return [s["run"].split()[2] for s in steps if eval(s["if"].replace("inputs.mode", repr(mode)).replace("&&", "and"))]
    assert runs("first") == ["whatifs.firstproof"] and runs("stills") == ["whatifs.stillsproof"] and runs("door") == runs("design") == ["whatifs.topicgate", "whatifs.filmjudge"]


# ------------------------------------------------------------------ due again: started by the pipeline, as the other proofs are (whatifs/reproof.py)
@pytest.fixture
def desk(FP, monkeypatch, setting):
    """The look proven once, his pipeline running, GitHub faked: d.sent = the workflows started, d.live = GitHub's list of runs, d.now = the clock."""
    import types
    d = types.SimpleNamespace(sent=[], live=[], now=NOW, FP=FP)
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs=None, **k: d.sent.append((wf, dict(inputs or {}))) or True); monkeypatch.setattr(MG, "_gh", lambda path: {"workflow_runs": list(d.live)})
    from whatifs import drift as DR
    for m in (DOOR, DR): monkeypatch.setattr(m, "iso", lambda t=None: (t or d.now).strftime("%Y-%m-%dT%H:%M:%SZ"))
    setting("DRIFT_ON", "TRUE"); setting("PROOF_SELF_ON", "TRUE"); setting("SHORT_BEAT_ON", "TRUE"); core.set_setting("PAUSED", "FALSE")
    d.again = lambda: FP.again(d.now); d.change = lambda: monkeypatch.setattr(BEAT, "FIRST_LOOK", BEAT.FIRST_LOOK + " "); return d

def test_its_first_run_is_never_started_by_the_pipeline_and_a_proven_look_is_left_alone(desk):
    assert desk.again() == "" and desk.sent == []; desk.FP.calibrate(look=_reads(desk.FP)); assert desk.again() == "" and desk.sent == []

def test_a_changed_look_is_proven_again_once_by_the_same_workflow(desk):
    desk.FP.calibrate(look=_reads(desk.FP)); desk.change(); assert desk.again() == "started" and desk.sent == [("calibrate.yml", {"form": "D", "mode": "first", "model": ""})]
    for _ in range(5): desk.now += 5 * H; desk.again()
    assert len(desk.sent) == 1; got = [r for r in core.store().rows("Model_Changes") if r.get("kind") == "proof_start"]; assert len(got) == 1 and got[0]["role"] == "first_look" and desk.FP.version() in got[0]["detail"]
    desk.FP.calibrate(look=_reads(desk.FP, wrong=("1a", "3a"))); desk.now += 90 * 24 * H; assert desk.again() == "" and len(desk.sent) == 1      # it did not pass on this look: not asked again, and nothing is ever held for it
    desk.change(); assert desk.again() == "started" and len(desk.sent) == 2                                                          # another look is another question

def test_a_run_that_stopped_at_rs_0_is_asked_again_after_a_day_and_a_lost_one_after_four_weeks(desk, monkeypatch):
    desk.FP.calibrate(look=_reads(desk.FP)); desk.change(); desk.again(); desk.now += H
    door = G.extras_allowed; monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "full")); desk.FP.calibrate(look=_reads(desk.FP)); monkeypatch.setattr(G, "extras_allowed", door)
    desk.now += 20 * H; assert desk.again() == ""; desk.now += 4 * H; assert desk.again() == "started"
    desk.now += 27 * 24 * H; assert desk.again() == ""; desk.now += 25 * H; assert desk.again() == "started" and len(desk.sent) == 3

@pytest.mark.parametrize("why", ["cell", "paused", "live", "money", "beat"])
def test_nothing_is_started_with_its_cell_off_in_a_pause_beside_a_live_run_or_without_the_money(desk, monkeypatch, setting, why):
    desk.FP.calibrate(look=_reads(desk.FP)); desk.change()
    if why == "cell": setting("PROOF_SELF_ON", "FALSE")
    if why == "beat": setting("SHORT_BEAT_ON", "FALSE")
    if why == "paused": core.set_setting("PAUSED", "TRUE")
    if why == "live": desk.live.append({"status": "in_progress"})
    if why == "money": monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "the month is full"))
    assert desk.again() == "" and desk.sent == []; core.set_setting("PAUSED", "FALSE")

def test_the_real_tick_starts_it_and_not_in_a_pause(desk, setting):
    desk.FP.calibrate(look=_reads(desk.FP)); desk.change(); setting("PAUSED", "TRUE"); MG.tick(); assert desk.sent == []
    setting("PAUSED", "FALSE"); MG.tick(); assert [x for x in desk.sent if x[0] == "calibrate.yml"] == [("calibrate.yml", {"form": "D", "mode": "first", "model": ""})], desk.sent
