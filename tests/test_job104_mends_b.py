"""Job 104: what a hostile reader found in the line 89, 91, 95, 97, 92. Each point red on the branch's start (duet/job101-openings), green here. Offline, WI_FAKE=1."""
import datetime as dt, json, os

import pytest
from whatifs import core


NOW = dt.datetime(2026, 12, 31, 9, tzinfo=dt.timezone.utc)


# ------------------------------------------------------------------ 1 and 3: the own Short's clips live on its paper
def _own_road(tmp_path, monkeypatch, setting, fail_join=True):
    """An own Short that reaches its HeyGen clips with every other step planted: five painted scenes, the clips looked at and passed, the join broken."""
    from whatifs import comicfilm as CF, ownshort as OWN, paintalive as PA, paintcut as PC
    for k, v in {"OWN_SHORTS_ON": "TRUE", "OWN_SHORTS_MOVER": "heygen", "OWN_SHORTS_PROOF": core.iso(NOW), "PAUSED": "FALSE"}.items(): setting(k, v)
    monkeypatch.setattr(OWN, "WORK", str(tmp_path / "work")); monkeypatch.setattr(OWN, "fits", lambda ep, n: True)
    ep = "OS20261231090000"; wd = os.path.join(str(tmp_path / "work"), "ownshort", ep); os.makedirs(wd, exist_ok=True)
    ups = []
    for n in range(5):
        pic = f"scene_{n}.png"; open(os.path.join(wd, pic), "wb").write(b"png")
        ups.append({"n": n, "layers": [{"pic": pic}]})
    monkeypatch.setattr(CF, "speak", lambda *a, **k: {"seconds": 30.0})
    monkeypatch.setattr(OWN, "lines_of", lambda story: []); monkeypatch.setattr(OWN, "rows_of", lambda lines: [])
    monkeypatch.setattr(OWN, "scenes_of", lambda *a, **k: {"shots": []}); monkeypatch.setattr(OWN, "paint", lambda *a, **k: {})
    monkeypatch.setattr(OWN, "plans", lambda script, wd: [dict(u) for u in ups])
    monkeypatch.setattr(PA, "views", lambda u: [(i, 0, x) for i, x in enumerate(u)]); monkeypatch.setattr(PA, "whole", lambda x: True)
    monkeypatch.setattr(PA, "name_of", lambda x: f"v{x['n']}"); monkeypatch.setattr(PA, "grounds", lambda x: [({"pic": x["layers"][0]["pic"]}, 0.0)])
    monkeypatch.setattr(PA, "lay", lambda u, d, retime=False: len(d["views"]))
    monkeypatch.setattr(OWN, "_clip_look", lambda paths, ep, look=None: {k: True for k in paths})
    def join(*a, **k): raise RuntimeError("the join broke")
    if fail_join: monkeypatch.setattr(PC, "draw", join)
    OWN._keep({"made": [], "now": {"ep": ep, "idea": "I1", "topic": {"title": "t", "tell_kind": ""}, "tries": 0, "since": core.iso(NOW),
                                   "story": {"title": "A story", "hook": "what if", "people": []}, "flow": {"shots": []}}}, NOW)
    bought = []
    def take(kind, text, ep_, path, start=None, **k):
        bought.append(path); open(path, "wb").write(b"clip"); return path
    return OWN, ep, take, bought


def test_a_later_step_that_fails_never_buys_the_clips_again(tmp_path, monkeypatch, setting):
    OWN, ep, take, bought = _own_road(tmp_path, monkeypatch, setting)
    first = OWN.run(NOW, rehearse=True, take=take)
    assert "join" in str(first.get("why")) and len(bought) == 5
    second = OWN.run(NOW, rehearse=True, take=take)
    assert "join" in str(second.get("why")) and len(bought) == 5, bought           # the second visit buys nothing
    assert set(OWN.state()["now"]["move"]["heygen"]) == {f"v{n}" for n in range(5)}


