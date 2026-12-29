"""Seven open questions, 27 Dec 2026 (g-m): one test each, red if the fault is there. Offline."""
import datetime as dt
import hashlib
import json
import os
import sys

import pytest

from whatifs import core


def _clock(monkeypatch, when):
    box = [when]
    for m in [m for k, m in sys.modules.items() if k.startswith("whatifs") and hasattr(m, "now_utc")]:
        monkeypatch.setattr(m, "now_utc", lambda: box[0])
    return box


# ------------------------------------------------------------------ g
def test_g_a_repair_waits_for_money_without_using_one_of_the_faults_tries(monkeypatch, tmp_path, setting):
    """Claude's credit used up, or the week's repairs used up: builds.repair_shut waits (badrule files the case
    as waiting and asks again at the next stop), the Repair Bot buys nothing and writes no ATTEMPT row, and
    when money is there again the same fault is repaired as its first try."""
    import tools.repair as RP
    from whatifs import builds as BLD, governor as G, machine_time as MT, manage, storyrun as RUN, unwatched as UNW
    from tests.test_repair_hears_shorts import _attempts, _bench, _fail

    monkeypatch.setattr(manage, "paused", lambda *a: False)
    monkeypatch.setattr(MT, "room", lambda *a, **k: (True, ""))
    monkeypatch.setattr(BLD, "est_inr", lambda: 100.0)
    monkeypatch.setattr(G, "build_room_inr", lambda **k: 500.0)
    empty = {"on": True}
    monkeypatch.setattr(UNW, "claude_empty", lambda *a, **k: empty["on"])
    why, _do, waits = BLD.repair_shut(True)
    assert "Claude" in why and waits, (why, waits)          # credit used up: it waits, it is not shut for good
    setting("MAX_REPAIRS_PER_WEEK", "1")
    empty["on"] = False
    core.store().append("Run_Log", [{"ts": core.iso(), "message": "repair attempt sigother whatifs/a.py"}])
    why, _do, waits = BLD.repair_shut(True)
    assert "are used" in why and waits, (why, waits)        # the week's cap used up: it waits for a place
    core.store().replace("Run_Log", [r for r in core.store().rows("Run_Log") if "sigother" not in str(r.get("message") or "")])
    setting("MAX_REPAIRS_PER_WEEK", "3")

    # badrule: three films stopped by one check while the credit is empty: the card says it waits, the
    # case is filed as waiting (no try used), and at the next stop after money returns it is repairing.
    rec = tmp_path / "last_error.txt"
    monkeypatch.setenv("WI_CRASH_FILE", str(rec))
    empty["on"] = True
    for n in (1, 2, 3):
        assert not RUN.gate(f"SHG{n}", "short_file", [("story_sound", "3 of its 3 lines are missing from the finished file: 'Your'", "-14 LUFS", "its voices are heard")])["ok"]
    cards = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("pipeline_stop|same_check|film|story_sound") and r.get("status") in ("OPEN", "QUEUED")]
    assert len(cards) == 1 and "waits for the 1st" in cards[0]["text"] and "Claude's credit is used up" in cards[0]["text"], cards
    assert not _attempts() and not BLD.had_repair(rec.read_text(encoding="utf-8") if rec.exists() else "")
    os.remove(rec)
    empty["on"] = False
    assert not RUN.gate("SHG4", "short_file", [("story_sound", "3 of its 3 lines are missing from the finished file: 'Your'", "-14 LUFS", "its voices are heard")])["ok"]
    cards = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("pipeline_stop|same_check|film|story_sound") and r.get("status") in ("OPEN", "QUEUED")]
    assert len(cards) == 1 and "The pipeline is repairing it." in cards[0]["text"] and rec.exists(), cards

    # the Repair Bot itself: credit empty -> nothing bought, no ATTEMPT; money back -> bought once.
    # The week's cap reached -> nothing bought for a new fault; a week later -> bought.
    RP, _calls, sent = _bench(monkeypatch, tmp_path)
    empty["on"] = True
    _fail("one")
    assert RP.main() == 0 and sent == [] and _attempts() == [], (sent, _attempts())
    empty["on"] = False
    assert RP.main() == 0 and len(sent) == 1 and len(_attempts()) == 1, (sent, _attempts())
    for s in ("sigcapx", "sigcapy"):
        core.store().append("Run_Log", [{"ts": core.iso(), "message": f"repair attempt {s} whatifs/a.py"}])
    _fail("two")
    assert RP.main() == 0 and len(sent) == 1, sent          # 3 of the week used: fault "two" waits, no try spent on it
    real = core.now_utc
    monkeypatch.setattr(core, "now_utc", lambda: real() + dt.timedelta(days=8))
    assert RP.main() == 0 and len(sent) == 2 and len([a for a in _attempts() if "two" not in a]) >= 1, (sent, _attempts())


