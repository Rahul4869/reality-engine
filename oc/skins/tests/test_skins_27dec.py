"""Painted skins for our stage places (27 Dec): bought once, kept for ever in Drive, copied into each film."""
import json, os, re
import pytest
from whatifs import core, skins as _SK

REAL_PURSE = _SK._default_pays


@pytest.fixture(autouse=True)
def clean_skins(monkeypatch):
    monkeypatch.setattr(_SK, "_default_pays", lambda p, need_inr: True)      # these tests are about the skins; the purse has its own below
    from whatifs import publish as PUB
    d = PUB._fake_drive()
    for n in os.listdir(d):
        if n.startswith("painted_"):
            os.remove(os.path.join(d, n))
    yield
    for n in os.listdir(d):
        if n.startswith("painted_"):
            os.remove(os.path.join(d, n))


def _rows(*specs):
    out = []
    for place, light, n in specs:
        out += [{"place": place, "light": light} for _ in range(n)]
    return out


def _script(*specs):
    return {"drawer": "stage", "rows": _rows(*specs)}


def _fake_buy(calls):
    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append({"kind": kind, "text": text, "ep": ep, "path": path, "refs": list(refs or ())})
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\nskin")
        return path
    return buy


def _ok_look(path, kind=None, place=None, light=None, fault=""):
    return ""


def _archive_names():
    from whatifs import publish as PUB
    return sorted(n for n in os.listdir(PUB._fake_drive()) if n.startswith("painted_"))


def test_cells_ship_on_and_the_film_cap_is_fourteen():
    assert core.DEFAULTS["PLACE_SKINS_ON"][0] == "TRUE"
    assert core.DEFAULTS["SKINS_FILM_MAX"][0] == "14"


def test_skin_words_cover_style_kinds_lights_and_every_place_without_touchable_things():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    words = json.load(open(os.path.join(root, "whatifs", "data", "story", "SKIN_WORDS.json"), encoding="utf-8"))
    places = json.load(open(os.path.join(root, "whatifs", "stage", "places.json"), encoding="utf-8"))
    style = " ".join(words["style"]) if isinstance(words["style"], list) else words["style"]
    for need in ("premium animated cartoon background", "bold ink outlines", "rich painted shading",
                 "calmer in contrast than the characters in front", "no people", "no animals", "no writing", "no frame"):
        assert need in style.lower(), need
    kinds = words["kinds"]
    assert "no perspective" in kinds["front"].lower() and "bottom edge" in kinds["front"].lower()
    assert "foot of the wall" in kinds["front"].lower() and "panorama" in kinds["far"].lower()
    assert "straight above" in kinds["floor"].lower()
    lights = words["lights"]
    assert "blazing sun" in lights["day"].lower() and "violet-blue shadows" in lights["day"].lower()
    assert "golden evening" in lights["evening"].lower()
    for need in ("blazing night", "electric blue sky", "golden windows", "neon shapes"):
        assert need in lights["night"].lower(), need
    assert set(words["places"]) == set(places), set(places) ^ set(words["places"])
    for place, spec in places.items():
        entry = words["places"][place]
        assert set(entry) == {"front", "far", "floor"} and len(entry["front"]) > 60 and all(len(x) > 15 for x in entry.values()), place
        text = " ".join(entry.values()).lower()
        banned = set()
        for tok in (spec.get("things") or []) + (spec.get("put") or []):
            banned.update(t for t in re.split(r"[^a-z0-9]+", str(tok).lower()) if t)
        hit = [b for b in banned if re.search(rf"\b{re.escape(b)}\b", text)]
        assert not hit, (place, hit, text)


def test_ensure_buys_missing_every_front_first_then_far_then_floor_up_to_cap(tmp_path, setting):
    from whatifs import comicfilm as CF, skins as SK
    setting("SKINS_FILM_MAX", "4")
    calls = []
    wd = str(tmp_path / "film"); os.makedirs(wd)
    script = _script(("kitchen", "day", 3), ("street", "day", 2), ("airport", "night", 1))
    got = SK.ensure({"id": "SC1"}, script, wd, buy=_fake_buy(calls), look=_ok_look)
    want = ["painted_kitchen_day_front.png", "painted_street_day_front.png",
            "painted_airport_night_front.png", "painted_kitchen_day_far.png"]
    assert [os.path.basename(c["path"]) for c in calls] == want
    assert all(c["kind"] == CF.SELLER for c in calls)
    assert all("premium animated cartoon background" in c["text"] for c in calls)
    assert "blazing sun" in calls[0]["text"] and "violet-blue shadows" in calls[0]["text"]
    assert got["bought"] == want and got["used"] == want
    assert got["inr"] == pytest.approx(4 * CF.picture_inr())
    assert all(os.path.exists(os.path.join(wd, n)) for n in want)
    assert _archive_names() == sorted(want)


