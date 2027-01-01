"""JOB K38c: the music's order is written from a composer's paper by one who read the story; one great moment a piece, found by its loudness. See docs/CURRENT/SYSTEM.md."""
import copy
import numpy as np, pytest
from whatifs import comicfilm as CF, core, musicmade as MM, samplekinds as SK, score as SC, stagesound as SO

TOTAL, RATE = 240.0, 8000
NIGHT = ["The pumps stopped while the whole town slept.", "Water came over the old sea wall without a sound.", "Nela woke and found her shoes floating.", "Her brother would not answer from the lower room."]
DEEP = ["Under the church the drowned lanterns were still burning.", "Nobody had ever seen a light that lived below the tide.", "Fish moved through the windows like slow birds.", "The bell turned gently and gave no note."]
DAWN = ["At first light the boats came back one by one.", "Osric held the rope until his hands bled.", "The boy climbed the tower and waved his red scarf.", "The town would build again, higher this time."]


def tide(kind="DANGER"):
    """A made-up story of four minutes and three feelings: a flood in the night, a light under water, the morning after. -> (script, clock, length, a composer's answer)."""
    said = [(NIGHT if k < 16 else DEEP if k < 32 else DAWN)[k % 4] for k in range(48)]
    lines = [{"say": t, "face": "scared" if k < 16 else "surprised" if k < 32 else "sad"} for k, t in enumerate(said)]
    lines[38].update(climax=True, strike=True, face="angry")
    words, spans = [], []
    for k, t in enumerate(said):
        a = len(words); parts = t.split()
        words += [{"w": w, "t0": round(k * 5.0 + i * 4.4 / len(parts), 3), "t1": round(k * 5.0 + (i + 1) * 4.4 / len(parts), 3)} for i, w in enumerate(parts)]
        spans.append({"first": a, "last": len(words) - 1})
    script = {"paper": {"tell_kind": kind, "people": [{"name": "Nela"}, {"name": "Osric"}]}, "lines": lines, "moments": [{"line": 38, "word": 0, "at": 0, "out_from": -2.5, "out_to": 0.0, "kind": "deep"}]}
    stretch = lambda a, b, feeling, full, speed: {"from": a, "to": b, "feeling": feeling, "full": full, "speed": speed}
    raw = {"theme": "stubborn hope against dread", "instruments": ["solo cello", "low french horn", "frame drum", "bowed vibraphone", "Osric's fiddle"], "pace": "steady, about 92 beats a minute",
           "first_five_seconds": "urgent frame drum pulse already running",
           "stretches": [stretch(0, 25, "urgent dread", "medium", "fast"), stretch(25, 55, "rising alarm", "full", "fast"), stretch(55, 80, "fearful searching", "sparse", "moving"), stretch(80, 105, "hushed wonder", "sparse", "slow"),
                         stretch(105, 140, "awe", "medium", "slow"), stretch(140, 160, "quiet mystery", "sparse", "slow"), stretch(160, 190, "struggle", "full", "fast"), stretch(190, 215, "triumphant relief", "full", "moving"),
                         stretch(215, 240, "gentle hope", "medium", "slow")],
           "moments": [{"at": 26, "quiet": 2, "greatest": False}, {"at": 118, "quiet": 1.5, "greatest": False}, {"at": 188, "quiet": 3, "greatest": True}], "ending": "resolved"}
    return script, {"words": words, "lines": spans}, TOTAL, raw


def paper_of(raw, kind="DANGER"):
    script, clock, total, _r = tide(kind); return MM.read_paper(raw, script, clock, total)


