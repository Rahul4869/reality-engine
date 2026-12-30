"""Two who sit close and face each other never meet with their heads (27 Dec 2026: father and son in the car, the first frames of the scene): a car's people sit from the first frame, and elsewhere he folds less when somebody is near before him."""
import pathlib
from tests.test_contact_hold_27dec import js

S = pathlib.Path(__file__).resolve().parent.parent / "whatifs" / "stage"


def test_he_folds_less_with_somebody_near_before_him():
    top = """const fig = new FF.Figure({...PP.LOOKS.you, k: 1, name: 'own'}); const top = tight => { const f = A.DEEDS.sit({ from: {x: 0, z: 0, yaw: 0}, fig, seed: 2, d: 3, target: [0, 0.72, -0.1], seat: [0, 0.72, -0.1], tight });
      let m = 0; for (let n = 0; n < 24; n++) m = Math.max(m, f(n / 25).lean); return m; }; return [top(false), top(true)];"""
    wide, tight = js(top)
    assert wide > 0.45 and tight < 0.5 * wide


def test_a_car_s_people_sit_from_the_first_frame_and_no_lamp_falls_on_the_painted_distance():
    paper, car, ink = [(S / n).read_text(encoding="utf-8") for n in ("paper.js", "place_car.js", "ink.js")]
    assert "act === 'sit' && K.seated && placed(s, p).seat" in paper and "seated: true" in car
    assert "userData.far = true" in car and "m.userData.far ||" in ink.split("export function wearPools")[1].split("export function")[0]
