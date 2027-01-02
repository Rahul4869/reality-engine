"""What a phone shows and the road to Instagram and Facebook: the mends of the last count. Offline, WI_FAKE=1, no key, no net."""
import copy, datetime as dt, json, os, subprocess, tempfile, types

import numpy as np
import pytest, requests
from whatifs import baitclip as BC, core, meta_keys as MK, paintcut as PC, paintplan as PP, paintshot as PS, publish as PUB, release as REL, scenecut as SC, shorts2 as SH
from tests import test_baitclip_28dec as TB, test_hookwords_27dec as TH, test_paintcut_28dec as TP, test_sceneshort_27dec as TS


@pytest.fixture(scope="module")
def art():
    folder = tempfile.mkdtemp(prefix="last86")
    fields, files = TP.paint_set(folder)
    return folder, fields, files


def _road(tmp_path, setting, monkeypatch):
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "2")
    monkeypatch.setattr(SC, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    monkeypatch.setattr(TS.DOOR, "may_start", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    monkeypatch.setattr(SC, "hook_words", lambda *a, **k: {"hook": "BRICKS FALL", "title": "Bricks fall"})
    monkeypatch.setattr(SC, "_finish", lambda *a, **k: {"ok": True})


def test_a_painted_short_shows_the_pictures_of_its_own_seconds(tmp_path, setting, monkeypatch):
    from whatifs import paintfilm as PF
    _road(tmp_path, setting, monkeypatch); setting("PAINTED_ON", "TRUE")
    script, voice = TS._rich_film()
    c = SC.pick_scenes(script, voice, n=1, learned=[])[0]
    assert c["pre"] and c["t0"] > 20
    shots = [{"n": i + 1, "lines": [i + 1], "layers": [], "camera": "push"} for i in range(len(script["lines"]))]
    script["painted"] = {"shots": shots, "plans": [], "fields": {}}
    for s, (a, b) in zip(shots, PF.shot_times(script, voice)): s.update(t0=a, t1=b, secs=b - a)
    script["painted"]["plans"] = [{"w": 1920, "h": 1080, "fps": 30, "secs": s["secs"], "layers": [], "mark": i} for i, s in enumerate(shots)]
    c = dict(c, t0=c["t0"] + 1.0)
    TS._add_long(); TS._kept_film(tmp_path, script, voice)
    monkeypatch.setattr(SC, "_painted", lambda s: True)
    monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None)
    monkeypatch.setattr(SC, "pick_scenes", lambda *a, **k: [c]); monkeypatch.setattr(SC, "look_pick", lambda *a, **k: [dict(c)])
    monkeypatch.setattr(PC, "upright", lambda plans, shots, fields, first, last, folder=None: [copy.deepcopy(p) for p in plans[first:last]])
    seen = []
    monkeypatch.setattr(PC, "draw", lambda ups, folder, wd, out: seen.extend(ups) or open(out, "wb").close() or out)
    got = SC.run(TS.LID, TS.NOW)
    assert got["ok"], got
    (x, _y, lead), (a, b, n) = SC.pieces(voice, c)
    s = int(script["rows"][c["s"]]["line"])
    assert seen[0]["mark"] == s and seen[0]["secs"] == pytest.approx(lead, abs=.05)      # the deed stands under "What if"
    assert seen[1]["mark"] == c["i"] and seen[1]["trim"]["skip"] == pytest.approx(a - shots[c["i"]]["t0"], abs=.05)
    assert seen[1]["trim"]["at"] == pytest.approx(a, abs=.05)
    assert sum(p["secs"] for p in seen) == pytest.approx(lead + n, abs=.05)
    assert seen[-1]["mark"] <= c["j"]


def _fake_live(monkeypatch, fail=()):
    from whatifs import paintlive as PL
    drawn = []
    def stage(P, folder):
        if P.get("mark") in fail: raise RuntimeError("cannot be laid")
        return []
    monkeypatch.setattr(PL, "stage", stage)
    monkeypatch.setattr(PL, "draw", lambda P, layers, k, **kw: drawn.append((P.get("mark", "-"), k)) or np.zeros((32, 32, 3), np.uint8))
    return drawn


def _tiny(**k): return dict({"w": 32, "h": 32, "fps": 10, "secs": .3, "layers": [{"piece": "sky"}]}, **k)


def test_a_trimmed_shot_keeps_its_own_clock_and_its_mouth_follows_the_voice(tmp_path, monkeypatch):
    from whatifs import paintfilm as PF
    drawn = _fake_live(monkeypatch); mouth = []
    monkeypatch.setattr(PF, "_apply_mouth", lambda layers, voice, t, calls=(): mouth.append(round(t, 2)))
    monkeypatch.setattr(PF, "_voice_data", lambda wd, v: {"wave": [0.1]})
    d = str(tmp_path)
    PC.draw([_tiny(mark=1, trim={"skip": .5, "whole": 2.0, "at": 40.0})], d, d + "/w", d + "/o.mp4")
    assert [k for _m, k in drawn] == [5, 6, 7] and mouth == [40.0, 40.1, 40.2]


def test_one_shot_that_cannot_be_drawn_does_not_lose_the_short(tmp_path, monkeypatch):
    drawn = _fake_live(monkeypatch, fail=(2,)); d = str(tmp_path)
    PC.draw([_tiny(mark=1), _tiny(mark=2), _tiny(mark=3)], d, d + "/w", d + "/o.mp4")
    assert len(drawn) == 9 and os.path.exists(d + "/o.mp4")
    with pytest.raises(Exception): PC.draw([_tiny(mark=2)], d, d + "/w2", d + "/o2.mp4")      # no picture at all still stops


def _ink(ass, t):
    from whatifs import shortab as AB
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x00ff00:s=1080x1920:r=10:d=6", "-vf",
                          f"ass={ass}:fontsdir={AB.fonts_dir()},trim=start={t},setpts=PTS-STARTPTS", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3); ys, xs = np.where((v[..., 1] < 200) | (v[..., 0] > 50))
    return xs.min(), ys.min(), xs.max(), ys.max()


