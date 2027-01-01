"""1 January 2027: small faults that were only noted are mended: a chapter that tells the end, a false fact, music that does not rise, minutes that drag, a silent blow, an end that leads nowhere, a hard join. Nothing here holds a film."""
import copy, json, os
import numpy as np
import pytest, soundfile as sf
from whatifs import beforevoice as BV, breath as BR, comicfilm as CF, musicmade as MM, paintfilm as PF, stagesound as SO


@pytest.fixture(autouse=True)
def _on(setting): setting("LAST_MENDS_ON", "TRUE"); setting("SMALL_WRITING_ON", "TRUE")


def told(n=40):
    """A made-up told film: its last lines say what nobody knew before."""
    L = [{"say": f"The keeper walked the long wall and counted lamp number {k} while the town slept below.", "who": "", "place": "the harbour wall" if k < 20 else "the lamp room"} for k in range(n - 3)]
    return L + [{"say": "Then my sister opened the vault.", "who": "", "place": "the vault"}, {"say": "My sister had been the thief, and the vault was empty.", "who": "", "place": "the vault"}, {"say": "I gave my sister the last lamp.", "who": "", "place": "the vault"}]

def script(**k): return {"lines": told(), "paper": {}, "chapters": [{"name": "A wall with too many lamps", "line": 0}, {"name": "The sister did it", "line": 20}, {"name": "An empty vault", "line": 37}], **k}


# ------------------------------------------------------------------ chapters
def test_a_chapter_named_after_the_ending_comes_out_changed_and_a_good_one_stays():
    s = script(); assert BV.chapters(s, "The Lamp Keeper") == 2; names = [c["name"] for c in s["chapters"]]
    assert names == ["A wall with too many lamps", "The lamp room", "Part 3"] and [c["line"] for c in s["chapters"]] == [0, 20, 37]      # its place, where that tells nothing; else its number
    assert BV.chapters(s, "The Lamp Keeper") == 0 and BV.chapters({"lines": [], "chapters": []}) == 0

def test_what_the_title_says_already_tells_nothing():
    s = script(chapters=[{"name": "My sister again", "line": 3}]); assert BV.chapters(s, "My Sister Sold the Sea") == 0

def test_a_word_of_the_marked_answer_is_the_end_too():
    s = script(chapters=[{"name": "Number seven", "line": 2}]); s["lines"][10]["answer"] = True; s["lines"][10]["say"] = "It was the baker."; s["chapters"].append({"name": "The baker smiles", "line": 20})
    assert BV.chapters(s) == 1 and s["chapters"][0]["name"] == "Number seven"


# ------------------------------------------------------------------ facts
def test_a_false_number_in_a_line_of_fact_is_said_right_and_only_such_lines_are_asked(setting):
    setting("FACT_CHECK_ON", "TRUE"); s = script(); s["lines"][4].update(say="Light needs eight hours from the sun to us.", fact=True); s["lines"][6].update(say="A whale sings.", fact=True); asked = []
    def ask(system, text): asked.append(text); return {"lines": [{"line": 4, "wrong": True, "say": "Light needs eight minutes from the sun to us.", "source": "an almanac"}, {"line": 6, "wrong": False, "say": ""}, {"line": 9, "wrong": True, "say": "The keeper never walked at all that night, they say."}]}
    was = copy.deepcopy(s["lines"]); assert BV.facts({"id": "F"}, s, ask) == {"asked": 2, "wrong": 1, "mended": 1} and len(asked) == 1 and "keeper" not in asked[0]
    assert s["lines"][4]["say"] == "Light needs eight minutes from the sun to us." and s["lines"][4]["source"] == "an almanac" and [l["say"] for l in s["lines"][5:]] == [l["say"] for l in was[5:]]      # a line nobody asked about is never touched

def test_a_fact_marked_by_the_line_cutter_goes_out_with_its_source_and_keeps_its_mark(setting):
    setting("FACT_CHECK_ON", "TRUE"); s = script(); s["lines"][4].update(say="Light needs eight hours from the sun to us.", fact=True, source="a book of stars"); sent = []
    got = BV.facts({"id": "F"}, s, lambda _s, t: sent.append(t) or {"lines": [{"line": 4, "wrong": True, "say": "Light needs eight minutes from the sun to us.", "source": "a space agency"}]})
    assert got["mended"] == 1 and "(source given: a book of stars)" in sent[0] and s["lines"][4]["fact"] is True and s["lines"][4]["source"] == "a space agency" and "minutes" in s["lines"][4]["say"]


