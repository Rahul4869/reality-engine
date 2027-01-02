"""JOB 109: every Short out of a long film ends with a teaser for that film (whatifs/filmteaser.py). Offline, WI_FAKE=1, an invented film of drawn moving test pictures."""
import collections, datetime as dt, json, os, re, subprocess

import numpy as np
import pytest
from whatifs import core, filmteaser as FT, lifetime as LIFE, models as M, publish as PUB, scenecut as SC, setfilm as SF
from tests.test_scenecut_26dec import LID, NOW, LINE_S, GAP, _long, road      # noqa: F401 (road is the scene's whole way, with its drawer stood in)

N = 30
SAYS = {3: "Who will catch the falling kettle?", 4: "It lands on the roof.", 5: "The kettle falls toward the dark street.", 6: "Who is at the door?"}


def film(n=N, says=SAYS, tom=(6,)):
    """n lines of 3.6 s by the narrator (line 6 by TOM); 0 wishes, 14 asks and 15 answers, 22 is the film's answer. Lines 0-7 kitchen, 8-19 garden, the rest roof."""
    place = lambda i: "kitchen" if i < 8 else "garden" if i < 20 else "roof"
    say = [f"Then the kettle moves a little on the table {i}." for i in range(n)]
    say[0] = "What if your kettle could fly?"; say[14], say[15] = "So who will pour the tea now?", "The cat will, and it does it well."
    for k, v in says.items(): say[k] = v
    lines = [{"say": s, "who": "TOM" if i in tom else "", "place": place(i), "answer": i == 22} for i, s in enumerate(say)]
    words, ls, us = [], [], []
    for i, s in enumerate(say):
        a = i * (LINE_S + GAP); w = s.split(); d = LINE_S / len(w); first = len(words)
        got = [{"w": x, "s": round(a + k * d, 3), "e": round(a + (k + 1) * d, 3)} for k, x in enumerate(w)]
        who = lines[i]["who"] or "NAR"
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]; ls.append({"first": first, "last": len(words) - 1, "who": who}); us.append({"line": i, "who": lines[i]["who"], "start": got[0]["s"], "end": got[-1]["e"], "words": got})
    rows = [{"line": i, "word": 0, "kind": "scene", "place": place(i), "set": place(i), "camera": {"size": "waist", "on": "all", "move": "still"},
             "who": [{"person": "TOM", "action": "run" if i == 2 else "talk", "face": "scared" if i == 2 else "calm", "at": "a"}, {"person": "ANN", "action": "listen", "face": "calm", "at": "b"}]} for i in range(n)]
    return {"lines": lines, "rows": rows, "paper": {"moments": []}, "plan": {}, "drawer": "stage"}, {"seconds": words[-1]["t1"], "units": us, "clock": {"words": words, "lines": ls}}


def short(i=12, j=18, ep="SH1"):
    return {"ep": ep, "i": i, "j": j, "t0": i * (LINE_S + GAP), "t1": j * (LINE_S + GAP) + LINE_S, "w": 0, "s": i}


def picker(word="catch", seen=None):
    """The cheap look stood in: it picks the candidate that holds `word`, and counts itself."""
    seen = seen if seen is not None else []
    def ask(role, system, prompt):
        seen.append(role); got = [int(m[1]) for m in re.finditer(r"\[(\d+)\] ([^\n]*)", prompt) if word in m[2]]
        return {"pick": got[0] if got else None}
    return ask, seen


@pytest.fixture
def on(setting):
    setting("SCENE_TEASER_ON", "TRUE"); setting("SCENE_TEASER_S", "4")


def plan(p=None, st=None, total=None, src="/nowhere", status="public", ask=None, moves=lambda *a: 9.0, fetch=None, keep=None):
    script, voice = film(); p = p or short(); total = total if total is not None else p["t1"] - p["t0"]
    return FT.plan(LID, st or {"made": []}, p, {"id": LID, "title": "What if your kettle could fly?", "yt_id": "v1"}, script, voice, src, total, keep=keep, now=NOW, ask=ask or picker()[0], fetch=fetch, moves=moves, status=status), p


