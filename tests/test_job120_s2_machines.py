"""Job 120 seam 2: with two films in the making (K79) each hands its scenes to the six machines of our own movement (ownmove.make dispatches ownmove.yml with its own id). One concurrency group for all of them
makes the eldest's drawing wait behind the younger one's run of up to an hour, and GitHub cancels a run that was pending when a third one is asked (a Short, the other film's next visit). Each film is a group of its own."""
import os

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_each_film_has_its_own_machines_so_the_eldest_never_waits_behind_a_younger_one():
    with open(os.path.join(ROOT, ".github", "workflows", "ownmove.yml"), encoding="utf-8") as f: flow = yaml.safe_load(f)
    group = str((flow.get("concurrency") or {}).get("group") or "")
    assert "inputs.film" in group, f"one group '{group}' for every film: the eldest's scenes wait behind the younger one's, or a pending one is cancelled"
    assert (flow.get("concurrency") or {}).get("cancel-in-progress") is False      # a run of the same film is never stopped half way
