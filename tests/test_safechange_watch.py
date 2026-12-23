"""SAFECHANGE point 1 (22 Dec 2026): the watch on results sees the Shorts. After a change the newest 5 to 10 Shorts stand against those before it - the film
judge's first word and the pictures made again; a clear fall takes the newest change back by itself, one line to him. Views are never the trigger."""
import datetime as dt, json, random
import pytest
from whatifs import core, drift as DR, steward as STW
from whatifs.core import iso
from whatifs.org import risk as RK, execute as EX
from tests.conftest import OLD_DRIFT
from tests import safechange_kit as K
from tests.safechange_kit import T0, D, OLD, NEW


@pytest.fixture(autouse=True)
def _on(fresh_store):
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("DRIFT_WATCH_ON", "FALSE")


def look(days): return RK.run(T0 + days * D)
def rows(): return [r for r in RK._rows(core.store()) if r["key"] == "short_results"]


def test_a_writer_the_judge_refuses_goes_back_by_itself_and_he_is_told_once(monkeypatch):
    K.before(); K.on_probation(monkeypatch); n0 = len(K.cards()); K.after("00100")                     # 8 of 10 before, 1 of 5 after: not clear yet
    look(11); assert K.in_use("opus") == NEW and rows() == []
    K.run_of(106, T0 + 10.5 * D, "0"); look(12)                                                        # 1 of 6: clear
    assert K.in_use("opus") == OLD and DR._tstate()["opus"]["state"] == "rolled_back" and NEW in DR._tstate()["opus"]["rejected"]
    new = K.cards()[n0:]; assert [c["kind"] for c in new] == ["text_model_back"], [c["kind"] for c in new]
    assert "passed 1 of the 6 Shorts" in new[0]["text"] and "8 of 10" in new[0]["text"], new[0]["text"]
    for d in (13, 14, 15): look(d)                                                                     # nothing is undone twice, nobody is told twice
    assert len(K.cards()) == n0 + 1 and K.in_use("opus") == OLD and len(rows()) == 1


def test_a_model_as_good_as_the_old_one_stays_and_is_kept_after_ten_shorts(monkeypatch):
    K.before(); K.on_probation(monkeypatch); n0 = len(K.cards()); K.after("1101110111"); core.store().append("Analytics", [{"yt_id": f"y{i}", "engaged_views": 0, "views": 1} for i in range(9)])
    for d in range(1, 26): look(d)
    assert K.in_use("opus") == NEW and len(K.cards()) == n0                                            # views fell to nothing: never a reason
    sw = [r for r in K.changes("opus") if r["kind"] == "switch"]; assert [r["state"] for r in sw] == ["kept"] and sw[0]["closed"]


def test_fewer_than_five_shorts_say_nothing_on_either_side(monkeypatch):
    K.before("1111"); K.on_probation(monkeypatch); K.after("0000000"); look(20); assert K.in_use("opus") == NEW      # four before: nothing to compare with
    core.store().replace("Specials", []); K.before(); K.after("0000"); look(20); assert K.in_use("opus") == NEW


def test_more_pictures_made_again_is_a_fall_too(monkeypatch):
    K.before("1111111111", again=1); K.on_probation(monkeypatch); K.after("111111", again=7); look(13)
    assert K.in_use("opus") == OLD; said = K.cards("text_model_back")[0]["text"]
    assert "pictures were made again" in said and "33 of 100" in said and "7 of 100" in said, said


def test_a_short_lost_before_the_judge_counts_as_not_passed_and_a_crash_does_not(monkeypatch):
    lost = {"text": "1", "gate": "h"}
    K.before(); K.on_probation(monkeypatch)
    for i in range(6): K.short(101 + i, T0 + (i * 2 + 1) * D, None, steps={}, status="FAILED (a network error)", pics=0)
    look(14); assert K.in_use("opus") == NEW                                                           # a crash says nothing about the writer
    for i in range(5): K.short(121 + i, T0 + (i * 2 + 2) * D, None, steps=lost, status="HELD (short_open)", pics=0)
    look(15); assert K.in_use("opus") == OLD                                                           # five of five held at their own gate: never judged, never passed


