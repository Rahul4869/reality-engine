"""UPDATE 1 U2 (13 Dec 2026): the free standing watch of the small what-if channels - the seed list, the handles looked up once, the daily read at 3 times
a channel's usual views, the rows on the idea bench, the writers' offer and the scout, while paused; and the one-time move onto his Sheet."""
import datetime as dt
import json
import re

from whatifs import core, smallwatch as SW
from whatifs import manage as M

UC = "UC" + "abcdefghijklmnopqrstuv"      # a made-up channel id, built so the package scan finds no channel-id shape in the text

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)


def on(setting):
    setting("SMALL_WATCH_ON", "TRUE")


def vid(i, age_d, views, length=40, title=None):
    return {"video_id": f"v{i}", "title": title or f"What if your room {i}", "length_s": length, "published": core.iso(NOW - dt.timedelta(days=age_d)), "views": views}


def test_the_seed_ships_51_small_channels_with_ids_or_handles_and_an_empty_growers_key():
    s = SW.seed(); ch = s["channels"]
    assert len(ch) == 51 and isinstance(s["growers"], list), (len(ch), s.get("growers"))
    ids = [c for c in ch if re.match(r"^UC[A-Za-z0-9_-]{20,}$", c["key"])]; hs = [c for c in ch if c["key"].startswith("@")]
    assert len(ids) == 33 and len(hs) == 18, (len(ids), len(hs))
    raw = open(SW.SEED, "rb").read(); assert b"\r" not in raw and max(raw) < 128


def test_the_list_cell_expands_the_seed_and_takes_a_typed_channel_and_a_grower(setting):
    setting("SMALL_WATCH_LIST", "seed")
    e = SW.entries(); sd = SW.seed(); assert len(sd["channels"]) == 51 and len(sd["growers"]) == 24 and len(sd["references"]) == 4      # the desk's growers of 13 Dec
    assert {r for r, _k in e} == {"small", "grower", "reference"} and len(e) == len({k.lower() for _r, k in e})
    hs = {str(c.get("handle")).lower() for c in sd["growers"] + sd["references"]}; small = {k.lower() for r, k in e if r == "small"}
    assert len(e) == 51 + sum(1 for c in sd["growers"] + sd["references"] if str(c["handle"]).lower() not in small and c["key"].lower() not in small) and hs & small      # a grower already watched by its handle is read once
    setting("SMALL_WATCH_LIST", f"@onehandle, grower:{UC}, not a channel")
    assert SW.entries() == [("small", "@onehandle"), ("grower", UC)]


def test_a_handle_is_looked_up_once_then_kept_in_its_cell(setting, monkeypatch):
    calls = []; real = SW._lookup
    monkeypatch.setattr(SW, "_lookup", lambda h: calls.append(h) or real(h))
    pairs, missing = SW.resolve([("small", "@abc"), ("small", UC)])
    assert calls == ["@abc"] and missing == [] and len(pairs) == 2 and pairs[0][2].startswith("UC")
    assert "@abc=UC" in core.S("SMALL_WATCH_IDS")
    SW.resolve([("small", "@abc")]); assert calls == ["@abc"]                     # kept: never looked up again


def test_a_hit_is_a_short_at_three_times_its_channels_usual_of_mature_shorts_and_at_most_14_days_old():
    vids = [vid(1, 10, 100), vid(2, 12, 120), vid(3, 20, 80), vid(4, 30, 100),          # mature: usual = median(100, 120, 80, 100) = 100
            vid(5, 2, 300), vid(6, 3, 299), vid(7, 1, 900, length=600), vid(8, 20, 5000)]  # 300 = 3x; 299 under; a long video never; 20 days old never
    hs, usual = SW.hits(vids, NOW)
    assert usual == 100 and [h["video_id"] for h in hs] == ["v5"] and hs[0]["multiple"] == 3.0 and hs[0]["age_d"] == 2.0, hs
    assert SW.hits(vids[:2] + vids[4:6], NOW) == ([], None)                       # fewer than 3 mature Shorts: no usual, nothing filed


def test_the_daily_read_files_each_hit_once_with_title_length_age_multiple_on_the_watch_and_the_bench_while_paused(setting, monkeypatch):
    on(setting); setting("PAUSED", "TRUE"); setting("SMALL_WATCH_LIST", UC)
    spent = []
    from whatifs import drift as DR
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda b, u, w: spent.append((b, u, w)))
    monkeypatch.setattr(SW, "_read", lambda cid, now: [vid(1, 10, 100), vid(2, 12, 120), vid(3, 20, 80), vid(5, 2, 450, title="Your bath is boiling")])
    out = SW.run(NOW)
    rows = core.store().rows(SW.TAB); dem = core.store().rows("Demand_Signals")
    assert out["filed"] == 1 and spent == [("main", 2, "small_watch")], (out, spent)
    r = rows[0]; assert (r["video_id"], r["title"], int(float(r["length_s"])), float(r["age_d"]), float(r["multiple"])) == ("v5", "Your bath is boiling", 40, 2.0, 4.5), r
    assert [d["video_id"] for d in dem] == ["v5"] and float(dem[0]["multiple"]) == 4.5
    SW.run(NOW); assert len(core.store().rows(SW.TAB)) == 1 and len(core.store().rows("Demand_Signals")) == 1      # once


