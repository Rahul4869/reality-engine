"""1 Jan 2027: a long film lives on 6 s after its last word, comes nearer to faces and blows, has captions a person can read, and leads on by words that work. Offline, made-up stories only."""
import copy, datetime as dt, json, os
import cv2, numpy as np
import pytest
from whatifs import core, comiccheck as CC, comicfilm as CF, filmlaws as FL, ladder as LAD, paintalive as PA, paintfilm as PF, paintlive as PL, publish as PUB, release as REL, render as RN, scenecut as SC, seo as SEO

NOW = core.now_utc()
ASK = "Subscribe, or the kettle tells him"
SCENE_S = 5.0


def told(n=12, seconds=100.13, last=100.0, faces=True, **cam):
    """A told film as paintalive.lay leaves it: every scene one clip of its own; a face at the same place in every clip."""
    step = seconds / n; plans, shots, words, lines, marks = [], [], [], [], {}
    for i in range(n):
        plans.append({"layers": [{"pic": f"s{i}.png", "near": 0, "fields": [], "size": 1.0, "film": {"pic": f"c{i}.mp4", "t0": 0.0, "skip": 0.0, "speed": 1.0}}], "was": [{"pic": f"s{i}.png"}], "cam": {"push": [1, 1], **cam}, "secs": round(step, 3)})
        t0, t1 = round(i * step, 3), round((i + 1) * step, 3) if i < n - 1 else seconds; shots.append({"lines": [i + 1], "t0": t0, "t1": t1})
        words += [{"w": "word", "t0": t0 + .1, "t1": t1 - .4 if i < n - 1 else last}]; lines.append({"first": i, "last": i, "who": ""}); marks[f"c{i}.mp4"] = [[round(k * .25, 2), .3, .4, .08] for k in range(int(step / .25) + 2)]
    script = {"paper": {"sub_ask": ASK}, "lines": [{"say": "word"} for _ in range(n)], "rows": [], "painted": {"plans": plans, "shots": shots, "faces": marks if faces else {}}}
    return script, {"seconds": seconds, "clock": {"words": words, "lines": lines}, "units": []}


# ------------------------------------------------------------------ the tail
def test_a_film_whose_last_word_ends_at_100_lasts_106_and_its_story_is_measured_without_the_tail():
    s, v = told(); before = PF.segments(s, v); assert before[-1]["to"] / before[-1]["fps"] == pytest.approx(100.13, abs=.05)
    assert PF.lives_on(s, v) == 106.0 and PF.whole(s, v)["seconds"] == 106.0 and v["seconds"] == 100.13      # its law, looks and money read v
    got = PF.segments(s, v); fps = got[0]["fps"]; assert got[-1]["to"] / fps == pytest.approx(106.0, abs=.04) and len(got) == len(before) and [g["to"] for g in got[:-1]] == [g["to"] for g in before[:-1]]
    assert sum(g["frames"] for g in got) == got[-1]["to"] and PF.shot_times(s, v)[-1][1] == 100.13      # no word, blow or scene moved
    assert FL.END_AFTER_S == 2.5


def test_the_ask_stands_five_seconds_and_never_before_the_last_word():
    s, v = told(); PF.lives_on(s, v); got = PF.segments(s, v); fps = got[0]["fps"]; asks = [(g, q) for g in got for q in g["plan"].get("letters") or []]
    assert asks and all(q["text"] == ASK and g is got[-1] and g["shot_from"] / fps + q["t0"] == pytest.approx(101.0, abs=.05) for g, q in asks)
    assert asks[-1][1]["quad"][0] == [0.36, 0.80] and asks[-1][1]["quad"][2] == [0.80, 0.875]


def test_a_film_begun_before_ends_as_it_was_begun_and_the_mark_is_made_once():
    s, v = told(); s["painted"].pop("faces"); got = PF.segments(s, v); fps = got[0]["fps"]
    assert PF.whole(s, v) is v and got[-1]["to"] == round(100.13 * fps) and got[-1]["plan"]["letters"][-1]["quad"][0] == [0.27, 0.80] and PF.segments(s, v) == got
    PF.lives_on(s, v); to = s["painted"]["tail_to"]; PF.lives_on(s, dict(v, clock={**v["clock"], "words": [{"w": "x", "t0": 0, "t1": 3.0}]})); assert s["painted"]["tail_to"] == to
    assert PF.lives_on({"painted": {"plans": []}}, v) == 0.0 and PF.lives_on({}, v) == 0.0


