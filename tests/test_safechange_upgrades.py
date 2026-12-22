"""SAFECHANGE point 7 (22 Dec 2026): bad upgrades are planted, one of each kind. For each: nothing worse is posted, the old one is back, and he is told once at most.
What is not caught stands in DUET/REPORT_SAFECHANGE.md. Offline: no call leaves this machine and nothing is paid."""
import json
import pytest
from whatifs import changes as CH, clips as CL, core, drift as DR, eleven as EL, models as M, notify as NT, shorts2 as SH, steward as STW
from whatifs.org import risk as RK
from tests import safechange_kit as K
from tests.safechange_kit import T0, D
from tests.test_models_22dec import world, _c, C, OPUS, FLASH, PRO, DEC          # noqa: F401 (a fixture)
from tests.test_safechange_again import road, refused, run                      # noqa: F401 (a fixture)
WAS = C + "opus-5-5"
ROW = "Claude Opus 5.6 For long-running agentic coding and knowledge work\n$4 / MTok\n$20 / MTok\n$5 / MTok\n$8 / MTok\n$0.20 / MTok"      # the maker's own price page
FOUR = ROW.replace("$4 /", "$16 /").replace("$20 /", "$80 /").replace("$5 /", "$20 /").replace("$8 /", "$32 /").replace("$0.20 /", "$0.80 /")


@pytest.fixture(autouse=True)
def _watch(road): core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("DRIFT_WATCH_ON", "FALSE")      # the daily pass alone, its drift part off as in test_safechange_watch


@pytest.fixture
def makers(world, monkeypatch):
    """The maker's own service, offline: each model answers as `say[model]` tells it to; the judge takes the answer without the word WORSE."""
    who = {}; say = {}
    def claude(role, system, prompt, room, temp, search, episode, effort, task="", **k):
        mid = M.FORCED.ids[role]; who["mid"] = mid; return say.get(mid, good)(next(t for t in DR.golden(role) if t["task"] == task))
    monkeypatch.setattr(M, "_claude", claude); monkeypatch.setattr(M, "last_call", lambda: {"model": who["mid"], "results": 3, "citations": 3})
    def ask(judge, system, prompt, **k):
        a, b = prompt.split("ANSWER A:\n")[1].split("\n\nWhich answer")[0].split("\n\nANSWER B:\n")
        return {"better": "B" if not a.endswith("}") or ("WORSE" in a and "WORSE" not in b) else "A" if "WORSE" in b and "WORSE" not in a else "same"}
    class X: pass
    x = X(); x.say = say; x.world = world; x.walk = lambda n=1: [DR.advance(DEC + i * 8 * D, ask=ask) for i in range(n)]
    world.see([FLASH, PRO], claude=[_c("opus-5-6", "2026-11-20")]); return x
def reply(t, words): return json.dumps({k: words for k in (t.get("keys") or ["text"])})
def good(t): return reply(t, "a good answer " * 9)
def in_use(): return K.in_use("opus")
def told(word=OPUS): return [r for r in K.cards() if word in r["text"] and r["kind"] not in ("text_model_new",)]


def test_a_good_newer_model_is_taken_so_the_planted_ones_below_fail_for_their_fault(makers): makers.walk(); assert in_use() == OPUS


# ---- 1. it writes worse
def test_a_new_model_that_writes_worse_never_writes_a_short(makers):
    makers.say[OPUS] = lambda t: reply(t, "WORSE and flat " * 9); makers.walk(3)
    assert in_use() == WAS and OPUS in DR._tstate()["opus"]["rejected"] and told() == []


def test_one_that_fooled_its_test_goes_back_when_its_shorts_are_refused(fresh_store, monkeypatch):
    K.before(); K.on_probation(monkeypatch); K.after("00000"); n = len(K.cards()); [RK.run(T0 + (10 + i) * D) for i in range(4)]
    assert K.in_use("opus") == K.OLD and len(K.cards()) == n + 1


# ---- 2. it writes well and breaks the answer's form
def test_a_new_model_that_breaks_the_form_never_writes_a_short(makers):
    makers.say[OPUS] = lambda t: "Here is my answer, and it is a very good one: " + "a good answer " * 9; makers.walk(3)
    assert in_use() == WAS and OPUS in DR._tstate()["opus"]["rejected"] and told() == []


# ---- 3. it is good for five days and then dies
def test_one_that_dies_on_its_fifth_day_is_gone_at_its_first_dead_answer(fresh_store, monkeypatch):
    K.before(); K.on_probation(monkeypatch); K.after("11"); n = len(K.cards()); DR.report_failure("opus", RuntimeError("Claude 404: model not found")); DR.report_failure("opus", RuntimeError("Claude 404: model not found"))
    assert K.in_use("opus") == K.OLD and M.model("opus") == K.OLD and len(K.cards()) == n + 1 and K.changes("opus")[0]["state"] == "went back"


