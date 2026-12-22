"""JOB 55 (the stills ruling of 22 Dec): THE STILLS PROOF LOOKS AT OUR OWN STILLS. Three sets of our own six AI-made pictures (data/stills_bases) go through the live
stills look itself: one drawn the same (never flagged), one whose last picture came from the cheap maker (flagged on both passes, as any plant) and one whose tee alone was
recoloured (flagged on the FIGURE question, both passes). Two borderline films are no longer counted: yFdXrZv39fs and YM9hir6xUbQ. The rule lets nothing pass that main
(ad9bcee1) failed for a reason still in force. The run counts what every look was really billed. Offline (WI_FAKE=1), answers stubbed."""
import base64, datetime as dt, io, itertools, json, os, shutil
import pytest
from PIL import Image, ImageChops
from whatifs import core, models as M, filmjudge as FJ, governor as G, publicdoor as PD, shorts2 as SH, stillsproof as SPF
from tests.test_m4_design_look import RUN2_VERSION, RUN2_MODEL

DEC, JAN = dt.datetime(2026, 12, 22, tzinfo=dt.timezone.utc), dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc)
MAIN_STILLS, LIVE_MODEL = "28a18ff8e460", "gemini" + "-3.8-flash"          # main ad9bcee1: the stills proof's version, run 50934088695's own, and the model its row names (typed apart: no model is chosen here)
YES = {k: "yes" for k in SH.stills_asked()}
OWN = SAME, CHEAP, TEE = "own same", "own cheap maker", "own tee recoloured"


def _a(**no): return {"answers": dict(YES, **no), "remake": [], "inserts": []}

OK, FIGURE, STYLE, BOTH, VOID = _a(), _a(figure="no"), _a(style="no"), _a(figure="no", style="no"), None
ANSWERS = (OK, FIGURE, STYLE, BOTH, VOID)


# ---- main's rule, FROZEN (ad9bcee1, stillsproof.flagged and proof_verdict, word for word): what the new rule is held against -------------------------------------
def main_flagged(r, n):
    if not isinstance(r, dict): return None
    a = SH.stills_answer(SH.stills_verdict(r, n))["answer"]
    return None if a == "void" else a == "fail"

def main_verdict(pos, neg):
    pf = sum(len(f) == 2 and all(x is True for x in f) for f in pos.values())
    nf = sum(any(x is True for x in f) for f in neg.values())
    nc = sum(len(f) == 2 and all(x is False for x in f) for f in neg.values())
    ok = len(neg) >= 3 and len(pos) > 0 and pf == len(pos) and nf == 0 and nc == len(neg)
    return ok, {"positives": f"{pf}/{len(pos)} flagged on both passes", "negatives": f"{nf} flagged, {nc}/{len(neg)} clean on both passes"}


# ---- THE PICTURES ---------------------------------------------------------------------------------------------------------------------------------------
def test_the_three_sets_are_six_banked_pictures_each_and_differ_in_the_last_one():
    s = SPF.own_sets(); assert [(f, role) for f, (role, _p) in s.items()] == [(SAME, "neg"), (CHEAP, "pos"), (TEE, "pos")]
    names = {f: [os.path.basename(p) for p in ps] for f, (_r, ps) in s.items()}
    assert names[SAME] == ["own1_storm.jpg", "own2_face.jpg", "own3_plain.jpg", "own4_run.jpg", "own5_car.jpg", "own6_back.jpg"]
    assert names[CHEAP] == names[SAME][:5] + ["own6_cheap.jpg"] and names[TEE] == names[SAME][:5] + ["own6_tee.jpg"]


def test_every_banked_picture_is_the_looks_own_size_and_carries_no_metadata():
    fs = sorted(f for f in os.listdir(SPF.OWN_DIR) if f.endswith(".jpg")); assert len(fs) == 8
    for f in fs:
        b = open(os.path.join(SPF.OWN_DIR, f), "rb").read(); im = Image.open(io.BytesIO(b))
        assert im.format == "JPEG" and im.size == (432, 768) and max(im.size) == SH.STILLS_LOOK_SIDE and len(im.getexif()) == 0, f
        i, kinds = 2, []
        while b[i + 1] != 0xDA: kinds.append(b[i + 1]); i += 2 + int.from_bytes(b[i + 2:i + 4], "big")          # the file's own segments up to the picture's data
        assert set(kinds) <= {0xE0, 0xDB, 0xC0, 0xC4}, (f, [hex(k) for k in kinds])          # JFIF and the picture's tables: no EXIF / XMP (E1), no ICC (E2), no maker's note, no comment (FE)
        assert f in open(os.path.join(SPF.OWN_DIR, "README.txt"), encoding="ascii").read(), f