# ------------------------------------------------------------------ the sentence
def test_the_sentence_is_the_narrator_s_own_alone_understood_early_and_open():
    script, voice = film(); got = FT.sentences(script, voice, short())
    lines = [c["line"] for c in got]
    assert 3 in lines and 5 in lines      # a question; a danger it does not solve
    assert 6 not in lines                 # TOM says it, not the narrator
    assert 4 not in lines                 # "It" before its person: not understood without the film
    assert not set(lines) & set(range(12, 19))      # in this Short
    assert all(c["t1"] <= FT.EARLY * voice["seconds"] for c in got) and all(SAY_OK(c) for c in got)
    assert [c["line"] for c in FT.sentences(script, voice, short(), used=[3])].count(3) == 0      # another teaser of this film has it
    assert lines.index(3) < lines.index(5) and len(got) <= FT.LOOK_MOST      # a question goes first

def SAY_OK(c): return FT.SAY_S[0] <= c["t1"] - c["t0"] <= FT.SAY_S[1]

def test_a_solved_danger_a_late_line_and_a_line_of_the_answer_are_no_teaser():
    script, voice = film(says={**SAYS, 5: "The kettle falls, but the cat saved it.", 27: "Who will fly the kettle home?"})
    lines = [c["line"] for c in FT.sentences(script, voice, short())]
    assert 5 not in lines and 27 not in lines and 22 not in lines and FT.opens_up({"say": "Who is there?", "answer": True}) is False


# ------------------------------------------------------------------ the ways of the picture, the look, when there is none
def test_the_first_short_of_a_film_has_only_the_film_s_own_scene_as_a_window(on):
    ask, seen = picker(); t, p = plan(ask=ask)
    assert t["way"] == "c" and seen == ["flash"] and t["line"] == 3 and p["tease"] is t
    a, b = t["film_at"], t["film_at"] + t["s"]; q = short()
    assert not (b > q["t0"] and a < q["t1"]) and b <= FT.EARLY * film()[1]["seconds"]      # not this Short, never the last fifth
    assert not (b > 22 * 4.0 and a < 22 * 4.0 + LINE_S)      # never its answer
    assert FT.LEAST_S <= t["s"] <= FT.MOST_S and t["at"] == pytest.approx(q["t1"] - q["t0"])

def test_the_second_short_ends_on_the_upright_scene_made_for_the_first(on, monkeypatch, tmp_path):
    first = {"ep": "SH0", "kept": {"t0": 32.0, "t1": 60.0, "ep": "SH0"}}
    monkeypatch.setattr(SF, "_rows", lambda p: {"silent": {}} if p["id"] == "SH0" else {})
    t, _p = plan(p=short(16, 21, "SH1"), st={"made": [first]}, fetch=lambda ep, src: str(tmp_path / f"{ep}.mp4"))
    assert t["way"] == "a" and t["ep"] == "SH0" and t["film_at"] == pytest.approx(32.0 + t["skip"]) and t["film_at"] + t["s"] <= FT.EARLY * film()[1]["seconds"]

def test_a_tall_painting_of_another_short_stands_in_when_its_moving_scene_is_gone(on, monkeypatch, tmp_path):
    os.makedirs(tmp_path / "up"); (tmp_path / "up" / "up_01.png").write_bytes(b"png")
    first = {"ep": "SH0", "kept": {"t0": 32.0, "t1": 60.0, "flow_up": {"fields": {"up_01": "up/up_01.png"}}}}
    monkeypatch.setattr(SF, "_rows", lambda p: {})
    t, _p = plan(p=short(16, 21, "SH1"), st={"made": [first]}, src=str(tmp_path), fetch=lambda *a: "")
    assert t["way"] == "b" and t["pic"] == "up/up_01.png"

def test_no_narrator_line_fits_or_the_look_fails_the_teaser_is_the_scene_and_its_sound_alone(on):
    seen = []; t, _p = plan(ask=lambda *a: (seen.append(1), (_ for _ in ()).throw(RuntimeError("no answer")))[1])
    assert t["way"] == "c" and t["line"] is None and t["look"]["asked"] is True and len(seen) == 1
    script, voice = film(says={0: "The kettle wakes up.", 3: "Then the kettle sits.", 5: "Then the kettle sits again."})
    seen2 = []; t2 = FT.plan(LID, {"made": []}, short(), {"id": LID, "yt_id": "v"}, script, voice, "/x", 27.6, now=NOW, ask=lambda *a: seen2.append(1), moves=lambda *a: 9.0, status="public")
    assert t2["way"] == "c" and t2["line"] is None and len(seen2) == 1 and t2["ask"] == ""      # no line opens up: the look is asked for a question, and its silence leaves the scene alone

