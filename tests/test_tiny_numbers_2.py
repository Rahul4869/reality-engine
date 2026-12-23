"""TINY NUMBERS, the second half (G3_NEXT, 23 Dec 2026, point 2; his item 1073): the openings' library, the breakout lines, the early memo, the line marks, the long video's lessons, his own
topics, the push words and the resting readers ask lifetime.judged / share_ok before they call a film of ours good or bad. Red first on the state before."""
import datetime as dt
import json

import pytest

from whatifs import brain as BR, breakout as BRK, core, growth as GR, ladder as LAD, lifetime as LIFE, manage as MG
from whatifs.org import learning as LRN, memos as MEM, palace as PAL

NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
H = lambda n: NOW - dt.timedelta(hours=n)
z = core.iso


@pytest.fixture(autouse=True)
def _resumed(setting):
    setting("JUDGE_FROM", "2026-12-26T00:00:00Z"); setting("JUDGED_ON", "TRUE")


def film(i, views, engaged, hook, days=6, fmt="short"):
    st = core.store(); key, y = f"V{i}", f"y{i}"; up = z(NOW - dt.timedelta(days=days))
    BR.tag(key, fmt, title="What if the Moon vanished?", premise="moon", hook=hook, sec=30, yt_id=y)
    st.append("Analytics", [{"episode_id": key, "yt_id": y, "pulled": z(NOW), "views": views, "engaged_views": engaged, "avg_view_pct": 70}])
    st.append("Monitor48", [{"yt_id": y, "video_key": key, "kind": fmt, "published": up, "v24": "", "v48": views}])
    return y


def status(level, fam="hook"): return next((r["status"] for r in core.store().rows("Technique_Evidence") if r["technique_id"] == f"short:{fam}:{level}"), None)


# ------------------------------------------------------------------ row 4: the openings' library
def test_a_handful_of_views_neither_retires_nor_praises_an_opening(setting):
    for i in range(5): film(i, 20, 5, "countdown")                       # RED: five Shorts of 20 views, 5 staying each = retired
    film(9, 40, 26, "verdict_first")                                      # RED: one Short with 26 of 40 staying = promising
    for i in range(10, 13): film(i, 60, 30, "you_pov")
    BR.update_library(NOW, "short"); assert {status(k) for k in ("countdown", "verdict_first", "you_pov")} <= {None, "testing"}


def test_proven_needs_the_outside_line_and_not_only_our_own_average(setting):
    setting("WINNER_ENGAGED_MIN", "0.60")
    for i in range(6): film(i, 2000, 980, "verdict_first")               # 49% stayed
    for i in range(10, 16): film(i, 2000, 600, "countdown")              # 30%
    BR.update_library(NOW, "short"); assert status("verdict_first") == "promising"      # RED: proven at 49%, a winner needs 60%
    for i in range(20, 30): film(i, 3000, 2100, "you_pov")               # 70%
    BR.update_library(NOW, "short"); assert status("you_pov") == "proven"


def test_what_the_rejected_films_taught_is_taken_back(setting):
    st = core.store(); base = {"format": "short", "family": "hook", "alpha": 9, "beta": 2, "trials": 60, "n_videos": 3, "p_beats_baseline": 0.95, "updated": "2026-12-20T00:00:00Z"}
    st.append("Technique_Evidence", [dict(base, technique_id="short:hook:countdown", level="countdown", status="retired"), dict(base, technique_id="short:hook:you_pov", level="you_pov", status="promising")])
    PAL.sync_brain(st, NOW); live = lambda: {r["title"].split(" (")[0] for r in PAL.rows(st) if str(r["title"]).startswith("Own data") and r["status"] in ("proven", "testing")}
    assert live() == {"Own data: avoid hook = countdown", "Own data: use hook = you_pov"}
    film(1, 5000, 2000, "countdown", days=60)                              # public before his Resume: old, whatever it counts
    BR.update_library(NOW, "short"); assert {status("countdown"), status("you_pov")} == {"untested"}
    PAL.sync_brain(st, NOW); assert live() == set() and BR.verdicts()["retired"] == [] == BR.verdicts()["promising"]
    assert "countdown" in {BR.choose("hook", "short", seed=s)["level"] for s in range(200)}      # a rested opening is asked for again
    for i in range(20, 26): film(i, 3000, 2100, "you_pov")
    for i in range(30, 36): film(i, 3000, 900, "countdown")
    BR.update_library(NOW, "short"); assert status("you_pov") == "proven" and status("countdown") == "retired"      # judged anew on tested films


