"""JOB K38 (3): music made for this film with Google's Lyria, ordered from its own story, heard once, cut to its moments, and the library where that fails. See docs/CURRENT/SYSTEM.md."""
import base64, io, os
import numpy as np, pytest, soundfile as sf
from whatifs import comicfilm as CF, core, costguard as CG, governor as G, musicmade as MM, samplekinds as SK, score as SC, sellers as SL, setfilm as SF, storysound as SS

FID, FX, RATE, TOTAL = "K38FILM", 118.9, 16000, 200.0
NAMES = ("Orla", "Bram", "Quillon")
SAID = [f"Orla keeps the lamp on the far rock, night {k}." if k % 3 else f"Bram rows out to Quillon reef, night {k}." for k in range(40)]


def story():
    """A made-up love story of 200 seconds: forty lines of five seconds, sad at first, frightening in the middle, warm at the end, with three great moments."""
    lines = [{"say": t, "who": "Orla", "face": "sad" if k < 13 else "scared" if k < 27 else "happy"} for k, t in enumerate(SAID)]
    words, spans = [], []
    for k, t in enumerate(SAID):
        a = len(words); parts = t.split()
        words += [{"w": w, "t0": round(k * 5.0 + i * 4.0 / len(parts), 3), "t1": round(k * 5.0 + (i + 1) * 4.0 / len(parts), 3)} for i, w in enumerate(parts)]
        spans.append({"first": a, "last": len(words) - 1})
    moments = [{"line": 9, "word": 0, "at": 0, "out_from": -1.0, "out_to": 0.0}, {"line": 24, "word": 0, "at": 0, "out_from": -2.0, "out_to": 0.0},
               {"line": 34, "word": 0, "at": 0, "out_from": -3.0, "out_to": 0.0, "kind": "deep"}]
    lines[34]["climax"] = lines[34]["strike"] = True
    return {"paper": {"tell_kind": "LOVE", "people": [{"name": n} for n in NAMES]}, "lines": lines, "moments": moments}, {"words": words, "lines": spans}


def tune(secs, rise=40.0, loud=0.25, end="fades", seed=1):
    """A stand-in piece: a quiet tone, loud from `rise` on; it fades out at its end, or stops at full level."""
    t = np.arange(int(secs * RATE)) / RATE
    x = np.sin(2 * np.pi * (220 + seed) * t) * np.where(t < rise, 0.02, loud)
    if end == "fades": x *= np.clip((secs - t) / 4.0, 0.0, 1.0)
    out = io.BytesIO(); sf.write(out, x.astype(np.float32), RATE, format="WAV", subtype="PCM_16"); return out.getvalue()


class Lyria(list):
    """Google's answer, faked at samplekinds.call: every order is kept, each gets the next piece."""
    def __init__(self, make=None): super().__init__(); self.make = make or (lambda k: tune(118.0, seed=k))
    def __call__(self, kind, text, refs=(), **kw):
        self.append({"kind": kind, "words": text, "refs": [r[1] for r in refs]})
        return {"state": "paid", "usd": 0.10, "data": self.make(len(self)), "extra": None, "model": "lyria-4", "why": ""}


@pytest.fixture
def film(tmp_path, monkeypatch, setting):
    monkeypatch.setenv("GEMINI_KEY", "k"); setting("USD_INR", str(FX)); setting("COMIC_FILM_MAX_INR", "1900")
    lyria = Lyria(); monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SK, "call", lyria); MM.LAID.clear()
    script, clock = story(); p = {"id": FID, "seconds": TOTAL, "step": "sound", "title": "t", "plan": {}, "next": ""}
    def ready(p_=p, reader=None): return MM.ready(p_, script, {"clock": clock, "seconds": TOTAL}, str(tmp_path), reader=reader)
    yield type("F", (), {"p": p, "script": script, "clock": clock, "wd": str(tmp_path), "lyria": lyria, "ready": staticmethod(ready)})
    MM.LAID.clear()


