"""FELTK 6, THE JOIN (23 Dec 2026): his lock asks the form - his yes (SCENE_FELT_OK) pays for the kind of film he felt and never for an older one."""
import glob, json, os
import pytest
from whatifs import core, felt as FELT, formats as FMT, models as M, publicdoor as DOOR, shorts2 as SH, specials as SP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def _as_it_ships(monkeypatch, setting):
    from tests import test_s1d_look as LT
    monkeypatch.setattr(DOOR, "OLD_FORMS", False); setting("FELT_LONG_ON", "FALSE"); setting("SHORT_FACTS_ON", "TRUE"); setting("LADDER_ON", "FALSE"); LT.calibrated("D"); LT.calibrated("S1")
    for r in ("google_short", "youtube_refuses"): monkeypatch.setattr(DOOR, r, lambda *a, **k: "")


def _cells(setting, felt, form, long_="FALSE"): setting("SCENE_FELT_OK", felt); setting("FELT_FORM_ON", form); setting("FELT_LONG_ON", long_)


def test_the_form_he_felt_is_one_ordeal_and_no_other(setting):
    _cells(setting, "FALSE", "TRUE"); assert FELT.is_the_form("D") and not any(FELT.is_the_form(f) for f in ("S1", "S2", "S3", "A", "B", "C", "", None, "special"))
    _cells(setting, "FALSE", "TRUE", "TRUE"); assert not FELT.is_the_form("D")                                  # the film of 50 seconds: he only called it better
    _cells(setting, "FALSE", "FALSE"); assert not FELT.is_the_form("D")
    _cells(setting, "FALSE", "TRUE"); assert FELT.is_the_form("D", {"ordeal": {}}) and not FELT.is_the_form("D", {"beats": []})      # a script says itself what it is


@pytest.mark.parametrize("felt, form, long_, ask, open_", [("TRUE", "TRUE", "FALSE", "D", True), ("TRUE", "TRUE", "FALSE", None, True), ("TRUE", "FALSE", "FALSE", "D", False), ("TRUE", "FALSE", "FALSE", None, False), ("TRUE", "TRUE", "TRUE", "D", False),
                                                       ("TRUE", "TRUE", "FALSE", "S1", False), ("FALSE", "TRUE", "FALSE", "D", False), ("", "TRUE", "FALSE", None, False)])
def test_his_yes_and_the_form_open_it_together(setting, felt, form, long_, ask, open_):
    _cells(setting, felt, form, long_); why = DOOR.felt_lock(ask); assert (why == "") is open_ and DOOR.may_start("short", form=ask)[0] is open_, why
    if not open_: assert DOOR.skipped(why) == "scene_not_felt" and why.startswith("no Short is started until") and ("SCENE_FELT_OK" in why) == (felt != "TRUE") and (felt != "TRUE" or "FELT_FORM_ON" in why), why


def test_his_yes_with_an_older_form_pays_nothing_and_he_is_told_the_true_line_once(setting, monkeypatch):
    from whatifs import dash as DS
    for f in ("ask", "ask_many", "ask_vision"): monkeypatch.setattr(M, f, lambda *a, **k: pytest.fail("a paid call"))
    _cells(setting, "TRUE", "FALSE"); assert SH.run(force=True)["skipped"] == "scene_not_felt" and SH.run(force=True)["skipped"] == "scene_not_felt"
    told = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith(DOOR.FELT_KEY)]; assert len(told) == 1 and told[0]["text"] == DOOR.FORM_LINE and "SCENE_FELT_OK" not in DOOR.FORM_LINE and DS._felt_line() == DOOR.FORM_LINE
    _cells(setting, "FALSE", "TRUE"); assert DS._felt_line() == DOOR.FELT_LINE; _cells(setting, "TRUE", "TRUE"); assert DS._felt_line() == "" and DOOR.may_start("short")[0]
    assert not [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith(DOOR.FELT_KEY) and r.get("status") in ("OPEN", "QUEUED")]


def test_a_special_reel_is_an_older_film(setting):
    _cells(setting, "TRUE", "TRUE"); r = SP.run(force=True); assert r["ok"] is False and r["why"].startswith("no Short is started until"), r


def test_with_the_lock_open_every_short_is_of_that_form_whatever_the_shares_say(setting):
    _cells(setting, "TRUE", "TRUE"); assert SH._judged_form("S1") == "D" and SH._judged_form("D") == "D"
    DOOR.OLD_FORMS = True; assert SH._judged_form("S1") == "S1"


def test_an_old_draft_that_waits_for_its_voice_is_set_aside_and_blocks_nothing(setting, monkeypatch):
    _cells(setting, "TRUE", "TRUE"); st = core.store()
    for i, f, sc in (("SHOLD1", "S1", {"beats": []}), ("SHOLD2", "D", {"beats": []}), ("SHNEW", "D", {"ordeal": {"what": "x"}, "beats": []})): st.append("Specials", [{"ts": "2026-12-01T00:00:00Z", "id": i, "kind": "short", "format": f, "status": SH.VOICE_WAITING, "draft": json.dumps({"sc": sc, "topic": {"premise": "What if?"}})}])
    assert SH.voice_waiting()["id"] == "SHNEW"; rows = {r["id"]: r["status"] for r in st.rows("Specials")}; assert all(rows[i].startswith("FAILED (set aside: written in an older form") for i in ("SHOLD1", "SHOLD2")), rows


def test_nothing_in_the_pipeline_opens_it_for_the_old_forms():
    for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True):
        for l in open(f, encoding="utf-8"): assert "OLD_FORMS" not in l or os.path.basename(f) == "publicdoor.py", (f, l)
    assert DOOR.OLD_FORMS is False and [l for l in open(os.path.join(ROOT, "whatifs", "publicdoor.py"), encoding="utf-8") if l.startswith("OLD_FORMS")][0].startswith("OLD_FORMS = False")