# ------------------------------------------------------------------ row 5, and the medians that counted Shorts YouTube never tested; H4
def _views(monkeypatch, v): monkeypatch.setattr(BRK, "_views", lambda ids: {y: v[y] for y in ids if y in v})


def test_a_long_video_takes_off_only_over_the_floor(monkeypatch, setting):
    from whatifs import notify as NT
    st = core.store(); sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a[1])); setting("SALVO_ON", "FALSE")
    st.append("Episodes", [{"episode_id": "L9", "yt_id": "yL9", "slot_et": z(H(50)), "status": "LIVE", "title": "What if?"}])
    st.append("Monitor48", [{"yt_id": f"yL{i}", "video_key": f"L{i}", "kind": "long", "published": z(H(24 * (8 + i))), "v24": 10, "v48": 20} for i in range(4)])
    st.append("Monitor48", [{"yt_id": "yL9", "video_key": "L9", "kind": "long", "published": z(H(50)), "v24": 60, "v48": ""}])
    _views(monkeypatch, {"yL9": 100}); assert BRK.monitor(NOW) == [] and not sent      # RED: 100 views beside a usual of 20 = "your long video is taking off"
    st.update("Monitor48", "yt_id", "yL9", {"v48": ""}); _views(monkeypatch, {"yL9": 2000}); assert [f["key"] for f in BRK.monitor(NOW)] == ["L9"]


def _short(sid, hours, v48=""):
    st = core.store(); y = "y" + sid; up = z(H(hours))
    st.append("Specials", [{"ts": up, "id": sid, "kind": "short", "format": "D", "yt_id": y, "status": "POSTED", "made": up, "title": f"What if {sid}?", "premise": sid}])
    st.append("Ladder", [{"id": sid, "topic": sid, "premise": sid, "title": f"What if {sid}?", "yt_id": y, "format": "D", "posted": up, "state": "POSTED"}])
    if v48 != "": st.append("Monitor48", [{"yt_id": y, "video_key": sid, "kind": "short", "published": up, "v24": v48, "v48": v48}])


def test_the_usual_of_a_winner_is_made_of_tested_shorts_alone(monkeypatch, setting):
    seen = []; real = BRK.short_winner; monkeypatch.setattr(BRK, "short_winner", lambda v, hist: seen.append(sorted(hist)) or real(v, hist))
    for i in range(4): _short(f"U{i}", 24 * (9 + i), 40)
    for i in range(4): _short(f"T{i}", 24 * (20 + i), 1200 + i)
    _short("OLD", 24 * 60, 9000); _short("N", 30); _views(monkeypatch, {"yN": 1600}); BRK.monitor(NOW)
    assert seen == [[1200.0, 1201.0, 1202.0, 1203.0]]                    # RED: the four at 40 views and the rejected film's 9,000 stand in the usual


def test_a_hits_line_is_measured_on_tested_shorts_alone(monkeypatch, setting):
    setting("HIT_VIEWS", "20000"); setting("SHORTS_BREAKOUT_X", "3"); got = []
    monkeypatch.setattr(LAD, "order_followup", lambda key, y, v, base, *a, **k: got.append((key, base)) or {"id": key})
    for i in range(3): _short(f"T{i}", 24 * (20 + i), 5000)
    for i in range(5): _short(f"U{i}", 24 * 16, 100)                      # RED: these five made the usual 100
    _short("HIT", 9); _views(monkeypatch, {"yHIT": 21000}); BRK.monitor(NOW); assert got == [("HIT", 5000.0)]


