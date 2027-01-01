"""Offline regressions for the second audit of the drawn-film pipeline."""
import datetime as dt
import json
import subprocess

import numpy as np
import pytest
import soundfile as sf

from whatifs import core


NOW = dt.datetime(2028, 2, 12, 12, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


class Reply:
    status_code = 200

    def __init__(self, body):
        self.body = body

    def json(self):
        return self.body


def test_partial_comic_judge_reply_cannot_pass_the_public_door(monkeypatch, tmp_path):
    from whatifs import comiccheck as CC, governor as G, publicdoor as DOOR, release as REL, setjudge as SJ

    path = tmp_path / "film.mp4"
    path.write_bytes(b"cut")
    row = {"id": "SC-partial", "kind": "setfilm", "format": "comic", "status": DOOR.NO_VERDICT,
           "file": "drive:present", "sha": REL.sha(path)}
    core.store().append("Specials", [row])
    monkeypatch.setattr(REL, "master", lambda row, path=None: (str(tmp_path / "film.mp4"), row["sha"]))
    monkeypatch.setattr(CC, "record", lambda *a: {"rows": [], "clock": {}})
    monkeypatch.setattr(CC, "code_faults", lambda *a: ([], {"seconds": 600}))
    monkeypatch.setattr(CC, "page", lambda *a: "page.jpg")
    monkeypatch.setattr(CC, "_see", lambda *a: {"broken": [{"still": 4}]})
    monkeypatch.setattr(CC, "_watch", lambda *a: {"broken": []})
    monkeypatch.setattr(SJ, "copy_of", lambda *a: "small.mp4")
    monkeypatch.setattr(G, "production_room_inr", lambda: 1000)
    DOOR.sweep(NOW, only=row["id"])
    status, _ = DOOR.verdict(row["id"])
    assert status == "void"
    assert not DOOR.may_go_public(row["id"], "R9", path, "setfilm", NOW)[0]


def test_incomplete_voice_piece_is_stopped_before_it_is_kept(monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, storyvoice as SV

    wav = tmp_path / "partial.wav"
    sf.write(wav, 0.12 * np.sin(2 * np.pi * 350 * np.arange(16000) / 8000), 8000)
    units = [{"start": 0.1, "end": 0.8, "words": [{"w": "first", "s": 0.1, "e": 0.8}]}]
    monkeypatch.setattr(SV, "speak", lambda *a: {"wav": str(wav), "seconds": 2, "timeline": {"units": units}})
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(CF, "_keep", lambda *a: None)
    monkeypatch.setattr(CF.SF, "_clock", lambda *a: None)
    stored = []
    monkeypatch.setattr(CF.SF, "_store", lambda *a: stored.append(a[1]))
    with pytest.raises(CF.Waits, match="voice"):
        CF.speak({"id": "SC-voice", "title": "Missing reply"}, [{"say": "first"}, {"say": "unheard"}], str(tmp_path))
    assert stored == []


def test_hour_source_audio_is_not_padded_over_a_missing_segment(tmp_path):
    from whatifs import hourfilm as HF

    source = tmp_path / "source.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=s=64x36:d=5",
                    "-f", "lavfi", "-i", "sine=frequency=400:duration=1", "-c:v", "libx264", "-c:a", "aac",
                    str(source)], check=True, timeout=30)
    with pytest.raises(HF.Held, match="sound"):
        HF._sound_piece(str(source), str(tmp_path / "sound.wav"), 5 * HF.FPS)


def test_unreadable_kept_cover_stops_the_first_automatic_send(monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, publicdoor as DOOR, publish as PUB, release as REL, spinoff as SPO

    row = {"id": "SC-cover", "kind": "setfilm", "format": "comic", "title": "What If Night Waited",
           "status": DOOR.NO_VERDICT, "file": "drive:film", "cover": "drive:cover"}
    core.store().append("Specials", [row])
    monkeypatch.setattr(CF, "WORK", str(tmp_path))
    path = tmp_path / "film.mp4"
    path.write_bytes(b"finished film")
    digest = REL.sha(path)
    DOOR.record(row["id"], "pass", digest=digest)
    monkeypatch.setattr(REL, "master", lambda r: (str(path), digest))

    def restore(_p, wd, _step):
        with open(f"{wd}/comic.json", "w", encoding="utf-8") as f:
            json.dump({"lines": [], "clock": {"lines": [], "words": []}, "desc": "the story", "chapters": []}, f)

    def unavailable(*a):
        raise OSError("Drive could not supply the cover")

    sent = []
    monkeypatch.setattr(CF.SF, "_back", restore)
    monkeypatch.setattr(PUB, "drive_download", unavailable)
    monkeypatch.setattr(CF, "publish_slot", lambda now: None)
    real_publish = SPO._publish_long
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: sent.append(a) or real_publish(*a, **k))
    assert CF.send(row, False, NOW) == {"status": DOOR.NO_VERDICT}
    assert sent == []
    assert core.store().rows("Specials")[0]["status"] == DOOR.NO_VERDICT