def test_owned_skin_is_copied_never_bought_again_and_is_the_reference_for_another_light(tmp_path):
    from whatifs import publish as PUB, skins as SK
    with open(os.path.join(PUB._fake_drive(), "painted_kitchen_day_front.png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\nold")
    wd = str(tmp_path / "film2"); os.makedirs(wd)
    calls = []
    got = SK.ensure({"id": "SC2"}, _script(("kitchen", "night", 1), ("kitchen", "day", 1)), wd,
                    buy=_fake_buy(calls), look=_ok_look)
    bought = [os.path.basename(c["path"]) for c in calls]
    assert "painted_kitchen_day_front.png" not in bought
    assert os.path.exists(os.path.join(wd, "painted_kitchen_day_front.png"))
    assert "painted_kitchen_day_front.png" in got["used"]
    front = next(c for c in calls if c["path"].endswith("painted_kitchen_night_front.png"))
    assert front["refs"] and os.path.basename(front["refs"][0]) == "painted_kitchen_day_front.png"
    assert "the very same place, now at night" in front["text"].lower()
    assert "blazing night" in front["text"].lower()


def test_a_second_film_takes_the_kept_skin_from_the_archive(tmp_path):
    from whatifs import skins as SK
    wd1 = str(tmp_path / "a"); os.makedirs(wd1)
    SK.ensure({"id": "SC3"}, _script(("park", "day", 1)), wd1, buy=_fake_buy([]), look=_ok_look)
    wd2 = str(tmp_path / "b"); os.makedirs(wd2)
    calls = []
    got = SK.ensure({"id": "SC4"}, _script(("park", "day", 1)), wd2, buy=_fake_buy(calls), look=_ok_look)
    assert calls == [] and got["bought"] == [] and got["inr"] == 0.0
    assert got["used"] == ["painted_park_day_front.png", "painted_park_day_far.png", "painted_park_day_floor.png"]
    assert all(os.path.exists(os.path.join(wd2, n)) for n in got["used"])


def test_vision_no_gets_one_more_try_with_the_fault_first(tmp_path, setting):
    from whatifs import comicfilm as CF, skins as SK
    setting("SKINS_FILM_MAX", "9")
    calls, seen = [], []
    def look(path, kind=None, place=None, light=None, fault=""):
        seen.append((os.path.basename(path), fault))
        return "a person stands in it" if kind == "front" and not fault else ""
    wd = str(tmp_path / "film"); os.makedirs(wd)
    got = SK.ensure({"id": "SC5"}, _script(("park", "day", 1)), wd, buy=_fake_buy(calls), look=look)
    fronts = [c for c in calls if c["path"].endswith("_front.png")]
    assert len(fronts) == 2 and fronts[1]["text"].lower().index("a person stands in it") < fronts[1]["text"].lower().index("premium animated")
    assert seen[0][1] == "" and any("a person stands in it" in f for _n, f in seen)
    assert "painted_park_day_front.png" in got["bought"]
    assert got["inr"] == pytest.approx(4 * CF.picture_inr())


def test_a_second_no_leaves_the_place_plain_and_the_film_goes_on(tmp_path, setting):
    from whatifs import skins as SK
    setting("SKINS_FILM_MAX", "1")
    calls = []
    wd = str(tmp_path / "film"); os.makedirs(wd)
    got = SK.ensure({"id": "SC6"}, _script(("park", "day", 1)), wd, buy=_fake_buy(calls),
                    look=lambda path, kind=None, place=None, light=None, fault="": "letters on the wall")
    assert len(calls) == 2
    assert got["bought"] == [] and got["used"] == []
    assert not os.path.exists(os.path.join(wd, "painted_park_day_front.png"))
    assert _archive_names() == []


def test_the_film_purse_is_asked_before_each_buy_and_stops_the_rest(tmp_path, setting):
    from whatifs import skins as SK
    setting("SKINS_FILM_MAX", "9")
    calls, purse = [], iter([True, False])
    wd = str(tmp_path / "film"); os.makedirs(wd)
    got = SK.ensure({"id": "SC7"}, _script(("park", "day", 1)), wd, buy=_fake_buy(calls), look=_ok_look,
                    pays=lambda need_inr: next(purse))
    assert len(calls) == 1 and got["bought"] == ["painted_park_day_front.png"]


def test_no_room_in_the_purse_buys_nothing_and_never_raises(tmp_path):
    from whatifs import skins as SK
    calls = []
    wd = str(tmp_path / "film"); os.makedirs(wd)
    got = SK.ensure({"id": "SC7b"}, _script(("park", "day", 1)), wd, buy=_fake_buy(calls), look=_ok_look,
                    pays=lambda need_inr: False)
    assert calls == [] and got == {"used": [], "bought": [], "inr": 0.0}


def test_a_place_not_in_the_file_gets_its_words_from_the_writer_once(tmp_path):
    from whatifs import skins as SK
    asked, calls = [], []
    def ask(place, light, kind):
        asked.append((place, light, kind))
        return "Pale moon panels stud the curved back wall under a round porthole.\nDust-grey crater rock rims the base."
    wd = str(tmp_path / "film"); os.makedirs(wd)
    SK.ensure({"id": "SC8"}, _script(("moonbase", "day", 2)), wd, buy=_fake_buy(calls), look=_ok_look, ask=ask)
    assert len(asked) == 1
    assert "Pale moon panels stud the curved back wall" in calls[0]["text"]


def test_the_switch_off_buys_and_copies_nothing(tmp_path, setting):
    from whatifs import skins as SK
    setting("PLACE_SKINS_ON", "FALSE")
    calls = []
    wd = str(tmp_path / "film"); os.makedirs(wd)
    got = SK.ensure({"id": "SC9"}, _script(("park", "day", 1)), wd, buy=_fake_buy(calls), look=_ok_look)
    assert calls == [] and got == {"used": [], "bought": [], "inr": 0.0} and os.listdir(wd) == []


def test_the_default_seller_and_vision_looker_are_the_films_own(tmp_path, monkeypatch, setting):
    from whatifs import models as M, sellers as SL, skins as SK
    setting("SKINS_FILM_MAX", "1")
    calls, prompts = [], []
    real_buy = SL.buy
    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append((kind, text, path))
        return real_buy(kind, text, ep, path, refs=refs, **kw)
    def look(system, prompt, images, episode=None, **kw):
        prompts.append((system, prompt))
        return {"ok": True, "fault": ""}
    monkeypatch.setattr(SL, "buy", buy)
    monkeypatch.setattr(M, "ask_vision", look)
    wd = str(tmp_path / "film"); os.makedirs(wd)
    got = SK.ensure({"id": "SC10"}, _script(("park", "day", 1)), wd)
    assert calls and calls[0][0] == "pic_google_wide"
    assert prompts and "no people" in prompts[0][1].lower() and "no letters" in prompts[0][1].lower()
    assert "bottom edge" in prompts[0][1].lower() and "foot of the wall" in prompts[0][1].lower()
    assert got["bought"] == ["painted_park_day_front.png"]


def test_comicfilm_calls_skins_before_the_scenes_and_puts_them_on_the_record():
    import inspect
    from whatifs import comicfilm as CF
    src = inspect.getsource(CF.make)
    assert "skins.ensure" in src and src.index("skins.ensure") < src.index("scenes(p, script")
    assert "skins" in inspect.getsource(CF.record)


def test_each_kind_gets_its_own_words_and_a_wall_never_a_floor():
    from whatifs import skins as SK
    a, b, c = (SK.words("street", "night", k) for k in SK.KINDS)
    assert "balconies" in a and "balconies" not in b and "balconies" not in c and "cobbles" in c and "cobbles" not in a


def test_a_purse_that_cannot_be_read_or_no_film_buys_nothing(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, skins as SK
    calls = []
    def broken(*a, **k):
        raise KeyError("price")
    monkeypatch.setattr(CF, "_pays", broken); monkeypatch.setattr(SK, "_default_pays", REAL_PURSE)
    for n, p in enumerate(({"id": "SC11"}, {}, None)):
        wd = str(tmp_path / f"f{n}")
        assert SK.ensure(p, _script(("park", "day", 1)), wd, buy=_fake_buy(calls), look=_ok_look)["bought"] == []
    assert calls == []


@pytest.mark.parametrize("answer", ["raises", None, {}, {"note": "hm"}])
def test_a_look_that_gives_no_answer_is_asked_twice_never_a_yes_and_never_a_second_buy(tmp_path, setting, answer):
    from whatifs import skins as SK
    setting("SKINS_FILM_MAX", "1")
    calls, looks = [], []
    def look(path, **kw):
        looks.append(1)
        if answer == "raises":
            raise RuntimeError("the eye is down")
        return answer
    wd = str(tmp_path / "film")
    got = SK.ensure({"id": "SC12"}, _script(("park", "day", 1)), wd, buy=_fake_buy(calls), look=look, pays=lambda need_inr: True)
    assert len(calls) == 1 and len(looks) == 2 and got["bought"] == [] and _archive_names() == []


def test_a_kept_skin_is_made_finer_before_it_is_kept_and_a_broken_enlarger_stops_nothing(tmp_path, setting, monkeypatch):
    from whatifs import skins as SK, storylarge as LG
    setting("SKINS_FILM_MAX", "1"); did = []
    monkeypatch.setattr(LG, "on", lambda: True)
    def larger(pic, out):
        did.append(pic); open(out, "wb").write(b"big"); return out
    monkeypatch.setattr(LG, "larger", larger)
    wd = str(tmp_path / "film")
    SK.ensure({"id": "SC13"}, _script(("park", "day", 1)), wd, buy=_fake_buy([]), look=_ok_look, pays=lambda need_inr: True)
    assert did and open(os.path.join(wd, "painted_park_day_front.png"), "rb").read() == b"big"
    monkeypatch.setattr(LG, "larger", lambda *a: 1 / 0)
    got = SK.ensure({"id": "SC14"}, _script(("hill", "day", 1)), wd, buy=_fake_buy([]), look=_ok_look, pays=lambda need_inr: True)
    assert got["bought"] == ["painted_hill_day_front.png"]