def _said(text, a=0.0):
    ws = text.split()
    return [{"line": 0, "who": "", "text": text, "start": a, "end": a + 4, "words": [{"w": w, "s": a + k * .5, "e": a + k * .5 + .5} for k, w in enumerate(ws)]}]


def test_the_hook_stands_over_the_captions(tmp_path):
    ass = SC.captions(_said("Every lie turns walls around today"), str(tmp_path / "c.ass"))
    top = _ink(ass, .2)[1]
    for hook in ("DOGS RULE THE WORLD", "EVERY LIE YOU TOLD TURNED", TH.GOOD):
        box = SC.hook_overlay(hook, str(tmp_path / "h.png"))[1]
        assert box[1] >= 1020 and box[3] < top, (hook, box, top)


def test_words_stay_out_of_the_right_button_column(tmp_path):
    box = SC.hook_overlay("EVERY BROKEN PROMISE FREEZES THE ROOM", str(tmp_path / "h.png"))[1]
    assert box[2] <= 918
    ass = SC.captions(_said("Everybody remembers something wonderful"), str(tmp_path / "c.ass"))
    assert _ink(ass, .2)[2] <= 918 and _ink(ass, 1.2)[2] <= 918


def test_a_runner_runs_inside_the_upright_picture(art):
    folder, fields, files = art
    names = ["k%d" % i for i in range(4)]
    files = dict(files, **{n: files["keeper_stand"] for n in names}); fields = dict(fields, **{n: fields["keeper_stand"] for n in names})
    sheet = {"id": "run1", "kind": "move", "stride": True, "facing": "right", "fields": [{"name": n} for n in names]}
    shot = {"n": 1, "secs": 3.0, "camera": "still", "layers": [{"place": "place_wide"}, {"stride": "run1", "from": [.1, .97], "to": [.8, .97], "size": "whole", "pace": "run"}]}
    up = PC.upright([PP.plan(shot, files, [sheet])], [shot], fields, 0, 1, folder=folder)[0]
    assert PS.check(up)
    L = next(L for L in up["layers"] if L.get("poses")); m = L["stride"]
    x0, x1 = m["start"][0], m["start"][0] + m["step"][0] * m["travel"]
    # RULES 13 (D2): a run that would cross the narrow picture before the shot ends is run on the spot, the ground going by under him
    assert m["treadmill"] and m["end"] == m["start"] and .2 <= x0 <= .8 and any("ground_scroll" in l for l in up["layers"]), m
    assert m["start"][1] * 1920 <= 1920 - PC.LOW_S + 1


