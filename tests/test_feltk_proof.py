"""FELTK 7 (23 Dec 2026): THE PROOF - one film of one ordeal, started by hand (calibrate.yml, mode felt_film), its takes laid out, kept privately, never published. Every machine is a stand-in, Rs 0."""
import json, os
import pytest, yaml
from whatifs import core, felt as FELT, feltproof as FP, governor as G, looks as LK, shorts2 as SH
from tests.feltk_standins import stand_in

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def _own_cells(monkeypatch):
    monkeypatch.setattr(core, "FORCED", {})      # what the proof switches on is its own process's: never this test session's


@pytest.fixture
def keys(monkeypatch):
    for k in FP.KEYS: monkeypatch.setenv(k, "x")


def _never(monkeypatch): monkeypatch.setattr(SH, "run", lambda *a, **k: pytest.fail("a film was begun"))


def test_without_the_two_keys_it_says_one_plain_sentence_and_nothing_is_begun(monkeypatch, tmp_path, capsys):
    stand_in(monkeypatch, str(tmp_path / "m")); _never(monkeypatch); monkeypatch.setenv("MODAL_TOKEN_ID", "x"); monkeypatch.delenv("MODAL_TOKEN_SECRET", raising=False)
    assert FP.main(["felt_film", "lake-ice"]) == 1; said = capsys.readouterr().out.strip().splitlines()[-1]; assert "MODAL_TOKEN_SECRET" in said and "MODAL_TOKEN_ID" not in said and "Nothing was made" in said and said.count(". ") <= 1, said


@pytest.mark.parametrize("case", ["topic", "parts", "month", "lock", "machines"])
def test_what_else_stops_it_before_a_word_is_paid(monkeypatch, tmp_path, capsys, keys, setting, case):
    import sys, whatifs
    if case != "parts": road, _p = stand_in(monkeypatch, str(tmp_path / "m"), **({"used": 24.0} if case == "month" else {}))
    else:
        for m in ("freemotion", "takepick"): monkeypatch.setitem(sys.modules, "whatifs." + m, None); monkeypatch.delattr(whatifs, m, raising=False)
    if case == "lock": setting("SCENE_FELT_OK", "FALSE")
    if case == "machines": monkeypatch.setattr(road, "on", lambda: False)
    _never(monkeypatch); assert FP.main(["felt_film", "nowhere" if case == "topic" else "lake-ice"]) == 1
    said = capsys.readouterr().out; assert {"topic": "is no topic of the proof", "parts": "are not in this tree", "month": "the month's stop", "lock": "SCENE_FELT_OK is not TRUE", "machines": "start this workflow with the mode felt_machines first"}[case] in said and "Nothing was made" in said, said


@pytest.mark.parametrize("ok", [True, False])
def test_the_machines_are_proven_by_a_mode_of_their_own_which_makes_no_film(monkeypatch, tmp_path, capsys, keys, setting, ok):
    """free_motion.yml is not on main, so no side branch can start it: the machines' own proof (freemotion.proof_felt, at most USD 0.95 of the free credit) is a mode of this workflow too. It needs no scene he felt."""
    road, _p = stand_in(monkeypatch, str(tmp_path / "m")); _never(monkeypatch); setting("SCENE_FELT_OK", "FALSE"); asked = []; road.proof_felt = lambda: asked.append(1) or ok
    assert FP.main(["felt_machines", "lake-ice"]) == (0 if ok else 1) and asked == [1]; out = capsys.readouterr().out; assert ("have passed" if ok else "have NOT passed") in out and "THE FILM" not in out, out
    monkeypatch.delenv("MODAL_TOKEN_ID"); assert FP.main(["felt_machines", "lake-ice"]) == 1 and asked == [1] and "MODAL_TOKEN_ID" in capsys.readouterr().out