def spent(fid=FID): core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == fid and r.get("item") == "gemini_music"]


# ------------------------------------------------------------------ the maker and the order
def test_lyria_is_asked_for_and_its_piece_read(monkeypatch):
    sent = []; data = tune(2.0, rise=1.0)
    class R:
        status_code = 200
        def json(self): return {"steps": [{"type": "model_output", "content": [{"type": "text", "text": "[0:00] intro"}, {"type": "audio", "mime_type": "audio/mpeg", "data": base64.b64encode(data).decode()}]}]}
    class H:
        def post(self, url, **k): sent.append(k["json"]); return R()
    monkeypatch.setenv("GEMINI_KEY", "k")
    got = SK.call("music_made", "a theme", http=H()); ref = SK.call("music_made", "it returns", refs=[(b"ID3x", "audio/mpeg")], http=H())
    assert got["state"] == "paid" and got["usd"] == 0.10 and got["data"] == data and got["model"] == "lyria-4" and ref["state"] == "paid"
    assert sent[0] == {"model": "lyria-4", "input": [{"type": "text", "text": "a theme"}]}
    assert [x["type"] for x in sent[1]["input"]] == ["audio", "text"] and sent[1]["input"][0]["mime_type"] == "audio/mpeg"
    assert SK.KINDS["music_made"]["bound"] == 0.10 and SL.item("music_made") == "gemini_music"


def test_the_order_is_the_films_own_story_and_holds_none_of_its_words():
    script, clock = story(); got = MM.orders(script, clock, TOTAL); words = [o["words"] for o in got]; every = "\n".join(words)
    assert len(got) == 3 and got[0]["a"] == 0 and got[-1]["b"] == TOTAL and all(x["b"] == y["a"] for x, y in zip(got, got[1:]))      # one piece a great moment (K38c)
    assert every.isascii() and all(len(w) <= SK.text_most("music_made") for w in words)
    assert not any(n in every for n in NAMES) and not any(w in every for w in ("lamp", "reef", "rows"))      # no story text leaves with the order
    for need in ("Instrumental only", "no singing", "no spoken words", "love story", "hum", "Do not imitate any artist or song", "Instruments:", "never a slow fade in"): assert need in words[0], need
    assert "tender" in every and "mysterious" in every      # the moods of the score's own parts
    assert "returns, the same tune" in words[1] and "resolves under the last line" in words[-1]
    for o in got:
        (at, quiet), = o["moments"]; assert f"At about {int(at - o['a']) // 60}:{int(round(at - o['a'])) % 60:02d}: near silence for {quiet:g} seconds" in o["words"]
    assert got[-1]["at"] == pytest.approx(170, abs=1.0) and got[0]["at"] <= 40


def test_three_pieces_up_to_855_seconds_and_four_above():      # 1 Jan 2027 (order 8, job 100 b): it was four from 360 s on; the price of the fourth is kept for a second try
    assert MM.pieces_n(200.0) == MM.pieces_n(525.0) == MM.pieces_n(855.0) == 3 and MM.pieces_n(860.0) == 4


# ------------------------------------------------------------------ the buying
def test_the_pieces_are_bought_once_kept_and_counted(film):
    got = film.ready(); assert [c["kind"] for c in film.lyria] == ["music_made"] * 3 and len(got) == 3
    assert [x["refs"] for x in film.lyria] == [[], ["audio/mpeg"], ["audio/mpeg"]]      # every later piece hears the first one's theme
    rows = spent(); assert len(rows) == 3 and {r["provider"] for r in rows} == {"google"} and sum(float(r["inr"]) for r in rows) == pytest.approx(0.30 * FX, abs=0.02)
    assert all(os.path.isfile(os.path.join(film.wd, x["file"])) for x in got) and "music" in SF._rows(film.p)      # a file of each piece is kept with the film
    assert len(MM.LAID[FID]) == int(TOTAL * SS._SR)
    MM.LAID.clear(); assert film.ready() and len(film.lyria) == 3 and FID in MM.LAID      # a second mix buys nothing


