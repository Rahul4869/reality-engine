"""L4 (24 Dec 2026): fewer lost days, and he is told. The evening message counts the Shorts; three days without a new film are one plain line with the reason and the day of the next try. Offline."""
import datetime as dt
import pytest
from whatifs import core, manage as MG, notify as NT, silence as SIL, shorts2 as SH, storyshort as ST
from whatifs.org import memos as MEM, repairs as RP
from whatifs.storyshort import first_list      # the shipped one: tests/conftest.py puts an older list in its place
from tests.test_forever_silence import live, _at, _public, _rows      # noqa: F401 - fixture and helpers

def _mails(mp):
    from whatifs import publish as PUB
    box = []; mp.setattr(PUB, "email", lambda subj, html, kind="essential": box.append(str(html)) or True); return box
T0 = dt.datetime(2026, 12, 26, 6, 0, tzinfo=dt.timezone.utc); D, H = dt.timedelta(days=1), dt.timedelta(hours=1); z = core.iso
def short(sid, status, t, made=True, posted=None, title=None):
    core.store().append("Specials", [{"ts": z(t), "id": sid, "kind": "short", "title": title or f"Film {sid}", "format": "D", "slate": f"{ST.MARK}{sid}", "yt_id": f"y{sid}" if posted else "", "status": status, "made": z(t) if made else ""}])
    if posted: core.store().append("Ladder", [{"ts": z(posted), "id": sid, "yt_id": f"y{sid}", "posted": z(posted), "state": "POSTED"}])

# ------------------------------------------------------------------ (4) the evening message
def test_the_evening_message_counts_the_weeks_shorts_and_not_the_tries_that_made_no_film(monkeypatch):
    box = _mails(monkeypatch); now = core.now_utc()
    short("SHA", "POSTED", now - 9 * D, posted=now - 2 * D, title="What if socks <could> talk?"); short("SHB", "UPLOAD_WAITING (one film a day)", now - D); short("SHC", "FILE_HELD (film_verdict)", now - 3 * D)
    short("SHD", "FAILED (x)", now - D, made=False); short("SHE", "POSTED", now - 20 * D, posted=now - 19 * D)
    assert NT.digest(force=True); body = str(box[-1])
    assert "This week:</b> What if socks &lt;could> talk? (views not read yet)</p>" in body and all(f"Film {k}" not in body for k in ("SHB", "SHC", "SHD", "SHE")), body      # Job 64 part 1: the week's PUBLIC films alone (tests/test_job64_week.py)

def test_a_week_without_any_still_says_so(monkeypatch): box = _mails(monkeypatch); assert NT.digest(force=True) and "nothing went public this week: " in str(box[-1])      # Job 64 part 1: and why

# ------------------------------------------------------------------ (5) three days without a new film
@pytest.fixture
def stories(live, setting, monkeypatch):      # noqa: F811
    """His running pipeline while every Short is a story and the money pays one a day."""
    for k, v in (("STORY_ON", "TRUE"), ("SPLIT_ON", "FALSE"), ("RESUMED_AT", ""), ("SHORT_STOP_AFTER", "3"), ("SHORT_STOP_WAIT_H", "72"), ("REPAIR_LOOP_ON", "TRUE")): setting(k, v)
    import whatifs.governor as G, whatifs.makeup as MU
    mp = monkeypatch; mp.setattr(MU, "_paid_for", lambda now: 40); mp.setattr(SIL, "_doors", lambda now, start: iter(())); mp.setattr(MU, "month_count", lambda mk, now=None: 31)

