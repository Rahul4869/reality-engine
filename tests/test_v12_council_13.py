"""v12 B6b step 13 - open issue 24: a hand edit of tab Characters is checked in production. show.bible_issues (a protected name or a real person, an
audio chain off the allow-list, a child character) joins check canon_in_brief at the script gate - also when no D4 run is recorded - and his Rewrite
tap on a script hold drops nothing and buys nothing while a row is unsafe. The creative set-up is tests/test_v12_creative.py's own (fixture and
helpers copied). No clock: the episode ids are fixed (born after ORG_SINCE), nothing is timed."""
import pytest
from whatifs import core, contract as CON, models as M, show as SHOW, truth as T
from whatifs.org import canon as CANON, runner as RUN, wraps as WR

KID = "a kid detective"

@pytest.fixture(autouse=True)
def _org():
    core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")          # every episode id of these tests is born under the organisation
    yield

def room_fn(b):
    spine = M.ask("showrunner", "SHOWRUNNER RULES", "Choose the case.", fake_key="showrunner")
    bible = M.ask("bible", "BIBLE RULES", "Write the bible.", fake_key="bible")
    script = M.ask("writer", "WRITER RULES", "Write the narration.", fake_key="writer")
    return {"spine": spine, "bible": bible, "script": script}

def creative_episode(ep, d4=None, record=True):
    room = RUN.work("D4", "write", ep, d4 or room_fn, measure=WR.m_room)
    RUN.work("D5", "package", ep, lambda b: M.ask("packager", "PACKAGER RULES", "Package.", fake_key="packager"), measure=WR.m_pkg)
    RUN.work("D6", "plan", ep, lambda b: M.ask("director", "DIRECTOR RULES", "Shot list.", fake_key="director").get("shots", []), measure=WR.m_shots)
    if record: CANON.record(ep, room, RUN.last_session("D4", "write", ep))
    return room

def ctx(ep, room): return {"ep": ep, "room": room}
def bible_lines(res): return [x for x in res["problems"] if x.startswith("the character bible is unsafe: ")]
def first_character(st):
    SHOW.seed_characters(st); r = st.rows("Characters")[0]; return r["id"], r.get("philosophy", "")

def test_a_hand_edit_of_the_bible_holds_the_script():
    st = core.store(); ep = "EP202611200900"; room = creative_episode(ep); cid, _old = first_character(st)
    assert not SHOW.bible_issues(st.rows("Characters"))                                       # the seed bible passes (tests/test_v9_show.py 65)
    text = CON._script_text(ctx(ep, room))
    assert not bible_lines(CANON.episode_issues(ep, text, st=st)) and CON.p_canon_in_brief(ctx(ep, room))[0] == "PASS"
    st.update("Characters", "id", cid, {"philosophy": KID})                                   # a hand edit of tab Characters
    got = bible_lines(CANON.episode_issues(ep, text, st=st))
    assert got and any("child characters are not allowed" in x and cid in x for x in got), got
    assert CON.p_canon_in_brief(ctx(ep, room))[0] == "FAIL"
    ep2 = "EP202611200930"                                                                    # review change 13: NO recorded D4 run (canon.py's early return)
    RUN.work("D5", "package", ep2, lambda b: M.ask("packager", "PACKAGER RULES", "Package.", fake_key="packager"), measure=WR.m_pkg)
    RUN.work("D6", "plan", ep2, lambda b: M.ask("director", "DIRECTOR RULES", "Shot list.", fake_key="director").get("shots", []), measure=WR.m_shots)
    res2 = CANON.episode_issues(ep2, "", st=st)
    assert any("the D4 run that wrote the script is not recorded" in x for x in res2["problems"]) and any("child characters are not allowed" in x for x in bible_lines(res2)), res2

def test_the_bible_check_left_the_unwired_list():
    assert "whatifs/show.py:bible_issues" not in T.UNWIRED_FUNCTIONS and T.UNWIRED_FUNCTIONS_MAX == 7
    assert T.wiring_issues() == []

def test_his_rewrite_tap_buys_nothing_while_the_bible_is_unsafe(monkeypatch):
    st = core.store(); ep = "EP202611201000"; cid, old = first_character(st)
    st.append("Episodes", [{"episode_id": ep, "status": "HELD", "title": "The case of the held script"}])
    st.append("Owner_Actions", [{"id": "OA-B6B13", "kind": "contract_hold", "episode_id": ep, "text": "held at the script gate", "status": "ANSWERED",
                                 "answered_at": "2026-11-20T10:00:00Z", "answer": f"CONTRACT FIX {ep} script", "dedupe_key": f"contract|{ep}|script"}])
    def oa(): return next(r for r in core.store().rows("Owner_Actions") if r.get("id") == "OA-B6B13")
    def status(): return next(e for e in core.store().rows("Episodes") if e.get("episode_id") == ep)["status"]
    st.update("Characters", "id", cid, {"philosophy": KID})
    said = CON._answer(oa(), f"CONTRACT FIX {ep} script")
    assert "character bible is unsafe" in said and "tab Characters" in said, said
    assert status() != "DROPPED" and oa()["status"] == "OPEN", (status(), oa()["status"])
    st.update("Characters", "id", cid, {"philosophy": old})                                  # the seed text put back
    assert CON._answer(oa(), f"CONTRACT FIX {ep} script") == f"{ep} dropped: a fresh episode is written for its slot" and status() == "DROPPED"
    def ask(): raise AssertionError("the bible was read for a fix that buys no script")
    monkeypatch.setattr(CON, "_bible_bad", ask); monkeypatch.setattr(CON, "_ran", lambda row, e, words: words)
    assert CON._answer(oa(), f"CONTRACT FIX {ep} quality") == f"{ep}: the one-click fix is running"
