"""v12 V4c step 4: THE SCRIPT DOCTOR - at most five single-line edits, refused when they add a fact, touch the first two spoken lines or grow a line; the doctored script
must pass what the original passed and win a blind pair in BOTH orders; the lane closes itself after too few wins in a credit line; every failure keeps the original;
every call is credit-only. Fake judges, planted Doctor rows, a fixed clock passed in (no wall clock, no unseeded randomness), no keys, no network."""
import json
import pytest
from whatifs import core, costguard as CG, models as M, doctor as DOC
from whatifs.org import exam as EX, finance as FIN
from tests.test_v12_v4c_2 import _open as _open2, NOW, LINE

SC = ("It began on a quiet morning.\nThe judge rubbed his eyes.\nA witness waited by the door.\nNothing about it was ordinary, not even the weather.\n"
      "The clerk filed the papers and left.")
OLD4 = "Nothing about it was ordinary, not even the weather."


def _open(setting, monkeypatch, lines=LINE):
    """The lanes open, the doctor on, its exam gate passed (the card's own exam is step 3's)."""
    _open2(setting, monkeypatch, lines=lines)
    setting("DOCTOR_ON", "TRUE"); setting("DOCTOR_SHARE_PCT", "100")
    monkeypatch.setattr(EX, "passes", lambda card, now=None: True)


def _edit(n, old, new): return {"line": n, "old": old, "new": new, "why": "w", "drive": "d"}


def _rows(k, wins, line="2026-12-31"):
    for i in range(k):
        core.store().append("Doctor", [{"id": f"E{i}", "episode": f"E{i}", "line": line, "edits_offered": 1, "edits_taken": 1, "refused": "[]",
                                        "won": "TRUE" if i < wins else "FALSE", "cost_inr": 1, "ts": "2026-12-05T00:00:00Z"}])


def _prefers_doctored(a, b, ep): return "first" if "truly" in a else "second"


def test_an_edit_that_adds_a_number_is_refused():
    """K1: a digit and a number word, one case each (a name too: it is a source)."""
    for new in (OLD4[:-1] + " for 40 years.", OLD4[:-1] + " for twenty years.", OLD4[:-1] + " said Hargrove."):
        out, taken, refused = DOC.apply(SC, [_edit(4, OLD4, new)])
        assert out == SC and taken == [] and len(refused) == 1 and "adds a number" in refused[0][1], (new, refused)
    out, taken, _ = DOC.apply(SC, [_edit(4, OLD4, OLD4[:-1] + ", truly.")])
    assert taken == [4] and out.split("\n")[3].endswith("truly.")


def test_the_first_two_lines_are_never_the_doctors():
    out, taken, refused = DOC.apply(SC, [_edit(1, "It began on a quiet morning.", "It began on a quiet day."), _edit(2, "The judge rubbed his eyes.", "The judge rubbed his face."),
                                         _edit(5, "The clerk filed the papers and left.", "The clerk filed the papers, left.")])
    assert taken == [5] and [r[0] for r in refused] == [1, 2] and out.split("\n")[:2] == SC.split("\n")[:2]


def test_an_edit_is_the_line_exactly_and_never_longer_than_the_limit():
    out, taken, refused = DOC.apply(SC, [_edit(4, "not that line", "x"), _edit(3, "A witness waited by the door.", "A witness waited by the door and said nothing at all today.")])
    assert taken == [] and out == SC and len(refused) == 2


def test_a_doctored_script_passes_what_the_original_passed(setting, monkeypatch):
    _open(setting, monkeypatch)
    core.store().append("Banned", [{"phrase": "delve"}])
    monkeypatch.setattr(DOC, "read", lambda script, playbook="", ep="": [_edit(4, OLD4, OLD4[:-1] + " to delve.")])
    monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: "first" if "delve" in a else "second")
    assert DOC.run(SC, "EP1", now=NOW) == SC
    rows = core.store().rows("Doctor"); assert len(rows) == 1 and rows[0]["won"] == "FALSE" and str(rows[0]["edits_taken"]) == "1"