def test_no_room_in_the_film_s_stop_no_look_and_no_sentence(on, monkeypatch):
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "_had", lambda lid: 1e9); seen = []
    t, _p = plan(ask=lambda *a: seen.append(1))
    assert seen == [] and t["line"] is None and t["way"] == "c"

def test_only_when_it_is_true_and_only_with_room(on):
    t, p = plan(status="private"); assert not t.get("way") and "tease" not in p      # not public: nothing is kept, it is asked again next time
    t, p = plan(total=57.0); assert not t.get("way") and "tease" not in p
    t, _p = plan(total=55.0); assert t["way"] and t["s"] == pytest.approx(3.0) and 55.0 + t["s"] <= FT.TOTAL_MOST
    assert FT.true_now({"status": "HELD", "yt_id": "v"}, status="public") is False and FT.true_now({"status": "POSTED"}, status="public") is True
    assert FT.true_now({"publish_at": "2027-01-02T10:00:00Z"}, short_at="2027-01-03T10:00:00Z", status="private") is True
    assert FT.true_now({"publish_at": "2027-01-04T10:00:00Z"}, short_at="2027-01-03T10:00:00Z", status="private") is False

def test_switched_off_or_no_moving_scene_no_teaser(setting):
    setting("SCENE_TEASER_ON", "FALSE"); t, p = plan(); assert t == {"no": "off"} and "tease" not in p
    setting("SCENE_TEASER_ON", "TRUE"); t, p = plan(moves=lambda *a: 0.0); assert not t.get("way") and p["tease"]["no"]

def test_a_job_killed_after_the_look_asks_nothing_again(on):
    ask, seen = picker(); p = short(); kept = []
    def killed(*a): raise RuntimeError("the job was killed")
    with pytest.raises(RuntimeError): plan(p=p, ask=ask, moves=killed, keep=lambda: kept.append(1))
    assert seen == ["flash"] and p["tease"]["line"] == 3 and kept      # the look was kept before the picture was chosen
    t, _p = plan(p=p, ask=ask); assert seen == ["flash"] and t["line"] == 3 and t["way"] == "c"
    again, _p = plan(p=p, ask=ask, moves=killed); assert again == t and seen == ["flash"]      # once made, it is the same teaser without a look or a new choice


def test_no_line_opens_up_then_the_film_s_own_question_stands_in_letters_before_its_name(on, setting):
    setting("RELATED_LINK_SURE", "TRUE"); setting("META_ON", "FALSE")      # JOB 116: a file for YouTube alone, where the pointer is true
    script, voice = film(says={0: "The kettle wakes up.", 3: "Then the kettle sits.", 5: "Then the kettle sits again."}); told = []
    go = lambda p, line, made=(): FT.plan(LID, {"made": list(made)}, p, {"id": LID, "title": "What if your kettle could fly?", "yt_id": "v"}, script, voice, "/x", 27.6, now=NOW, keep=lambda: None,
                                          ask=lambda role, system, prompt: (told.append(prompt), {"pick": None, "line": line})[1], moves=lambda *a: 9.0, status="public")
    p = short(); t = go(p, "Who pays for the kettle's table?")
    assert t["line"] is None and t["ask"] == "Who pays for the kettle's table?" and len(told) == 1
    assert "So who will pour the tea now?" in told[0].split("The narrator's lines")[0]      # the look reads what this Short has told
    q, name = FT.small(p); assert q[2].replace("\\N", " ").endswith("WHO PAYS FOR THE KETTLE'S TABLE?") and "FULL FILM" not in name[2] and any(name[2].endswith(w.split()[-1]) for w in FT.POINTERS.values())
    assert q[0] == t["at"] == name[0] and q[1] == name[1] == pytest.approx(t["at"] + t["s"]) and q[3] == name[3] and q[4] < name[4]      # JOB 116: the question stands to the last picture, the pointer under it
    from whatifs import shortab as AB
    px = int(re.search(r"\\fs(\d+)", q[2])[1]); assert px >= 50 and all(AB._width(r, px, 1080, 1920, AB.measure(1920)) <= 1080 - 2 * SC.EDGE for r in q[2].split("}")[-1].split("\\N"))
    assert ";tease_line=;tease_ask=1;" in FT.turns(p)
    assert go(p, "Who sits?")["ask"] == t["ask"] and len(told) == 1      # a killed job makes the same one, without a second look
    p2 = short(8, 11, "SH2"); assert go(p2, t["ask"], [{"ep": "SH1", "kept": p}])["ask"] == "" and ";tease_ask=0;" in FT.turns(p2) and len(FT.small(p2)) == 1      # another Short of the film asks it already

