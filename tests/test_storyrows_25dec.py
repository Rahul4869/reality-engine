"""25 Dec 2026: a text of ours that may not lie in the public repository is read from tab Stories, whole or not at all, and no road takes it for a story of its own. Offline only."""
import csv, json, random
import pytest
from whatifs import core, owner_view as OV, release as REL, shorts2 as SH, storyrows as ROWS, storyshort as ST

WORDS = "the lamp under a blue table hums while seven copper spoons slide past our window and nobody asks them why".split()
def long(n):
    """A made-up text of about n characters, with every sign a table could trip over."""
    r = random.Random(7); return json.dumps({"id": "x", "lines": [" ".join(r.choice(WORDS) for _ in range(9)) + r.choice(["=1+1", "\n- no", " \"yes\" ", "'"]) for _ in range(n // 55)]}, separators=(",", ":"))
def lay(kind, name, whole, turn=None):
    rows = ROWS.split(kind, name, whole); rows = turn(rows) if turn else rows; core.store().append(ROWS.TAB, rows); return rows

@pytest.mark.parametrize("n, parts", [(400, 1), (16_000, 1), (120_000, 3), (170_000, 4)])
@pytest.mark.parametrize("kind", ROWS.KINDS)
def test_it_comes_back_word_for_word_whatever_the_order_of_its_rows(kind, n, parts):
    t = long(n); rows = lay(kind, "a-film", t, lambda r: r[::-1]); assert abs(len(rows) - parts) <= 1 and max(len(r["json"]) for r in rows) <= ROWS.PART < 49_000
    assert ROWS.text(kind, "a-film") == t and ROWS.load(kind, "a-film") == json.loads(t) and ROWS.names(kind) == {"a-film"} and all(r["json"][0].isalpha() or r["json"][0] == "{" for r in rows)

BROKEN = {"missing": (lambda r: r[:1] + r[2:], "part 2 of 'a-film' is missing"), "the last one missing": (lambda r: r[:-1], "is missing"), "there twice": (lambda r: r + r[1:2], "part 2 of 'a-film' is there twice"),
          "cut": (lambda r: [r[0], dict(r[1], json=r[1]["json"][:-9]), *r[2:]], "part 2 of 'a-film' is cut or was changed"), "one sign wrong": (lambda r: [dict(r[0], json=r[0]["json"].replace("lamp", "lomp", 1)), *r[1:]], "part 1 of 'a-film' is cut or was changed"),
          "no note": (lambda r: [dict(r[0], note=""), *r[1:]], "does not say in its note"), "of two versions": (lambda r: [dict(r[0], note=r[0]["note"].replace("of 3", "of 5").replace("of 4", "of 5")), *r[1:]], "different numbers of parts"), "none": (lambda r: [], "holds no row")}
@pytest.mark.parametrize("what", BROKEN)
def test_one_that_is_not_whole_is_refused_in_one_plain_line_without_a_word_of_it(what):
    turn, says = BROKEN[what]; lay("alone", "a-film", long(130_000), turn)
    with pytest.raises(ROWS.Unread) as e: ROWS.text("alone", "a-film")
    said = str(e.value); assert says in said and "\n" not in said and len(said) < 140 and not any(w in said for w in ("lamp", "copper", "spoons"))

def test_what_is_no_json_and_a_film_s_own_record_are_no_text():
    lay("alone", "a-film", "plain words"); assert ROWS.text("alone", "a-film") == "plain words"
    with pytest.raises(ROWS.Unread, match="no whole JSON"): ROWS.load("alone", "a-film")
    core.store().append(ROWS.TAB, [{"ts": core.iso(), "kind": "proof", "id": "a-film|proof", "short_id": "z", "json": "{}"}]); assert ROWS.names("proof") == set()      # storyproof's row

# ------------------------------------------------------------------ no road takes it for a story of its own
@pytest.fixture
def before(setting):
    """What each road sees without the rows; then the rows of both kinds are laid, a whole story of the list among them."""
    setting("STORY_ON", "TRUE"); st = ST.first_list()[0]
    def look(f): was = f(); [lay(k, f"a-{k}", json.dumps(dict(st, id=f"a-{k}", title=f"A lamp of the kind {k} hums under our table"))) for k in ROWS.KINDS]; return was, f()
    return look

def test_never_picked(before):
    was, now = before(lambda: ((ST.first() or {}).get("id"), (ST.untold() or {}).get("id"), ST.open_idea(), ST.wish(), [x["id"] for x in ST.shelf()], [x["id"] for x in ST.past(ahead=True)])); assert was == now
def test_never_stock(before):
    was, now = before(lambda: (ST.ready_n(), ST._room())); assert was == now
def test_never_judged(before):
    was, now = before(lambda: (ST._unjudged("own"), ST._unjudged("a-proof"), ST._unjudged("a-alone"))); assert was == now
def test_never_shown_as_a_story_that_waits(before):
    was, now = before(lambda: (OV.next_story(), json.dumps(OV.recommendations(), default=str))); assert was == now
def test_never_posted_nor_a_film_that_was_made_of_it(before):
    before(lambda: None)
    for k in ROWS.KINDS:
        assert REL.rule(f"a-{k}") == "it is not on record"
        core.store().append("Specials", [{"ts": core.iso(), "id": f"SH{k}", "kind": "short", "made": core.iso(), "slate": f"story:a-{k}", "status": "MADE", "checks": "pass"}]); assert "by hand" in REL.rule(f"SH{k}") and "by hand" in REL.rule(f"SH{k}", word=True)
def test_no_word_of_it_in_the_log(capsys):
    t = long(130_000); lay("alone", "a-film", t); ROWS.text("alone", "a-film"); x = json.loads(t)["lines"]; core.log(f"the line is: {x[0]} and {x[-1]}"); joint = ROWS.split("alone", "a-film", t)[0]["json"][-60:] + ROWS.split("alone", "a-film", t)[1]["json"][:60]; core.log(joint)
    said = capsys.readouterr().out; assert "***" in said and " ".join(x[0].split()[:5]) not in said and " ".join(joint.split()[4:9]) not in said

def test_the_desk_s_rows_come_from_the_command(tmp_path, capsys):
    src, out = tmp_path / "a.json", tmp_path / "rows.csv"; src.write_text(json.dumps(json.loads(long(100_000)), indent=1), encoding="utf-8"); ROWS.main(["proof", "a-film", str(src), str(out)]); assert "rows of" in capsys.readouterr().out
    with open(out, encoding="utf-8", newline="") as f: head, *rows = csv.reader(f)
    assert head == core.TABS["Stories"]; core.store().append(ROWS.TAB, [dict(zip(head, r)) for r in rows]); assert ROWS.load("proof", "a-film") == json.loads(src.read_text(encoding="utf-8"))
    with pytest.raises(SystemExit): ROWS.main(["other", "a", "b", "c"])