def test_the_doctor_needs_both_orders(setting, monkeypatch):
    _open(setting, monkeypatch)
    new = OLD4[:-1] + ", truly."
    got = SC.replace(OLD4, new)
    monkeypatch.setattr(DOC, "_pair", _prefers_doctored)
    assert DOC.judge(SC, got)[0] is True
    monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: "second")                 # a judge that always says "the second": right in one order only
    assert DOC.judge(SC, got)[0] is False
    monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: "first")
    assert DOC.judge(SC, got)[0] is False


def test_the_doctor_closes_after_too_few_wins(setting, monkeypatch):
    _open(setting, monkeypatch)
    assert DOC.due("EPX", NOW) is True
    _rows(8, 2)
    assert DOC.due("EPX", NOW) is False and DOC.open_gate(NOW) is False
    _open(setting, monkeypatch, lines=[{"usd": 200, "from": "2026-12-01", "until": "2027-01-31"}])        # a NEW line: the old line's rows are not its rows
    assert DOC.due("EPX", NOW) is True


def test_no_doctor_without_the_wide_lane(setting, monkeypatch):
    _open(setting, monkeypatch); setting("CREDIT_TRUE_ZERO_OK", "FALSE"); FIN.forget()
    calls = []
    monkeypatch.setattr(DOC, "read", lambda *a, **k: calls.append(1) or [])
    assert DOC.run(SC, "EP2", now=NOW) == SC and calls == [] and core.store().rows("Doctor") == []


def test_the_doctor_is_no_line_of_a_video(setting, monkeypatch):
    _open(setting, monkeypatch)
    setting("DOCTOR_SHARE_PCT", "0"); a = CG.lines("long")
    setting("DOCTOR_SHARE_PCT", "100"); b = CG.lines("long")
    assert a == b


@pytest.mark.parametrize("name", ["due", "read", "apply", "judge"])
def test_a_failing_doctor_keeps_the_original(setting, monkeypatch, name):
    _open(setting, monkeypatch)
    monkeypatch.setattr(DOC, "read", lambda script, playbook="", ep="": [_edit(4, OLD4, OLD4[:-1] + ", truly.")])
    monkeypatch.setattr(DOC, "_pair", _prefers_doctored)
    def boom(*a, **k): raise RuntimeError("planted")
    monkeypatch.setattr(DOC, name, boom); logged = []
    monkeypatch.setattr(FIN, "log", lambda msg, lvl="INFO", *a, **k: logged.append((lvl, str(msg))))          # F1: a job that raises inside wide_run is logged once
    assert DOC.run(SC, "EP3", now=NOW) == SC
    if name != "due": assert len([1 for lv, m in logged if lv == "WARN" and "the wide lane doctor failed" in m]) == 1, logged


def test_every_doctor_call_is_credit_only(setting, monkeypatch):
    """The read and both judge calls carry an id that starts CRD; the checks asked no model."""
    _open(setting, monkeypatch)
    seen = []; real = M.ask
    def spy(role, system, prompt, *a, **k): seen.append((role, k.get("episode"))); return real(role, system, prompt, *a, **k)
    monkeypatch.setattr(M, "ask", spy)
    DOC.run(SC, "EP4", now=NOW)
    assert len(seen) == 3 and seen[0][0] == "doctor" and all(str(e).startswith(FIN.WIDE_PREFIX) for _, e in seen), seen
    seen.clear(); setting("CREDIT_TRUE_ZERO_OK", "FALSE"); FIN.forget()
    assert DOC.run(SC, "EP5", now=NOW) == SC and seen == []


