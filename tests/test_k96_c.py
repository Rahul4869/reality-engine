"""K96 points 6 and 7: the plot mend and the stranger's mend keep the film's own story; one foreign video never costs the shared read; the HD gate's answer is recent.
Offline, made-up stories and a made-up YouTube only."""
import datetime as dt, json, urllib.parse

import pytest, time_machine

from whatifs import comicwrite as CW, core, drift as DR, hdgate as HG, publish as PUB, samestory as SAME, scenecut as SC, telling as TL
from tests.test_k77_one_look import Reply, Tube
from tests.test_samestory_1jan import painted, put, story

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
NEW = {"against": "a salt queen", "place": "a ship under ice", "wrong": "the bells ring backwards", "turn": "she sings to the queen", "end": "the ice breaks over the choir"}


# ------------------------------------------------------------------ 6. the plot mend says how the mended film runs
@pytest.mark.parametrize("answers", [True, False])
def test_the_mended_plot_never_keeps_the_old_words_on_how_it_runs(tmp_path, monkeypatch, setting, answers):
    """A painted plot that runs like an earlier film gets its one mend (comicwrite.write, plot first). The film's record and proof are made from what goes to the teller.
    answers=True: the writer gives "run" when the order asks for it; False: he leaves it out all the same."""
    setting("SAME_STORY_ON", "TRUE"); setting("COMIC_DRAWER", "stage"); setting("TELLING_ON", "TRUE"); setting("PAINTED_ON", "TRUE")
    put("F1", story())
    old = painted(); old["power"] = False; heard = []
    turn, last = "she sings the salt queen to sleep", "the ice breaks over the lost choir"

    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", **kw):
        if step != "mend": return "{}"
        reply = {"scenes": [dict(old["scenes"][2], what="The bells under the ice ring backwards.", n=3)], "last": last, "choice": dict(old["choice"], instead=turn)}
        if answers and '"run"' in system: reply["run"] = NEW
        return json.dumps(reply)

    class Told(Exception): pass
    def tell(idea, spine, *a, **k): heard.append(spine); raise Told
    monkeypatch.setattr(CW, "best", lambda what, *a, **k: dict(old)); monkeypatch.setattr(CW, "guess_on", lambda: False)
    monkeypatch.setattr(CW, "strangers_step", lambda *a, **k: []); monkeypatch.setattr(TL, "first", lambda *a, **k: ""); monkeypatch.setattr(TL, "tell", tell)
    with pytest.raises(Told): CW.write({"title": "t", "wish": "w"}, "K96", ask=ask, spent=lambda ep: 0.0, keep=0.0, stop=9999.0, work=str(tmp_path))
    film = {"title": "t", "plan": {}}; SAME.keep(film, {"paper": heard[0]})      # as comicfilm does with the paper that was written
    if answers:
        assert heard[0]["run"] == NEW and [film["shape"][k] for k in ("place", "turn", "end")] == [NEW["place"], NEW["turn"], NEW["end"]]
    else:
        assert "run" not in heard[0] and film["shape"]["turn"] == turn and film["shape"]["end"] == last and film["shape"]["against"] == ""
    assert old["run"]["end"] == story()["end"]      # the first plot is not touched


