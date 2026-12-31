"""The kind of a story (30 Dec 2026): named with the telling, and everybody who works on the film gets its viewer, its telling and its scenes. Offline, made-up stories only."""
import pytest
from whatifs import breath as BR, comicwrite as CW, paintplan as PP, telling as TL, tellkind as TK
from tests.test_telling_29dec import Ask, IDEA, purse

KINDS = ["POWER", "WISH", "DANGER", "LOVE", "MYSTERY", "NATURE", "ESCAPE", "DETECTIVE", "TIME", "MIND", "THRONE", "RISE", "UNCANNY"]


@pytest.fixture(autouse=True)
def _on(setting): setting("TELL_KINDS_ON", "TRUE"); setting("TELLING_ON", "TRUE"); setting("PAINTED_ON", "TRUE"); setting("FIRST_GO_ON", "TRUE")


def test_the_guide_has_thirteen_kinds_and_each_says_for_whom_when_he_leaves_who_tells_scenes_light_and_sound():
    got = TK.blocks(); assert list(got) == KINDS and TK._text().isascii()
    for k, text in got.items():
        for word in ("FOR", "LEAVES", "TOLD BY", "FEELS", "SCENES", "LIGHT", "SOUND"): assert word in text and (word in ("FOR", "LEAVES", "TOLD BY") or TK.line({"tell_kind": k}, word)), (k, word)
        assert "LEAVES" in TK.viewer({"tell_kind": k}) and "SCENES" not in TK.viewer({"tell_kind": k})


def _tell(tmp_path, said, idea=IDEA, name="K1"):
    n = TL.shortest_words() + 20; story = " ".join(["He walks on and she laughs at him."] * (n // 7 + 1))
    ask = Ask(telling=dict({"telling": story}, **said), telling_reader={"stop": "", "why": "", "know": "", "clear": True, "stay": True}); book = CW.Book(name, str(tmp_path / name))
    assert TL.tell(idea, {}, purse(), ask, book); return ask, book


def test_the_teller_gets_the_guide_and_names_the_kind_in_the_same_call(tmp_path):
    ask, book = _tell(tmp_path, {"kind": "wish"})
    assert ask.steps() == ["telling", "telling_reader"]      # no call more
    assert "## MYSTERY" in ask.log[0]["system"] and '"kind"' in ask.log[0]["system"] and TL.kind_of(IDEA, book, purse()) == "WISH"
    assert "what would you do?" in ask.log[1]["system"]      # the reader is that kind's own viewer


def test_a_word_that_is_no_kind_is_none_and_the_film_goes_on(tmp_path):
    ask, book = _tell(tmp_path, {"kind": "banana"}, dict(IDEA, power=False), "K2"); assert TL.kind_of(IDEA, book, purse()) in ("", "POWER") and TL.READER[:40] in ask.log[1]["system"] and TK.ANY in ask.log[1]["system"]      # 30 Dec 2026: no kind = the channel's one viewer


def test_switched_off_everything_is_as_before(tmp_path, setting):
    setting("TELL_KINDS_ON", "FALSE"); ask, book = _tell(tmp_path, {}, name="K3")
    assert "## MYSTERY" not in ask.log[0]["system"] and ask.log[1]["system"] == TL.READER and TL.kind_of(IDEA, book, purse()) == "" and TK.note({"tell_kind": "LOVE"}) == ""


def test_the_narrator_sounds_like_the_kind():
    p = {"plan": {}}; assert BR.nature(p, {"tell_kind": "DANGER", "power": True}) == "DANGER" and "urgent" in BR.mark([], p["swagger"]) and "cocky" not in BR.mark([], p["swagger"])
    p = {"plan": {}}; assert BR.nature(p, {"tell_kind": "POWER", "power": True}) is True and "cocky" in BR.mark([], p["swagger"])
    assert "cocky" in BR.mark([], "POWER") and BR.mark([], False) == f"[{BR.MARK}]" and BR.mark(["amused"], "WISH").endswith("amused]")
    for m in TK.MARKS.values(): assert not set(m.replace(",", "").split()) & {"low", "warm", "close", "soft", "breathy", "whispers", "weary", "sighs"}


def test_the_picture_planners_get_the_kinds_scenes():
    note = TK.note({"tell_kind": "LOVE"}); assert "hands, a kitchen, a door" in PP._master_notes({"kind": note}) and "hands, a kitchen, a door" in PP.shots_system([], {"kind": note})
    assert PP._master_notes(None) == "" and TK.note({}) == ""


def test_a_story_told_before_its_film_brings_its_kind_from_its_own_row(monkeypatch):
    from whatifs import comicfilm as CF
    rows = [{"id": "CI-1", "script": '{"told": "He walks on.", "tell_kind": "danger"}'}, {"id": "CI-2", "script": '{"told": "She waits."}'}]
    monkeypatch.setattr(CF.ST, "rows", lambda kind: rows); monkeypatch.setattr(CF, "_js", lambda r: __import__("json").loads(r["script"]))
    name = next(n for n, f in vars(CF).items() if callable(f) and (f.__doc__ or "").startswith('RULES 83: {"told"'))
    assert getattr(CF, name)({"idea": "CI-1"}) == {"told": "He walks on.", "tell_kind": "DANGER"} and getattr(CF, name)({"idea": "CI-2"}) == {"told": "She waits."}


def test_the_kind_may_stand_in_the_rows_own_note_and_the_script_wins(monkeypatch, setting):
    from whatifs import comicfilm as CF
    bare, own = '{"told": "She waits."}', '{"told": "She waits.", "tell_kind": "wish"}'
    rows = [{"id": "a", "json": bare, "note": "kind LOVE"}, {"id": "b", "json": bare, "note": " Kind: danger "}, {"id": "c", "json": own, "note": "kind LOVE"}, {"id": "d", "json": bare, "note": "kind banana"},
            {"id": "e", "json": bare, "note": "a kind LOVE of his"}, {"id": "f", "json": bare}, {"id": "g", "json": "{}", "note": "kind LOVE"}]
    monkeypatch.setattr(CF.ST, "rows", lambda kind: rows); kind = lambda i: CF.told_of({"idea": i}).get("tell_kind")
    assert [kind(i) for i in "abcdef"] == ["LOVE", "DANGER", "WISH", None, None, None] and CF.told_of({"idea": "g"}) == {}
    setting("TELL_KINDS_ON", "FALSE"); assert kind("a") is None
