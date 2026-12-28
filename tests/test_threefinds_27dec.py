"""THREE SMALL FINDINGS (27 Dec 2026): a Short shows the price at once (story book, film laws L2 for a Short, and the scene cut from a long film), a long film's title names one picturable thing, and tears read on a phone. Made-up papers and Node sums only; nothing is bought."""
import hashlib, json, pathlib, shutil, subprocess
import pytest
from whatifs import clickrules as CK, filmlaws as FL, storyshort as SS
from tests.test_filmlaws_26dec import short
from tests.test_scenecut_26dec import film as scenecut_film

ROOT = pathlib.Path(__file__).resolve().parents[1]
BRAIN = ROOT / "whatifs" / "data" / "story" / "STORY_BRAIN.md"
BRAIN_LEN_BEFORE = 14120


# ------------------------------------------------------------------ 1a. the story book
def test_the_first_of_the_five_questions_asks_for_the_price_by_the_fourth_second():
    text = BRAIN.read_text(encoding="utf-8")
    q = next(l for l in text.splitlines() if l.startswith("FIVE QUESTIONS"))
    assert "Which impossible thing is SEEN within the first second, and by the fourth second what it costs or threatens, on a body or a thing (a pure wish shows what would end it)?" in q
    assert q.count("?") == 5


def test_the_silly_first_use_carries_its_price_and_the_book_hardly_grows():
    text = BRAIN.read_text(encoding="utf-8")
    line = next(l for l in text.splitlines() if "quick silly first use" in l)
    assert "price" in line and "before or inside" in line
    assert len(text) - BRAIN_LEN_BEFORE <= 120
    assert hashlib.sha256(text.encode()).hexdigest() in SS.BOOKS.values()


# ------------------------------------------------------------------ 1b. the film laws, a Short's L2
def _short_with_proof_price(price="walks home alone"):
    ls = short()
    ls[1].update(price=price)
    return ls


def test_a_short_proof_line_carries_its_price_in_at_most_six_words():
    assert FL.faults(FL.named(_short_with_proof_price()), "short") == []
    l2 = next(l for l in FL.SHORT_TEXT.splitlines() if l.startswith("L2."))
    assert '"price"' in l2 and "six words" in l2 and "by second 5" in l2 and "costs or threatens" in l2


def test_a_short_without_a_price_or_with_a_long_one_is_one_mendable_fault():
    for spoil, why in ((lambda ls: ls[1].pop("price"), "price"), (lambda ls: ls[1].update(price=""), "price"),
                       (lambda ls: ls[1].update(price="one two three four five six seven"), "six")):
        ls = _short_with_proof_price(); spoil(ls)
        got = FL.faults(FL.named(ls), "short")
        assert len(got) == 1 and why in got[0] and got[0].startswith("line 1"), got


def test_a_short_whose_price_comes_after_five_seconds_is_a_fault():
    ls = _short_with_proof_price()
    ls[0]["say"] = "what if your shadow left you and walked off with the dog and the red spoon today now"
    got = FL.faults(FL.named(ls), "short")
    assert any("price" in g and "second 5" in g for g in got), got


def test_a_pure_wish_may_say_none_for_its_price_and_a_long_film_needs_no_price():
    assert FL.faults(FL.named(_short_with_proof_price("none: a pure wish")), "short") == []
    ls = _short_with_proof_price(); ls[1].pop("price")
    assert any("price" in g for g in FL.faults(FL.named(ls), "short"))


# ------------------------------------------------------------------ 1c. a scene cut from a long film
def test_between_two_places_as_good_the_one_with_a_loss_in_its_first_five_seconds_is_taken():
    script, voice = scenecut_film()
    plain = SC_choose(script, voice)
    assert plain["i"] == 8
    script["lines"][11]["loss"] = {"what": "his tea", "size": 3, "way": "up"}
    got = SC_choose(script, voice)
    assert got["i"] == 10 and got["j"] == 15


def SC_choose(script, voice):
    from whatifs import scenecut as SC
    return SC.choose(script, voice)


# ------------------------------------------------------------------ 2. the title
def test_a_title_names_one_picturable_thing_and_what_it_does_or_demands():
    assert "one thing one can picture" in CK.TITLE_ASK and "what it does or demands" in CK.TITLE_ASK and "never only a mystery" in CK.TITLE_ASK
    assert CK.title_faults("What If Everyone Had to Copy You for One Day?") == []      # (28 Dec: a later rule keeps titles from sounding like a sermon)
    assert CK.title_faults("What If You Could Read Minds?") == []
    got = CK.title_faults("What If You Had a Strange Secret?")
    assert got and any("vague" in g and "concrete" in g for g in got), got
    assert CK.title_faults("What If You Had a Strange Kettle?") == []


