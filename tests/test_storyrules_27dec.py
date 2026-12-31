"""27 Dec 2026: the long film writer learns the story rules it never heard. STORY_BRAIN.md was read only by the old Shorts road;
the long films are written from LONG_LAW.md. The table in docs/STORY_RULES_IN_LONG_FILMS.md compares rule by rule what the long
writer (comicwrite, comicidea, stagewrite) really sends; the fitting missing rules stand in LONG_LAW.md; the blind plot reader and
the script reader get them as questions; a no on telling a friend sends an idea back before anything is written. Fake answers, no net."""
import os
import re

from whatifs import comicidea as CI, comicwrite as CW, truth as TRU

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAIN = os.path.join(ROOT, "whatifs", "data", "story", "STORY_BRAIN.md")
TABLE = os.path.join(ROOT, "docs", "STORY_RULES_IN_LONG_FILMS.md")
LAW_LEN_BEFORE = 10310      # letters of LONG_LAW.md on 27 Dec 2026, before the story rules were carried into it


def _norm(t):
    return " ".join(str(t).split()).lower()


def _rule_lines():
    """Every rule line of STORY_BRAIN.md: its bullet lines, the FIVE QUESTIONS line and the TWO QUESTIONS line."""
    out = []
    for ln in open(BRAIN, encoding="utf-8").read().splitlines():
        if ln.startswith("- "): out.append(ln[2:].strip())
        elif ln.startswith("FIVE QUESTIONS") or ln.startswith("1. Does everybody"): out.append(ln.strip())
    return out


def _table():
    assert os.path.isfile(TABLE), "docs/STORY_RULES_IN_LONG_FILMS.md is missing"
    return open(TABLE, encoding="utf-8").read()


def test_every_story_brain_rule_line_has_a_partner_in_the_table():
    table = _norm(_table()); rules = _rule_lines(); assert len(rules) >= 50, len(rules)
    missing = [r for r in rules if _norm(r) not in table]
    assert missing == [], missing[:3]


def test_the_table_marks_what_is_still_missing_and_cites_lines_that_exist():
    rows = [ln for ln in _table().splitlines() if ln.startswith("| ") and "---" not in ln][1:]
    assert len(rows) >= 50, len(rows)
    cited = missing = 0
    for row in rows:
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", row.strip()[1:-1])]
        assert len(cells) >= 2, row[:120]
        where = cells[1]
        if where == "MISSING": missing += 1; continue
        m = re.fullmatch(r"(whatifs/[\w./-]+):(\d+)", where)
        assert m, row[:160]
        lines = open(os.path.join(ROOT, m.group(1)), encoding="utf-8").read().splitlines()
        assert 1 <= int(m.group(2)) <= len(lines), row[:160]
        cited += 1
    assert cited and missing, (cited, missing)      # both ways: some rules stand in the long writer, some still do not
    assert not [i for i in TRU.layout_issues() if "STORY_RULES" in i], TRU.layout_issues()


def test_the_carried_rules_point_at_the_long_law_in_the_table():
    table = _table()
    for phrase in ("so what?", "dreams on", "more than the title promised"):
        row = next((ln for ln in table.splitlines() if phrase.lower() in ln.lower()), "")
        assert "LONG_LAW.md:" in row, (phrase, row[:160])


def test_long_law_carries_the_story_rules_and_the_prompt_grows_by_at_most_1800_letters():
    law = CW.law(); low = law.lower()
    for phrase in ("wish thrills", "so what?", "never mundane", "relatable", "dreams on", "carries on",
                   "high stakes", "lost for good", "more than the title promised", "mostly empowering",
                   "never mostly hurting", "hidden in the pictures", "last line sends the viewer back"):
        assert phrase in low, phrase
    assert len(law) - LAW_LEN_BEFORE <= 1800, len(law) - LAW_LEN_BEFORE
    assert "wish thrills" in CW._system(CW.SPINE).lower()      # the writer really sends it, in every step's system


def test_the_blind_plot_reader_and_the_script_reader_get_the_same_questions(tmp_path, setting):
    setting("COMIC_DRAWER", "cutout")      # the made-up lines of test_comicwrite are written for the drawings, not the stage cast
    from tests.test_comicwrite import good
    qs = CW.STORY_QS; assert len(qs) == 9 and all(q.endswith("?") for q in qs), qs
    assert all(q in CW.CHOOSE for q in qs), "the blind plot reader does not hear every story question"
    assert all(q in CW.READER for q in qs), "the script reader does not hear every story question"
    seen = []
    def blind(role, prompt, **kw):
        seen.append(kw.get("system") or "")
        letters = re.findall(r"^VERSION ([A-Z])", prompt, re.M)
        return {"order": letters, "why": {a: "held me" for a in letters}}
    CW.best("spine", 2, lambda k, made: f"version {k}", lambda v: v, CW.Purse("SRB", spent=lambda ep: 0.0), blind, CW.Book("SRB", str(tmp_path / "b")))
    assert seen and all(all(q in s for q in qs) for s in seen), seen[:1]
    seen.clear()
    def script(role, prompt, **kw):
        seen.append(kw.get("system") or "")
        return {"windows": [], "facts": [], "story": {k: "yes" for k in CW.STORY_KEYS}}
    notes = []
    CW.readers_step([CW.read_line(x) for x in good()], CW.Purse("SRR", spent=lambda ep: 0.0), script, CW.Book("SRR", str(tmp_path / "r")), notes)
    assert seen and all(all(q in s for q in qs) for s in seen), seen[:1]


def test_a_no_on_would_a_stranger_tell_a_friend_sends_the_idea_back_before_anything_is_written():
    assert "would a stranger tell a friend about this idea?" in CI.JUDGE_SYSTEM.lower()
    yes = {q: "yes" for q in CI.ASKED}
    got = [{"title": f"What If You {v} For Years", "wish": "to be chosen first for once",
            "pitch": "Its rule: x. Its catch: y. Its stakes: z."} for v in ("Kept One", "Sent Back")]
    def ask(role, prompt, **kw):
        assert "would a stranger tell a friend about this idea?" in (kw.get("system") or "").lower()
        return {"ideas": [dict(n=1, **yes, best=5), dict(n=2, **dict(yes, friend="no"), best=9)]}
    assert [i["title"] for i in CI.judge(got, ask)] == [got[0]["title"], got[1]["title"]]      # one no: kept, but behind every idea without one, whatever its mark (K46b)


def test_the_script_readers_story_answers_are_read_and_a_no_is_named(tmp_path, setting):
    setting("COMIC_DRAWER", "cutout")
    from tests.test_comicwrite import good
    d = CW.read_reader({"windows": [], "facts": [], "story": {k: "yes" for k in CW.STORY_KEYS}})
    assert d["story"] == {k: True for k in CW.STORY_KEYS}
    d = CW.read_reader({"windows": [], "facts": []}); assert d["story"] == {}      # an older reply is still read
    no = {k: "yes" for k in CW.STORY_KEYS}; no[CW.STORY_KEYS[0]] = "no"
    def script(role, prompt, **kw): return {"windows": [], "facts": [], "story": dict(no)}
    notes = []
    CW.readers_step([CW.read_line(x) for x in good()], CW.Purse("SRN", spent=lambda ep: 0.0), script, CW.Book("SRN", str(tmp_path / "n")), notes)
    assert any("tell a friend" in n for n in notes), notes