def test_three_feelings_give_three_moods_at_the_right_seconds():
    script, clock, total, raw = tide(); paper = MM.read_paper(raw, script, clock, total); got = MM.orders(script, clock, total, None, paper)
    at = lambda t: next(f for a, b, f, _u, _s in paper["stretches"] if a <= t < b)
    assert (at(10), at(95), at(230)) == ("urgent dread", "hushed wonder", "gentle hope")
    every = "\n".join(o["words"] for o in got)
    for feeling in ("urgent dread", "hushed wonder", "gentle hope"):
        assert feeling in every
    assert "0:00 to 0:25: urgent dread, medium, fast." in got[0]["words"] and "gentle hope" in got[-1]["words"] and "urgent dread" not in got[-1]["words"]
    plain = copy.deepcopy(script); plain["moments"] = []
    for k, line in enumerate(plain["lines"]): line["face"] = "scared" if k < 16 else "angry" if k < 32 else "sad"
    own = MM.code_paper(plain, clock, total); mood = lambda t: next(f for a, b, f, _u, _s in own["stretches"] if a <= t < b)
    assert len({mood(40), mood(120), mood(210)}) == 3, own["stretches"]      # the fallback's moods come from the score's parts, not from three thirds


def test_one_great_moment_a_piece_spread_over_the_film_and_none_at_its_end():
    script, clock, total, raw = tide()
    bad = dict(raw, moments=[{"at": 100, "quiet": 9, "greatest": False}, {"at": 108, "quiet": 2, "greatest": False}, {"at": total - 1, "quiet": 0.2, "greatest": True}])
    for paper in (MM.read_paper(bad, script, clock, total), MM.code_paper(script, clock, total), MM.read_paper(raw, script, clock, total)):
        ats = [m["at"] for m in paper["moments"]]; great = next(m["at"] for m in paper["moments"] if m["great"])
        assert 3 <= len(ats) <= 4 and all(y - x >= 20 for x, y in zip(ats, ats[1:])) and all(a <= total - 8 for a in ats) and great <= total - 10
        assert ats[0] <= 40 and any(0.35 * total <= a <= 0.65 * total for a in ats) and all(1.5 <= m["quiet"] <= 3 for m in paper["moments"])
        got = MM.orders(script, clock, total, None, paper)
        assert len(got) == len(ats) and got[0]["a"] == 0 and got[-1]["b"] == total and all(x["b"] == y["a"] for x, y in zip(got, got[1:]))
        assert all(o["a"] <= o["at"] < o["b"] and o["words"].count("the one great moment of this part") == 1 for o in got)


