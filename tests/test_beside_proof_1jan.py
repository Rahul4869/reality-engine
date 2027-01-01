"""1 January 2027: the proof of the two looks beside real hits says PASS only for an eye that sees, names its price first and asks nothing above the rupees it was given."""
from PIL import Image
from tests.test_shelf_2jan import _tiles
from tools import beside_proof as PROOF
from whatifs import besidehit as BH

RED, GREY = (200, 30, 30), (120, 120, 120)


def _eye(sees):
    """Taps the red tiles first (the hits, and our cover with its colour), or whatever stands first."""
    def ask(system, prompt, images, episode=None, **kw):
        lot = _tiles(images[0]); order = sorted(range(len(lot)), key=lambda k: lot[k] != "red") if sees else list(range(len(lot)))[::-1]
        return {"tap": [k + 1 for k in order[:3]], "seen": [{"n": k + 1, "happens": "", "strong": "", "shocked": ""} for k in range(len(lot))]}
    return ask


def test_an_eye_that_sees_passes_and_one_that_guesses_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(BH, "shelf_others", lambda *a, **k: [(Image.new("RGB", BH.SHELF_TILE, GREY), f"other {n}") for n in range(4)])
    monkeypatch.setattr(BH, "_shelf_thumb", lambda vid, tall=False: Image.new("RGB", BH.SHELF_TILE, RED if vid.startswith("hit") else GREY))
    lot = [({"video_id": f"hit{k}", "title": f"h{k}"}, {"video_id": f"flop{k}", "title": f"f{k}"}) for k in range(12)]; ours = str(tmp_path / "ours.jpg"); Image.new("RGB", (1280, 720), RED).save(ours)
    assert PROOF.cover(ours, ask=_eye(True), lot=lot) == []
    assert len(PROOF.cover(ours, ask=lambda *a, **k: {"tap": [1, 1, 1]}, lot=lot)) == 2


def test_it_asks_nothing_above_the_rupees_it_was_given(monkeypatch, capsys):
    monkeypatch.setattr(PROOF, "cover", lambda *a, **k: 1 / 0); assert PROOF.main(["cover", "x.jpg"]) == 2 and "costs Rs" in capsys.readouterr().out
