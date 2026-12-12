"""PATCH2 - rows of NOTES/PATCH1/LIST.md that needed a run before they could be typed (NOTES/PATCH2/RUNS_PLAN.md): the caller readers (MED 4, MED 5), the
cards' seed at a catch-up that is not late (E6 vi), a Short adopted instead of uploaded twice (M7) and its lost upload's alarm.
Fake mode, no keys, no network."""
import datetime as dt
import pytest
from whatifs import core


# ------------------------------------------------------------------ MED 4, MED 5: reached by a caller, not named somewhere
def test_a_cell_named_in_a_list_and_a_function_named_in_a_string_reach_no_caller(tmp_path):
    from whatifs import truth as T
    from tests.test_v12_b0b import _tree
    cells = {"CALLED_ONE": ("1", "a note"), "KEYED_ONE": ("1", "a note"), "LISTED_ONE": ("1", "a note")}
    code = ('NAMES = ("LISTED_ONE",)\n'
            'def used(S, d): return S("CALLED_ONE"), d["KEYED_ONE"]\n'
            'X = used\n'
            'def told(): return 1\n'
            'HELP = "see told for the rest"\n')
    root = _tree(tmp_path, cells, code, tabs={"Used_Tab": ["a"]}); T.reset()
    assert T.unread_settings(root) == [] and T.unused(root)[1] == []                # the older readers pass all of it: every name stands in some text
    assert T.named_only(root) == (["LISTED_ONE"], ["whatifs/work.py:told"])        # a caller reaches neither
    assert T.caller_issues(root) == []                                              # a fixture tree has no baseline: never judged
    T.reset()

def test_the_caller_baselines_are_this_trees_measure_and_a_new_one_is_an_issue(monkeypatch):
    from whatifs import truth as T
    T.reset(); assert T.caller_issues() == []
    cells, fns = T.named_only()
    assert set(cells) == set(T.NAMED_ONLY_SETTINGS) and set(fns) == set(T.NAMED_ONLY_FUNCTIONS)
    assert len(cells) <= T.NAMED_ONLY_SETTINGS_MAX and len(fns) <= T.NAMED_ONLY_FUNCTIONS_MAX
    monkeypatch.setattr(T, "NAMED_ONLY_SETTINGS", dict(T.NAMED_ONLY_SETTINGS, GONE_CELL_P2=1)); T.reset()
    bad = T.caller_issues(); assert bad == ["whatifs/truth.py: NAMED_ONLY_SETTINGS lists GONE_CELL_P2, which a caller reaches now or which is gone - delete the entry",
                                             f"whatifs/truth.py: NAMED_ONLY_SETTINGS grew to {len(cells) + 1} (limit {T.NAMED_ONLY_SETTINGS_MAX}): the list may only shrink"], bad
    assert all(b in T.issues() for b in bad)                                        # Plan Guard and check docs_current run this list
    for name, found in (("NAMED_ONLY_SETTINGS", cells), ("NAMED_ONLY_FUNCTIONS", fns)):
        if not found: continue
        less = dict(getattr(T, name)); less.pop(found[0], None); monkeypatch.setattr(T, name, less); T.reset()
        assert any(b.startswith(found[0] + ": this ") and "no caller reaches it" in b for b in T.caller_issues()), name      # dropped from the list = a NEW one
        monkeypatch.undo(); T.reset()
    T.reset()

# ------------------------------------------------------------------ E6 (vi): the cards' seed, whatever the deploy order
def test_a_production_job_lays_the_cards_seed_when_the_daily_pass_is_not_late(monkeypatch, setting):
    from whatifs import cli
    from whatifs.org import learning as LRN, craftbook as CARDS
    setting("LEARN_LOOP_ON", "TRUE"); calls = []
    monkeypatch.setattr(LRN, "daily", lambda *a, **k: calls.append(1)); monkeypatch.setattr(cli, "librarian_round", lambda days=7: None)
    core.set_setting("LEARN_DAILY_AT", core.iso(core.now_utc() - dt.timedelta(hours=2)))      # the pass ran two hours ago, on code without the seed
    assert core.store().rows("Cards") == []
    cli.learning_catch_up()
    assert calls == [] and len(core.store().rows("Cards")) == len(CARDS.SEED) == 7      # the pass is not run again; the seed is laid
    cli.learning_catch_up(); assert len(core.store().rows("Cards")) == 7                # once
    setting("LEARN_LOOP_ON", "FALSE"); core.store().replace("Cards", []); cli.learning_catch_up()
    assert core.store().rows("Cards") == []                                              # the loop off: nothing is written