def test_on_the_third_day_he_reads_the_reason_and_the_day_of_the_next_try_once(stories):
    short("SH0", "POSTED", T0 - H, posted=T0)
    for t in (T0, T0 + 3 * D - H):
        with _at(t): assert SIL.tick() == "in time"
    assert _rows() == []
    for k in range(3): short(f"SHX{k}", "FAILED (the Short failed (x))", T0 + (2 * D + 10 * H) + k * 2 * H, made=False)      # 26 Dec 06:00 + 2 days 14 hours: the last one ends on 28 Dec at 20:00
    with _at(T0 + 3 * D + H): assert SIL.tick() == "sent"; SIL.tick()
    r, = _rows(); assert "Nothing has gone public since Sat 26 Dec" in r["text"] and "3 Shorts were tried and none came out" in r["text"] or "broke off" in r["text"], r["text"]
    assert r["text"].replace("Fri 01 Jan", "Fri 1 Jan").startswith("Nothing has gone public since Sat 26 Dec (next try: Fri 1 Jan): 3 Shorts were tried"), r["text"]      # before the reason, which his phone cuts off; 72 hours after the last one: 31 Dec 20:00, which is 01:30 of the next day in India

def test_the_day_asked_ahead_is_the_cadences_own_and_leaves_no_memo(stories, monkeypatch):
    monkeypatch.setattr(RP, "on", lambda *a: True); wrote = []; monkeypatch.setattr(MEM, "write", lambda *a, **k: wrote.append(a)); now = T0 + 2 * D
    for k in range(3): short(f"SHX{k}", "FAILED (the Short failed (x))", now - (6 - 2 * k) * H, made=False)
    day = SH.next_day(now); assert day.astimezone(NT.IST).date() == (now - 2 * H + 72 * H).astimezone(NT.IST).date() and wrote == []; assert not SH.cadence(now)[0] and wrote      # the tick's own question writes its memo as ever

def test_a_shut_door_speaks_for_itself_and_a_day_that_cannot_be_read_is_left_out(stories, monkeypatch):
    now = T0 + 5 * D; monkeypatch.setattr(SIL, "_doors", lambda n, s: iter([("YouTube refuses our channel", "Do the step it names.")])); assert "next try" not in SIL.text(now, T0, False)
    monkeypatch.setattr(SIL, "_doors", lambda n, s: iter(())); monkeypatch.setattr(SH, "next_day", lambda now=None: 1 / 0); assert "next try" not in SIL.text(now, T0, False)
    monkeypatch.setattr(SH, "next_day", lambda now=None: None); assert f"(no try planned in the next {SH.NEXT_DAYS} days): " in SIL.text(now, T0, False)

# ------------------------------------------------------------------ the practice life's writer: one refused story stopped it for 13 days
def test_the_practice_writer_never_hands_in_a_refused_story_again():
    import json
    from tools import livesim_words as LW
    one = json.loads(LW._story())["title"]; short("SHQ", f"HELD (held: this is the story of '{one}' again)", T0, made=False); assert json.loads(LW._story())["title"] != one

def test_forty_stories_in_a_row_of_the_practice_writer_can_all_be_filmed(monkeypatch):
    """From 12 January every try of the practice life died: its writer retold five old stories with more pictures and clips than one film may cost."""
    import json
    from tools import livesim_words as LW
    monkeypatch.setattr(ST, "first_list", first_list); keep = lambda st: core.store().append(ST.TAB, [{"ts": z(T0), "kind": "story", "id": st["id"], "short_id": st["id"], "title": st["title"], "well": st["well"], "power": st["power"], "json": json.dumps(st)}])
    for st in first_list(): keep(st)
    size = max(len(ST.shots(st)) for st in first_list())
    for k in range(40):
        st = ST.read(json.loads(LW._story())) | {"id": f"SHP{k}"}; assert ST.broken(ST.faults(st, ST.past(True))) == [] and len(ST.shots(st)) <= size, (k, st["title"]); keep(st)

def test_the_practice_writer_leaves_a_story_on_the_shelf_alone():
    import json
    from tools import livesim_words as LW
    st = json.loads(LW._story()); core.store().append(ST.TAB, [{"ts": z(T0), "kind": "ahead", "id": "SHA1", "title": st["title"], "json": json.dumps(st)}]); assert json.loads(LW._story())["title"] != st["title"]

def test_the_lives_without_his_taps_walk_the_story_road_too():
    from tools import livesim as L
    assert all(L.LIVES[k]["story"] and L.LIVES[k]["short_min"] == L.LIVES["g"]["short_min"] for k in "ef")      # else their films carry a test tone, and the sound gate refuses each
