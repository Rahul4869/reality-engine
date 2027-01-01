"""27 Dec 2026: THE MARKET'S NEW LOOK IS SEEN WITHIN A WEEK. Once a week at most five rising long films of the small channels (each far above the
other films of its OWN channel - an order inside one channel, never a figure over several owners) and our own newest long film are looked at:
length, pictures a second, the storyboard sheet YouTube serves (no film is downloaded), the title and the thumbnail address. ONE cheap look asks
ONE question and gives at most three short lines, each something our writer, stage or thumbnail maker can do; techniques only, never a picture, a
word or a figure of theirs. The lines go to the lesson book's trial: one at a time, for two films, kept or thrown out by our own numbers, and the
weekly mail says one plain line. Every film and answer here is invented; a fake seller hands the sheets, a fake eye answers; no net."""
import base64
import datetime as dt
import hashlib
import json
import re

import pytest

from whatifs import comicwrite as CW, core, digests as DG, governor as GOV, marketeye as ME, smallwatch as SW

NOW = dt.datetime(2026, 12, 27, 6, 0, tzinfo=dt.timezone.utc)
WEEK2 = NOW + dt.timedelta(days=8)


def cid(n):
    return "UC" + "madeupchannel" + "abcdefghij"[n // 10] + "abcdefghij"[n % 10] + "zzzzzzz"


def film(title, views, age_d=3, length=600, fps=24, vid=None, now=NOW):
    vid = vid or "v" + hashlib.sha1(title.encode()).hexdigest()[:9]
    return {"video_id": vid, "title": title, "length_s": length, "views": views,
            "published": core.iso(now - dt.timedelta(days=age_d)),
            "thumbnail": f"https://img.invalid/thumb/{vid}.jpg"}


def channel(name, hit_views=900000, ordinary=10000, hit_age=3, now=NOW, hit_title=None):
    """Six fresh long films of one channel: one far above the rest (the median is `ordinary`)."""
    out = [film(f"Ordinary {name} tale {k}", ordinary + 17 * k, now=now) for k in range(5)]
    out.append(film(hit_title or f"Rising {name} tower tale", hit_views, age_d=hit_age, now=now))
    return out


def world(n=6, now=NOW):
    return [(cid(k), channel(f"chan{k}", now=now)) for k in range(n)]


def own_film(now=NOW):
    return {"video_id": "ownfilm1", "title": "Our newest made up film", "length_s": 660, 
            "published": core.iso(now - dt.timedelta(days=2)),
            "thumbnail": "https://img.invalid/thumb/ownfilm1.jpg"}


def fake_fetch(fetched=None, missing=()):
    def fetch(url):
        if fetched is not None:
            fetched.append(url)
        if url in missing:
            return None
        return ("image/jpeg", base64.b64encode(f"picture bytes for {url}".encode()).decode())
    return fetch


def fake_vision(reply, calls=None):
    def look(system, prompt, images, episode=None, roles=()):
        if calls is not None:
            calls.append({"system": system, "prompt": prompt, "images": list(images), "episode": episode, "roles": tuple(roles)})
        return reply
    return look


GOOD = {"lines": [
    "Open on the trouble already showing in the first picture, before any welcome words.",
    "Cut to a fresh picture every few seconds so the eye never rests on one still.",
    "Put one big face and one bold object on the cover, with room round both.",
    "A fourth line that must never be kept because only three are asked for.",
]}


@pytest.fixture(autouse=True)
def room(monkeypatch):
    monkeypatch.setattr(GOV, "extras_allowed", lambda inr, kind="extra", ref=None, owed=True: (True, "room"))
    got = []
    monkeypatch.setattr(ME, "log", lambda msg, *a, **k: got.append(str(msg)))
    ME._logs = got
    return got


def stored_text():
    return "\n".join(repr(r) for tab in core.TABS for r in core.safe_rows(tab))


def life(fid, views, days_ago, now=NOW):
    core.store().append("Lifetime", [{"yt_id": f"yt{fid}", "video_key": fid, "kind": "long",
                                      "published": core.iso(now - dt.timedelta(days=days_ago)), "covered": 28,
                                      "days": json.dumps([[0, views, 0, 0, 0, 0]])}])


# ------------------------------------------------------------------ counting, inside one channel
def test_pick_takes_each_channels_rising_long_film_and_at_most_five():
    got = ME.pick(world(7), NOW)
    assert len(got) == 5
    titles = {f["title"] for f in got}
    assert titles <= {f"Rising chan{k} tower tale" for k in range(7)}


def test_pick_needs_far_above_its_own_channels_others_and_fresh_long_films_only():
    weak = (cid(50), channel("weak", hit_views=25000))                       # top only 2.5x its channel's middle: not far above
    old = (cid(51), channel("old", hit_age=90))                              # rose long ago: not this week's look
    shorts = (cid(52), [film(f"Short burst {k}", 900000 if k == 0 else 9000, length=40) for k in range(6)])
    assert ME.pick([weak, old, shorts], NOW) == []
    strong = (cid(53), channel("strong", hit_views=900000))
    got = ME.pick([weak, strong], NOW)
    assert [f["title"] for f in got] == ["Rising strong tower tale"]


def test_pick_gathers_length_title_and_thumbnail():
    f = ME.pick(world(1), NOW)[0]
    assert f["length_s"] == 600 and f["title"].startswith("Rising") and "fps" not in f and "storyboard" not in f
    assert f["thumbnail"].endswith(".jpg") and f["video_id"]


# ------------------------------------------------------------------ the one look
def test_one_look_one_question_three_lines_and_nothing_of_theirs_kept():
    calls, fetched = [], []
    out = ME.weekly(world(6), NOW, ask_vision_fn=fake_vision(GOOD, calls), fetch_fn=fake_fetch(fetched),
                    own=own_film(), spent=lambda: 0.0)
    assert out and len(calls) == 1                                     # ONE cheap look for the week's five
    assert calls[0]["roles"] == ("gem_flash",)
    prompt = calls[0]["prompt"]
    assert "what do these films do in the drawing, the framing, how full and lively a picture is, the faces, the colour and the thumbnail that ours does not" in prompt.lower()
    assert "at most three short lines" in prompt.lower() and "techniques only" in prompt.lower()
    assert "never copy a picture, a word or a figure of theirs" in prompt.lower()
    assert len(calls[0]["images"]) == 24                               # three stills + thumbnail of each of five, then ours
    assert all("watch?v=" not in u and not u.endswith(".mp4") for u in fetched)   # no film is downloaded
    lines = ME.lines()
    assert len(lines) == 3 and lines[0]["say"] == GOOD["lines"][0] and all(l["state"] == "waiting" for l in lines)
    text = stored_text()
    for k in range(6):
        assert f"Rising chan{k} tower tale" not in text and cid(k) not in text     # no title or channel of theirs is kept
    assert "900000" not in text and "900,000" not in text                           # and no figure of theirs


def test_lines_that_copy_a_title_a_figure_or_an_address_are_thrown_out():
    titles = [f["title"] for f in ME.pick(world(2), NOW)]
    reply = {"lines": [
        GOOD["lines"][0],
        f"Copy this exactly: {titles[0]}",
        "Show a tower with 900000 views behind it.",
        "Use this one: https://img.invalid/thumb/x.jpg as your cover.",
        "Pretty colours everywhere in these films.",
        GOOD["lines"][1],
    ]}
    ME.weekly(world(2), NOW, ask_vision_fn=fake_vision(reply), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    assert [l["say"] for l in ME.lines()] == [GOOD["lines"][0], GOOD["lines"][1]]


def test_the_look_is_once_a_week_and_asks_the_money_door(monkeypatch):
    calls = []
    ME.weekly(world(2), NOW, ask_vision_fn=fake_vision(GOOD, calls), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    ME.weekly(world(2), NOW + dt.timedelta(days=2), ask_vision_fn=fake_vision(GOOD, calls), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    assert len(calls) == 1                                             # the same week is not looked at twice
    ME.weekly(world(2), WEEK2, ask_vision_fn=fake_vision(GOOD, calls), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    assert len(calls) == 2                                             # a week later it may look again
    monkeypatch.setattr(GOV, "extras_allowed", lambda inr, kind="extra", ref=None, owed=True: False and (False, "shut") or (False, "the door says no"))
    before = len(ME._logs)
    assert ME.weekly(world(2), WEEK2 + dt.timedelta(days=8), ask_vision_fn=fake_vision(GOOD, calls), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0) is None
    assert len(calls) == 2 and len(ME._logs) == before + 1             # refused at the door: no call, one line in the log
    monkeypatch.setattr(GOV, "extras_allowed", lambda inr, kind="extra", ref=None, owed=True: (True, "room"))
    before = len(ME._logs)
    assert ME.weekly(world(2), WEEK2 + dt.timedelta(days=9), ask_vision_fn=fake_vision(GOOD, calls), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 6.0) is None
    assert len(calls) == 2 and len(ME._logs) == before + 1             # the week's Rs 6 look budget is spent: no call


def test_no_answer_is_one_log_line_and_no_line_kept():
    out = ME.weekly(world(2), NOW, ask_vision_fn=fake_vision(None), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    assert out is None and ME.lines() == [] and len(ME._logs) == 1


def test_a_film_with_fewer_than_two_stills_is_left_out_with_one_log_line():
    read = world(2)
    vid = ME.pick(read, NOW)[0]["video_id"]
    missing = {f"https://i.ytimg.com/vi/{vid}/hq{k}.jpg" for k in (1, 2)}
    calls = []
    out = ME.weekly(read, NOW, ask_vision_fn=fake_vision(GOOD, calls), fetch_fn=fake_fetch(missing=missing),
                    own=own_film(), spent=lambda: 0.0)
    assert out and len(calls) == 1 and len(calls[0]["images"]) == 8    # one film of two left out, ours still seen
    assert len([m for m in ME._logs if "stills" in m.lower()]) == 1


def test_off_by_its_cell_nothing_is_looked_at_or_tried(setting):
    assert core.DEFAULTS["MARKET_EYE_ON"][0] == "TRUE"
    setting("MARKET_EYE_ON", "FALSE")
    calls = []
    assert ME.weekly(world(2), NOW, ask_vision_fn=fake_vision(GOOD, calls), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0) is None
    assert calls == [] and ME.assign_trial("FILM1", now=NOW) == [] and ME.week_line(NOW) == []


# ------------------------------------------------------------------ the trial and our own numbers
def test_one_line_tried_at_a_time_for_two_films_and_it_changes_the_next_writer_order():
    ME.weekly(world(2), NOW, ask_vision_fn=fake_vision(GOOD), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    first = ME.assign_trial("FILM1", now=NOW)
    assert len(first) == 1 and ME.assign_trial("FILM2", now=NOW) == first and ME.assign_trial("FILM3", now=NOW) == first      # K26 item 5: three films, not two
    assert ME.assign_trial("FILM4", now=NOW) == []                     # one at a time: a fourth film waits for the numbers
    order = CW.learned(first)
    assert GOOD["lines"][0] in order and GOOD["lines"][1] not in order and GOOD["lines"][2] not in order
    assert all(x not in CW.learned([]) for x in GOOD["lines"][:3])     # an untrialled film's order is unchanged


@pytest.mark.parametrize("trial_views,baseline,state", [(5000, 4000, "holds"), (1000, 9000, "dropped"), (100, 4000, "trying")])
def test_kept_or_thrown_out_by_our_own_numbers(trial_views, baseline, state):
    ME.weekly(world(2), NOW, ask_vision_fn=fake_vision(GOOD), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    (lid,) = ME.assign_trial("TRIALA", now=NOW)
    ME.assign_trial("TRIALB", now=NOW); ME.assign_trial("TRIALC", now=NOW)
    life("BASEA", baseline, 40); life("BASEB", baseline, 35); life("BASEC", baseline, 30)
    life("TRIALA", trial_views, 20); life("TRIALB", trial_views, 10); life("TRIALC", trial_views, 5)
    ME.review_trials(now=NOW)
    got = {l["id"]: l["state"] for l in ME.lines()}
    assert got[lid] == state
    if state == "holds":
        assert GOOD["lines"][0] in CW.learned([])                      # a held line stands in every later order


def test_the_weekly_mail_has_one_plain_line():
    ME.weekly(world(2), NOW, ask_vision_fn=fake_vision(GOOD), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    got = ME.week_line(NOW)
    assert len(got) == 1 and "\n" not in got[0] and "market" in got[0].lower() and GOOD["lines"][0][:40] in got[0]
    assert got[0] in DG.own_lines(NOW)


# ------------------------------------------------------------------ wired in
def test_the_daily_small_channel_read_hands_the_week_over(monkeypatch, setting):
    from whatifs import drift as DR
    read = world(2)
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", ",".join(c for c, _v in read)); setting("COMIC_IDEAS_ON", "FALSE")
    seen = []
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda b, u, w: None)
    monkeypatch.setattr(SW, "_read", lambda c, now: dict(read)[c])
    monkeypatch.setattr(ME, "weekly", lambda uploads, now=None, **k: seen.append((uploads, now)))
    SW.run(NOW)
    assert seen and seen[0][1] == NOW and {c for c, _v in seen[0][0]} == {c for c, _v in read}


def test_a_line_whose_films_were_not_shown_in_thirty_days_is_dropped_and_the_next_gets_its_turn():
    ME.weekly(world(2), NOW, ask_vision_fn=fake_vision(GOOD), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0)
    (lid,) = ME.assign_trial("TRIALA", now=NOW)
    ME.assign_trial("TRIALB", now=NOW); ME.assign_trial("TRIALC", now=NOW)
    life("TRIALA", 20, 40); life("TRIALB", 30, 33); life("TRIALC", 25, 32)
    assert ME.review_trials(now=NOW)["dropped"] == [lid]
    assert any("not shown enough to judge" in m for m in ME._logs)
    assert ME.assign_trial("NEXT", now=NOW) not in ([], [lid])


def test_a_week_in_which_nothing_rises_is_written_down_once_and_is_not_in_name_only():
    from whatifs import decided as DEC
    e = next(x for x in DEC.load() if x["id"] == "MARKET_EYE_ON"); flat = [(cid(0), channel("flat", hit_views=10000))]
    assert DEC._answer_switch(e, DEC._snapshot())[0] == DEC.IN_NAME_ONLY
    for d in range(3): assert ME.weekly(flat, NOW + dt.timedelta(days=d), ask_vision_fn=fake_vision(GOOD), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0) is None
    assert DEC._answer_switch(e, DEC._snapshot())[0] == DEC.THERE and len(core.safe_rows(DEC.TRACE_TAB)) == 1
    ME.weekly(flat, WEEK2, ask_vision_fn=fake_vision(GOOD), fetch_fn=fake_fetch(), own=own_film(), spent=lambda: 0.0); assert len(core.safe_rows(DEC.TRACE_TAB)) == 2