# ------------------------------------------------------------------ 6. the stranger's mend and "What if"
@pytest.mark.parametrize("case", ["cleared", "late", "free"])
def test_the_strangers_mend_never_gives_a_film_a_second_what_if_short(setting, monkeypatch, tmp_path, case):
    """cleared: the first Short opened on "What if" and the film judge's time has passed, so its kept paper is gone (scenemend.tidy, called by run itself).
    late: the piece's own first words are another Short's, so samestory.openings can only put it last. free: no Short opens on "What if": the mend is still made."""
    import os
    from whatifs import comicfilm as CF, publicdoor as DOOR, shorts2 as SH
    from tests.test_scenecut_26dec import film
    for k, v in (("SCENE_ON", "TRUE"), ("SCENE_SHORTS", "3"), ("PIECE_LOOK_ON", "TRUE"), ("SAME_STORY_ON", "TRUE")): setting(k, v)
    lid = "SC20261225090000"
    script, voice = film()
    if case == "free": script["lines"][10]["say"] = "Now the brick sings to Tom."
    at = SC.times(voice)
    piece = {"i": 10, "j": 17, "scene": 1, "pre": False, "w": 0, "s": 10, "t0": at[10][0], "t1": at[17][1], "seconds": round(at[17][1] - at[10][0], 2), "unjudged": True}      # as samestory.openings queued it: without the What-if line
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=30)), "id": lid, "kind": "setfilm", "format": "comic", "title": "Kettle", "yt_id": "vidfilm0001", "status": "POSTED"}]
                        + [{"ts": core.iso(NOW - dt.timedelta(days=20)), "id": e, "kind": "short", "yt_id": "vid" + e, "views_7d": "2000", "status": "POSTED"} for e in ("SHa", "SHb")])
    when = NOW - dt.timedelta(days=20 if case == "cleared" else 2)
    first = {"cleared": [("SHa", 0, 2, True)], "late": [("SHa", 0, 2, True), ("SHb", 2, 16, False)], "free": [("SHa", 0, 2, False)]}[case]
    for ep, scene, i, pre in first:      # made and closed by the road's own door
        SC._closed(lid, SC._state(lid), {"ep": ep, "scene": scene, "i": i, "j": i + 5, "pre": pre, "w": 0}, when, {"ok": True, "id": ep})
    st = SC._state(lid); st.update(plan=[piece], marks=[]); SC._keep(lid, st, NOW)

    def back(f, src, what):
        os.makedirs(src, exist_ok=True)
        with open(os.path.join(src, f"{what}.json"), "w", encoding="utf-8") as h: json.dump(script if what == "script" else voice, h)
        return {what: True}
    monkeypatch.setattr(SC.SF, "_back", back); monkeypatch.setattr(SC.SF, "_rows", lambda one: {}); monkeypatch.setattr(SC.SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SC.SF, "clean", lambda ep: None)
    monkeypatch.setattr(SC, "WORK", str(tmp_path)); monkeypatch.setattr(PUB, "yt_status", lambda *_: "public"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, "")); monkeypatch.setattr(CF, "_had", lambda lid: 0.0); monkeypatch.setattr(SC, "carried", lambda *a: True)
    monkeypatch.setattr(SC, "stranger_look", lambda s, c, lid, ask=None: ("told", "") if c.get("pre") else ("lost", SC.STRANGER_LOST))
    drawn = []; monkeypatch.setattr(SC, "draw", lambda sheet, wd, out: drawn.append(sheet)); monkeypatch.setattr(SC, "_finish", lambda lid, st, p, *a: {"ok": True, "id": p["ep"], "pre": p["pre"]})
    got = SC.run(lid, NOW)
    if case == "cleared": assert not any("kept" in x for x in SC._state(lid)["made"]), "the road cleared the kept paper"
    if case == "free":
        assert got["ok"] and got["pre"] is True and drawn, got
    else:
        assert got["ok"] is False and SC.STRANGER_LOST in got["why"] and not drawn, got      # left out, never a second What-if Short


# ------------------------------------------------------------------ 7. one foreign video and the shared read
FOREIGN = {"error": {"code": 403, "message": "not authorized", "errors": [{"reason": "forbidden", "domain": "youtube.video"}]}}
QUOTA = {"error": {"code": 403, "message": "used up", "errors": [{"reason": "quotaExceeded", "domain": "youtube.quota"}]}}


class Strict(Tube):
    """As YouTube: the owner's parts asked of any video that is not ours refuse the whole call. `down` = (status, body) for every call of more than one id."""
    foreign, down = (), None

    def get(self, url, **k):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query); self.now += self.cost
        if "/videos?" not in url: return Reply({"items": []})
        ids = q["id"][0].split(","); assert len(ids) <= 50
        self.calls.append(ids)
        if self.down and len(ids) > 1: return Reply(self.down[1], self.down[0])
        if "processingDetails" in q["part"][0] and set(self.foreign) & set(ids): return Reply(FOREIGN, 403)
        return Reply({"items": [self.videos[i] for i in ids if i in self.videos]})