def test_each_view_of_a_cut_shot_is_composed_as_itself(art):
    folder, fields, files = art
    one = {"secs": 2.0, "camera": "still", "layers": [{"place": "place_wide"}, {"alive": "keeper_stand", "size": "whole", "at": "centre"}]}
    two = {"secs": 2.0, "camera": "still", "layers": [{"place": "place_wide"}, {"face": "storm_speaking", "speaks": True}]}
    shot = {"n": 1, "secs": 4.0, "camera": "still", "layers": one["layers"], "cuts": [one, two]}
    plans = PP.plan(shot, files)
    up = PC.upright([plans], [shot], fields, 0, 1, folder=folder)
    alone = PC._transform(plans[1], dict(shot, **two), fields, folder)
    assert up[1]["layers"] == alone["layers"]


def test_the_stand_in_picture_takes_a_real_place(art):
    folder, fields, _f = art
    up = PC._safe_plan({"n": 1, "secs": 3.0, "layers": [{"alive": "storm_stand"}]}, fields, folder)
    assert os.path.basename(up["layers"][0]["pic"]).startswith("place")


def _sibling(title):
    core.store().append("Specials", [{"ts": core.iso(TS.NOW), "id": "SHSIB", "kind": "short", "title": title, "turns": f"story_scene_of={TH.LID};story_scene=1"}])


def test_two_shorts_of_one_film_never_share_a_title(monkeypatch):
    TH._rich(monkeypatch); script, voice, c = TH._film()
    _sibling(TH.GOOD_TITLE)
    ask, _calls = TH._fake({"hooks": [TH.GOOD], "titles": [TH.GOOD_TITLE, "Another brick story for the boss"]})
    assert SC.hook_words(script, voice, c, TH.LID, long_title=TH.LONG, ask=ask, recent=())["title"] == "Another brick story for the boss"


def test_the_fallback_title_is_not_the_siblings(setting):
    setting("SCENE_HOOKWORDS_ON", "FALSE"); script, voice, c = TH._film()
    first = SC.hook_words(script, voice, c, TH.LID, long_title=TH.LONG)["title"]
    _sibling(first.title())
    second = SC.title_of(TH.LONG, dict(c, **SC.hook_words(script, voice, c, TH.LID, long_title=TH.LONG)))
    assert second.lower() != first.lower()


def test_a_record_without_a_hook_adds_none():
    SC._keep("L1", {"made": [{"ep": "SH1", "about": {"open": "deed"}}, {"ep": "SH2", "hook": "A B C"}]}, TS.NOW)
    assert SC.recent_hooks() == ["A B C"]


def test_a_finished_cold_film_does_not_hold_up_the_others(monkeypatch):
    from whatifs import longcold as LC
    monkeypatch.setattr(LC, "scene_for", lambda: "LF1"); monkeypatch.setattr(SC, "on", lambda: True)
    monkeypatch.setattr(SC, "films", lambda now=None: [{"id": "LF2"}, {"id": "LF1"}])
    assert SC.due(TS.NOW) == "LF1"
    done = [{"ep": f"S{i}", "scene": i + 1} for i in range(SC.room(TS.NOW))]
    SC._keep("LF1", {"made": done}, TS.NOW)
    assert SC.due(TS.NOW) == "LF2"
    SC._keep("LF1", {"made": [], "no": "nothing to cut"}, TS.NOW)
    assert SC.due(TS.NOW) == "LF2"


