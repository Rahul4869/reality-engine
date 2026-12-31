"""THE DARE (28 Dec 2026): a long film's bold claim and question, its law, its first comment and its row. Made-up stories only."""
import json
import pytest
from whatifs import comicwrite as CW, filmlaws as FL, storyshort as SS
from tests.test_comicwrite import IDEA, Writer, good, steps

DARE = {"claim": "Nobody who hears this kettle can win.", "ask": "Who could still beat it, and how?"}


@pytest.fixture(autouse=True)
def _the_old_drawer(setting): setting("COMIC_DRAWER", "cutout")


def with_dare(lines=None, **dare):
    ls = lines or good()
    ls[40]["dare"] = dict(DARE, **dare)
    return ls


def faults(ls, monkeypatch=None):
    if monkeypatch is not None:
        from whatifs import comicidea as CI
        monkeypatch.setattr(CI, "newest", lambda kind: [])
    return FL.faults(FL.named(ls), "long")


def test_the_writer_is_asked_for_the_dare():
    assert '"dare"' in CW.LINE_FORM and "claim" in CW.LINE_FORM and "ask" in CW.LINE_FORM
    assert '"dare"' in CW.SPINE
    law = SS._file("LONG_LAW.md")
    l11 = next(l for l in law.splitlines() if l.startswith("L11."))
    for w in ("14 words", "yes-or-no", "comment below", "let me know", "what do you think", "last ten"): assert w in l11, (w, l11)


def test_a_good_dare_breaks_no_law(monkeypatch):
    ls = with_dare()
    assert faults(ls, monkeypatch) == []


@pytest.mark.parametrize("claim, ask, words", [
    ("Nobody who hears this kettle can ever truly win against it in a fight today again.", DARE["ask"], "claim"),
    (DARE["claim"], "Who could still beat it and how would they do it in one small trick today?", "ask"),
    ("Nobody who hears this kettle can win. It is known by all.", DARE["ask"], "one sentence"),
    (DARE["claim"], "Tell me what you think and comment below right now please?", "ask"),
    (DARE["claim"], "Let me know who could still beat it and how?", "ask"),
    (DARE["claim"], "What do you think, who could still beat it and how?", "ask"),
    (DARE["claim"], "Is there anyone who could still beat it and how?", "yes-or-no"),
    ("Nobody can beat Tom and the kettle together.", DARE["ask"], "Tom"),
    (DARE["claim"], "Can anyone still beat it, and how?", "yes-or-no"),
])
def test_each_dare_fault_is_named(claim, ask, words, monkeypatch):
    from whatifs import comicidea as CI
    monkeypatch.setattr(CI, "newest", lambda kind: [])
    ls = with_dare(claim=claim, ask=ask)
    got = FL.faults(FL.named(ls), "long")
    assert len(got) == 1 and words.lower() in got[0].lower(), got
    assert got[0].startswith("line 40 (at ") and ": " in got[0] and got[0].isascii()


@pytest.mark.parametrize("bad", ["text", {}, {"claim": "", "ask": DARE["ask"]}, {"claim": DARE["claim"], "ask": ""}])
def test_a_malformed_dare_is_named_and_does_not_crash(bad, monkeypatch):
    from whatifs import comicidea as CI
    monkeypatch.setattr(CI, "newest", lambda kind: [])
    ls = good(); ls[40]["dare"] = bad
    got = FL.faults(FL.named(ls), "long")
    assert got and all(s.startswith("line 40 (at ") or s.startswith("line 0") for s in got), got
    assert any("dare" in s.lower() for s in got)


def test_the_last_ten_films_dares_may_not_be_used_again(monkeypatch):
    from whatifs import comicidea as CI
    rows = [({"id": f"F{i}"}, {"dare": {"claim": f"Old claim number {i}.", "ask": f"Old ask number {i}?"}}) for i in range(10)]
    monkeypatch.setattr(CI, "newest", lambda kind: rows)
    assert FL.faults(FL.named(with_dare()), "long") == []
    used = [({"id": "F10"}, {"dare": with_dare()[40]["dare"]})] + rows[:9]
    monkeypatch.setattr(CI, "newest", lambda kind: used)
    got = FL.faults(FL.named(with_dare()), "long")
    assert len(got) == 1 and "last ten" in got[0].lower(), got
    ten_back = rows[:9] + [({"id": "F9"}, {"dare": with_dare()[40]["dare"]})]
    monkeypatch.setattr(CI, "newest", lambda kind: ten_back)
    assert len(FL.faults(FL.named(with_dare()), "long")) == 1
    eleven_back = rows[:9] + [({"id": "F9"}, {"dare": {"claim": "Another old claim.", "ask": "Another old ask?"}}), ({"id": "F10"}, {"dare": with_dare()[40]["dare"]})]
    monkeypatch.setattr(CI, "newest", lambda kind: eleven_back)
    assert FL.faults(FL.named(with_dare()), "long") == []