def test_the_last_picture_goes_on_moving_and_nothing_jumps_where_the_last_word_ends(tmp_path):
    w = cv2.VideoWriter(str(tmp_path / "c.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, (320, 180))
    for i in range(120): f = np.full((180, 320, 3), 60, np.uint8); cv2.rectangle(f, (20 + i, 60), (80 + i, 120), (40, 200, 240), -1); w.write(f)
    w.release(); cv2.imwrite(str(tmp_path / "s0.png"), np.full((180, 320, 3), 60, np.uint8)); s, v = told(1, 4.73, 4.6)
    s["painted"]["plans"][0]["layers"][0]["film"]["pic"] = "c.mp4"; s["painted"]["faces"] = {}; PF.lives_on(s, v); seg = PF.segments(s, v)[-1]; fps, end = seg["fps"], seg["frames"]; plan = {**copy.deepcopy(seg["plan"]), "w": 320, "h": 180, "fps": fps, "letters": []}
    assert end == round(10.6 * fps); layers = PL.stage(plan, str(tmp_path)); n0 = round(4.73 * fps); pics = {n: PL.draw(plan, layers, n).astype(int) for n in [*range(n0 - 3, n0 + 4), *range(n0 + 9, end, 9)]}
    step = lambda a, b: float(np.abs(pics[a] - pics[b]).mean()); N = sorted(pics)
    assert max(step(a, a + 1) for a in range(n0 - 3, n0 + 3)) < 3.0      # no jump at the seam
    assert all(step(a, b) > .15 for a, b in zip(N[7:], N[8:])), "a part of the tail stands still"
    from whatifs import paintshot as PS; PS.check(plan)


def test_the_music_is_gone_over_five_seconds_and_the_check_takes_the_tail_for_no_fault(tmp_path, monkeypatch):
    import soundfile as sf
    s, v = told(1, 4.73, 4.6); PF.lives_on(s, v); p = str(tmp_path / "m.wav"); r = 8000; sf.write(p, np.full((int(10.6 * r), 2), .5, np.float32), r)
    assert PF.music_goes(p, s, v); x, _ = sf.read(p); at = lambda t: abs(x[int(t * r), 0])
    assert at(5.5) == pytest.approx(.5, abs=.01) and .2 < at(8.1) < .4 and at(10.5) < .01 and not PF.music_goes(p, {"painted": {}}, v)
    import inspect; src = inspect.getsource(CF.sound); assert src.index("PFt.whole(script, v)") < src.index("MM.ready") and src.index("AB.master(") < src.index("PFt.music_goes")
    assert "PFm.lives_on(script, v)" in inspect.getsource(CF.make) and 'rec.get("tail")' in inspect.getsource(CC.code_faults)


# ------------------------------------------------------------------ the near cuts
def test_a_told_film_is_seen_nearer_in_about_a_third_of_its_scenes_never_two_alike_in_a_row(monkeypatch):
    s, v = told(24, 120.13, 120.0); monkeypatch.setattr(PF, "_heights", lambda *a: {6: (True, 5, 30.0, 35.0, 32.5, True, 0.0), 13: (False, 2, 65.1, 70.0, 67.4, True, 0.0)})
    got = PF.as_cut(s, v); near = {i: x["near_cut"] for i, x in enumerate(got) if x.get("near_cut")}
    assert 6 <= len(near) <= 8 and near[6][0] == near[13][0] == "blow" and 23 not in near and set(near) & {0, 1}, near
    assert all(not (i + 1 in near and near[i][0] == near[i + 1][0]) for i in near)
    for i, (_how, cut) in near.items():
        K = got[i]["cam"]["keys"]; z = PL.cam_at(got[i]["cam"], cut - .01)[2], PL.cam_at(got[i]["cam"], cut + .01)[2]; assert 1.24 <= z[1] / z[0] <= 1.36 and cut >= .8 and K[-1][0] - cut >= .8
        assert got[i]["layers"] == s["painted"]["plans"][i]["layers"]      # the same clip runs on
    assert [(g["from"], g["to"]) for g in PF.segments(s, v)] == [(g["from"], g["to"]) for g in PF.segments(told(24, 120.13, 120.0, faces=False)[0], v)] and "near_cut" not in s["painted"]["plans"][6]


@pytest.mark.parametrize("way", [[], [[k * .25, .1 + .02 * k, .4, .08] for k in range(24)], [[k * .25, .3, .4, .08] for k in range(12)]])
def test_no_near_cut_where_the_head_moves_goes_or_is_not_found(way):
    s, v = told(6, 30.13, 30.0); s["painted"]["faces"] = {k: way for k in s["painted"]["faces"]}
    assert PF.as_cut(s, v) == s["painted"]["plans"]


def _clip(path, move=0.0, face=True):
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (960, 540))
    for i in range(96):
        f = np.full((540, 960, 3), (90, 50, 30), np.uint8); x = int(300 + move * i)
        if face: cv2.circle(f, (x, 220), 60, (150, 185, 235), -1); cv2.ellipse(f, (x - 18, 215), (6, 10), 0, 0, 360, (15, 15, 15), -1); cv2.ellipse(f, (x + 18, 215), (6, 10), 0, 0, 360, (15, 15, 15), -1)
        w.write(f)
    w.release()


def test_our_round_headed_people_are_found_in_a_clip_and_every_machine_reads_the_same(tmp_path, monkeypatch):
    from whatifs import headseen as HS
    _clip(tmp_path / "c0.mp4"); _clip(tmp_path / "c1.mp4", face=False); way = HS.track(str(tmp_path / "c0.mp4")); assert len(way) >= 14 and all(abs(q[1] - .3125) < .01 and abs(q[2] - .407) < .02 for q in way) and HS.track(str(tmp_path / "c1.mp4")) == []
    s, v = told(2, 10.13, 10.0); s["painted"].pop("faces"); kept = []; monkeypatch.setattr(PF, "_dump", lambda *a: kept.append(1)); monkeypatch.setattr(PA, "fetch", lambda *a: None)
    assert PF.near_marks({"id": "X"}, s, str(tmp_path)) and s["painted"]["faces"] == {"c0.mp4": way, "c1.mp4": []} and kept == [1] and not PF.near_marks({"id": "X"}, s, str(tmp_path)) and kept == [1]
    s["painted"].pop("faces"); monkeypatch.setattr(HS, "track", lambda p: 1 / 0); assert PF.near_marks({"id": "X"}, s, str(tmp_path)) is False      # never a stop


# ------------------------------------------------------------------ the captions
def said(text, at=0.0, step=.3, who=""):
    ws = [{"w": w, "s": round(at + i * step, 3), "e": round(at + (i + 1) * step - .02, 3)} for i, w in enumerate(text.split())]; return {"who": who, "text": text, "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws}


def test_captions_part_where_the_voice_parts_and_leave_no_word_alone(tmp_path):
    got = RN.captions({"units": [said("A mile of lightning, straight at your chest.")]}); assert len(got) == 1 and got[0][2].replace("\n", " ") == "A mile of lightning, straight at your chest."
    got = RN.captions({"units": [said("The kettle sings whenever somebody lies in this house, and nobody has told the new man who sleeps upstairs, but he has begun to listen at the door.")]})
    for a, b, t in got: assert len(t.split()) > 1 and all(len(x) <= 42 for x in t.split("\n")) and t.count("\n") <= 1 and 1.0 <= b - a <= 6.0
    p = RN.srt({"units": [said("Caf\u00e9 lights go out.")]}, str(tmp_path / "a.srt")); assert "Caf\u00e9" in open(p, encoding="utf-8").read()


def test_a_person_of_the_story_is_named_where_he_begins_and_the_narrator_never():
    u = [said("He asks the sea.", 0, who="NARRATOR"), said("Why am I sitting?", 3, who="Sea god"), said("Who built this chair?", 6, who="Sea god"), said("Nobody answers him.", 9), said("You did, father.", 12, who="Mina")]
    assert [t for _a, _b, t in RN.captions({"units": u})] == ["He asks the sea.", "SEA GOD: Why am I sitting?", "Who built this chair?", "Nobody answers him.", "MINA: You did, father."]
    assert CF.line_units([{"say": "Go now", "who": "Mina"}], {"words": [{"w": "Go", "t0": 0, "t1": .2}, {"w": "now", "t0": .2, "t1": .5}], "lines": [{"first": 0, "last": 1}]})[0]["who"] == "Mina"


def test_three_minutes_of_talk_have_no_caption_under_a_second_and_no_two_at_once():
    u, t = [], 0.0
    for i in range(60):
        x = said(["Stop.", "What did you hear, and when?", "The harbour bell rings twice before the tide turns on them all.", "No."][i % 4], t, .28); u.append(x); t = x["end"] + (.05 if i % 3 else .6)
    got = RN.captions({"units": u}); assert min(b - a for a, b, _ in got) >= 1.0 - 1e-6 and max(b - a for a, b, _ in got) <= 6.0 + 1e-6
    assert all(q[0] >= p[1] - 1e-6 and not 1e-6 < q[0] - p[1] < .1 - 1e-6 for p, q in zip(got, got[1:])) and " ".join(t.replace("\n", " ") for *_x, t in got).split() == " ".join(x["text"] for x in u).split()


# ------------------------------------------------------------------ what leads on
class R:
    def __init__(s, code, body): s.status_code, s.body, s.text = code, body, json.dumps(body)
    def json(s): return s.body


def test_a_film_goes_to_the_head_of_its_list_a_part_2_behind_its_part_1_and_a_sorted_list_takes_it_without_a_place(monkeypatch):
    sent, sorted_ = [], [False]
    def post(url, json=None, **k): sent.append(json["snippet"]); return R(400, {"error": "manualSortRequired"}) if sorted_[0] and "position" in json["snippet"] else R(200, {"id": "x"})
    get = lambda url, **k: R(200, {"items": [{"snippet": {"position": 3}}]} if "videoId=P1" in url else {"items": [{"id": "PL9", "snippet": {"title": "Tales"}}]})
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(PUB, "requests", type("Q", (), {"get": staticmethod(get), "post": staticmethod(post)})); monkeypatch.setattr(PUB, "LISTS", {})
    assert PUB.yt_playlist("V1", "Tales") and sent[-1]["position"] == 0 and PUB.yt_playlist("P2", "Tales", behind="P1") and sent[-1]["position"] == 4
    sorted_[0] = True; assert PUB.yt_playlist("V2", "Tales") and "position" not in sent[-1] and len(sent) == 4 and PUB.yt_list_id("Tales") == "PL9"


def test_the_next_film_plays_inside_the_list_and_a_list_not_read_changes_nothing():
    text = SEO.with_next_line("first line\n\nrest", "NEW", lst="PL9"); assert "The next film: https://www.youtube.com/watch?v=NEW&list=PL9" in text and SEO.with_next_line(text, "NEW") == text
    assert "v=OTHER" in SEO.with_next_line(text, "OTHER") and SEO.with_next_line(text, "NEW", part2=True) != text


def _long(vid="VIDLONG1", posted=True):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=5)), "id": "SCLONG", "kind": "setfilm", "title": "What If A Kettle Told The Truth?", "yt_id": vid, "status": "POSTED" if posted else "APPROVED"}])


