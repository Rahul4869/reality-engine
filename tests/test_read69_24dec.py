"""24 Dec 2026, the reading of pull request 69 (READ_69.md), points 1 and 6: the trial film is never posted by the pipeline and is told once; what was paid is kept in the middle of a film too. No key, no network, no money."""
import pytest
from whatifs import core, governor as G, ladder as LAD, manage as MG, notify as NT, publish as PUB, release as REL, shorts2 as SH, specials as SPC, storypics as SP, storyshort as ST
from whatifs.storyshort import first_list as shipped
from tests import test_story_run as TR
from tests.test_steady_24dec import shop      # noqa: F401 - fixture
from tests.test_story_pics import bad, eye, first, scene      # noqa: F401 - fixture
from tests.test_story_run import quick, road      # noqa: F401 - fixture

@pytest.fixture
def trial(quick, monkeypatch, setting):
    """The first story made as the trial film while he is paused; its record, and every message sent."""
    setting("STORY_ON", "TRUE"); sent = []; real = NT.send
    from whatifs import shown as SHOWN; monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"status": {"privacyStatus": "public"}} for v in ids})      # YouTube shows the film (row B2)
    monkeypatch.setattr(NT, "send", lambda kind, text, buttons=(), **k: sent.append((kind, text, buttons)) or 1); monkeypatch.setattr(SH, "_slate_topic", lambda *a, **k: {})
    old = ST.first_list; monkeypatch.setattr(ST, "first_list", lambda: [x for x in shipped() if x["id"] == "shoes"] + old())      # a film of the size rule: it fits the trial's money
    r = SH.run(force=True, rehearse=True, now=TR.NOW); assert r["ok"], r
    return r, sent

def row(r): return next(x for x in core.store().rows("Specials") if x["id"] == r["id"])

def test_the_trial_film_is_never_posted_by_the_pipeline_not_by_silence_nor_after_the_resume(trial, monkeypatch):
    r, sent = trial; assert row(r)["status"] == SH.TRIAL_KEPT and SH._kept(row(r)) and row(r)["made"]
    texts = [t for _k, t, _b in sent if "trial" in t.lower()]; assert len(texts) == 1 and "never posts it by itself" in texts[0] and not [b for _k, t, b in sent if "trial" in t.lower() and b] and "goes public" not in texts[0]
    went = []; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: went.append(a)); monkeypatch.setattr(MG, "paused", lambda: False)
    REL.approved(r["id"]); SPC.approve(r["id"]); assert went == [] and row(r)["status"] == SH.TRIAL_KEPT
    assert ST.first(TR.NOW)["id"] != ST.first_list()[0]["id"]                                       # it is told: nobody pays for it again
    again = SH.run(force=True, rehearse=True, now=TR.NOW + TR.H(1)); assert not again.get("ok") and again["skipped"] == "trial_made"      # his yes is for one

@pytest.mark.parametrize("cell", ["https://youtube.com/shorts/AbCdEfGh_-1?si=x", "https://youtu.be/AbCdEfGh_-1", "AbCdEfGh_-1"])
def test_when_the_desk_has_posted_it_by_hand_its_address_in_the_row_makes_it_a_posted_short(trial, cell):
    r, _s = trial; assert SH.posted_by_hand(TR.NOW) == 0; core.store().update("Specials", "id", r["id"], {"yt_id": cell})
    assert SH.posted_by_hand(TR.NOW) == 1 and row(r)["status"] == "POSTED" and row(r)["yt_id"] == "AbCdEfGh_-1"
    x = LAD.row(r["id"]); assert x["state"] == "POSTED" and x["yt_id"] == "AbCdEfGh_-1" and SH.posted_by_hand(TR.NOW) == 0      # its numbers are read from here

def test_an_address_nobody_can_read_changes_nothing_and_the_tick_asks_even_while_paused(trial, monkeypatch):
    r, _s = trial; core.store().update("Specials", "id", r["id"], {"yt_id": "it is up"}); assert SH.posted_by_hand(TR.NOW) == 0 and row(r)["status"] == SH.TRIAL_KEPT
    asked = []; monkeypatch.setattr(SH, "posted_by_hand", lambda now=None: asked.append(1) or 0); monkeypatch.setattr(MG, "paused", lambda: True); MG.tick(); assert asked

@pytest.mark.parametrize("says, told", [("pass", 0), ("fail", 1)])
def test_the_film_judge_looks_at_the_trial_film_too_and_whatever_it_says_the_film_stays_what_it_is(trial, monkeypatch, says, told):
    from whatifs import publicdoor as PD
    r, sent = trial; n = len(sent); monkeypatch.setattr(PD, "judge_ready", lambda *a, **k: (True, "")); monkeypatch.setattr(PD, "_judge", lambda: lambda fid, kind, path: (says, {"digest": "d", "version": "v"}))
    assert (r["id"], "short", None) in PD.waiting() and PD.sweep(TR.NOW, only=r["id"])["judged"] == [r["id"]] and PD.verdict(r["id"])[0] == says and row(r)["status"] == SH.TRIAL_KEPT
    new = [t for _k, t, _b in sent[n:]]; assert len(new) == told and all("trial film" in t and "in its place" not in t for t in new) and PD.waiting() == []

def test_a_trial_film_nobody_judges_is_never_lost(trial, monkeypatch, setting):
    from whatifs import publicdoor as PD
    r, sent = trial; n = len(sent); monkeypatch.setattr(PD, "judge_ready", lambda *a, **k: (True, "")); monkeypatch.setattr(PD, "_judge", lambda: lambda *a: ("void", {})); monkeypatch.setattr(PD, "_add_wait", lambda *a: 1e9)
    assert PD.sweep(TR.NOW)["lost"] == [] and row(r)["status"] == SH.TRIAL_KEPT and len(sent) == n

def test_what_was_paid_is_kept_after_the_pictures_and_after_the_clips_and_once_in_the_drive(shop, monkeypatch):
    st = first(); up, gone = [], []; real = SP.save; monkeypatch.setattr(PUB, "drive_delete", lambda f: gone.append(f) or True); clips = SP.StandIn.clips
    monkeypatch.setattr(SP, "save", lambda *a, **k: up.append(len(shop.clips)) or real(*a, **k)); shop(st)
    assert up == [0, len(ST.filmed(st))] and len(gone) == len(set(gone)) == 1 + len(ST.pictures(st)) + len(ST.filmed(st))      # each piece that lay alone (25 Dec 2026), and the older archive of the same film goes when the newer one is there
    x = next(r for r in ST.rows(SP.PAID)); assert x["short_id"] and x["short_id"] not in gone

def test_a_job_cut_off_in_its_clips_gives_its_pictures_to_the_next_try(shop, monkeypatch):
    st = first(); monkeypatch.setattr(SP.StandIn, "clips", lambda self, want, pics: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt): shop(st)
    assert shop.pics and next(r for r in ST.rows(SP.PAID))["short_id"]
