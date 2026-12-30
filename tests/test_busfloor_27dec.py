"""27 Dec 2026: in the fourth drawing of our first long film a woman stood 42 cm deep in the floor of the bus: its floor lies above the road, the people of a scene stand at height nought. Inside the bus the floor is height nought now."""
import re
from pathlib import Path
S = Path(__file__).resolve().parents[1] / "whatifs" / "stage"; BUS = (S / "place_bus.js").read_text(encoding="utf-8"); CROWD = (S / "people_crowd.js").read_text(encoding="utf-8")

def test_the_floor_of_the_bus_is_where_the_people_stand():
    assert "inner.position.y = -floor" in BUS and "root.add(inner)" in BUS
    assert not re.search(r"\.build\(root\)|root\.add\(x\)", BUS)      # nothing of the bus stays at its old height
    lights, puts = BUS[BUS.index("const lamp ="):BUS.index("K.light =")], BUS[BUS.index("K.put ="):BUS.index("near(K")]
    assert "to: [x, 0, 0]" in lights and "H - floor - 0.12" in lights and "1.75 - floor" in lights and "floor + 0.5" not in puts

def test_the_passengers_sit_and_stand_on_the_same_floor():
    assert "fl = 0.42" not in CROWD and not re.search(r"FLOORY = \{[^}]*bus: 0\.[1-9]", CROWD)