def test_under_a_short_the_long_film_is_named_and_no_dead_address_stands(monkeypatch, setting):
    monkeypatch.setattr(SC, "long_of", lambda r: "VIDLONG1"); row = {"id": "SH1", "kind": "short", "slate": "story:X1", "title": "Mina and the tide", "script": "Mina counted the tide.\nThe bell rang twice.\nWould you wait?"}
    assert "youtu.be" not in REL.texts(row)["youtube"]["description"] and "Full film" not in REL.texts(row)["youtube"]["description"]      # not public yet: no line
    _long(); setting("CHANNEL_HANDLE", "@our_tales"); t = REL.texts(row); d = t["youtube"]["description"]; assert "Full film on @our_tales: What If A Kettle Told The Truth?" in d.split("\n") and "youtu.be" not in d and REL.text_issues("youtube", d) == []
    assert "Full story: https://youtu.be/VIDLONG1" in t["facebook"]["description"] and REL.text_issues("facebook", t["facebook"]["description"]) == []
    setting("CHANNEL_HANDLE", ""); assert "Full film on this channel: What If A Kettle Told The Truth?" in REL.texts(row)["youtube"]["description"].split("\n")
    assert REL.text_issues("youtube", "Full film on @x_y: see https://example.com") and REL.text_issues("youtube", "Full film on @our_tales: One\nFull film on @our_tales: https://a.b")


