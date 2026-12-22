"""G2 step 4 (22 Dec 2026): the logs of this repository's runs are public while it is. A Short's job printed the title, the premise and every line of a Short that is
not out yet; the kit jobs printed the Drive ids of his private files. No keys, no network."""
import json, sys
import pytest
from whatifs import cli, core

SCRIPT = ["Your kitchen floor turns to thin glass at noon.", "You see forty rooms of strangers under your bare feet.", "One heavy step and the first crack runs to the stove."]
TITLE, PREMISE = "What If Your Kitchen Floor Was Glass?", "The kitchen floor of a tall block turns to glass at noon"
SC = {"title": TITLE, "beats": [{"line": l, "picture": f"a bare foot over a pane, number {i} of three"} for i, l in enumerate(SCRIPT)]}
FID = "1AbCdEfGhIjKlMnOpQrStUvWxYz_-0123"          # the shape of a Drive id; no file of anyone's


def _said(out): return [w for w in SCRIPT + [TITLE, PREMISE, "forty rooms of strangers", "turns to thin glass"] if w in out]


def _run_log(): core.flush_log(); return " ".join(str(r.get("message")) for r in core.store().rows("Run_Log"))


@pytest.mark.parametrize("trial", [[], ["--rehearse"]], ids=["the cadence", "the trial Short"])
def test_a_shorts_job_prints_no_word_of_a_short_that_is_not_out(monkeypatch, capsys, setting, trial):
    """The result line of `cli special --kind short`, the trial's too (run 51131872007 printed a whole one): what became of it, never what it says. RED: title, premise, script, line map and the stranger's answer were in it."""
    from whatifs import judgejob as JJ, shorts2 as SH
    rec = {"id": "SHG41", "kind": "short", "format": "D", "ok": True, "made": "2026-12-22T10:00:00Z", "status": "AWAITING_APPROVAL", "title": TITLE, "premise": PREMISE, "script": "\n".join(SCRIPT),
           "line_map": json.dumps([[0.2, 2.1, 0, "clip", False, SCRIPT[0][:40]]]), "stranger": json.dumps({"ear": {"line": f'A stranger who heard only the voice: "{PREMISE}"'}}), "checks": "pass", "sec": 28.1}
    monkeypatch.setattr(SH, "run", lambda **k: dict(rec)); monkeypatch.setattr(JJ, "here", lambda *a: {}); setting("PAUSED", "TRUE" if trial else "FALSE")      # the trial is made in a pause alone
    monkeypatch.setattr(sys, "argv", ["cli", "special", "--kind", "short"] + trial); cli.main(); out = capsys.readouterr().out
    assert _said(out) == [] and "SHG41" in out, out
    got = json.loads(out.strip().splitlines()[-1]); assert {k: got[k] for k in ("id", "ok", "format", "status", "checks", "sec")} == {k: rec[k] for k in ("id", "ok", "format", "status", "checks", "sec")}


def test_a_held_short_says_which_check_and_not_its_premise(monkeypatch, capsys):
    from whatifs import judgejob as JJ, shorts2 as SH
    monkeypatch.setattr(SH, "run", lambda **k: {"ok": False, "held": True, "id": "SHG42", "kind": "short", "format": "D", "failed": ["short_open"], "premise": PREMISE}); monkeypatch.setattr(JJ, "here", lambda *a: {})
    monkeypatch.setattr(sys, "argv", ["cli", "special", "--kind", "short"]); cli.main(); out = capsys.readouterr().out
    assert _said(out) == [] and "short_open" in out and "SHG42" in out, out


def test_a_log_line_that_quotes_the_short_is_whole_in_his_sheet_and_cut_in_public(capsys):
    core.quiet(SC, PREMISE)
    core.log(f"Short SHG43 (D) HELD at the short gate: short_open: '{SCRIPT[1]}' ends at 4.1 s", "WARN", "SHG43"); out = capsys.readouterr().out
    assert _said(out) == [] and out.startswith("[WARN]") and "HELD at the short gate: short_open: '" in out and "ends at 4.1 s" in out and "***" in out, out      # what happened stays readable
    assert SCRIPT[1] in _run_log()                                                                     # the one place where he can act on it keeps every word


@pytest.mark.parametrize("line", ["Short SHG44: contract short: 7/7 pass", "tick: nothing to start", "the month's money refused it (Rs 55; over the cap)", "Shorts: paused (the kitchen is glass)"])
def test_a_line_that_says_nothing_of_the_short_is_printed_as_it_was(line, capsys):
    core.quiet(SC, PREMISE); core.log(line); assert line in capsys.readouterr().out