# ---- 4. it is four times the price
@pytest.mark.parametrize("wins", (False, True))
def test_a_model_at_four_times_the_price_is_not_taken(makers, monkeypatch, wins):
    assert ROW in makers.world.claude; makers.world.claude = makers.world.claude.replace(ROW, FOUR); core.set_setting("TEXT_CANARY_CAP_INR", "900"); core.set_setting("TEXT_CANARY_MONTH_INR", "900")
    rows = json.loads(core.S("MODEL_PRICES")); rows.pop(OPUS, None); core.set_setting("MODEL_PRICES", json.dumps(rows)); makers.world.see([FLASH, PRO], claude=[_c("opus-5-6", "2026-11-20")])
    assert DR._row_of(OPUS)["out"] == 80, DR._row_of(OPUS)
    if wins: makers.say[WAS] = lambda t: reply(t, "WORSE and flat " * 9); monkeypatch.setattr(DR, "plan_holds", lambda *a: False)      # better, and the month's plan does not hold it
    makers.walk(3); assert in_use() == WAS and told() == [] and any(r["kind"] == "dearer" for r in core.store().rows("Model_Changes"))


# ---- 5. the same name suddenly answers differently
def test_a_fall_with_no_change_of_ours_is_told_once(fresh_store):
    K.before("1111011111" "1011111101"); K.after("0010010010"); [RK.run(T0 + (21 + i) * D) for i in range(5)]
    c, = K.cards(); assert "3 of the last 10" in c["text"] and "17 of the 20" in c["text"] and "nothing" in c["text"].lower() and K.changes() == []
    K.run_of(201, T0 + 30 * D, "1111111111"); RK.run(T0 + 60 * D); assert len(K.cards()) == 1


@pytest.mark.parametrize("words", ["1011010111", "001001001"])
def test_no_word_about_a_small_fall_or_before_ten_shorts_are_made(fresh_store, words):
    K.before("1111011111" "1011111101"); K.after(words); [RK.run(T0 + (19 + i) * D) for i in range(3)]; assert K.cards() == []


def test_the_question_waits_while_a_change_of_ours_is_on_trial(fresh_store, monkeypatch):
    K.before("1111011111" "1011111101"); K.on_probation(monkeypatch); n = len(K.cards()); K.after("0010010010"); RK.run(T0 + 21 * D); assert K.in_use("opus") == K.OLD and len(K.cards()) == n + 1      # the change is taken back, and that is the one line


# ---- 6. a new clip maker whose clips stand still
MAKER = core.DEFAULTS["FAL_HERO_MODEL"][0]
def frozen(n, days): return K.short(n, T0 + days * D, None, steps={"text": "1", "gate": "1", "stills": "1", "file": "h"}, status="FILE_HELD (short_moving)")
def new_maker(monkeypatch):
    core.set_setting("CLIP_VALUE_ON", "TRUE"); core.set_setting("FAL_HERO_MODEL", MAKER); core.set_setting("PRICE_KLING_USD", "0.42"); monkeypatch.setattr(STW, "iso", lambda *a: core.iso(T0)); STW.switch("hero", {"id": "m/b", "usd": 0.3}, "picked by value")


def test_a_clip_maker_whose_clips_stand_still_goes_back_after_two_shorts(fresh_store, monkeypatch):
    K.before(); new_maker(monkeypatch); n = len(K.cards()); frozen(101, 1); RK.run(T0 + 2 * D); assert core.S("FAL_HERO_MODEL") == "m/b"      # one can be chance
    frozen(102, 3); [RK.run(T0 + (4 + i) * D) for i in range(3)]; assert core.S("FAL_HERO_MODEL") == MAKER and core.S("PRICE_KLING_USD", float) == CL.usd(CL.row(MAKER), CL.SCENE_S) and not STW.usable("m/b") and len(K.cards()) == n + 1


def test_a_maker_beside_which_shorts_stood_still_before_is_not_blamed(fresh_store, monkeypatch):
    K.before(); [frozen(50 + i, -1 - i) for i in range(3)]; new_maker(monkeypatch); frozen(101, 1); frozen(102, 3); RK.run(T0 + 4 * D); assert core.S("FAL_HERO_MODEL") == "m/b"


def test_the_topic_of_a_short_that_stood_still_is_made_again_by_the_old_maker(road, monkeypatch):
    new_maker(monkeypatch); sid = frozen(101, 1); core.store().update("Specials", "id", sid, {"premise": "What if the sea froze tonight?", "format": "S1"}); run(3)
    assert road[0]["premise"] == "What if the sea froze tonight?" and road[0]["hero"] == MAKER