# ------------------------------------------------------------------ h
def test_h_spending_a_credit_covered_before_it_ended_is_not_the_months_money(monkeypatch, setting):
    """11 Jan 2027, the credit line ended 10 Jan: USD 12 of Claude spending in January inside the line is
    covered (even though the month's held figure is stale at Rs 500); only the USD 1 spent on 11 Jan,
    after the line's last day, counts against January."""
    from whatifs import governor as G
    from whatifs.org import finance as FIN

    jan11 = dt.datetime(2027, 1, 11, 6, 0, tzinfo=dt.timezone.utc)
    _clock(monkeypatch, jan11)
    for k, v in (("STRATEGY_ON", "TRUE"), ("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE"), ("USD_INR", "117"),
                 ("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 100, "from": "2026-12-01", "until": "2027-01-10"}])),
                 ("CLAUDE_CREDIT_COVERED", json.dumps({"2027-01": 500.0})), ("CREDIT_FLOOR_INR", "990")):
        setting(k, v)
    core.store().append("Cost_Log", [
        {"ts": "2027-01-05T06:00:00Z", "episode_id": "SC1", "item": "llm", "provider": "anthropic", "inr": 12 * 117.0, "basis": "measured"},
        {"ts": "2027-01-11T05:00:00Z", "episode_id": "SC1", "item": "llm", "provider": "anthropic", "inr": 117.0, "basis": "measured"}])
    core._base["v"] = None
    FIN.forget()
    assert G.own_spend_inr(jan11) == pytest.approx(117.0), (G.own_spend_inr(jan11), FIN.credit(jan11), FIN.cover(jan11), G.credit_past_cover_inr(jan11))


# ------------------------------------------------------------------ i
def test_i_january_pause_leftovers_are_logged_and_february_posts_no_more_than_its_money(monkeypatch, setting):
    """A pause from 1 January (the channel made Shorts in December, none in January): the month's turn on
    1 February names January's missed Shorts and longs in the log (they are not forgotten), the longs
    February's money does not hold are not carried (no makeup slot), and February's Shorts count stays
    inside February's days."""
    from whatifs import governor as G, makeup as MU

    feb1 = dt.datetime(2027, 2, 1, 6, 0, tzinfo=dt.timezone.utc)
    _clock(monkeypatch, feb1)
    for k, v in (("MAKEUP_ON", "TRUE"), ("MAKEUP_FROM", ""), ("MAKEUP_CARRY", ""), ("STORY_ON", "FALSE"),
                 ("COMIC_ON", "FALSE"), ("SHORTS_PER_MONTH", "12"), ("SHORTS_PER_WEEK", "3"), ("PUSH_ON", "FALSE")):
        setting(k, v)
    # December: the channel ran (two Shorts made). January: the pause - no Short row at all.
    core.store().append("Specials", [{"ts": f"2026-12-{d:02d}T10:00:00Z", "id": f"SHD{d}", "kind": "short", "format": "D",
                                      "status": "POSTED", "made": f"2026-12-{d:02d}T10:20:00Z"} for d in (7, 10)])
    # February's money: room for its own plan (4 longs + 12 Shorts at these prices) and one extra long -
    # not for January's four missed longs on top.
    def fit(n_long=0, n_short=0, extra_inr=0.0, now=None, **kw):
        need = n_long * 1000.0 + n_short * 100.0 + (extra_inr or 0.0)
        return {"fits": need <= 6500.0, "free_inr": 6500.0 - need, "room_inr": 6500.0, "need_inr": need}
    monkeypatch.setattr(G, "month_fit", fit)
    monkeypatch.setattr(G, "full_episode_inr", lambda *a, **k: 1000.0)
    took = MU.turn(feb1)
    core.flush_log()
    lines = [str(r.get("message") or "") for r in core.store().rows("Run_Log") if "make-up:" in str(r.get("message") or "")]
    assert any("2027-01 left 12 Short" in x for x in lines), lines          # January's Shorts are named, not forgotten
    assert took[1] == 0 and MU.long_slots(now=feb1) == [], (took, MU.long_slots(now=feb1))   # Feb money holds no extra long
    assert MU.month_count("2027-02", feb1) <= 28 * MU.day_most(feb1)      # February's own days bound its Shorts


# ------------------------------------------------------------------ j
def test_j_a_paid_sample_is_not_bought_again_after_90_days_unless_what_it_depends_on_changed(tmp_path, monkeypatch):
    """A voice sample bought by a run whose GitHub files are long gone (the ledger artifact expired, only
    Cost_Log rows remain) is still held: BUY does not ask for it again. When the model it was bought on
    has changed, the same key is bought again."""
    from whatifs import samplekinds as SK, samples as SMP

    kind = next(k for k, v in SK.KINDS.items() if v["voice"])
    item = {"key": "v1", "kind": kind, "text": "a short line to hear", "voice": "Nina"}
    card = {"card_id": "card-voice", "step": "voices", "prev_runs": [], "items": [item]}
    raw = json.dumps(card, indent=1).encode()

    class Hub:
        def runs(self): return [{"id": 101}]
        def jobs(self, rid): return []
        def artifacts(self, rid): return []          # 90+ days on: the artifacts are gone

    def past_with(model):
        rows = [{"ts": "2026-09-01T06:00:00Z", "episode_id": "SMP101", "item": f"sample_{kind}", "provider": "x",
                 "inr": 5.0, "basis": "measured", "role": f"sample:card-voice:voices:v1", "model": model}]
        return SMP.past_spend(Hub(), rows, "200")

    class Seller:
        def __init__(self): self.calls = []
        def __call__(self, kind_, text, start=None, refs=(), voice=None, seed=None, **k):
            self.calls.append(kind_)
            return {"state": "paid", "usd": SK.KINDS[kind_]["bound"] / 2, "data": b"DATA", "extra": None, "model": SK.KINDS[kind_]["model"], "why": ""}

    def buy_with(model, out):
        past = past_with(model)
        gate = {"run_id": "200", "card_id": "card-voice", "step": "voices", "card_hash": SMP.card_hash(raw),
                "ceiling_inr": 1000.0, "usd_inr": 117, "held": SMP.held(past, "card-voice", "voices"), "known": {}, "prev_runs": []}
        s = Seller()
        L = SMP.buy(raw, gate, str(tmp_path / "prev"), str(tmp_path / out), call=s)
        return L, s

    L, s = buy_with(SK.KINDS[kind]["model"], "out1")
    assert s.calls == [] and L["rows"][0]["state"] == "held", L        # same voice, model and text: not bought again
    L, s = buy_with("a-newer-voice-model", "out2")
    assert s.calls == [kind] and L["rows"][0]["state"] == "paid", L    # the model changed: bought again


# ------------------------------------------------------------------ k
def test_k_a_history_cell_over_49000_characters_does_not_stop_new_titles(monkeypatch, setting, tmp_path):
    """201 unshown stories: the STORY_NEW_TITLES cell in the Sheet is longer than 49,000 characters and
    cut in the middle of an entry (unreadable JSON). A new title is still given; the written cell is
    readable JSON of at most 49,000 characters, the newest salvaged entry stands whole, the oldest
    went first."""
    import copy
    from whatifs import publish as PUB, storycold as COLD, storyshort as ST

    now = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
    setting("STORY_NEW_TITLE_ON", "TRUE")
    setting("PAUSED", "FALSE")
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
    raw = json.load(open(os.path.join(here, "fake.json"), encoding="ascii"))["story"]
    filler = "x" * 59
    prior = {f"SH{i:03d}": {"at": "2027-01-01T00:00:00Z", "was": filler, "sent": filler, "stands": filler} for i in range(210)}
    blob = json.dumps(prior, separators=(",", ":"))
    assert len(blob) > 49000
    cut = blob[:49600]                      # cut mid-entry, as a raw 49,000-char cell cut leaves it
    import re as _re
    whole = _re.findall(r'"(SH\d+)":\{[^{}]*\}', cut)
    assert whole and whole[-1] != "SH209"
    st = core.store()
    st.d["Settings"] = [r for r in st.d.get("Settings", []) if r.get("key") != "STORY_NEW_TITLES"] + [{"key": "STORY_NEW_TITLES", "value": cut, "note": ""}]
    st.save()
    core._settings_cache = None
    sent = []
    monkeypatch.setattr(PUB, "yt_set_title", lambda v, t: sent.append((v, t)) or True)
    monkeypatch.setattr(PUB, "yt_views", lambda v: 7)
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"title": sent[-1][1]})
    core.store().append("Specials", [{"id": "SH201", "kind": "short", "slate": "story:x", "title": raw["title"], "status": "POSTED"}])
    ST.keep(ST.read(copy.deepcopy(raw)), "SH201")
    core.store().append("Lifetime", [{"yt_id": "ytSH201", "video_key": "SH201", "kind": "short",
                                      "published": core.iso(now - dt.timedelta(hours=72)), "covered": 3,
                                      "days": "[]", "sources": "{}", "marks": json.dumps({"2": [2.1, 7]})}])
    t1 = COLD.new_title(now)
    assert t1 and sent == [("ytSH201", t1)], (t1, sent)
    cell = core.S("STORY_NEW_TITLES")
    assert len(cell) <= 49000
    parsed = json.loads(cell)
    assert parsed["SH201"]["sent"] == t1                       # the newest entry stands, whole
    assert parsed[whole[-1]] == prior[whole[-1]]               # the newest salvaged entry stands whole
    assert whole[0] not in parsed                              # the oldest went first