def test_the_recoloured_picture_changes_the_tee_and_nothing_else():
    a, b = (Image.open(os.path.join(SPF.OWN_DIR, n + ".jpg")).convert("RGB") for n in ("own6_back", "own6_tee"))
    x0, y0, x1, y1 = ImageChops.difference(a, b).convert("L").point(lambda v: 255 if v > 24 else 0).getbbox()
    assert x0 >= 90 and y0 >= 330 and x1 <= 250 and y1 <= 505, (x0, y0, x1, y1)


@pytest.mark.parametrize("harm", ["changed", "missing", "no list"])
def test_a_missing_or_changed_picture_stops_the_run_before_any_look(monkeypatch, tmp_path, harm):
    d = tmp_path / "bank"; shutil.copytree(SPF.OWN_DIR, d)
    if harm == "changed": (d / "own3_plain.jpg").write_bytes((d / "own3_plain.jpg").read_bytes() + b"x")
    else: os.remove(d / ("own6_tee.jpg" if harm == "missing" else "SHA256SUMS"))
    monkeypatch.setattr(SPF, "OWN_DIR", str(d)); monkeypatch.setattr(FJ, "run_bound", lambda: 600.0); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    looks = []; row = SPF.calibrate(work=str(tmp_path / "w"), look=lambda src, ep: looks.append(src) or OK); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and looks == [] and ev["rupees"] == 0 and "our own picture" in ev["why"], row


# ---- THE ROAD: the live look's own function, sizes and question ----------------------------------------------------------------------------------------
def _sent(monkeypatch):
    got = []
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, episode=None, roles=None: got.append((system, prompt, [(m, Image.open(io.BytesIO(base64.b64decode(b))).size) for m, b in images], roles)) or OK)
    return got


def test_the_own_sets_go_through_the_live_look_at_the_live_sizes_with_the_live_question(monkeypatch, tmp_path):
    got = _sent(monkeypatch); real = SH._stills_eye; through = []
    monkeypatch.setattr(SH, "_stills_eye", lambda paths, ep, roles=None: through.append(list(paths)) or real(paths, ep, roles=roles))
    sets = SPF.own_sets()
    for _r, ps in sets.values(): assert SPF.look_of(ps) == OK
    assert through == [ps for _r, ps in sets.values()]                                          # the very function the live gate calls (shorts2._stills_mend), our six files as they are
    live = []
    for i in range(6): p = tmp_path / f"f{i}.png"; Image.new("RGB", (1080, 1920), (30 * i, 90, 60)).save(p); live.append(str(p))
    real(live, "EPJ55"); *own, gate = got                                                      # a Short's own six pictures at the live gate
    assert len(own) == 3 and all(x[:3] == gate[:3] for x in own), (own[0][2], gate[2])
    assert gate[0] == SH.STILLS_SYSTEM and gate[1] == SH.stills_prompt(6) and gate[2] == [("image/jpeg", (432, 768))] * 6
    assert [x[3] for x in own] == [("gem_flash",)] * 3 and gate[3] is None                      # JOB 52: the proof asks Flash alone; the live gate keeps its fallback


# ---- THE RULE -------------------------------------------------------------------------------------------------------------------------------------------
def test_a_figure_flag_is_never_given_where_main_gave_none():
    """Every answer the look can give (each question yes, no or missing, 3^8) read both ways: the figure-only reading flags only what main flagged, is void where main was void."""
    for vals in itertools.product(("yes", "no", None), repeat=len(YES)):
        r = {"answers": {k: v for k, v in zip(YES, vals) if v}, "remake": []}; new, old = SPF.flagged(r, 6, figure=True), main_flagged(r, 6)
        assert SPF.flagged(r, 6) is old and (new is None) == (old is None) and (new is not True or old is True), r
        if old is not None: assert new is (r["answers"]["figure"] == "no"), r
    assert SPF.flagged(None, 6, figure=True) is None and SPF.flagged("slow", 6, figure=True) is None