# ---- 7. a new version of the voice that says the numbers wrongly
@pytest.fixture
def fal(fresh_store, monkeypatch):
    from whatifs import scout as SC
    live = {"ids": ["elevenlabs/tts/eleven-v4", "elevenlabs/tts/eleven-v5"]}; monkeypatch.setattr(SC, "fal_status", lambda ids: {i: "active" if i in live["ids"] else "missing" for i in ids}); monkeypatch.setattr(EL, "FAKE", False); monkeypatch.setattr(EL, "_LIVE", {}); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(SC, "_get", lambda *a, **k: {"models": [{"endpoint_id": i, "metadata": {"status": "active"}} for i in live.get("seen", live["ids"])]})
    core.set_setting("ELEVEN_PROVEN", json.dumps({"elevenlabs/tts/eleven-v5": {"ok": True, "on": "2026-12-20T00:00:00+00:00", "why": ""}})); return live      # MOVED at the join of 23 Dec 2026: its one test line passed (FOREVER 3: tests/test_forever_voice.py) - these tests ask what comes after it
def voice(): EL._LIVE.clear(); return EL.model_id("v4")


def test_a_newer_voice_never_speaks_by_itself_while_the_one_in_use_is_there(fal):
    """No code can hear whether a new voice says "1,400" rightly, and a wrong word in the voice is in every Short: his ear takes it, as Google's voice (drift.mechanical_only)."""
    assert [voice() for _ in range(3)] == [EL.TTS["v4"]] * 3; c, = K.cards(); assert c["kind"] == "model_new" and "eleven-v5" in c["text"] and K.changes() == []
    NT.answer(c["id"], json.loads(c["buttons"])[1][1]); assert voice() == EL.TTS["v4"] and len(K.cards()) == 1                    # he kept the one in use: never asked again about this one


def test_a_voice_without_its_test_line_is_no_card_and_never_speaks(fal):
    """The join of 23 Dec 2026: before its one test line passed he is not asked, and with the one in use gone it does not speak either (the Short waits: eleven.prove_new, before its script)."""
    core.set_setting("ELEVEN_PROVEN", ""); assert voice() == EL.TTS["v4"] and K.cards() == []; fal["ids"] = ["elevenlabs/tts/eleven-v5"]; assert voice() == EL.TTS["v4"] and K.changes() == []


def test_his_tap_takes_it_and_it_goes_back_when_its_shorts_are_refused(fal, monkeypatch):
    K.before(); voice(); c, = K.cards(); monkeypatch.setattr(EL, "now_utc", lambda: T0); NT.answer(c["id"], json.loads(c["buttons"])[0][1]); assert voice() == "elevenlabs/tts/eleven-v5"
    r, = K.changes("eleven_v4"); assert (r["from"], r["to"], r["kind"]) == (EL.TTS["v4"], "elevenlabs/tts/eleven-v5", "switch"); n = len(K.cards())
    K.after("00000"); [RK.run(T0 + (10 + i) * D) for i in range(3)]; assert voice() == EL.TTS["v4"] and len(K.cards()) == n + 1 and K.changes("eleven_v4")[0]["state"] == "went back"


def test_a_voice_the_maker_took_away_is_followed_at_once_and_stands_in_the_book(fal):
    fal["ids"] = ["elevenlabs/tts/eleven-v5"]; assert voice() == "elevenlabs/tts/eleven-v5" == voice(); r, = K.changes("eleven_v4"); assert "no longer" in r["why"] and not CH.can_go_back(r) and CH.name("eleven_v4") == "The voice of the Shorts"


def test_an_older_voice_is_never_offered_as_a_newer_one(fal):
    """fal's listing is read by the page: the one in use can be missing on it and still be there."""
    EL.use("v4", "elevenlabs/tts/eleven-v5"); fal["seen"] = ["elevenlabs/tts/eleven-v4"]; assert voice() == "elevenlabs/tts/eleven-v5" and K.cards() == [] and K.changes() == []


def test_a_refused_topic_is_not_said_to_have_the_old_voice(fal, road, monkeypatch):
    """The second try is for writers and the makers of pictures and clips: a Short is not marked as made with the old voice when the new one speaks it."""
    K.before(); monkeypatch.setattr(EL, "now_utc", lambda: T0); EL.take("v4", "elevenlabs/tts/eleven-v5", "his tap"); refused(); assert CH.second_try(T0 + 3 * D) == {}


# ---- 8. a package whose new version changes the picture size
def test_a_package_that_changes_the_picture_size_turns_the_trial_red_and_is_never_offered(tmp_path, monkeypatch):
    import cv2, yaml
    from tests import test_safechange_parts as PARTS
    real = cv2.resize; monkeypatch.setattr(cv2, "resize", lambda a, size, **k: real(a, (size[0], size[1] - 2), **k)); assert PARTS.pictures(str(tmp_path))
    jobs = yaml.safe_load(open(".github/workflows/newest.yml", encoding="utf-8"))["jobs"]; assert any("tests/test_safechange_parts.py" in str(s.get("run")) for s in jobs["try"]["steps"]) and jobs["offer"]["needs"] == "try"