def test_no_line_of_fact_asks_nobody_and_no_answer_is_never_called_right():
    def never(*a): raise AssertionError("asked")
    assert BV.facts({"id": "F"}, script(), never) is None; s = script(); s["lines"][4]["fact"] = True; assert BV.facts({"id": "F"}, s, lambda *a: None)["unjudged"] is True
    say = s["lines"][4]["say"]; BV.facts({"id": "F"}, s, lambda *a: {"lines": [{"line": 4, "wrong": True, "say": "No."}]}); assert s["lines"][4]["say"] == say      # no sentence of its size

def test_it_runs_once_a_film_and_a_broken_checker_stops_nothing(monkeypatch):
    monkeypatch.setattr(BV, "next_film", lambda *a: (_ for _ in ()).throw(RuntimeError("no books"))); p = {"id": "F", "title": "The Lamp Keeper"}; s = script(); s["lines"][4]["fact"] = True
    def dead(*a): raise OSError("down")
    assert BV.mend(p, s, dead) is True and p["last_mends"]["chapters"] == 2 and p["last_mends"]["facts"] == {"unjudged": True} and BV.mend(p, s, dead) is False


# ------------------------------------------------------------------ the last picture
def test_the_last_picture_names_the_next_film_after_the_small_ask(monkeypatch):
    from whatifs import seo as SEO
    films = [{"id": "A", "yt": "a", "when": 1, "kind": "long", "title": "The Man Who Sold the Sea", "premise": ""}, {"id": "B", "yt": "b", "when": 9, "kind": "short", "title": "A short", "premise": ""}]
    monkeypatch.setattr(SEO, "public_films", lambda now=None: films); assert BV.next_film({"id": "N", "title": "t"}, {}) == "The Man Who Sold the Sea"; monkeypatch.setattr(SEO, "public_films", lambda now=None: []); assert BV.next_film({"id": "N", "title": "t"}, {}) == ""
    segs = [{"from": 0, "to": 300, "shot_from": 0, "fps": 30, "plan": {}}, {"from": 300, "to": 600, "shot_from": 300, "fps": 30, "plan": {}}]
    got = PF._sub_ask(copy.deepcopy(segs), {"paper": {"next_film": "The Man Who Sold the Sea", "sub_ask": "Subscribe before the sea wakes"}}); L = got[1]["plan"]["letters"]; ask, nxt = [[m for m in L if m.get(k)] for k in ("ask", "next")]
    assert "letters" not in got[0]["plan"] and {m["text"] for m in nxt} == {"Watch next: The Man Who Sold the Sea"} and nxt[0]["t0"] == ask[0]["t1"] == 6.5 and ask[0]["t0"] == 3.0 and nxt[0]["t1"] > 1e6      # one after the other, never both
    only = PF._sub_ask(copy.deepcopy(segs), {"paper": {"sub_ask": "Subscribe before the sea wakes"}})[1]["plan"]["letters"]; assert only[0]["t0"] == 6.5 and only[0]["t1"] == 1e9 and PF._sub_ask(copy.deepcopy(segs), {"paper": {}}) == segs      # a film begun before: as it was


# ------------------------------------------------------------------ sound
def test_a_strike_without_a_recording_is_not_silent_and_a_stranger_sound_is_not_made_up():
    assert SO.nearest("thud") == "thud" and SO.nearest("stone_crack_big") == "thud" and SO.nearest("door_slam_heavy") == "door_slam" and SO.nearest("sword clash") == "metal_clang" and SO.nearest("dragon") == "" == SO.nearest("")

def test_a_blow_just_beside_its_shot_falls_on_its_edge_and_a_far_one_does_not():
    assert PF._at_edge(1.7, 2.0, 5.0) == 2.0 and PF._at_edge(5.3, 2.0, 5.0) == pytest.approx(4.96) and PF._at_edge(3.0, 2.0, 5.0) == 3.0 and PF._at_edge(9.0, 2.0, 5.0) == 9.0

