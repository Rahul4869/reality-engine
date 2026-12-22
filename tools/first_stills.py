"""Print the sample card of step "stills": one first picture per launch slate row, in the words its Short would buy it with. See docs/CURRENT/SYSTEM.md."""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def card(card_id, only=()):
    """The card (whatifs/samples.py checks it): every row of the slate, or only the rows named (a retake is a new card id with the new words in the slate row)."""
    from whatifs import core, looks as LK, samples as SMP, shorts2 as SH
    sheet = next(k for k, lk in SMP.KEPT.items() if lk == LK.look()); tail = str(core.S("SHORT_FIRST_LIGHT") or "").strip()      # the light words make() adds to a first picture (shorts2._f1l)
    return {"card_id": card_id, "step": "stills", "prev_runs": [],
            "items": [{"key": r["id"], "kind": LK.FIGURE_KIND, "text": LK.words(SH.slate_shot(r), tail), "refs": [sheet]} for r in SH.launch_slate() if not only or r["id"] in only]}


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit("usage: WI_FAKE=1 python tools/first_stills.py <card id> [row id ...] > samples/card.json   (nothing is bought: the workflow Sample buys)")
    print(json.dumps(card(sys.argv[1], sys.argv[2:]), indent=1))