def test_it_starts_one_film_of_the_topic_for_itself_alone_with_its_own_money_stop(monkeypatch, tmp_path, capsys, keys):
    stand_in(monkeypatch, str(tmp_path / "m")); got = {}
    def run(**k): got.update(k, cells={c: core.S(c) for c in FP.CELLS}, why=FELT.on("D")); return {"ok": False, "why": "a stand-in"}
    before = {c: core.settings().get(c) for c in FP.CELLS}; monkeypatch.setattr(SH, "run", run); assert FP.main(["felt_film", "lake-ice"]) == 1
    assert got["rehearse"]["premise"] == "What if you fell through lake ice?" and got["rehearse"]["origin"] == "proof" and "slate_id" not in got["rehearse"] and got["force"] is True and got["episode_id"].startswith("SHF")
    assert got["cells"] == FP.CELLS and got["why"] and FP.CELLS["FELT_LONG_ON"] == "FALSE" and {c: core.settings().get(c) for c in FP.CELLS} == before      # the Sheet's cells are not touched
    assert "a stand-in" in capsys.readouterr().out


def test_a_cell_is_forced_for_one_process_only_and_with_none_forced_every_cell_reads_as_before(monkeypatch, setting):
    setting("FELT_FORM_ON", "FALSE"); assert core.S("FELT_FORM_ON", bool) is False; core.FORCED["FELT_FORM_ON"] = "TRUE"; assert core.S("FELT_FORM_ON", bool) is True; core.FORCED.clear(); assert core.S("FELT_FORM_ON", bool) is False


def test_the_proofs_stop_counts_todays_tries_of_its_own_topic_and_not_the_trials(monkeypatch):
    st = core.store(); st.append("Specials", [{"ts": core.iso(), "id": "SHSLATE9", "kind": "short", "slate": "1-thundercloud", "premise": "What if you parachuted into a thundercloud?"}, {"ts": core.iso(), "id": "SHFNOW", "kind": "short", "premise": "What if you fell through lake ice?"},
                                              {"ts": "2026-01-02T03:04:05Z", "id": "SHFOLD", "kind": "short", "premise": "What if you fell through lake ice?"}])
    st.append("Cost_Log", [{"ts": core.iso(), "episode_id": i, "provider": "fal", "item": "x", "inr": inr, "basis": "metered"} for i, inr in (("SHSLATE9", 300), ("SHFNOW", 70), ("SHFOLD", 200))])
    a = G.trial_starts(); b = G.trial_starts(only=FP.today("What if you fell through lake ice?")); assert b - a == pytest.approx(300 - 70, abs=1)


def test_the_table_names_every_take_what_was_wrong_and_why_one_was_chosen(tmp_path, capsys):
    t = [{"shot": 1, "what": "clip", "take": 1, "file": "a.mp4", "ok": False, "why": ["still"], "used": False, "chosen": ""}, {"shot": 1, "what": "clip", "take": 2, "file": "b.mp4", "ok": True, "why": ["wrong_way"], "used": True, "chosen": "the first of 1 of 2 that pass"}]
    (tmp_path / "takes.json").write_text(json.dumps({"table": t, "raw": {"0": "b.mp4"}, "shots": [0, 1], "taken": 0, "why": "", "dropped": []})); FP.table(str(tmp_path)); out = capsys.readouterr().out
    assert "shot 1 | clip | take 1 | no | still" in out and "shot 1 | clip | take 2 | USED | wrong_way | the first of 1 of 2 that pass" in out and "used 1 of 2 clips" in out, out


def test_the_bill_says_what_was_cash_and_what_was_free(monkeypatch, tmp_path, capsys):
    road, _p = stand_in(monkeypatch, str(tmp_path / "m")); st = core.store()
    st.append("Cost_Log", [{"ts": core.iso(), "episode_id": "SHFB", "provider": p, "item": i, "inr": inr, "basis": "metered"} for p, i, inr in (("google", "gemini_tts", 12.5), ("anthropic", "text", 31.0), ("google", "vision", 2.0))])
    monkeypatch.setattr(FP.TK, "used", lambda ep: 2.75); FP.bill("SHFB"); out = capsys.readouterr().out
    assert "google: Rs 14.50" in out and "anthropic: Rs 31.00" in out and "USD 2.75" in out and "free credit" in out, out