@pytest.mark.parametrize("word", "something someone thing secret mystery strange weird truth power anything".split())
def test_a_title_whose_only_content_is_a_vague_word_is_refused(word):
    got = CK.title_faults(f"What If You Had A {word} {word}?")
    assert any("vague" in g for g in got), (word, got)


# ------------------------------------------------------------------ 3. tears on a phone
S = ROOT / "whatifs" / "stage"
PX_PER_M_WAIST_640 = 360 / 1.34


def js(body, **data):
    if not shutil.which("node"): pytest.skip("node is not installed")
    code = (f"const FC = await import({json.dumps((S / 'face.js').as_uri())});"
            f" const D = {json.dumps(data)}; const out = await (async () => {{ {body} }})(); console.log(JSON.stringify(out))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=120, cwd=str(S))
    assert r.returncode == 0, (r.stderr + r.stdout)[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_drop_is_seven_to_eleven_pixels_high_at_640_in_a_head_and_shoulders_picture():
    got = js(r"""
      const F = {ex: 0.0655, ey: 0.212, er: 1, eh: 1, pr: 1, my: 0};
      const rows = [];
      for (const base of ['cry', 'calm', 'happy', 'laugh', 'sad']) {
        const f = FC.cryWith(base, 1), d = FC.tearDrop(f, F, 1);
        rows.push({base, h: d.h, w: d.w, eye: d.eye, trackW: d.trackW, track: d.track, y1: d.y1, top: d.y0});
      }
      return rows;
    """)
    for r in got:
        assert 7 <= r["h"] * PX_PER_M_WAIST_640 <= 11, r
        assert 1.5 <= r["trackW"] * PX_PER_M_WAIST_640 <= 2.5, r
        assert r["w"] <= 0.35 * r["eye"] and r["h"] <= 0.35 * r["eye"], r
        assert r["y1"] > 0.09, r


def test_the_track_runs_from_the_lid_to_the_drop_and_there_is_none_before_the_first_drop():
    src = (S / "face.js").read_text(encoding="utf-8")
    assert "track" in src[src.index("drawFace"):]
    got = js(r"""
      const F = {ex: 0.0655, ey: 0.212, er: 1, eh: 1, pr: 1, my: 0};
      const at = u => { const d = FC.tearDrop(FC.cryWith('calm', u), F, 1); return {u: d.u, track: d.track, trackW: d.trackW, on: d.on}; };
      return {zero: at(0), small: at(0.1), mid: at(0.5), full: at(1)};
    """)
    assert got["zero"]["track"] == 0 and got["zero"]["on"] is False
    assert got["small"]["track"] > 0 and got["mid"]["track"] < got["full"]["track"]


def test_one_drop_per_eye_and_the_second_follows_four_tenths_of_a_second_later():
    got = js(r"""
      const F = {ex: 0.0655, ey: 0.212, er: 1, eh: 1, pr: 1, my: 0};
      const early = FC.cryWith('calm', 0.1);
      const mid = FC.cryWith('calm', 0.6);
      const L = s => FC.tearDrop(mid, F, s), E = s => FC.tearDrop(early, F, s);
      return {midL: L(1), midR: L(-1), earlyL: E(1), earlyR: E(-1), lagS: FC.tearDrop(mid, F, -1).lagS};
    """)
    assert got["lagS"] == pytest.approx(0.4)
    assert got["midL"]["on"] is True and got["midR"]["on"] is True
    assert got["midR"]["u"] < got["midL"]["u"] and got["midR"]["y0"] > got["midL"]["y0"]
    assert got["earlyR"]["on"] is False and got["earlyR"]["track"] == 0


def test_crying_and_laughing_keep_the_mouth_and_the_pupils_and_no_drop_crosses_the_mouth():
    got = js(r"""
      const F = {ex: 0.0655, ey: 0.212, er: 1, eh: 1, pr: 1, my: 0};
      const rows = [];
      for (const base of ['cry', 'laugh', 'happy', 'sad', 'calm']) {
        for (const u of [0.2, 0.6, 1]) {
          const f = FC.cryWith(base, u), b = FC.FACES[base] || {};
          rows.push({base, u, c: f.c, w: f.w, happyC: b.c, happyW: b.w,
                     left: FC.pupilShare(f, F, 1), right: FC.pupilShare(f, F, -1),
                     y1L: FC.tearDrop(f, F, 1).y1, y1R: FC.tearDrop(f, F, -1).y1});
        }
      }
      return rows;
    """)
    for r in got:
        assert r["left"] >= 0.8 and r["right"] >= 0.8, r
        assert r["y1L"] > 0.076 and r["y1R"] > 0.076, r
        if r["base"] in ("laugh", "happy"):
            assert r["c"] == r["happyC"] and r["w"] == r["happyW"], r
