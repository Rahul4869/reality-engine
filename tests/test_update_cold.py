"""UPDATE 1 U5 (13 Dec 2026): COLD START - the newest 3 Shorts the pipeline made each under COLD_VIEWS_48H public views at their 48-hour reading:
the next Shorts take the small channels' hits as topics and rotate the title form and the opening; he is told once (WhatsApp and the dashboard, at
most once in 7 days) in plain words with one hand check; it ends by itself when a Short passes the line. No tap."""
import datetime as dt

from whatifs import core, notify as NT, shorts2 as SH
from whatifs import premise as PRM
from whatifs import coldstart as R

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
WORDS = ("Your last 3 Shorts each got under 100 views in their first 48 hours: YouTube has shown them to almost nobody yet. How long viewers stay is not "
         "readable yet, so the topic is changed first: the next Shorts take their topics from what wins on small what-if channels now. One check by hand: in YouTube "
         "Studio, open Content and see if any of them shows a restriction; this ends by itself when a Short passes 100 views.")      # 13 Dec ruling: it says which of the three it found


def shorts(*v48, extra=()):
    st = core.store()
    st.append("Specials", [{"id": f"SH{i}", "kind": "short", "format": "A", "title": f"t{i}", "made": core.iso(NOW)} for i in range(len(v48))] + list(extra))
    st.append("Monitor48", [{"yt_id": f"y{i}", "video_key": f"SH{i}", "kind": "short", "published": f"2026-12-1{i}T10:00:00Z", "v24": "", "v48": v} for i, v in enumerate(v48)])


def cold(setting):
    setting("COLD_VIEWS_48H", "100")


def test_three_newest_shorts_under_the_line_at_48_hours_turn_cold_start_on(setting):
    cold(setting); shorts(500, 12, 30, 99)
    c = R.cold_start(); assert c["on"] and c["views"] == [12.0, 30.0, 99.0] and c["ids"] == ["SH1", "SH2", "SH3"], c


def test_one_short_at_the_line_ends_it_and_fewer_than_three_never_start_it(setting):
    cold(setting); shorts(12, 30, 100)
    assert not R.cold_start()["on"]
    core._store = core.LocalStore(core._store.path); core._store.d = {t: [] for t in core.TABS}; core._store.save(); core._settings_cache = None; cold(setting)
    shorts(12, 30); assert not R.cold_start()["on"]


def test_a_channel_video_that_the_pipeline_did_not_make_never_counts(setting):
    cold(setting); shorts(12, 30, 40)
    core.store().append("Monitor48", [{"yt_id": "yx", "video_key": "NOTOURS", "kind": "short", "published": "2026-12-19T10:00:00Z", "v48": 5000}])
    assert R.cold_start()["on"]


def test_the_cell_at_zero_switches_it_off(setting):
    setting("COLD_VIEWS_48H", "0"); shorts(1, 2, 3); assert not R.cold_start()["on"]


def test_he_is_told_once_in_plain_words_with_one_hand_check_and_no_tap_at_most_once_in_7_days(setting, monkeypatch):
    cold(setting); shorts(12, 30, 40)
    monkeypatch.setattr(R, "cold_hits", lambda now=None: [{"video_id": "h1"}])
    aid = R.cold_tell(NOW)
    rows = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "cold_start"]
    assert aid and len(rows) == 1 and rows[0]["text"] == WORDS and rows[0].get("tier") == "now" and rows[0].get("buttons") in ("", "[]", None), rows
    assert NT.klass("cold_start") == NT.INFORM and core.S("COLD_TOLD_AT")
    assert R.cold_tell(NOW + dt.timedelta(days=6)) == "" and R.cold_tell(NOW + dt.timedelta(days=7, hours=1))      # once in 7 days


def test_paused_he_is_not_told_and_the_row_leaves_by_itself_when_a_short_passes_the_line(setting, monkeypatch):
    cold(setting); shorts(12, 30, 40); setting("PAUSED", "TRUE")
    assert R.cold_tell(NOW) == "" and not [r for r in NT.open_rows() if r.get("kind") == "cold_start"]
    setting("PAUSED", "FALSE"); assert R.cold_tell(NOW)
    core.store().append("Specials", [{"id": "SH9", "kind": "short", "format": "A", "made": core.iso(NOW)}])
    core.store().append("Monitor48", [{"yt_id": "y9", "video_key": "SH9", "kind": "short", "published": "2026-12-19T10:00:00Z", "v48": 250}])
    assert R.cold_tell(NOW) == "" and not [r for r in NT.open_rows() if r.get("kind") == "cold_start"]


def test_the_message_fits_his_phone_whole():
    for hits in ([{"video_id": "h"}], []):
        for why in R.WHYS:
            for read in (True, False):
                t = R.cold_text(100, hits, why, read); ss = NT.sentences(t)
                assert len(ss) == 3 and all(len(s) <= 160 for s in ss), [len(s) for s in ss]


