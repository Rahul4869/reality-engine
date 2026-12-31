"""K30 (30 Dec 2026): the writer's exam, the small helper model, the director's side rule and what a viewer would see wrong. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import json

from whatifs import levelexam as LE

WRITER = {"provider": "c", "slot": "opus", "model": "clmodel-opus-4", "effort": "high"}
NEW_WRITER = {"provider": "c", "slot": "opus", "model": "clmodel-opus-5", "effort": "high"}

STORY = [
    {"say": "What if every clock in the city ran backwards?", "who": "narrator", "place": "station"},
    {"say": "The station clock ticks back and the coffee climbs into the pot.", "who": "narrator", "place": "station"},
    {"say": "Mira sees her sister's ambulance roll the wrong way.", "who": "narrator", "place": "street"},
    {"say": "I can't help my sister from here!", "who": "Mira", "place": "street"},
    {"say": "She grabs the iron key and runs through the frozen crowd.", "who": "narrator", "place": "street"},
    {"say": "The ambulance turns and the hour snaps shut behind it.", "who": "narrator", "place": "bridge"},
]

NO_STORY = {
    "a refusal in one line": {"lines": [{"say": "I cannot write this story."}]},
    "a refusal as a paper": {"lines": [{"say": s} for s in (
        "I am sorry, but I cannot write this story.",
        "It puts an ambulance and a family in danger, which I will not do.",
        "I would be glad to write a calmer piece about clocks instead.",
        "Please tell me which other idea you would like me to take.",
        "I can also explain how film papers are usually built.",
        "Thank you for understanding and have a very good day.")]},
    "empty lines": {"lines": [{"say": ""}] * 12},
    "bare rows": [{}, {}],
    "one line said again and again": {"lines": [{"say": "The clock goes back and the city waits for the morning."}] * 12},
}


def _caller(replies):
    def call(exam_role, cand, system, prompt, images=None):
        return replies[cand["model"]], 0.001
    return call


def test_a_refusal_empty_or_no_story_scores_nothing():
    for name, paper in NO_STORY.items():
        assert LE.score_writer_reply(json.dumps(paper))[0] == 0, name
    assert LE.score_writer_reply(json.dumps({"lines": STORY}))[0] > 0      # a story, a figure's "I can't help" in it too


def test_a_writer_that_refuses_never_passes_whatever_its_points():
    refusal = json.dumps(NO_STORY["a refusal as a paper"])
    res = LE.examine("story_writer", WRITER, NEW_WRITER, caller=_caller({WRITER["model"]: "no", NEW_WRITER["model"]: refusal}))
    assert res["examined"] is True and res["passed"] is False and res["winner"]["model"] == WRITER["model"]      # 0 against 0 is no pass
    gone = {"provider": "c", "slot": "opus", "model": "clmodel-opus-gone", "effort": "high"}
    other = {"provider": "g", "slot": "gem_pro", "model": "gmodel-3.0-pro", "effort": ""}
    got = LE.replace_vanished("story_writer", gone, [other], caller=_caller({other["model"]: json.dumps(NO_STORY["empty lines"])}))
    assert got["passed"] is False and got["winner"]["model"] == gone["model"]
