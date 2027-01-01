"""K30 O: what the story takes, gives or breaks is seen so in every scene after it: a "wears" field, carried on into sheets, looks and clip orders. See docs/CURRENT/SYSTEM.md."""
import copy, json
from whatifs import flowplan as FP

FIRST = "a tan coat, a yellow life jacket, grey trousers, black boots"
AFTER = "a yellow life jacket, a white shirt, grey trousers, black boots"
PEOPLE = [{"name": "Bo", "called": "the man in the tan coat", "look": "tall, warm peach skin", "clothes": FIRST}, {"name": "Ina", "called": "the small girl", "look": "six years old", "child": True, "clothes": "a red coat, long trousers, all of it closed"}]
ROWS = [{"say": f"words {k}", "place": "deck"} for k in range(1, 10)]
CUT = [{"n": k, "lines": [k], "t0": k - 1.0, "t1": float(k), "secs": 6.0} for k in range(1, 10)]


def told(n, wears=None):
    return {"n": n, "place": "the deck of a ship at night in a storm", "who": ["Bo", "Ina"], "view": "from the front", "first": "Bo stands large on the left and Ina small on the right, both braced against the wind.",
            "goes": [{"on": "", "does": "the man in the tan coat hauls the rope hand over hand with all his weight."}], **({"wears": wears} if wears is not None else {})}


def made(change, part=2, monkeypatch=None):
    monkeypatch.setattr(FP, "cut", lambda *a, **k: copy.deepcopy(CUT)); monkeypatch.setattr(FP, "PART", part); monkeypatch.setattr(FP, "said", lambda *a, **k: [])
    seen = []
    def ask(money, asker, step, system, prompt, reader):
        seen.append(prompt); ns = [json.loads(x)["n"] for x in prompt.split("SCENES\n")[1].split("\n")]
        return reader({"people": copy.deepcopy(PEOPLE), "scenes": [told(n, change.get(n)) for n in ns]})
    from whatifs import comicwrite as CW
    monkeypatch.setattr(CW, "ask_read", ask)
    return FP.direct(ROWS, [], [], None, None), seen


def test_a_coat_lost_in_scene_3_is_gone_from_every_scene_after_it_across_parts(monkeypatch):
    flow, prompts = made({3: {"Bo": AFTER}}, monkeypatch=monkeypatch)
    s = flow["scenes"]; assert [bool(FP.worn(x, "Bo")) for x in s] == [False] * 2 + [True] * 7
    assert any(AFTER in x.split("SCENES\n")[0] for x in prompts[2:]) and not any(AFTER in x for x in prompts[:2])      # the next part knows what is worn
    for tall in (False, True):
        fields = [f for sh in FP.scene_sheets(s, flow["people"], tall=tall) for f in sh["fields"] if not f["name"].endswith(FP.THEN)]      # a second pose stands beside its first
        said = [f"Bo now wears {AFTER}, no longer what the people's picture shows." in FP.order(dict(id="x", fields=[f], people=flow["people"], flow="tall" if tall else "wide")) for f in fields[:9]]
        assert said == [False] * 2 + [True] * 7
    sh = FP.scene_sheets(s, flow["people"])[1]; assert all("now wears" in w for w in __import__("whatifs.paintbuy", fromlist=["x"])._marks(sh)[1])      # the paid look reads the same words
    assert "wears at first a tan coat" in sh["looks"]["Bo"]


def test_the_living_scene_names_him_by_what_he_wears_now(monkeypatch):
    flow, _ = made({3: {"Bo": AFTER}}, monkeypatch=monkeypatch)
    pics = {FP.field(n): {"pic": "a.png"} for n in range(1, 10)}; shots = FP.shots(flow, pics)
    early, late = FP.words(shots[0]), FP.words(shots[4])
    assert "tan coat" in early and "tan coat" not in late and "white shirt" in late


def test_a_childs_new_outfit_is_long_and_closed_and_a_wrong_one_is_left_out(monkeypatch):
    flow, _ = made({2: {"Ina": "a short sleeved top and shorts", "Nobody": "a hat", "Bo": ""}, 4: ["x"], 5: {"Bo": 7}}, monkeypatch=monkeypatch)
    now = flow["scenes"][8]["worn"]; assert set(now) == {"Ina"} and FP.CLOSED in now["Ina"] and "short sleeved" not in now["Ina"] and "shorts" not in now["Ina"]


def test_without_wears_the_sheets_are_as_before_but_for_at_first(monkeypatch):
    flow, _ = made({}, monkeypatch=monkeypatch)
    for sh in FP.scene_sheets(flow["scenes"], flow["people"]):
        assert "now wears" not in FP.order(sh) and "Wears at first " + FIRST in FP.order(sh) and all("worn" not in f for f in sh["fields"])
    assert all("worn" not in s for s in flow["scenes"])
