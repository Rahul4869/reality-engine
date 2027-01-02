"""QUIET2 (2 January 2027), after QUIET1: what the owner is told, and what his own tap still does, where the program touches no posted video. Offline."""
import ast, json, os

import pytest

from whatifs import contract as CON, core, factafter as FA, handback as HB, manage as MG, notify as NT, publicdoor as DOOR, publish as PUB, release as REL, shorts2 as SH
from tests.test_quiet1_2jan import H, NOW, SID, STEPS, all_steps, as_it_ships, ours, put, short_row      # noqa: F401 - fixtures

STUDIO = "https://studio.youtube.com/video/{}/edit"


def told(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


def film(vid, ep="EP8", **k): core.store().append("Episodes", [dict({"episode_id": ep, "status": "SCHEDULED", "yt_id": vid, "slot_et": core.iso(core.now_utc()), "title": "The Bell"}, **k)])


def three(vid):
    """The owner's three taps on one video; what each one said to him."""
    film(vid); said = [CON.unpost("EP8")]; said.append(told("uploads_private")[-1]["text"])
    core.store().update("Episodes", "episode_id", "EP8", {"kill": "KILL", "status": "SCHEDULED"}); MG.kill_check(); said.append(told("uploads_private")[-1]["text"])
    said.append(FA._answer({"dedupe_key": f"fact_wrong|{vid}|x"}, f"FACT DOWN {vid}")); return said


# ------------------------------------------------------------------ 1. true words
def test_where_our_own_door_said_no_he_reads_the_true_reason_and_no_second_tap(setting):
    setting("TWO_SCREENS_ON", "TRUE"); put("vPOSTED", "public")
    for said in three("vPOSTED"): assert "changes nothing on a posted video" in said and STUDIO.format("vPOSTED") in said and "did not accept" not in said and "ap again" not in said and "tried again" not in said, said
    assert PUB._fake_get("youtube", "vPOSTED")["sent"]["status"]["privacyStatus"] == "public" and not told("decided_post")


def test_where_youtube_itself_said_no_the_old_words_stay(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); put("vWAITS", "private"); monkeypatch.setattr(PUB, "yt_set_privacy", lambda v, p: False)
    down, alarm, kill, fact = three("vWAITS")
    assert "YouTube did not accept the change" in down and "Tap again" in down and "did NOT work" in alarm and "tried again at the next run" in kill and "YouTube did not make it private - tap again" in fact


def test_the_reason_names_a_person_and_is_silent_when_nobody_is_sure(setting, monkeypatch):
    put("vHIS", "private"); assert PUB.not_ours("vHIS") == ""
    monkeypatch.setattr(DOOR, "film_of", lambda v: ("SH1", "short")); monkeypatch.setattr(DOOR, "hand_in", lambda f: "vHIS"); assert "A person put it up" in PUB.not_ours("vHIS") and STUDIO.format("vHIS") in PUB.not_ours("vHIS")
    setting("POSTED_HANDS_OFF_ON", "FALSE"); assert PUB.not_ours("vHIS") == ""
    setting("POSTED_HANDS_OFF_ON", "TRUE"); monkeypatch.setattr(PUB, "by_person", lambda v: 1 / 0); assert PUB.not_ours("vHIS") == ""


# ------------------------------------------------------------------ 2. who sends the answers
@pytest.mark.parametrize("mode", STEPS)
def test_the_turn_to_answers_says_who_sends_them(setting, monkeypatch, mode):
    from whatifs import turns as TURN
    all_steps(setting, mode); setting("SHORT_ANSWERS_ON", "FALSE"); monkeypatch.setattr(TURN, "films", lambda now: 99); assert TURN._answers(NOW) == "answers" and core.S("SHORT_ANSWERS_ON", bool)
    text = told("plan_turn")[-1]["text"]; assert ("the channel writes back" in text) is (mode == "program") and ("ready to copy on your posting page" in text and "Nothing is sent by itself" in text) is (mode != "program")


# ------------------------------------------------------------------ 3. a person's private file taken up before this change
def old_private(monkeypatch, vid="HANDold0001", **st):
    """As the code before QUIET1 left it: a person's private file is the film, its release record is open and it waits at the HD gate."""
    from whatifs import hdgate as HG
    core.store().append("Specials", [{"id": SID, "kind": "short", "title": "What If Every Clock Stopped", "status": "POSTED", "yt_id": vid, "made": core.iso(NOW), "slate": "story:clock", "script": "Every clock stops.", "premise": "What if every clock stopped?", "sec": 41.0}])
    DOOR.record_hand(SID, vid); PUB._ledger_add(vid, "short", "s", "s", NOW); REL._save(SID, "youtube", NOW, native_id=vid, state=REL.OPEN); HG.enter(vid, "short", NOW, ai=False); put(vid, "private")
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); monkeypatch.setattr(PUB, "yt_duration_s", lambda v: 41.0); return vid


