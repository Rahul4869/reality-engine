# test_sounds_more.py
import unittest

import numpy as np

from stage3d.sounds_more import BEDS, SOUNDS, SR


def sources():
    for group, bank in (("sound", SOUNDS), ("bed", BEDS)):
        for name, make in bank.items():
            yield group + "/" + name, make


class TestSoundsMore(unittest.TestCase):
    def test_catalogue(self):
        self.assertEqual(SR, 48000)
        self.assertEqual(set(SOUNDS), {
            "rain", "sea", "water_splash", "fire", "crowd_murmur", "crowd_roar",
            "glass_breaking", "door", "engine", "thunder", "dog", "horse",
            "bird", "desert_wind", "machine_hall", "heartbeat",
        })
        self.assertEqual(set(BEDS), {
            "room", "hall", "forest", "sea", "city", "desert", "cave",
            "ship", "stadium", "kitchen",
        })

    def test_audio(self):
        for name, make in sources():
            for seconds, strength, seed in ((.137017, .4, 5), (1.25, 1, 29)):
                with self.subTest(source=name, seconds=seconds):
                    x = make(seconds=seconds, strength=strength, seed=seed)
                    self.assertEqual(x.shape, (int(seconds * 48000),))
                    self.assertEqual(x.dtype, np.float32)
                    self.assertTrue(np.isfinite(x).all())
                    self.assertEqual(x[0], 0)
                    self.assertEqual(x[-1], 0)
                    self.assertLess(np.max(np.abs(x)), .98)
                    self.assertGreater(np.std(x), .01 * strength)
                    rms = np.sqrt(np.mean(x.astype(float)**2))
                    # Allow for bass/treble compensation and the peak limiter.
                    self.assertAlmostEqual(20 * np.log10(rms / strength), -20, delta=2.5)

    def test_seed(self):
        for name, make in sources():
            with self.subTest(source=name):
                a = make(.19, .7, 11)
                b = make(.19, .7, 17)
                np.testing.assert_array_equal(a, make(.19, .7, 11))
                self.assertFalse(np.array_equal(a, b))

    def test_short_and_muted(self):
        for name, make in sources():
            with self.subTest(source=name):
                self.assertEqual(make(0, 1, 2).shape, (0,))
                self.assertEqual(make(.001, 1, 2).shape, (48,))
                np.testing.assert_array_equal(make(.1, 0, 2), np.zeros(4800))

    def test_distinct(self):
        # Include both sea entries. Reject scaled or inverted copies, too.
        names, waves = zip(*((name, make(.75, 1, 43)) for name, make in sources()))
        corr = np.corrcoef(waves)
        for i, name in enumerate(names):
            for j in range(i):
                with self.subTest(first=name, second=names[j]):
                    self.assertLess(abs(corr[i, j]), .7)


if __name__ == "__main__":
    unittest.main()
