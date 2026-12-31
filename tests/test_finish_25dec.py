"""The faults the first finished film showed (25 Dec 2026): each would have come back in every film. Rs 0: made-up takes, made-up clips, no seller, no network."""
import copy, json, os, re, subprocess
import numpy as np, pytest
from whatifs import core, eleven as EL, storyshort as ST, storysound as SS, voice as V
from tests.test_story_pics import eye      # noqa: F401 - a fixture
from tests.test_story_write import asked      # noqa: F401 - a fixture

SR = EL.SR

# ------------------------------------------------------------------ A: a line is cut from the take where the take is quiet
SAID = ["Your shoes always point at the one you love.", "So you walk past her like this.", "They point at Tom.", "My turn."]

def _take_of(lines, off, gap=0.3, hiss=0.12):
    """A take whose every word is a steady tone behind a soft hiss (the S of "So"): (audio, the times the seller reports - `off` seconds beside the real ones, [(line, its own real start, its real end)])."""
    rng = np.random.default_rng(3); t = 0.6; words, spans, a = [], [], np.zeros(int(SR * 16), np.float32)
    for k, l in enumerate(lines):
        first = t
        for w in l.split():
            n = 0.1 + 0.03 * len(w); i, j, h = int(t * SR), int((t + n) * SR), int((t + min(n / 2, hiss)) * SR); a[i:h] = 0.03 * rng.standard_normal(h - i); a[h:j] = 0.2 * np.sin(2 * np.pi * (150 + 40 * k) * np.arange(j - h) / SR)
            words.append((w, max(0.0, t + off), max(0.01, t + n + off))); t += n + 0.03
        spans.append((first, t - 0.03)); t += gap
    a = a[:int((t + 0.4) * SR)] + 0.0004 * rng.standard_normal(int((t + 0.4) * SR)).astype(np.float32); return a, words, spans

@pytest.mark.parametrize("off", [-0.25, 0.0, 0.25])
@pytest.mark.parametrize("cached", [False, True])
@pytest.mark.parametrize("ep", ["SHA1|short", "EP1"])
def test_every_word_stays_whole_in_its_own_line_when_the_reported_times_are_off(monkeypatch, off, cached, ep):
    audio, words, spans = _take_of(SAID, off); units = [V.Unit(x, speaker="NARRATOR") for x in SAID]; be = EL.ElevenBackend({"NARRATOR": "Darian"}, episode=ep, take=True)
    monkeypatch.setattr(EL, "speak", lambda *a, **k: (audio, words, cached)); be._one([0, 1, 2, 3], units); at = 0
    for k, (s, e) in enumerate(spans):
        n = len(be.parts[k]); assert at <= s * SR + 1 and at + n >= e * SR - 1, f"line {k + 1} runs from {s:.2f} to {e:.2f} s and was cut from {at / SR:.2f} to {(at + n) / SR:.2f} s"
        ws = be.words[k]; assert [w["w"] for w in ws] == SAID[k].split() and ws[0]["s"] >= 0 and ws[-1]["e"] <= n / SR + 1e-3 and all(x["s"] < x["e"] <= y["s"] + 1e-3 for x, y in zip(ws, ws[1:])); at += n
    assert at == len(audio)

def test_a_take_without_one_quiet_place_is_cut_where_it_is_lowest():
    a = (0.2 * np.sin(2 * np.pi * 200 * np.arange(SR * 2) / SR)).astype(np.float32); a[int(1.1 * SR):int(1.16 * SR)] *= 0.4
    assert 1.1 <= EL._quiet_at(a, 0.8, 1.4) <= 1.16 and 0.8 <= EL._quiet_at(a[:SR], 0.8, 0.9) <= 0.9 and EL._quiet_at(a, 0.9, 0.9) == 0.9

@pytest.mark.parametrize("off", [-0.2, 0.2])
def test_a_long_silence_outside_the_two_lines_never_wins_the_cut(off):
    """AG11 find 3: a second of silence before a short first line ("Go.") reached a little into the search and was the longest: the line came out empty."""
    a = np.zeros(int(3.0 * SR), np.float32); word = lambda s, e: a.__setitem__(slice(int(s * SR), int(e * SR)), 0.2 * np.sin(np.arange(int(e * SR) - int(s * SR)) / 20)); word(1.0, 1.15); word(1.25, 2.4)
    lo, hi = 1.075 + off, 1.4 + off; got = EL._quiet_at(a, lo, hi)
    assert lo <= got <= hi, "the cut lies between the middles of the two words it was asked for"
    b = np.zeros(int(3.0 * SR), np.float32); b[int(0.6 * SR):int(0.75 * SR)] = b[int(0.85 * SR):int(2.0 * SR)] = 0.2; assert 0.75 <= EL._quiet_at(b, 0.55, 1.0) <= 0.85      # 0.05 s of the silence before the line lies inside, and the whole 0.1 s after it