def test_a_persons_private_file_from_before_is_told_once_and_never_opened(setting, monkeypatch):
    from whatifs import hdgate as HG
    all_steps(setting, "program"); vid = old_private(monkeypatch); was = PUB._fake_get("youtube", vid)
    for h in (1, 2, 30): HG.tick(NOW + H(h))
    (card,) = told("film_changed"); assert card["dedupe_key"] == f"film_changed|{SID}|private" and STUDIO.format(vid) in card["text"] and PUB._fake_get("youtube", vid) == was
    core.store().update("Owner_Actions", "id", card["id"], {"status": "ANSWERED"}); HG.tick(NOW + H(31)); assert len(told("film_changed")) == 1      # Seen is seen
    put(vid, "public"); HG.tick(NOW + H(32)); assert HG.row(vid)["state"] == HG.PUBLIC and len(told("film_changed")) == 1      # he opened it: written down as ever


def test_one_he_scheduled_in_studio_is_not_told(setting, monkeypatch):
    from whatifs import hdgate as HG
    all_steps(setting, "program"); vid = old_private(monkeypatch); real = PUB.yt_read; monkeypatch.setattr(PUB, "yt_read", lambda v: dict(real(v) or {}, publish_at=core.iso(NOW + H(40))))
    HG.tick(NOW + H(2)); assert not told("film_changed") and HG.row(vid)["state"] == HG.WAITING


# ------------------------------------------------------------------ 4. the owner's own tap, on what the program put up and opened
def opened(setting, vid="vOPEN", kind="long"):
    """The program put it up and opened it in step 3; then it fell back to step 1."""
    all_steps(setting, "program"); film(vid) if kind == "long" else ours(vid)
    if kind == "long": PUB._ledger_add(vid, "long", "s", "s", NOW); put(vid, "private")
    assert PUB.yt_set_privacy(vid, "public") and PUB.is_posted(vid) and not PUB.may_send(vid); all_steps(setting, "hand"); return vid


def privacy(vid): return PUB.yt_read(vid)["privacy"]


def test_take_it_down_takes_down_what_the_program_opened(setting):
    vid = opened(setting); said = CON.unpost("EP8"); assert privacy(vid) == "private" and "is private again" in said and not told("uploads_private")


def test_kill_takes_down_what_the_program_opened(setting):
    vid = opened(setting); core.store().update("Episodes", "episode_id", "EP8", {"kill": "KILL"}); MG.kill_check()
    assert privacy(vid) == "private" and core.store().rows("Episodes")[-1]["status"] == "KILLED" and not told("uploads_private")


def test_the_kill_of_the_release_step_takes_it_down_too(setting):
    vid = opened(setting); core.store().update("Episodes", "episode_id", "EP8", {"kill": "KILL"}); MG.release("EP8"); assert privacy(vid) == "private" and core.store().rows("Episodes")[-1]["status"] == "KILLED"


def test_the_wrong_fact_card_takes_down_what_the_program_opened(setting):
    vid = opened(setting, kind="short"); said = FA._answer({"dedupe_key": f"fact_wrong|{vid}|x"}, f"FACT DOWN {vid}"); assert said.startswith("done") and privacy(vid) == "private"


@pytest.mark.parametrize("how", ("no mark", "another hour", "a person's"))
def test_a_persons_own_video_is_left_alone_by_all_three(setting, monkeypatch, how):
    setting("TWO_SCREENS_ON", "TRUE"); vid = opened(setting)
    if how == "no mark": core.store().update(PUB.LEDGER, "yt_id", vid, {"opened": ""})
    elif how == "another hour": core.store().update(PUB.LEDGER, "yt_id", vid, {"opened": "program at " + core.iso(NOW - H(500))})
    else: monkeypatch.setattr(DOOR, "hand_in", lambda f: vid)
    core.store().update("Episodes", "episode_id", "EP8", {"kill": "KILL"}); MG.kill_check(); kill = told("uploads_private")[-1]["text"]
    for said in (kill, CON.unpost("EP8"), FA._answer({"dedupe_key": f"fact_wrong|{vid}|x"}, f"FACT DOWN {vid}")): assert STUDIO.format(vid) in said and "ap again" not in said and "tried again" not in said, said
    assert privacy(vid) == "public"