def test_a_script_is_read_by_the_doctor_once(setting, monkeypatch):
    _open(setting, monkeypatch)
    calls = []
    monkeypatch.setattr(DOC, "read", lambda script, playbook="", ep="": calls.append(1) or [])
    DOC.run(SC, "EP6", now=NOW); DOC.run(SC, "EP6", now=NOW)
    assert len(calls) == 1 and len(core.store().rows("Doctor")) == 1
    DOC.run(SC, "", now=NOW); DOC.run(SC, "", now=NOW)                 # no episode id: the hash of the text is the id
    assert len(calls) == 2 and core.store().rows("Doctor")[-1]["id"] == DOC.ident(SC)


def test_the_wide_boost_is_the_cell_only_while_the_lanes_are_open(setting, monkeypatch):
    """RULINGS_V4c1 R2: the asserts step 2 typed ahead of their caller, moved here with boost_wide (doctor.due is its first caller)."""
    from tests.test_v12_v4c_2 import _open
    _open(setting, monkeypatch)
    assert FIN.boost_wide("DOCTOR_SHARE_PCT") == 100
    ended = [{"usd": 200, "from": "2026-10-01", "until": "2026-10-31"}]
    for key, bad in (("STRATEGY_ON", "FALSE"), ("CREDIT_WIDE_ON", "FALSE"), ("CLAUDE_CREDIT_LINES", json.dumps(ended)), ("CREDIT_TRUE_ZERO_OK", "FALSE")):
        _open(setting, monkeypatch); setting(key, bad); FIN.forget()
        assert not FIN.wide_open() and FIN.boost_wide("DOCTOR_SHARE_PCT") == 0, key


def test_the_doctors_pair_judge_is_the_examined_card(setting, monkeypatch):
    """RULINGS_U3l 1: `_pair` asks the exam card `long_script`'s own ask with its own judge, and the gate asks that card's exam."""
    _open(setting, monkeypatch)
    seen = []
    monkeypatch.setitem(EX.CARDS["long_script"], "ask", lambda a, b, ep, role: seen.append((a, b, ep, role)) or "second")
    assert DOC._pair("A", "B", "CRD-doctor-x") == "second"
    assert seen == [("A", "B", "CRD-doctor-x", "jury_claude")]
    asked = []
    monkeypatch.setattr(EX, "passes", lambda card, now=None: asked.append(card) or True)
    assert DOC.open_gate(NOW) is True and set(asked) == {"long_script"}          # a set: step 5 report (line_state -> _bought) asks the same card too


def test_the_long_script_card_reads_the_adopted_scripts(setting, monkeypatch):
    """RULINGS_U3l 1: the card's texts are the Script_Previews rows production USED, as the doctor reads them; a DRAFT row is not one."""
    from whatifs import preview as PV
    def row(d, status, text): return {"draft_id": d, "status": status, "room_json": PV._pack({"d": {}, "room": {"script": {"script": text}}})}
    core.store().append("Script_Previews", [row("DRAFT-1", "USED", "The adopted long script.\nIt has two lines."), row("DRAFT-2", "DRAFT", "A draft nobody adopted.")])
    assert EX._long_texts(core.store()) == ["The adopted long script.\nIt has two lines."]
    assert "long_script" in EX.CARDS and M.route(EX.CARDS["long_script"]["judge"])[0] in ("sonnet", "opus")          # a Claude chain


def test_a_doctored_script_keeps_its_speaker_labels(setting, monkeypatch):
    """RULINGS_U3l 3: a doctored script that drops speaker labels is refused before any pair call; one that keeps them goes on to the pair."""
    from whatifs import format_engine as FE
    _open(setting, monkeypatch); monkeypatch.setattr(FE, "mode", lambda: "reality_engine")
    orig = "DIRECTOR: The court is open.\nSKEPTIC: Is it, though?\nDIRECTOR: It is.\nSKEPTIC: Then proceed."
    calls = []
    monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: calls.append(1) or _prefers_doctored(a, b, ep))
    won, why = DOC.judge(orig, orig.replace("DIRECTOR: ", "").replace("SKEPTIC: Then", "Then"))
    assert won is False and "speaker label" in why and calls == []
    won, why = DOC.judge(orig, orig.replace("It is.", "It is, truly."))
    assert won is True and len(calls) == 2


