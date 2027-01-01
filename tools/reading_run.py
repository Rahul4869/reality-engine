"""A few voice orders of film one (a new reading, a child's voice), each once, by hand only: python -m tools.reading_run dry|paid (beside tools/proof_run.py, whose door it uses; a side branch, never merged).
It counts and books as the film's voice cards are (whatifs/samples.py: cards voice-film-one-c<n>, episode SMP<run>), stops at the rupees of its job (all its cards together) and at the film's own stop, and is refused when the card was ever asked. The words stay in the locked parcel."""
import json, os, re, sys

KIND, SEED = "voice_el_v4", 20270101
JOBS = {"voice-film-one-c15": (("voice-film-one-c15", "voice-film-one-c16"), 9.5, 3), "voice-film-one-c16": (("voice-film-one-c15", "voice-film-one-c16"), 9.5, 1)}      # card: (the cards of its job, their stop together, its orders); the child of 1 January (help desk 5, 11:41 IST)
FILM_MOST_INR = 230.0      # the whole voice of film one with its test card (the owner's word, item 1630); what was agreed


def spent(rows, card):
    """(rupees of the film's own cards, the same with its test card, of this job's cards, was this card ever asked) by Cost_Log."""
    of = lambda r: (str(r.get("role") or "").split(":") + ["", ""])[1]; inr = lambda f: sum(float(r.get("inr") or 0) for r in rows if str(r.get("role") or "").startswith("sample:") and f(of(r)))
    film = lambda c: re.fullmatch(r"voice-film-one(-c\d+)?", c); return round(inr(film), 2), round(inr(lambda c: film(c) or c.startswith("voice-act-film1")), 2), round(inr(lambda c: c in JOBS[card][0]), 2), any(of(r) == card for r in rows)


def main(mode, say, call=None, folder="private", out="out"):
    from whatifs import core, governor as G, samplekinds as SK, samples as SA
    paid = mode == "paid"; items = json.load(open(os.path.join(folder, "requests.json"), encoding="utf-8")); card, stab, items = items["card"], items["stability"], items["requests"]; names = [i["name"] for i in items]; rate = max(core.S("USD_INR", float), SA.USD_INR_FLOOR)
    if card not in JOBS or len(items) != JOBS[card][2] or len(set(names)) != len(items) or not all(re.fullmatch(r"\w{1,12}", i["name"]) and re.fullmatch(r"\w{20}", i["voice"]) and len(i["text"]) == i["letters"] for i in items): say("REFUSED: these are not the agreed orders"); return 3
    film, all_, job, asked = spent(core.store().rows("Cost_Log"), card); most = [SA.take_usd(KIND, len(i["text"])) for i in items]; need = sum(most) * rate; own = SA.VOICE_FILM_OWN_INR["one"]; stop = JOBS[card][1]
    say(f"reading {mode}: {card}, {len(items)} orders, {sum(i['letters'] for i in items)} letters, at most Rs {need:.2f}, its job so far Rs {job} of {stop:g}; the film's cards so far Rs {film} of {own:g}, with the test card Rs {all_} of {FILM_MOST_INR:g}")
    if asked or str(os.environ.get("GITHUB_RUN_ATTEMPT") or "1") != "1": say("REFUSED: this card was asked before"); return 4
    if not 60 < film or job + need > stop or film + need > own or all_ + need > FILM_MOST_INR or not G.fits(need): say("REFUSED: no room under one of the stops, or the earlier cards could not be read"); return 5
    lock = str(core.S("FILM_VOICES_FOR") or "").strip(); say("the desk's lock for film voices names this film:", "yes" if lock == "one" else "NO")      # samples.gate asks the same
    if lock != "one": say("REFUSED: the cell FILM_VOICES_FOR does not name this film: its voices are shut"); return 6
    if not paid: say("dry: nobody was asked"); return 0
    ep, here = f"{SA.SAMPLE_EP}{os.environ['GITHUB_RUN_ID']}", 0; os.makedirs(os.path.join(out, "reading"), exist_ok=True)
    for i, usd in zip(items, most):
        with G.holding_usd(usd): got = (call or SK.call)(KIND, i["text"], voice=i["voice"], seed=SEED, stability=stab)
        st = got["state"]; cost = 0.0 if st == "failed" else got["usd"] if st == "paid" and got.get("usd") is not None else usd
        if cost: core.cost(f"sample_{KIND}", "fal", 1, cost, episode=ep, role=f"sample:{card}:voices:{i['name']}", basis="measured" if st == "paid" else "bound", model=str(got.get("model") or "")); core.flush_costs()
        if st == "paid" and got.get("data"):
            open(os.path.join(out, "reading", i["name"] + ".wav"), "wb").write(got["data"]); json.dump(got.get("extra"), open(os.path.join(out, "reading", i["name"] + ".json"), "w", encoding="utf-8")); here += 1
        say(f"{i['name']}: {st}, model {got.get('model')}, word times {'yes' if (got.get('extra') or {}).get('timestamps') else 'NO'}"); print(got.get("why"))      # never asked again, whatever came
    mine = [r for r in core.store().rows("Cost_Log") if str(r.get("episode_id")) == ep]; say(f"takes here {here} of {len(items)}; booked {len(mine)} rows, Rs {sum(float(r.get('inr') or 0) for r in mine):.2f}, USD {sum(float(r.get('usd') or 0) for r in mine):.5f}"); return 0 if here == len(items) else 1


if __name__ == "__main__":
    PUBLIC = os.fdopen(os.dup(1), "w", encoding="utf-8"); os.makedirs("out", exist_ok=True); f = os.open("out/log.txt", os.O_WRONLY | os.O_CREAT | os.O_TRUNC); os.dup2(f, 1); os.dup2(f, 2)
    from tools import proof_run as PR
    PR.shut("reading", sys.argv[1] == "paid")
    from whatifs import core
    if type(core.store()).__name__ != "SheetStore": print("no Sheet here: nothing is asked", file=PUBLIC); sys.exit(3)
    core.JOB.update(name="sample"); code = main(sys.argv[1], lambda *a: print(*a, file=PUBLIC, flush=True)); print("asks sent", PR.COUNT["asked"], "other writes refused", PR.COUNT["refused"], file=PUBLIC, flush=True); sys.exit(code)
