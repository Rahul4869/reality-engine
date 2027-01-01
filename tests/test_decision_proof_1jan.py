"""tools/decision_proof.py: the small paid proof asks nobody unless told, never takes silence for an answer, keeps its own stop, and its rule stands as numbers."""
import json, types
import pytest
from tools import decision_proof as DP
from whatifs import core, governor as G


@pytest.fixture
def box(tmp_path, monkeypatch):
    cases = [{"pic": "a.jpg", "truth": t, "people": ["a tall man in a red coat"], "plan": [["Is the lamp lit?", "It burns.", "It is dark."]] if t == "real" else []} for t in ["good"] * 10 + ["real"] * 2 + ["built"] * 8]
    (tmp_path / "a.jpg").write_bytes(b"x"); (tmp_path / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
    monkeypatch.setenv("GEMINI_KEY", "not-a-key"); booked, sent = [], []
    monkeypatch.setattr(core, "cost", lambda item, prov, units, usd, ep=None, **k: booked.append((item, ep, usd, k.get("basis"))))
    def post(url, headers=None, json=None, timeout=0):
        n = len(sent); sent.append(json); truth = cases[n]["truth"]; yes = 0.99 if truth == "good" else 0.02
        ans = {k: {"type": "noul", "noul": 0.01 if k == "writing" else yes, "confidence": 0.99} for k in json["questions"]}
        r = box.say(n, ans); return types.SimpleNamespace(status_code=r[0], text="", json=lambda: r[1])
    box.say = lambda n, ans: (200, {"answers": ans, "usage": {"total_input_tokens": 2000}})
    import requests; monkeypatch.setattr(requests, "post", post)
    return types.SimpleNamespace(dir=str(tmp_path), sent=sent, booked=booked, set=lambda f: setattr(box, "say", f))


def test_the_dry_form_asks_nobody_and_says_the_most(box, capsys):
    assert DP.main([box.dir]) == 0 and not box.sent and not box.booked
    assert "10 good, 2 real, 8 built" in (t := capsys.readouterr().out) and "nobody was asked" in t and "a.jpg" not in t and "red coat" not in t


def test_a_right_eye_passes_and_every_request_is_booked_on_the_proof_alone(box, capsys):
    assert DP.main([box.dir, "--pay"]) == 0 and len(box.sent) == 20 and {b[1] for b in box.booked} == {"DECISION-PROOF"} and box.booked[0][2] == pytest.approx(2000 * 0.10 / 1e6)
    t = capsys.readouterr().out; assert "PASSED" in t and "a.jpg" not in t and "red coat" not in t


def test_one_real_fault_called_clean_fails_it(box, capsys):
    box.set(lambda n, ans: (200, {"answers": {k: dict(v, noul=0.01 if k == "writing" else 0.99) for k, v in ans.items()} if n == 10 else ans, "usage": {"total_input_tokens": 2000}}))
    assert DP.main([box.dir, "--pay"]) == 1 and "FAILED: real faults called clean 1 of 2" in capsys.readouterr().out


def test_silence_is_never_found_nor_clean(box, capsys):
    box.set(lambda n, ans: (500, {}) if n == 10 else (200, {"answers": ans, "usage": {"total_input_tokens": 2000}}))
    assert DP.main([box.dir, "--pay"]) == 1 and "NO VERDICT" in capsys.readouterr().out      # a real fault nobody answered for
    half = {"seen_0": {"noul": 0.99}}; box.sent.clear(); box.set(lambda n, ans: (200, {"answers": half if n < 3 else ans, "usage": {"total_input_tokens": 2000}}))
    assert DP.main([box.dir, "--pay"]) == 1 and "NO VERDICT" in capsys.readouterr().out


def test_its_own_stop_and_the_months_purse_hold(box, monkeypatch, capsys):
    monkeypatch.setattr(DP, "STOP_INR", 0.2); DP.main([box.dir, "--pay"]); n = len(box.sent)
    assert 0 < n < 20 and "its own stop" in capsys.readouterr().out
    monkeypatch.setattr(G, "fits", lambda inr: False)
    with pytest.raises(G.NoRoom): DP.main([box.dir, "--pay"])
    assert len(box.sent) == n