def test_a_doctored_script_adds_no_show_tag_problem(setting, monkeypatch):
    """RULINGS_U3l 3: with the show on, an edit that malforms a METER tag adds a show-tag issue and is refused before any pair call."""
    from whatifs import room as ROOM
    _open(setting, monkeypatch); monkeypatch.setattr(ROOM, "SHOW_ON", lambda: True)
    orig = "[METER +1 vale] The scales tip.\nShe nods."
    calls = []
    monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: calls.append(1) or _prefers_doctored(a, b, ep))
    won, why = DOC.judge(orig, orig.replace("[METER +1 vale]", "[METER +1]"))
    assert won is False and "show-tag" in why and calls == []
    monkeypatch.setattr(ROOM, "SHOW_ON", lambda: False)                  # the show off: the tag is no business of the doctor's
    won, why = DOC.judge(orig, orig.replace("[METER +1 vale]", "[METER +1]"))
    assert len(calls) == 2


def test_the_doctors_think_cap_stays_inside_its_allowance(monkeypatch):
    """RULINGS_U3l 2: THINK_CAPS["doctor"] is an int and the worst read it allows (the answer 3000 + the cap, at Rs 1.97 per 1k tokens, the ~Rs 6.6 input, two ~Rs 9
    pair calls) stays inside DOCTOR_EST_INR; and `doctor.read` really asks for the 3000 answer tokens the sum is built on."""
    cap = json.loads(core.S("THINK_CAPS"))["doctor"]
    assert isinstance(cap, int) and not isinstance(cap, bool)
    assert (3000 + cap) * 1.97 / 1000 + 6.6 + 2 * 9 <= core.S("DOCTOR_EST_INR", float)
    seen = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, *a, **k: seen.append((role, k.get("max_tokens"))) or {"edits": []})
    assert DOC.read(SC, playbook="p", ep="EP-CAP") == [] and seen == [("doctor", 3000)]


def test_k1_has_no_hole_at_a_line_start():
    """F2: a number is a whole digit token; an all-caps name and a name that opens a line or follows a label are checked too; a plain sentence start is not a name."""
    for script, new in (("It was 1940 then.", "It was 40 then."), ("The agency spoke.", "NASA spoke."), ("The judge rubbed his eyes.", "Hargrove rubbed his eyes."),
                        ("HOST: He spoke. The room waited.", "HOST: Hargrove spoke.")):
        assert DOC._new_facts(new, script) is True, (script, new)
    assert DOC._new_facts("the case. it went on.", "The case went on.") is False
    assert DOC._new_facts("They drove with Kent.", "They drove to Kentucky.") is True          # RULINGS_U3ab NR2: a name is a whole word of the script, never a piece of one
    assert DOC._new_facts("Kent saw it.", "Kentucky was cold.") is True
    assert DOC._new_facts("They met Hargrove.", "Hargrove waited. They met him.") is False          # a name the script holds passes mid-line
    assert DOC._new_facts("HOST: They met Hargrove again.", "HOST: They met Hargrove.") is False
    assert DOC._new_facts("They saw Phone.", "They bought an iPhone.") is True          # a piece of a word is no name of the script
    out, taken, refused = DOC.apply(SC, [_edit(4, OLD4, "Hargrove kept the files.")])
    assert taken == [] and out == SC and "a name the script does not hold" in refused[0][1], refused