def test_the_rise_of_a_piece_meets_the_films_moment(film):
    film.ready(); track = MM.LAID[FID]
    level = lambda a, b: float(np.sqrt(np.mean(track[int(a * SS._SR):int(b * SS._SR)] ** 2)))
    assert level(171.0, 173.0) > 5 * level(166.0, 169.0)      # the pieces rise at their second 40; the film's deepest moment is at 170


@pytest.mark.parametrize("fault, make", [("cut off", lambda k: tune(30.0, rise=10.0, seed=k))])
def test_a_bad_piece_is_made_once_again_then_the_library(film, fault, make):
    film.lyria.make = make; assert film.ready() is None
    assert len(film.lyria) == 2 and FID not in MM.LAID and len(spent()) == 2 and film.p["music"]["faults"][-1].startswith(fault)
    assert film.ready() is None and len(film.lyria) == 2      # and no third time


@pytest.mark.parametrize("fault, make", [("cut off: it stops at full level", lambda k: tune(118.0, end="stops", seed=k)), ("too loud", lambda k: tune(118.0, loud=1.0, rise=0.0, seed=k))])
def test_a_loud_piece_or_a_hard_stop_is_mended_by_code_and_bought_once(film, tmp_path, fault, make):
    """K83 (1 Jan 2027, his item 1931: no petty second tries)."""
    raw = tmp_path / "raw.mp3"; raw.write_bytes(make(1)); assert MM.listen(str(raw), 30.0) == fault      # as it comes from the maker
    film.lyria.make = make; got = film.ready()
    assert len(got) == 3 and len(film.lyria) == 3 and len(spent()) == 3 and FID in MM.LAID and not film.p["music"]["faults"]
    assert [MM.listen(os.path.join(film.wd, x["file"]), 30.0) for x in got] == ["", "", ""]


def test_a_voice_in_it_is_heard_by_the_films_own_ear(film):
    heard = []
    def reader(path): heard.append(path); return [(1.0, 1.4, "we"), (1.5, 1.9, "sail"), (2.0, 2.4, "at"), (2.5, 2.9, "dawn")]
    assert film.ready(reader=reader) is None and len(film.lyria) == 2 and len(heard) == 2 and "a voice" in film.p["music"]["faults"][0]
    assert MM.voiced([(0.0, 1.0, "Thank"), (1.0, 1.5, "you."), (2.0, 3.0, "[Music]"), (3.0, 3.5, "you")]) is False      # what the reader makes up over music


def test_the_cell_of_the_most_and_the_films_stop_hold_it(film, setting, monkeypatch):
    film.lyria.make = lambda k: tune(215.0, seed=k)
    setting("FILM_MUSIC_MAX_USD", "0.10"); got = film.ready(); assert len(film.lyria) == 1 and len(got) == 1 and FID in MM.LAID      # one piece is all the cell pays, and one covers this film
    assert MM.planned(525.0) == 0      # it would not cover a film of 525 s: that one takes the library
    other = dict(film.p, id="K38TIGHT"); other.pop("music"); setting("COMIC_FILM_MAX_INR", "5"); assert film.ready(other) is None and len(film.lyria) == 1


@pytest.mark.parametrize("how", ["off", "no key", "short", "money"])
def test_no_film_waits_for_music(film, setting, monkeypatch, how):
    if how == "off": setting("FILM_MUSIC_MADE_ON", "FALSE")
    if how == "no key": monkeypatch.delenv("GEMINI_KEY")
    if how == "short": film.p["seconds"] = 100.0; monkeypatch.setattr(SC, "LONG_S", 300.0)
    if how == "money": monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "spoken for"))
    assert film.ready() is None and not film.lyria and FID not in MM.LAID