@pytest.fixture
def tube(monkeypatch, setting):
    def make(n, foreign=(), down=None):
        setting("YT_QUOTA_ON", "TRUE"); DR._YT_PENDING.clear()
        t = Strict(n); t.foreign, t.down = foreign, down
        monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
        monkeypatch.setattr(PUB.requests, "get", t.get); monkeypatch.setattr(PUB.requests, "put", t.put); monkeypatch.setattr(PUB, "_clock", lambda: t.now)
        core.store().append("Episodes", [{"episode_id": f"E{i}", "yt_id": v, "status": "LIVE"} for i, v in enumerate(t.videos)])
        return t
    yield make
    PUB.round_end()


def round_of(t):
    """One round that reads every video; the calls it made."""
    t.calls.clear(); PUB.round_start()
    got = {v: PUB.yt_read(v).get("title") for v in t.videos}
    PUB.round_end()
    assert all(got[v] == x["snippet"]["title"] for v, x in t.videos.items() if v not in t.foreign) and not any(got[v] for v in t.foreign)
    return list(t.calls)


def test_one_foreign_video_is_found_by_halves_remembered_for_a_day_and_left_out(tube):
    t = tube(60, foreign=("vid030",))
    first = round_of(t)
    assert len(first) <= 16, f"{len(first)} calls"      # 1 refused, two halves at each of 6 depths, the second batch, the foreign one alone
    assert DR.yt_count("main") == len(first) - 1      # every shared call counted; the read of one video alone is not, as before
    spent = DR.yt_count("main")
    second = round_of(t)
    assert len(second) == 3 and [c for c in second if "vid030" in c] == [["vid030"]], second      # two batches of the 59, and the foreign one alone
    assert DR.yt_count("main") - spent == 2
    with time_machine.travel(core.now_utc() + dt.timedelta(hours=25), tick=True):
        PUB.round_start()
        assert PUB.ROUND["bad"] == {}      # a day on it is asked with the others again
        PUB.round_end()


def test_the_halving_is_done_at_most_once_a_round(tube):
    t = tube(100, foreign=("vid030", "vid080"))
    first = round_of(t)
    assert len(json.loads(core.S("LOOK_STATE"))["bad"]) == 1 and len(first) < 80, len(first)
    round_of(t)
    assert sorted(json.loads(core.S("LOOK_STATE"))["bad"]) == ["vid030", "vid080"]
    third = round_of(t)
    assert len(third) == 4, third      # two batches of the 98 and the two alone


@pytest.mark.parametrize("down", [(503, {"error": {"code": 503}}), (403, QUOTA)])
def test_a_server_fault_or_a_used_up_quota_is_no_foreign_video(tube, down):
    t = tube(3, down=down)
    calls = round_of(t)
    assert [len(c) for c in calls] == [3, 1, 1, 1] and "bad" not in json.loads(core.S("LOOK_STATE") or "{}")


@time_machine.travel(dt.datetime(2026, 12, 16, 3, 35, tzinfo=dt.timezone.utc), tick=False)      # 09:05 India time on the film's day
def test_the_hd_gate_decides_on_no_answer_older_than_two_minutes(tube, setting):
    setting("HD_GATE_ON", "TRUE")
    t = tube(2); t.videos["vid000"]["status"]["privacyStatus"] = "private"; t.videos["vid000"]["contentDetails"]["definition"] = "sd"
    core.store().append("Episodes", [{"episode_id": "EPL1", "status": "SCHEDULED", "yt_id": "vid000", "slot_et": "2026-12-16T14:30:00Z", "title": "Film"}])
    cards = lambda kind: [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
    PUB.round_start(); PUB.yt_read("vid000")      # the round's shared look, early on
    t.videos["vid000"]["contentDetails"]["definition"] = "hd"; t.now += 600; t.calls.clear(); spent = DR.yt_count("main")
    HG.long_tick()
    assert not cards("hd_late") and len(cards("prepublic")) == 1      # ten minutes old it said "no HD": that is not what he is told
    assert t.calls == [["vid000"]] and DR.yt_count("main") - spent == 1      # one fresh read of that one video, counted
    PUB.round_end(); PUB.round_start(); PUB.yt_read("vid000"); t.now += 60; t.calls.clear()
    HG.long_tick()
    assert t.calls == []      # a minute old: the shared answer stands, nothing more is asked
