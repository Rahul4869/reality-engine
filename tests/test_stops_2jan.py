"""2 Jan 2027, STOPS_3D: a good film or story is never thrown away for something small. One test a row. No key, no network."""
import datetime as dt, json
import pytest
from whatifs import badsecond as BS, comiccheck as CC, comicfilm as CF, comicidea as CI, comicwrite as CW, core, publicdoor as DOOR, storymix as MIX, storyrun as SR, telling as TL
from tests.test_comicwrite import spine as make_spine
from tests.test_k26_words import told
from tests.test_comiccheck import dir_, make, rec      # noqa: F401  (dir_ is a fixture)

NOW = dt.datetime(2026, 12, 30, 15, tzinfo=dt.timezone.utc)


def test_r2_a_kit_films_fault_says_its_second_and_a_hole_of_silence_is_filled(dir_):
    film = make(dir_ / "r2.mp4", af="volume=0:enable='between(t,20,24)'")
    found, _m = CC.code_faults(film, rec(drawer="kit3d"))
    silent = [m for f, m in found if "silent:" in f]
    assert silent and silent[0]["raise"] is True and "line" in silent[0], found
    assert CC._sec({"drawer": "kit3d"}, {"row": 3}, 4.04) == {"row": 3, "second": 4.0}
    assert CC._sec({"drawer": "stage"}, {"row": 3}, 4.0) == {"row": 3} and CC._sec({"drawer": "kit3d"}, None, 4.0) is None


def test_r19_a_loudness_fault_takes_no_other_faults_mend_away(monkeypatch):
    monkeypatch.setattr(CC, "_mark", lambda *a: None); monkeypatch.setattr(CC, "round_of", lambda row: 0)
    found = [("loudness: -19 LUFS", None), ("at 4 s: a broken hand", {"line": 1})]
    _s, ev = CC._ruled("F", {}, "fail", {"mend": [{"line": 1}]}, found, "")
    assert ev["final"] is False and ev["mend"] == [{"line": 1}]


def test_r20_a_small_fault_of_a_kit_shot_is_never_covered_in_2d_a_grave_one_still_is():
    assert not BS._kit_covers("at 4 s: the lamp post looks a little bent")
    assert BS._kit_covers("at 4 s: a leg is broken") and BS._kit_covers("at 4 s: black: the picture is black")


def _faults(what): return [(f"at 10 s: {what} (a look)", None)]


def test_r27_a_vanishing_the_story_orders_holds_nothing_when_nobody_answers(monkeypatch):
    asked = []
    monkeypatch.setattr(CC, "_second_look", lambda *a, **k: asked.append(a) or None)
    what = "a different man stands there and the bridge vanishes"
    assert CC.GRAVE.search(what)
    only = "the whole bridge vanishes"
    assert CC.sure("film", _faults(only), "F", 100.0, told=lambda t: "the bridge vanishes into the night") == []
    assert CC.sure("film", _faults(what), "F", 100.0, told=lambda t: "the bridge vanishes") == _faults(what), "a grave word beside it still holds"


def _sweep(monkeypatch, kind):
    lost, sent = [], []
    from whatifs import notify as NT
    monkeypatch.setattr(DOOR, "waiting", lambda now: [("F1", kind, "f.mp4")]); monkeypatch.setattr(DOOR, "judge_ready", lambda: (True, "")); monkeypatch.setattr(DOOR, "_judge", lambda: None)
    monkeypatch.setattr(DOOR, "_last_sweep", lambda now: 1.0); monkeypatch.setattr(DOOR, "_add_wait", lambda *a: 10 ** 9); monkeypatch.setattr(DOOR, "_lose", lambda *a: lost.append(a[0]))
    monkeypatch.setattr(DOOR, "_trial", lambda r: False); monkeypatch.setattr(NT, "send", lambda k, text, **kw: sent.append((k, kw.get("dedupe_key"))))
    core.store().ensure_tabs(); out = DOOR.sweep(NOW); return out, lost, sent


def test_r18_a_long_film_is_never_thrown_away_for_a_judge_that_gives_no_answer(monkeypatch):
    out, lost, sent = _sweep(monkeypatch, DOOR.SETFILM)
    assert lost == [] and out["lost"] == [] and sent == [("slot_skipped", "doorwait|F1")]


@pytest.mark.parametrize("why", ["its script: the strangers still do not tell the same story", "its script: the promise is too small"])
def test_r16_a_paper_ahead_that_was_not_written_gives_its_idea_back(monkeypatch, why):
    from whatifs import setplan as SPL, storyshort as ST
    from whatifs.org import finance as FIN
    core.store().ensure_tabs()
    SPL._row(CF.IDEA, "CI-r16", NOW, title="What If Sixteen?", json=SPL._js({"title": "What If Sixteen?", "wish": "w", "state": "taken"}))
    p = {"id": "SC16", "idea": "CI-r16", "title": "What If Sixteen?", "step": "ordered"}; CF._keep(p, NOW)
    monkeypatch.setattr(FIN, "wide_run", lambda *a, **k: ("ran", why))
    assert CF._go_on(p, NOW, lambda *a, **k: "") == why
    row = next(r for r in ST.rows(CF.IDEA) if r["id"] == "CI-r16"); paper = next(r for r in ST.rows(CF.PAPER) if r["id"] == "SC16")
    assert json.loads(row["json"])["state"] == "waiting" and str(paper["short_id"]).startswith("broken: ")


def _desk(monkeypatch, sec):
    from whatifs import notify as NT
    sent = []; monkeypatch.setattr(NT, "send", lambda k, text, **kw: sent.append(k))
    return {"id": "D1", "desk": True, "title": "T", "flags": {}}, {"seconds": sec, "lines": []}, sent