def test_the_workflow_starts_it_by_hand_only_and_keeps_every_take_for_the_next_try():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8")); on = wf.get("on") or wf[True]; assert list(on) == ["workflow_dispatch"]
    i = on["workflow_dispatch"]["inputs"]; assert {"felt_film", "felt_machines"} <= set(i["mode"]["options"]) and i["mode"]["default"] == "door" and i["topic"]["default"] == "lake-ice" and i["topic"]["required"] is False
    j = wf["jobs"]["felt"]; assert j["if"] == "${{ startsWith(inputs.mode, 'felt') }}" and "!startsWith(inputs.mode, 'felt')" in wf["jobs"]["calibrate"]["if"] and j["timeout-minutes"] == 120 and wf["permissions"] == {"contents": "read"}
    for k in FP.KEYS + ("ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "SHEET_ID"): assert j["env"][k] == "${{ secrets." + k + " }}", k
    assert not any(k.startswith(("META", "WA_", "GH_MERGE")) for k in j["env"])                                         # it can post nowhere and tell nobody
    st = j["steps"]; run = next(s for s in st if "feltproof" in str(s.get("run"))); assert run["run"] == 'python -m whatifs.feltproof "$FELT_MODE" "$FELT_TOPIC"' and j["env"]["FELT_TOPIC"] == "${{ inputs.topic }}" and j["env"]["FELT_MODE"] == "${{ inputs.mode }}"
    from whatifs import freemotion as FM
    own = next(n for n, s in enumerate(st) if "modal-client" in str(s.get("run"))); assert f'"modal=={FM.CLIENT}"' in st[own]["run"] and own < st.index(run) and not st[own].get("continue-on-error")      # without its client the free road is shut and every clip would be bought
    up = st[-1]; assert up["if"] == "always()" and up["uses"].startswith("actions/upload-artifact@") and "takes" in up["with"]["path"] and "takes.json" in up["with"]["path"] and ".mp4" not in up["with"]["path"].replace("takes/", "").replace("out/free_motion/", "") and up["with"]["retention-days"] >= 14
    assert j["env"]["WI_WORK"] in up["with"]["path"] and "out/free_motion/" in up["with"]["path"]


def test_the_topics_are_premises_alone():
    ts = FP.topics(); assert ts[0]["id"] == "lake-ice" and all(set(t) == {"id", "premise"} and t["premise"].startswith("What if ") and t["premise"].endswith("?") for t in ts)      # the pipeline writes the film: no line, no picture, no title is given


def test_a_whole_proof_offline_is_one_film_kept_privately_and_its_takes_table(monkeypatch, tmp_path, setting, capsys, keys):
    from tests.test_feltk_film import _as_it_runs
    ready = _as_it_runs(monkeypatch, tmp_path, setting); road = ready(); assert FP.main(["felt_film", "lake-ice"]) == 0
    out = capsys.readouterr().out; row = core.store().rows("Specials")[-1]; assert row["made"] and "take_look" in row["status"] and not row.get("yt_id") and row["premise"] == "What if you fell through lake ice?" and not str(row.get("slate") or "")
    assert out.count("| clip |") == 16 and "| USED |" in out and "THE BILL" in out and "Lake Ice" not in out.split("THE TAKES")[1], out[-1500:]
    assert [w for w, _j in road.asked] == ["pictures", "pictures", "pictures", "clips"]
    wd = os.path.join(core.WORK, row["id"]); assert os.path.isfile(os.path.join(wd, "takes", "breath.wav")) and not os.path.isfile(os.path.join(wd, "breath.wav")) and "its breath is kept beside the takes" in out      # bought once to be HEARD before a film is laid with it: this one has his heart alone
