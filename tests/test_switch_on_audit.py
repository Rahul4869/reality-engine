"""Offline state plants for the publishing and money audit."""
import datetime as dt
import json
from types import SimpleNamespace

import pytest

from whatifs import comicfilm as CF, comicwrite as CW, core
from whatifs import governor as G, joinfilm as JF, launch as LA, models as M
from whatifs import outbook as OB, publicdoor as DOOR, publish as PUB, release as REL
from whatifs import scenecut as SC, setfilm as SF, setplan as SPL, spinoff as SPO, storyshort as ST


NOW = dt.datetime(2026, 12, 27, 18, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


class Killed(BaseException):
    pass


@pytest.mark.parametrize("remaining, rate", [(60, 100), (100, 130)], ids=["other-job", "new-rupee-price"])
def test_grouped_batch_rechecks_total_at_send(monkeypatch, setting, remaining, rate):
    setting("USD_INR", "100")
    left = {"inr": 100}
    monkeypatch.setattr(G, "remaining_inr", lambda: left["inr"])
    reqs = [{"key": f"{M.LATER}SC|shot|{i}", "episode": "SC", "role": "story_writer",
             "fam": "sonnet", "mid": "sonnet", "body": {}, "headers": {}, "usd": 0.4}
            for i in range(2)]
    assert all(G.fits(q["usd"] * 100) for q in reqs)
    left["inr"] = remaining
    setting("USD_INR", str(rate))
    billed = []

    def seller(*args, **kwargs):
        billed.append(sum(q["usd"] for q in reqs) * rate)
        return SimpleNamespace(status_code=200, json=lambda: {"id": "accepted"})

    monkeypatch.setattr(M.requests, "post", seller)
    try:
        M.later_send(reqs)
    except G.NoRoom:
        pass
    assert billed == [], f"seller accepted Rs {sum(billed):g} with Rs {remaining} left"


def test_killed_settlement_still_counts_order_on_restart(monkeypatch):
    st = core.store()
    st.append(OB.TAB, [{"cid": "order-one", "episode_id": "SC", "item": "picture",
                       "provider": "fal", "state": "out", "inr": 40, "ts": core.iso(NOW - DAY)}])
    def before_booking(*args, **kwargs):
        raise Killed()
    real = OB.cost
    monkeypatch.setattr(OB, "cost", before_booking)
    with pytest.raises(Killed):
        OB.settle(NOW)
    monkeypatch.setattr(OB, "cost", real)
    OB.settle(NOW)
    core.flush_costs()
    charges = [float(r["inr"]) for r in st.rows("Cost_Log") if r["episode_id"] == "SC"]
    assert charges == [40], f"Rs 40 order disappeared from the cap: {charges}"
    assert OB.settle(NOW) == 0


def test_set_upload_killed_after_acceptance_is_not_sent_twice(monkeypatch, setting):
    for key, value in {"SET_ON": "TRUE", "STORY_ON": "TRUE", "PAUSED": "FALSE"}.items():
        setting(key, value)
    row = {"id": "SJ-old", "title": "Twelve stories", "kind": SF.KIND, "format": "joined",
           "status": DOOR.NO_VERDICT, "file": "drive:film", "premise": "Our stories"}
    core.store().append("Specials", [row])
    DOOR.record(row["id"], "pass", digest="hash")
    monkeypatch.setattr(REL, "master", lambda *_: ("film.mp4", "hash"))
    posted = []

    def upload(*args, **kwargs):
        posted.append(f"yt-{len(posted) + 1}")
        if len(posted) == 1:
            raise Killed()
        return {"yt_id": posted[-1], "status": "POSTED"}

    monkeypatch.setattr(SPO, "_publish_long", upload)
    with pytest.raises(Killed):
        SF.send(row)
    assert SF.unsent() == [], "YouTube's own list gets its day first, and a job that still uploads is left alone"
    monkeypatch.setattr(PUB, "unheld_all", lambda title, since: [])
    later = core.now_utc() + 1.1 * DAY; assert [r["id"] for r in SF.unsent(later)] == [row["id"]]
    for pending in SF.unsent(later): SF.send(pending, later)
    assert posted == ["yt-1"], posted
    assert [c["kind"] for c in core.store().rows("Owner_Actions") if c["episode_id"] == row["id"]] == ["slot_skipped"]
    assert core.store().rows("Specials")[0]["status"] == "HELD (upload unconfirmed)" and SF.unsent(later + DAY) == []


def _sending(monkeypatch, found):
    core.store().append("Specials", [{"id": "SJ-lost", "title": "Twelve stories", "kind": SF.KIND, "format": "joined", "status": SF.SENDING, "file": "drive:film", "premise": "x", "sec": 700}])
    CF._try("SJ-lost", {"first": core.iso(NOW - 1.5 * DAY), "after": core.iso(NOW - DAY / 2), "title": "Twelve stories", "sec": 700, "sha": "hash"}, NOW)
    monkeypatch.setattr(PUB, "unheld_all", found); monkeypatch.setattr(PUB, "yt_duration_s", lambda v: 701)
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("it is never sent a second time"))


