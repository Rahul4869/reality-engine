"""Nothing of ours may look made by a template (help desk, 2 Jan 2027; YouTube's page on inauthentic content): the lengths of the shots our own movement makes out of a painting, each story's own length, and no fixed
sentence under every upload."""
import statistics

import pytest

from whatifs import ownmove as OM, recipes as R, telling as TL

# film one's real paper of 30 Dec 2026: the seconds of each scene (a long one in two, as a painting holds), and where the voice ends a line in it
PAPER = [[4.3, [3.8]], [3.5, [0.8]], [3.5, [3.0]], [3.2, [2.1]], [3.5, [3.0]], [5.0, []], [5.0, [4.6]], [6.3, []], [3.4, [1.5, 2.9]], [5.1, []], [5.2, [2.2, 3.2, 4.8]], [5.2, []], [5.2, [4.7]], [4.5, [2.7]], [3.3, [2.8]], [3.5, []], [3.5, [3.0]], [6, [4.2]], [6.0, [5.5]], [5.2, [2.2]], [4.8, [0.8, 4.3]], [4.8, []], [4.7, [1.4, 2.7, 4.3]], [6, [4.6]], [4.4, []], [4.7, [2.1, 4.2]], [4.0, []], [4.0, [3.5]], [6, [5.3]], [4.3, []], [6.0, [2.1, 5.5]], [3.8, []], [3.8, [2.2, 3.3]], [5.8, []], [5.8, [5.2]], [4.7, [2.4]], [6.1, [5.6]], [4.1, [2.3]], [4.6, [4.1]], [4.6, []], [5.4, [1.4, 3.0, 4.9]], [4.0, []], [4.0, [3.5]], [4.5, []], [3.4, [1.4, 3.0]], [4.3, []], [5.5, [2.5]], [3.0, []], [5.2, [4.8]], [4.9, [2.7]], [5.1, [4.6]], [4.3, []], [4.3, [3.8]], [6.5, [6.0]], [3.8, []], [3.8, [3.3]], [3.7, []], [4.1, [1.8, 3.0, 3.6]], [5.8, []], [5.8, [5.5]], [4.3, [0.9]], [4.3, [4.0]], [6, [3.9]], [4.2, []], [4.2, [3.8]], [5.8, []], [3.6, [3.1]], [2.9, []], [5.2, [1.5, 4.7]], [4.1, [1.2]], [5.7, [1.3, 5.2]], [3.9, []], [3.9, [3.4]], [4.7, []], [4.7, [4.2]], [4.2, [2.9]], [4.1, [3.6]], [6.1, [3.0]], [3.9, [3.4]], [4.0, []], [4.0, [3.5]], [6.5, []], [3.5, [1.4, 3.0]], [3.5, []], [3.5, [3.0]], [4.5, []], [4.5, [4.0]], [5.2, [1.5, 2.4]], [5.2, [4.7]], [4.4, []], [4.4, [3.9]], [4.8, []], [4.8, [4.2]], [4.8, [1.9]], [4.8, [4.4]], [4.9, [1.3]], [5.7, [5.2]], [3.5, []], [3.5, [3.0]], [4.6, []], [5.1, [2.0, 4.6]], [4.6, [2.7]], [5.4, [2.3, 3.3, 4.9]], [6.2, [2.0, 5.7]], [4.5, []], [3.4, [3.0]]]
WHO = [{"who": "A", "at": [.3, .4], "r": .09, "mouth": None, "speaks": []}, {"who": "B", "at": [.68, .42], "r": .08, "mouth": None, "speaks": []}]


def _words(secs, ends):
    """A word every .36 s; where the real voice ends a line, the word before carries the stop."""
    out = [{"w": f"word{k}", "t": round(k * .36, 2), "e": round(k * .36 + .3, 2)} for k in range(int(secs / .36))]
    for e in ends: min(out, key=lambda w: abs(w["e"] - e))["w"] += "."
    return out


def film(tmp_path, tall=False, deed=True):
    """The whole paper through ownmove.planned: every recipe in turn, as a reader names them."""
    from PIL import Image
    Image.new("RGB", (900, 1600) if tall else (1600, 900), (90, 110, 140)).save(tmp_path / "a.png"); names = list(R.RECIPES); jobs = []
    for i, (secs, ends) in enumerate(PAPER):
        words = _words(secs, ends); land = words[int(len(words) * (.3, .5, .65)[i % 3])]["w"].strip(".") if deed else ""
        jobs.append({"key": f"s{i:03d}", "first": str(tmp_path / "a.png"), "secs": secs, "tall": tall, "scene": {"words": words}, "eye": {"ok": True, "heads": [dict(h) for h in WHO], "recipe": names[i * 7 % len(names)], "second": names[(i * 7 + 3) % len(names)], "land": land, "speaks": [], "does": []}})
    return OM.planned(jobs, str(tmp_path))