def test_the_doctors_switch_and_share_hold(setting, monkeypatch):
    """F7: DOCTOR_ON FALSE or a share of 0 -> the doctor never reads (no recorder call, no row); a share of 50 -> some ids, not all."""
    _open(setting, monkeypatch); calls = []
    monkeypatch.setattr(DOC, "read", lambda script, playbook="", ep="": calls.append(1) or [])
    setting("DOCTOR_ON", "FALSE")
    assert DOC.run(SC, "EP9", now=NOW) == SC and calls == [] and core.store().rows("Doctor") == []
    setting("DOCTOR_ON", "TRUE"); setting("DOCTOR_SHARE_PCT", "0")
    assert DOC.run(SC, "EP9", now=NOW) == SC and calls == [] and core.store().rows("Doctor") == []
    setting("DOCTOR_SHARE_PCT", "50"); monkeypatch.setattr(DOC, "open_gate", lambda now=None: True); FIN.forget()
    assert 0 < sum(1 for k in range(40) if DOC.due(f"EP{k}", NOW)) < 40


def test_the_doctor_reads_at_both_call_sites():
    """F8 (source pin): the doctor reads before the hook lab in the production stage and before the beats are stripped in the preview."""
    import inspect
    from whatifs import episode as EP, preview as PV
    s = inspect.getsource(EP._stage_plan)
    assert "if not took:" in s and "script = DOC.run(script, ep)" in s and s.index("script = DOC.run(script, ep)") < s.index("HOOKS.run_hooks(")
    p = inspect.getsource(PV.run)
    assert 'room["script"]["script"] = DOC.run(room["script"]["script"], draft)' in p and p.index('room["script"]["script"] = DOC.run(') < p.index("_strip_beats(")


def test_the_doctor_offers_at_most_its_cap(setting, monkeypatch):
    """F10: six valid edits on six lines past the first two spoken -> five are taken; a cap of 0 takes none."""
    line = "The clerk filed the papers and then he left the room quietly."
    script = "\n".join(["It began on a quiet morning.", "The judge rubbed his eyes."] + [line] * 6)
    edits = [_edit(k, line, line[:-1] + ", truly.") for k in range(3, 9)]
    out, taken, refused = DOC.apply(script, edits)
    assert len(taken) == 5, (taken, refused)
    setting("DOCTOR_EDITS_MAX", "0"); out, taken, _ = DOC.apply(script, edits); assert taken == [] and out == script


def test_an_error_is_not_a_loss(setting, monkeypatch):
    """RULINGS_U3ab NR1: a row whose read, apply or judge raised (or whose pair judge was mute) is read once but is no loss; judged losses still shut the gate."""
    _open(setting, monkeypatch); setting("CREDIT_WIDE_ON", "TRUE")
    monkeypatch.setattr(DOC, "iso", lambda *a, **k: "2026-12-11T06:00:00Z")
    def boom(*a, **k): raise ValueError("planted")
    monkeypatch.setattr(DOC, "read", boom)
    for k in range(8):
        setting("CREDIT_WIDE_FAILED", "{}")
        assert DOC.run(SC, f"EP{k}", now=NOW) == SC
    rows = core.store().rows("Doctor")
    assert len(rows) == 8 and all(DOC._errored(r) and r["won"] == "FALSE" for r in rows), rows
    assert DOC.open_gate(NOW) is True and DOC.due("EP0", NOW) is False
    assert "the doctor is shut" not in FIN._bought(NOW, LINE[0])
    monkeypatch.setattr(DOC, "read", lambda script, playbook="", ep="": [_edit(4, OLD4, OLD4[:-1] + ", truly.")])
    monkeypatch.setattr(DOC, "_pair", lambda a, b, ep: None); setting("CREDIT_WIDE_FAILED", "{}")
    assert DOC.run(SC, "EPM", now=NOW) == SC
    mute = [r for r in core.store().rows("Doctor") if r["id"] == "EPM"][0]
    assert json.loads(mute["refused"]) == [[None, "error: RuntimeError"]] and mute["won"] == "FALSE"
    core.store().replace("Doctor", [])
    _rows(8, 0)
    assert DOC.open_gate(NOW) is False
    assert "the doctor is shut: 0 of 8 won" in FIN._bought(NOW, LINE[0])
