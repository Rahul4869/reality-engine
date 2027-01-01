"""What the old road's film lacks under Rs 450 at the gate before its stranger's mends: every sum the gate sees, at 450 and at the figure the test carries."""
import subprocess, sys
K = "test_a_usual_film_on_the_real_road_gets_its_first_look_and_is_never_held"; T = "tests/test_m14_stranger_mends.py"; src = open(T, encoding="utf-8").read(); assert src.count('"480" if') == 1
LOG = '''

@pytest.fixture(autouse=True)
def _gate(monkeypatch):
    from whatifs import comicfilm as CF
    real = CF._fits
    def fits(p, need, after):
        ok = real(p, need, after); n = need(p) if callable(need) else float(need)
        open("out/m14.txt", "a").write(f"STOPCELL {after:10s} had {CF._had(p['id']):8.2f} need+reserve {n:7.2f} rest {CF.rest_inr(p, after):7.2f} stop {CF.stop(p, after):7.2f} lacks {CF._had(p['id']) + n + CF.rest_inr(p, after) - CF.stop(p, after):7.2f} {'ok' if ok else 'NO'}\\n"); return ok
    monkeypatch.setattr(CF, "_fits", fits)
'''
for cell in ("450", "480"):
    f = "tests/test_m14_measure.py"; open(f, "w", encoding="utf-8", newline="\n").write(src.replace('"480" if', f'"{cell}" if') + LOG.replace("STOPCELL", cell))
    open("out/m14.txt", "a").write(f"== stop {cell}\n"); r = subprocess.run([sys.executable, "-m", "pytest", f, "-q", "--tb=line", "-p", "no:cacheprovider", "-k", K], capture_output=True, text=True)
    open("out/m14.txt", "a").write(r.stdout[-900:] + "\n")
import os; os.remove("tests/test_m14_measure.py")