def test_a_slow_hit_gets_its_follow_up_up_to_its_fourteenth_day(monkeypatch, setting):
    setting("HIT_VIEWS", "20000"); _short("D5", 24 * 5, 900); _short("D20", 24 * 20, 900); asked = []
    monkeypatch.setattr(BRK, "_views", lambda ids: asked.append(sorted(ids)) or {y: 25000 for y in ids})
    BRK.monitor(NOW); q = lambda: [(r["video_key"], r["status"]) for r in core.store().rows(LAD.QUEUE)]
    assert q() == [("D5", "ORDERED")]                                      # RED: only inside 74 hours of publishing; day 20: none
    BRK.monitor(NOW + dt.timedelta(minutes=30)); assert len(q()) == 1 and all("yD20" not in a for a in asked)      # the next tick: none


def test_the_marks_keep_their_window(monkeypatch, setting):
    _short("D5", 24 * 5); _views(monkeypatch, {"yD5": 700}); BRK.monitor(NOW)
    assert not core.store().rows("Snapshots") and not core.store().rows("Monitor48")      # a Short of five days gets no 48-hour mark made of its fifth day


# ------------------------------------------------------------------ row 6: the same rule by the hour
def test_the_hourly_line_never_falls_under_the_floor(setting):
    from whatifs.org import appetite as APP
    st = core.store(); p = {"mult": 5.0, "min_history": 3, "min_views": 2000.0}
    st.append("Episodes", [{"episode_id": f"E{i}", "slot_et": z(H(24 * (3 + i))), "yt_id": f"yE{i}"} for i in range(4)] + [{"episode_id": "ME", "slot_et": z(H(6)), "yt_id": "yME"}])
    st.append("Appetite_Plans", [{"ep": f"E{i}"} for i in range(4)]); st.append("Appetite", [{"ep": f"E{i}", "h": 6, "views": 8} for i in range(3)])
    assert APP.line(p, "ME", 6, st) == 250.0                              # RED: 40, from three films at 8 views
    st.append("Appetite", [{"ep": f"E{i}", "h": 47, "views": 900} for i in range(3)]); st.append("Appetite", [{"ep": "E3", "h": 6, "views": 9000}])
    assert APP.line(p, "ME", 6, st) == 250.0
    for i in range(3): st.update_where("Appetite", {"ep": f"E{i}", "h": 6}, {"views": 400})
    assert APP.line(p, "ME", 6, st) == 2000.0                             # tested films of ours decide above the floor


# ------------------------------------------------------------------ row 9: the early memo and a Short's own memo
def _snaps(y, age_min, views, posted_h, kind="short", last=None):
    st = core.store(); pub = H(posted_h)
    st.append("Snapshots", [{"ts": z(pub + dt.timedelta(minutes=age_min)), "yt_id": y, "video_key": y, "kind": kind, "age_min": age_min, "views": views}])
    if last is not None: st.append("Monitor48", [{"yt_id": y, "video_key": y, "kind": kind, "published": z(pub), "v24": "", "v48": last}])


def test_twelve_views_beside_four_are_no_early_breakout(setting):
    setting("LEARN_LOOP_ON", "TRUE")
    for i in range(6): _snaps(f"p{i}", 180, 4, 24 * (5 + i), last=30)
    _snaps("new", 180, 12, 3); assert LRN.early(core.store(), NOW) == 0    # RED: "3.0 times the usual 4"
    for i in range(6): _snaps(f"t{i}", 180, 100, 24 * (5 + i), last=1500)
    assert LRN.early(core.store(), NOW) == 0; _snaps("new2", 180, 400, 3); assert LRN.early(core.store(), NOW) == 1      # beside tested Shorts at the same age it is heard


