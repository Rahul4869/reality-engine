"""30 Dec 2026: the owner saw paintings that waver like a water surface. The polygon round the hair was read as what stands still, so everything else wavered. A figure stands still; its hair's tips may move."""
import cv2, numpy as np, pytest
from whatifs import paintlive as PL, paintplan as PP, paintshot as PS

HAIR = [[.38, .06], [.62, .06], [.66, .22], [.58, .16], [.42, .16], [.34, .22]]


def _way(layer, folder):
    """How far every point of the painting is ever moved, in parts of its width."""
    L = PL.Layer(layer, folder)
    m = [np.hypot(*L.moved(t / 10)) for t in range(40)]; return np.max(m, 0) / L.w


@pytest.fixture
def folder(tmp_path):
    im = np.zeros((600, 600, 4), np.uint8); cv2.ellipse(im, (300, 330), (120, 250), 0, 0, 360, (60, 90, 200, 255), -1); cv2.imwrite(str(tmp_path / "man.png"), im); return str(tmp_path)


def test_the_body_stands_and_only_the_hair_moves(folder):
    f = PP._hair_field({"still": HAIR}); layer = PS.living("man.png", hair={k: v for k, v in f.items() if k != "kind"})
    w = _way(layer, folder); h = w.shape[0]
    assert w[int(.3 * h):].max() == 0            # face, body, arms, legs
    assert 0 < w[:int(.24 * h)].max() < .008     # the tips, hardly to be seen


def test_a_figure_without_a_mark_of_its_hair_stands_still(): assert PP._hair_field(True) is None and PP._hair_field(None) is None and PP._hair_field({"still": []}) is None


def test_a_breath_is_no_wave(folder): assert _way(PS.living("man.png", breath=[.5, .5]), folder).max() < .004