def test_the_first_comment_under_a_short_names_the_film_too(setting):
    _long(); setting("CHANNEL_HANDLE", "our_tales"); r = {"id": "S1", "premise": "What if Earth stopped spinning", "title": "Still"}
    said_ = LAD.own_text(r, *LAD._named(r, "https://youtu.be/VIDLONG1", "Full story: ", NOW)); assert said_.endswith("\n\nFull film on @our_tales: What If A Kettle Told The Truth?") and "http" not in said_
    assert LAD._named(r, "https://youtu.be/NOBODY12", "Full story: ", NOW) == ("", "Full story: ") and LAD._named(r, "", "", NOW) == ("", "")


def test_the_deal_is_read_at_a_glance():
    d = FL.deal_of({"claim": "You would throw out a kettle that sings at every lie.", "ask": "Which goes first in your house?", "a": "the kettle", "b": "the lies", "for": "It woke the whole street.", "against": "It was right every time."})
    got = FL.deal_words(d); assert got == "THE KETTLE or THE LIES: You would throw out a kettle that sings at every lie." and len(got.split()) <= 20
    long_ = FL.deal_words(dict(d, claim=" ".join(["word"] * 30))); assert len(long_.split()) <= 20 and "THE KETTLE or THE LIES?" in long_ and FL.deal_words({k: d[k] for k in ("claim", "ask")}) == "Which goes first in your house?"