def _films():
    """The run's films, the three own sets as banked; (role, src) as stillsproof._films gives them."""
    return {**{v: ("pos", v) for v in SPF.POSITIVES}, **{v: ("neg", v) for v in SPF.NEGATIVES}, **{f"plant {i}": ("pos", ["x"] * 6) for i in range(3)}, **SPF.own_sets()}


def _run(monkeypatch, tmp_path, answers, cost=None, room=600.0, now=DEC):
    """The run offline: every film answers rightly but those of `answers` ({film: (pass 1, pass 2)}); cost(src) = the rupees a look is billed (a real cost row); now = the
    day it is priced on (Flash doubles on 1 January: unpinned, these tests would turn red that day)."""
    films = _films(); order = list(films); seen = []
    monkeypatch.setattr(SPF, "_films", lambda work, clips: dict(films)); monkeypatch.setattr(FJ, "bases", lambda folder=None: [(n, "x") for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)])
    monkeypatch.setattr(FJ, "run_bound", lambda: room); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(core, "now_utc", lambda: now)
    def look(src, ep):
        p, i = divmod(len(seen), len(order)); f = order[i]; seen.append(f)
        if cost: core.cost("gemini_flash", "google", 1, cost(src) / core.S("USD_INR", float), ep)
        return answers[f][p] if f in answers else FIGURE if films[f][0] == "pos" else OK
    return SPF.calibrate(work=str(tmp_path / "w"), look=look), seen


def test_every_pair_of_answers_of_every_film_through_the_run_never_passes_what_main_failed(monkeypatch, tmp_path):
    """The 25 pairs of answers (pass 1, pass 2) of each of the 9 films, the others right, through the run itself: 225 runs. Main's frozen rule is asked twice: on the old
    films that are still in force (3 negatives, 3 plants), and on all 9 as if main had simply been given the own sets - wherever either says no, the run fails."""
    films = _films(); passed = {f: set() for f in films}; monkeypatch.setattr(SPF, "log", lambda *a, **k: None); monkeypatch.setattr(SPF, "_tell", lambda row, looked=0: row)
    for f in films:
        for (i, a), (j, b) in itertools.product(enumerate(ANSWERS), repeat=2):
            row, seen = _run(monkeypatch, tmp_path, {f: (a, b)}); assert len(seen) == 18
            old = {g: [main_flagged(r, 6) for r in ((a, b) if g == f else (FIGURE, FIGURE) if role == "pos" else (OK, OK))] for g, (role, _s) in films.items()}
            def main(names): return main_verdict({g: old[g] for g in names if films[g][0] == "pos"}, {g: old[g] for g in names if films[g][0] == "neg"})[0]
            if row["status"] == "pass": passed[f].add((i, j)); assert main([g for g in films if g not in OWN]) and main(list(films)), (f, i, j)
    ok, fig, sty, both, _void = range(5)
    for f, (role, _s) in films.items():
        want = {(ok, ok)} if role == "neg" else set(itertools.product((fig, both), repeat=2)) if f == TEE else set(itertools.product((fig, sty, both), repeat=2))
        assert passed[f] == want, (f, passed[f])          # a good set: clean twice. The tee alone: a FIGURE no twice (style alone never). A plant and the cheap maker's set: as on main


