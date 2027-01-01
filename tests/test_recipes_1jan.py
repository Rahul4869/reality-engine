"""Tests for whatifs/recipes.py (OWN_MOVE contract, AG3)."""
import json
import math
import os
import random
import tempfile
import unittest

from whatifs import recipes as RC


def _make_place_sets(n=30):
    """30 seeded sets covering every required layout: 0, 1, 2, crowd, edge, tiny, huge, child+adult."""
    sets = [
        # 0: empty scene (no heads, no props)
        {"label": "none", "heads": [], "hands": [], "hangs": [], "water": [], "lights": []},
        # 1: single centered head with mouth + speaks
        {"label": "one_speak", "heads": [{"who": "A", "at": [0.5, 0.42], "r": 0.08, "mouth": [0.5, 0.47, 0.02], "speaks": [[0.2, 2.4]]}], "hands": [[0.42, 0.62, 0.05]], "hangs": [[0.5, 0.65, 0.1]], "water": [], "lights": [[0.8, 0.2, 0.06]]},
        # 2: two speakers separated
        {"label": "two", "heads": [{"who": "A", "at": [0.28, 0.4], "r": 0.065, "mouth": [0.28, 0.44, 0.018], "speaks": [[0.1, 1.5]]}, {"who": "B", "at": [0.72, 0.4], "r": 0.065, "mouth": [0.72, 0.44, 0.018], "speaks": [[1.6, 3.8]]}], "hands": [[0.35, 0.6, 0.05], [0.65, 0.6, 0.05]], "hangs": [[0.22, 0.52, 0.09]], "water": [[0.5, 0.78, 0.45, 0.14]], "lights": [[0.5, 0.2, 0.08]]},
        # 3: crowd of 5 spaced heads
        {"label": "crowd", "heads": [{"who": f"C{i}", "at": [0.14 + i * 0.18, 0.38 + (i % 2) * 0.08], "r": 0.045, "mouth": None, "speaks": []} for i in range(5)], "hands": [[0.5, 0.68, 0.06]], "hangs": [], "water": [[0.5, 0.85, 0.5, 0.12]], "lights": []},
        # 4: head near painting edge
        {"label": "edge_left", "heads": [{"who": "E", "at": [0.06, 0.45], "r": 0.05, "mouth": [0.07, 0.48, 0.014], "speaks": [[0.5, 2.0]]}], "hands": [], "hangs": [[0.85, 0.3, 0.08]], "water": [], "lights": []},
        # 5: tiny head
        {"label": "tiny", "heads": [{"who": "T", "at": [0.5, 0.5], "r": 0.022, "mouth": None, "speaks": []}], "hands": [], "hangs": [], "water": [[0.5, 0.82, 0.45, 0.12]], "lights": [[0.2, 0.25, 0.05]]},
        # 6: huge head (larger than 1/6 frame height; must blink)
        {"label": "huge", "heads": [{"who": "H", "at": [0.5, 0.44], "r": 0.18, "mouth": [0.5, 0.54, 0.04], "speaks": [[0.3, 2.6]]}], "hands": [], "hangs": [], "water": [], "lights": [[0.82, 0.22, 0.07]]},
        # 7: child near adult
        {"label": "child_adult", "heads": [{"who": "Mom", "at": [0.36, 0.38], "r": 0.065, "mouth": None, "speaks": []}, {"who": "Kid", "at": [0.5, 0.5], "r": 0.05, "mouth": None, "speaks": [], "child": True}], "hands": [[0.42, 0.65, 0.05]], "hangs": [], "water": [], "lights": []},
    ]
    rng = random.Random(20270101)
    while len(sets) < n:
        idx = len(sets)
        nh = rng.choice([0, 1, 1, 2, 2, 3, 4])
        heads = []
        for i in range(nh):
            r = rng.choice([0.025, 0.045, 0.065, 0.09, 0.13])
            x = rng.uniform(0.12, 0.88)
            y = rng.uniform(0.24, 0.68)
            has_m = rng.random() < 0.65
            sp = [[round(rng.uniform(0.0, 1.5), 2), round(rng.uniform(1.8, 4.2), 2)]] if (has_m and rng.random() < 0.5) else []
            heads.append({
                "who": f"P{i + 1}",
                "at": [round(x, 3), round(y, 3)],
                "r": r,
                "mouth": [round(x, 3), round(min(0.95, y + r * 0.6), 3), round(r * 0.24, 3)] if has_m else None,
                "speaks": sp,
                "child": bool(i == 1 and rng.random() < 0.25),
            })
        hands = [[round(rng.uniform(0.1, 0.9), 3), round(rng.uniform(0.25, 0.85), 3), round(rng.uniform(0.03, 0.07), 3)] for _ in range(rng.randint(0, 2))]
        hangs = [[round(rng.uniform(0.1, 0.9), 3), round(rng.uniform(0.15, 0.75), 3), round(rng.uniform(0.05, 0.12), 3)] for _ in range(rng.randint(0, 2))]
        water = [[0.5, round(rng.uniform(0.68, 0.88), 3), 0.45, 0.14]] if rng.random() < 0.4 else []
        lights = [[round(rng.uniform(0.1, 0.9), 3), round(rng.uniform(0.1, 0.7), 3), round(rng.uniform(0.03, 0.09), 3)] for _ in range(rng.randint(0, 2))]
        sets.append({"label": f"rand_{idx}", "heads": heads, "hands": hands, "hangs": hangs, "water": water, "lights": lights})
    return sets