def test_a_proof_clip_the_seller_did_not_deliver_is_no_refusal(tmp_path, monkeypatch, setting):
    from whatifs import ownshort as OWN, paintalive as PA
    setting("OWN_SHORTS_ON", "TRUE"); setting("OWN_SHORTS_PROOF", "")
    open(tmp_path / "p.png", "wb").write(b"png")
    monkeypatch.setattr(PA, "grounds", lambda x: [({"pic": "p.png"}, 0.0)])
    monkeypatch.setattr(OWN, "_clip_look", lambda paths, ep, look=None: {k: True for k in paths})
    bought, late = [], [True]
    def take(kind, text, ep, path, start=None, **k):
        if path.endswith("proof_2.mp4") and late[0]: late[0] = False; raise TimeoutError("the seller timed out")
        bought.append(path); open(path, "wb").write(b"clip"); return path
    one = {"ep": "OS1"}
    assert OWN.prove(one, {}, str(tmp_path), take, lambda n: True) is False
    assert core.S("OWN_SHORTS_ON", bool) and not one.get("proof_failed")                                  # not switched off ...
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "own_proof"]              # ... and no card
    assert OWN.prove(one, {}, str(tmp_path), take, lambda n: True) is True and len(bought) == 2              # the next visit buys only the one that did not come


def test_a_short_left_half_made_while_the_switch_is_off_is_laid_aside(tmp_path, monkeypatch, setting):
    from whatifs import ownshort as OWN
    setting("OWN_SHORTS_ON", "FALSE")
    OWN._keep({"made": [], "now": {"ep": "OS2", "idea": "I1", "tries": 1, "since": core.iso(NOW)}}, NOW)
    out = OWN.run(NOW, rehearse=True)
    assert not OWN.state()["now"] and OWN.state()["made"][-1]["failed"] and "switched off" in out["why"]
    assert OWN.run(NOW, rehearse=True) == {"ok": False, "skipped": "off"}


# ------------------------------------------------------------------ 2: rows written "<id>|<part>" count on the own money line
def test_the_own_money_counts_rows_written_as_id_and_part(setting):
    from whatifs import ownshort as OWN
    core.store().append("Cost_Log", [{"ts": core.iso(NOW), "episode_id": "OS7|heygen", "item": "heygen_clip", "inr": "500", "basis": "measured"}])
    assert OWN.month_inr(NOW) == pytest.approx(500.0)


# ------------------------------------------------------------------ 4: in tests/test_daytwo_27dec.py (its own fixtures): test_no_row_is_no_proof_that_nobody_saw_it


# ------------------------------------------------------------------ 5: a first film that is only dated is no posted film
def test_a_first_film_that_is_only_dated_stays_the_first_until_it_is_seen_public(monkeypatch, setting):
    from whatifs import comicfilm as CF, publicdoor as DOOR, publish as PUB
    setting("PAINT_FIRST_WAIT_H", "48"); setting("PAINT_FIRST_PRIVATE", "TRUE")
    up = NOW - dt.timedelta(hours=60)
    core.store().append("Specials", [{"id": "F1", "kind": CF.KIND, "yt_id": "yF1", "status": "PRIVATE (the desk looks at it and opens it)", "ts": core.iso(up), "title": "a"}])
    monkeypatch.setattr(CF, "_tried", lambda fid: {"first_only": True, "first": core.iso(up)} if fid == "F1" else {})
    kept = {}
    monkeypatch.setattr(CF, "_try", lambda fid, rec, now: kept.update({fid: rec}))
    monkeypatch.setattr(CF, "_handfile", lambda fid: False); monkeypatch.setattr(CF, "papers", lambda: [])
    monkeypatch.setattr(PUB, "yt_status_full", lambda vid: {"privacyStatus": "private"}); monkeypatch.setattr(PUB, "yt_schedule", lambda vid, at: True)
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); monkeypatch.setattr(DOOR, "verdict", lambda fid: ("pass", ""))
    monkeypatch.setattr(CF, "_next_free", lambda was, after, fid: core.iso(NOW + dt.timedelta(days=1)))
    assert CF.first_wait(NOW) == 1
    row, = [r for r in core.store().rows("Specials") if r["id"] == "F1"]
    assert row["status"] == CF.FIRST_DATED and kept["F1"]["first_dated"]                                      # not POSTED while it is still private
    monkeypatch.setattr(CF.ST, "rows", lambda kind: [{"id": "F1", "json": '{"painted": 1}'}, {"id": "F2", "json": '{"painted": 1}'}])
    assert CF._first_painted("F2")                                                                          # so the next one still takes the private look
    monkeypatch.setattr(PUB, "yt_look", lambda ids: {"yF1": {"privacy": "public", "published": core.iso(NOW)}})
    assert CF.seen_public(NOW) == ["F1"] and not CF._first_painted("F2")                                      # seen public: POSTED, and it counts