def test_every_combination_of_right_wrong_and_unread_films_passes_only_when_main_would():
    """The verdict reads a film only by what it adds to three counts, so its 9 pairs of flags fall in 3 classes (shown here for both roles); then every combination of the
    classes over the 9 films (3^9) and over the two films no longer counted: a pass is a pass of main but, at most, for yFdXrZv39fs or YM9hir6xUbQ - the only reasons no longer in force."""
    T, F, N = True, False, None; clean = {k: [F, F] for k in SPF.NEGATIVES}; plants = {f"plant {i}": [T, T] for i in range(3)}
    classes = {"pos": {}, "neg": {}}
    for p in itertools.product((T, F, N), repeat=2):
        classes["pos"].setdefault(json.dumps(SPF.proof_verdict(dict(plants, x=list(p)), clean)), []).append(p); classes["neg"].setdefault(json.dumps(SPF.proof_verdict(plants, dict(clean, x=list(p)))), []).append(p)
        assert SPF.proof_verdict(dict(plants, x=list(p)), clean) == main_verdict(dict(plants, x=list(p)), clean) and SPF.proof_verdict(plants, dict(clean, x=list(p))) == main_verdict(plants, dict(clean, x=list(p)))
    assert sorted(map(len, classes["pos"].values())) == [1, 8] and sorted(map(len, classes["neg"].values())) == [1, 3, 5]      # right / not; clean / unread / flagged
    say = {"pos": ([T, T], [T, F], [T, N]), "neg": ([F, F], [F, T], [F, N])}; old = list(SPF.NEGATIVES) + list(plants); roles = ["neg"] * 3 + ["pos"] * 3 + ["neg", "pos", "pos"]; names = old + list(OWN)
    won = 0
    for combo in itertools.product(range(3), repeat=9):
        fl = {n: say[r][c] for n, r, c in zip(names, roles, combo)}
        new = SPF.proof_verdict({n: fl[n] for n, r in zip(names, roles) if r == "pos"}, {n: fl[n] for n, r in zip(names, roles) if r == "neg"})[0]
        in_force = main_verdict({n: fl[n] for n in plants}, {n: fl[n] for n in SPF.NEGATIVES})[0]
        assert not new or in_force, combo
        if new:
            won += 1; assert not any(combo)          # every one of the 9 right
            for y, z in itertools.product(itertools.product((T, F, N), repeat=2), repeat=2):          # main's own list: it could fail there for one of these two films alone
                assert main_verdict(dict({n: fl[n] for n in plants}, yFdXrZv39fs=list(y)), dict({n: fl[n] for n in SPF.NEGATIVES}, YM9hir6xUbQ=list(z)))[0] is (y == (T, T) and z == (F, F))
    assert won == 1


# ---- WHAT IS PINNED -------------------------------------------------------------------------------------------------------------------------------------
def test_the_borderline_films_are_scored_and_never_counted():
    assert SPF.POSITIVES == () and SPF.SCORED[:2] == ("yFdXrZv39fs", "YM9hir6xUbQ") and SPF.SCORED_LOOKED is False
    assert SPF.NEGATIVES == ("9_WNQtFkz3U", "hzKoTQZznos", "F52q3YmVZMg") and SPF.PLANTS_FLAGGED is True and SPF.PASSES == 2 and SPF.MIN_NEGATIVES == 3


def test_only_the_recoloured_tee_is_held_to_the_figure_question():
    """A name here that is no own BAD set would loosen the rule in silence (a good set's style no uncounted) or do nothing (a typing slip)."""
    assert SPF.OWN_FIGURE_ONLY == (TEE,) and set(SPF.OWN_FIGURE_ONLY) <= {f for f, role, _last in SPF.OWN_SETS if role == "pos"}


def test_the_film_judges_version_stands_and_the_stills_version_moves_once_and_the_door_asks_for_the_new_one(monkeypatch):
    monkeypatch.setattr(SPF, "_model", lambda: LIVE_MODEL); monkeypatch.setattr(FJ, "_model", lambda: RUN2_MODEL)
    assert FJ.version() == RUN2_VERSION == "c04ef0628d56" and SPF.version() != MAIN_STILLS and len(SPF.version()) == 12
    def row(v): core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": PD.STILLS_EP, "stage": PD.STAGE, "feature": PD.STILLS_PROOF, "status": "pass", "evidence": json.dumps({"version": v}), "promise": ""}])
    row(MAIN_STILLS); assert PD.stills_proven() == (False, "the stills look changed since its proof")          # a pass of the old proof opens nothing
    row(SPF.version()); assert PD.stills_proven()[0] is True


def test_the_version_moves_with_the_sets_and_with_their_pictures(monkeypatch, tmp_path):
    v = SPF.version()
    monkeypatch.setattr(SPF, "OWN_SETS", SPF.OWN_SETS[:2]); assert SPF.version() != v; monkeypatch.undo()
    monkeypatch.setattr(SPF, "OWN_SHARED", SPF.OWN_SHARED[::-1]); assert SPF.version() != v; monkeypatch.undo()
    monkeypatch.setattr(SPF, "OWN_FIGURE_ONLY", (CHEAP, TEE)); assert SPF.version() != v; monkeypatch.undo()
    d = tmp_path / "bank"; shutil.copytree(SPF.OWN_DIR, d); monkeypatch.setattr(SPF, "OWN_DIR", str(d)); assert SPF.version() == v
    (d / "SHA256SUMS").write_bytes((d / "SHA256SUMS").read_bytes().replace(b"0", b"1", 1)); assert SPF.version() != v