def _check_laws(tc, out, tall, secs, lands=None, pic_w=None, check_blink=False):
    asp = RC.TALL_ASP if tall else RC.WIDE_ASP
    h_unit = 1.0 / asp
    out_w = RC.TALL_SIZE[0] if tall else RC.WIDE_SIZE[0]
    z_max = RC._z_max({"pic_w": pic_w} if pic_w else None, tall)
    shots = out["shots"]
    tc.assertTrue(len(shots) >= 1)
    quiet = out["recipe"] in RC.QUIET_RECIPES or out["recipe"] == "plain"
    last_cap = RC.QUIET_LAST_MAX_S if quiet or out["recipe"] in RC.HELD else RC.SHOT_MAX_S      # 2 Jan 2027: a reveal may stand four seconds

    # Law 1: durations
    durs = []
    for i, sh in enumerate(shots):
        t0 = sh["at"]
        t1 = shots[i + 1]["at"] if i + 1 < len(shots) else secs
        d = t1 - t0
        durs.append(d)
        if secs >= 2 * RC.SHOT_MIN_S:
            cap = last_cap if i == len(shots) - 1 else RC.SHOT_MAX_S
            tc.assertGreaterEqual(d, RC.SHOT_MIN_S - 0.02, f"{out['scene']} shot {i} too short: {d}")
            tc.assertLessEqual(d, cap + 0.05, f"{out['scene']} shot {i} too long: {d}")

    # Law 2: inside edges + sharpness floor
    for i, sh in enumerate(shots):
        for k in sh["cam"]:
            _, cx, cy, z, turn = k[:5]
            tc.assertGreaterEqual(z, RC.Z_MIN - 1e-4)
            tc.assertLessEqual(z, z_max + 1e-3, f"{out['scene']} shot {i} zoom {z} > {z_max}")
            rad = math.radians(turn)
            c, s = abs(math.cos(rad)), abs(math.sin(rad))
            ex = 0.5 / z * c + 0.5 * h_unit / z * s
            ey_h = (0.5 / z * s + 0.5 * h_unit / z * c) / h_unit
            tc.assertGreaterEqual(cx - ex, -1e-3, f"{out['scene']} left edge out: cx={cx} ex={ex}")
            tc.assertLessEqual(cx + ex, 1.0 + 1e-3, f"{out['scene']} right edge out: cx={cx} ex={ex}")
            tc.assertGreaterEqual(cy - ey_h, -1e-3, f"{out['scene']} top edge out: cy={cy} ey={ey_h}")
            tc.assertLessEqual(cy + ey_h, 1.0 + 1e-3, f"{out['scene']} bottom edge out: cy={cy} ey={ey_h}")

    # Law 4: no fold (Jacobian >= 0.45)
    for i, sh in enumerate(shots):
        for act in sh["acts"]:
            jmin = RC._act_jacobian_min(act, asp)
            tc.assertGreaterEqual(jmin, RC.FOLD_MIN - 1e-3, f"{out['scene']} shot {i} act {act['k']} folds: {jmin}")

    # Law 5: never only a slow zoom
    for i, sh in enumerate(shots):
        tc.assertTrue(bool(sh["acts"] or sh["fx"] or sh["to"]), f"{out['scene']} shot {i} is empty zoom")

    # Law 6: mouths only while own person speaks; blinks never on a hit
    heads_by_pos = {(round(h["at"][0], 3), round(h["at"][1], 3)): h for h in out["heads"]}
    for i, sh in enumerate(shots):
        st = sh["at"]
        en = st + durs[i]
        for act in sh["acts"]:
            w = act.get("w")
            if isinstance(w, list) and w and w[0] == "talk":
                matched = False
                for h in out["heads"]:
                    if h["mouth"] and math.hypot(h["mouth"][0] - act["at"][0], h["mouth"][1] - act["at"][1]) < 0.02:
                        if any(max(st, a) < min(en, b) - 0.01 for a, b in h["speaks"]):
                            matched = True
                            break
                tc.assertTrue(matched, f"{out['scene']} shot {i} has talk act without speaking span")
        for bt in sh["blink"]:
            for ht, _ in sh["hits"]:
                tc.assertGreaterEqual(abs(bt - ht), RC.BLINK_HIT_CLEAR_S - 1e-3, f"{out['scene']} blink on hit")
        if check_blink and out["recipe"] not in RC.LOUD:      # a face that shouts or strikes never shuts its eyes
            for h in out["heads"]:
                z = max(k[3] for k in sh["cam"])
                if 2.0 * h["r"] * z * asp > RC.BLINK_HEAD_MIN_H and secs >= 4.0:
                    total_blinks = sum(len(s["blink"]) for s in shots)
                    tc.assertGreaterEqual(total_blinks, 1, f"{out['scene']} large face never blinked")

    # Law 7: marks exist and snap to frames when lands given
    if lands is not None and out["recipe"] not in RC.QUIET_RECIPES and any(s.get("_mark_kind") for s in RC.RECIPES[out["recipe"]](RC._clean_places({}), secs, lands, "x", tall, variant=out["variant"])):      # only a deed has a mark: on a quiet word the cut alone lands
        tc.assertTrue(len(out["marks"]) >= 1, f"{out['scene']} missing mark for lands={lands}")
        for m in out["marks"]:
            tc.assertIn(m["kind"], RC.MARK_KINDS)
        t_land = RC._snap_t(lands)
        tc.assertTrue(any(abs(m["t"] - t_land) <= 0.05 for m in out["marks"]), f"{out['scene']} mark missed {t_land}: {out['marks']}")

    # Law 8: JSON round-trip & no 3 equal camera directions in a row inside scene
    json.dumps(out)
    dirs = [RC.cam_direction(sh["cam"]) for sh in shots]
    for i in range(2, len(dirs)):
        tc.assertFalse(dirs[i] == dirs[i - 1] == dirs[i - 2], f"{out['scene']} 3 equal dirs: {dirs}")

    # Law 10: at most 3 flashes in any rolling 1.0 s window
    flash_ts = sorted(sh["at"] + f["t"] for sh in shots for f in sh["fx"] if f.get("k") == "flash")
    for idx, ft in enumerate(flash_ts):
        cnt = sum(1 for x in flash_ts if ft - 1.0 < x <= ft + 1e-6)
        tc.assertLessEqual(cnt, RC.FLASH_MAX_PER_S, f"{out['scene']} flash rate > 3/s: {flash_ts}")

    # Sharpness check with explicit pic_w
    if pic_w:
        for sh in shots:
            for k in sh["cam"]:
                tc.assertGreaterEqual((pic_w / out_w) / k[3], RC.SHARP_MIN_PX - 1e-3)