# ------------------------------------------------------------------ M7, the Short's half: adopted, never uploaded twice
def test_a_short_uploaded_without_a_record_is_adopted_and_never_uploaded_again(monkeypatch, setting):
    """The job is cut after YouTube took the Short and before its record is written (planted: the first write of the record's native_id raises). The next
    pass adopts the id the upload ledger holds: ONE upload in total, and the record and the Short's own row carry that id."""
    from tests import test_v12_release as TR
    from whatifs import release as REL
    setting("ANTI_MYTH_ON", "TRUE"); sid = "SHP2M7A"; n = TR._count(monkeypatch); cut = []; real = REL._save
    def save(s, platform, now, **kw):
        if platform == "youtube" and kw.get("native_id") and not cut: cut.append(kw["native_id"]); raise RuntimeError("planted: the job was cut before the record was written")
        return real(s, platform, now, **kw)
    monkeypatch.setattr(REL, "_save", save)
    TR._short(monkeypatch, setting, sid)
    assert len(cut) == 1 and n["youtube"] == 1 and not str(TR._recs(sid)["youtube"].get("native_id") or ""), (cut, n, TR._recs(sid))
    led = [r for r in core.store().rows("Upload_Hashes") if r.get("yt_id") == cut[0]]
    assert len(led) == 1 and led[0]["kind"] == "short" and led[0]["script_sha"] and not led[0]["public_at"], led
    REL.settle(TR.NOW + TR.H)
    assert n["youtube"] == 1, n                                                              # never a second copy
    assert TR._recs(sid)["youtube"]["native_id"] == cut[0] and TR._row(sid)["yt_id"] == cut[0]

# ------------------------------------------------------------------ M7 (the reader's finding): a Short's lost upload is checked first, and its alarm says so
def test_a_short_upload_lost_while_asking_is_asked_first_and_its_alarm_says_so(monkeypatch, tmp_path, setting):
    """Since the Short's release road asks `orphan(kind="short")` before any upload, the alarm of a Short whose session could not be asked says that the
    next run checks there first (it said "nothing here checks it first"), and that next look adopts the id the session holds - never a second start."""
    from tests.test_patch2_publish import _R
    import requests
    from whatifs import publish as PUB
    setting("ANTI_MYTH_ON", "TRUE"); monkeypatch.setitem(core.JOB, "episode", "SHP2M7B")
    S1 = PUB.UP + "videos?uploadType=resumable&upload_id=short1"
    v = tmp_path / "s.mp4"; v.write_bytes(b"short-bytes"); starts, answers = [], ["lost", "lost"]
    def post(url, **k): starts.append(url); return _R(200, {}, {"Location": S1})
    def put(url, headers=None, **k):
        if str((headers or {}).get("Content-Range", "")).startswith("bytes */"):
            a = answers.pop(0)
            if a == "lost": raise requests.ConnectionError("planted: the question was lost")
            return _R(200, {"id": "VIDSHORTP2"})
        return _R(500, {"error": {"code": 500, "message": "backendError"}})
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    monkeypatch.setattr(PUB.requests, "post", post); monkeypatch.setattr(PUB.requests, "put", put); monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="could not be asked"):
        PUB.yt_upload(str(v), "t", "d", [], short=True, verify=False, hd_gate=False, script_sha="s-short")
    led = [(r["yt_id"], r["kind"], r["script_sha"]) for r in core.store().rows("Upload_Hashes")]
    assert led == [(f"upload_unknown 11 {S1}", "short", "s-short")], led
    al = [x for x in core.store().rows("Owner_Actions") if x.get("dedupe_key") == "upunknown|SHP2M7B"]
    assert len(al) == 1 and al[0]["text"].endswith("Nothing is uploaded again until YouTube has been looked at - the next run checks there first."), al
    answers.append("done")
    assert PUB.orphan("s-short", kind="short") == "VIDSHORTP2" and len(starts) == 1          # the Short's next look adopts the id: no second start