def test_both_places_of_a_made_scene_count_as_taken(tmp_path, setting, monkeypatch):
    _road(tmp_path, setting, monkeypatch)
    script, voice = TS._rich_film(); TS._add_long(); TS._kept_film(tmp_path, script, voice)
    st = {"made": [], "now": None, "plan": [], "no": ""}; sc = SC.places(script["lines"])
    i = next(k for k in range(len(sc) - 1) if sc[k] != sc[k + 1])
    SC._closed(TS.LID, st, {"ep": "SHX", "scene": sc[i], "scenes": [sc[i], sc[i + 1]]}, TS.NOW, {"ok": True})
    got = []
    monkeypatch.setattr(SC, "pick_scenes", lambda s, v, taken=(), **k: got.extend(taken) or [])
    monkeypatch.setattr(SC, "choose", lambda *a, **k: None)
    SC.run(TS.LID, TS.NOW)
    assert sc[i + 1] in got


def test_a_painted_short_is_finished_without_the_stage_paper(tmp_path, monkeypatch):
    script, voice = TS._rich_film(); c = dict(SC.pick_scenes(script, voice, n=1, learned=[])[0], ep="SHP", hook="")
    monkeypatch.setattr(SC.SF, "_back", lambda *a, **k: {})
    monkeypatch.setattr(SC, "cut_sound", lambda s, parts, out, **k: out)
    from whatifs import voiceheard as VH
    monkeypatch.setattr(VH, "duck_file", lambda *a, **k: None); monkeypatch.setattr(VH, "check_file", lambda *a, **k: None)
    monkeypatch.setattr(SC, "join", lambda *a, **k: None); monkeypatch.setattr(SC, "_painted", lambda s: True)
    monkeypatch.setattr(SC, "paper", lambda *a: 1 / 0)
    class Reached(Exception): pass
    def reached(*a): raise Reached()
    monkeypatch.setattr(SC, "cover_second", reached)
    with pytest.raises(Reached): SC._finish("L", {}, c, {"title": "A long title"}, script, voice, str(tmp_path), str(tmp_path), "s.mp4", TS.NOW)


# ------------------------------------------------------------------ the hand card
def test_the_pinned_comment_of_the_hand_card_leads_to_the_long_film():
    core.store().append("Specials", [{"ts": core.iso(core.now_utc() - dt.timedelta(days=2)), "id": "LONG1", "kind": "setfilm", "format": "comic", "title": "What if kettles flew?", "yt_id": "vidLONG1234", "status": "POSTED"}])
    rec = {"id": "SHH", "kind": "short", "title": "The kettle left", "premise": "What if kettles flew?", "hook": "story", "turns": "story_scene_of=LONG1;story_scene=1"}
    core.store().append("Specials", [dict(rec, ts=core.iso(core.now_utc()))])
    assert "https://youtu.be/vidLONG1234" in SH._hand_comment(rec)


def test_a_title_with_pin_inside_keeps_the_comment_line():
    rec = {"id": "SHH2", "kind": "short", "title": "The spinning pink kettle", "premise": "What if kettles spun?", "file": "drive:F"}
    assert "First comment, then pin it:" in SH.hand_text(rec).split("\n")


# ------------------------------------------------------------------ Meta
DEAD = {"error": {"message": "expired", "code": 190}}


@pytest.fixture
def meta(monkeypatch, setting):
    setting("IG_TRIAL_REELS_ON", "FALSE"); setting("IG_USER_ID", "IGU")
    m = types.SimpleNamespace(get={"status_code": "FINISHED"}, post={"id": "M1"}, media=[], gets=0)
    def answer(v):
        if isinstance(v, Exception): raise v
        return types.SimpleNamespace(json=lambda: v, status_code=200, text="")
    def get(url, params=None, **k):
        m.gets += 1
        if url.endswith("/media"): return answer(m.media if isinstance(m.media, dict) else {"data": m.media})
        return answer(m.get.pop(0) if isinstance(m.get, list) else m.get)
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "_meta_key", lambda: "k"); monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    monkeypatch.setattr(PUB.requests, "get", get); monkeypatch.setattr(PUB.requests, "post", lambda url, **k: answer(m.post))
    return m


def _box(hours=0, **k): return dict({"container": "C1", "at": core.iso(core.now_utc() - dt.timedelta(hours=hours)), "caption": "cap"}, **k)


@pytest.mark.parametrize("platform,waiting,post", [("instagram", False, False), ("facebook", False, False), ("instagram", True, False), ("instagram", True, True)])
def test_a_dead_key_met_while_asking_is_known(meta, platform, waiting, post):
    if post: meta.post = DEAD
    else: meta.get = DEAD
    with pytest.raises(MK.Rejected): PUB.reel_out(platform, _box(**({"waiting": True} if waiting else {})))


