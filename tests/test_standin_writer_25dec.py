"""L81 (25 Dec 2026): a 70-day life whose owner never recharges Claude stood still for weeks. With Claude's money gone and fewer than three stories ready, Google's model writes (cell STORY_STANDIN), behind the same checks; one story has one writer; the recharge card stays. Offline."""
import json
import pytest
from whatifs import core, models as M, storyshort as ST, unwatched as UNW
from whatifs.org import finance as FIN
from tests.test_claude_end_24dec import credit, live      # noqa: F401 - fixtures
from tests.test_years_24dec import _at, _utc, cards

NOW = _utc(2027, 1, 11, 6); LOW = "claude 400: Your credit balance is too low to access the Anthropic API"

@pytest.fixture
def poor(credit, monkeypatch):
    """The free credit is over and nothing is bought; whoever is asked is written down. ready[0] = how many stories lie ready."""
    who, ready = [], [0]; FIN.forget(); credit("ANTHROPIC_FUNDED_USD", "15"); monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_REFUSED", {}); monkeypatch.setattr(M, "_ONE_WRITER", {}, raising=False)
    monkeypatch.setattr(M, "_claude", lambda r, *a, **k: who.append(r) or '{"by": "claude"}'); monkeypatch.setattr(M, "_gemini", lambda r, *a, **k: who.append(r) or '{"by": "google"}')
    monkeypatch.setattr(ST, "ready_n", lambda now=None: ready[0]); monkeypatch.setattr("time.sleep", lambda s: None); credit.who, credit.ready = who, ready
    with _at(NOW): yield credit

def write(ep="SH1", task="story_writer"): return M.ask(task, "s", "p", episode=ep)

@pytest.mark.parametrize("task", ["story_writer", "story_director"])
def test_with_claudes_money_gone_and_under_three_ready_google_writes(poor, task):
    poor.ready[0] = 2; assert write(task=task) == {"by": "google"} and poor.who == ["gem_pro"]

def test_with_three_stories_ready_nobody_stands_in(poor):
    poor.ready[0] = 3
    with pytest.raises(RuntimeError): write()
    assert poor.who == []

def test_with_money_claude_alone_writes(poor):
    poor("ANTHROPIC_FUNDED_USD", "60"); assert write() == {"by": "claude"} and poor.who == ["opus"]

def test_an_empty_cell_means_no_stand_in(poor):
    poor("STORY_STANDIN", "")
    with pytest.raises(RuntimeError): write()
    assert poor.who == [] and UNW.claude_waits(NOW)

def test_a_claude_that_only_fails_is_no_reason_for_google(poor, monkeypatch):
    poor("ANTHROPIC_FUNDED_USD", "60"); monkeypatch.setattr(M, "_claude", lambda r, *a, **k: poor.who.append(r) or (_ for _ in ()).throw(RuntimeError("claude 529: overloaded")))
    with pytest.raises(RuntimeError): write()
    assert set(poor.who) == {"opus"}

def test_a_seller_that_says_the_money_is_gone_is_believed_before_our_count(poor, monkeypatch):
    poor("ANTHROPIC_FUNDED_USD", "60"); monkeypatch.setattr(M, "_claude", lambda r, *a, **k: poor.who.append(r) or (_ for _ in ()).throw(RuntimeError(LOW)))
    assert write() == {"by": "google"} and poor.who == ["opus", "gem_pro"]

def test_one_story_has_one_writer(poor, monkeypatch):
    assert write("SH1") == {"by": "google"}; poor("ANTHROPIC_FUNDED_USD", "60"); poor.ready[0] = 9; assert write("SH1") == {"by": "google"} and write("SH2") == {"by": "claude"}      # recharged in the middle: SH1 stays Google's
    monkeypatch.setattr(M, "_claude", lambda r, *a, **k: (_ for _ in ()).throw(RuntimeError(LOW))); poor.ready[0] = 0
    with pytest.raises(RuntimeError): write("SH2")      # the money ends in the middle: Google does not go on with Claude's story

def test_a_credit_only_call_never_moves_to_google(poor, monkeypatch):
    monkeypatch.setattr(M, "_wide_door", lambda ep, batch=False: str(ep).startswith("CRD"))
    with pytest.raises(Exception): write("CRD-story-20270111-1")
    assert "gem_pro" not in poor.who

def test_a_film_may_start_the_hourly_job_writes_and_the_card_stays(poor, monkeypatch):
    from whatifs import preprod as PP
    monkeypatch.setattr(PP, "_draft", lambda force, check: "no" if check else {"due": False}); monkeypatch.setattr(ST, "ahead_due", lambda now=None: True)
    UNW.claude_card(NOW); c, = [r for r in cards("recharge") if "claude_end" in r["dedupe_key"]]; assert UNW.claude_waits(NOW) == "" and PP.run(check_only=True) == "yes" and c["status"] == "OPEN"
    assert "no film is started" not in json.dumps(c) and "Google" in json.dumps(c)

def test_the_storys_row_says_who_wrote_it_and_a_draft_that_waited_keeps_its_writer(poor, monkeypatch):
    from tests.test_story_write import raw
    monkeypatch.setattr(M, "_gemini", lambda r, *a, **k: json.dumps(raw())); st, _bad = ST._draft("p", "SH7"); assert st["by"] == "g" and "Google" in ST._note(dict(st, opened="o", followed="f"), [])
    monkeypatch.setattr(M, "_ONE_WRITER", {}); poor("ANTHROPIC_FUNDED_USD", "60"); monkeypatch.setattr(ST, "judge", lambda *a, **k: None)
    with pytest.raises(ST.Unjudged): ST.write("SH8", None, NOW, st, patient=True)
    assert M._ONE_WRITER["SH8"] == "g"

def test_the_cell_ships_with_googles_strong_model():
    assert core.DEFAULTS["STORY_STANDIN"][0] == "gem_pro"

def test_the_recharge_card_of_the_seller_says_who_writes_now(poor):
    from whatifs import steward as SW
    assert SW.tell_account("claude", RuntimeError(LOW)); c, = [r for r in cards("recharge|claude|")] or cards("recharge|claude"); assert "Google's model writes the stories" in c["text"] and "No new story" not in c["text"]
