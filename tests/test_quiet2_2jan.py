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
