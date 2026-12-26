"""Job 67 part 3 (25 Dec 2026): A STOPPED STORY TRIES AGAIN WITH TOO LITTLE LEFT. A try that was stopped before its film was there counts into the next try's ceiling only as far as its pictures and clips are really taken over;
what it paid and is of no use any more (its words, its voice, its looks, pictures that were lost) counts in the month alone. No story costs more than two ceilings in all its tries. Stand-ins only: no key, no network, no money."""
import copy
import pytest
from whatifs import core, costguard as CG, governor as G, storypics as SP, storyshort as ST
from tests import test_story_run as TR
from tests.test_story_run import quick, road, spoken      # noqa: F401 - fixture

MOST = 900.0      # the first story of the list has 27 pictures and 19 clips: a ceiling its whole film fits under, as the shipped Rs 450 does for a story of the size rule (storyshort.PICTURES, CLIPS)
PIC, CLIP = 5.89, 20.47      # about what one picture and one clip cost at the stand-ins' prices (looks.plan_usd, sellers clip_heygen_768_5s)

def _stopped(sid, rows):
    """A try of the first story that was stopped before its film was there, with what it paid: [(item, provider, inr)]."""
    name = TR.first()["id"]; core.store().append("Specials", [dict(ts=core.iso(TR.NOW - TR.H(30)), id=sid, kind="short", status="FAILED (the job's time ran out)", slate=ST.MARK + name)])
    core.store().append(ST.TAB, [{"ts": core.iso(TR.NOW - TR.H(30)), "kind": "story", "id": name, "short_id": sid, "json": "{}"}])
    core.store().append("Cost_Log", [{"ts": core.iso(TR.NOW - TR.H(30)), "episode_id": sid, "item": i, "provider": p, "units": 1, "inr": inr} for i, p, inr in rows])

WASTED = [("claude_opus", "anthropic", 70.0), ("eleven_tts", "fal", 45.0), ("gemini_flash", "google", 25.0)]      # its words, its voice, its looks: spoken and looked at anew by the next try

@pytest.fixture
def check(quick, setting, monkeypatch):
    """What the ceiling's own check before the pictures saw: [(the shots it priced, what they cost, what the ceiling left, what the earlier tries counted)]."""
    setting("STORY_FILM_MAX_INR", str(MOST)); seen = []; real = CG.lines
    def lines(*a, **k):
        out = real(*a, **k)
        if k.get("shots") is not None and "film" in G._TRIAL: seen.append((k["shots"], sum(x["inr"] for x in out if x["stage"] == "visuals"), G.trial_left_inr(making=True), G._TRIAL["past"]))
        return out
    monkeypatch.setattr(CG, "lines", lines); return seen

def test_a_try_stopped_after_eight_pictures_and_two_clips_all_kept_is_followed_by_one_that_buys_only_what_is_missing_and_is_made(check, monkeypatch):
    st = TR.first(); eight = ST.pictures(st)[:8]; two = [k for k in ST.filmed(st) if ST.base(st, k) in eight][:2]; assert len(two) == 2
    monkeypatch.setattr(SP, "paid", lambda st_, secs, wd, whole=None: ({k: (f"p{k}.png", "") for k in eight}, {k: (f"c{k}.mp4", "") for k in two}))      # what back() brought, and all of it still fits
    _stopped("SHSTOP", [("image", "fal", 10 * PIC), ("hero_clip", "fal", 2 * CLIP), *WASTED]); core.flush_costs()      # eight pictures and two second tries of them, two clips
    r = TR.go(); assert r["ok"], r
    shots, need, have, past = check[-1]
    assert sum("picture" in s.get("had", ()) for s in shots) == 8 and sum("clip" in s.get("had", ()) for s in shots) == 2      # only what is missing is still to buy
    assert past == pytest.approx(8 * PIC + 2 * CLIP, abs=1.0) and need <= have      # the ceiling counts what is taken over, once, at its price; the words, voice and looks of the stopped try are the month's

def test_a_try_whose_pictures_were_all_lost_leaves_the_next_one_a_whole_ceiling(check):
    _stopped("SHSTOP", [("image", "fal", 10 * PIC), ("hero_clip", "fal", 2 * CLIP), *WASTED]); core.flush_costs()      # its archive is gone: nothing of it is taken over
    r = TR.go(); assert r["ok"], r
    _shots, need, have, past = check[-1]; assert past == 0 and need <= have

def test_a_whole_ceiling_again_once_no_story_costs_more_than_two_ceilings(check, monkeypatch):
    one = TR.first(); monkeypatch.setattr(ST, "first_list", lambda: [copy.deepcopy(one)])      # a story stopped twice lets the others go first: here there is no other
    _stopped("SHSTOP", [("image", "fal", 10 * PIC), *WASTED]); _stopped("SHSTOP2", [("image", "fal", 1000.0), *WASTED]); core.flush_costs(); spent = 10 * PIC + 1000 + 2 * sum(x for *_r, x in WASTED)
    r = TR.go(); assert not r["ok"] and r["skipped"] == "film_money", r
    _shots, need, have, past = check[-1]; assert past == pytest.approx(spent - MOST, abs=0.05) and spent + MOST - past == pytest.approx(2 * MOST, abs=0.05) and need > have