@pytest.mark.parametrize("maker", ["draws", "fails"])
def test_a_cover_unreadable_for_a_day_is_made_anew_or_said_once(monkeypatch, tmp_path, maker):
    from whatifs import comicfilm as CF, publicdoor as DOOR, publish as PUB, release as REL, spinoff as SPO

    row = {"id": "SC-cover", "kind": "setfilm", "format": "comic", "title": "What If Night Waited",
           "status": DOOR.NO_VERDICT, "file": "drive:film", "cover": "drive:cover"}
    core.store().append("Specials", [row])
    monkeypatch.setattr(CF, "WORK", str(tmp_path))
    path = tmp_path / "film.mp4"
    path.write_bytes(b"finished film")
    digest = REL.sha(path)
    DOOR.record(row["id"], "pass", digest=digest)
    monkeypatch.setattr(REL, "master", lambda r: (str(path), digest))

    def restore(_p, wd, _step):
        with open(f"{wd}/comic.json", "w", encoding="utf-8") as f:
            json.dump({"lines": [], "clock": {"lines": [], "words": []}, "desc": "the story", "chapters": []}, f)

    def unavailable(*a):
        raise OSError("Drive could not supply the cover")

    sent = []
    monkeypatch.setattr(CF.SF, "_back", restore)
    monkeypatch.setattr(PUB, "drive_download", unavailable)
    core.set_setting("YT_CHANNEL_OURS", "ours"); core.set_setting("YT_CHANNEL_MARK", PUB.channel_print())      # nothing is uploaded on an unmarked channel
    monkeypatch.setattr(CF, "publish_slot", lambda now, but="": core.iso(now + dt.timedelta(hours=12)))      # a film with no free hour waits, it never goes public at once (JOB K30 G3)
    real_publish = SPO._publish_long
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: sent.append(a) or real_publish(*a, **k))
    from PIL import Image

    def stage(p, script, wd):
        if maker == "fails":
            raise OSError("no frame")
        f = f"{wd}/cover1.jpg"
        Image.new("RGB", (64, 36)).save(f)
        return [f]

    def restore_both(p, wd, step):
        restore(p, wd, step)
        with open(f"{wd}/script.json", "w", encoding="utf-8") as f:
            json.dump({"lines": [], "rows": []}, f)

    thumbs = []
    monkeypatch.setattr(CF.SF, "_back", restore_both)
    monkeypatch.setattr(CF, "stage_covers", stage)
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: ("newcover", ""))
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda v, path: thumbs.append(path))
    for hours in (0, 12, 25, 48):
        CF.send(core.store().rows("Specials")[0], False, NOW + dt.timedelta(hours=hours))
        if len(sent):
            break
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "comic_cover|SC-cover"]
    if maker == "draws":
        assert len(sent) == 1 and thumbs and thumbs[0].endswith("cover1.jpg") and cards == []
        assert core.store().rows("Specials")[0]["cover"] == "drive:newcover"
    else:
        assert sent == [] and len(cards) == 1


def test_the_previous_channel_cannot_teach_a_long_film_curve(monkeypatch, setting):
    from whatifs import manage as MG
    from whatifs.org import learning as LRN

    born = NOW - 10 * DAY
    core.store().append("Specials", [{"id": "SC-old", "yt_id": "oldvid", "kind": "setfilm", "format": "comic",
                                      "status": "POSTED", "ts": core.iso(born), "sec": 600}])
    setting("JUDGED_ON", "TRUE")
    setting("JUDGE_FROM", core.iso(born + DAY))
    curve = [(i / 100, 0.96 if i < 40 else 0.62) for i in range(1, 101)]
    asked = []
    monkeypatch.setattr(MG, "_analytics", lambda vid, *a, **k: asked.append(vid) or {"views": 2500, "curve": curve})
    assert LRN.long_curves(now=NOW) == 0
    assert asked == []


