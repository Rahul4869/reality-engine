import json
import pytest
import tests.test_m14_stranger_mends as T
from tests.test_m14_stranger_mends import *


@pytest.mark.parametrize("sec", [1, 2, 3, 5, 7, 9, 11, 14])
def test_z(eye, monkeypatch, sec):
    from whatifs import besidehit as BH
    other = "B" if BH.places(T.FID) == "A" else "A"; seen = []
    monkeypatch.setattr(BH, "hit", lambda *a, **k: {"video_id": "h1", "title": "t", "link": "https://www.youtube.com/watch?v=h1", "length_s": 400, "same": "kind"}); monkeypatch.setattr(BH, "_clip", lambda film, parts, out: film)
    monkeypatch.setattr(T.M, "_gemini", lambda *a, **k: json.dumps({"start": {"better": other, "weak_from": sec, "weak_to": sec + 1, "loses_in": "who acts", "instead": "he runs at the gate"}, "highest": {"better": "even"}}))
    real = T.PF.film
    def film(p, script, v, wd):
        a = T.sha(eye) if os.path.isfile(os.path.join(wd, "film.mp4")) else ""; n = len(eye.eye.asked); got = real(p, script, v, wd); print("ZZFILM", sec, "asked", n, "drawn", T.PF.LAST.get("drawn"), "same", a == T.sha(eye) if a else "first"); return got
    monkeypatch.setattr(T.PF, "film", film); rp = T.PF.replan
    def replan(p, script, lines, words, **k):
        was = json.loads(json.dumps(script["painted"]["shots"])); got = rp(p, script, lines, words, **k); now = script["painted"]["shots"]
        for i, (x, y) in enumerate(zip(was, now)):
            if x != y: print("ZZSHOT", sec, i, {q: (x.get(q), y.get(q)) for q in set(x) | set(y) if x.get(q) != y.get(q)})
        print("ZZREPLAN", sec, "lines", lines, "got", got); return got
    monkeypatch.setattr(T.PF, "replan", replan)
    make(eye); print("ZZEND", sec, "asked", len(eye.eye.asked)); assert 0