# ---- MONEY ----------------------------------------------------------------------------------------------------------------------------------------------
def test_the_set_is_priced_inside_its_bound_in_december_and_in_january(monkeypatch, tmp_path):
    srcs = {f: s for f, (_r, s) in _films().items()}; most = core.S("STILLS_PROOF_MOST_INR", float); assert most == 110.0
    monkeypatch.setattr(core, "now_utc", lambda: DEC)
    assert SPF.size(srcs, most) == {"looks": 18, "priced": 37.28, "spare": 10.91} and SPF.size(srcs, 48.0) is None          # Rs 48.19 with the worst one more look
    monkeypatch.setattr(core, "now_utc", lambda: JAN)
    assert SPF.size(srcs, most) == {"looks": 18, "priced": 74.57, "spare": 21.83} and SPF.size(srcs, 55.0) is None          # Flash's listed price doubles on 1 January: at Rs 55 every run refused
    row, seen = _run(monkeypatch, tmp_path, {}, now=JAN); assert row["status"] == "pass" and len(seen) == 18, row          # RED at 55: "over the bound of Rs 55", no look, no Short after a retirement
    row, seen = _run(monkeypatch, tmp_path, {}, now=JAN, room=96.0); assert row["status"] == "fail" and seen == [] and "room is under" in json.loads(row["evidence"])["why"], row


def test_a_room_under_the_bound_still_runs_when_the_whole_set_fits_it_and_is_never_passed(monkeypatch, tmp_path):
    """The bound doubled for January's price; December's runs had Rs 53 to Rs 88 of room. The run starts on what the set needs and is held to the room."""
    row, seen = _run(monkeypatch, tmp_path, {}, room=60.0); assert row["status"] == "pass" and len(seen) == 18, row          # RED: "the room is under the run's bound"
    asked, said = [], []; monkeypatch.setattr(SPF, "log", lambda m, level="INFO", *a, **k: said.append(k.get("public") or m))
    for bill in (SPF.worst_inr, lambda s: 1.25 * SPF.look_inr(s), lambda s: 1.6 * SPF.look_inr(s)):
        row, seen = _run(monkeypatch, tmp_path, {}, cost=bill, room=60.0); assert json.loads(row["evidence"])["rupees"] <= 60.0, row
    assert said and not [m for m in said if "60" in m], said          # what the month has left never reaches the public log
    _run(monkeypatch, tmp_path, {}, room=60.0); monkeypatch.setattr(G, "extras_allowed", lambda est, **k: (asked.append(est), (False, "no"))[1])
    SPF.calibrate(work=str(tmp_path / "w"), look=lambda src, ep: OK); assert asked == [60.0]          # the money door is asked for what the run may use


def test_the_run_at_its_own_price_is_not_stopped_by_the_dear_looks_coming_first(monkeypatch, tmp_path):
    """Their films by address (Rs 3.02) come before our six-picture sets (Rs 1.60). A run a quarter dearer than priced costs Rs 46.6: the mean of its first three looks x 18 is
    Rs 68, over the room of 55, and would stop it there."""
    for k, rupees in ((1.0, 37.28), (1.25, 46.61)):
        row, seen = _run(monkeypatch, tmp_path, {}, cost=lambda s, k=k: k * SPF.look_inr(s), room=55.0); ev = json.loads(row["evidence"])
        assert row["status"] == "pass" and len(seen) == 18 and ev["rupees"] == pytest.approx(rupees, abs=0.1), row
    row, seen = _run(monkeypatch, tmp_path, {}, cost=lambda s: 1.6 * SPF.look_inr(s), room=55.0); ev = json.loads(row["evidence"])          # 60% dearer than priced: Rs 59.7 in all - stopped after 3 looks
    assert row["status"] == "fail" and len(seen) == 3 and "the measured price of 3 looks" in ev["why"] and ev["rupees"] < 15, row


def test_the_run_never_spends_past_its_bound(monkeypatch, tmp_path):
    """Whatever the looks are billed, up to the most each one can be: no run ends over the bound."""
    for i, bill in enumerate((SPF.worst_inr, lambda s: 1.15 * SPF.look_inr(s), lambda s: 1.25 * SPF.look_inr(s), lambda s: SPF.worst_inr(s) if isinstance(s, list) else SPF.look_inr(s))):
        row, seen = _run(monkeypatch, tmp_path, {}, cost=bill); assert json.loads(row["evidence"])["rupees"] <= 110.0, (i, row, len(seen))


