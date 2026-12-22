"""Other channels' numbers are kept at most 30 days (YouTube Developer Policies III.E.4): the daily purge of Demand_Signals and Small_Watch, and what a
new weekly backup zip leaves out. No keys, no network."""
import csv
import datetime as dt
import io
import json
import os
import zipfile

from whatifs import caretaker as CT, cli as CLI, core, craft as CR, enforce as EN, smallwatch as SW

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
THEIRS_D = ("video_id", "title", "channel", "views", "channel_median", "multiple", "published")
THEIRS_W = ("channel", "channel_id", "video_id", "title", "length_s", "age_d", "views", "usual", "multiple", "published")


def ago(days):
    return core.iso(NOW - dt.timedelta(days=days))


def demand(vid, ts):
    return {"ts": ts, "video_id": vid, "title": f"title {vid}", "channel": "@other", "views": 900, "channel_median": 100, "multiple": 9, "published": ago(30), "used": ""}


def watch(i, ts, **kw):
    return dict({"id": f"SW{i}", "ts": ts, "ring": "small", "channel": "@other", "channel_id": "UCx", "video_id": f"w{i}", "title": "t", "length_s": 33, "age_d": 2,
                 "views": 900, "usual": 100, "multiple": 9, "published": ts, "mark": "can do now"}, **kw)


def test_every_demand_row_three_weeks_old_loses_theirs_whoever_wrote_it():
    st = core.store()
    st.append("Demand_Signals", [demand("old1", ago(34)), demand("old2", ago(34)), demand("young", ago(20)), demand("nodate", "x")])
    SW.purge(st, NOW)
    rows = st.rows("Demand_Signals")
    assert len(rows) == 4                                                         # the rows stay: ts and used are ours
    for r in (rows[0], rows[1], rows[3]):
        assert [r[k] for k in THEIRS_D] == [""] * len(THEIRS_D), r
    assert rows[0]["ts"] == ago(34) and rows[2]["video_id"] == "young" and rows[2]["multiple"] == "9"


def test_a_watch_row_keeps_no_figure_of_theirs_also_when_it_was_stamped_before():
    st = core.store()
    st.append(SW.TAB, [watch(1, ago(22)), watch(2, ago(40), purged=ago(19), channel="", channel_id="", video_id="", title="", views="", usual="", published=""), watch(3, ago(5))])
    assert SW.purge(st, NOW) == 2
    a, b, c = st.rows(SW.TAB)
    for r in (a, b):
        assert [r[k] for k in THEIRS_W] == [""] * len(THEIRS_W) and r["purged"] and r["ring"] == "small" and r["mark"] == "can do now", r
    assert c["multiple"] == "9" and not c["purged"] and SW.purge(st, NOW) == 0


def test_the_idea_gate_still_counts_the_outliers_it_collected(setting):
    setting("IDEA_MIN_SIGNALS", "2")
    core.store().append("Demand_Signals", [demand("a", ago(34)), demand("b", ago(34))])
    assert EN.demand_data_exists()
    SW.purge(core.store(), NOW)
    assert EN.demand_data_exists()                                               # the gate does not switch itself off when the figures go


def test_an_emptied_video_the_search_still_returns_is_filed_once_more_with_fresh_figures():
    st = core.store()
    st.append("Demand_Signals", [demand("v1", ago(22))])
    SW.purge(st, NOW)
    found = [{"video_id": "v1", "title": "t", "channel": "c", "views": 5000, "multiple": 50}]
    assert CR.file_demand(found) == 1 and CR.file_demand(found) == 0


def test_the_learning_run_purges_while_paused_and_with_the_watch_off(setting, monkeypatch):
    from whatifs import observatory as OBS
    from whatifs.org import board as BRD, rnd as RND, runner as ORG
    setting("PAUSED", "TRUE"); setting("SMALL_WATCH_ON", "FALSE")
    monkeypatch.setattr(ORG, "work", lambda *a, **k: None); monkeypatch.setattr(RND, "deep_due", lambda: False)
    monkeypatch.setattr(OBS, "due", lambda: False); monkeypatch.setattr(BRD, "due", lambda: False)
    core.store().append("Demand_Signals", [demand("old1", "2026-11-09T06:00:00Z")])
    CLI.research_round()
    assert core.store().rows("Demand_Signals")[0]["video_id"] == ""


LEFT_OUT = ("Demand_Signals", "Small_Watch", "Obs_Pairs", "Outlier_Lab", "Trend_Brief", "Technique_Library", "Research_Brief", "Teach")


def test_a_new_backup_zip_holds_no_other_channels_numbers_titles_or_ids(tmp_path, monkeypatch):
    monkeypatch.setenv("WI_WORK", str(tmp_path))
    st = core.store()
    for tab in LEFT_OUT:
        st.append(tab, [{core.TABS[tab][0]: "other-channel"}])
    st.append("Premise_Bench", [{"bench_id": "B1", "premise": "our premise", "demand_json": json.dumps({"video_id": "vidX", "multiple": 9, "channel_median": 100, "search_score": 0.5})},
                                {"bench_id": "B2", "premise": "a viewer's", "demand_json": json.dumps({"comment_id": "c1"})}])
    st.append("Research_Agenda", [{"id": "R1", "source": "outlier", "ref": "vidX", "question": "their title"}, {"id": "R2", "source": "owner", "question": "ours"}])
    st.append("Episodes", [{"episode_id": "EP1", "title": "our own video"}])
    z = zipfile.ZipFile(os.path.join(str(tmp_path), CT.backup(NOW)))
    read = lambda tab: list(csv.DictReader(io.StringIO(z.read(f"{tab}.csv").decode("utf-8"))))
    for tab in LEFT_OUT:
        assert tab in CT.BACKUP_LEFT_OUT and f"{tab}.csv" not in z.namelist(), tab
    assert [(r["premise"], r["demand_json"]) for r in read("Premise_Bench")] == [("our premise", ""), ("a viewer's", '{"comment_id": "c1"}')]
    assert [r["id"] for r in read("Research_Agenda")] == ["R2"]
    assert read("Episodes")[0]["title"] == "our own video" and "Settings.csv" in z.namelist()
    assert st.rows("Premise_Bench")[0]["demand_json"].startswith('{"video_id"')          # the Sheet itself is not touched by the backup