def test_in_cold_start_the_next_topic_answers_a_small_channels_hit(setting, monkeypatch):
    bench = [{"bench_id": "B1", "premise": "What if the Moon fell", "demand_json": ""},
             {"bench_id": "B2", "premise": "What if your bath boiled", "demand_json": '{"video_id": "h1", "multiple": 6}'}]
    monkeypatch.setattr(PRM, "bench_rows", lambda mark_stale=False: [dict(b) for b in bench])
    monkeypatch.setattr(SH, "_cold", lambda: "")
    assert SH.pick_topic(fmt="A")["bench_id"] == "B1"
    monkeypatch.setattr(R, "cold_hits", lambda now=None: [{"video_id": "h1"}])
    for why in ("opening", "pace"): monkeypatch.setattr(SH, "_cold", lambda w=why: w); assert SH.pick_topic(fmt="A")["bench_id"] == "B1"      # only the TOPIC reading changes the topic
    monkeypatch.setattr(SH, "_cold", lambda: "topic"); assert SH.pick_topic(fmt="A")["bench_id"] == "B2"


def test_the_cold_start_reads_why_before_it_changes_anything(setting, monkeypatch):
    from whatifs import publish as PUB, formats as FMT, shortab as AB
    from whatifs.org import shortseat as SEAT
    cold(setting); setting("COLD_VIEWS_48H", "900"); shorts(95, 110, 120); setting("WINNER_ENGAGED_MIN", "0.60")      # G3: today's line, and 325 views together - under 300 no share is a reason (tests/test_tiny_numbers.py)
    setting("WINNER_APV_MIN", "70"); setting("WINNER_APV_MIN_C", "50")
    c = R.cold_start(); assert c["on"] and len(c["yts"]) == 3
    assert R.cold_why(c)[0] == "topic"                                                                   # offline nothing is readable: the topic is changed first
    for got, why in (((0.4, 80.0), "opening"), ((0.7, 50.0), "pace"), ((0.7, 85.0), "topic")):
        monkeypatch.setattr(PUB, "yt_retention", lambda vid, s, g=got: g); assert R.cold_why(c)[0] == why, (got, why)
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: (0.7, 50.0)); R.cold_tell(NOW)
    assert core.S("COLD_WHY") == "pace" and R.mode() == "pace" and SH._cold() == "pace"
    rows = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "cold_start"]; assert "leave before the end" in rows[0]["text"], rows
    setting("SHORT_WPS", "3.0"); setting("SHORT_VIEW_S", "1.8"); assert SEAT._wps() == 3.1                  # PACE: tighter words ... (JOB 56: capped at 3.1, was 3.2)
    out = AB.views([{"i": 0, "start": 0.0, "end": 2.0, "type": "still", "src": "picture", "move": "orbit"}]); assert len(out) == 2 and out[0]["end"] == 1.0      # ... and a view every 1.5 s
    setting("COLD_WHY", "opening"); assert SEAT._wps() == 3.0 and len(AB.views([{"i": 0, "start": 0.0, "end": 2.0, "type": "still", "src": "picture", "move": "orbit"}])) == 1
    core.store().append("Specials", [{"id": "SH9", "kind": "short", "format": "A", "made": core.iso(NOW)}])
    core.store().append("Monitor48", [{"yt_id": "y9", "video_key": "SH9", "kind": "short", "published": "2026-12-19T10:00:00Z", "v48": 950}])
    R.cold_tell(NOW); assert core.S("COLD_WHY") == "" and R.mode() == ""                                  # it ends by itself, and so does its reading


def test_in_cold_start_the_opening_and_the_title_form_change_from_the_newest_shorts(setting, monkeypatch):
    setting("SHORT_OPENINGS_2_ON", "TRUE"); setting("SHORT_TITLE_ARMS", "question|statement")
    hist = [{"format": "A", "hook": "eyes_move"}, {"format": "B", "hook": "you_pov"}]
    assert SH.hook_for("A", hist, "EP1", cold=True)["level"] != "eyes_move"
    core.store().append("Specials", [{"id": "S1", "kind": "short", "format": "A", "title": "Your bath is boiling", "made": core.iso(NOW)}])
    assert SH.title_form("A", "EP2", cold=True) == "question"
    core.store().append("Specials", [{"id": "S2", "kind": "short", "format": "C", "title": "What if your bath boiled?", "made": core.iso(NOW)}])
    assert SH.title_form("C", "EP3", cold=True) == "statement" and SH.title_form("B", "EP4", cold=True) == ""


def test_cold_start_asks_the_bench_once_a_week_for_premises_that_answer_a_hit(setting, monkeypatch):
    monkeypatch.setattr(PRM, "_cold_fresh", lambda: {"h1"})
    have = [{"demand_json": '{"video_id": "zz"}'}]
    assert PRM._cold_owed(have)
    setting("COLD_REFILL_AT", core.iso(core.now_utc() - dt.timedelta(days=2))); assert not PRM._cold_owed(have)
    setting("COLD_REFILL_AT", ""); assert not PRM._cold_owed([{"demand_json": '{"video_id": "h1"}'}])      # a READY premise already answers it