@pytest.mark.parametrize("tall", (False, True))
def test_the_shots_of_a_film_are_not_cut_by_a_timer(tmp_path, tall):
    plans = film(tmp_path, tall); D = [d for p in plans.values() for d in R.lengths_of(p)]; print(f"LENGTHS tall={tall}: {len(plans)} paintings, {len(D)} shots, mean {statistics.mean(D):.2f} s, alike {R.alike(D):.0%}")
    assert len(plans) == len(PAPER) and len(D) >= 1.8 * len(plans) and R.alike(D) <= .30, R.alike(D)
    assert min(D) >= R.SHOT_MIN_S - .05 and max(D) <= R.QUIET_LAST_MAX_S + .05


def test_a_blow_is_short_and_what_it_left_stands():
    hit, after, face, chase, shown = [], [], [], [], []
    for n in range(40):
        say = lambda rec, **m: R.plan({"scene": f"{rec}{n}", "pic": "a.png", "secs": 5.4, "words": _words(5.4, [2.0, 3.9]), "pic_w": 3344}, {"ok": True, "heads": [dict(h) for h in WHO], "recipe": rec, "second": rec, "land": "word6", "speaks": [], "does": []})
        d = R.lengths_of(say("blow")); hit.append(min(d)); after.append(max(d)); face += [max(R.lengths_of(say("stare")))]; chase += R.lengths_of(say("chase")); shown.append(R.lengths_of(say("towering"))[-1])
    mean = statistics.mean; assert R.SHOT_MAX_S < max(shown) <= R.QUIET_LAST_MAX_S + .05 and mean(shown) > 2.2, shown      # a reveal may stand alone for four seconds
    assert mean(hit) < 1.2 < 1.9 < mean(after) and mean(face) > mean(chase) + .5 and mean(chase) < 1.5, (mean(hit), mean(after), mean(face), mean(chase))


def test_a_cut_falls_where_the_voice_begins_a_new_phrase():
    on = every = 0
    for n in range(30):
        words = _words(5.6, [1.8, 3.7]); p = R.plan({"scene": f"q{n}", "pic": "a.png", "secs": 5.6, "words": words, "pic_w": 3344}, {"ok": True, "heads": [dict(h) for h in WHO], "recipe": "stare", "second": "grief", "land": "", "speaks": [], "does": []})
        breaths = R._breaths(words, 5.6); cuts = [s["at"] for s in p["shots"][1:]]; every += len(cuts); on += sum(min(abs(c - b) for b in breaths) <= .05 for c in cuts)
    assert len(breaths) == 2 and on / every >= .4, (on, every)


def test_each_story_gets_a_length_of_its_own(monkeypatch):
    from whatifs import comicfilm as CF, comicwrite as CW
    ids = [f"SC2027{k:04d}" for k in range(60)]; monkeypatch.setattr(CF, "papers", lambda: [({"id": i}, {}) for i in ids]); got = [TL.aim(i) for i in ids]
    assert all(len({got[k], got[k + 1], got[k + 2]}) == 3 for k in range(58)) and len(set(got)) == TL.AIMS and min(got.count(a) for a in set(got)) >= 6      # never that of either film before it, and all of them in turn
    assert min(a for a, _b in got) >= int(490 * CW.WPS) and max(b for _a, b in got) == TL.too_long_words() and all(a >= TL.shortest_words() for a, _b in got)      # none under 8 minutes 10 of film
    assert sum(b for _a, b in got) / 60 < TL.too_long_words() - 50 and TL.aim("SC2027new") not in got[-2:]      # a story not yet on paper follows the last ones
    monkeypatch.setattr(CF, "papers", lambda: 1 / 0); assert TL.aim(ids[0]) in TL.aims()      # a tab that cannot be read stops no story
    monkeypatch.setattr(TL, "shortest_words", lambda: TL.too_long_words() - 40); assert TL.aim(ids[0]) == (TL.shortest_words(), TL.too_long_words())


def test_no_sentence_stands_under_every_upload(setting):
    from whatifs import release as REL
    from tests.test_rulings2_24dec import FILM
    setting("CHANNEL_NAME", "A Name For This Test"); own = dict(FILM, id="SHX2", title="The Well That Answered", script="You call into the well. It says your name back before you do.")
    a, b = (REL.texts(x) for x in (FILM, own)); lines = lambda tx: {x.strip() for t in (tx["youtube"]["description"], tx["instagram"]["caption"], tx["facebook"]["description"]) for x in t.split("\n") if x.strip() and not x.startswith("#")}
    assert lines(a) and lines(b) and not lines(a) & lines(b) and "A Name For This Test" not in str((a, b)) and a["youtube"]["description"].split("\n")[0].strip()[:1] not in ("", "#")