def test_a_wrong_video_id_in_lifetime_cannot_order_a_long_sequel(setting):
    from whatifs import longlearn as LL

    born = core.iso(NOW - 20 * DAY)
    setting("JUDGE_FROM", core.iso(NOW - 40 * DAY))
    core.store().append("Specials", [{"id": "SC-hit", "yt_id": "right", "kind": "setfilm", "format": "comic",
                                      "status": "POSTED", "ts": born, "title": "What If A Bell Rang"}])
    core.store().append("Lifetime", [{"video_key": "SC-hit", "yt_id": "other", "kind": "long", "published": born,
                                     "marks": '{"7":[7,25000]}', "days": "[]"}])
    assert LL.pushed([("SC-hit", "right", born, "long")], {"right": 70}, NOW) == []
    assert not any(r.get("kind") == LL.IDEA for r in core.store().rows("Stories"))


def test_a_cover_test_waits_for_both_watch_time_days(monkeypatch):
    from whatifs import clickrules as CK, publish as PUB, reach as RCH

    monkeypatch.setattr(CK, "on", lambda: True)
    CK.note("SC-click", posted=core.iso(NOW - 10 * DAY), vid="video",
            swap={"step": "B", "at": "2028-02-08T12:00:00Z"})
    for d in ("2028-02-07", "2028-02-09", "2028-02-10"):
        core.store().append("Reach", [{"video_id": "video", "date": d, "impressions": 500, "ctr": 0.05}])
    monkeypatch.setattr(RCH, "watched", lambda *a: {"2028-02-07": 100, "2028-02-09": 90})
    monkeypatch.setattr(PUB, "yt_status", lambda v: "public")
    sent = []
    monkeypatch.setattr(CK, "_set_cover", lambda f, v, n: sent.append(n) or True)
    assert CK.after_posting(NOW) == []
    assert not sent and CK.row("SC-click")["swap"]["step"] == "B"


def test_repair_waits_when_github_only_lists_one_completed_shard(monkeypatch, setting):
    import requests
    from pathlib import Path

    import yaml
    from whatifs import builds as BLD

    jobs = yaml.safe_load(Path(".github/workflows/checks.yml").read_text(encoding="utf-8"))["jobs"]
    assert sorted(jobs[BLD.SUITE_JOB]["strategy"]["matrix"]["shard"]) == list(range(1, BLD.SUITE_SHARDS + 1))
    setting("AUTO_MERGE_REPAIRS", "TRUE")
    setting("REPAIR_READ_ON", "FALSE")
    monkeypatch.setattr(BLD, "FAKE", False)
    monkeypatch.setenv("GH_REPO", "owner/repo")
    sha = "checked-head"

    def get(url, **kw):
        if "check-runs" in url:
            return Reply({"check_runs": [{"name": "guard_and_rehearsal (1)", "status": "completed", "conclusion": "success"}]})
        return Reply({"head": {"sha": sha, "repo": {"full_name": "owner/repo"}}, "state": "open", "changed_files": 1})

    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(BLD, "_fault_of", lambda n: "sig0123456789")
    monkeypatch.setattr(BLD, "pr_files", lambda n: [{"filename": "whatifs/example.py"}])
    monkeypatch.setattr(BLD, "_repair_held", lambda files: "")
    assert BLD._repair_look(901, {}, NOW)[0] == "wait"