def test_set_upload_whose_answer_was_lost_is_found_by_the_pipeline_itself(monkeypatch):
    _sending(monkeypatch, lambda title, since: [("yt-1", NOW)] if title == "Twelve stories" else [])
    assert SF.send(SF.unsent(NOW)[0], NOW)["yt_id"] == "yt-1"
    r = core.store().rows("Specials")[0]; assert (r["status"], r["yt_id"]) == ("POSTED", "yt-1")
    assert not [c for c in core.store().rows("Owner_Actions") if c.get("episode_id") == "SJ-lost"], "he is not asked what the pipeline can see itself"


def test_a_list_that_cannot_be_read_asks_again_and_blocks_no_other_film(monkeypatch):
    def broken(title, since): raise RuntimeError("503")
    _sending(monkeypatch, broken)
    assert SF.send(SF.unsent(NOW)[0], NOW)["status"] == SF.SENDING and SF.unsent(NOW + DAY / 12) == [] and len(SF.unsent(NOW + DAY / 3)) == 1
    assert not core.store().rows("Owner_Actions")
    assert SF.send(core.store().rows("Specials")[0], NOW + 4 * DAY)["status"].startswith("HELD") and len(core.store().rows("Owner_Actions")) == 1


def test_comic_retry_uses_the_title_and_length_sent_before_sheet_edit(monkeypatch, tmp_path):
    """JOB K30 G3: its send is given an hour; with none it would wait, never go public at once."""
    row = {"id": "SC-lost", "title": "Original title", "sec": 520, "ts": core.iso(NOW - 2 * DAY),
           "status": DOOR.NO_VERDICT, "kind": CF.KIND, "format": CF.FORMAT}
    core.store().append("Specials", [row])
    monkeypatch.setattr(CF, "WORK", str(tmp_path))
    visible = []
    monkeypatch.setattr(PUB, "unheld_all", lambda title, since: [("yt-original", NOW)] if visible and title == "Original title" else [])
    monkeypatch.setattr(PUB, "yt_duration_s", lambda _: 520)
    monkeypatch.setattr(REL, "master", lambda *_: ("film.mp4", "hash"))
    monkeypatch.setattr(REL, "sha", lambda *_: "hash")

    def restore(_film, wd, _part):
        with open(f"{wd}/comic.json", "w") as f:
            json.dump({"desc": "Description", "tags": ["film"]}, f)

    monkeypatch.setattr(SF, "_back", restore)
    monkeypatch.setattr(CF, "under_words", lambda rec: {"tags": []})
    monkeypatch.setattr(CF, "publish_slot", lambda _: core.iso(NOW + 5 * DAY))
    monkeypatch.setattr(CF, "_went", lambda row, got, *a: got)
    sends = []

    def upload(path, title, *a, **kw):
        sends.append(title)
        if len(sends) == 1:
            raise TimeoutError("the upload was accepted but its receipt was lost")
        return {"yt_id": "duplicate", "status": "POSTED"}

    monkeypatch.setattr(SPO, "_publish_long", upload)
    assert CF.send(row, False, NOW)["status"] == CF.SENDING
    core.store().update("Specials", "id", row["id"], {"title": "Edited title", "sec": 590})
    visible.append("yt-original")
    got = CF.send(core.store().rows("Specials")[0], False, NOW + DAY)
    assert got["yt_id"] == "yt-original", got
    assert sends == ["Original title"], sends


