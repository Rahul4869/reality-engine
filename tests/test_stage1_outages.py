"""STAGE 1 (24 Dec 2026), two faults the simulated life found: when the one bought maker of clips is gone, a story's pictures are not paid for nothing; and an empty balance is told once, however many voices ask at the same moment."""
import threading, time
import pytest
from whatifs import core, notify as NT, sellers as SL, steward as STW, storypics as SP

FIRST, SECOND = "clip_heygen_768_5s", "clip_h3turbo_768_3s"

@pytest.fixture
def shop(monkeypatch, tmp_path):
    """The sellers' door with makers that can be gone: (the film's bought makers, [(kind, shot)] asked, the kinds or shots that bring nothing)."""
    asked, gone = [], set()
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        asked.append((kind, text))
        if kind in gone or (kind, text) in gone: raise RuntimeError(f"{kind}: HTTP 404 application not found - nothing billed")
        open(path, "wb").close(); return path
    monkeypatch.setattr(SL, "buy", buy); m = SP.StandIn("SHOUT", str(tmp_path)); return m, asked, gone

def clips(m, *shots): return m.clips([(k, f"shot {k}", 3.0) for k in shots], {k: "p.png" for k in shots})


def test_a_maker_of_clips_that_is_gone_is_followed_by_the_other_for_the_same_shots_and_is_not_asked_again(shop):
    m, asked, gone = shop; gone.add(FIRST); got = clips(m, 1, 2, 3); assert set(got) == {1, 2, 3}
    assert sorted(asked) == sorted([(k, f"shot {n}") for k in (FIRST, SECOND) for n in (1, 2, 3)]); asked.clear()
    assert set(clips(m, 2)) == {2} and asked == [(SECOND, "shot 2")]      # the second try of a shot: the gone one is not asked again in this film

def test_while_the_first_works_the_other_is_never_bought(shop):
    m, asked, gone = shop; assert set(clips(m, 1, 2)) == {1, 2} and {k for k, _s in asked} == {FIRST}
    gone.add((FIRST, "shot 2")); asked.clear(); assert set(clips(m, 1, 2)) == {1} and {k for k, _s in asked} == {FIRST}      # one shot alone was refused: its second try comes

def test_a_shot_the_first_refuses_twice_goes_to_the_other(shop):
    m, asked, gone = shop; gone.add((FIRST, "shot 2")); assert set(clips(m, 2)) == {2} and asked == [(FIRST, "shot 2"), (SECOND, "shot 2")]; asked.clear()
    assert set(clips(m, 1)) == {1} and asked == [(SECOND, "shot 1")]      # ONE CLIP MAKER A FILM (24 Dec 2026): who brought its first clip makes the others too

def test_with_both_gone_the_second_round_asks_the_first_alone(shop):
    """A line that was down for a minute is given its second try, as before; the other maker is not paid twice."""
    m, asked, gone = shop; gone |= {FIRST, SECOND}; assert clips(m, 1, 2) == {} and len(asked) == 4; asked.clear(); gone.clear(); assert set(clips(m, 1, 2)) == {1, 2} and {k for k, _s in asked} == {FIRST}

def test_the_other_is_never_dearer_than_the_plan_of_the_film():
    from whatifs import samplekinds as SK
    assert SK.KINDS[SECOND]["bound"] <= SK.KINDS[FIRST]["bound"] and SK.KINDS[SECOND]["start"]


def test_an_empty_balance_is_one_card_and_one_mail_when_three_lines_are_spoken_at_once(monkeypatch):
    real, sent = NT.open_rows, []; monkeypatch.setattr(NT, "open_rows", lambda *a, **k: (real(*a, **k), time.sleep(0.15))[0]); monkeypatch.setattr(NT, "_deliver_now", lambda row: sent.append(row["dedupe_key"]))
    ts = [threading.Thread(target=STW.tell_account, args=("fal", "HTTP 403 exhausted balance")) for _ in range(3)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert sent == ["recharge|fal"] and len([r for r in core.store().rows("Owner_Actions") if r["dedupe_key"] == "recharge|fal"]) == 1

def test_the_founding_knowledge_is_read_again_on_another_day(monkeypatch):
    """Its dates are held against today: a reading of an earlier day (a test that stops the clock) is not kept for the days after it."""
    import datetime as dt
    from whatifs.org import palace as PAL
    monkeypatch.setattr(PAL, "_SEED", {}); monkeypatch.setattr(PAL, "now_utc", lambda: dt.datetime(2026, 12, 10, tzinfo=dt.timezone.utc)); assert any("not in the future" in b for b in PAL.seed_items()[1])
    monkeypatch.setattr(PAL, "now_utc", lambda: dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc)); assert PAL.seed_items()[1] == []      # the newest founding entry is of 26 Dec 2026