def _memo_usual(n, views, y0="q", last=None, days=9):
    st = core.store(); each = {f"{y0}{i}": views for i in range(n)}
    st.append("Monitor48", [{"yt_id": y, "video_key": y, "kind": "short", "published": z(NOW - dt.timedelta(days=days)), "v24": "", "v48": last} for y in each])
    MEM.write({"type": "performance_memo", "from_dept": "D10", "to_depts": ["D14"], "subject": f"48h digest {y0}",
               "body": {"window": "48h", "video": "digest", "metrics": {"metric": "public views", "kind": "short", "n": n, "median": views, "each": each}, "changes": ["the median of the day"]},
               "evidence": [{"source": "Monitor48:digest:48h", "date": "2027-01-10", "type": "own data", "finding": "x"}], "links": {"key": f"d{y0}"}, "dedupe_key": f"d{y0}"}, st, NOW)


def test_the_usual_of_a_window_leaves_out_untested_and_rejected_films(setting):
    setting("LEARN_LOOP_ON", "TRUE"); st = core.store()
    _memo_usual(6, 12, "q", last=12); assert LRN._usual("short", "48h", st)[0] is None      # RED: a usual of 12
    _memo_usual(6, 2000, "t", last=2000); _memo_usual(6, 50000, "old", last=50000, days=60); assert LRN._usual("short", "48h", st) == (2000.0, 6)


def test_an_untested_short_is_never_a_flop_of_its_own(setting, monkeypatch):
    setting("LEARN_LOOP_ON", "TRUE"); _memo_usual(6, 2000, "t", last=2000); st = core.store(); monkeypatch.setattr(BR, "_short_ids", lambda: [])
    st.append("Monitor48", [{"yt_id": y, "video_key": y, "kind": "short", "published": z(H(50)), "v24": "", "v48": v} for y, v in (("small", 90), ("weak", 950), ("big", 9000))])
    LRN.windows(st, NOW); own = {(m.get("links") or {}).get("key") for m in MEM.rows(st)}
    assert "perf|small|48h" not in own and {"perf|weak|48h", "perf|big|48h"} <= own            # RED: 90 views had a memo of its own, "0.0 times the usual"


# ------------------------------------------------------------------ rows 10 and 11: lines and lessons are read from 300 views on
CURVE = [(i / 100, max(0.1, 1.0 - i * 0.005 - (0.3 if i > 50 else 0.0))) for i in range(1, 101)]
LINES = [{"start": 2.0 * i, "end": 2.0 * i + 2, "shot": "kling", "sound": False, "text": f"line {i}", "id": i, "unit": i} for i in range(15)]


def test_a_shorts_lines_are_marked_from_three_hundred_views_on(setting, monkeypatch):
    st = core.store(); st.append("Specials", [{"id": s, "kind": "short", "yt_id": "y" + s, "sec": 30, "line_map": json.dumps(LINES)} for s in ("A", "B")]); taught = []
    monkeypatch.setattr(LRN, "teach", lambda e, curve, d, *a, **k: taught.append(e["yt_id"]) or [])
    for s, v in (("A", 40), ("B", 300)):
        monkeypatch.setattr(MG, "_analytics", lambda y, t, dur=None, end=None, v=v: {"views": v, "curve": CURVE, "sources": {}})
        LRN._short_teach({"yt_id": "y" + s, "video_key": s, "published": z(NOW - dt.timedelta(days=10))}, 7, st, NOW)
    assert taught == ["yB"]                                                # RED: the curve of 40 views told the writer which line lost them


def _learn_long(monkeypatch, views, eps=("EP1",), before=()):
    """manage.learn's own walk over the long videos, with the reading each one gets."""
    st = core.store(); d = {"duration_sec": 600, "beat_map": [[0, "open"], [200, "the turn"]], "strategies": {"title": "plain"}, "playbook": {}}
    st.append("Episodes", [{"episode_id": e, "yt_id": "y" + e, "status": "LIVE", "title": f"What if {e}?", "slot_et": z(NOW - dt.timedelta(days=5)), "draw_json": json.dumps(d)} for e in eps])
    st.append("Analytics", list(before)); st.append("Strategies", [{"dimension": "title", "name": "plain", "status": "ACTIVE", "plays": 0, "score_sum": 0, "score_n": 0}])
    m = {"views": views, "avg_view_pct": 20.0, "avg_view_sec": 100, "ret30": 0.2, "ctr": "", "ctr_kind": "", "rel30": 0.1, "rel_avg": 0.1, "curve": [(i / 100, 1.0 - i * 0.004 - (0.35 if i > 40 else 0)) for i in range(1, 101)]}
    monkeypatch.setattr(MG, "now_utc", lambda: NOW); monkeypatch.setattr(MG, "_shorts_stats", lambda e, t: {}); return dict(m)