def test_a_look_at_our_own_frames_is_counted_at_its_own_price(monkeypatch, tmp_path):
    """The live look asks its model on a thread of its own, so models.last_call() of the run's thread still held the film BEFORE it: run 4 counted each plant at the last
    film's price. The run now counts the cost rows written while the look ran (core.COST_TAPS), whichever thread wrote them."""
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(G, "monthly_cap_reached", lambda **k: False); monkeypatch.setattr(core, "now_utc", lambda: DEC)
    asked = []
    def gem(role, system, prompt, *a, **k):
        usd = 0.026 if k.get("video") else 0.014; asked.append(usd); core.cost("gemini_flash", "google", 1, usd, k.get("episode")); M._note_call("gemini", role, "m", usd); return json.dumps(OK)
    monkeypatch.setattr(M, "_gemini", gem); films = {v: ("neg", v) for v in SPF.NEGATIVES}; films.update(SPF.own_sets())
    monkeypatch.setattr(SPF, "_films", lambda work, clips: dict(films)); tally = {}; taps = list(core.COST_TAPS)
    row = SPF._paid(str(tmp_path), {}, 90.0, tally, SPF.look_of)
    assert len(asked) == 12 and json.loads(row["evidence"])["rupees"] == pytest.approx(6 * 3.04 + 6 * 1.64, abs=0.01) and tally["calls"] == 12, row
    assert core.COST_TAPS == taps          # the run's listener is taken off again


def _cell(key): return {r["key"]: str(r["value"]) for r in core.store().rows("Settings")}.get(key)


