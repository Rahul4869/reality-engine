"""Group 2b (23 Dec 2026): what a fresh reader found on the topic road's branch. 1 and 3: a topic the proven judge refused leaves the eight it reads and the count of what is ready, and a
topic beside a live hit is seen however many stand before it. 2: a film that was gone before the first look closes nothing. 4: a dollar he typed stays on the second day too. 5: a repair
that was taken back asks him for nothing. And item 1115 (12 Shorts a month): new topics are asked for while fewer than three stand beside a live hit, every third day at most. Offline."""
import datetime as dt, json
import pytest

from whatifs import core, dollar as D, notify as NT, premise as PRM, shorts2 as SH, takeback as TB, topicgate as TPG, topicroad as ROAD
from whatifs.org import risk as RISK
from tests.test_ow11_road import NOW, _ship, bench      # noqa: F401
from tests.test_ow25_takeback import NOW as REPAIR_DAY, hub      # noqa: F401

DAY = dt.timedelta(days=1)


# ------------------------------------------------------------------ 1. what the judge refused is not asked again and is not counted as ready
@pytest.fixture
def judge(monkeypatch):
    """A proven judge whose verdicts are kept on the ledger as the real one keeps them; it passes only the premises in `good`."""
    asked, good = [], set()
    def says(prem, first="", kind="short", title="", family="", episode=None):
        asked.append(prem); st = "pass" if prem in good else "fail"
        core.store().append("Feature_Ledger", [{"ts": core.iso(NOW), "episode_id": TPG.pid(prem), "stage": TPG.STAGE, "feature": TPG.VERDICT, "status": st, "evidence": json.dumps({"version": TPG.version()})}])
        return st, "7 and 7 of 8" if st == "pass" else "3 and 3 of 8"
    monkeypatch.setattr(ROAD, "holds", lambda: True); monkeypatch.setattr(TPG, "judge", says); return asked, good


def test_a_refused_topic_makes_room_for_the_next(judge):
    asked, good = judge; bench(14); names = [b["premise"] for b in PRM.bench_rows(mark_stale=False)]
    assert SH.pick_topic(None, NOW, "D") is None and len(asked) == 8                                        # the best eight, all refused
    last = next(n for n in names if n not in asked); good.add(last); got = SH.pick_topic(None, NOW + DAY, "D")
    assert got and got["premise"] == last and len(asked) == len(set(asked)) == 14, (got, len(asked))        # the six others are read, no refused one is paid again


def _refill(monkeypatch, setting):
    n = []; monkeypatch.setattr(PRM, "_bench_make", lambda want, ep, **k: n.append(want) or ([], [])); from whatifs import governor as G, manage as MG
    monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 9000.0); setting("COLD_REFILL_AT", ""); return n


def test_a_list_of_refused_topics_asks_for_new_ones_and_not_every_day(judge, monkeypatch, setting):
    asked, _good = judge; bench(8); n = _refill(monkeypatch, setting); at = [NOW]; monkeypatch.setattr(PRM, "now_utc", lambda: at[0]); monkeypatch.setattr(PRM, "iso", lambda t=None: core.iso(t or at[0]))
    PRM.refill_bench(); assert not n                                                                        # eight are ready: nothing is owed
    assert SH.pick_topic(None, NOW, "D") is None and len(asked) == 8
    PRM.refill_bench(); assert len(n) == 1 and n[0] >= PRM.ROAD_REFILL_N                                     # all eight refused: the list is empty in truth
    at[0] = NOW + DAY; PRM.refill_bench(); at[0] = NOW + 2 * DAY; PRM.refill_bench(); assert len(n) == 1     # its money at most every third day
    at[0] = NOW + 3 * DAY; PRM.refill_bench(); assert len(n) == 2


# ------------------------------------------------------------------ 3. the topic beside a live hit is seen, however long the list
def test_a_topic_beside_a_live_hit_is_seen_behind_thirty_four_others():
    bench(35, near=(34,)); got = SH.pick_topic(None, NOW, "D"); assert got and got["bench_id"] == "B34", got


# ------------------------------------------------------------------ item 1115: three near topics wait, every third day at most
def test_new_topics_are_asked_for_while_fewer_than_three_stand_beside_a_live_hit(monkeypatch, setting):
    monkeypatch.setattr(PRM, "now_utc", lambda: NOW); monkeypatch.setattr(ROAD, "now_utc", lambda: NOW); setting("COLD_REFILL_AT", ""); bench(12, near=(0, 1, 2)); have = PRM.bench_rows(mark_stale=False)
    of = lambda *ids: [b for b in have if b["bench_id"] in ids or int(b["bench_id"][1:]) > 2]
    assert PRM._cold_owed(of()) and PRM._cold_owed(of("B0")) and PRM._cold_owed(of("B0", "B1")) and not PRM._cold_owed(of("B0", "B1", "B2"))
    setting("COLD_REFILL_AT", core.iso(NOW - dt.timedelta(days=2, hours=23))); assert not PRM._cold_owed(of())
    setting("COLD_REFILL_AT", core.iso(NOW - 3 * DAY)); assert PRM._cold_owed(of())