# ------------------------------------------------------------------ the words under it
def test_this_storys_words_lead_and_the_fixed_hashtag_fills_up(setting):
    """RED before: #whatif led under every film, and fifteen near-alike tags went with it."""
    from whatifs import seo as SEO
    setting("SHORT_HASHTAGS", "#whatif #shorts #story"); rows = [{"id": f"S{k}", "title": t, "premise": t, "slate": f"story:S{k}"} for k, t in enumerate(("What If You Could Stop Time?", "What If Your Shadow Left?"))]; got = []
    for r in rows:
        tx = SEO.texts(r, r["title"], "He stops the clock.", ""); marks = tx["youtube"]["description"].split("\n")[-1].split(); own = SEO.story_words(r); got.append(marks[0])
        assert marks[0] == "#" + own[0].replace(" ", "") and marks[len(own[:2])] == "#whatif" and len(marks) == 3
        assert 3 <= len(tx["youtube"]["tags"]) <= 8 and tx["youtube"]["tags"][0] in own + ["how to stop time"]
    assert got[0] != got[1]
    setting("SHORT_HASHTAGS", ""); assert "#" not in str(SEO.texts(rows[0], rows[0]["title"], "He stops the clock.", ""))


def test_the_writer_hears_how_the_last_five_began_and_never_a_third_teller_of_one_kind(monkeypatch):
    """RED before: two openings, and a rule for one kind of teller alone; the four last films were told by whoever came for the hero."""
    from whatifs import comicfilm as CF, comicidea as CI, telling as TL
    opened = lambda k: f"Opening number {k} of a story whose first sentence goes on and on without an end"
    monkeypatch.setattr(CF, "papers", lambda: [({"id": f"F{k}"}, {"title": f"What If You Could Carry The {k} Seas Home?", "opened": opened(k)}) for k in range(9)]); monkeypatch.setattr(CI, "newest", lambda _t: [])
    text = TL._before("NEW"); assert len(text) <= TL.BEFORE_MOST and text.count(", which began: ") == 5 and text.count("\n- ") == 9 and "never tells a third" in text and "stood by" in text


# ------------------------------------------------------------------ the phone's looks at a wide painting, and a Short's cover
def test_two_looks_at_one_painting_never_stand_equally_long():
    """RED before: a scene of two looks was cut in the middle, one of three in thirds."""
    from whatifs import ownfilm as OF
    words = lambda *at: [x for t in at for x in ({"w": "there,", "t": t - .4, "e": t - .2}, {"w": "and", "t": t, "e": t + .1})]
    for n, secs, lands in ((2, 4.5, 3.0), (2, 4.5, .4), (3, 6.0, 4.5), (3, 6.0, .5), (2, 3.6, 2.9)):
        got = OF._stands(n, secs, lands); assert abs(sum(got) - secs) < 1e-6 and min(got) >= OF.LOOK_S - 1e-6 and all(abs(a - b) > .25 for i, a in enumerate(got) for b in got[i + 1:]), (n, secs, lands, got)
        deed = got[0] if lands < 1 else got[-1]; assert deed == max(got)      # the deed's look stands longest
    assert OF._stands(2, 4.5, 3.0, words(1.7))[0] == 1.7 and OF._stands(2, 4.5, .4, words(2.9))[0] == 2.9 and OF._stands(1, 4.0, 2.0) == [4.0]      # on the voice's breath; whoever fits one look keeps its four seconds


def test_a_covers_words_stand_in_the_upper_middle_clear_of_faces_and_i_stays_i(tmp_path, monkeypatch):
    """RED before: "i'm", at row 1620 under YouTube's own writing."""
    from PIL import Image, ImageDraw
    from whatifs import coverquiet as CQ, scenecut as SC
    shot = str(tmp_path / "f.png"); Image.new("RGB", (1080, 1920), (40, 60, 90)).save(shot); monkeypatch.setattr(CQ, "frame", lambda f, *_a: f)
    said = [{"who": "m", "text": "I'm not your hero.", "start": 1, "end": 2}, {"who": "b", "text": "Then run.", "start": 3, "end": 4}, {"who": "b", "text": "The end.", "start": 8, "end": 9}]; drawn = []; real = ImageDraw.ImageDraw.text
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", lambda self, xy, text, *a, **k: drawn.append((xy[1], text)) or real(self, xy, text, *a, **k))
    for kw in ({}, {"said": said, "hero": ("m",)}):
        drawn.clear(); SC.cover(shot, "What If You Could Freeze Time", str(tmp_path / "c.jpg"), **kw); free = [y for y, _t in drawn]; assert 260 <= min(free) < 480 and max(free) < 1000, drawn
        if kw: assert any("I'm" in t for _y, t in drawn) and not any("i'm" in t for _y, t in drawn)
        face = [380, 420, 700, 500]; drawn.clear(); SC.cover(shot, "What If You Could Freeze Time", str(tmp_path / "c.jpg"), eyes=[face], **kw); ys = [y for y, _t in drawn]; assert min(ys) >= 600 and max(ys) < 1250, drawn      # under the whole face, still over YouTube's writing