def test_repair_can_start_when_the_scheduler_cannot_import(monkeypatch, tmp_path, setting):
    import builtins
    from tools import repair
    from whatifs import builds as BLD

    setting("PAUSED", "FALSE")
    setting("REPAIR_ENGINE", "claude_code")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "whatifs").mkdir()
    (tmp_path / "whatifs" / "manage.py").write_text("def broken(\n", encoding="utf-8")
    (tmp_path / "last_error.txt").write_text(
        'File "/job/whatifs/manage.py", line 1\nSyntaxError: invalid syntax\n', encoding="utf-8"
    )
    real_import = builtins.__import__

    def broken_scheduler(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "whatifs.manage" or (name == "whatifs" and "manage" in (fromlist or ())):
            raise SyntaxError("scheduler does not import")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", broken_scheduler)
    monkeypatch.setattr(repair, "_recent_repairs", lambda: 0)
    monkeypatch.setattr(repair, "_earlier", lambda sig: {"tries": 0, "fresh": False, "prs": [], "harm": []})
    monkeypatch.setattr(repair.MT, "room", lambda kind: (True, ""))
    called = []
    monkeypatch.setattr(repair, "main_failed", lambda *a, **kw: None)
    monkeypatch.setattr(BLD, "request_build", lambda spec, kind: called.append((spec, kind)) or True)
    assert repair.main() == 0
    assert len(called) == 1 and called[0][1] == "repair" and "whatifs/manage.py" in called[0][0]


def test_a_newer_untested_repair_does_not_hide_an_older_red_one(monkeypatch, setting):
    from whatifs import builds as BLD, takeback as TB
    from tools.repair import BOT_TITLE

    def commit(sha, parent, title):
        assert BOT_TITLE.match(title)
        return {"sha": sha, "parents": [{"sha": parent}], "commit": {"message": title, "committer": {"date": core.iso(NOW)}}}

    title = "Repair whatifs/older.py (#21)"
    log = [commit("new", "bad", "Repair whatifs/newer.py (#22)"), commit("bad", "ok", title)]
    setting("REPAIR_TAKE_BACK", "TRUE")
    saved = []
    changed = "whatifs/older.py"

    def api(method, path, body=None):
        if method == "GET" and path.startswith("commits?"): return log
        if method == "GET" and path.startswith("git/trees/"):
            sha = path.split("/")[-1].split("?")[0]
            return {"tree": [{"path": changed, "mode": "100644", "type": "blob",
                              "sha": "good-blob" if sha == "ok" else "bad-blob"}]}
        if method == "GET" and path == "git/commits/new": return {"tree": {"sha": "new-tree"}}
        saved.append((method, path, body))
        return {"sha": "reverted", "number": 23}

    monkeypatch.setattr(TB, "_api", api)
    monkeypatch.setattr(TB, "_tests", lambda sha: {"new": "", "bad": "red", "ok": "green"}[sha])
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: True)
    assert TB.look(NOW) == "made"
    assert saved[0] == ("POST", "git/trees", {"base_tree": "new-tree", "tree": [
        {"path": changed, "mode": "100644", "type": "blob", "sha": "good-blob"}
    ]})
    assert core.S("REPAIR_TAKEN_BACK") == "21|23|waits"


def test_400_long_films_share_one_read_of_each_publication_tab(monkeypatch):
    from collections import Counter
    from whatifs import comicfilm as CF, publish as PUB, shown as SHOWN

    st = core.store()
    pub = core.iso(NOW - DAY)
    st.append("Specials", [{"id": f"SC-{i}", "yt_id": f"yt-{i}", "kind": "setfilm", "status": "POSTED", "ts": pub}
                           for i in range(400)])
    st.append("Stories", [{"id": f"SC-{i}|send", "kind": CF.SENDS, "json": json.dumps({"at": pub})}
                          for i in range(400)])
    read, counts = st.rows, Counter()

    def rows(tab):
        counts[tab] += 1
        return read(tab)

    monkeypatch.setattr(st, "rows", rows)
    assert len(SHOWN.long_films(NOW)) == 400
    assert counts["Stories"] == counts[PUB.LEDGER] == counts["HD_Wait"] == 1, counts


def test_price_effective_in_2028_replaces_previous_start_only_price():
    from whatifs import googleprices as GP

    page = """## Flash {#flash-plant}
Standard
Input price
$0.30 starting January 1, 2027
$0.60 starting January 1, 2028
Output price
$2.50 starting January 1, 2027
$5.00 starting January 1, 2028
"""
    assert GP.listed(page, "flash-plant", "text", dt.date(2027, 12, 31)) == {
        "in": 0.30, "out": 2.50, "next": dt.date(2028, 1, 1)}
    assert GP.listed(page, "flash-plant", "text", dt.date(2028, 1, 1)) == {
        "in": 0.60, "out": 5.00, "next": None}


def test_the_suite_shards_are_the_matrix_of_the_checks_workflow():
    import os

    import yaml

    from whatifs import builds as B

    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "checks.yml"), encoding="utf-8") as f:
        job = yaml.safe_load(f)["jobs"][B.SUITE_JOB]
    assert sorted(job["strategy"]["matrix"]["shard"]) == list(range(1, B.SUITE_SHARDS + 1))