# ------------------------------------------------------------------ 2. a film that was gone before the first look
@pytest.fixture
def films(monkeypatch, setting):
    """30 old films; `gone` holds the ids YouTube does not know, `odd` what it says of others."""
    setting("OWN_FILMS_FIRST", ""); setting("UPLOAD_LOCK", "off"); gone, odd = {"y3"}, {}
    core.store().append("Specials", [{"id": f"OLD{i}", "kind": "short", "ts": f"2026-10-{i + 1:02d}T10:00:00Z", "made": f"2026-10-{i + 1:02d}T10:00:00Z", "title": f"Old film {i}", "yt_id": f"y{i}", "status": "POSTED"} for i in range(30)])
    ok = {"upload": "processed", "reason": "", "rating": "", "blocked": [], "privacy": "public"}
    monkeypatch.setattr(RISK, "_video_states", lambda ids: {i: dict(ok, **odd.get(i, {})) for i in ids if i not in gone}); return gone, odd


def _cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") in ("risk_gone", "risk_lock", "film_changed")]
def _look(when): RISK.run(when, only=("platform_flag",))


def test_a_film_that_was_gone_before_the_first_look_is_written_down_and_closes_nothing(films):
    gone, odd = films; odd["y5"] = {"rating": "ytAgeRestricted"}; _look(NOW); assert not _cards() and core.S("UPLOAD_LOCK") == "off" and core.S("OWN_FILMS_FIRST")
    rows = [r for r in core.store().rows("Decisions") if r.get("key") == "platform_flag"]; assert {(r["new"], r["state"]) for r in rows} == {("y3", "judged"), ("y5", "judged")}, rows
    for k in (1, 2, 30): _look(NOW + k * DAY)
    assert not _cards() and len([r for r in core.store().rows("Decisions") if r.get("key") == "platform_flag"]) == 2


def test_a_film_that_disappears_after_the_first_look_is_told_as_before(films):
    gone, _odd = films; _look(NOW); gone.add("y9"); _look(NOW + DAY); c = _cards(); assert [r["kind"] for r in c] == ["risk_gone"] and "Old film 9" in c[0]["text"]
    gone.add("y5"); _look(NOW + 2 * DAY); assert len(_cards()) == 2


def test_a_film_youtube_refused_among_the_newest_still_closes_the_uploads_and_an_old_one_does_not(films):
    _gone, odd = films; odd["y29"] = {"upload": "rejected", "reason": "duplicate"}; odd["y1"] = {"upload": "rejected", "reason": "duplicate"}
    _look(NOW); assert core.S("UPLOAD_LOCK") == "on" and [r["dedupe_key"] for r in _cards()] == ["risk_lock|y29"]


def test_a_first_look_youtube_did_not_answer_is_no_first_look(films, monkeypatch):
    good = RISK._video_states; monkeypatch.setattr(RISK, "_video_states", lambda ids: None); _look(NOW); assert not core.S("OWN_FILMS_FIRST")
    monkeypatch.setattr(RISK, "_video_states", lambda ids: {}); _look(NOW); assert not core.S("OWN_FILMS_FIRST")      # an answer that holds none of thirty is no answer
    monkeypatch.setattr(RISK, "_video_states", good); _look(NOW + DAY); assert not _cards() and core.S("OWN_FILMS_FIRST")


# ------------------------------------------------------------------ 4. his own dollar
def test_a_dollar_he_typed_stays_every_day_until_the_bank_passes_it(monkeypatch, setting):
    rate = [92.2]; monkeypatch.setattr(D, "bank", lambda last: rate[0]); setting("USD_INR", "130")
    for d in range(4): D.daily(NOW + d * DAY); assert core.S("USD_INR", float) == 130
    rate[0] = 110.0; D.daily(NOW + 5 * DAY); assert core.S("USD_INR", float) == pytest.approx(139.6, abs=0.1)
    rate[0] = 92.2; D.daily(NOW + 6 * DAY); assert core.S("USD_INR", float) == 117                          # the pipeline's own figure moves both ways


# ------------------------------------------------------------------ 5. a repair that was taken back asks him for nothing
def test_a_repair_taken_back_is_a_line_and_only_one_that_could_not_be_is_a_card(hub, monkeypatch):
    TB.look(REPAIR_DAY); TB.look(REPAIR_DAY); rows = [r for r in core.store().rows("Owner_Actions") if "#12" in str(r.get("text"))]
    assert len(rows) == 1 and NT.klass(rows[0]["kind"]) == NT.INFORM and "taken back" in rows[0]["text"] and rows[0]["id"] not in {r["id"] for r in NT.needs()}


def test_a_repair_that_could_not_be_taken_back_is_a_card_and_says_what_stays(hub, monkeypatch):
    TB.look(REPAIR_DAY); from whatifs import builds as BLD
    monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": (False, f"#{n} not merged: checks are red")); TB.look(REPAIR_DAY); r = [r for r in core.store().rows("Owner_Actions") if "#12" in str(r.get("text"))]
    assert len(r) == 1 and r[0]["kind"] == "repair_waiting" and NT.klass(r[0]["kind"]) == NT.CARD and r[0]["default_action"] == "the fault stays as it is", r
