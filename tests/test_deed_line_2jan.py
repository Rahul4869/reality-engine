"""Right at the first painting (2 Jan 2027): a page's first order ends with what must be seen in each field, by its place, as the second order already did; and a page that was painted again says why. Fake mode, no keys, no network."""
import json

import pytest

from whatifs import flowplan as FP, paintbuy as PB, storyshort as ST

THROW = "The tall woman in the blue coat hurls the short man in the red jacket over the rail with both arms. His feet leave the planks. Her face is fury, his is terror."


def _sheets(n=4, tall=False, first=THROW, pages=None):
    people = FP.people_of([{"name": "Mira", "called": "the tall woman in the blue coat", "look": "a woman of thirty", "clothes": "a blue coat, black trousers, brown boots"},
                           {"name": "Tom", "called": "the short man in the red jacket", "look": "a man of fifty", "clothes": "a red jacket, grey trousers, black shoes"}])
    scenes = [{"n": k, "place": "a wooden bridge at night", "view": "from the front", "first": first, "who": ["Mira", "Tom"]} for k in range(1, n + 1)]
    return FP.cast_sheets(people)[0], FP.scene_sheets(scenes, people, tall=tall, pages=pages)[0]


def _before(monkeypatch, sheet):
    """The order as it stood before: no last line, the place first and every outfit in every field (until 2 Jan 2027)."""
    rows, line, once = FP._rows, FP.deeds_line, FP._once
    monkeypatch.setattr(FP, "deeds_line", lambda *a: ""); monkeypatch.setattr(FP, "_once", lambda fields: (fields, "")); monkeypatch.setattr(FP, "_rows", lambda fields, spots, room, was=False, keep=2: rows(fields, spots, room, True))
    text = FP.order(sheet); monkeypatch.setattr(FP, "deeds_line", line); monkeypatch.setattr(FP, "_once", once); monkeypatch.setattr(FP, "_rows", rows); return text


def _line(text): return [x for x in text.split("\n") if x.startswith(FP.SHOWS)]


@pytest.mark.parametrize("tall", (False, True))
def test_the_first_order_ends_with_each_deed_by_its_place(tall):
    text = FP.order(_sheets(tall=tall)[1]); (line,) = _line(text); spots = FP.SPOTS["row" if tall else "grid"]
    assert text.endswith(line + "\n" + FP.NONE)
    at = [line.index(f"{s}: The tall woman in the blue coat hurls") for s in spots]; assert at == sorted(at)
    assert "His feet" not in line      # the first sentence of the deed alone
    said = line.split(f"{spots[0]}: ")[1].split(f"; {spots[1]}: ")[0]; assert len(said) <= FP.DEED_MOST and THROW.startswith(said) and THROW[len(said)] in " ."      # whole words


def test_the_page_of_the_people_has_no_such_line():
    assert not _line(FP.order(_sheets()[0]))


@pytest.mark.parametrize("n,tall,first,pages", ((4, False, THROW, None), (4, True, THROW, None), (9, False, THROW, [9]), (4, False, "The tall woman in the blue coat hurls the short man over the rail while the bridge breaks " * 30 + ".", None),
                                                (9, False, "The tall woman in the blue coat hurls the short man over the rail while the bridge breaks " * 30 + ".", [9])))
def test_a_page_painted_before_the_line_is_still_the_same_page(monkeypatch, n, tall, first, pages):
    """A film half painted at the Merge buys nothing again: the line stands outside the key, and so do the few words a full order's fields give it."""
    sheet = _sheets(n, tall, first, pages)[1]; text = FP.order(sheet); most = FP.ORDER_MOST * max(4, n) // 4
    was = _before(monkeypatch, sheet)
    assert PB.order_key(dict(sheet, text=text)) == PB.order_key({"text": was}) and text != was
    assert len(text) <= most and _line(text) and all(f"field {k} (" in text for k in range(1, n + 1))
    again = PB._again({"text": text}, "field 2 (top right) does not show its deed: nobody is thrown"); assert PB.order_key(dict(sheet, text=again)) == PB.order_key({"text": was})


LONG = "The tall woman in the blue coat hurls the short man over the rail while the bridge breaks " * 30 + "."


def test_a_later_job_that_reads_a_full_order_from_the_paper_buys_nothing_again(monkeypatch, tmp_path):
    """The key of a full order is made from the sheet itself, never from what a job remembers: a fresh process is handed the kept sheet as JSON and finds the page that was painted before the line existed."""
    import os, subprocess, sys
    sheet = _sheets(first=LONG)[1]; kept = json.loads(json.dumps(dict(sheet, text=FP.order(sheet))))
    was = _before(monkeypatch, sheet)
    key = PB.order_key({"text": was}); rows = lambda t: [x for x in t.split("\n") if x.startswith("field ")]; assert rows(was) != rows(kept["text"])      # its fields did give room
    (tmp_path / "s.json").write_text(json.dumps(kept), encoding="utf-8")
    code = "import json, sys; from whatifs import paintbuy as PB; print('KEY', PB.order_key(json.load(open(sys.argv[1], encoding='utf-8'))))"
    got = subprocess.run([sys.executable, "-c", code, str(tmp_path / "s.json")], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env={**os.environ, "WI_FAKE": "1"}, capture_output=True, text=True)
    assert f"KEY {key}" in got.stdout, got.stderr[-500:]
    from whatifs import skins as SK
    monkeypatch.setattr(SK, "_fetch", lambda name, dest: name == PB.kept_name("F78", sheet, key) and bool(open(dest, "wb").write(b"png")))      # the store holds the old page under its old name
    def never(*a, **k): raise AssertionError("a paid page was bought again")
    assert PB.buy_sheet("F78", kept, str(tmp_path), buy=never, pays=never)