def test_a_long_video_teaches_nothing_before_three_hundred_views(setting, monkeypatch):
    read = lambda ep, m, slot=None: dict(zip(("fair", "sc", "score", "diag", "lesson"), MG.long_reading({"episode_id": ep, "title": "What if?", "slot_et": slot or z(NOW - dt.timedelta(days=5))}, m, [])))
    m = _learn_long(monkeypatch, 13); said = read("EP1", m)
    assert said == {"fair": False, "sc": {}, "score": None, "diag": "insufficient data", "lesson": ""}      # RED: "opening: ... held viewers worse than most", from 13 views
    m = _learn_long(monkeypatch, 5000, eps=("EP2",)); said = read("EP2", m)
    assert said["fair"] and said["score"] and said["diag"] == "opening" and said["lesson"].startswith("opening:")
    old = read("EP3", m, "2026-11-13T14:00:00Z"); assert not old["fair"] and not old["lesson"]


def test_the_learning_job_writes_no_lesson_and_no_credit_from_thirteen_views(setting, monkeypatch):
    st = core.store(); got = {}
    for ep, v in (("EP1", 13), ("EP2", 5000)): got[ep] = _learn_long(monkeypatch, v, eps=(ep,))
    monkeypatch.setattr(MG, "_analytics", lambda y, t, dur=None, end=None: dict(got[y[1:]]))
    marks = []; monkeypatch.setattr(LRN, "teach", lambda e, *a, **k: marks.append(e["episode_id"]) or [])
    monkeypatch.setattr(MG, "pkg_rescue", lambda now=None: []); MG.learn()
    assert {r["episode_id"]: r["diagnosis"] for r in st.rows("Analytics")} == {"EP1": "insufficient data", "EP2": "opening"}      # its numbers are kept, nothing is concluded
    ls = [r["evidence"] for r in st.rows("Lessons")]; assert ls and all(e.startswith("EP2") for e in ls) and marks == ["EP2"]            # RED: two lessons and line marks from 13 views
    assert [int(float(r["score_n"])) for r in st.rows("Strategies")][0] == 1                                                            # one credit: the tested film's


def test_the_usual_of_a_long_video_is_made_of_tested_films(setting, monkeypatch):
    st = core.store(); m = _learn_long(monkeypatch, 5000); rows = [{"episode_id": f"P{i}", "yt_id": f"yP{i}", "views": 13, "avg_view_pct": 90, "ret30": 0.9, "data_note": "ok"} for i in range(6)]
    st.append("Episodes", [{"episode_id": f"P{i}", "yt_id": f"yP{i}", "slot_et": "2026-11-13T14:00:00Z", "status": "LIVE"} for i in range(6)]); st.append("Analytics", rows)
    assert MG.long_history(st) == []                                                                                                    # RED: six films of 13 views were the usual


def test_the_four_lessons_of_november_are_not_served(setting):
    st = core.store(); st.append("Lessons", [{"ts": "2026-11-13T10:00:00Z", "lesson": "holding: 'X' lost 40 % of viewers, 230800.0x its usual drop", "evidence": "EP1 retention curve", "applies_to": "holding"},
                                             {"ts": "2026-11-13T10:00:00Z", "lesson": "opening: 'X' held worse", "evidence": "EP1 vs channel medians", "applies_to": "opening"},
                                             {"ts": "", "lesson": "a rule he typed", "evidence": "", "applies_to": ""},
                                             {"ts": "2027-01-10T10:00:00Z", "lesson": "holding: 'Y' lost 9 %", "evidence": "EP9 retention curve", "applies_to": "holding"}])
    said = GR.lessons_for("writer") + GR.lessons_for("showrunner"); assert "230800" not in said and "held worse" not in said and "'Y' lost 9" in said and "a rule he typed" in said      # RED: served