def test_no_great_moment_on_a_joke_or_a_tender_talk():
    script, clock, total, raw = tide(); script["moments"] = []
    for line in script["lines"][20:30]: line["face"] = "happy"
    got = MM.read_paper(dict(raw, moments=[{"at": 26, "quiet": 2}, {"at": 122, "quiet": 2}, {"at": 190, "quiet": 3, "greatest": True}]), script, clock, total)
    assert not any(100 <= m["at"] < 150 and script["lines"][int(m["at"] // 5)]["face"] == "happy" for m in got["moments"]), got["moments"]


def test_the_seam_lies_in_a_quiet_stretch():
    script, clock, total, raw = tide(); paper = MM.read_paper(raw, script, clock, total); got = MM.orders(script, clock, total, None, paper)
    full = lambda t: next(u for a, b, _f, u, _s in paper["stretches"] if a <= t < b)
    assert [full(o["a"]) for o in got[1:]] == ["sparse", "sparse"]


def test_two_kinds_get_different_instruments():
    one = MM.code_paper(*tide("DANGER")[:3])["instruments"]; two = MM.code_paper(*tide("LOVE")[:3])["instruments"]
    assert 4 <= len(one) <= 6 and 4 <= len(two) <= 6 and set(one) != set(two)
    script, clock, total, raw = tide(); love = MM.read_paper(dict(raw, instruments=["felt piano", "warm solo cello", "harp", "clarinet"]), script, clock, total)
    assert love["instruments"] != MM.read_paper(raw, script, clock, total)["instruments"] and "warm solo cello" in love["instruments"]


def test_the_order_holds_no_name_and_no_sentence_of_the_story():
    script, clock, total, raw = tide()
    leak = dict(raw, theme="Nela woke and found her shoes floating", pace="Water came over the old sea wall slow", first_five_seconds="Osric held the rope until his hands bled",
                stretches=[dict(x, feeling=f"{x['feeling']} as the bell turned in Nela town") for x in raw["stretches"]])
    every = "\n".join(o["words"] for o in MM.orders(script, clock, total, None, MM.read_paper(leak, script, clock, total)))
    assert every.isascii() and not any(n in every for n in ("Nela", "Osric", "nela", "osric"))
    for line in script["lines"]:
        said = line["say"].rstrip(".").lower().split()
        assert not any(" ".join(said[k:k + 3]) in every.lower() for k in range(len(said) - 2)), line["say"]
    assert all(len(o["words"]) <= SK.text_most("music_made") for o in MM.orders(script, clock, total, None, paper_of(raw)))
    for need in ("Instrumental only", "no singing", "Instruments: solo cello, low french horn, frame drum, bowed vibraphone", "Pace: steady about 92 beats a minute.", "never a slow fade in", "near silence for 3 seconds"):
        assert need in "\n".join(o["words"] for o in MM.orders(script, clock, total, None, paper_of(raw))), need


def test_a_hole_or_an_unreadable_paper_is_no_paper():
    script, clock, total, raw = tide()
    holed = dict(raw, stretches=raw["stretches"][:3] + raw["stretches"][5:])
    assert MM.read_paper(holed, script, clock, total) is None and MM.read_paper({"oops": 1}, script, clock, total) is None and MM.read_paper(None, script, clock, total) is None
    small = copy.deepcopy(raw); small["stretches"][3]["from"] = 84      # four seconds nobody wrote: code closes them
    got = MM.read_paper(small, script, clock, total)["stretches"]
    assert got[0][0] == 0 and got[-1][1] == total and all(x[1] == y[0] for x, y in zip(got, got[1:]))


@pytest.fixture
def paid(setting):
    setting("COMIC_FILM_MAX_INR", "1900"); setting("USD_INR", "118.9")
    script, clock, total, raw = tide(); p = {"id": "K38C", "seconds": total, "step": "sound", "flags": {}, "title": "t", "plan": {}, "next": "", "music": {"n": 3, "pieces": [], "asked": {}, "usd": 0.0, "faults": []}}
    return p, script, clock, total, raw


@pytest.mark.parametrize("answer, by, asks", [("good", "composer", 1), ("holed", "code", 1), ("broken", "code", 1)])      # K83 (1 Jan 2027, his item 1931): a paid paper nobody can read is not paid for again, code writes it
def test_the_composer_is_asked_once_and_the_answer_kept(paid, monkeypatch, answer, by, asks):
    from whatifs import models as M
    p, script, clock, total, raw = paid; asked = []
    def ask(role, prompt, system, episode):
        asked.append(role); M._note_call("claude", "sonnet", "fake-sonnet", 0.012)
        return raw if answer == "good" else dict(raw, stretches=raw["stretches"][:2]) if answer == "holed" else {"text": "no"}
    paper = MM.compose(p, script, clock, total, ask=ask)
    assert len(asked) == asks and p["music"]["by"] == by and len(paper["moments"]) >= 3 and set(asked) <= set(MM.READERS)
    assert p["music"]["ask_inr"] == pytest.approx(asks * 0.012 * 118.9, abs=0.02) and p["music"]["ask_inr"] <= MM.ASK_MOST_INR
    p["music"].pop("paper"); MM.compose(p, script, clock, total, ask=ask)
    assert len(asked) == asks      # what was paid is read again, never paid again


def test_a_dear_answer_is_not_asked_twice(paid, monkeypatch):
    from whatifs import models as M
    p, script, clock, total, _raw = paid; asked = []
    def ask(role, prompt, system, episode):
        asked.append(role); M._note_call("claude", "sonnet", "fake-sonnet", 0.03); return {"text": "no"}
    MM.compose(p, script, clock, total, ask=ask)
    assert len(asked) == 1 and p["music"]["by"] == "code"


def piece(secs, rise, fade=True):
    t = np.arange(int(secs * RATE)) / RATE
    x = np.sin(2 * np.pi * 220 * t) * np.where(t < rise - 2, 0.08, np.where(t < rise, 0.002, 0.3))
    if fade: x = x * np.clip((secs - t) / 4.0, 0.0, 1.0)
    return x.astype(np.float32)


def test_a_flat_piece_is_refused_where_the_paper_asked_for_changes(tmp_path):
    import soundfile as sf
    t = np.arange(120 * RATE) / RATE; flat = (np.sin(2 * np.pi * 220 * t) * 0.2 * np.clip((120 - t) / 4.0, 0.0, 1.0)).astype(np.float32)
    sf.write(str(tmp_path / "f.wav"), flat, RATE, subtype="PCM_16"); sf.write(str(tmp_path / "g.wav"), piece(120.0, 60.0), RATE, subtype="PCM_16")
    spans = [(0.0, 0.3, "sparse"), (0.3, 0.6, "full"), (0.6, 0.95, "medium")]
    assert MM.listen(str(tmp_path / "f.wav"), 120.0, None, spans).startswith("flat")
    assert MM.listen(str(tmp_path / "g.wav"), 120.0, None, spans) == ""
    assert MM.listen(str(tmp_path / "f.wav"), 120.0, None, [(0.0, 0.5, "full"), (0.5, 1.0, "full")]) == ""      # no change was asked for


def onset(track, sr, near):
    """The first second after the quiet round `near` at which the music stands loud."""
    hop = sr // 20; a = int((near - 2.0) * sr)
    return next((a + i) / sr for i in range(0, 6 * sr, hop) if np.sqrt(np.mean(track[a + i:a + i + hop] ** 2)) > 0.1)


@pytest.mark.parametrize("off", [-35.0, 0.0, 40.0, None])      # None: the maker put the rise 4 s in, far before its place
def test_the_rise_falls_on_the_second_of_the_films_hush_wherever_the_maker_put_it(tmp_path, off):
    """The film's deep moment: storysound's hush ends on its second, and the made music's rise is laid on the same second although the maker put it 35 to 40 s elsewhere."""
    import soundfile as sf
    script, clock, total, raw = tide(); paper = MM.read_paper(raw, script, clock, total); got = MM.orders(script, clock, total, None, paper)
    h = SO.lands(script["moments"][0], clock); assert next(m["at"] for m in paper["moments"] if m["great"]) == pytest.approx(h, abs=0.01)      # the composer said 188, the film's hush is at 190
    _from, to = SO.hush_window(h, script["moments"][0], True); assert to == pytest.approx(h)
    pieces = []
    for k, o in enumerate(got):
        path = str(tmp_path / f"{k}.wav"); sf.write(path, piece(o["secs"] + 30, 4.0 if off is None else o["at"] - o["a"] + off if 5 < o["at"] - o["a"] + off else o["at"] - o["a"] + 45), RATE, subtype="FLOAT")
        pieces.append({"path": path, "a": o["a"], "b": o["b"], "at": o["at"]})
    track = MM.lay(pieces, total, RATE)
    for o in got:
        assert onset(track, RATE, o["at"]) == pytest.approx(o["at"], abs=0.15), o["at"]
    silences = SC.plan(script, clock, total)["silences"]
    assert any(end == pytest.approx(h) and hit == pytest.approx(h) for hit, _start, end in silences)


def test_a_film_orders_one_piece_a_great_moment(setting, monkeypatch):
    setting("USD_INR", "118.9"); monkeypatch.setenv("GEMINI_KEY", "k")
    setting("SOUND_NEW_ON", "FALSE")      # as it ships; the older tests stand under TRUE (conftest)
    assert MM.pieces_n(525.0) == 4 and MM.planned(525.0) == 4 and MM.most_pieces() == 4
    assert MM.left_inr({"seconds": 525.0}) == pytest.approx(4 * 0.10 * 118.9 + MM.ASK_MOST_INR)
    setting("SOUND_NEW_ON", "TRUE")      # 1 Jan 2027: under the new mix three pieces cover up to 855 s, and the fourth's price stays for a second try
    assert MM.planned(525.0) == MM.planned(855.0) == 3 and 3 * MM.FIT_S >= 855.0 and MM.planned(856.0) == 4
    assert MM.left_inr({"seconds": 525.0}) == pytest.approx(3 * 0.10 * 118.9 + MM.ASK_MOST_INR)