def test_another_story_is_another_order():
    a, b = (PB.order_key(dict(s, text=FP.order(s))) for s in (_sheets(first=x)[1] for x in (LONG, "Rain. " + LONG))); assert a != b


def test_a_page_painted_again_says_why(monkeypatch, tmp_path):
    from whatifs import skins as SK, storypics as PICS, firsttry as FT
    monkeypatch.setattr(SK, "_fetch", lambda *a, **k: False); monkeypatch.setattr(SK, "_keep", lambda *a, **k: None)
    sheet = _sheets()[1]; fault = "field 2 (top right) does not show its deed: nobody is thrown, they only stand and shout. " + "x" * 200
    pic = dict(sheet, text=PB._again({"text": FP.order(sheet)}, fault), order_key="k1")
    PB.buy_sheet("F77", pic, str(tmp_path), buy=lambda *a, **k: None, force=True, skip_pays=True)
    rows = [json.loads(r["json"]) for r in ST.rows("sheetagain") if str(r.get("id")).startswith("F77|")]
    assert len(rows) == 1 and rows[0]["inr"] > 0 and rows[0]["why"] == fault[:160].strip()


# film one's real paper (2 Jan 2027), in letters only: (place, deed) of its 96 fields lay between these; of 96 fields 85 had lost the end of their deed at the painter's
REAL = [(372, 418), (290, 628), (455, 350), (372, 510), (210, 480), (430, 400)] * 6


def _real(per, worn=True):
    """Pages as film one's: long places, long deeds, and two people in changed clothes in every field."""
    say = lambda n, first: (first + " with both arms while the ice breaks under them and nobody on the bank dares to breathe" * 8)[:n - 6].rsplit(" ", 1)[0] + " ended"
    people = FP.people_of([{"name": w, "called": c, "look": "a grown-up of thirty with a round head, short brown hair and a small scar over the left brow", "clothes": "a long blue coat buttoned to the neck, a broad black belt, dark trousers, tall black boots"} for w, c in (("Mira", "the tall woman"), ("Tom", "the short man"), ("Bo", "the old man"))])
    coat = "a torn blue coat with one sleeve gone, a grey cloth knotted round the right arm, a white bandage over it, brown boots white with frost, a tan bag on a shoulder strap"
    scenes = [{"n": k + 1, "place": say(p, f"Bridge {k + 1} over the frozen river"), "view": "close, from the front, level with the rail", "first": say(d, f"The tall woman hurls the short man over rail {k + 1}"), "who": ["Mira", "Tom"], **({"worn": {"Mira": coat, "Tom": coat}} if worn else {})} for k, (p, d) in enumerate(REAL)]
    return FP.scene_sheets(scenes, people, pages=[per] * (len(REAL) // per))


@pytest.mark.parametrize("per", (4, 6, 9))
def test_every_field_of_a_real_paper_carries_its_whole_deed_and_begins_with_it(per):
    """RED before 2 Jan 2027: a field began with its place, the order was cut at its end, and the deed stood there."""
    for sheet in _real(per):
        text = FP.order(sheet); n = len(sheet["fields"]); assert len(text) <= FP.ORDER_MOST * max(4, n) // 4
        rows = [x for x in text.split("\n") if x.startswith("field ")]; assert len(rows) == n
        for f, row in zip(sheet["fields"], rows):
            place = f["text"].split(". Seen ")[0]
            assert f["deed"] in row and 0 < row.index(f["deed"]) < row.index(place[:60]), row[:300]


def test_an_outfit_that_changed_is_said_once_a_page_and_the_page_keeps_its_name(monkeypatch):
    for sheet in _real(6):
        text = FP.order(sheet); rows = [x for x in text.split("\n") if x.startswith("field ")]; (line,) = [x for x in text.split("\n") if x.startswith(FP.CHANGED)]
        assert all("Mira in the changed clothes." in x and "Tom in the changed clothes." in x and "now wears" not in x for x in rows) and line.count("now wears") == 2
        was = _before(monkeypatch, sheet); assert rows[0] not in was and PB.order_key(dict(sheet, text=text)) == PB.order_key({"text": was}) == PB.order_key(dict(sheet, text=was))      # a film half painted at the Merge buys nothing again
