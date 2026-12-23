"""FELTK, OFF (23 Dec 2026): every cell of the felt form ships FALSE, and then the other forms are written, asked, counted and bought exactly as if this part were not in the tree: the same words to the same
models in the same order, the same cost lines, the same orders to the sellers. `python -m tests.test_feltk_off <file>` writes the record of its tree, to lay beside another tree's. No key, no network, no money."""
import json, os
import pytest
from whatifs import core, costguard as CG, models as M, sellers as SL, shorts2 as SH
from tests.test_s1d_clips import _d_run

MOON = "What if the Moon came twice as close tonight?"
CELLS = ("FELT_FREE_PICTURES_ON", "FELT_TRIES_ON", "FELT_STATES_ON", "FELT_EYE_ON", "FELT_REFUSE_ON", "FELT_BREATH_ON", "FELT_LENGTH_HOLDS")
FORMS = ("A", "B", "C", "D", "S1")


def _record(monkeypatch, tmp_path, setting):
    """What leaves the code while a Short of every form is written and one of form D is made whole: [who, words], and the cost lines of each form."""
    seen = []; note = lambda *a: seen.append(json.loads(json.dumps(a, default=str)))
    for fn in ("ask", "ask_vision", "ask_watch", "ask_video"):
        real = getattr(M, fn, None)
        if real is None: continue
        def took(*a, _r=real, _n=fn, **k): note(_n, [x if isinstance(x, (str, int, float, type(None))) else len(str(x)) for x in a], sorted((q, v) for q, v in k.items() if isinstance(v, (str, int, float, bool)))); return _r(*a, **k)
        for mod in list(__import__("sys").modules.values()):
            if getattr(mod, "__name__", "").startswith("whatifs.") and getattr(mod, fn, None) is real: monkeypatch.setattr(mod, fn, took)
    buy = SL.buy; monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: (note("buy", kind, text, os.path.basename(path)), buy(kind, text, ep, path, **k))[1])
    lines = {f: CG.lines("short", fmt=f) for f in FORMS}
    for f in FORMS: SH.write({"premise": MOON}, f, "question", f"SH{f}", [])
    _d_run(monkeypatch, tmp_path, setting); r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHOFF"); assert r and len(seen) > 20, r
    wash = lambda x: json.loads(json.dumps(x, default=str).replace(str(tmp_path), "TMP")); return {"calls": wash(seen), "lines": wash(lines)}


def test_the_cells_ship_off():
    for c in (*CELLS, "FELT_FORM_ON", "FELT_LONG_ON"): assert core.DEFAULTS[c][0] == "FALSE", c


def test_with_the_form_off_nothing_of_this_part_is_reached_and_its_cells_change_nothing(monkeypatch, tmp_path, setting):
    from whatifs import kinds as KIN, ordeal as ORD, takes as TK
    for c in CELLS: setting(c, "TRUE")
    no = lambda n: lambda *a, **k: pytest.fail(f"{n} was reached with the felt form off")
    for m, names in ((KIN, ("lib", "camera")), (ORD, ("asked", "plan", "body")), (TK, ("begin", "changes", "clips", "shot", "refuse"))):
        for n in names: assert hasattr(m, n), n; monkeypatch.setattr(m, n, no(f"{m.__name__}.{n}"))
    got = _record(monkeypatch, tmp_path, setting); assert not [l["key"] for ls in got["lines"].values() for l in ls if l["key"] in ("take_looks", "take_refusals", "felt_breath")]
    text = json.dumps(got["calls"]); assert "ONE ORDEAL" not in text and "take_look" not in text and "take_refuse" not in text


if __name__ == "__main__":      # by hand: this tree's record, made as the test makes it
    import subprocess, sys
    src = "from tests.test_feltk_off import _record\nimport json\ndef test_write(monkeypatch, tmp_path, setting):\n    with open(%r, 'w', encoding='utf-8') as f: json.dump(_record(monkeypatch, tmp_path, setting), f, indent=1, sort_keys=True)\n" % os.path.abspath(sys.argv[1])
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_zz_record_by_hand.py")
    with open(p, "w", encoding="utf-8") as f: f.write(src)
    try: sys.exit(subprocess.call([sys.executable, "-m", "pytest", p, "-q", "-p", "no:cacheprovider"], cwd=os.path.dirname(os.path.dirname(p))))
    finally: os.remove(p)