def test_a_kill_youtube_refused_is_tried_once_and_told_and_ends_when_he_hid_it_himself(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); vid = opened(setting); core.store().update("Episodes", "episode_id", "EP8", {"kill": "KILL"}); monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"refuse": ("privacy",)})
    MG.kill_check(); (alarm,) = told("uploads_private"); assert "tried once" in alarm["text"] and STUDIO.format(vid) in alarm["text"]; again = []; real = NT.send; monkeypatch.setattr(NT, "send", lambda kind, *a, **k: again.append(kind) or real(kind, *a, **k))
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {}); MG.kill_check(); MG.release("EP8"); row = core.store().rows("Episodes")[-1]
    assert privacy(vid) == "public" and row["kill"].startswith("KILL tried") and row["status"] == "SCHEDULED" and core.count_in(told("uploads_private")[0].get("count"), 1) == 1 and "uploads_private" not in again      # YouTube would take it now: no run asks by itself
    core.store().update("Episodes", "episode_id", "EP8", {"kill": "KILL"}); MG.kill_check(); assert privacy(vid) == "private" and core.store().rows("Episodes")[-1]["status"] == "KILLED"      # typed anew
    put("vHAND", "private"); film("vHAND", "EP9", kill="KILL tried 2027-01-02T00:00:00Z"); MG.kill_check(); assert core.store().rows("Episodes")[-1]["status"] == "KILLED"


def test_a_kill_before_it_is_public_is_asked_again_at_every_run(setting, monkeypatch):
    put("vWAITS", "private"); film("vWAITS", kill="KILL"); asked = []; monkeypatch.setattr(PUB, "yt_set_privacy", lambda v, p: asked.append(p) or False)
    MG.kill_check(); MG.kill_check(); assert asked == ["private"] * 2 and core.store().rows("Episodes")[-1]["kill"] == "KILL"


def test_nothing_but_the_three_taps_calls_that_door_and_it_knows_no_other_visibility():
    """The code is read: who calls publish.take_down, with which tap; who calls manage._kill_sent; and the only privacy the door writes."""
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); calls, kills, door = {}, set(), None
    for top in ("whatifs", "tools"):
        for folder, _dirs, files in os.walk(os.path.join(root, top)):
            for name in (f for f in files if f.endswith(".py")):
                tree = ast.parse(open(os.path.join(folder, name), encoding="utf-8-sig").read())
                for n in ast.walk(tree):      # nobody takes the name along without calling it
                    if isinstance(n, ast.Constant) and n.value == "take_down": raise AssertionError(name)
                for fn in tree.body:
                    for n in ast.walk(fn):
                        if isinstance(n, ast.Name) and n.id == "take_down" or isinstance(n, ast.Attribute) and n.attr == "take_down": calls.setdefault(f"{name}:{getattr(fn, 'name', '')}", [])
                        if isinstance(n, ast.Call) and ast.unparse(n.func).split(".")[-1] == "take_down": calls.setdefault(f"{name}:{getattr(fn, 'name', '')}", []).append(n.args[1].value)
                        if isinstance(n, ast.Call) and ast.unparse(n.func).split(".")[-1] == "_kill_sent": kills.add(f"{name}:{getattr(fn, 'name', '')}")
                    if name == "publish.py" and getattr(fn, "name", "") == "take_down": door = fn
    assert calls == {"contract.py:unpost": ["Take it down"], "manage.py:_kill_sent": ["KILL"], "factafter.py:_answer": ["Take it down, wrong fact"]} and kills == {"manage.py:kill_check", "manage.py:release"}, (calls, kills)
    src = ast.unparse(door); assert "'public'" not in src and "'unlisted'" not in src and [a.arg for a in door.args.args] == ["vid", "tap"]
    with pytest.raises(ValueError): PUB.take_down("vANY", "a judge")


def test_a_kill_first_met_by_the_release_step_is_told_too(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); vid = opened(setting); core.store().update(PUB.LEDGER, "yt_id", vid, {"opened": ""}); core.store().update("Episodes", "episode_id", "EP8", {"kill": "KILL"})
    MG.release("EP8"); MG.kill_check(); (alarm,) = told("uploads_private"); assert STUDIO.format(vid) in alarm["text"] and privacy(vid) == "public" and core.store().rows("Episodes")[-1]["status"] == "SCHEDULED"
