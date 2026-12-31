"""1 Jan 2027: small mends out of the readers' findings, one test each. Offline; every film, Short and Reel is invented."""
import datetime as dt, json
import pytest
from whatifs import breakout as BR, comicidea as CI, comicwrite as CW, core, daytwo as DT, ladder as LAD, lifetime as LIFE, longlearn as LL, notify as NT, papermend as PMD, publish as PUB, reachhelps as RH, release as REL, setplan as SPL
from whatifs.org import risk as RISK
from tests.test_daytwo_27dec import NOW as DAY, _fake_media, _plant_film

NOW = dt.datetime(2027, 1, 20, 12, 0, tzinfo=dt.timezone.utc)
D, H = dt.timedelta(days=1), dt.timedelta(hours=1)


@pytest.fixture
def sent(monkeypatch):
    out = []; monkeypatch.setattr(NT, "send", lambda *a, **k: out.append(a) or {}); monkeypatch.setattr(PUB, "email", lambda *a, **k: True); return out


# ------------------------------------------------------------------ posting-1, posting-3: a long film's scenes sent again
def scene_short(made=6 * D, meta=("OFF", "FAILED"), row_age=None):
    st = core.store(); t = core.iso(NOW - made)
    st.append("Specials", [{"ts": t, "id": "SH2", "kind": "short", "status": "POSTED", "made": t, "yt_id": "y2", "title": "a scene", "turns": "story_scene_of=LF;story_scene=1"}])
    for p, s, n in (("youtube", "DONE", "y2"), ("instagram", meta[0], ""), ("facebook", meta[1], "")):
        st.append("Release_Sheet", [{"ts": core.iso(NOW - (row_age or made)), "id": "SH2", "platform": p, "kind": "short", "native_id": n, "state": s, "checked": t}])
def recs(): return {r["platform"]: (r["state"], r["ts"], r["checked"]) for r in core.store().rows("Release_Sheet") if r["id"] == "SH2"}


def test_a_short_he_took_down_is_not_sent_to_instagram_and_facebook_again(setting):
    setting("META_ON", "TRUE"); scene_short(); was = recs(); RISK.his_own("y2", "his own delete", now=NOW - D)
    assert REL.scenes_again("LF", NOW) == [] and recs() == was


def test_a_reel_sent_again_counts_its_age_from_the_day_it_is_sent(setting):
    setting("META_ON", "TRUE"); scene_short(row_age=60 * H)
    assert REL.scenes_again("LF", NOW) == [("SH2", "instagram"), ("SH2", "facebook")]
    got = recs(); assert got["instagram"][:2] == ("RETRY", core.iso(NOW)) and got["facebook"][:2] == ("RETRY", core.iso(NOW)) and got["youtube"][1] == core.iso(NOW - 60 * H)


# ------------------------------------------------------------------ posting-2: a Reel a person posted
@pytest.fixture
def hand(setting, monkeypatch, sent):
    setting("META_ON", "TRUE"); setting("JUDGE_FROM", core.iso(NOW - 90 * D)); monkeypatch.setattr(PUB, "ig_signals", lambda mid: ({"views": 700, "reach": 600, "shares": 6}, ""), raising=False)
    def read(*reels):
        monkeypatch.setattr(PUB, "ig_newest", lambda n=10: [{"id": i, "ts": core.iso(NOW - age), "caption": c} for i, age, c in reels], raising=False)
        return BR.hand_reels(NOW)
    read.sent = sent; return read


@pytest.mark.parametrize("age,cards", [(50 * D, 0), (8 * D, 0), (7 * D, 1), (D, 1)])
def test_only_a_reel_of_the_last_week_is_told_as_taking_off_and_an_older_one_still_gives_its_wish(hand, age, cards):
    assert hand(("900", age, "To hold the tide back with one hand.")) == ["900"] and len(hand.sent) == cards
    assert [d["wish"] for _r, d in CI.newest(CI.WISH)] == ["To hold the tide back with one hand."]


def test_our_own_second_opening_is_no_reel_that_a_person_posted(hand):
    RH._put("SH1", "second|instagram", "out", NOW - D, id="IG_SECOND")
    assert hand(("IG_SECOND", D, "To hold the tide back with one hand.")) == [] and hand.sent == []


def test_a_second_opening_known_only_by_its_container_is_known_by_its_words(hand):
    words = "To hold the tide back with one hand.  #sea"
    core.store().append("Release_Sheet", [{"ts": core.iso(NOW - 3 * D), "id": "SH1", "platform": "instagram", "kind": "short", "native_id": "IG_FIRST", "state": "DONE", "sent": json.dumps({"caption": words})}])
    RH._put("SH1", "second|instagram", "sending", NOW - D, container="C1"); RH._put("SH1", "second|instagram", "out", NOW - D, id="C1")
    assert hand(("IG_SECOND", D, words), ("901", D, "To keep every night awake.")) == ["901"] and len(hand.sent) == 1


# ------------------------------------------------------------------ posting-4: the words of a Reel people send on
@pytest.mark.parametrize("said,has,has_not", [("512 people reached and 6 of them sent it on", "on Instagram: 512 people reached and 6 of them sent it on, in 40 hours. ", "it is at 512"), ("", "on Instagram: it is at 3.0 times the usual 300 after 40 hours. ", "in 40 hours")])
def test_the_card_of_a_reel_people_send_on_is_a_sentence(sent, said, has, has_not):
    LAD.order_followup("SHW", "yt_SHW", 900, 300, 40, NOW, where=" on Instagram", said=said)
    card, = [a[1] for a in sent if "taking off" in a[1]]; assert has in card and has_not not in card