@pytest.mark.parametrize("start, end", [(0.05, 0.24), (0.23, 0.52), (-0.03, 0.05), (0.0, 0.0)])      # reported less real, 76 real takes of ours with 98 pauses beyond doubt: the middle, late, early; exact
@pytest.mark.parametrize("gaps", [(0.12, 0.5), (0.5, 0.12), (0.2, 0.2)])
def test_a_line_of_one_short_word_keeps_its_word_with_the_errors_the_seller_really_makes(monkeypatch, start, end, gaps):
    """L83: the seller's times come late, the ends most of all: looked for from the middle of a word to the middle of the next, the pause AFTER "Go." was often the longer one, and the line lost its word."""
    said = ["Look at", "Go.", "She turns."]; at = [0.4, 0.4 + 0.5 + gaps[0], 0.4 + 0.5 + gaps[0] + 0.15 + gaps[1]]; real = [(at[0], at[0] + 0.5), (at[1], at[1] + 0.15), (at[2], at[2] + 0.5)]; a = np.zeros(int((at[2] + 0.9) * SR), np.float32); words = []
    for l, (s, e) in zip(said, real):
        a[int(s * SR):int(e * SR)] = 0.2 * np.sin(np.arange(int(e * SR) - int(s * SR)) / 20); w = l.split(); n = (e - s) / len(w); words += [(x, max(0.0, s + k * n + start), s + (k + 1) * n + max(end, start)) for k, x in enumerate(w)]
    be = EL.ElevenBackend({"NARRATOR": "Darian"}, episode="SHB1|short", take=True); monkeypatch.setattr(EL, "speak", lambda *x, **k: (a, words, False)); be._one([0, 1, 2], [V.Unit(x, speaker="NARRATOR") for x in said]); cut = 0
    for k, (s, e) in enumerate(real): n = len(be.parts[k]); assert cut / SR <= s + 0.01 and (cut + n) / SR >= e - 0.01, (k, cut / SR, (cut + n) / SR, s, e); cut += n

def test_every_line_that_follows_another_of_its_speaker_is_sent_with_a_tone_before_it():
    """L83: all lines of a speaker are one take. Where the next line began with a tone he rested in 103 of 103 places of our own takes, 0.21 s at least; where only a space stood, 4 of 77 ran into each other."""
    from whatifs import storyvoice as SV
    line = lambda who, tone, say: {"who": who, "tone": tone, "say": say}; st = {"beats": [{"lines": [line("NARRATOR", "close", "Look down."), line("TOM", "close", "No!")]}, {"lines": [line("NARRATOR", "close", "Tom."), line("NARRATOR", "whisper", "Run."), line("TOM", "close", "Go.")]}]}
    said = lambda st: [EL.say(u) for u, _s in SV._units(st)]; assert said(st) == ["Look down.", "No!", "[calmly] Tom.", "[whispers] Run.", "[calmly] Go."]
    all_ = [json.load(open(os.path.join(d, f), encoding="utf-8")) for d in [os.path.join(os.path.dirname(ST.__file__), "data", "story", "first")] for f in sorted(os.listdir(d)) if f.endswith(".json")]; assert len(all_) > 10
    for x in all_:
        seen = set()
        for u, _s in SV._units(x): assert u.speaker not in seen or EL.say(u).startswith("["), u.text; seen.add(u.speaker)

# ------------------------------------------------------------------ D: what stands still when its deed is done
from whatifs import storycut as CUT, storyrun as STR

