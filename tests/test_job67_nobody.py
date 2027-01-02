"""Job 67 part 6 (26 Dec 2026): A FILM NOBODY PUTS UP. While the cell POST_BY_HAND_ON is TRUE a person puts each finished film up; 24 hours (POST_BY_HAND_H) after its card the pipeline uploads it itself.
From the second film in a row that nobody put up, the next ones do not wait those 24 hours again: the pipeline puts each up at its own hour, its card says so in one line, a person may still be faster; as soon as a person
puts one up, the 24 hours hold again. Thirty days on the hourly clock in which nobody ever puts a file up: at least nine of ten finished films are public, no silence is longer than 48 hours, no film goes up twice
(shorts2.one_of_two and hand_late as they are). Offline."""
import pytest, time_machine
from whatifs import core, ladder as LAD, publicdoor as PD, publish as PUB, release as REL, shorts2 as SH
from tests import test_story_run as TR
from tests.test_ownhand_24dec import LONG, cards, film, judge, put_up, ready, row, title      # noqa: F401 - fixtures
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

DAYS = 30
START_H = 24      # the plan's one film a day: once a day, at the hour of the first film, a new film is started if the start door (publicdoor.may_start, with shorts2.hand_full) lets it

def public_at(x):
    v = str(row(x).get("yt_id") or "")
    return bool(v) and (PUB.yt_read(v) or {}).get("privacy") == "public"

def make(base, n, now):
    """The n-th film after the first, finished and passed by the film judge at `now`: its own title, length and words (the making itself is the story run's, tests/test_story_run.py)."""
    t = core.iso(now); x = dict(row(base), id=f"SHN{n:03d}", ts=t, made=t, status=SH.HAND_WAITS, yt_id="", ig="", fb="", title=f"What if door number {n} opened by itself", sec=20.0 + n, script=f"The words of film {n}, never heard before.")
    core.store().append("Specials", [x]); core.store().append("Ladder", [dict(LAD.row(base), id=x["id"], state="MADE", yt_id="", posted="", title=x["title"])]); PD.record(x["id"], "pass", {}, x["sha"], "v"); return x["id"]

def life(ids, hours, channel, person=(), every=1):
    """The clock through `hours`: once a day, at the hour of the first film, special.yml starts a new film if the start door (publicdoor.may_start, with shorts2.hand_full) lets it, and it is judged; every `every`
    hours pipeline.yml ticks, on the clock of that hour: what was put up, the cards, the release queue. `person` = the films a person puts up, at the first tick after their card.
    {film: the hour at which it was public first}."""
    seen = {}; base = ids[0]
    for h in hours:
        now = TR.NOW + TR.H(h)
        with time_machine.travel(now, tick=False):
            if h % START_H == 0 and PD.may_start("short", now, form="D")[0]: ids.append(make(base, len(ids), now))
            if h % every: continue
            for x in person:
                if x in ids and cards(x) and row(x)["status"] == SH.HAND_WAITS and not PD.hand_vid(x) and not row(x)["yt_id"]: v = f"Hand{len(channel):07d}"; put_up(channel, SH.file_name(title(x))[:-4], vid=v, at=now); LONG[v] = float(row(x)["sec"])
            SH.hand_cards(now); SH.posted_by_hand(now); REL.settle(now)
            for x in ids:
                if x not in seen and public_at(x): seen[x] = h
    return seen

def figures(ids, seen, end):
    """(films made, films public, the longest silence in hours: between two public films, and from the last one to the end)."""
    at = sorted(seen.values()); gaps = [b - a for a, b in zip(at, at[1:])] + ([end - at[-1]] if at else [end])
    return len(ids), len(seen), max(gaps)

@pytest.mark.parametrize("every", [1, 5, 7], ids=["the hourly clock", "a tick every five hours", "a tick every seven hours"])      # GitHub's cron is often hours late (the practice lives: five to nine hours between two ticks)
def test_thirty_days_nobody_ever_puts_a_file_up(ready, setting, every):
    setting("SHORTS_BESIDE_LONG", "40")      # one film a day is more than the ten Shorts January has: this test is about the upload, not about the count
    sid, channel, sent = ready; ids = [sid]; end = DAYS * 24; seen = life(ids, range(1, end + 1), channel, every=every)
    made, out, longest = figures(ids, seen, end)
    print(f"\n30 days, nobody puts a file up, a tick every {every} h: {made} films made, {out} public, longest silence {longest} h")
    assert out * 10 >= 9 * made, (made, out, longest)
    assert longest <= 48, (made, out, longest)
    assert sent.count("yt_upload") == out and len({row(x)["yt_id"] for x in seen}) == out      # no film twice

def test_from_the_second_film_in_a_row_its_card_says_the_pipeline_puts_it_up_at_its_hour(ready):
    sid, channel, _s = ready; ids = [sid]; life(ids, range(1, 24 * 8 + 1), channel); late = [x for x in ids if PD.hand_vid(x) and not PD.hand_in(x)]
    assert len(late) >= 3, ids
    first, second = (cards(x)[0]["default_action"] for x in ids[:2]); assert first == second == "24 hours after this card the pipeline puts it up itself"
    later = [cards(x)[0]["default_action"] for x in ids[3:] if cards(x)]; assert later and all(w == later[0] for w in later) and "24 hours" not in later[0] and "its hour" in later[0] and "\n" not in later[0], later

def test_as_soon_as_a_person_puts_one_up_the_24_hours_hold_again(ready):
    sid, channel, sent = ready; ids = [sid]; life(ids, range(1, 24 * 6 + 1), channel); its = ids[-1]; assert cards(its)[0]["status"] == "OPEN" and "its hour" in cards(its)[0]["default_action"], ids      # the film of day 6: nobody put the five before it up
    life(ids, range(24 * 6 + 1, 24 * 6 + 3), channel, person=[its]); assert row(its)["status"] == "POSTED" and not PD.hand_vid(its) and sent.count("yt_upload") == 6, ids      # a person is faster: that one is the film, nothing of ours goes up for it
    life(ids, range(24 * 6 + 3, 24 * 7 + 1), channel); nxt = ids[-1]; c, = cards(nxt); assert c["default_action"] == "24 hours after this card the pipeline puts it up itself", ids
    life(ids, range(24 * 7 + 1, 24 * 8), channel); assert row(nxt)["status"] == SH.HAND_WAITS and c["status"] == "OPEN" and not PD.hand_vid(nxt)      # it waits its 24 hours again
    seen = life(ids, range(24 * 8, 24 * 9), channel); assert PD.hand_vid(nxt) and not PD.hand_in(nxt) and seen.get(nxt), seen