# ------------------------------------------------------------------ l
def test_l_a_long_upload_that_broke_is_tried_again_once_never_twice_at_once_never_a_second_film(tmp_path, monkeypatch, setting):
    """Three breaks of one long film's upload: before the first byte, in the middle, and the answer lost
    after it was complete. Each is tried again at the next visit when it is not on YouTube, a second send
    begun while the first is still running sends nothing, and a lost answer adopts the film that is up."""
    from whatifs import comicfilm as CF, publish as PUB, release as REL, setfilm as SF

    now = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)
    later = now + dt.timedelta(hours=25)
    filmfile = tmp_path / "film.mp4"
    filmfile.write_bytes(b"film")
    monkeypatch.setattr(REL, "master", lambda row, path=None: (str(filmfile), "abc123"))
    monkeypatch.setattr(SF, "clean", lambda fid: None)

    def back(row, wd, kind):
        os.makedirs(wd, exist_ok=True)
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f:
            json.dump({"desc": "a description", "tags": ["a"], "lines": [], "clock": {"lines": [], "words": []}}, f)
    monkeypatch.setattr(SF, "_back", back)

    def plant(fid, title):
        row = {"id": fid, "kind": "setfilm", "format": "comic", "title": title, "status": "HELD (no film verdict)",
               "file": "drive:xyz", "cover": "", "sec": 600, "sha": "abc123", "ts": core.iso(now)}
        core.store().append("Specials", [row])
        return row

    def fresh(fid):
        return next(r for r in core.store().rows("Specials") if r.get("id") == fid)

    # cases 1 and 2: broke before the first byte, broke in the middle - not on YouTube, tried again once
    for tag, fid in (("before", "SCB1"), ("middle", "SCB2")):
        row = plant(fid, f"Film {tag}")
        state = {"calls": 0, "nested": None, "chan": []}
        monkeypatch.setattr(PUB, "unheld_all", lambda title, since=None: list(state["chan"]))
        monkeypatch.setattr(PUB, "yt_duration_s", lambda vid: 600.0)

        def up(path, title, desc, tags, **k):
            state["calls"] += 1
            if state["calls"] == 1:
                state["nested"] = CF.send(dict(row), True, now=now)     # a second visit while the first still runs
                raise RuntimeError(f"broke {tag}")
            state["chan"].append(("vid-" + fid, now))
            return "vid-" + fid
        monkeypatch.setattr(PUB, "yt_upload", up)
        r1 = CF.send(dict(row), True, now=now)
        assert r1 == {"status": CF.SENDING} and state["calls"] == 1, (tag, r1, state)
        assert state["nested"] == {"status": CF.SENDING}, (tag, state["nested"])       # never twice at once
        r2 = CF.send(fresh(fid), True, now=later)
        assert state["calls"] == 2 and r2.get("yt_id") == "vid-" + fid and len(state["chan"]) == 1, (tag, r2, state)

    # case 3: the answer got lost after the upload was complete - the film that is up is adopted, not sent again
    row = plant("SCB3", "Film lost")
    state = {"calls": 0, "chan": []}
    monkeypatch.setattr(PUB, "unheld_all", lambda title, since=None: list(state["chan"]))
    monkeypatch.setattr(PUB, "yt_duration_s", lambda vid: 600.0)

    def up3(path, title, desc, tags, **k):
        state["calls"] += 1
        state["chan"].append(("vid-SCB3", now))
        raise RuntimeError("the answer got lost")
    monkeypatch.setattr(PUB, "yt_upload", up3)
    r1 = CF.send(dict(row), True, now=now)
    assert state["calls"] == 1 and r1.get("yt_id") == "vid-SCB3", (r1, state)
    assert fresh("SCB3").get("yt_id") == "vid-SCB3"
    CF.send(fresh("SCB3"), True, now=later)
    assert state["calls"] == 1 and len(state["chan"]) == 1, state      # never a second film on YouTube


