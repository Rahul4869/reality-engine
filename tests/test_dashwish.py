"""JOB 77 part 3: what the card of silence tells him to do says the dashboard, never WhatsApp; and his wish, typed in his own words on the dashboard, goes all the way to the card that asks for his Merge.
Fakes only: the weigher and the chat are stand-ins, GitHub is the offline dispatch. Nothing but whatifs/silence.py is changed for it."""
import ast, inspect, json
import pytest
from whatifs import builds as BD, core, dash as DS, models as M, notify as NT, silence as SIL, wa as WA

WISH = "Make the voice of the Shorts a little slower and keep a switch to turn it off"


def _do_texts():
    """Every text of STOPS and of _doors that tells him what to do (the second half of each pair), read from the code itself."""
    out = [do for _why, do in SIL.STOPS.values()]
    tree = ast.parse(inspect.getsource(SIL._doors)); ns = {"MEND": SIL.MEND, "STOPS": SIL.STOPS}
    for node in ast.walk(tree):
        if isinstance(node, ast.Yield) and node.value is not None:
            v = node.value
            if isinstance(v, ast.Tuple): out.append(eval(compile(ast.Expression(v.elts[1]), "<do>", "eval"), ns))      # the code's own expression of the text, with MEND and STOPS
            else: out.append(eval(compile(ast.Expression(v), "<do>", "eval"), ns)[1])
    return out


def test_every_text_that_tells_him_what_to_do_says_the_dashboard_and_never_whatsapp():
    texts = _do_texts(); assert len(texts) >= len(SIL.STOPS) + 15                                                   # every pair was read, none was missed
    assert "dashboard" in SIL.MEND and "Build it" in SIL.MEND
    for t in texts:
        assert "whatsapp" not in t.lower(), t
        assert "panel" not in t.lower(), t                                                                          # "your panel" is a word he does not use: the screen is his dashboard
    assert sum("dashboard" in t for t in texts) >= 10


@pytest.fixture
def stand_ins(monkeypatch, setting):
    """The weigher of his input (role owner_desk) and the chat (owner_chat) as stand-ins; every start of a build is written down."""
    asked, built = [], []
    def ask(role, system, prompt, **k):
        asked.append(role)
        if role == "owner_desk":
            words = prompt.rsplit("OWNER INPUT:", 1)[-1].strip()
            return {"kind": "question" if words.endswith("?") else "change_request", "restated": words[:200], "department": "none", "raises_breakout": False, "needs_code": True, "new_arm": False, "clashes": "none", "order": True}
        if role.startswith("owner_chat"): return f"Yes, that can be built.\nSPEC: {WISH}\nKIND: feature"
        raise AssertionError(f"no other model is asked: {role}")
    monkeypatch.setattr(M, "ask", ask); real = BD.dispatch
    monkeypatch.setattr(BD, "dispatch", lambda wf, inputs, ref="main": (built.append((wf, dict(inputs))), real(wf, inputs, ref))[1])
    setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE"); setting("OWNER_READBACK_ON", "TRUE")      # as they ship (core.DEFAULTS): the older tests run without the desk (tests/conftest.py)
    return asked, built


def _ideas(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "idea" and r.get("status") in ("OPEN", "QUEUED")]


def test_his_wish_from_the_dashboard_reaches_the_card_that_asks_for_his_merge(stand_ins):
    asked, built = stand_ins
    ok, note = DS._input({"text": WISH, "card": ""}, "dashwish1"); assert ok and "input" in note                    # the page's box (dash._input)
    card, = _ideas(); btns = json.loads(card["buttons"]); assert ["Build it", "BUILD"] in btns and WISH in card["text"]      # the idea card with Build it, his words on it
    ok, said = DS.route(f"ACT|{card['id']}|{btns.index(['Build it', 'BUILD'])}"); assert ok and said == "build started"       # his tap on the dashboard: notify.answer -> the build
    (wf, inputs), = built; assert wf == "claude-build.yml" and inputs["spec"] == WISH and inputs["kind"] == "feature"     # what is built is the very words he typed
    BD.build_ready("41", inputs["kind"], "claude/build-41")                                                             # claude-build.yml, once its pull request exists
    merge, = [r for r in NT.open_rows() if r.get("kind") == "build_ready"]; assert ["Merge", "MERGE #41"] in json.loads(merge["buttons"]) and "Merge" in merge["text"]
    assert "owner_desk" in asked


def test_the_road_breaks_where_a_wish_is_asked_as_a_question_on_the_dashboard(stand_ins):
    """A KNOWN BREAK, written as a strict xfail is (the proof's serial runner takes no xfail mark: tests/test_v12_floor.py): it passes while the road breaks and turns red the day it is
    mended. Where: whatifs/touches.py:85 (and whatifs/org/desk.py:523 with the read-back off) - a wish typed as a question on the dashboard is answered by wa.chat, but only its reply [0]
    is kept; the SPEC line it returns is dropped, so the idea card with Build it (wa.py:552 to :566) is never made from the dashboard."""
    asked, _built = stand_ins
    DS._input({"text": WISH + "?", "card": ""}, "dashwish2"); assert "owner_chat" in asked                          # the chat (wa.chat) answered it, with a SPEC line
    assert _ideas() == [], "mended: a wish asked as a question now gets its Build it card - turn this test into the green one"