def test_the_row_keeps_the_dare_and_the_first_comment_leads_with_it(monkeypatch):
    from whatifs import comicfilm as CF, comicidea as CI, ladder as LAD
    script = {"lines": good(), "paper": {"find": {"what": "spoon", "first_comment": "Did you see the spoon?"}, "dare": DARE}}
    rec = CF.short_rec({"title": "t", "find_seen": True}, dict.fromkeys(("engine", "palette", "opening", "ending"), "x"), script)
    assert rec["dare"] == DARE and rec["hidden"] == "Did you see the spoon?"
    monkeypatch.setattr(CI, "newest", lambda kind: [({"id": "SC1"}, rec)])
    text = LAD._long_question({"id": "SC1", "title": "t"})
    assert text.index(DARE["claim"]) < text.index(DARE["ask"]) < text.index("Did you see the spoon?")
    assert CF.dare_of("SC1") == DARE


def test_a_film_without_a_dare_keeps_todays_comment(monkeypatch):
    from whatifs import comicfilm as CF, comicidea as CI, ladder as LAD
    script = {"lines": good(), "paper": {"find": {"what": "spoon", "first_comment": "Did you see the spoon?"}}}
    rec = CF.short_rec({"title": "t", "find_seen": True}, dict.fromkeys(("engine", "palette", "opening", "ending"), "x"), script)
    assert "dare" not in rec
    monkeypatch.setattr(CI, "newest", lambda kind: [({"id": "SC1"}, rec)])
    assert LAD._long_question({"id": "SC1", "title": "t"}) == "is it the kettle or the window?\nDid you see the spoon?"
    assert CF.dare_of("SC1") is None


class BadDare(Writer):
    def __init__(self, mend, dare=None):
        super().__init__()
        self.lines[40]["dare"] = dare or {"claim": "Nobody who hears this kettle can ever truly win against it in a fight today again.", "ask": DARE["ask"]}
        self.mend, self.asked = mend, []

    def __call__(self, role, prompt, **kw):
        if kw["step"] != "laws": return super().__call__(role, prompt, **kw)
        self.log.append((role, "laws")); self.asked.append(prompt)
        found = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])
        line = next(x for x in found if isinstance(x.get("dare"), dict))
        i = line.pop("i")
        return {"lines": [{"i": i, "to": self.mend(line)}]}


def run(w, tmp_path, name="D1"):
    return CW.write(IDEA, name, ask=w, spent=lambda ep: 0.0, work=str(tmp_path))


def test_a_bad_dare_goes_into_the_one_mend_and_the_fixed_dare_is_kept(tmp_path, monkeypatch):
    from whatifs import comicidea as CI
    monkeypatch.setattr(CI, "newest", lambda kind: [])
    w = BadDare(lambda l: [dict(l, dare=DARE)])
    spine, lines, _ch, _book, _purse = run(w, tmp_path)
    assert steps(w).count("laws") == 1 and "WHAT THEY BREAK\n" in w.asked[0] and "14" in w.asked[0]
    assert spine["dare"] == DARE and FL.faults(dict(FL.named(lines), moments=spine["moments"], find=spine["find"], dare=spine["dare"]), "long") == []


def test_a_dare_still_bad_goes_on_without_it_never_held(tmp_path, monkeypatch):
    from whatifs import comicidea as CI
    monkeypatch.setattr(CI, "newest", lambda kind: [])
    w = BadDare(lambda l: [l])
    spine, lines, _ch, _book, _purse = run(w, tmp_path, "D2")
    assert steps(w).count("laws") == 2 and "dare" not in spine and not any(l.get("dare") for l in lines)


def test_an_empty_mend_reply_for_the_optional_dare_goes_on(tmp_path, monkeypatch):
    from whatifs import comicidea as CI
    monkeypatch.setattr(CI, "newest", lambda kind: [])
    w = Writer()
    w.lines[40]["dare"] = {"claim": "word " * 20, "ask": DARE["ask"]}
    class Empty(Writer):
        def __call__(self, role, prompt, **kw):
            if kw["step"] == "laws": self.log.append((role, "laws")); return {"lines": []}
            return super().__call__(role, prompt, **kw)
    e = Empty(); e.lines[40]["dare"] = w.lines[40]["dare"]
    spine, lines, _ch, _book, _purse = run(e, tmp_path, "D3")
    assert "laws" in steps(e) and "dare" not in spine
