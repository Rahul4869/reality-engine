"""K30 part L, the faces of a flowing film: one approved look for all kinds, lovers' words for LOVE alone, a feeling and a skin per person, our style picture first, and the paid look asks for the faces. See docs/CURRENT/SYSTEM.md."""
import copy, re
import pytest
from whatifs import flowplan as FP, loudcover as LC, paintbuy as PB, samplekinds as SK, tellkind as TK


@pytest.fixture(autouse=True)
def as_before(setting): setting("PAINT_MEND_PAGE", "FALSE")      # 1 Jan 2027: these tests pin the second painting of a whole page; the one mending page has its own (tests/test_paintpage_1jan.py)

APPROVED = ("perfectly round heads in warm skin tones without nose and ears", "solid black oval eyes with no white in them", "wide awake and full of character", "thick black brows that do the acting",
            "rich saturated colour", "one strong coloured rim light", "deep painted shadow", "a real painted place with depth")
LOVERS_WORDS = re.compile(r"\blids?\b|half-closed|\blash|full lips|stubble|dark lips", re.I)


@pytest.fixture
def painted(setting): [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "FIRST_GO_ON", "WORLDS_ON", "POWER_LAW_ON")]


def kinds(): return ["", *TK.blocks()]


def people(n=4):
    rows = (("Ann", "the woman in the red coat"), ("Bea", "the tall man in the blue coat"), ("Cal", "the old man in the green coat"), ("Dee", "the woman in the grey cape"))
    return FP.people_of([{"name": a, "called": b, "look": "about thirty, tall, warm brown skin, long black hair", "clothes": "a long closed felt coat, grey trousers, black boots"} for a, b in rows[:n]])


def scenes(n=4, who=("Ann", "Bea")):
    return [{"n": k, "place": "a windy hill at dusk, iron stairs near, farms far below", "view": "whole bodies, from the left side", "who": list(who), "first": "Ann leans back at the wheel, both arms drawn back, Bea hangs on the lever."} for k in range(1, n + 1)]


def sheets_of(kind, n=4):
    """(cast sheet, wide sheet, tall sheet) of a flowing film of this kind, as begin() and the Short make them."""
    P = people(n); made = FP.cast_sheets(P)[:1] + FP.scene_sheets(scenes(), P)[:1] + FP.scene_sheets(scenes(), P, "up_", True)[:1]
    FP.of_kind(made, {"tell_kind": kind}); return made


def orders_of(kind):
    cast, wide, tall = sheets_of(kind)
    return [FP.order(cast), FP.order(wide, [cast]), FP.order(tall, [cast])]


# ------------------------------------------------------------------ one look
@pytest.mark.parametrize("kind", kinds())
def test_every_kinds_order_holds_the_approved_words_and_no_lid_in_the_look(painted, kind):
    for text in orders_of(kind):
        low = text.casefold()
        love = "the two who love are grown-ups" in low      # 31 Dec 2026: on a love sheet the eye sentence is the grown-up one, as the thumbnail's (loudcover.OURS_LOVE): one order never asks for both
        assert not [w for w in APPROVED if w.casefold() not in low and not (love and w.casefold() in FP._EYES)], text[:700]
        assert "cream-white" not in low and ("heavy half-closed lids" in low) is love and "slim" not in low
    assert not hasattr(FP, "LOOK_GROWN")


# ------------------------------------------------------------------ the lovers' words are LOVE's alone
IDEA = {"situation": "a moment", "hero": "calm, holding on", "others": "a crowd in awe", "place": "a harbour", "word": "", "from_line": 0}


def film(kind): return {"title": "Title One", "lines": [{"say": "a b", "seen": "c"}], "paper": {"tell_kind": kind, "people": [{"name": "Ann", "looks": "a green coat"}]}}