@pytest.mark.parametrize("line, why", [("Who pays for the dragon?", "a thing the film does not have"), ("The kettle pays for the table.", "no question"), ("Who will ever pay for the kettle on the table?", "nine words"),
    ("What if your kettle could fly?", "the title"), ("So who will pour the tea now?", "this Short says it"), ("Who owns the silver spoon?", "only the film's last fifth has it"), ("Who pays? The kettle?", "two"), (None, "nothing"), (7, "no words")])
def test_a_question_the_program_does_not_let_stand(line, why):
    script, voice = film(says={**SAYS, 27: "The silver spoon owns the kettle."}); assert FT.question(line, script, voice, short(), "What if your kettle could fly?") == "", why

def test_a_picked_line_is_spoken_and_no_second_question_stands_beside_it(on, setting):
    setting("RELATED_LINK_SURE", "TRUE"); setting("META_ON", "FALSE")
    t, p = plan(ask=lambda *a: {"pick": 0, "line": "Who pays for the table?"}); assert t["line"] is not None and t["ask"] == "" and len(FT.small(p)) == 1

def test_who_goes_on_to_the_film_is_read_from_the_film_s_own_row_and_compared(monkeypatch):
    lid = "LONGQ"; sp = [{"id": lid, "kind": "story"}] + [{"id": f"S{k}", "kind": "short", "turns": f"story_scene_of={lid};story_scene={k};tease=c;tease_ask={k % 2}"} for k in range(10)]
    assert SC.scene_of(sp[1]) == lid
    core.store().append("Specials", sp); at = lambda d: f"2027-02-{d:02d}T20:00:00Z"
    rows = [{"video_key": lid, "kind": "long", "published": at(1), "sources": json.dumps({"SHORTS_CONTENT_LINKS": [[d, 10 * d, 1] for d in range(28)], "SHORTS": [[2, 999, 1]]})}]
    rows += [{"video_key": f"S{k}", "kind": "short", "published": at(2 + 2 * k), "days": json.dumps([[0, 1000, 1, 1, 0, 0]])} for k in range(10)]
    assert FT.went("S0", rows) == 10 + 20 and FT.went("S9", rows) == sum(10 * d for d in range(19, 26))      # to the next Short of the film; at most seven days
    assert FT.went("S0", [dict(rows[0], sources=""), *rows[1:]]) is None and FT.went(lid, rows) is None
    rows[1:] = [dict(r, held=json.dumps({"went": 6 if int(r["video_key"][1:]) % 2 else 2})) for r in rows[1:]]
    assert "6.0 went on" in FT.went_line(rows)[0] and "2.0 where it does not" in FT.went_line(rows)[0] and FT.went_line(rows[:8]) == []


# ------------------------------------------------------------------ the row, the words, the learning
def test_the_row_keeps_the_way_its_start_and_its_line_and_the_words_are_true_on_every_app(on, setting):
    setting("RELATED_LINK_SURE", "TRUE"); setting("META_ON", "FALSE")
    t, p = plan()
    assert FT.turns(p) == f";tease=c;tease_at={t['at']:.2f};tease_line=3;tease_ask=0;tease_end={t['ptr']}" and FT.extra(p) == t["s"]
    setting("CHANNEL_NAME", "Far Kettles"); (a, e, words, x, y, an), = FT.small(p)
    assert "FULL FILM" not in words and "FAR KETTLES" not in words and a == t["at"] and e == pytest.approx(t["at"] + t["s"]) and SC.EDGE <= x and y < 1920 - SC.LOW      # JOB 116: no label, no channel name
    from whatifs import shortab as AB
    px = int(re.search(r"\\fs(\d+)", words)[1]); assert 40 <= px <= FT.WORDS_PX and all(AB._width(re.sub(r"\{[^}]*\}", "", re.sub(r"\{\\p1\}.*?\{\\p0\}", "", r)), px, 1080, 1920, AB.measure(1920)) + ("\\p1" in r) * FT._arrow(px, AB.measure(1920))[1] <= 1080 - 2 * SC.EDGE for r in words.split("\\N"))      # inside the free width, large at phone size
    assert FT.turns({}) == "" and FT.small({}) == []