def test_a_maker_that_fails_never_stops_the_film(film, monkeypatch):
    def boom(*a, **k): raise OSError("no route")
    monkeypatch.setattr(SK, "call", boom); assert film.ready() is None and FID not in MM.LAID


def test_a_piece_heard_in_an_earlier_film_is_a_note_and_buys_no_second_one(film, capsys):      # K83: an earlier piece of ours may serve a later film (musicmade._borrow does it on purpose)
    film.lyria.make = lambda k: tune(118.0, seed=1 + (k - 1) % 3)      # the maker gives the same three pieces again and again
    film.p["id"] = "K38ONE"; assert len(film.ready()) == 3
    two = dict(film.p, id="K38TWO"); two.pop("music"); assert len(film.ready(two)) == 3 and len(film.lyria) == 6 and not two["music"]["faults"] and "another film's piece" in capsys.readouterr().out


# ------------------------------------------------------------------ the mix and the money
def test_the_score_plays_the_made_pieces_and_the_library_without_them(film):
    script = dict(film.script, rows=[])
    _y, plain = SC.wave(script, film.clock, TOTAL, FID); assert plain and not any("made" in n for _t, n in plain)
    film.ready(); y, laid = SC.wave(script, film.clock, TOTAL, FID)
    assert laid and all(n.endswith(" made") for _t, n in laid) and len(y) == int(TOTAL * SS._SR)
    assert np.sqrt(np.mean(y[int(168.5 * SS._SR):int(169.9 * SS._SR)] ** 2)) == 0      # the breath before the strongest moment stays
    assert np.array_equal(CF.music("TENDER", int(TOTAL * SS._SR), FID), MM.LAID[FID])


def test_the_films_sound_step_asks_for_its_music_first(tmp_path, monkeypatch):
    asked = []
    def bed(*a, **k): raise KeyboardInterrupt
    sf.write(str(tmp_path / "voice.wav"), np.zeros(100), 48000)
    monkeypatch.setattr(MM, "ready", lambda p, script, v, wd: asked.append(p["id"])); monkeypatch.setattr(CF, "bed", bed)
    with pytest.raises(KeyboardInterrupt): CF.sound({"id": FID}, {"lines": [], "rows": []}, {"clock": {}, "seconds": 200.0, "units": []}, str(tmp_path))
    assert asked == [FID]


def test_the_films_price_and_its_stop_count_it(film, setting):
    line = next(x for x in CG.paid_steps("long", seconds=525.0) if x["key"] == "film_music")
    assert line["usual_inr"] == pytest.approx(3 * 0.10 * FX) and line["most_inr"] == pytest.approx(0.40 * FX)
    p = {"id": "Q", "seconds": 525.0}; price, rest = CF.price_inr(p), CF.rest_inr(p, "pictures")
    assert MM.left_inr(p) == pytest.approx(3 * 0.10 * FX + MM.ASK_MOST_INR) and MM.left_inr(dict(p, music={})) == 0
    setting("FILM_MUSIC_MADE_ON", "FALSE")
    assert CF.rest_inr(p, "pictures") == rest      # no gate keeps it free: it never takes the room of a painting or a moving scene
    assert price - CF.price_inr(p) == pytest.approx(0.40 * FX + MM.ASK_MOST_INR) and not any(x["key"] in ("film_music", "film_composer") for x in CG.paid_steps("long"))      # the composer's ask too


def test_googles_credit_pays_it(film, setting):
    from whatifs.org import finance as FIN
    setting("GOOGLE_CREDIT_MONTH_INR", "1000"); setting("GOOGLE_CREDIT_PROVEN_AT", core.now_utc().strftime("%Y-%m-%d")); film.ready(); core.flush_costs(); FIN._cache.clear()      # the cover reads the ledger again after its own short cache
    assert FIN.google_cover() == pytest.approx(0.30 * FX, abs=0.02)