# ------------------------------------------------------------------ rows 17 to 20
def test_a_long_videos_pace_is_compared_with_tested_films_alone(setting, monkeypatch):
    from whatifs import publish as PUB
    setting("PKG_RESCUE_ENGAGED_ON", "FALSE"); setting("ANTI_MYTH_ON", "TRUE"); setting("PKG_DIP_GUARD_ON", "FALSE"); st = core.store(); pk = lambda v, a: json.dumps({"action": "kept: on pace", "views": v, "src": "views", "age_h": a, "pace": v / a})
    for i in range(6): st.append("Episodes", [{"episode_id": f"E{i}", "yt_id": f"yE{i}", "status": "LIVE", "slot_et": z(H(24 * (9 + i))), "pkg_check": pk(20, 170), "title": "t"}])
    st.append("Episodes", [{"episode_id": "ME", "yt_id": "yME", "status": "LIVE", "slot_et": z(H(170)), "pkg_check": "", "title": "t"}]); monkeypatch.setattr(PUB, "yt_views", lambda y: 5)
    monkeypatch.setattr(MG, "_swap", lambda *a: "swapped: test"); got = dict(MG.pkg_rescue(NOW)); assert got["ME"].startswith("kept: only 0 earlier videos measured")      # RED: swapped, 5 views beside a usual of 20


def test_the_posting_hour_is_not_learned_from_a_handful(setting):
    st = core.store(); rows = lambda n, v, days: [{"yt_id": f"h{n}{i}", "video_key": f"h{n}{i}", "kind": "long", "published": z(NOW - dt.timedelta(days=days + i)), "v24": v, "v48": v} for i in range(4)]
    st.append("Monitor48", rows("a", 12, 5)); assert MG._hour_rows(0) == []                          # RED: twelve views on a first day taught the hour
    st.append("Monitor48", rows("b", 2000, 10) + rows("c", 2000, 15) + rows("old", 9000, 60))
    assert sorted(r["v24"] for r in MG._hour_rows(0)) == [12.0] * 4 + [2000.0] * 8      # asked of them together: the weak ones stay in the comparison, the rejected films never


def test_his_topic_is_proven_by_a_tested_film_alone(setting):
    from whatifs import owner_brief as OB
    st = core.store(); setting("OWNER_TASTE_PROVEN", json.dumps([{"premise": "an old pick", "ratio": 1.2}]))
    for i, v in enumerate((10, 12, 14, 15)):
        st.append("Episodes", [{"episode_id": f"E{i}", "yt_id": f"yE{i}", "status": "LIVE", "slot_et": z(NOW - dt.timedelta(days=9))}]); st.append("Analytics", [{"episode_id": f"E{i}", "yt_id": f"yE{i}", "views": v}])
    st.append("Owner_Briefs", [{"id": "B1", "status": "USED", "episode_id": "E3", "premise": "his moon", "outcome_json": ""}])
    OB.learn(NOW); assert "his moon" not in core.S("OWNER_TASTE_PROVEN") and OB.taste_block() == ""      # RED: "PROVEN PICKS (measured)" from 15 views; the old pick carries no day
    for i, v in enumerate((3000, 3100, 3200, 9000)):
        st.append("Episodes", [{"episode_id": f"F{i}", "yt_id": f"yF{i}", "status": "LIVE", "slot_et": z(NOW - dt.timedelta(days=9))}]); st.append("Analytics", [{"episode_id": f"F{i}", "yt_id": f"yF{i}", "views": v}])
    st.append("Owner_Briefs", [{"id": "B2", "status": "USED", "episode_id": "F3", "premise": "his sea", "outcome_json": ""}]); OB.learn(NOW); assert "his sea" in OB.taste_block() and "an old pick" not in OB.taste_block()