def test_a_dead_key_met_in_the_list_is_marked(meta):
    meta.media = DEAD
    with pytest.raises(PUB.Unsure): PUB.reel_there("instagram", ["cap"], core.now_utc())
    assert MK.dead(MK.PAGE, platform="instagram") and not MK.dead(MK.PAGE, platform="facebook")      # job 107 (2): the platform whose call was refused


def test_a_kept_container_that_no_longer_answers_after_a_day_is_settled(meta):
    meta.get = {"error": {"code": 100}}
    with pytest.raises(PUB.Unsure): PUB.reel_out("instagram", _box(2, waiting=True))
    meta.media = [{"id": "M7", "caption": "cap"}]
    assert PUB.reel_out("instagram", _box(25, waiting=True)) == "M7"


def test_one_lost_poll_does_not_drop_the_container(meta):
    meta.get = [requests.ConnectionError("gone"), {"status_code": "FINISHED"}]
    assert PUB._ig_finish("IGU", "C1") == "M1"


@pytest.mark.parametrize("status", [{"video_status": "ready", "publishing_phase": {"status": "error"}}, {"video_status": "expired"}, {"video_status": "upload_failed"}])
def test_a_facebook_reel_that_failed_to_publish_is_no_success(meta, status):
    meta.get = {"status": status}
    with pytest.raises(RuntimeError): PUB._fb_wait("V1", tries=2)


@pytest.mark.parametrize("err", ["{'code': 32}", "{'code': 613}", "{'code': 80001}", "{'code': 80002}", "{'code': 9, 'error_subcode': 2207042}"])
def test_metas_rate_limits_do_not_end_a_reel(err):
    assert REL._passing(RuntimeError("IG container: {'error': " + err + "}"))
    assert not REL._passing(RuntimeError("IG container: {'error': {'code': 9}}"))


def test_the_renewal_steps_ask_for_the_right_the_plays_need():
    assert "instagram_manage_insights" in MK.STEPS[MK.PAGE]


# ------------------------------------------------------------------ bait clips
def test_a_moment_named_by_its_word():
    script, voice = TB.film(deeds=())
    script["paper"]["moments"] = [{"line": 10, "word": "kettle"}]
    c = BC.pick(script, voice)
    assert c and c["deed"] == 10 and TB.at(10) < c["t0"] < TB.at(10) + 1


def test_a_stage_action_is_a_deed():
    script, voice = TB.film(deeds=())
    script["rows"][10]["who"] = [{"person": "hero", "action": "jump"}]
    assert BC.pick(script, voice)["deed"] == 10


def test_of_two_deeds_at_one_second_the_stronger_opens():
    script, voice = TB.film(deeds=())
    script["lines"][10]["strike"] = True; script["rows"][10]["who"][0]["pose"] = "wave"
    assert BC.pick(script, voice)["deed_name"] == "strike"


def test_each_cut_view_has_its_own_focus():
    pl = lambda x: {"w": 1920, "h": 1080, "secs": 2.5, "layers": [{"pic": "y.png"}, {"pic": "a.png", "near": .5, "shift": [x, 0.0]}]}
    cut = lambda at: {"secs": 2.5, "layers": [{"place": "y"}, {"alive": "a1", "at": at}]}
    script = {"painted": {"fields": {}, "shots": [{"n": 1, "t0": 0, "t1": 5, "secs": 5, "layers": cut("left")["layers"], "cuts": [cut("left"), cut("right")]}], "plans": [[pl(-.18), pl(.18)]]}}
    w = BC.focus_windows(script, None, 0.0, 5.0)
    assert len(w) == 2 and w[0][2] < .45 and w[1][2] > .55 and w[0][1] == pytest.approx(2.5)


def _bait(tmp_path, monkeypatch, setting):
    from whatifs import publicdoor as DOOR
    setting(BC.SETTING, "TRUE"); fid = TB._seed_film(); f = tmp_path / "b.mp4"; f.write_bytes(b"clip")
    monkeypatch.setattr(BC, "_ensure_clip", lambda *a, **k: (str(f), {"t0": 0, "t1": 14}, {"title": "t"}, "cap"))
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); monkeypatch.setattr(DOOR, "ask", lambda *a, **k: None)
    return fid