def test_r26_a_desk_film_a_little_short_goes_on_and_one_far_off_is_set_aside_never_a_wait(monkeypatch, tmp_path):
    p, v, sent = _desk(monkeypatch, 370.0)
    CF._length(p, v, str(tmp_path)); assert sent == ["plan_turn"] and p["far_off"] == 1
    p, v, sent = _desk(monkeypatch, 200.0)
    with pytest.raises(CF.DoorNo): CF._length(p, v, str(tmp_path))
    assert sent == ["slot_skipped"]


def test_r7_a_short_that_stands_still_is_a_note_and_goes_on(monkeypatch):
    from whatifs import filmjudge as FJ, storycam as CAM
    monkeypatch.setattr(FJ, "measures", lambda *a: {"length_s": 40.0, "cuts": 9, "median_shot_s": 3.0}); monkeypatch.setattr(FJ, "still_time", lambda *a: 99.0)
    monkeypatch.setattr(FJ, "held_gates", lambda m: []); monkeypatch.setattr(CAM, "stands", lambda *a: 99.0)
    bad, found = SR.seen({"path": "f.mp4"}, {}, "E7")
    assert bad == "" and "still 99" in found


def test_r23_a_title_with_a_fault_of_form_alone_after_the_one_new_title_stays(monkeypatch):
    later = [({"title": "old"}, ["x"])]
    def screen(got, theirs=(), recs=None, later=None, beside=()):
        later += [({"title": "a"}, ["it names no loss"]), ({"title": "b"}, ["too near a film we have made"])]; return [], []
    monkeypatch.setattr(CI, "screen", screen)
    out = CI.retitle(later, lambda *a, **k: json.dumps({"titles": ["a", "b"]}))
    assert [i["title"] for i in out] == ["a"]


def test_r17_a_reply_cut_off_at_the_token_limit_is_asked_once_more(tmp_path):
    from whatifs import models as M
    asked = []
    def ask(*a, **k):
        asked.append(1)
        if len(asked) == 1: raise M.Truncated("max tokens")
        return json.dumps({"ok": 1})
    purse = CW.Purse("R17", spent=lambda ep: 0.0, keep=0, stop=1e9)
    assert CW._ask_read(purse, ask, "words", "s", "p", lambda d: d) == {"ok": 1} and len(asked) == 2


def test_r24_a_plot_with_one_named_person_is_told_and_one_with_none_is_not():
    d = make_spine(); d["people"] = [{"name": "Nora"}]
    assert CW.read_plot(d)["people"]
    d = make_spine(); d["people"] = []
    with pytest.raises(ValueError, match="0 people"): CW.read_plot(d)


def test_r13_a_telling_still_too_short_after_the_longer_one_gets_one_ask_that_adds(tmp_path, setting):
    asks, text = told(tmp_path, setting, 900, 1200, 1500)
    assert len(asks) == 3 and "Keep every word" in asks[2] and len(text.split()) == 1500


def test_r14_a_telling_still_past_the_longest_voice_gets_one_ask_that_cuts(tmp_path, setting):
    asks, text = told(tmp_path, setting, 2400, 2400, 1500)
    assert len(text.split()) == 1500 and "leave out one or two whole deeds" in asks[-1]


def test_r12_the_sentence_the_word_net_found_is_told_anew_alone(tmp_path, setting):
    setting("TELLING_ON", "TRUE"); bad = "Then the child will die in the fire."
    assert TL._hard(bad)
    body = " ".join(["He goes on."] * 220)
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step="", **kw):
        if step == "telling": return json.dumps({"telling": f"{body} {bad} {body}"})
        if step == "telling_mend" and "ONE sentence" in prompt: return json.dumps({"old": bad, "new": "Then the small one will wait by the fire."})
        if step == "telling_mend": return json.dumps({"old": "", "new": ""})
        return json.dumps({"stop": "", "why": "", "know": "", "clear": True, "stay": True})
    purse = CW.Purse("R12", spent=lambda ep: 0.0, keep=0, stop=1e9); book = CW.Book("R12", str(tmp_path / "r12"))
    text = TL.tell({"title": "Title One", "wish": "one", "rule": "one"}, {}, purse, ask, book)
    assert "wait by the fire" in text and not TL._hard(text)


def test_r15_a_finished_story_is_not_lost_because_dividing_it_cannot_be_read(tmp_path, monkeypatch):
    from whatifs import linecut as LC
    monkeypatch.setattr(LC, "paper", lambda *a: None)
    def no(*a, **k): raise CW.Held("words: the reply could not be read twice")
    monkeypatch.setattr(CW, "ask_read", no)
    purse = CW.Purse("R15", spent=lambda ep: 0.0, keep=0, stop=1e9); book = CW.Book("R15", str(tmp_path / "r15"))
    lines, _ch = TL.paper("He opens the door. The sea is gone.", {}, purse, lambda *a, **k: "", book)
    assert " ".join(l["say"] for l in lines).split() == "He opens the door. The sea is gone.".split()


def test_orders_say_the_word_nets_rules_and_the_length_complaint_names_the_orders_numbers():
    for order in (TL.TELL, CI._IDEA_SYSTEM_NEW): assert "child" in order and "die" in order and "I dare you" in order
    assert "never only a word like something" in CI._IDEA_SYSTEM_NEW and "its last sentence is no question" in MIX.ASK
    assert "tell it in 1000 to 1200 words" in TL._bad("He goes on. " * 900, (1000, 1200))
