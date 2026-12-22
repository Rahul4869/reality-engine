"""The open rows, row 10b (23 Dec 2026): when the ear calls the VOICE a machine or flat, ONE new take with the next lasting voice is bought before any picture; the better by the same ear
goes on, and no Short is ever held for it. Offline: every take and every hearing is the test's own."""
import inspect
import pytest

from tests.test_rulings_22dec import _script
from whatifs import core, eleven as EL, shorts2 as SH, stranger as STRG
from whatifs.org import runner as ORG

def ans(person="yes", same="no", **k): return {"about": "Rain falls upward.", "understood_at_s": 2, "watch": 8, "voice": dict({"clear": "yes", "natural": "yes", "same_tone": same, "grabs": "yes", "hanging": "yes", "person": person, "fits": "yes", "why": "x"}, **k)}
OLD, PL = {"wav": "old.wav", "seconds": 45.0, "timeline": {"units": [{"text": "a", "start": 0.0, "end": 2.0}]}}, {"shots": [], "seconds": 45.0}


@pytest.fixture
def world(monkeypatch, setting, tmp_path):
    setting("SHORT_EAR_RETAKE_ON", core.DEFAULTS["SHORT_EAR_RETAKE_ON"][0]); setting("SHORT_VOICE_D", "voice_el_v4|Darian"); monkeypatch.setenv("FAL_KEY", "k")
    w = {"voices": [], "money": True, "clock": True, "ear": ans(), "gate": {"ok": True, "failed": []}, "heard": []}
    def voice(sc, ep, wd, sub="voice", who=""):
        if isinstance(w.get("boom"), Exception): raise w["boom"]
        w["voices"].append(who); return dict(OLD, wav=who + ".wav", seconds=44.0)
    monkeypatch.setattr(SH, "voice", voice); monkeypatch.setattr(SH, "_seat_gate", lambda sc, v, *a: (dict(PL, seconds=v["seconds"]), w["gate"])); monkeypatch.setattr(SH, "_late_goes_on", lambda sc, v, pl, g, *a: g)
    monkeypatch.setattr(ORG, "work", lambda d, t, ep, fn, **k: fn({})); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: w["heard"].append(round(est)) or (w["money"], "no money")); monkeypatch.setattr(SH, "_road_fits", lambda *a: w["clock"])
    monkeypatch.setattr(STRG, "hear", lambda wav, *a: w["heard"].append(wav) or (w["ear"] if "status" in (w["ear"] or {}) else {"status": "pass", "why": "", "answer": w["ear"]}))
    monkeypatch.setattr(SH, "_NEW_VOICE", set()); from whatifs import contract as CON; monkeypatch.setattr(CON, "run", lambda *a, **k: {"ok": True, "failed": [], "rows": []})
    def go(first):
        rec = {"stranger": STRG.record("", "ear", {"status": "pass", "why": "", "answer": first})}
        out = SH._ear_voice(_script(), OLD, PL, {"ok": True, "failed": []}, "SHEAR", "D", "if_flip", [], str(tmp_path), {"premise": "What if rain fell up?"}, False, rec); return out, rec
    w["go"] = go; return w


def test_a_voice_the_ear_likes_buys_nothing(world):
    (v, pl, g), rec = world["go"](ans()); assert v is OLD and not world["voices"] and not world["heard"]


@pytest.mark.parametrize("no", [dict(person="no"), dict(same="yes")])
def test_a_no_buys_one_take_of_the_next_voice_and_the_better_goes_on(world, no):
    (v, pl, g), rec = world["go"](ans(**no)); assert world["voices"] == ["Sawyer"] and v["wav"] == "Sawyer.wav" and pl["seconds"] == 44.0 and g["ok"]      # Darian speaks today; Sawyer is next in his order
    assert '"ear2"' in rec["stranger"] and '"ear"' in rec["stranger"]
    world["go"](ans(**no)); assert world["voices"] == ["Sawyer"]                                                                       # one new take a Short, never two


def test_the_first_take_goes_on_when_the_new_one_is_not_better_or_not_had(world, monkeypatch):
    for k, x in (("ear", ans(person="no")), ("ear", {"status": "unread", "why": "", "answer": None}), ("gate", {"ok": False, "failed": [("short_shape", "too long")]}), ("money", False), ("clock", False), ("boom", RuntimeError("the seller is down"))):
        monkeypatch.setattr(SH, "_NEW_VOICE", set()); was = world.get(k); world[k] = x; (v, pl, g), _r = world["go"](ans(person="no")); assert v is OLD and pl is PL and g["ok"], k; world[k] = was


def test_the_cell_off_and_another_seller_change_nothing(world, setting, monkeypatch):
    setting("SHORT_EAR_RETAKE_ON", "FALSE"); assert world["go"](ans(person="no"))[0][0] is OLD and not world["voices"]
    setting("SHORT_EAR_RETAKE_ON", "TRUE"); monkeypatch.delenv("FAL_KEY"); assert world["go"](ans(person="no"))[0][0] is OLD and not world["voices"]      # no key for those voices: nothing is bought


def test_the_step_stands_after_the_ear_and_before_any_picture():
    s = inspect.getsource(SH.run); assert s.index("= _ear(") < s.index("= _ear_voice(") < s.index("est2 = est_inr(fmt, pl)")


def test_the_voice_step_speaks_with_the_voice_it_is_told(monkeypatch):
    seen = []
    import whatifs.voice as VO
    def narrate(*a, **k): seen.append(EL._forced()); raise RuntimeError("stop")
    monkeypatch.setattr(VO, "narrate", narrate); from whatifs import topicgate as TPG; monkeypatch.setattr(TPG, "voice_guard", lambda *a: None); from whatifs import shortvoice as SV; monkeypatch.setattr(SV, "fmt_of", lambda *a, **k: "D")
    for who in ("Sawyer", ""):
        with pytest.raises(RuntimeError): SH.voice(dict(_script(), format="D"), "SHEAR2", "/tmp", who=who)
    assert seen[0][2] == "Sawyer" and seen[1][2] == EL.voice_name(core.S("SHORT_VOICE_D").split("|")[1])