def test_film_from_old_channel_stays_back_after_channel_move(monkeypatch, setting):
    setting("YT_CHANNEL_WAS", "old-channel")
    monkeypatch.setattr(PUB, "iso", lambda: core.iso(NOW))
    PUB._moved("new-channel")
    setting("YT_CHANNEL_MARK", "new-channel")
    row = {"id": "SH-before", "kind": "short", "title": "For the old channel",
           "made": core.iso(NOW - DAY), "status": "APPROVED"}
    core.store().append("Specials", [row])
    monkeypatch.setattr(REL, "rule", lambda *_: "")
    monkeypatch.setattr(LA, "uploads_open", lambda: True)
    monkeypatch.setattr(REL, "_off_the_row", lambda *a: "")
    from whatifs import shown as SHOWN, storycold as COLD
    monkeypatch.setattr(COLD, "resting", lambda *_: None)
    monkeypatch.setattr(COLD, "after_rest_title", lambda r: r)
    monkeypatch.setattr(SHOWN, "may_follow", lambda *_: (True, ""))
    monkeypatch.setattr(REL, "_look_for", lambda *a: False)
    monkeypatch.setattr(REL, "_there", lambda *a: {})
    monkeypatch.setattr(REL, "_door", lambda *a: "")
    monkeypatch.setattr(REL, "master", lambda *_: ("film.mp4", "hash"))
    monkeypatch.setattr(REL, "cover", lambda *_: None)
    monkeypatch.setattr(REL, "probe", lambda *_: {})
    monkeypatch.setattr(ST, "told", lambda *_: True)
    monkeypatch.setattr(PUB, "story_waits", lambda: "")
    posted = []

    def platform_upload(platform, row, path, digest, cov, pr, tx, rec, now):
        posted.append((platform, core.S("YT_CHANNEL_MARK")))
        REL._save(row["id"], platform, now, state=REL.DONE, native_id=f"new-{platform}")
        return REL.DONE

    monkeypatch.setattr(REL, "_one", platform_upload)
    result = REL.short(row["id"], now=NOW + DAY)
    assert posted == [], f"old film was sent after the channel move: {posted}"
    saved = core.store().rows("Specials")[0]
    assert saved["status"].startswith("HELD") and not saved.get("yt_id")
    assert "previous YouTube channel" in result["refused"]


def test_past_scheduled_comic_that_is_still_private_alerts_owner(monkeypatch, setting):
    from whatifs import hdgate as HG, shown as SHOWN
    setting("SHOWN_LOOK_ON", "TRUE")
    setting("JUDGE_FROM", core.iso(NOW - 3 * DAY))
    row = {"id": "SC-private", "yt_id": "yt-private", "title": "The stuck film", "kind": CF.KIND,
           "format": CF.FORMAT, "status": "POSTED", "ts": core.iso(NOW - 2 * DAY)}
    core.store().append("Specials", [row])
    CF._try(row["id"], {"at": core.iso(NOW - DAY)}, NOW - DAY)
    DOOR.record(row["id"], "pass", digest="hash")
    status = {"privacyStatus": "private", "publishAt": core.iso(NOW - DAY)}
    monkeypatch.setattr(PUB, "yt_status_full", lambda _: status)
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {"yt-private": {"id": "yt-private", "status": status}})
    monkeypatch.setattr(HG, "go_public", lambda *a: (False, "not set"))
    for elapsed in range(9):
        now = NOW + elapsed * DAY
        SHOWN.look(now)
        DOOR.sweep_private(now)
    assert SHOWN.look(NOW + 9 * DAY) == 0
    cards = [r for r in core.store().rows("Owner_Actions") if r["episode_id"] == row["id"]]
    assert len(cards) == 1 and cards[0]["kind"] == "door_private", cards


