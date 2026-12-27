"""CLEAR DAYLIGHT (27 Dec 2026, asked for by the owner's side after the first film stood beside a hit of 11.6 million views): no street, wall, floor or roof is purple by day, the evening is golden, the corners of a day are not dark. Night keeps its colours. See docs/CURRENT/SYSTEM.md."""
import colorsys, math, pathlib, re
import pytest

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
src = lambda n: (S / n).read_text(encoding="utf-8")
def purple(c):
    h, _l, s = colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))); return 255 <= h * 360 <= 345 and s > 0.12
part = lambda t, a, b: t[t.index(a):t.index(b, t.index(a))]


@pytest.mark.parametrize("what", ["the day's houses", "the evening's houses", "the evening's light", "the far houses", "the evening's pavement"])
def test_a_street_by_day_and_in_the_evening_has_no_purple(what):
    t = src("place_street.js"); at = {"the day's houses": part(t, "const PAINT = { day:", "evening:"), "the evening's houses": part(t, "const GOLDEN =", ";"), "the evening's light": part(t, "  evening: {", "},"),
                                       "the far houses": part(t, "farDay = ", "\n"), "the evening's pavement": part(t, "paveDay = ", "pave = add")}[what]
    got = re.findall(r"#[0-9a-f]{6}(?![0-9a-f])", at); assert got and not [c for c in got if purple(c)], got


def test_the_night_street_keeps_its_colours():
    t = src("place_street.js"); assert "night: { key: [-0.35, 0.75, 0.56], lit: '#fff0dc', shade: '#b09cc4', back: '#6a4e94', far: '#7a5c94', lamp: 0.95 }" in t and "night: NIGHTLY" in t and "SLATE = '#a26a80', BLUE = '#9a74a8'" in t


@pytest.mark.parametrize("name", ["office", "bedroom", "kitchen"])
def test_no_room_of_the_day_is_built_in_purple(name):
    t = src(f"place_{name}.js"); t = "\n".join([part(t, "  day: {", "  evening: {"), part(t, "  evening: {", "\n};")]) if name == "kitchen" else t
    got = [c for c in re.findall(r"#[0-9a-f]{6}(?![0-9a-f])", t) if purple(c)]; assert not got, got


def test_a_day_has_no_dark_corners_and_a_night_keeps_them():
    t = src("law.js"); assert re.search(r"U\.uVig\.value = s === 'night' \? 0\.28 : 0\.0[0-8]", t)


@pytest.mark.parametrize("name", ["aside", "open", "duet", "home", "pad", "tv", "town"])
def test_no_big_surface_of_a_day_scene_is_purple(name):
    """A wall, a floor or a house front of a scene made by hand for the day: ink, cloth and small things may be of any colour."""
    t = src(f"own_{name}.js"); big = [c for w, h, d, c in re.findall(r"box\(([\d.]+), ([\d.]+), ([\d.]+), '(#[0-9a-f]{6})'", t) if max(float(w) * float(h), float(w) * float(d)) > 5]
    for h in re.findall(r"houseFront\(\{.*?\}\)", t): big += re.findall(r"#[0-9a-f]{6}", h)
    big += re.findall(r"#[0-9a-f]{6}", " ".join(re.findall(r"const COL = .*", t))); assert big and not [c for c in big if purple(c)], [c for c in big if purple(c)]


def test_the_shop_has_no_purple_wall_or_frame():
    t = src("place_shop.js"); assert not [c for c in ["#9a6479", "#8c5a72", "#a0647a"] if c in t]


def test_no_wall_in_the_shade_of_the_day_turns_violet():
    """The side of a street that has no sun, as the drawer reckons it (plain screen colours): the wall's own shade (stock.js dark) times the day's shade, then the street's stronger colour (sat 1.75). The day's shade must also pass law.js shadeOf (colour 10 at least), else the law puts its own violet in its place."""
    shade = re.search(r"shade: '(#[0-9a-f]{6})'", part(src("place_street.js"), "  day: {", "},")).group(1); rgb = lambda c: [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    R, G, B = [((v + .055) / 1.055) ** 2.4 for v in rgb(shade)]; x, y, z = [v ** (1 / 3) for v in ((.4124 * R + .3576 * G + .1805 * B) / .95047, .2126 * R + .7152 * G + .0722 * B, (.0193 * R + .1192 * G + .9505 * B) / 1.08883)]; assert math.hypot(500 * (x - y), 200 * (y - z)) >= 10.5, shade
    for wall in sorted(set(re.findall(r"#[0-9a-f]{6}", re.search(r"col: \[([^\]]*)\]", src("own_open.js")).group(1)))) + ["#fbdccc", "#efd9a6"]:
        r, g, b = rgb(wall); c = [p * q for p, q in zip((r * .74, g * .74, min(1, b * .74 * 1.08 + .02)), rgb(shade))]; l = .299 * c[0] + .587 * c[1] + .114 * c[2]; c = [min(1, max(0, l + (v - l) * 1.75)) for v in c]; assert not 225 < colorsys.rgb_to_hls(*c)[0] * 360 < 345, (wall, c)