def test_a_short_of_its_own_story_gets_none():
    src = open(os.path.join(os.path.dirname(SC.__file__), "storyshort.py"), encoding="utf-8").read()
    assert not re.search(r"\bfilmteaser\b", src)      # its own Shorts never reach scenecut._finish, the one place a teaser is laid

def test_most_who_reach_the_teaser_leaving_in_its_first_second_five_times_makes_it_two_seconds(on, capsys):
    held = lambda at, after: json.dumps({"3": 80, "tease": [30.0, at, after]})
    rows = [{"kind": "short", "published": f"2027-01-0{k}T00:00:00Z", "held": held(40, 10)} for k in range(1, 6)]
    assert FT.learned_short(NOW, rows) is True and FT.learned_short(NOW, rows) is True
    assert sum("the teaser is now 2 seconds" in r.get("what", "") + r.get("msg", "") + json.dumps(r) for r in core.store().rows("Run_Log")) <= 1
    assert FT.learned_short(NOW, rows[:4]) is False and FT.learned_short(NOW, rows[:4] + [{"kind": "short", "published": "2027-01-06", "held": held(40, 30)}]) is False
    assert FT.leaves(held(40, 10)) is True and FT.leaves("{}") is None

def test_the_reading_of_where_people_leave_gets_the_teaser_s_start_second(monkeypatch):
    import requests
    from whatifs import publish as PB
    rows = [[k / 20, 1.0 - k / 40] for k in range(21)]
    class Ans:
        def json(self): return {"rows": rows}
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PB, "gheaders", lambda: {}); monkeypatch.setattr(requests, "get", lambda u, **k: Ans())
    T = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
    got = LIFE._points("v", T, 40.0, 0, T, tease=30.0); assert got["tease"][0] == 30.0 and got["tease"][1] > got["tease"][2]
    assert "tease" not in LIFE._points("v", T, 40.0, 0, T)
    core.store().append("Specials", [{"id": "SHT", "kind": "short", "turns": "story_scene_of=X;story_scene=1;tease=c;tease_at=31.20;tease_line=3"}]); assert FT.start("SHT") == 31.2 and FT.start("none") == 0.0


# ------------------------------------------------------------------ real files
def _moving_film(folder, seconds):
    """The long film's own files: drawn moving test pictures, a voice of tones where the lines are said, the film's sound under it."""
    import soundfile as sf
    script, voice = film(); rate = 48000; n = int((seconds + 1) * rate); a = np.zeros(n); bed = 0.03 * np.sin(2 * np.pi * 110 * np.arange(n) / rate)
    for u in voice["units"]:
        x, y = int(u["start"] * rate), int(u["end"] * rate); a[x:y] = 0.25 * np.sin(2 * np.pi * (300 + 20 * (u["line"] % 7)) * np.arange(y - x) / rate)
    sf.write(os.path.join(folder, "voice.wav"), a, rate); sf.write(os.path.join(folder, "bed.wav"), a + bed, rate)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=size=640x360:rate=30:duration={seconds + 1:.2f}", "-i", os.path.join(folder, "bed.wav"),
                    "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", os.path.join(folder, "film.mp4")], check=True, timeout=300)
    return script, voice

def _story_picture(path, seconds, fps=30):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"mandelbrot=size=540x960:rate={fps}", "-t", f"{seconds:.3f}", "-vf", "scale=1080:1920", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30", "-pix_fmt", "yuv420p", path], check=True, timeout=300)

def _length(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip())