class TestRecipes(unittest.TestCase):
    def test_count_and_prompt_schema(self):
        self.assertGreaterEqual(len(RC.RECIPES), 24)
        self.assertEqual(len(RC.RECIPES), 29)
        for name, nvar in RC.RECIPE_VARIANTS.items():
            self.assertGreaterEqual(nvar, 2, f"{name} needs >= 2 variants")
            self.assertIn(name, RC.ORDER)
        self.assertIn("items", RC.SCHEMA["properties"])
        self.assertLessEqual(RC.MAX_ANSWER_TOKENS, 260)      # 1 Jan 2027: the acting hand and what floats are named too

    def test_all_recipes_variants_wide_and_tall_on_30_sets(self):
        place_sets = _make_place_sets(30)
        for name in sorted(RC.RECIPES):
            for var in range(RC.RECIPE_VARIANTS[name]):
                for tall in (False, True):
                    for pi, ps in enumerate(place_sets):
                        secs = 5.2
                        lands = 2.2 if (pi % 3 == 0) else None
                        sc = {
                            "scene": f"{name}_v{var}_{'t' if tall else 'w'}_{pi}",
                            "secs": secs,
                            "tall": tall,
                            "variant": var,
                            "lands": lands,
                            "heads": ps["heads"],
                            "hands": ps["hands"],
                            "hangs": ps["hangs"],
                            "water": ps["water"],
                            "lights": ps["lights"],
                        }
                        ans = {"ok": True, "recipe": name, "second": "arrival" if name != "arrival" else "stare", "heads": ps["heads"], "hands": ps["hands"], "hangs": ps["hangs"], "water": ps["water"], "lights": ps["lights"]}
                        out = RC.plan(sc, ans)
                        self.assertEqual(out["recipe"], name)
                        self.assertEqual(out["variant"], var)
                        _check_laws(self, out, tall=tall, secs=secs, lands=lands, check_blink=(pi == 6))

    def test_determinism_law_8(self):
        ps = _make_place_sets(3)[2]
        sc = {"scene": "det_01", "secs": 5.4, "tall": False, "heads": ps["heads"], "hands": ps["hands"], "lights": ps["lights"], "lands": 2.0}
        ans = {"ok": True, "recipe": "command", "heads": ps["heads"]}
        a = json.dumps(RC.plan(sc, ans), sort_keys=True)
        b = json.dumps(RC.plan(sc, ans), sort_keys=True)
        self.assertEqual(a, b)

    def test_law_3_no_cut_head_when_zooming(self):
        # Two spaced heads; verify no shot cuts either head between brow and chin
        heads = [
            {"who": "A", "at": [0.25, 0.45], "r": 0.06, "mouth": None, "speaks": []},
            {"who": "B", "at": [0.75, 0.45], "r": 0.06, "mouth": None, "speaks": []},
        ]
        sc = {"scene": "facecut_01", "secs": 5.0, "tall": False, "heads": heads}
        out = RC.plan(sc, {"ok": True, "recipe": "quiet_talk", "heads": heads})
        for sh in out["shots"]:
            for k in sh["cam"]:
                self.assertEqual(RC._cut_heads_count(k, heads, RC.WIDE_ASP), 0)

    def test_broken_answers_ten_plus_kinds(self):
        scene = {"scene": "s010", "secs": 4.8, "cast": ["Elena", "Grubb"], "words": [{"w": "stop", "s": 1.8}]}
        broken_inputs = [
            None,
            "",
            "not json at all {{{",
            "```json\n{\"items\":[{\"id\":\"s010\",\"ok\":true,\"heads\":[{\"who\":\"elnea\",\"at\":[1.4,-0.3],\"r\":0.9}],\"recipe\":\"arrval\",\"second\":\"double_take\",\"land\":\"stop\",\"speaks\":[{\"who\":\"GRUB\",\"at\":[[0.2,1.2]]}],},]}\n```",
            {"items": [{"id": "s010", "ok": "yes", "heads": "nope", "recipe": "totally_unknown", "second": "shock", "land": 123, "speaks": 99}]},
            {"items": [{"id": "wrong_id", "ok": True, "heads": [{"who": "A", "at": [50, 42], "r": 7}], "recipe": "blow", "second": "blow"}]},
            {"ok": False, "fault": "doublled", "heads": []},
            [{"id": "s010", "ok": True, "heads": [{"who": "A", "at": [float("nan"), 0.5], "r": float("inf")}], "recipe": "magic_fails"}],
            {"s010": {"ok": True, "heads": [{"who": "Elena", "at": [0.4, 0.4], "r": 0.07}], "hands": [[120, -10, 50]], "water": [[0.5, 0.8]], "recipe": "open_door"}},
            {"items": [{"id": "s010", "ok": "no", "fault": "gibberish_fault"}]},
            {"items": [42, "junk", None]},
            {"items": [{"id": "s010", "ok": True, "heads": [{"who": "Elena", "at": [0.5, 0.4], "r": 0.06, "mouth": [0.5, 0.44, 0.015]}], "recipe": "command", "land": "stop", "speaks": [{"who": "elna", "at": [[0.5, 2.0]]}]}]},
        ]
        for idx, bad in enumerate(broken_inputs):
            parsed = RC.read(bad, [scene])
            self.assertIn("s010", parsed, f"broken case {idx} missing key")
            out = RC.plan(scene, parsed)
            _check_laws(self, out, tall=False, secs=4.8)
            if idx == 3:
                self.assertEqual(parsed["s010"]["recipe"], "arrival")
                self.assertEqual(parsed["s010"]["heads"][0]["who"], "Elena")
                self.assertGreaterEqual(parsed["s010"]["heads"][0]["at"][1], 0.0)
                self.assertLessEqual(parsed["s010"]["heads"][0]["at"][0], 1.0)
            if idx == 4:
                self.assertEqual(parsed["s010"]["recipe"], "shock")
            if idx == 5:
                self.assertAlmostEqual(parsed["s010"]["heads"][0]["at"][0], 0.5, places=2)
                self.assertAlmostEqual(parsed["s010"]["heads"][0]["r"], 0.07, places=2)
            if idx == 11:
                self.assertEqual(parsed["s010"]["heads"][0]["who"], "Elena")
                self.assertTrue(len(parsed["s010"]["heads"][0]["speaks"]) == 1)

    def test_plain_with_synthetic_image(self):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "test_paint.png")
            im = Image.new("RGB", (160, 90), (20, 22, 30))
            d = ImageDraw.Draw(im)
            # Put a bright busy patch in the upper-right quadrant
            for i in range(10):
                c = (255, 240, 180) if i % 2 == 0 else (30, 30, 30)
                d.rectangle([104 + i * 3, 20, 107 + i * 3, 44], fill=c)
            im.save(path)
            shots, _ = RC.plain({"image": path}, 4.8, "img_01", tall=False)
            self.assertEqual(len(shots), 3)
            # Near shot should target the right half where the bright busy patch sits
            self.assertGreater(shots[1]["cam"][0][1], 0.55)

    def test_120_scene_film_no_repeat_recipe_or_3_dirs(self):
        rng = random.Random(120)
        place_sets = _make_place_sets(20)
        names = list(RC.RECIPES)
        last_recipes = []
        last_dirs = []
        all_dirs = []
        for i in range(120):
            ps = place_sets[i % len(place_sets)]
            secs = round(rng.uniform(3.2, 7.2), 2)
            sc = {
                "scene": f"film_{i:03d}",
                "secs": secs,
                "tall": False,
                "heads": ps["heads"],
                "hands": ps["hands"],
                "hangs": ps["hangs"],
                "water": ps["water"],
                "lights": ps["lights"],
            }
            # Intentionally feed repeating recipes to prove plan() breaks repeats
            want = names[(i // 3) % len(names)]
            ans = {"ok": True, "recipe": want, "second": names[(i + 7) % len(names)], "heads": ps["heads"], "hands": ps["hands"], "hangs": ps["hangs"], "water": ps["water"], "lights": ps["lights"]}
            out = RC.plan(sc, ans, last=last_recipes[-2:], last_dirs=last_dirs[-2:])
            _check_laws(self, out, tall=False, secs=secs)
            self.assertNotIn(out["recipe"], last_recipes[-2:], f"scene {i} repeated recipe {out['recipe']} in {last_recipes[-2:]}")
            last_recipes.append(out["recipe"])
            for sh in out["shots"]:
                d = RC.cam_direction(sh["cam"])
                all_dirs.append(d)
                last_dirs.append(d)
        for j in range(2, len(all_dirs)):
            self.assertFalse(
                all_dirs[j] == all_dirs[j - 1] == all_dirs[j - 2],
                f"3 equal camera dirs at shot {j}: {all_dirs[j - 2:j + 1]}",
            )


if __name__ == "__main__":
    unittest.main()