def figure_order(kind):
    from whatifs import paintplan as PP
    sheet = {"id": "f", "kind": "figure", "of": "Ann", "look": "a coat", "layout": "row", "ground": "green", "text": "t", "beings": ["Ann"], "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)]}
    TK.on_sheets([sheet], {"tell_kind": kind}); return PP.order(sheet)


@pytest.mark.parametrize("kind", [k for k in kinds() if k != "LOVE"])
def test_no_lovers_word_reaches_another_kind(painted, kind):
    shot = {"secs": 5, "flow": {"goes": [{"at": 0, "does": "The tall woman runs."}], "who": people(2)}}
    for text in [*orders_of(kind), figure_order(kind), LC.order(IDEA, film(kind)), FP.words(shot, kind=kind), FP.words(shot, clip=8.0, secs=6.0, kind=kind)]:
        assert not LOVERS_WORDS.search(text), LOVERS_WORDS.search(text).group(0) + " | " + text[:900]
    cover = LC.order(IDEA, film(kind)); assert "solid black oval eyes with no white" in cover and "without nose and ears" in cover and len(cover) <= SK.text_most(LC.WIDE_KIND)


def test_love_alone_has_its_lovers_words(painted):
    cast, wide, tall = orders_of("LOVE")
    for text in (cast, wide, tall, figure_order("LOVE"), LC.order(IDEA, film("LOVE"))):
        assert all(w in text for w in ("full lips", "long lashes", "stubble")) and "half-closed" in text, text[:900]
    assert "simple black cartoon eyes under heavy half-closed lids" in LC.order(IDEA, film("LOVE"))


def test_the_shared_lines_say_no_eye_or_lid_of_a_lover():
    for text in (TK.PEOPLE, LC.OURS, TK.PLAIN_FAULT, TK.KIDS_FAULT, *TK.LINES.values()): assert not LOVERS_WORDS.search(text), text


# ------------------------------------------------------------------ a feeling and a skin of one's own
def flowed(tmp_path, monkeypatch, setting, looks=None, wants=None):
    """A whole flowing film's prepare() with a faked director, painter and eye: (script, bought)."""
    from whatifs import paintfilm as PF
    from tests.test_flowplan_30dec import answer, film as made
    def ask(role, prompt, step="", **k): return answer(prompt)
    p, script, v, wd, bought = made(tmp_path, monkeypatch, setting, ask, looks=looks)
    script["paper"] = {"people": [{"name": "Nora", "want": "to keep her mill"}, {"name": "Tim", "want": wants or "to touch the clouds"}]}
    script["lines"][5]["face"] = "angry"; script["lines"][5]["climax"] = True
    return PF.prepare(p, script, v, wd), bought


def test_every_cast_sheet_says_each_persons_own_feeling_and_skin(tmp_path, monkeypatch, setting):
    _got, bought = flowed(tmp_path, monkeypatch, setting)
    cast, rest = bought[0]["text"], [b["text"] for b in bought[1:]]
    nora, tim = (next(x for x in cast.splitlines() if x.startswith(f"{n}:")) for n in ("Nora", "Tim"))
    assert "hot anger" in nora and "to touch the clouds" in tim and "hot anger" not in tim, (nora, tim)
    assert "nobody looks bored or empty" in cast and "one skin tone per person, the same in every sheet" in cast
    assert "skin" in nora and "skin" in tim and rest and all(nora.split(" Wears ")[0] in t for t in rest if "\nNora:" in t), rest[0][:900]
    assert "skin tone" in FP.ORDER and len(cast) <= FP.ORDER_MOST


def test_a_named_skin_stays_and_a_person_without_a_line_or_a_want_still_feels():
    P = FP.felt(FP.people_of([{"name": "Ann", "called": "the woman", "look": "dark brown skin", "clothes": "a coat"}, {"name": "Bo", "called": "the man", "look": "old", "clothes": "a coat"}, {"name": "Rex", "called": "the shaggy dog", "look": "grey", "clothes": "a collar"}]), [], [], {})
    assert P[0]["look"] == "dark brown skin" and "skin" in P[1]["look"] and "skin" not in P[2]["look"] and len({x["feels"] for x in P}) == 3 and not any(w in x["feels"] for x in P for w in ("bored", "sleepy", "empty", "calm"))


# ------------------------------------------------------------------ how we draw goes first
ONLY_HOW = "The first attached picture shows only how we draw; nobody and nothing in it is in this film"


def bought_of(tmp_path, sheet, casts=()):
    got = []
    def buy(kind, text, ep, path, refs=()): got.append((kind, text, [str(r) for r in refs])); open(path, "wb").close()
    cast = [("", str(tmp_path / f"cast{k}.png")) for k in range(len(casts))]
    for _n, f in cast: open(f, "wb").close()
    PB.buy_sheet("FLOWREF", dict(sheet, text=FP.order(sheet, casts), refs=cast), str(tmp_path / "w"), buy=buy, pays=lambda need: True, force=True)
    return got[0]


def test_flow_jpg_is_the_first_reference_of_every_flowing_sheet(tmp_path, painted):
    two = FP.cast_sheets(people(4)) * 2
    for sheet, casts in ((sheets_of("WISH")[0], []), (sheets_of("")[1], two), (sheets_of("LOVE")[2], two[:1])):
        kind, text, refs = bought_of(tmp_path, sheet, casts)
        assert refs and refs[0].endswith("flow.jpg") and len(refs) == 1 + len(casts) <= SK.KINDS[kind]["max_refs"] and ONLY_HOW in text and len(text) <= min(FP.ORDER_MOST, SK.text_most(kind)), (refs, text[:300])
        assert "The first attached picture shows people" not in text and ("The second attached picture shows people" in text) is bool(casts)
    again = PB.second_order(dict(sheet, text=FP.order(sheet, two[:1]), refs=[("", "x.png")]))
    assert ONLY_HOW in again["text"] and "shows people of this film" not in again["text"]
    got = []; PB.buy_sheet("FLOWREF", again, str(tmp_path / "w"), buy=lambda k, t, e, path, refs=(): got.append(list(refs)) or open(path, "wb").close(), pays=lambda need: True, force=True)
    assert [r.rsplit("/", 1)[-1] for r in got[0]] == ["flow.jpg"]


def test_without_the_style_picture_no_order_speaks_of_one(painted, setting):
    setting("PAINT_STYLE_PICTURE_ON", "FALSE"); cast, wide, _tall = sheets_of("WISH")
    assert PB.style_picture(cast) is None and ONLY_HOW not in FP.order(cast) and "The first attached picture shows people" in FP.order(wide, [cast])


def test_a_whole_flowing_film_sends_flow_jpg_with_every_sheet(tmp_path, monkeypatch, setting):
    got, bought = flowed(tmp_path, monkeypatch, setting)
    assert len(bought) > 1 and all(b["refs"][0] == "flow.jpg" and ONLY_HOW in b["text"] for b in bought) and all(len(b["refs"]) == 2 for b in bought[1:])


def test_the_thumbnail_of_a_flowing_film_gets_flow_jpg_first(tmp_path, painted, monkeypatch):
    from whatifs import comicfilm as CF, sellers as SL
    flowing = dict(film("WISH"), painted={"flow": {"people": [], "scenes": []}})
    text = LC.order(IDEA, flowing); assert text.startswith(ONLY_HOW) and "The second attached picture shows how OUR CARTOON PEOPLE are drawn" in text and "from the second attached film picture" in text and len(text) <= SK.text_most(LC.WIDE_KIND)
    assert ONLY_HOW not in LC.order(IDEA, film("WISH"))
    got = []; monkeypatch.setattr(SL, "buy", lambda kind, words, ep, path, refs=(), **k: got.append([str(r) for r in refs]) or open(path, "wb").close()); monkeypatch.setattr(SL, "pic_later_active", lambda *a: False)
    monkeypatch.setattr(PB, "fine", lambda p, slot, part, words, path, refs=(), cover=False: got.append([str(r) for r in refs]) and None); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_sent", lambda *a: None); monkeypatch.setattr(LC, "_kept", lambda *a: {})
    LC._buy_one({"id": "x"}, flowing, str(tmp_path), "own.jpg", 1, IDEA, "loudcover1", "c.png")
    assert len(got) == 2 and all([r.rsplit("/", 1)[-1] for r in refs] == ["flow.jpg", "own.jpg"] for refs in got), got


# ------------------------------------------------------------------ the paid look asks for the faces
def looks_no(cast_answers):
    """An eye that finds a nose on the people's sheet for the first `cast_answers` looks at it."""
    seen = []
    def looks(prompt):
        seen.append(prompt); wrong = len(seen) <= cast_answers
        return {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4, "drawn": [not wrong, True, True, True]}
    return looks, seen


@pytest.mark.parametrize("noses", [1, 2])
def test_a_nose_on_the_peoples_sheet_is_a_note_and_buys_no_second_painting(tmp_path, monkeypatch, setting, noses, capsys):      # K83 (1 Jan 2027, his item 1931: no petty second tries)
    looks, seen = looks_no(noses); _got, bought = flowed(tmp_path, monkeypatch, setting, looks=looks)
    names = [b["file"] for b in bought]
    assert 'Also answer "drawn"' in seen[0] and "without a nose" in seen[0] and "solid black" in seen[0] and "awake" in seen[0]
    assert names[0] == "paint_flowfilm_flow_cast_1.png" and len(names) == len(set(names)) > 2, names      # every sheet once
    assert "painted sheet flow_cast_1: " + PB.FACE_FAULT in capsys.readouterr().out and not any("In the last painting" in b["text"] for b in bought)


def test_a_scene_sheet_is_not_painted_again_for_it_and_lovers_keep_their_lids(tmp_path, monkeypatch, painted):
    monkeypatch.setattr(PB, "_images", lambda f: []); asked = []; said = {"ok": True, "fault": "", "faces": [], "wrong": [False] * 4, "drawn": [False] * 4}
    monkeypatch.setattr(PB, "_ask", lambda look, system, prompt, images, ep: asked.append(prompt) or said)
    pics = [str(tmp_path / f"{k}.png") for k in range(4)]
    for kind in ("WISH", "LOVE"):
        cast, wide, _tall = sheets_of(kind); said["child"] = [False] * 4
        assert PB._check_moment(pics, wide, None, "x")[0] is True and PB._check_moment(pics, cast, None, "x")[0] is True      # K83: a note on the people's sheet too
        said["ok"] = False; assert PB._check_moment(pics, cast, None, "x")[0] is False; said["ok"] = True      # a real fault still sends it back
    assert "lids" not in asked[0] and "lids" in asked[3]      # three looks a kind
    plain = {"id": "m", "kind": "place", "moment": True, "beings": ["Ann"], "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)]}
    assert PB._check_moment(pics, plain, None, "x")[0] is True and '"drawn"' not in asked[-1]


# ------------------------------------------------------------------ part M: painted sheets
def door_buy(monkeypatch, calls, down=()):
    """A painter behind the sellers' real door: it refuses what that door refuses; a kind in `down` is a seller that is down."""
    from PIL import Image
    from whatifs import sellers as SL
    monkeypatch.setattr(SK, "_key", lambda provider: "k")
    def buy(kind, text, ep, path, refs=()):
        calls.append({"kind": kind, "text": text, "refs": [str(r) for r in refs], "sizes": [Image.open(str(r)).size for r in refs]})
        why = SK._refused(kind, text, None, [SL._pair(str(r)) for r in refs], None)
        if why or kind in down: raise RuntimeError(f"{kind}: {why or 'the seller is down'} - nothing billed")
        with open(path, "wb") as f: f.write(b"painting %d" % len(calls))
    return buy


def place():
    return {"id": "pl_01", "kind": "place", "layout": "grid", "ground": "none", "text": "A HARBOUR\nfield 1 (top left): a quay", "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)]}


def bought(tmp_path, monkeypatch, sheet, down=(), paper=None, folder="m", fid="MFILM"):
    calls = []
    got = PB.buy_sheet(fid, sheet, str(tmp_path / folder), buy=door_buy(monkeypatch, calls, down), pays=lambda need: True, paper=paper)
    return got, calls


def test_the_finer_painter_gets_a_picture_with_every_sheet(tmp_path, monkeypatch, painted, setting):
    setting("PAINT_SHEET_KIND", "pic_gpt_wide"); setting("PAINT_STYLE_PICTURE_ON", "FALSE"); cast, wide, tall = sheets_of("WISH")
    for k, sheet in enumerate((dict(cast, text=FP.order(cast)), dict(wide, text=FP.order(wide)), dict(tall, text=FP.order(tall)), place())):
        got, calls = bought(tmp_path, monkeypatch, sheet, folder=f"m{k}", fid=f"MPIC{k}")
        assert got and [c["kind"] for c in calls] == ["pic_gpt_wide"] and calls[0]["refs"], (sheet["id"], [(c["kind"], c["refs"]) for c in calls])


def test_words_too_long_are_cut_and_not_answered_by_another_painter(tmp_path, monkeypatch, painted):
    wide = sheets_of("WISH")[1]; text = FP.order(wide).replace("THE PEOPLE,", "THE PEOPLE " + "very " * 2000 + ",")
    got, calls = bought(tmp_path, monkeypatch, dict(wide, text=text), fid="MLONG")
    assert got and [c["kind"] for c in calls] == ["pic_google_wide2k"] and len(calls[0]["text"]) <= SK.text_most("pic_google_wide2k") and "field 4 (" in calls[0]["text"] and calls[0]["text"].endswith(FP.NONE)


@pytest.mark.parametrize("first,other", [("pic_google_wide2k", "pic_gpt_wide"), ("pic_gpt_wide", "pic_google_wide2k")])
def test_a_seller_that_is_down_gives_way_to_the_other_painter_at_2k_and_the_paper_says_so(tmp_path, monkeypatch, painted, setting, first, other):
    from whatifs import comicfilm as CF
    setting("PAINT_SHEET_KIND", first); monkeypatch.setattr(CF, "_keep", lambda p: None); paper = {"id": "MDOWN", "title": "t"}
    got, calls = bought(tmp_path, monkeypatch, place(), down=(first,), paper=paper, fid=f"MDOWN{first}")
    assert got and [c["kind"] for c in calls] == [first, other] and paper["painted_by"] == {"pl_01": other}
    got, calls = bought(tmp_path, monkeypatch, place(), down=(first, other), paper=paper, folder="n", fid=f"MBOTH{first}")
    assert got is None and [c["kind"] for c in calls] == [first, other]


def test_a_fault_of_ours_that_no_order_can_mend_holds_the_film_with_one_card(tmp_path, monkeypatch, painted, setting):
    from whatifs import comicfilm as CF
    setting("PAINT_SHEET_KIND", "pic_gpt_wide"); monkeypatch.setattr(PB, "STYLE_DIR", str(tmp_path / "nothing")); cards = []
    monkeypatch.setattr(CF, "_away", lambda p, kind, line, now=None, at_once=False: cards.append((kind, at_once)))
    calls = []
    with pytest.raises(CF.Waits):
        PB.buy_sheet("MHELD", place(), str(tmp_path / "m"), buy=door_buy(monkeypatch, calls), pays=lambda need: True, paper={"id": "MHELD", "title": "t"})
    assert not calls and cards == [("painter_fault", True)], (calls, cards)


def test_pictures_for_the_finer_painter_are_at_most_1280_long(tmp_path, monkeypatch, painted, setting):
    from PIL import Image
    setting("PAINT_SHEET_KIND", "pic_gpt_wide"); wide = sheets_of("WISH")[1]; people = str(tmp_path / "people.png"); Image.new("RGB", (2720, 1536), (90, 60, 40)).save(people)
    got, calls = bought(tmp_path, monkeypatch, dict(wide, text=FP.order(wide), refs=[("", people)]), fid="MSMALL")
    assert got and len(calls[0]["sizes"]) == 2 and max(calls[0]["sizes"][1]) == 1280 and max(calls[0]["sizes"][0]) <= 1280, calls[0]["sizes"]


def test_a_sheet_is_found_again_only_when_it_is_the_same_order(tmp_path, monkeypatch, painted):
    from PIL import Image
    one, two = str(tmp_path / "people.png"), str(tmp_path / "other.png"); Image.new("RGB", (32, 18), (9, 9, 9)).save(one); Image.new("RGB", (32, 18), (200, 9, 9)).save(two)
    wide = dict(sheets_of("WISH")[1], text="THE FIRST ORDER", refs=[("", one)])
    def buys(sheet, folder): return len(bought(tmp_path, monkeypatch, sheet, folder=folder, fid="MSAME")[1])
    assert buys(wide, "a") == 1 and buys(wide, "a") == 0 and buys(wide, "b") == 0      # paid once, found again here and on a fresh machine
    assert buys(dict(wide, text="ANOTHER ORDER"), "a") == 1, "the old page lay on this machine"
    assert buys(dict(wide, text="A THIRD ORDER"), "c") == 1, "the old page came from the store"
    assert buys(dict(wide, refs=[("", two)]), "d") == 1, "other people"
    assert buys(wide, "e") == 0, "what was paid for stays paid for"
    assert buys(dict(wide, text=PB._again(wide, "a nose")), "f") == 0      # the second painting of an order is that order's


def test_a_ready_cast_sheet_is_not_judged_or_painted_again_for_an_old_script(tmp_path, monkeypatch, setting):
    from whatifs import paintfilm as PF
    first, calls = flowed(tmp_path, monkeypatch, setting); painted = first["painted"]; had = len(calls)
    old = copy.deepcopy(first); cast = next(s for s in old["painted"]["sheets"] if s.get("flow") == "cast"); cast.pop("ready")
    for f in cast["fields"]: old["painted"]["fields"].pop(f["name"], None)
    from whatifs import comicfilm as CF, models as M
    looked = []; monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: looked.append(prompt) or {"ok": False, "fault": "x", "faces": [], "wrong": [True] * 4})
    from whatifs import setfilm as SF
    p = next(d for _r, d in CF.papers() if d.get("id") == "FLOWFILM"); wd = str(tmp_path / "fresh"); __import__("os").makedirs(wd); SF._back(p, wd)      # a fresh machine gets what earlier jobs stored
    v = __import__("json").load(open(tmp_path / "film" / "voice.json"))
    got = PF.prepare(p, old, v, wd)
    again = next(s for s in got["painted"]["sheets"] if s.get("flow") == "cast")
    assert not looked and len(calls) == had and again["ready"] and all(f["name"] in got["painted"]["fields"] for f in again["fields"]), (len(looked), len(calls) - had)


@pytest.mark.parametrize("where", ["look", "painter"])
def test_a_job_stopped_over_a_look_does_not_call_the_sheet_lost(tmp_path, monkeypatch, setting, where):
    from whatifs import comicfilm as CF, paintfilm as PF, sellers as SL
    from tests.test_flowplan_30dec import answer, film as made
    class Stopped(BaseException): pass
    def stop(*a, **k): raise Stopped()
    p, script, v, wd, calls = made(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt), looks=stop)
    if where == "painter": monkeypatch.setattr(SL, "buy", stop)
    with pytest.raises(Stopped): PF.prepare(p, script, v, wd)
    out = next(d for _r, d in CF.papers() if d.get("id") == "FLOWFILM").get("out")
    assert (out == "paint-flow_cast_1") is (where == "painter"), out


def test_the_cast_sheets_with_the_most_of_its_people_go_and_never_more_than_two(tmp_path):
    wd = tmp_path; casts = []
    for k, beings in enumerate((["Ann"], ["Bea", "Cal"], ["Dee", "Eve", "Fay"]), 1):
        casts.append({"id": f"flow_cast_{k}", "flow": "cast", "ready": True, "beings": beings}); (wd / PB.sheet_name("MREF", f"flow_cast_{k}")).write_bytes(b"x")
    got = FP.refs("MREF", str(wd), {"beings": ["Ann", "Bea", "Cal", "Dee", "Eve", "Fay"]}, casts)
    assert [c["id"] for c, _f in got] == ["flow_cast_2", "flow_cast_3"], [c["id"] for c, _f in got]


# ------------------------------------------------------------------ part N: the finer painter thinks, the deed comes first, the look answers for it
def test_the_finer_painter_thinks_hard_is_counted_at_ten_cents_and_may_be_slow(monkeypatch):
    sent = []; clock = [0.0]
    class R:
        def __init__(self, code, j): self.status_code, self.j = code, j
        def json(self): return self.j
    class Refuses:
        def post(self, url, **k): sent.append(k["json"]); return R(400, {})
    class Slow:
        def post(self, url, **k): return R(200, {"status_url": SK.FAL + "s", "response_url": SK.FAL + "r"})
        def get(self, url, **k): return R(200, {"status": "COMPLETED" if clock[0] >= 600 else "IN_PROGRESS"} if url.endswith("s") else {"images": []})
    monkeypatch.setattr(SK, "_key", lambda provider: "k"); monkeypatch.setattr(SK, "_clock", lambda: clock[0]); monkeypatch.setattr(SK, "_sleep", lambda s: clock.__setitem__(0, clock[0] + s))
    SK.call("pic_gpt_wide", "a hook", refs=[(b"x", "image/png")], http=Refuses())
    assert sent[0]["reasoning_effort"] == "high" and SK.KINDS["pic_gpt_wide"]["bound"] == 0.11      # K38: quality high, USD 0.03945 a picture
    assert SK._fal("m", {}, Slow())[0] == "paid" and clock[0] >= 600


DEED = ("THE DEED COMES FIRST: what the field says somebody does, hangs from, falls to, throws or holds is seen at one look, whole and unmistakable, even without a word; if somebody hangs, his feet are over "
        "nothing and what carries him is seen holding him. Then the danger: how high, how deep, how close it is.")


@pytest.mark.parametrize("kind", ["", "DANGER", "LOVE"])
def test_every_scene_sheets_order_says_the_deed_comes_first(painted, kind):
    cast, wide, tall = orders_of(kind)
    for text in (wide, tall):
        assert f"made to be animated. {DEED} " in text and len(text) <= FP.ORDER_MOST, text[:900]
    assert DEED not in cast


def deed_run(tmp_path, monkeypatch, painted_fine, answers, fail_second=False, name="DEEDFILM"):
    """sheet_ready over one scene sheet with a painter and a look made by hand: (record, orders, look prompts, the paintings)."""
    import numpy as np
    from PIL import Image
    monkeypatch.setattr(PB, "_images", lambda f: []); orders, asked, pictures = [], [], []
    def buy(kind, text, ep, path, refs=()):
        orders.append(text)
        if fail_second and len(orders) > 1: raise RuntimeError("the seller is down - nothing billed")
        a = np.random.default_rng(len(orders)).integers(40, 215, (27, 48, 3), np.uint8); Image.fromarray(a).resize((1376, 768), Image.BICUBIC).save(path); pictures.append(open(path, "rb").read())
    def look(system, prompt, images, **k):
        asked.append(prompt); a = answers[min(len(asked), len(answers)) - 1]
        return dict({"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4, "missing": ["" if x else "his feet stand on the deck" for x in a.get("deed", [True] * 4)]}, **a)
    wide = sheets_of("")[1]; sheet = dict(wide, text=FP.order(wide))
    rec = PB.sheet_ready(name, sheet, str(tmp_path / name), buy=buy, pays=lambda need: True, look=look)
    return rec, orders, asked, pictures


def test_a_missing_deed_is_named_in_the_second_order(tmp_path, monkeypatch, painted):
    rec, orders, asked, pictures = deed_run(tmp_path, monkeypatch, painted, [{"deed": [True, False, True, True]}, {"deed": [True] * 4}])
    assert 'Also answer "deed"' in asked[0] and "leans back at the wheel" in asked[0] and '"missing"' in asked[0]
    assert rec["ready"] and len(orders) == 2 and "field 2 (top right)" in orders[1].split("must not happen again:")[1] and "his feet stand on the deck" in orders[1]
    assert open(rec["sheet_file"], "rb").read() == pictures[1] and len(rec["fields"]) == 4


@pytest.mark.parametrize("second,stays", [({"deed": [False, False, True, True]}, 0), ({"deed": [False, True, True, True]}, 1), ({"deed": [True] * 4, "ok": False, "fault": "a hand is broken"}, 0)])
def test_the_better_of_two_paintings_stays_and_the_film_goes_on(tmp_path, monkeypatch, painted, second, stays):
    rec, orders, _asked, pictures = deed_run(tmp_path, monkeypatch, painted, [{"deed": [True, False, True, True]}, second], name=f"DEED{stays}{len(second)}{sum(second['deed'])}")
    assert rec["ready"] and len(orders) == 2 and open(rec["sheet_file"], "rb").read() == pictures[stays] and len(rec["fields"]) == 4, rec["fault"]


def test_a_second_painting_that_cannot_be_bought_leaves_the_first(tmp_path, monkeypatch, painted):
    rec, orders, _asked, pictures = deed_run(tmp_path, monkeypatch, painted, [{"deed": [True, False, True, True]}], fail_second=True, name="DEEDNONE")
    assert rec["ready"] and len(orders) >= 2 and open(rec["sheet_file"], "rb").read() == pictures[0], rec["fault"]


# ------------------------------------------------------------------ 4g and two review findings
def test_each_person_keeps_his_own_side_of_the_picture_in_no_more_words():
    said = next(l for l in FP.ORDER.splitlines() if "Scenes join" in l)
    assert "on the same side" not in FP.ORDER and "each on his own side" in said
    assert len(said[said.index("Scenes join"):said.index(" No lettering")]) <= 141, said


@pytest.mark.parametrize("again", [False, True])
def test_what_a_man_carries_never_draws_him_female(again):
    look = "about forty, broad, a short grey beard, carries a photo of the girl he lost"
    q = {"name": "Ben", "called": "the round-headed sailor in the grey coat", "look": look, "clothes": "a coat"}
    wrong, mended = FP.as_told([q], [{"name": "Ben", "sex": "he", "child": False, "i": False}], again)
    assert not wrong and not mended and q["look"].endswith("carries a photo of the girl he lost"), (wrong, q["look"])
    q = dict(q, look="a tall woman, holding the boy she raised"); wrong, mended = FP.as_told([q], [{"name": "Ben", "sex": "he", "child": False, "i": False}], True)
    assert q["look"] == "a tall man, holding the boy she raised", q["look"]


def test_a_box_on_the_cheek_of_a_close_up_face_is_left(tmp_path):
    import cv2, numpy as np
    from whatifs import paintletters as LT
    f = str(tmp_path / "face.png"); cv2.imwrite(f, np.full((768, 1376, 3), 90, np.uint8))
    assert LT.fill(f, [(.60, .36, .66, .42)], [(.5, .455)]) == ([], 1)
    assert LT.fill(f, [(.80, .36, .86, .42)], [(.5, .455)])[1] == 0