def test_two_judges_are_never_compared_and_no_judge_is_ever_loosened(monkeypatch):
    K.before(judge="v1"); K.on_probation(monkeypatch, role="gem_pro", old=K.G + "a-pro", new=K.G + "b-pro"); K.after("0000000", judge="v2"); look(16)
    assert K.in_use("gem_pro") == K.G + "b-pro" and rows() == []                                       # the new judge refuses more: that alone never brings the milder one back


def test_the_picture_eye_changed_so_its_count_is_not_compared(monkeypatch):
    K.before("1111111111", again=0); K.on_probation(monkeypatch, role="gem_flash", old=K.G + "a-flash", new=K.G + "b-flash"); K.after("1111111", again=9); look(16)
    assert K.in_use("gem_flash") == K.G + "b-flash"


def test_the_way_back_stands_after_the_week_of_probation(monkeypatch):
    """The closing look settles a text model after 7 days - three or four Shorts. The way back stays until its Shorts have spoken."""
    K.before(); K.on_probation(monkeypatch); K.after("0000000")
    monkeypatch.setattr(DR, "canary_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(DR, "golden", lambda role: [{"id": "t", "system": "s", "prompt": "p"}])
    monkeypatch.setattr(DR, "run_mechanical", lambda role, mid, tasks: [{"kind": "mech", "ok": True, "text": "x", "task": "t"}])
    monkeypatch.setattr(DR, "looks", lambda *a, **k: [{"kind": "planted", "named": "whole"}, {"kind": "look", "named": "same"}, {"kind": "look", "named": "cand"}])
    assert DR.closing_look("opus") == "PASS" and DR._tstate()["opus"]["state"] == "settled"
    look(15); assert K.in_use("opus") == OLD and len(K.cards("text_model_back")) == 1


def test_a_clip_maker_goes_back_and_is_not_picked_again(monkeypatch):
    A, B = "maker/a/image-to-video", "maker/b/image-to-video"
    core.set_setting("CLIP_VALUE_ON", "FALSE"); core.set_setting("FAL_HERO_MODEL", A); core.set_setting("SHORT_SHARE_S1", "100")
    core.set_setting("MODEL_LADDERS", json.dumps({"hero": [{"id": B, "usd": 0.3}, {"id": A, "usd": 0.4}]}))
    K.before(); monkeypatch.setattr(STW, "iso", lambda *a: iso(T0)); STW.switch("hero", {"id": B, "usd": 0.3}, "tested better (8.0 vs 6.0)"); n0 = len(K.cards())
    K.after("000000"); look(13)
    assert core.S("FAL_HERO_MODEL") == A and len(K.cards()) == n0 + 1 and not STW.usable(B)
    assert (STW.next_candidate("hero") or {}).get("id") != B
    assert [r["state"] for r in K.changes("hero")][0] == "went back"


def ticket(tid, key, old, new, at, dept="D14", state="applied"):
    row = {c: "" for c in core.TABS[EX.TAB]}
    row.update(id=tid, change_id="LC-" + tid, lever_class="B", dept=dept, target=key, old=old, new=new, state=state, applied_at=iso(at), created=iso(at), updated=iso(at), undo="[]", attempts="1")
    core.store().append(EX.TAB, [row]); core.set_setting(key, new); return row


def test_a_change_of_the_organisation_on_a_short_goes_back_through_the_engine(monkeypatch):
    K.before(); row = ticket("TCK-1", "SHORT_HOOK_WORDS_MAX", "12", "16", T0); EX._applied(row, {"id": "TCK-1", "subject": "longer first lines"}, "it reads 16", core.store(), T0)
    book = K.changes("SHORT_HOOK_WORDS_MAX"); assert [(r["kind"], r["from"], r["to"], r["detail"]) for r in book] == [("lever", "12", "16", "TCK-1")]
    n0 = len(K.cards()); K.after("000000"); look(13)
    assert core.S("SHORT_HOOK_WORDS_MAX") == "12" and EX._get("TCK-1", core.store())["state"] == "rolled_back"
    assert len(K.cards()) == n0 + 1 and "SHORT_HOOK_WORDS_MAX" not in K.cards()[-1]["text"].split(".")[0]          # plain words first
    EX._applied(ticket("TCK-2", "SHORTS_PER_WEEK", "3", "4", T0), {"id": "TCK-2", "subject": "x"}, "it reads 4", core.store(), T0)
    assert K.changes("SHORTS_PER_WEEK") == []                                                           # how many Shorts: no Short is made differently


def test_shorts_of_a_change_that_went_back_are_no_measure_for_the_next_one(monkeypatch):
    from whatifs import changes as CH
    K.before("1111111111"); K.on_probation(monkeypatch); K.after("000000"); look(13); assert K.in_use("opus") == OLD
    K.run_of(201, T0 + 14 * D, "11111"); K.tab(opus=OLD, sonnet=OLD); monkeypatch.setattr(DR, "iso", lambda *a: iso(T0 + 25 * D)); DR.switch_text("sonnet", NEW, "its shadow test passed")
    K.run_of(301, T0 + 26 * D, "00000"); got = CH.read(next(c for c in CH.on_trial(T0 + 40 * D) if c["role"] == "sonnet"), CH.shorts())["judge"]
    assert (got["n"], got["good"], got["n0"], got["good0"]) == (5, 0, 15, 15), got                        # the six bad ones of the other model are left out


def _chance(before_n, looks, make, sims, seed):
    from whatifs import changes as CH
    r = random.Random(seed); hit = 0
    for _ in range(sims):
        out = False
        for m in ("judge", "pictures"):
            b, a = [make[m](r) for _ in range(before_n)], [make[m](r) for _ in range(max(looks))]
            out = out or any(CH.chance(b, a[:n]) <= CH.FALL_P[m] for n in looks)
        hit += out
    return hit / sims


def test_chance_alone_undoes_a_good_change_about_one_time_in_twenty():
    """MEASURED here, not assumed: a change that changes NOTHING, both measures looked at with every Short from the 5th to the 10th; and a bad one."""
    from whatifs import changes as CH
    assert (CH.LOOK_MIN, CH.LOOK_MAX) == (5, 10); looks = range(5, 11)
    share = lambda p: (lambda r: round(sum(r.random() < p for _ in range(14)) / 14, 3))
    for base in (0.5, 0.8):
        same = _chance(20, looks, {"judge": lambda r: float(r.random() > base), "pictures": share(0.2)}, 500, 7); assert same <= 0.075, (base, same)      # 0.05 + what 500 rounds can add by luck
    r = random.Random(3); hit = 0
    for _ in range(300):
        b, a = [float(r.random() > 0.8) for _ in range(20)], [float(r.random() > 0.2) for _ in range(10)]; hit += any(CH.chance(b, a[:n]) <= CH.FALL_P["judge"] for n in looks)
    assert hit / 300 >= 0.8, hit / 300                                                                   # from 8 in 10 passed to 2 in 10: seen in most cases


def test_the_daily_job_really_asks_it(monkeypatch):
    """The live caller: learn -> cli.strategy_round -> strategy.review -> risk.run -> this watch."""
    from whatifs import cli, changes as CH
    core.set_setting("PAUSED", "FALSE"); asked = []
    monkeypatch.setattr(CH, "watch", lambda now=None, st=None: asked.append(1) or [])
    assert cli.strategy_round() is True and asked and any(w["id"] == "short_results" for w in RK.WATCH)
    core.set_setting("SHORT_WATCH_ON", "FALSE"); asked.clear(); RK.run(T0); assert not asked


def test_the_clip_maker_of_the_form_d_shorts_is_looked_at_from_its_second_short_too(setting):
    """The join of 23 Dec 2026: TOOLS 4 may take a new clip maker for the Shorts under a role of its own; clips that stand still end it as early as the older one."""
    from whatifs import changes as CH
    films = [{"id": f"b{i}", "at": T0 - (12 - i) * D, "passed": True, "judge": "j", "again": 0.0, "still": False, "old": ""} for i in range(10)] + [{"id": f"a{i}", "at": T0 + (i + 1) * D, "passed": None, "judge": "", "again": 0.0, "still": True, "old": ""} for i in range(2)]
    for role, fell in (("hero", True), ("short_clip", True), ("short_plain", None)):
        got = CH.read({"ts": iso(T0), "role": role, "from": "a", "to": "b"}, films, T0 + 5 * D); assert (got.get("clips") or {}).get("fell") is fell, role