# ------------------------------------------------------------------ m
def test_m_his_own_film_idea_from_whatsapp_or_the_dashboard_stands_in_the_long_films_list(monkeypatch, setting):
    """His idea sent himself - on WhatsApp as "Film idea: ..." or in the dashboard's film-idea field -
    that passes the same checks as every other idea (nothing unsafe, nothing too like one already
    waiting) is filed waiting in comicidea's list, marked his, and he is told in one line what became
    of it; the same idea again is told so and filed once."""
    from whatifs import comicidea as CI
    from whatifs.org import desk as DESK

    setting("STRATEGY_ON", "TRUE")
    now = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)
    monkeypatch.setattr(core, "now_utc", lambda: now)
    text = "Film idea: a lighthouse keeper who falls in love with the foghorn's voice"
    n, line = DESK.take(text, "whatsapp", ref="wa-idea-1", now=now)
    assert n and "\n" not in line and "film idea" in line.lower() and "first" in line.lower(), line
    rows = CI.newest(CI.IDEA)
    mine = [(r, d) for r, d in rows if d.get("source") == "owner" and d.get("state") == "waiting"]
    assert len(mine) == 1, rows
    _r, d = mine[0]
    assert "lighthouse keeper" in d["title"] and d["wish"] and d["pitch"]
    assert d["engine"] in CI.ENGINES and d["palette"] in CI.PALETTES and d["opening"] in CI.OPENINGS and d["ending"] in CI.ENDINGS, d
    assert not CI.unsafe(d["title"], d["pitch"])                       # the same checks, passed
    n2, line2 = DESK.take(text, "whatsapp", ref="wa-idea-2", now=now)
    assert "already" in line2.lower() and len([1 for _r, d in CI.newest(CI.IDEA) if d.get("source") == "owner"]) == 1, line2
    # the dashboard's own film-idea field takes the same road
    from whatifs import dash
    ok, said = dash._input({"text": "a girl finds a door in her own shadow", "card": "filmidea"}, "dash-idea-1")
    assert ok and "first" in said.lower(), said
    assert len([1 for _r, d in CI.newest(CI.IDEA) if d.get("source") == "owner" and d.get("state") == "waiting"]) == 2