def test_one_real_file_story_then_teaser_no_black_no_silence_every_word_heard(on, tmp_path):
    src = str(tmp_path / "film"); wd = str(tmp_path / "work"); os.makedirs(src); os.makedirs(wd)
    script, voice = _moving_film(src, voice_s := N * (LINE_S + GAP)); p = short(); st = {"made": []}
    from whatifs import voiceheard as VH
    said = SC.units(script, voice, p); parts = SC.pieces(voice, p); total = sum(n for _a, _b, n in parts)
    silent = str(tmp_path / "silent.mp4"); _story_picture(silent, total)
    mix = SC.cut_sound(os.path.join(src, "film.mp4"), parts, os.path.join(wd, "mix.wav"), loud=True); voices = SC.cut_sound(os.path.join(src, "voice.wav"), parts, os.path.join(wd, "voice.wav"))
    seen = []; ask = picker(seen=seen)[0]
    orig = FT.look; FT.look = lambda cands, lid, long_title="", ask=None, _o=orig, **k: _o(cands, lid, long_title, ask=picker(seen=seen)[0], **k)
    try: out = FT.add(LID, st, p, {"id": LID, "yt_id": "v", "title": "What if your kettle could fly?"}, script, voice, wd, src, silent, mix, voices, said, parts, total, now=NOW)
    finally: FT.look = orig
    s2, mix2, voices2, said2, total2 = out; t = p["tease"]
    assert t["way"] == "c" and t["line"] == 3 and seen == ["flash"] and total2 == pytest.approx(total + t["s"])
    assert _length(s2) == pytest.approx(total2, abs=0.08) and said2[-1]["line"] == 3 and said2[-1]["start"] == pytest.approx(total + FT.LEAD_S, abs=0.01) and said2[-1]["end"] < total2
    import soundfile as sf
    x, sr = sf.read(mix2, always_2d=True); x = x.mean(1); assert len(x) / sr == pytest.approx(total2, abs=0.05)
    win = lambda a, b: float(np.sqrt(np.mean(x[int(a * sr):int(b * sr)] ** 2)) + 1e-12)
    assert all(win(k, k + 0.25) > 1e-3 for k in np.arange(total - 0.5, total2 - 0.25, 0.25))      # no silence from the story's end through the teaser
    VH.duck_file(mix2, voices2, said2); chk = VH.check_file(mix2, voices2, said2)
    assert chk is None or not chk["fail"], chk
    for at in (total - 0.2, total + 0.1, total2 - 0.2):      # no black: the last picture of the story, the first and the last of the teaser
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{at:.3f}", "-i", s2, "-frames:v", "1", "-vf", "scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True)
        assert len(r.stdout) == 54 * 96 and np.frombuffer(r.stdout, np.uint8).mean() > 20, at
    again = FT.add(LID, st, p, {"id": LID, "yt_id": "v"}, script, voice, wd, src, silent, mix, voices, said, parts, total, now=NOW)      # a job killed after the join: the same teaser, no second look
    assert again[4] == total2 and seen == ["flash"] and p["tease"]["line"] == 3


def test_the_whole_way_of_a_scene_short_carries_its_teaser_into_its_row_and_buys_nothing(road, on, tmp_path, monkeypatch):
    from tests.paid_calls import watch
    from whatifs import storyrun as STR
    _long(); script, voice = film()
    wd = str(tmp_path / "long"); os.makedirs(wd); _moving_film(wd, voice["seconds"])
    for name, val in (("script.json", script), ("voice.json", voice)):
        with open(os.path.join(wd, name), "w", encoding="utf-8") as f: json.dump(val, f)
    q = {"id": LID}; SF._store(q, "script", wd, ["script.json"]); SF._store(q, "voice", wd, ["voice.wav", "voice.json"]); SF._store(q, "film", wd, ["film.mp4"])
    paid = watch(monkeypatch); real = STR.seen; broke = []
    def once(*a, **k):
        if not broke: broke.append(1); raise RuntimeError("the job was killed after the join")
        return real(*a, **k)
    monkeypatch.setattr(STR, "seen", once)
    assert not SC.run(LID, NOW)["ok"]
    flash_then = paid["text:flash"]; got = SC.run(LID, NOW + dt.timedelta(hours=1)); assert got["ok"], got
    rows = [r for r in core.store().rows("Specials") if r.get("id") == got["id"]]; assert len(rows) == 1
    turns = rows[0]["turns"]; m = re.search(r";tease=([abc]);tease_at=([0-9.]+);tease_line=(\d*)", turns); assert m, turns
    assert float(rows[0]["sec"]) == pytest.approx(got["seconds"]) and got["seconds"] <= FT.TOTAL_MOST and _length(got["path"]) == pytest.approx(got["seconds"], abs=0.15)
    assert paid["text:flash"] == flash_then      # the second job asked no second look
    bought = {k: v for k, v in paid.items() if not k.startswith(("text:", "vision", "video:", "watch:"))}; assert not bought, bought      # no painting, no clip, no voice
    st = SC._state(LID); kept = st["made"][-1]["kept"]["tease"]; assert kept["way"] == m[1] and kept["look"]["asked"] is True