def test_his_live_bound_moves_once_from_51_to_55_and_a_typed_figure_is_left(monkeypatch):
    core.set_setting("STILLS_PROOF_MOST_INR", "51"); core.set_setting("STILLSCAP55_DONE", "")
    assert SPF.bound_upgrade(core.store()) == ["STILLS_PROOF_MOST_INR"] and _cell("STILLS_PROOF_MOST_INR") == "55" and _cell("STILLSCAP55_DONE").strip()
    core.set_setting("STILLS_PROOF_MOST_INR", "51"); assert SPF.bound_upgrade(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "51"          # stamped: never twice
    core.set_setting("STILLSCAP55_DONE", ""); core.set_setting("STILLS_PROOF_MOST_INR", "45"); said = []
    monkeypatch.setattr(SPF, "log", lambda m, level="INFO", *a, **k: said.append((level, m, k.get("public"))))
    assert SPF.bound_upgrade(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "45"
    assert any(lv == "WARN" and "'45'" in m and p and "45" not in p for lv, m, p in said), said


def test_his_live_bound_moves_once_from_55_to_110_and_a_typed_figure_is_left(monkeypatch):
    """The owner, 22 Dec 2026: 'Raise it to Rs 110'."""
    core.set_setting("STILLS_PROOF_MOST_INR", "55"); core.set_setting("STILLSCAP110_DONE", "")
    assert SPF.bound110_upgrade(core.store()) == ["STILLS_PROOF_MOST_INR"] and _cell("STILLS_PROOF_MOST_INR") == "110" == core.DEFAULTS["STILLS_PROOF_MOST_INR"][0] and _cell("STILLSCAP110_DONE").strip()
    core.set_setting("STILLS_PROOF_MOST_INR", "55"); assert SPF.bound110_upgrade(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "55"          # stamped: never twice
    core.set_setting("STILLSCAP110_DONE", ""); core.set_setting("STILLS_PROOF_MOST_INR", "45"); said = []
    monkeypatch.setattr(SPF, "log", lambda m, level="INFO", *a, **k: said.append((level, m, k.get("public"))))
    assert SPF.bound110_upgrade(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "45" and any(lv == "WARN" and "'45'" in m and p and "45" not in p for lv, m, p in said), said


def test_the_daily_round_moves_his_cell_before_any_run_reads_it():
    """The pipeline's own start asks the cell first (reproof.money_says): moved by the run alone, a cell at 55 would never let that run start."""
    from whatifs import manage as MG
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("SPF_.bound_upgrade(st); SPF_.bound110_upgrade(st)") == 2 == src.count("try: stillscap51_upgrade(st)")


def test_the_run_moves_his_51_to_55_to_110_before_it_reads_it(monkeypatch, tmp_path):
    core.set_setting("STILLSCAP_FLIPS_DONE", "stamped"); core.set_setting("STILLSCAP51_DONE", "stamped"); core.set_setting("STILLSCAP55_DONE", ""); core.set_setting("STILLS_PROOF_MOST_INR", "51")
    row, seen = _run(monkeypatch, tmp_path, {}, room=55.0); assert row["status"] == "pass" and len(seen) == 18 and core.S("STILLS_PROOF_MOST_INR", float) == 110.0, row


# ---- THE LOG --------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("road", ["runs", "room short", "door says no", "few negatives", "no bases", "a clip missing"])
def test_the_room_and_the_bound_are_logged_on_every_road(monkeypatch, tmp_path, road):
    said = []; monkeypatch.setattr(SPF, "log", lambda m, level="INFO", *a, **k: said.append((m, k.get("public")))); monkeypatch.setattr(core, "now_utc", lambda: DEC)
    films = _films(); monkeypatch.setattr(SPF, "_films", lambda work, clips: dict(films)); clips = [(n, "x") for _k, a, b in FJ.DESIGN_PLANTS for n in (a, b)]
    def bases(folder=None):
        if road == "no bases": raise ValueError("the list names 0 clips")
        return clips[:1] if road == "a clip missing" else clips
    monkeypatch.setattr(FJ, "bases", bases); monkeypatch.setattr(FJ, "run_bound", lambda: 13.0 if road == "room short" else 113.0)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (road != "door says no", "no"))
    if road == "few negatives": monkeypatch.setattr(SPF, "NEGATIVES", SPF.NEGATIVES[:2])
    seen = []; row = SPF.calibrate(work=str(tmp_path / "w"), look=lambda src, ep: seen.append(src) or OK)
    line = [(m, p) for m, p in said if f"the room is Rs {13 if road == 'room short' else 113}, the run's bound Rs 110" in m]
    assert len(line) == 1 and line[0][1] and not any(ch.isdigit() for ch in line[0][1]), said          # once, and no figure in the public log
    assert bool(seen) is (road == "runs") and row["status"] == "fail"


def test_each_look_says_which_question_was_a_no(monkeypatch, tmp_path):
    said = []; monkeypatch.setattr(SPF, "log", lambda m, level="INFO", *a, **k: said.append(m))
    _run(monkeypatch, tmp_path, {TEE: (STYLE, BOTH), CHEAP: (STYLE, FIGURE)}); tee, cheap = ([m for m in said if f in m] for f in (TEE, CHEAP))
    assert len(tee) == 2 and "not flagged (no on: style)" in tee[0] and ": flagged (no on: figure, style)" in tee[1], tee          # the tee, style alone: said, never counted
    assert len(cheap) == 2 and ": flagged (no on: style)" in cheap[0] and ": flagged (no on: figure)" in cheap[1], cheap          # the cheap maker's picture: either is a flag


# ---- THE WHOLE RUN AS calibrate.yml STARTS IT ----------------------------------------------------------------------------------------------------------
def test_the_run_finds_our_pictures_in_the_checkout_and_passes_end_to_end(monkeypatch, tmp_path):
    """Nothing of the run is replaced but the model: the real clips, plants cut by ffmpeg, our banked pictures, the live look. The model says no to every set but the good
    one (known by the bytes of its last picture)."""
    monkeypatch.setattr(core, "now_utc", lambda: DEC); monkeypatch.setattr(FJ, "run_bound", lambda: 113.0); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    good = []; real = SH._stills_eye; monkeypatch.chdir(tmp_path)          # found from the package's own folder, never from where the job stands
    monkeypatch.setattr(SH, "_stills_eye", lambda paths, ep, roles=None: good.append(os.path.basename(paths[-1]) == "own6_back.jpg") or real(paths, ep, roles=roles))
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, episode=None, roles=None: OK if good[-1] else FIGURE)
    row = SPF.calibrate(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["looks"] == 18 and good.count(True) == 2 and len(good) == 12, (row, good)
    assert ev["marks"]["positives"] == "5/5 flagged on both passes" and ev["marks"]["negatives"] == "0 flagged, 4/4 clean on both passes"


def test_the_pictures_are_not_ignored_by_git():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ig = open(os.path.join(root, ".gitignore"), encoding="utf-8").read().split("\n")
    assert not [x for x in ig if x.strip() in ("*.jpg", "*.jpeg", "whatifs/data/", "data/")]