# ------------------------------------------------------------------ 6: a warning of a pause that went out on no road stays queued
def test_a_pause_warning_that_reached_him_on_no_road_stays_queued(monkeypatch, setting):
    from whatifs import notify as NT, publish as PUB, wa as WA
    setting("PAUSED", "TRUE")
    core.store().append("Owner_Actions", [{"id": "A1", "kind": "recharge", "tier": "now", "status": "QUEUED", "text": "fill the balance"}])
    monkeypatch.setattr(NT, "in_quiet_hours", lambda *a, **k: False); monkeypatch.setattr(PUB, "email", lambda *a, **k: False)
    monkeypatch.setattr(WA, "send_action", lambda row: False, raising=False)
    assert NT.flush_paused(NOW) == 0
    row, = [r for r in core.store().rows("Owner_Actions") if r["id"] == "A1"]
    assert row["status"] == "QUEUED"


# ------------------------------------------------------------------ 7: the paid ideas round once an India day, asked through weekly()
def test_the_ideas_round_is_paid_once_on_its_india_day(monkeypatch, setting):
    from whatifs import comicidea as CI, governor as G, ideaproof as IP
    setting("COMIC_IDEAS_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("IDEAS_ROUND_DAY", "2027-01-20")
    monkeypatch.setattr(IP, "prove", lambda *a, **k: None); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    rounds = []
    def one_round(longs, now, purse, views):
        purse.calls += 1; rounds.append(now); return [], []
    monkeypatch.setattr(CI, "_round", one_round)
    early = dt.datetime(2027, 1, 19, 20, 0, tzinfo=dt.timezone.utc)      # 20 Jan, 01:30 in India
    late = dt.datetime(2027, 1, 20, 9, 0, tzinfo=dt.timezone.utc)        # 20 Jan, 14:30 in India: another UTC day, the same India day
    CI.weekly([], early); CI.weekly([], late)
    assert rounds == [early]


# ------------------------------------------------------------------ 8: 0 in COMIC_FILMS_BY_MONTH means none
def test_a_month_set_to_zero_makes_no_film(setting):
    from whatifs import governor as G
    setting("COMIC_FILMS_MONTH", "5"); setting("COMIC_FILMS_BY_MONTH", json.dumps({"2027-02": 0, "2027-03": 2}))
    assert G.comic_month(dt.datetime(2027, 2, 10, tzinfo=dt.timezone.utc)) == 0
    assert G.comic_month(dt.datetime(2027, 3, 10, tzinfo=dt.timezone.utc)) == 2 and G.comic_month(dt.datetime(2027, 4, 10, tzinfo=dt.timezone.utc)) == 5


# ------------------------------------------------------------------ 9: a closed issue opens again for a new card of its kind
def test_a_closed_alarm_issue_opens_again_for_a_new_card_of_its_kind(monkeypatch):
    from whatifs import notify as NT
    monkeypatch.setattr(NT, "FAKE", False); monkeypatch.setattr(NT, "env", lambda k, *a: "owner/repo")
    closed = {"number": 7, "state": "closed", "updated_at": core.iso(NOW - dt.timedelta(hours=2)), "title": "anything at all"}
    monkeypatch.setattr(NT, "_gh_mine", lambda: [(closed, "recharge", core.iso(NOW - dt.timedelta(hours=3)))])
    calls = []
    monkeypatch.setattr(NT, "_gh_call", lambda m, path, body=None: calls.append((m, path, body)) or {})
    assert NT.by_github("recharge", NOW) is True
    assert ("PATCH", "/issues/7") in [(m, p) for m, p, _b in calls] and any((b or {}).get("state") == "open" for _m, _p, b in calls)
    opened = dict(closed, state="open")                                                                      # while the newest is open, the 24 hours hold
    monkeypatch.setattr(NT, "_gh_mine", lambda: [(opened, "recharge", "")]); calls.clear()
    assert NT.by_github("recharge", NOW) is False and calls == []


# ------------------------------------------------------------------ 11: every read of the films' month count takes the run's own now
def test_the_films_kept_for_a_month_read_that_months_own_count(setting, monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "long_first", lambda: True)
    setting("COMIC_FILMS_MONTH", "5"); setting("COMIC_FILMS_BY_MONTH", json.dumps({"2027-02": 1}))
    feb = dt.datetime(2027, 2, 10, tzinfo=dt.timezone.utc)
    assert G.max_long_videos(feb) == 1 and G.long_kept(feb, pace=False) <= 1