def test_a_hundred_views_a_day_are_not_called_a_push_before_youtube_tested_it(setting):
    say = lambda days, covered, public: LIFE.tested_words("short", "growing", "Still growing: pushed on day 1 (best day 120 views)", days, public, H(24 * 9), NOW)
    assert say([[0, 120, 1], [1, 60, 1]], 5, 200) == ("growing", "Not tested by YouTube yet (200 views)")      # RED: "Still growing: pushed on day 1"
    assert say([[0, 900, 1], [1, 700, 1]], 5, 1600)[1].startswith("Still growing") and LIFE.tested_words("long", "none", "x", [], 5, H(300), NOW) == ("none", "x")


def test_the_resting_readers_ask_it_too(setting):
    from whatifs import pilots as PIL, shortslab as LAB, specials as SP
    st = core.store(); up = z(NOW - dt.timedelta(days=9))
    st.append("Specials", [{"id": f"s{i}", "kind": "birthday", "format": "backstory", "views_7d": v, "ts": up} for i, v in enumerate((12, 40, 5000))]); assert SP._format_scores() == {"backstory": 5000.0}      # RED: 40
    assert LAB.winners([("a", H(48), "t"), ("b", H(48), "t"), ("c", H(48), "t")], {"a": 5, "b": 9, "c": 30}) == []                      # RED: c is "this week's winning Short" at 30 views
    assert [s[0] for s in LAB.winners([("a", H(72), "t"), ("b", H(72), "t"), ("c", H(72), "t")], {"a": 1000, "b": 1100, "c": 4000})] == ["c"]
    assert PIL.bonus_of(30, [10.0, 10.0, 10.0]) == 0.0 and PIL.bonus_of(9000, [3000.0, 3000.0, 3000.0]) > 0                               # RED: a pilot of 30 views lifted its premise


def test_a_country_is_not_said_to_dominate_a_handful_of_views(setting, monkeypatch):
    from whatifs import community as COM
    sent = []; monkeypatch.setattr(COM.NT, "mail", lambda *a, **k: sent.append(a[1])); setting("REGION_DOMINANCE_SHARE", "0.5")
    core.store().append("Experiments", [{"episode_id": "E1"}]); ask = lambda v: COM.experiment_results("E1", "yE1", core.now_utc() - dt.timedelta(days=8), {"views": v, "countries": {"IN": 0.9}})
    ask(10); assert sent == []; ask(5000); assert len(sent) == 1                                                                         # RED: "One region dominates", from ten views


# ------------------------------------------------------------------ H11: a second winner in one month
def test_a_second_winner_of_the_month_adds_its_figure(monkeypatch, setting):
    from whatifs import notify as NT
    sent = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append(text))
    for s in ("W1", "W2"): _short(s, 30)
    LAD.order_followup("W1", "yW1", 21000.0, None, 9, NOW - dt.timedelta(days=5)); LAD.order_followup("W2", "yW2", 25000.0, None, 9, NOW)
    assert "this month" not in sent[0] and "the 2nd winner of this month" in sent[1]                                                    # RED: nothing said it


def test_two_films_nobody_was_shown_make_no_pair_for_the_cards_replay(setting):
    """Row 20: the blind jury's card is measured on what the audience preferred. Between two films YouTube never tested it preferred nothing."""
    from whatifs.org import craftbook as CARDS
    from tests.test_v12_craftbook_f309 import _vid, T0
    setting("JUDGE_FROM", "2026-01-01T00:00:00Z")                                              # its films are of October
    for i in range(2): _vid(i, 0.02 + 0.03 * i, good=i == 1)
    st = core.store(); row = {"kind": "long", "metric": "ctr"}; aired = lambda: [y for _, y, _, _ in CARDS._aired("title", row, st, T0)]
    assert aired() == ["Y0", "Y1"]
    for y in ("Y0", "Y1"): st.update("Monitor48", "yt_id", y, {"v48": 40})
    assert aired() == []                                                                       # RED: a pair of two films of 40 views each