def test_every_script_the_writer_returns_is_kept_quiet(monkeypatch, capsys):
    """Drafts, variants and rewrites too: they come in at one door (models.ask, role short_writer), so no road of shorts2 can forget to say so."""
    from whatifs import models as M, shorts2 as SH, fakes as F
    assert SH._quiet_reply in M.REPLY_TAPS
    M._rtap("short_writer", dict(SC)); core.log(f"a variant: {SCRIPT[2]}"); assert _said(capsys.readouterr().out) == []
    M._rtap("jury", {"why": "the calm lake at dawn was better than the other one"}); core.log("the calm lake at dawn was better"); assert "the calm lake at dawn" in capsys.readouterr().out      # no other role's


def test_the_topic_is_quiet_before_anything_is_written():
    """shorts2.run says it as soon as the topic is known (a kept draft of an earlier job too), before the first line about it can be printed."""
    import inspect
    from whatifs import shorts2 as SH
    src = inspect.getsource(SH.run); assert "quiet(topic, *[(wait or {}).get(k)" in src and src.index("quiet(topic, *[") < src.index('DOOR.may_start("short", now, form=fmt)')


def test_what_a_stranger_saw_is_for_his_sheet_only(monkeypatch, capsys):
    from whatifs import stranger as ST
    monkeypatch.setattr(ST, "_ask", lambda *a, **k: {"about": "Someone walks over a see-through floor high above the neighbours", "happens": ["the floor clears", "it cracks"], "understood_at_s": 2, "voice": {"clear": "yes", "fits": "yes"}, "watch": 8, "mismatch": [], "defects": []})
    ST._judge("short", "x.mp4", PREMISE, TITLE, "SHG45"); out = capsys.readouterr().out
    assert "see-through floor" not in out and "SHG45" in out and "stranger's eye" in out, out
    assert "see-through floor" in _run_log()


def test_what_the_first_picture_shows_is_for_his_sheet_only():
    import inspect
    from whatifs import beat
    line = [l for l in inspect.getsource(beat).splitlines() if "its first picture as a stranger sees it - " in l]
    assert len(line) == 1 and "public=" in inspect.getsource(beat).split("its first picture as a stranger sees it - ")[1].split("\n    return")[0]


def test_the_floor_kit_job_prints_no_drive_id(monkeypatch, tmp_path, capsys):
    from whatifs import publish as PUB, release as REL
    from whatifs.org import floor as FL
    clip = tmp_path / "v.mp4"; clip.write_bytes(b"film")
    monkeypatch.setattr(FL, "view", lambda *a, **k: {"clip": str(clip)}); monkeypatch.setattr(FL, "watch_s", lambda p: 60.0); monkeypatch.setattr(FL, "seconds_of", lambda p: 60.0)
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: (FID, ""))
    sha = FL.make_kit(str(clip)); out = capsys.readouterr().out
    assert FID not in out and sha in out and "floor kit filed" in out, out                              # the hash is no address
    assert json.loads(core.S("VIEW_FLOOR_CANARY"))["file"] == FID and FID in _run_log()                # the id is where the next step reads it


def test_the_look_kit_job_prints_no_drive_id(monkeypatch, tmp_path, capsys):
    from PIL import Image
    from whatifs import publish as PUB
    from whatifs.org import look as LK
    p = tmp_path / "r.jpg"; Image.new("RGB", (400, 300), (90, 120, 60)).save(p); monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: (FID, ""))
    got = LK.make_kit([(str(p), "ref-one", [LK.RUBRIC[0][0]])]); out = capsys.readouterr().out
    assert FID not in out and "look kit filed: ref-one" in out and got[0]["sha"] in out, out
    assert json.loads(core.S("LOOK_REFS"))[0]["file"] == FID and FID in _run_log()


def test_the_words_cut_from_a_pictures_order_are_for_his_sheet_only(monkeypatch, capsys):
    """Log audit of 23 Dec 2026 (run 51131872007, line 541): a picture's words are the film's own, whoever wrote them - the script's writer or a look that had it drawn anew."""
    from whatifs import looks as LK, sellers as SL
    monkeypatch.setattr(LK, "_fit", lambda *a, **k: ("short", ["the stove slides over the edge of the pane"])); monkeypatch.setattr(SL, "buy", lambda *a, **k: "p.png")
    monkeypatch.setattr(LK, "shows_figure", lambda s: False); monkeypatch.setattr(LK, "plain_kind", lambda: LK.PLAIN_KINDS[0]); monkeypatch.setattr(LK, "words", lambda s: "a pane")
    LK.buyer({"picture": "a pane"}, "sheet.png")("a pane", "p.png", "SHG46"); out = capsys.readouterr().out
    assert "the stove slides" not in out and "SHG46" in out and "over the seller's" in out, out
    assert "the stove slides over the edge" in _run_log()
