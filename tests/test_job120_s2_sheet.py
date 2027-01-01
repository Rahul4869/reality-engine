"""Job 120 seam 5: a flowing sheet painted or ordered on the version before goes on under the new code. Its order now ends on "no drawn movement lines" (laid 1 Jan 2027); the words said to the painter
change, the sheet is the same sheet: it is fetched under the name it was kept by, never bought again (as job 117 did for the stain rule)."""
import hashlib, re

import pytest

from whatifs import firsttry as FT, flowplan as FP, paintbuy as PB


def sheet():
    return {"id": "flow_01", "kind": "place", "moment": True, "flow": "wide", "of": "a quiet street", "layout": "grid", "ground": "none", "look": FP.LOOK, "beings": ["Tom"],
            "people": [{"name": "Tom", "called": "the man in the red coat", "clothes": "a red coat", "look": "a tall man"}], "fields": [{"name": f"flow_{k}", "text": f"A man waves from corner number {k}."} for k in range(1, 5)]}


@pytest.fixture
def street(monkeypatch, tmp_path, setting):
    from PIL import Image
    from whatifs import sellers as SL, skins as SKN
    setting("PAINT_FINE_ON", "FALSE"); sent, store = [], {}
    def paint(kind, text, ep, path, refs=(), **k): sent.append(text); Image.new("RGB", (64, 64)).save(path); return path
    def fetch(name, path):
        if name not in store: return False
        with open(path, "wb") as f: f.write(store[name])
        return True
    monkeypatch.setattr(SL, "buy", paint); monkeypatch.setattr(SKN, "_fetch", fetch); monkeypatch.setattr(SKN, "_keep", lambda *a: None)
    monkeypatch.setattr(PB, "_old_paid", lambda *a: False); monkeypatch.setattr(PB, "_unfit", lambda *a: "")
    sh = sheet(); sh["text"] = FP.order(sh, [])      # the order as the new code words it
    was = sh["text"].replace(FP.NONE, "No text, no letters, no frame, no logo.")      # the same order as the version before worded it
    assert was != sh["text"]
    old = PB.kept_name("SCSTREET", "flow_01", hashlib.md5(re.sub(rf"\n{re.escape(FT.SEE)}[^\n]*", "", was).strip().encode("utf-8")).hexdigest()[:8])
    p = {"id": "SCSTREET", "title": "t"}
    go = lambda: PB.buy_sheet(p, sh, wd=str(tmp_path), skip_pays=True, paper=p)
    return go, sent, store, old


def test_a_flowing_sheet_painted_on_the_version_before_is_fetched_and_never_bought_again(street):
    go, sent, store, old = street
    store[old] = b"the painting the version before paid for"      # kept under the key of its order as the version before worded it
    with open(go(), "rb") as f: assert f.read() == store[old]
    assert sent == []


def test_a_new_sheet_is_still_ordered_with_the_new_words(street):
    go, sent, _store, _old = street
    assert go() and len(sent) == 1 and "no drawn movement lines" in sent[0]