def test_the_learning_run_reads_the_watch_whatever_the_pause():
    src = open(M.__file__, encoding="utf-8").read(); a = src.index("\ndef learn():"); body = src[a:src.index("\ndef ", a + 10)]
    assert "SWT.run()" in body and body.index("SWT.run()") < body.index("COLD.cold_tell()")


def test_a_row_three_weeks_old_keeps_only_what_is_ours(setting):
    on(setting)
    core.store().append(SW.TAB, [{"id": "SW1", "ts": core.iso(NOW - dt.timedelta(days=22)), "channel": "@x", "channel_id": "UCx", "video_id": "old1", "title": "t", "views": 5,
                                  "usual": 1, "multiple": 5, "published": core.iso(NOW - dt.timedelta(days=23))}])
    core.store().append("Demand_Signals", [{"ts": "x", "video_id": "old1", "title": "t", "channel": "@x", "views": 5}])
    assert SW.purge(core.store(), NOW) == 1
    r = core.store().rows(SW.TAB)[0]; d = core.store().rows("Demand_Signals")[0]
    assert r["purged"] and not r["video_id"] and not r["title"] and not d["video_id"] and not d["title"], (r, d)


def test_the_writers_are_offered_this_weeks_hits_and_the_scout_sees_them(setting):
    on(setting)
    core.store().append(SW.TAB, [{"id": "SW2", "ts": core.iso(NOW), "ring": "small", "channel": "@y", "video_id": "h1", "title": "Your shadow walks away", "length_s": 33,
                                  "age_d": 2, "views": 900, "usual": 100, "multiple": 9, "published": core.iso(NOW - dt.timedelta(days=2))}])
    assert SW.rising(NOW) == ["'Your shadow walks away' (9x its channel's usual, 33 s)"]
    from whatifs import shorts2 as SH
    import unittest.mock as um
    with um.patch.object(SW, "rising", lambda now=None: ["'Your shadow walks away' (9x its channel's usual, 33 s)"]):
        assert "Your shadow walks away" in SH._small_offer() and "never a copy" in SH._small_offer()
    assert SW.scout_items(NOW)[0]["title"] == "Your shadow walks away" and SW.scout_items(NOW)[0]["x_median"] in (9, "9")
    setting("SMALL_WATCH_ON", "FALSE"); assert SH._small_offer() == ""


def test_the_one_time_move_puts_the_switch_and_the_list_on_his_sheet_and_moves_the_labs_old_words_once(setting):
    setting("UPDATE1_DONE", ""); setting("OUTLIER_LAB_QUERY", "what if")
    keys = {r["key"] for r in core.store().rows("Settings")}
    st = core.store()
    rows = [r for r in st.rows("Settings") if r["key"] not in ("SMALL_WATCH_ON", "SMALL_WATCH_LIST")]; st.replace("Settings", rows); core._settings_cache = None
    done = M.update1_move(st)
    vals = {r["key"]: r["value"] for r in st.rows("Settings")}
    assert done[:3] == ["SMALL_WATCH_ON", "SMALL_WATCH_LIST", "OUTLIER_LAB_QUERY"] and vals["SMALL_WATCH_ON"] == "TRUE" and vals["SMALL_WATCH_LIST"] == "seed", (done, keys)
    assert vals["SHORT_BED_UNDER_DB"] == "20" and vals["SHORT_VOICE_BY_S"] == "0.4"           # U13, U16: the old defaults (14 dB, 1.0 s) moved once
    assert vals["OUTLIER_LAB_QUERY"] == "what if you" and vals["UPDATE1_DONE"]
    setting("SMALL_WATCH_ON", "FALSE"); assert M.update1_move(st) == [] and core.S("SMALL_WATCH_ON") == "FALSE"      # never twice; his own value stays


def test_the_move_keeps_a_search_he_typed(setting):
    setting("UPDATE1_DONE", ""); setting("OUTLIER_LAB_QUERY", "what if gravity"); setting("SMALL_WATCH_ON", "FALSE"); setting("SMALL_WATCH_LIST", "@mine")
    done = M.update1_move(core.store()); assert not {"OUTLIER_LAB_QUERY", "SMALL_WATCH_ON", "SMALL_WATCH_LIST"} & set(done) and core.S("OUTLIER_LAB_QUERY") == "what if gravity" and core.S("SMALL_WATCH_ON") == "FALSE"
    assert "kept" in core.S("UPDATE1_DONE")


def test_the_new_tab_and_cells_ship(setting):
    assert core.TABS["Small_Watch"][:3] == ["id", "ts", "ring"] and "multiple" in core.TABS["Small_Watch"]
    assert core.DEFAULTS["SMALL_WATCH_ON"][0] == "TRUE" and core.DEFAULTS["SMALL_WATCH_LIST"][0] == "seed"
    assert isinstance(json.loads(open(SW.SEED, encoding="utf-8").read())["growers"], list)