def test_a_late_film_is_asked_for_every_six_hours_only(monkeypatch):
    core.store().append("Specials", [{"id": "SC-late", "yt_id": "yt-late", "title": "Late", "kind": CF.KIND, "format": CF.FORMAT, "status": "POSTED"}])
    CF._try("SC-late", {"at": core.iso(NOW)}, NOW); asked = []; public = []
    monkeypatch.setattr(PUB, "yt_status_full", lambda v: asked.append(v) or {"privacyStatus": "public" if public else "private"})
    for h in range(2, 24, 2): DOOR.sweep_private(NOW + dt.timedelta(hours=h))
    assert len(asked) == 11, "in its first day every tick looks"
    asked.clear()
    for m in range(24 * 60 + 1, 72 * 60, 30): DOOR.sweep_private(NOW + dt.timedelta(minutes=m))
    assert len(asked) == 8, f"then once every six hours, not {len(asked)} times in two days"
    public.append(1); asked.clear()
    for h in range(80, 200, 5): DOOR.sweep_private(NOW + dt.timedelta(hours=h))
    assert len(asked) == 1 and CF.hours()["SC-late"] == core.iso(NOW), "seen public once: never asked again, its hour is kept"


def test_a_drawn_long_film_made_before_the_move_is_sent(monkeypatch, setting, tmp_path):
    """JOB K30 G3: its send is given an hour; with none it would wait, never go public at once."""
    setting("YT_CHANNEL_MOVED_AT", core.iso(NOW)); (tmp_path / "film.mp4").write_bytes(b"film"); path = str(tmp_path / "film.mp4"); digest = REL.sha(path)
    row = {"id": "SC-first", "title": "Film one", "sec": 520, "ts": core.iso(NOW - 3 * DAY), "made": core.iso(NOW - 3 * DAY), "status": DOOR.NO_VERDICT, "kind": CF.KIND, "format": CF.FORMAT, "file": "drive:film", "sha": digest}
    core.store().append("Specials", [row]); DOOR.record(row["id"], "pass", digest=digest); assert PUB.old_channel_film(row)
    monkeypatch.setattr(CF, "WORK", str(tmp_path)); monkeypatch.setattr(REL, "master", lambda *_: (path, digest)); monkeypatch.setattr(CF, "publish_slot", lambda _: core.iso(NOW + 5 * DAY))
    monkeypatch.setattr(SF, "_back", lambda film, wd, part: open(f"{wd}/comic.json", "w").write(json.dumps({"desc": "D", "tags": ["film"]})))
    monkeypatch.setattr(CF, "under_words", lambda rec: {"tags": []})
    assert CF.send(row, False, NOW + DAY)["yt_id"] == "fakeSC-first" and core.store().rows("Specials")[0]["status"] == "POSTED"


def test_scene_job_with_missing_parent_does_not_starve_other_films(monkeypatch, setting, tmp_path):
    setting("SCENE_ON", "TRUE")
    setting("PAUSED", "FALSE")
    SPL._row(SC.KIND, "SC-old", NOW - DAY, json=json.dumps({"now": {"ep": "SH-old", "scene": "old"}}))
    core.store().append("Specials", [{"id": "SC-new", "kind": CF.KIND, "format": CF.FORMAT,
                                      "status": "POSTED", "ts": core.iso(NOW - DAY), "yt_id": "yt-new"}])
    monkeypatch.setattr(SC, "WORK", str(tmp_path))
    monkeypatch.setattr(PUB, "yt_status", lambda _: "public")
    looked = []

    def restore(film, *_):
        looked.append(film["id"])
        return {}

    monkeypatch.setattr(SF, "_back", restore)
    assert SC.due(NOW) == "SC-old"
    SC.run("SC-old", NOW)
    assert looked and set(looked) == {"SC-new"}, looked


