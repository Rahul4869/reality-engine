"""31 Dec 2026 (F2): with Claude's money gone a new long film still comes into being. Old 3D stories that can never be told do not count as ready, the stand-in writes idea, paper, director and cover ideas, the film's record says so, and the owner's card says what is true. Offline."""
import json, re
import pytest
from whatifs import comicfilm as CF, comicidea as CI, comicwrite as CW, core, demand as DM, fakes, governor as GOV, models as M, paintplan as PP, steward as SW, storyshort as ST, telling as TL, unwatched as UNW
from whatifs.org import finance as FIN
from tests.test_comicwrite import Writer
from tests.test_claude_end_24dec import credit, live      # noqa: F401 - fixtures
from tests.test_years_24dec import _at, _utc, cards

NOW = _utc(2027, 1, 11, 6); LOW = "claude 400: Your credit balance is too low to access the Anthropic API"


@pytest.fixture
def gone(credit, monkeypatch):
    """The free credit is over, nothing is bought, no 3D story is made. Claude is never to be asked; Google answers with the offline replies. -> the steps Google was asked."""
    asked, say = [], Writer()
    told = " ".join(l["say"] + "." for l in say.lines)      # the made-up story, told whole
    def google(role, system, prompt, mt, temperature, search, want_json, **kw):
        step = M._CUR.task.split(":")[0]; asked.append((step, role))
        if step == "telling": return json.dumps({"telling": told})
        if step == "telling_reader": return json.dumps({"stop": "", "why": "", "know": "what happens next"})
        if step == "words" and "THE WORDS OF THIS ACT" in prompt:      # the paper divides the telling's words and no other
            part = prompt.split("THE WORDS OF THIS ACT\n", 1)[1].split("\n\n")[0]; says = [x.strip() for x in re.findall(r"[^.]+\.", part)]
            at = {l["say"] + ".": k for k, l in enumerate(say.lines)}
            return json.dumps({"lines": [dict(say.lines[at.get(x, 1)], say=x) for x in says], "chapters": [{"name": f"tea {len(asked)} {j}", "line": 12 * j} for j in range(4)]})
        if step in ("spine", "mend", "strangers", "weak", "bored", "readers", "shots"): return json.dumps(say(role, prompt, step=step))
        return fakes.fake_reply("comic_" + step, prompt)
    FIN.forget(); credit("ANTHROPIC_FUNDED_USD", "15"); credit("STORY_3D_ON", "FALSE"); credit("COMIC_ON", "TRUE")
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_REFUSED", {}); monkeypatch.setattr(M, "_ONE_WRITER", {}); monkeypatch.setattr(UNW, "STOOD", {}, raising=False)
    monkeypatch.setattr(M, "_claude", lambda r, *a, **k: (_ for _ in ()).throw(AssertionError("Claude has no money: it is not asked")))
    monkeypatch.setattr(M, "_gemini", google); monkeypatch.setattr("time.sleep", lambda s: None)
    monkeypatch.setattr(GOV, "production_room_inr", lambda *a, **k: 5000.0); monkeypatch.setattr(TL, "shortest_words", lambda: 0); monkeypatch.setattr(TL, "least_words", lambda: 0); credit("TELLING_ON", "TRUE"); credit("COMIC_DRAWER", "cutout")
    with _at(NOW): yield asked


def test_old_3d_stories_that_cannot_be_told_are_not_counted_as_ready(gone, setting):
    assert len(ST.first_list()) > ST.STOCK_LEAST and ST.ready_n(NOW) == 0 and UNW.standin() == [("g", "gem_pro")] and UNW.claude_waits(NOW) == ""
    setting("STORY_3D_ON", "TRUE"); assert ST.ready_n(NOW) > ST.STOCK_LEAST and UNW.standin() == []


def test_no_3d_story_is_written_ahead_for_a_shelf_that_cannot_be_filmed(gone, setting):
    setting("COMIC_ON", "FALSE"); assert not ST._stock_due(NOW)


def test_a_new_long_film_goes_from_idea_to_finished_paper_with_the_stand_in(gone, monkeypatch, tmp_path):
    monkeypatch.setattr(GOV, "extras_allowed", lambda *a, **k: (True, "room")); monkeypatch.setattr(DM, "_views_for", lambda q: [])
    got = CI.weekly([{"title": "What If You Woke Up Invisible", "views": 90000, "video_id": "v1"}], NOW)
    assert got and got["ideas"] > 0, got
    p = CF.begin(NOW); assert p and p["standin"] == ["idea"], p
    wd = str(tmp_path / "film"); CF._write(p, wd, {}, now=NOW); CF._keep(p, NOW)      # as make() keeps it
    paper = json.load(open(f"{wd}/script.json", encoding="utf-8"))
    assert paper["lines"] and paper["paper"] and UNW.STOOD[p["id"]] and p["standin"][0] == "idea" and len(p["standin"]) > 1
    asked = [s for s, _r in gone]; assert {"ideas", "judge", "spine", "telling", "words", "shots"} <= set(asked) and {"spine", "telling", "words"} <= set(p["standin"]) and paper["paper"]["telling"], (asked, p["standin"])
    assert PP._PaintPurse(CW.Purse(p["id"], spent=lambda ep: 0.0)).call(CW._door, PP.SHOTS_STEP, "s", "p") is not None      # the director's ask
    CF._keep(p, NOW); kept = next(d for _r, d in CF.papers() if d["id"] == p["id"]); assert PP.SHOTS_STEP in kept["standin"]


def test_the_thumbnails_idea_is_the_stand_ins_too(gone):
    assert M.ask("story_writer", "s", "p", episode="CF1", want_json=True, fake_key="loud_cover") is not None and UNW.STOOD["CF1"] == ["loud_cover"]


def test_the_owners_card_says_what_is_true(gone, setting):
    assert SW.tell_account("claude", RuntimeError(LOW)); c, = cards("recharge|claude")
    assert "Google's model writes the stories" in c["text"] and "long films wait" not in c["text"] and "lie ready" not in c["text"], c["text"]


def test_with_nobody_to_stand_in_the_card_says_that_no_new_film_is_begun(gone, setting):
    setting("STORY_STANDIN", ""); said = SW.effect("claude")
    assert "No new story is written" in said and "no new long film is begun" in said and "lie ready" not in said, said
