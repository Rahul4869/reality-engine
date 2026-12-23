"""TROUBLES 8 (23 Dec 2026): the second picture maker is a row a sample run may buy, for its proof - no Short can draw with it."""
import glob, os
from whatifs import samplekinds as SK

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def test_no_job_of_a_short_names_it_until_it_is_proven():
    named = [os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True) if "pic_second" in open(f, encoding="utf-8").read()]
    assert named == ["samplekinds.py"], named

def test_without_the_mans_sheet_nothing_is_sent(monkeypatch):
    """It draws from a reference picture only: asked without one it is refused before any request, at no cost."""
    class Never:
        def __getattr__(self, name): raise AssertionError("a request was sent")
    monkeypatch.setenv("FAL_KEY", "k"); out = SK.call("pic_second", "TEST WORDS", http=Never())
    assert (out["state"], out["usd"]) == ("failed", 0.0) and "reference" in out["why"], out