def _old_shorts(setting, count):
    for key, value in {"COMIC_ON": "TRUE", "SCENE_ON": "TRUE", "JOINED_ON": "TRUE",
                       "SET_ON": "TRUE", "STORY_ON": "TRUE", "PAUSED": "FALSE"}.items():
        setting(key, value)
    for i in range(count):
        sid = f"SH-old-{i}"
        core.store().append("Specials", [{"id": sid, "kind": "short", "status": "POSTED", "title": sid,
                                          "made": core.iso(NOW - 70 * DAY), "file": f"drive:{sid}",
                                          "views_7d": str(1000 - i), "yt_id": f"yt-{i}"}])
        core.store().append(ST.TAB, [{"kind": "story", "short_id": sid, "json": "{}"}])
        DOOR.record(sid, "pass", digest="hash")


def test_switch_on_with_one_bad_view_cell_still_finds_twelve_old_shorts(setting):
    _old_shorts(setting, 12)
    core.store().update("Specials", "id", "SH-old-0", {"views_7d": "1.2.3"})
    assert JF.due(NOW)
    assert JF.finished()[-1]["id"] == "SH-old-0"


def test_join_writer_price_rise_cannot_cross_film_cap(setting, monkeypatch):
    _old_shorts(setting, 12)
    setting("DRIFT_ON", "FALSE")
    setting("SCRIPT_MODEL", "opus")
    setting("USD_INR", "100")
    assert CW.price("story_writer", (0, 2500)) < JF.MOST_INR
    setting("PRICE_OPUS_OUT", "1000")
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(REL, "master", lambda *a: ("film.mp4", "hash"))
    billed = []

    def writer(role, *args, max_tokens, **kwargs):
        billed.append(CW.price(role, (0, min(2500, max_tokens))))
        return {}

    monkeypatch.setattr(M, "ask", writer)
    got = JF.run(NOW)
    assert billed == [], f"the writer alone billed Rs {sum(billed):g} against a Rs {JF.MOST_INR:g} film cap"
    assert "Rs 150 is the most" in got["why"]


def test_switch_on_with_missing_old_master_never_pays_writer(setting, monkeypatch):
    _old_shorts(setting, 12)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    bought = []

    def writer(*args, **kwargs):
        bought.append(kwargs["episode"])
        return json.loads(__import__("whatifs.fakes", fromlist=["x"])._fake_join(" ".join(f"STORY {i}" for i in range(1, 13))))

    def master(row, *args):
        if row["id"] == "SH-old-0":
            raise PUB.DriveGone("archived master is gone")
        return ("film.mp4", "hash")

    monkeypatch.setattr(M, "ask", writer)
    monkeypatch.setattr(REL, "master", master)
    for elapsed in (0, 1, 7, 14):
        JF.run(NOW + elapsed * DAY)
    assert bought == [], f"paid writer on each retry of the missing master: {bought}"
    assert not JF.due(NOW + 14 * DAY)


def test_masters_never_fill_the_machine(setting, monkeypatch, tmp_path):
    """A wrong file and a missing one are left out once; whatever was fetched is off the machine again when the job ends."""
    _old_shorts(setting, 13); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(JF, "WORK", str(tmp_path)); fetched = []
    def master(row, *args):
        p = tmp_path / row["id"] / f"{row['id']}.mp4"; p.parent.mkdir(exist_ok=True); p.write_bytes(b"x"); fetched.append(row["id"])
        if row["id"] in ("SH-old-0", "SH-old-1"): raise RuntimeError("the file at hand is not the master")
        return str(p), "hash"
    monkeypatch.setattr(REL, "master", master); monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("no writer without twelve masters"))
    assert "only 11 of 12" in JF.run(NOW)["waits"] and len(fetched) == 13
    assert not list(tmp_path.rglob("*.mp4")), "temporary masters stay on the disk"
    assert not JF.due(NOW)


def test_a_drive_that_cannot_be_read_strikes_no_short(setting, monkeypatch):
    _old_shorts(setting, 12); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    def master(row, *args): raise REL.Unread("503")
    monkeypatch.setattr(REL, "master", master); assert not JF.run(NOW)["ok"] and JF.due(NOW) and not ST.rows(JF.UNUSABLE)