def _clip(path, secs, moves, seed, size=(108, 192), sway=0.0):
    """A made-up clip: one large square that runs from moves[0] to moves[1] and then stands; sway = the faint shimmer of a bought clip that is done."""
    w, h = size; rng = np.random.default_rng(seed); back = rng.integers(60, 200, (h // 12, w // 12)).repeat(12, 0).repeat(12, 1)[:h, :w].astype(np.uint8); out = []
    for i in range(round((secs + 0.1) * 30)):
        f = back.copy(); u = min(max(i / 30, moves[0]), moves[1]) - moves[0]; x = int(60 * u) % (w - 40); f[40:150, x:x + 40] = 255
        if sway: f = np.clip(f + sway * np.sin(i / 3 + np.arange(h)[:, None] / 9), 0, 255).astype(np.uint8)
        out.append(f)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", "-pix_fmt", "yuv420p", str(path)], input=np.stack(out).tobytes(), check=True); return str(path)

def _story_of(shots):
    """A story of so many beats: [(its seconds, its hits)]."""
    beat = lambda s, hits: {"shots": [{"seconds": s, "start": "a floor", "figures": []}], "lines": [], "figures": [], "sound": {"room": "a quiet office", "inside_of": "", "heart": [], "event": "", "breath": "", "music": "out", "silence": 0, "hits": [dict(what=w, shot=1, at=t) for w, t in hits]}}
    return {"id": "made-up", "mood": {"main": "PLAYFUL", "second": "", "turn_beat": 0}, "beats": [beat(*x) for x in shots]}

@pytest.fixture
def film_(tmp_path, setting, monkeypatch):
    """Four shots of 10 s: the first moves to 2.0 and stands, the second moves all the time, the third stands from 3.0 on under a word that ends at 5.0, the fourth goes on in its picture and moves again from 1.0 on."""
    import soundfile as sf
    setting("FILM_STILL_MAX", "10"); monkeypatch.setattr(ST, "LEN_S", (10.0, 59.5)); secs = [10.0] * 4; st = _story_of([(10.0, [("thud", 1.5)]), (10.0, [("thud", 9.0)]), (10.0, []), (10.0, [("thud", 5.0)])]); clock = [{"beat": k + 1, "start": 10.0 * k, "end": 10.0 * (k + 1)} for k in range(4)]
    c = [_clip(tmp_path / "c0.mp4", 10, (0, 2.0), 1, sway=1.5), _clip(tmp_path / "c1.mp4", 10, (0, 10), 2), _clip(tmp_path / "c2.mp4", 10, (3, 3), 3), _clip(tmp_path / "c3.mp4", 10, (1.0, 10), 3)]
    r = 48000; v = np.zeros(40 * r, np.float32); lines = [(0.2, 1.4, "One two"), (11.0, 13.0, "three four"), (24.0, 25.0, "five six"), (33.0, 34.0, "seven")]
    for a, b, _t in lines: v[int(a * r):int(b * r)] = 0.2 * np.sin(np.arange(int(b * r) - int(a * r)) / 20)
    sf.write(tmp_path / "voice.wav", v, r); units = [{"text": t, "start": a, "end": b, "beat": k, "words": [{"w": w, "s": a, "e": b} for w in t.split()[:1]]} for k, (a, b, t) in enumerate(lines)]
    return st, {"wav": str(tmp_path / "voice.wav"), "seconds": 40.0, "clock": clock, "secs": secs, "timeline": {"duration": 40.0, "units": units}}, {"seconds": 40.0, "shots": [{"i": k, "beat": k, "start": c_["start"], "end": c_["end"]} for k, c_ in enumerate(clock)]}, {"clips": c, "pictures": c, "by_code": []}

def test_a_shot_ends_soon_after_its_last_movement_or_word_and_everything_moves_with_it(film_, tmp_path):
    st, v, pl, got = film_; first = copy.deepcopy((v, pl)); was = SS.score(st, v["clock"], 40.0)["hits"]; assert CUT.tight(st, v, pl, got, "SH1", str(tmp_path)) is True
    ends = [round(s["end"] - s["start"], 2) for s in pl["shots"]]; assert 2.1 <= ends[0] <= 2.4 and ends[1] == 10.0 and 5.3 <= ends[2] <= 5.45 and 9.0 <= ends[3] <= 9.3, ends      # 0.2 s after the last movement of the first shot; 0.35 s after the word; the shot that goes on in that picture loses its own rest
    off = [10.0 * k - s["start"] for k, s in enumerate(pl["shots"])]; head = pl["shots"][3]["rest"][0]; u, o = v["timeline"]["units"], first[0]["timeline"]["units"]
    for k, (a, b) in enumerate(zip(u, o)): d = off[k] + (head if k == 3 else 0); assert abs(b["start"] - a["start"] - d) < 0.002 and abs(b["words"][0]["s"] - a["words"][0]["s"] - d) < 0.002
    import soundfile as sf
    x, r = sf.read(v["wav"]); assert abs(len(x) / r - v["seconds"]) < 0.01 and v["seconds"] == pl["seconds"] == pl["loop_at"] == round(v["clock"][-1]["end"], 3) == round(pl["shots"][-1]["end"], 3)
    for a in u: i = int(a["start"] * r); assert abs(x[max(0, i - 200):i - 5]).max(initial=0) < 1e-3 < abs(x[i + 5:i + 300]).max()      # the voice begins where its line says
    now = SS.score(CUT.sounds(st, pl), v["clock"], v["seconds"])["hits"]; assert len(now) == len(was) == 3
    for (t, w), (t0, w0) in zip(now, was): k = int(t0 // 10); assert w == w0 and abs((t0 - t) - off[k] - (head if k == 3 else 0)) < 0.04, (t0, t)      # each sound on the picture it stood on
    assert [round(STR._long(c) - e, 1) for c, e in zip(got["clips"], ends)] == [0.0, 0.1, 0.0, 0.0]; again = copy.deepcopy(pl); assert CUT.tight(st, v, pl, got, "SH1", str(tmp_path)) is False and pl == again      # once
    CUT.whole(v, pl, str(tmp_path)); assert v["secs"] == first[0]["secs"] and [dict(s) for s in pl["shots"]] == first[1]["shots"] and all(abs(a["start"] - b["start"]) < 0.003 for a, b in zip(v["timeline"]["units"], o))      # ... and back again, for a shot that is made once more
    x, _r = sf.read(v["wav"]); assert abs(len(x) / r - 40) < 0.01

def test_the_cell_at_0_leaves_a_film_as_it_was_and_a_clip_that_cannot_be_read_loses_nothing(film_, tmp_path, setting):
    st, v, pl, got = film_; was = copy.deepcopy((v, pl, got)); setting("FILM_STILL_MAX", "0"); assert CUT.tight(st, v, pl, got, "SH1", str(tmp_path)) is False and (v, pl, got) == was
    setting("FILM_STILL_MAX", "10"); got["clips"][1] = str(tmp_path / "gone.mp4"); was = copy.deepcopy((v, pl, got)); assert CUT.tight(st, v, pl, got, "SH1", str(tmp_path)) is False and (v, pl, got) == was

def test_a_pause_the_story_wants_stays_whole_and_a_clip_that_is_merely_done_still_loses_its_rest(film_, tmp_path):
    """The hush after the click, and the shot in which nothing moves on purpose: cut short, the joke after it is dead."""
    st, v, pl, got = film_; b = st["beats"]; b[0]["sound"]["hits"].append({"what": SS.STOP, "shot": 1, "at": 9.2}); b[1]["sound"]["hits"].append({"what": SS.GO, "shot": 1, "at": 0.0}); assert SS.score(st, v["clock"], 40.0)["dead"] == [(pytest.approx(9.2, abs=0.04), pytest.approx(10.0, abs=0.04))]
    st2, v2, pl2, got2 = copy.deepcopy(film_); two = str(tmp_path / "two"); os.makedirs(two)
    assert CUT.tight(st, v, pl, got, "SH1", str(tmp_path)) is True; ends = [round(s["end"] - s["start"], 2) for s in pl["shots"]]; assert ends[0] == 10.0 and 5.3 <= ends[2] <= 5.45, ends
    b = st2["beats"]; b[0]["sound"]["hits"].pop(); b[1]["sound"]["hits"].pop(); b[2]["shots"][0].update(act="", end="Nothing moves at all."); assert CUT.tight(st2, v2, pl2, got2, "SH2", two) is True
    ends = [round(s["end"] - s["start"], 2) for s in pl2["shots"]]; assert 2.1 <= ends[0] <= 2.4 and ends[2] == 10.0, ends

def test_the_half_second_before_a_silence_the_story_orders_is_not_cut_out(film_, tmp_path):
    """AG11 find 5: the rest was taken out right up to the next shot, so the ordered silence slid back over the end of the spoken line and muted it."""
    st, v, pl, got = film_; st["beats"][2]["shots"][0]["end"] = ""; st["beats"][3]["sound"]["silence"] = 1; assert SS.score(st, v["clock"], 40.0)["silences"] == [(29.5, 30.0)]
    CUT.tight(st, v, pl, got, "SH1", str(tmp_path)); (a, b), = SS.score(CUT.sounds(st, pl), v["clock"], v["seconds"])["silences"]; assert all(u["end"] <= a + 1e-3 or u["start"] >= b - 1e-3 for u in v["timeline"]["units"]), (a, b)

def test_which_words_hold_a_picture_still_on_purpose():
    yes = ("Nothing moves at all.", "He stands frozen with his arms out.", "She holds her breath.", "He still stands stiff.", "for half a second nothing moves", "Then he holds quite still."); no = ("The black boot never moves.", "He still smiles.", "His breath runs out.", "both his hands and the sock do not move", "For a moment nothing moves; then the toes twitch.", "The boss notices nothing.", "and his smile freezes.")
    assert [bool(CUT.STANDS.search(t)) for t in yes + no] == [True] * len(yes) + [False] * len(no)

SHOES_CUTS = [0, 4.0, 6.0, 7.8, 10.433, 13.633, 16.233, 17.533, 18.633, 21.833, 23.133, 24.333, 25.533, 28.733, 31.533, 33.133, 33.733, 35.833]
def test_the_first_films_four_still_places_are_found_and_its_calm_ones_are_left_alone():
    """The film's own numbers, read from its file: when each shot moved last, what was said, the sounds of its paper."""
    shots = list(zip(SHOES_CUTS, SHOES_CUTS[1:])); every = lambda k, a, b: [round(x / 10, 1) for x in range(round((a - shots[k][0]) * 10), round((b - shots[k][0]) * 10) + 1)]
    moves = [every(0, 0.5, 2.7), every(1, 4.4, 5.9), every(2, 6.1, 7.7), every(3, 7.9, 9.6) + every(3, 10.1, 10.2), every(4, 10.5, 12.33), every(5, 13.7, 16.1), every(6, 16.4, 17.4), every(7, 17.6, 17.6) + every(7, 18.2, 18.5), every(8, 18.8, 21.4), every(9, 21.93, 22.83), every(10, 23.63, 24.3),
             every(11, 24.9, 25.5), every(12, 25.6, 28.6), every(13, 28.8, 31.5), every(14, 31.6, 33.0), [], every(16, 34.53, 35.8)]
    said = [(0.2, 2.85), (4.2, 5.65), (6.2, 7.45), (7.9, 9.62), (10.15, 12.6), (14.6, 15.7), (16.45, 17.7), (18.1, 19.3), (19.65, 20.85), (22.0, 22.85), (29.6, 29.9), (31.65, 32.2), (33.85, 34.35)]; hits = [2.87, 12.2, 22.73, 23.63, 34.43, 35.07]
    got = CUT.rests(shots, moves, [k in (3, 9, 10, 16) for k in range(17)], [(a, b, CUT.WORD_S) for a, b in said] + [(t, t, CUT.AFTER_S) for t in hits] + [(*shots[15], 0.0)], 28.0)      # shot 16: "Nothing moves at all.", the pause before the last word
    assert [(round(a, 1), round(b, 1)) for a, b in got] == [(3.1, 4.0), (13.0, 13.6), (23.2, 23.5)], got
    for a, b in ((6.0, 10.3), (16.3, 18.0), (21.1, 22.9), (25.6, 28.8)): assert not any(p < b and q > a for p, q in got)
    assert CUT.rests(shots, moves, [False] * 17, [(0.0, 35.8, 0.0)], 28.0) == [] and sum(b - a for a, b in CUT.rests(shots, [[]] * 17, [False] * 17, [], 34.0)) <= 35.833 - 34.0      # somebody speaks all the time; never under the least a film may have

# ------------------------------------------------------------------ C: the room is heard where the story orders no silence
def _levels(x, r, a, b):
    y = x[int(a * r):int(b * r)]; w = r // 20; return [20 * np.log10(np.sqrt(np.mean(y[i:i + w] ** 2)) + 1e-9) for i in range(0, len(y) - w + 1, w)]
def _longest(db, under=-50.0):
    n = most = 0
    for x in db: n = n + 1 if x < under else 0; most = max(most, n)
    return most / 20

def test_no_dead_hole_stands_in_a_film_but_the_silence_its_story_orders(tmp_path, setting):
    """The end of the first finished film: the place is cut dead for good at 1.0 s and one word follows a silence: 32.2 to 33.9 s of it were nothing at all."""
    import soundfile as sf
    from whatifs import shortab as AB
    for k in ("SHORT_LUFS", "SHORT_TRUE_PEAK_DB", "SHORT_END_WITHIN_DB"): setting(k, core.DEFAULTS[k][0])
    st = _story_of([(2.0, []), (4.0, [("stop", 0.0)])]); st["beats"][1]["shots"] = [dict(st["beats"][1]["shots"][0], seconds=s) for s in (2.0, 2.0)]; st["beats"][1]["sound"].update(room="", silence=2); st["beats"][1]["sound"]["hits"].append({"what": "squeak_up", "shot": 2, "at": 1.2})
    clock = [{"beat": b, "start": a, "end": e} for b, a, e in ((1, 0.0, 2.0), (2, 2.0, 4.0), (2, 4.0, 6.0))]; r = 48000; v = np.zeros(6 * r, np.float32); units = [{"text": x, "start": a, "end": b} for a, b, x in ((0.3, 1.5, "Look down here."), (2.1, 2.5, "Don't."), (4.1, 4.7, "My turn."))]
    for u, g in zip(units, (0.2, 0.2, 0.09)): i, j = int(u["start"] * r), int(u["end"] * r); v[i:j] = g * np.sin(np.arange(j - i) / 20)
    sf.write(tmp_path / "v.wav", v, r); t = SS.track(st, clock, 6.0, "SH1", str(tmp_path / "bed.wav"), voice=str(tmp_path / "v.wav")); snd = AB.mix(t["path"], str(tmp_path / "v.wav"), str(tmp_path / "mix.wav"), under_db=SS.UNDER_DB); SS.loud(snd); AB.master(snd, units)
    x, r = sf.read(snd); x = x[:, 0]; db = _levels(x, r, 0.0, 5.9); assert _longest(db) <= 0.6, [round(d) for d in db]
    assert max(_levels(x, r, 3.55, 3.95)) < -80 and max(_levels(x, r, 2.7, 3.4)) < max(_levels(x, r, 2.1, 2.5)) - 12      # the silence it orders is one, and the room is soft
    assert max(_levels(x, r, 4.9, 5.9)) <= max(_levels(x, r, 4.1, 4.7)) + 4      # the squeak after the whisper
    st["beats"][1]["sound"]["hits"].append({"what": "go", "shot": 2, "at": 0.0}); clock2 = SS.score(st, clock, 6.0); assert clock2["dead"] == [(2.0, 4.0)] and not [h for h in SS._holes(np.zeros(6 * SS._SR), None, clock2, 6 * SS._SR) if h[0] < 4.0 and h[1] > 2.0]      # stop AND go on its paper: that silence is ordered

# ------------------------------------------------------------------ E: the large words of the opening, the small line of the search words
from whatifs import shortab as AB, storyplace as PLACE
from tests.test_story_run import spoken
from tests.test_story_pics import first

def _picture(path, secs, boxes=(), noise=0, dark=90):
    """A made-up clip: an even picture with noise in some boxes of it (shares of the frame)."""
    w, h = PLACE.LOOK; rng = np.random.default_rng(5); f = np.full((h, w), dark, np.uint8)
    for x0, y0, x1, y1 in boxes: q = f[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]; q[:] = rng.integers(0, 255, q.shape)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}", "-r", "10", "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", str(path)], input=np.stack([f] * int(secs * 10 + 2)).tobytes(), check=True); return str(path)

def _laid(tmp_path, monkeypatch, said, face=None, boxes=()):
    """Five shots of 3 s; face = {shot: box}: what the face finder says of it."""
    clips = [_picture(tmp_path / f"p{k}.mp4", 3, boxes, dark=90 + k) for k in range(5)]; now = []; fr = PLACE._frames
    monkeypatch.setattr(PLACE, "_frames", lambda c, a, b, n: (now.append(clips.index(c)), fr(c, a, b, n))[1]); monkeypatch.setattr(PLACE, "faces", lambda ims: [(face or {})[now[-1]]] if now and now[-1] in (face or {}) else [])
    pl = {"shots": [{"start": 3.0 * k, "end": 3.0 * k + 3, "slow": 1.0} for k in range(5)], "top_s": 2.2, "promise": {"text": "ONE TWO"}, "topic": {"text": "one two", "at": []}}
    return PLACE.place(pl, clips, said, (0.8, 0.12), (0.5, 0.03))

def test_the_small_line_stands_once_in_a_calm_shot_without_words_never_first_last_or_on_a_face(tmp_path, monkeypatch):
    talk = lambda *free: [(3.0 * k, 3.0 * k + 2.9) for k in range(5) if k not in free]
    pl = _laid(tmp_path, monkeypatch, talk(0, 3, 4)); assert pl["topic"]["at"] == [[9.0, 12.0]]                 # shot 4 is the only one between the first and the last in which nobody speaks
    pl = _laid(tmp_path, monkeypatch, talk(1, 3), face={1: (0, 0, 1, 1)}); assert pl["topic"]["at"] == [[9.0, 12.0]]
    pl = _laid(tmp_path, monkeypatch, talk(2), boxes=[(0, 0.1, 1, 0.4)]); assert pl["topic"]["at"] == [[6.0, 9.0]] and pl["topic"]["y"] >= 0.4      # on the empty place of it
    pl = _laid(tmp_path, monkeypatch, talk(1, 2), face={2: (0, 0.1, 1, 0.5)}); x = pl["topic"]; assert len(x["at"]) == 1 and x["at"][0][1] - x["at"][0][0] >= PLACE.SMALL_S and (x["at"][0][0] == 3.0 or x["y"] >= 0.5)
    said = talk() + []; said[2] = (6.0, 7.3); pl = _laid(tmp_path, monkeypatch, said); assert pl["topic"]["at"] == [[7.3, 9.0]]      # nobody is silent for a whole shot: the longest rest of one, never beside a caption
    pl = _laid(tmp_path, monkeypatch, talk()); assert len(pl["topic"]["at"]) == 1 and 3.0 <= pl["topic"]["at"][0][0] < 12.0 and pl["topic"]["y"] <= 0.15      # they speak all the time: the upper edge of the calmest shot
    pl = _laid(tmp_path, monkeypatch, talk(), face={k: (0, 0, 1, 1) for k in range(5)}); assert pl["topic"]["at"] == []

def test_the_large_words_stand_two_seconds_clear_of_a_face_and_no_caption_with_them(tmp_path, monkeypatch):
    pl = _laid(tmp_path, monkeypatch, []); assert pl["promise"]["y"] == PLACE.OPEN_Y
    pl = _laid(tmp_path, monkeypatch, [], face={0: (0.3, 0.2, 0.6, 0.35)}); y = pl["promise"]["y"]; assert y + 0.12 <= 0.2 and y >= PLACE.OPEN_IN[0]
    pl = _laid(tmp_path, monkeypatch, [], face={0: (0.3, 0.05, 0.6, 0.25)}); y = pl["promise"]["y"]; assert y >= 0.25 and y + 0.12 <= PLACE.OPEN_IN[1] + 1e-6
    for i in range(5):
        st = first(i); v = spoken(st); v["timeline"]["units"].append({"text": "Then now", "start": 2.0, "end": 3.4, "words": [{"w": "Then", "s": 2.0, "e": 2.1}, {"w": "now", "s": 2.1, "e": 3.4}]}); pl = STR.plan(st, v); assert pl["promise"]["text"] and pl["top_s"] == STR.OPEN_S == 2.2; said, big, small = AB.story_words(v["timeline"]["units"], pl, 1080, 1920); pl["promise"]["y"] = 0.15
        rows = [l.split(",", 9) for l in open(AB.ass(v["timeline"], str(tmp_path / "a.ass"), pl, 1080, 1920), encoding="utf-8").read().splitlines() if l.startswith("Dialogue")]; top, cap = ([r for r in rows if r[3] == n] for n in ("Top", "Cap"))
        assert 1 <= len(top) <= 2 and {(r[1], r[2]) for r in top} == {(AB._ts(0), AB._ts(2.2))} and cap and min(r[1] for r in cap) >= AB._ts(2.2), top
        assert 0.15 + big[1] < 0.4 and big[0] <= 0.95 and small[1] < big[1] / 2 and AB.cap_band(pl, 1080, 1920)[0] > 0.15 + big[1]

def test_the_large_words_are_as_high_on_the_frame_as_the_captions(tmp_path):
    """Measured on a real frame of 1080 by 1920, drawn by the filter that burns them in."""
    pl = {"story": True, "format": "D", "seconds": 6.0, "loop_at": 6.0, "scenes": [], "shots": [], "top_s": 2.2, "promise": {"text": "Your shoes point at your crush", "y": 0.15}, "topic": {"text": "", "at": []}, "captions": {"on": True, "margin": 0.38, "words": 3}}
    tl = {"duration": 6.0, "units": [{"text": "SHOE.", "start": 3.0, "end": 5.0, "words": [{"w": "SHOE.", "s": 3.0, "e": 5.0}]}]}; p = AB.ass(tl, str(tmp_path / "a.ass"), pl, 1080, 1920)
    def rows(t):
        f = p.replace("\\", "/").replace(":", "\\:"); r = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x406080:s=1080x1920:r=5:d=5", "-vf", f"ass='{f}':fontsdir={AB._q(AB.fonts_dir())},select=gte(t\\,{t}),format=gray", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        on = (np.frombuffer(r, np.uint8).reshape(1920, 1080) > 240).sum(1) > 3; got = []; y = 0
        while y < 1920:
            if on[y]: z = y; y = next((k for k in range(y, 1920) if not on[k]), 1920); got.append((z, y - z))
            y += 1
        return [g for g in got if g[1] > 20], int(np.ptp(np.nonzero((np.frombuffer(r, np.uint8).reshape(1920, 1080) > 240).any(0))[0]))
    (big, wide), (cap, _w) = rows(1.0), rows(4.0); assert len(big) == 2 and len(cap) == 1, (big, cap); assert (min(h for _y, h in big) >= 0.95 * cap[0][1] or wide >= 0.85 * 1080) and big[0][1] >= 60 and 0.14 * 1920 <= big[0][0] and big[1][0] + big[1][1] <= 1920 / 3, (big, cap)

# ------------------------------------------------------------------ F: the books' new rules; a figure whose clothes are in a shot is in its figures
def test_the_two_books_carry_what_the_first_film_taught():
    brain, book = ST._file("STORY_BRAIN.md"), ST._file("DIRECTOR_BOOK.md"); rules, words = brain.split("## 3. RULES THAT HOLD")[1].split("## 4. HINTS")[0], brain.split("## 6. WORDS")[1].split("## 7.")[0]; two = book.split("## 3. THE FIRST TWO SECONDS")[1].split("## 4.")[0]
    for t in (rules, two): assert "The power acts ON the one it is about" in t and "never into the lens" in t and "resists" in t
    assert "one more arm, leg or foot" in rules.lower() and "one more arm, leg or foot" in book and "never what is seen in that moment" in words and "clear without a guess" in words and "what is seen in that moment" in book.split("## 6. WHAT TO CUT")[1].split("## 7.")[0]

def test_no_loop_is_forced_and_the_writer_is_told_when_the_camera_stands_still():
    """clip_words keeps a camera's move only in the hero shot and in a shot without people."""
    from whatifs import storypics as PICS
    end = ST._file("DIRECTOR_BOOK.md").split("## 10. ")[1].split("## 11.")[0]; assert end.startswith("THE END\n") and "No loop is forced." in end and "first frame" not in end and "every move you ask for" not in ST.form() and "in a shot with people that is not the hero shot the camera stands still today" in ST.form()
    st = first(); x = ST.shots(st)[0]; x.update(camera="slow push in", hero=False, figures=[st["figures"][0]["id"]]); assert "The camera: slow push in" not in PICS.clip_words(st, 1); x["hero"] = True; assert "slow push in" in PICS.clip_words(st, 1)

OLD_FIRST = ("a BROWN leather shoe in the air and a foot in a thick bright ORANGE knitted sock, his green cardigan is stretched long. At the lower left corner, large, from behind: the heel of one BLACK ankle boot and the hem of a COBALT-BLUE coat.", "The brown shoe slams down in front of us, his hips are pulled after it, his chest last.")
def test_a_figure_whose_clothes_a_shot_shows_is_added_to_it_before_a_picture_is_paid(monkeypatch):
    told = []; monkeypatch.setattr(ST, "log", lambda m, *a: told.append(m)); r = json.loads(ST._file(os.path.join("first", "shoes.json"))); r["beats"][0]["shots"][0].update(start=OLD_FIRST[0], act=OLD_FIRST[1], figures=["YOU"]); st = ST.read(r)      # the first shot as it was filmed: a stranger with bare legs stood in her coat
    before = [list(x["figures"]) for x in ST.shots(st)]; must = ST.filmed(st); assert ST.marked(st, "SH1") == [(1, "MAYA")] and ST.shots(st)[0]["figures"] == ["YOU", "MAYA"] and "MAYA" in st["beats"][0]["figures"]
    assert [x["figures"] for x in ST.shots(st)][1:] == before[1:] and ST.filmed(st) == must and len(told) == 1 and "shot 1" in told[0] and ST.marked(st) == []      # one sock alone (shot 2) is a detail; no clip more is bought; once
    from whatifs import storypics as PICS
    assert "COBALT-BLUE" in PICS.picture_words(st, 1) and "young woman" in PICS.picture_words(st, 1)

# ------------------------------------------------------------------ the new opening of the shoes
PAID_WORDS = {2: "c2ba44407c3b", 5: "fa0231ca5ca7", 6: "75777d98b7eb", 7: "a4ab660d25ba", 8: "7509c42b89d1", 12: "6c18f0699bd5", 14: "542aab528601", 15: "830659dced73"}      # of the first finished film's own orders, by shot: its picture's and its clip's
def test_of_the_shoes_only_two_shots_are_bought_anew_and_every_other_paid_piece_still_fits(tmp_path, monkeypatch):
    """paid() finds a picture or a clip by the words it was ordered with (_drawn_is): an archive with the pieces of the first film, and what is taken from it for the new paper. Shot 4 went: every later one has another number now than the one it was paid under."""
    import hashlib
    from whatifs import storypics as PICS, storysound as SS_
    st = ST.read(json.loads(ST._file(os.path.join("first", "shoes.json")))); ST.marked(st); now = lambda k: k - (k > 4); key = lambda k: hashlib.sha256((PICS._drawn_is(PICS.picture_words(st, k)) + "|" + PICS._drawn_is(PICS.clip_words(st, k))).encode()).hexdigest()[:12]
    assert {k: key(now(k)) for k in PAID_WORDS} == PAID_WORDS and set(ST.pictures(st)) - {now(k) for k in PAID_WORDS} == {1, 3}
    secs = [x["seconds"] for x in ST.shots(st)]; d = {"pictures": {}, "clips": {}}
    for k in range(1, 18):
        for what, n in (("pictures", f"p{k}.png"), ("clips", f"c{k}.mp4")): (tmp_path / n).write_bytes(b"x"); d[what][k] = [n, "", (PICS.picture_words if what == "pictures" else PICS.clip_words)(st, now(k)) if k in PAID_WORDS else "the older words", *([secs[now(k) - 1]] if what == "clips" else [])]
    (tmp_path / PICS.BACK).write_text(json.dumps(d)); pics, clips = PICS.paid(st, secs, str(tmp_path)); assert {k: os.path.basename(p) for k, (p, _s) in pics.items()} == {now(k): f"p{k}.png" for k in PAID_WORDS} and {k: os.path.basename(p) for k, (p, _s) in clips.items() if k in ST.filmed(st)} == {now(k): f"c{k}.mp4" for k in PAID_WORDS if k != 8}
    assert set(ST.filmed(st)) - set(clips) == {1, 3} and [l["say"] for l in ST.spoken(st)][-1] == "My turn." and "Tom leaves." not in ST.text(st) and "Don't move." in ST.text(st)

# ------------------------------------------------------------------ the first clip, seen by a stranger
@pytest.fixture
def clipped(monkeypatch, tmp_path, eye, setting):
    """make() of the first story with one stand-in maker, and a stranger who answers the first clip with `say` in a row; what a look says of clip n is `bad`."""
    from PIL import Image
    from tests.test_story_pics import Maker, first
    from whatifs import storypics as PICS, storyview as VIEW, stranger as STRG
    setting("STORY_FIRST_CLIP_ON", "TRUE"); s = type("S", (), {"say": [], "asked": [], "bad": []})(); s.maker = Maker("stand-in", tmp_path)
    monkeypatch.setattr(PICS, "_FILM", {}); monkeypatch.setattr(PICS, "frames", lambda path, n=5: [Image.new("RGB", (9, 16))] * n); monkeypatch.setattr(PICS, "moved", lambda img, out, secs, k, fps=30: open(out, "wb").write(b"code") and out); monkeypatch.setattr(PICS, "makers", lambda ep, wd: [s.maker])
    def seen(path, st, ep): s.asked.append(path); return {"status": s.say.pop(0), "why": "he does not say to whom", "answer": None}
    monkeypatch.setattr(STRG, "first_clip", seen); real = PICS.look
    monkeypatch.setattr(PICS, "look", lambda path, st, k, sheet, ep: {"faults": s.bad, "appeal": 1.0, "draw": ""} if len(s.asked) and path.endswith(".mp4") else real(path, st, k, sheet, ep))
    st = first(); ST.shots(st)[0]["hero"] = True; [ST.shots(st)[0].pop(k, None) for k in ("layers", "take", "same", "reverse")]; s.st = st; s.make = lambda: PICS.make(st, [2.0] * len(ST.shots(st)), "SHST", str(tmp_path / "wd")); s.ones = lambda: [w for what, v in s.maker.asked if what == "clips" for k, w, _s in v if k == 1]; return s

def test_a_first_clip_he_understands_is_bought_once(clipped):
    clipped.say = ["named"]; r = clipped.make(); assert len(clipped.ones()) == 1 and r["first_clip"]["status"] == "named"

def test_one_he_does_not_understand_is_filmed_once_more_with_the_reason_in_front(clipped):
    clipped.say = ["missed", "named"]; r = clipped.make(); one, two = clipped.ones(); assert two.startswith("Seen at the first look") and clipped.st["power"].rstrip(".")[:40] in two and two.endswith(one[-200:]) and one[:200] in two and len(two) <= len(one) + 60 and r["first_clip"]["status"] == "named" and clipped.asked[0] != clipped.asked[1]

@pytest.mark.parametrize("say, bad", [(["missed", "missed"], []), (["missed"], [("hand", "six fingers")])])
def test_a_second_one_that_is_no_better_is_not_taken_and_holds_nothing(clipped, say, bad):
    clipped.say, clipped.bad = list(say), bad; r = clipped.make(); assert len(clipped.ones()) == 2 and r["first_clip"]["status"] == "missed" and r["stood_in"] == []

def test_no_money_for_one_more_and_a_silent_stranger_change_nothing(clipped, monkeypatch):
    real = clipped.maker.clips; monkeypatch.setattr(clipped.maker, "clips", lambda want, pics: {} if want[0][1].startswith("Seen at") else real(want, pics)); clipped.say = ["missed"]; r = clipped.make(); assert r["first_clip"]["status"] == "missed" and r["stood_in"] == []

def test_it_ships_off_and_then_costs_nothing(clipped, setting):
    has = lambda: "first_clip" in {x["key"] for x in STR.lines([])}; assert core.DEFAULTS["STORY_FIRST_CLIP_ON"][0] == "FALSE" and "off until its question has been tried on real clips" in core.DEFAULTS["STORY_FIRST_CLIP_ON"][1] and has()
    setting("STORY_FIRST_CLIP_ON", core.DEFAULTS["STORY_FIRST_CLIP_ON"][0]); assert not has(); r = clipped.make(); assert clipped.asked == [] and r["first_clip"] is None

def test_he_sees_five_pictures_in_order_and_is_told_nothing(monkeypatch, eye, asked):
    from PIL import Image
    from whatifs import models as M, storypics as PICS, stranger as STRG
    st = ST.read(json.loads(ST._file(os.path.join("first", "shoes.json")))); log = []; monkeypatch.setattr(PICS, "frames", lambda path, n=5: [Image.new("RGB", (9, 16))] * n)
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: log.append((system + prompt, len(images))) or {"happens": "shoes drag a man over a floor", "pulls": "to the boot of a woman"})
    asked.say["story_view"] = [{"same": "no"}]; r = STRG.first_clip("c.mp4", st, "SHF"); assert r["status"] == "missed" and log[0][1] == 5 and not re.search("shoe|crush|office", log[0][0], re.I) and st["title"] not in log[0][0] and "to the boot of a woman" in r["why"]
    asked.say["story_view"] = [{"same": "yes"}]; assert STRG.first_clip("c.mp4", st, "SHF")["status"] == "named"
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: None); assert STRG.first_clip("c.mp4", st, "SHF")["status"] == "unread"