def test_a_bait_clip_is_never_posted_twice_after_a_lost_answer(tmp_path, monkeypatch, setting):
    fid = _bait(tmp_path, monkeypatch, setting); sent = []
    def ig(*a, before=None, **k):
        sent.append(1); before({"container": "C1", "at": core.iso(TB.NOW), "caption": "cap"})
        if len(sent) == 1: raise PUB.Unsure("no answer")
        return "IG2"
    monkeypatch.setattr(PUB, "ig_reel", ig); monkeypatch.setattr(PUB, "fb_reel", lambda *a, **k: "FB1")
    assert not BC.post(fid, TB.NOW, force=True)["ok"]
    monkeypatch.setattr(PUB, "reel_out", lambda p, box: "IG1")
    got = BC.post(fid, TB.NOW, force=True)
    assert got["ok"] and got["ig"] == "IG1" and got["fb"] == "FB1" and len(sent) == 1


def test_a_film_without_a_bait_clip_gives_way_to_the_next(tmp_path, monkeypatch, setting):
    fid = _bait(tmp_path, monkeypatch, setting)
    monkeypatch.setattr(BC, "_ensure_clip", lambda *a, **k: (None, None, None, None))
    monkeypatch.setattr(BC, "films", lambda now=None: [{"id": fid}, {"id": "NEXT"}])
    assert BC.due(TB.NOW) == fid
    BC.run(fid, TB.NOW)
    assert BC.due(TB.NOW) == "NEXT"
    later = TB.NOW
    for _ in range(6):
        later += dt.timedelta(days=1)
        if BC.due(later) == fid: BC.run(fid, later)
    assert BC.due(later + dt.timedelta(days=5)) == "NEXT"


# ------------------------------------------------------------------ clips
def test_a_test_winner_that_lost_its_licence_loses_its_seat(monkeypatch, setting):
    from whatifs import clips as CL, steward as STW
    from tests import test_v12_ms1 as TM
    rows = [TM._row(TM.RANKED, .05, elo=1200, ci=10), TM._row(TM.WIN, lic="research")]
    setting("CLIP_VALUE_ON", "TRUE"); setting("FAL_HERO_MODEL", TM.WIN)
    moved = []
    monkeypatch.setattr(CL, "refresh", lambda rows_=None, **k: k.get("rows") or rows)
    monkeypatch.setattr(CL, "choice", lambda **k: {"row": rows[0], "fits": True, "why": "x"})
    monkeypatch.setattr(CL, "ladder", lambda: False)
    monkeypatch.setattr(STW, "won_paid_test", lambda *a, **k: True)
    monkeypatch.setattr(STW, "switch", lambda role, to, *a, **k: moved.append(to["id"]))
    CL.review()
    assert moved == [TM.RANKED]

def test_a_reel_of_a_film_put_up_by_hand_survives_one_failed_write(monkeypatch):
    from whatifs import ladder as LAD, shown as SHOWN
    vid = "AbCdEfGh_-1"; now = core.now_utc()
    core.store().append("Specials", [{"ts": core.iso(now), "id": "SHK", "kind": "short", "status": SH.TRIAL_KEPT, "yt_id": vid, "slate": "story:x", "made": core.iso(now)}])
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {vid: {"status": {"privacyStatus": "public"}, "snippet": {"publishedAt": core.iso(now)}}})
    monkeypatch.setattr(LAD, "went_public", lambda *a: True); monkeypatch.setattr(SH, "_too_late", lambda *a: None)
    real, calls = REL.put_up, []
    def flaky(*a):
        calls.append(1)
        if len(calls) == 1: raise RuntimeError("the Sheet is away")
        real(*a)
    monkeypatch.setattr(REL, "put_up", flaky)
    with pytest.raises(RuntimeError): SH.posted_by_hand(now)
    assert SH.posted_by_hand(now) == 1
    assert {r["platform"] for r in REL.records("SHK")} >= {"youtube", "instagram", "facebook"}