def test_music_that_does_not_rise_rises_at_the_great_moment_and_one_that_does_is_left():
    sr = 8000; t = np.arange(60 * sr) / sr; flat = (0.1 * np.sin(2 * np.pi * 220 * t)).astype(np.float32); assert MM._rise(flat, sr, 30.0) is None and MM.rise_s(flat, sr, 30.0) == 30.0
    y = MM.lifted(flat, sr, 30.0); db = lambda a, b: 20 * np.log10(MM._rms(y[int(a * sr):int(b * sr)]) / MM._rms(y[int(b * sr):int((2 * b - a) * sr)])); assert db(28, 30) < -6 and abs(MM._rise(y, sr, 30.0) - 30.0) <= 0.3 and np.allclose(y[:20 * sr], flat[:20 * sr])
    up = flat * np.where(t < 30, 0.2, 1.0).astype(np.float32); assert abs(MM._rise(up, sr, 10.0) - 30.0) <= 0.2

def test_the_lift_is_heard_in_the_laid_music_only_where_it_is_missing(tmp_path, setting):
    sr = 8000; t = np.arange(150 * sr) / sr
    def laid(x): f = str(tmp_path / "a.wav"); sf.write(f, x.astype(np.float32), sr); return MM.lay([{"path": f, "a": 0.0, "b": 120.0, "at": 60.0}], 120.0, sr)
    flat = 0.1 * np.sin(2 * np.pi * 220 * t); rises = flat * np.where(t < 60, 0.2, 1.0); new = laid(flat), laid(rises); setting("LAST_MENDS_ON", "FALSE"); old = laid(flat), laid(rises)
    assert MM._rms(new[0][60 * sr:62 * sr]) > 1.9 * MM._rms(new[0][57 * sr:59 * sr]) and abs(MM._rms(old[0][60 * sr:62 * sr]) / MM._rms(old[0][57 * sr:59 * sr]) - 1) < 0.05 and np.array_equal(new[1], old[1])


