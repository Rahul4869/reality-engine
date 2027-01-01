"""A Short with the machine named alone: every order, purchase, answer and record, to lie beside the code before row 17."""
import json, os
from tests.test_movers_1jan import *      # noqa
def test_print(film, monkeypatch, setting):
    said = []; monkeypatch.setattr(PA, "by_machine", lambda: True)
    for room, dollars, great, bad in ((9.0, 1e6, 1, ()), (.6, 0.0, 1, (3,)), (0.0, 0.0, 1, ()), (9.0, 0.0, 0, (2, 5)), (.6, 1e6, 0, ())):
        setting("PAINT_GREAT_CLIPS", "4"); p, s, wd, desk = film(8, "modal", no=lambda n, go: n in bad); monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, dollars)); one = {"id": "SH1"}
        known = PA.order(one, s, wd, desk.take, desk.ask, room=room, up=True, film=("LOOKT", great, lambda inr: inr <= desk.left + 1e-9))
        said.append(json.dumps([[{**j, "first": os.path.basename(j["first"])} for j in lot] for lot in desk.lots] + [desk.made, desk.sold, known, one], sort_keys=True).replace(json.dumps(wd)[1:-1], ""))
        for f in os.listdir(os.path.join(wd, "fields")): os.remove(os.path.join(wd, "fields", f))
    open(os.environ["GOLD_OUT"], "w", newline="\n").write("\n".join(said)); assert sum(map(len, said)) > 5000
