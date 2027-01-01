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
    monkeypatch.setattr(FP, "deeds_line", lambda *a: ""); was = FP.order(sheet)
    assert PB.order_key(dict(sheet, text=text)) == PB.order_key({"text": was}) and text != was
    assert len(text) <= most and _line(text) and all(f"field {k} (" in text for k in range(1, n + 1))
    again = PB._again({"text": text}, "field 2 (top right) does not show its deed: nobody is thrown"); assert PB.order_key(dict(sheet, text=again)) == PB.order_key({"text": was})


LONG = "The tall woman in the blue coat hurls the short man over the rail while the bridge breaks " * 30 + "."


def test_a_later_job_that_reads_a_full_order_from_the_paper_buys_nothing_again(monkeypatch, tmp_path):
    """The key of a full order is made from the sheet itself, never from what a job remembers: a fresh process is handed the kept sheet as JSON and finds the page that was painted before the line existed."""
    import os, subprocess, sys
    sheet = _sheets(first=LONG)[1]; kept = json.loads(json.dumps(dict(sheet, text=FP.order(sheet))))
    with monkeypatch.context() as m: m.setattr(FP, "deeds_line", lambda *a: ""); was = FP.order(sheet)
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