# ------------------------------------------------------------------ minutes that drag
def _voice(gaps, sr=8000, word=0.3):
    """A joined voice: one line a word group of five, so many seconds of silence after each. (wave, units, lines)"""
    x, units, lines, t = [], [], [], 0.0
    for i, (g, marks) in enumerate(gaps):
        ws = []
        for _k in range(5): n = int(word * sr); x.append(0.2 * np.sin(2 * np.pi * 200 * np.arange(n) / sr)); ws.append({"w": "word", "s": round(t, 3), "e": round(t + word, 3)}); t += word; x.append(np.zeros(int(0.1 * sr))); t += 0.1
        units.append({"line": i, "who": "", "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws}); lines.append({"say": "word " * 5, **marks}); x.append(np.zeros(int(g * sr))); t += g
    return np.concatenate(x).astype(np.float32), units, lines

def test_a_slow_stretch_loses_its_pauses_but_never_the_silence_before_a_deed():
    x, units, lines = _voice([(1.6, {})] * 10 + [(1.6, {}), (1.6, {"strike": True})] + [(1.6, {})] * 12); y, u, sr = *BR.shorter(x, units, lines, 8000), 8000; gap = lambda U, i: U[i + 1]["start"] - U[i]["end"]
    assert gap(u, 3) == pytest.approx(0.3, abs=0.03) and gap(u, 10) == pytest.approx(gap(units, 10), abs=0.002) and gap(u, 11) == pytest.approx(gap(units, 11), abs=0.002)
    assert abs((len(x) - len(y)) / sr - (units[-1]["end"] - u[-1]["end"])) < 0.01 and all(np.abs(y[int(w["s"] * sr) + 40:int(w["e"] * sr) - 40]).max() > 0.19 for q in u for w in q["words"])      # every word is where the clock says
    from whatifs import comicwrite as CW
    rate = lambda U: len(CF.clock_of(U)["words"]) / U[-1]["end"]; assert rate(u) > rate(units) + 0.3 and CW.pace(CF.clock_of(units))

def test_the_short_stop_before_a_landing_stays_where_the_rest_of_the_stretch_is_told_faster():
    """The reading with uneven weight (NARRATOR_UNEVEN_ON) lays that stop on purpose: without it the quiet sentence does not land."""
    x, units, lines = _voice([(1.6, {})] * 24); units[10]["lands"] = True; _y, u = BR.shorter(x, units, lines, 8000); gap = lambda U, i: U[i + 1]["start"] - U[i]["end"]
    assert gap(u, 9) == pytest.approx(gap(units, 9), abs=0.002) and gap(u, 3) < gap(units, 3) - .5 and gap(u, 10) < gap(units, 10) - .5

def test_a_quick_film_and_one_that_lives_in_its_pauses_are_left():
    fast = _voice([(0.3, {})] * 40); assert BR.shorter(*fast, 8000)[0] is fast[0]; slow = _voice([(1.6, {})] * 24); assert BR.shorter(*slow, 8000, "UNCANNY")[0] is slow[0] and len(BR.shorter(*slow, 8000, True)[0]) < len(slow[0])


# ------------------------------------------------------------------ the joins of a joined film
@pytest.fixture
def pieces(tmp_path):
    import subprocess
    out = []
    for k, kind in enumerate(("film", "bridge", "film", "bridge", "film")):
        v, a = str(tmp_path / f"v{k}.mp4"), str(tmp_path / f"a{k}.wav"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=10", "-t", "8", "-pix_fmt", "yuv420p", v], check=True)
        sf.write(a, np.full((8 * 48000, 2), 0.2, np.float32), 48000); out.append({"kind": kind, "video": v, "sound": a, "frames": 80})
    return out

def test_the_joins_are_looked_at_once_and_a_hard_one_is_made_soft(pieces, tmp_path, monkeypatch):
    from whatifs import governor as G, hourfilm as HF
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(HF, "_keep", lambda *a: None); soft = []; monkeypatch.setattr(HF, "_picture_piece", lambda src, out, n, fps, fade: (soft.append(fade), open(out, "wb").write(open(src, "rb").read()))); asked = []
    def ask(system, prompt, path): asked.append((prompt, float(HF._probe(path)))); return {"joins": [{"n": 1, "fault": "none"}, {"n": 2, "fault": "sudden"}, {"n": 7, "fault": "loud"}]}
    p = {"id": "J", "kind": HF.NIGHT}; got = HF.joins_seen(p, pieces, str(tmp_path), 10, ask); assert got == {"joins": 2, "faults": {"2": "sudden"}, "softer": [2]} and asked[0][1] == pytest.approx(28, abs=1.0) and "join 2: from 14" in asked[0][0]
    end, start, other = (sf.read(pieces[k]["sound"])[0] for k in (2, 4, 0)); assert abs(end[-1, 0]) < 1e-3 and start[0, 0] == pytest.approx(0.05, abs=0.01) and other[-1, 0] == pytest.approx(0.2, abs=1e-3) and soft == [HF.SOFT_S] and len(end) == 8 * 48000
    assert HF.joins_seen(p, pieces, str(tmp_path), 10, ask)["softer"] == [2] and len(asked) == 1      # built anew by a later job: mended again, asked no more
    assert 0 < HF.join_inr(9 * (2 * HF.JOIN_S + HF.CARD_S)) < 4

def test_joins_nobody_could_look_at_hold_nothing_and_are_called_unjudged(pieces, tmp_path, monkeypatch):
    from whatifs import governor as G, hourfilm as HF
    monkeypatch.setattr(HF, "_keep", lambda *a: None); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); assert "unjudged" in HF.joins_seen({"id": "J"}, pieces, str(tmp_path), 10, lambda *a: None); assert "unjudged" in HF.joins_seen({"id": "J", "joins": {}}, pieces, str(tmp_path), 10, None)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "no")); assert "unjudged" in HF.joins_seen({"id": "J"}, pieces, str(tmp_path), 10, None) and HF.joins_seen({"id": "J"}, pieces[:1], str(tmp_path), 10, None) == {}


def test_in_a_film_that_lives_on_the_ask_and_the_next_film_share_the_tail_after_the_last_word():
    segs = [{"from": 0, "to": 600, "shot_from": 0, "fps": 30, "frames": 600, "plan": {"layers": [], "secs": 20.0}}]; paper = {"next_film": "The Man Who Sold the Sea", "sub_ask": "Subscribe before the sea wakes"}; tail = {"tail_to": 20.0}
    L = PF._sub_ask(copy.deepcopy(segs), {"paper": paper, "painted": tail})[0]["plan"]["letters"]; ask, nxt = [[m for m in L if m.get(k)] for k in ("ask", "next")]
    assert ask[0]["t0"] == 20 - PF.SUB_ASK_S >= 20 - PF.END_TAIL_S and ask[0]["t1"] == nxt[0]["t0"] == 20 - PF.SUB_ASK_S / 2 and ask[-1]["quad"] == nxt[-1]["quad"] and ask[-1]["quad"][0][0] == PF.SUB_BOX[0]      # the corners stay the end screen's
    only = PF._sub_ask(copy.deepcopy(segs), {"paper": {"sub_ask": paper["sub_ask"]}, "painted": tail})[0]["plan"]["letters"]; assert only[0]["t0"] == 20 - PF.SUB_ASK_S and only[0]["t1"] == 1e9
