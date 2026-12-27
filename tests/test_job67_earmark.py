"""Job 67 part 10 (A SUM NOBODY MAY SPEND): BUDGET_EARMARK_INR (core.py, Rs 200 a month) is kept out of the films for faces, thumb_eye, owner_chat
and the dashboard. Reading only, no change to code: with the cell at 0 - set in this test's own stand-in sheet only, never its default - the month's
plan has Rs 200 more, the chat still answers within its own limit (CHAT_MONTHLY_CAP_INR, then its cheap model), and nothing divides by the cell or
reads 0 as "no limit"."""
import ast, math, os
from whatifs import core, governor as G, wa as WA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CELL = "BUDGET_EARMARK_INR"


def _money():
    p = G.plan_parts()
    return {"month_room": G.month_room_inr(), "plan_room": p["room"], "plan_left": p["left"], "production_room": G.production_room_inr(), "earmark_left": G.earmark_left_inr()}


def _chat_spent(inr, role="owner_chat"):
    """A chat turn's cost row of this month, as models.ask books it (item claude_<family>, role = the ask role)."""
    core.store().append("Cost_Log", [{"ts": core.iso(), "item": "claude_sonnet", "provider": "anthropic", "units": 1, "inr": inr, "role": role, "episode_id": "owner"}])
    core.refresh_spend()


def test_the_default_is_the_owners_and_stays():
    assert core.DEFAULTS[CELL][0] == "200", "the default holds money and is the owner's own: this part never changes it"
    assert core.S(CELL, float) == 200.0, "no cell written: the test's sheet reads the default"


def test_at_zero_the_plan_has_rs_200_more(setting):
    assert G.budget_mode() == "standard"
    was = _money(); assert was["earmark_left"] == 200.0
    setting(CELL, "0")
    now = _money()
    for k in ("month_room", "plan_room", "plan_left", "production_room"):
        assert abs(now[k] - was[k] - 200.0) < 1e-6, f"{k}: Rs {was[k]:.2f} -> Rs {now[k]:.2f}, not Rs 200 more"
    assert now["earmark_left"] == 0.0


def test_at_zero_the_chats_money_is_production_money(setting):
    """What changes at 0: a rupee the chat spends no longer comes out of the earmark first - it is a rupee less for production at once."""
    base = G.production_room_inr()
    _chat_spent(150.0)
    assert abs(G.production_room_inr() - base) < 1e-6, "at Rs 200 the chat's first Rs 200 come out of the earmark, not out of production's room"
    setting(CELL, "0")
    assert abs(G.production_room_inr() - (base + 200.0 - 150.0)) < 1e-6, "at 0 the chat's Rs 150 are production's Rs 150"
    assert G.earmark_left_inr() == 0.0


def test_in_runway_zero_changes_nothing(setting):
    setting("BUDGET_MODE", "runway")
    was = _money(); setting(CELL, "0"); now = _money()
    assert was == now and now["earmark_left"] == 0.0


def test_the_chat_still_answers_within_its_own_limit(setting):
    setting(CELL, "0")
    cap = core.S("CHAT_MONTHLY_CAP_INR", float); assert cap > 0, "the chat's own limit is its own cell, not the earmark"
    out, _spec, _kind = WA.chat("how is the month going?")
    assert out.strip() and f"of Rs {cap:.0f})" in out and "cheap model now" not in out
    _chat_spent(cap + 10.0)
    out, _spec, _kind = WA.chat("and now?")
    assert out.strip() and "cheap model now" in out, "past its own cap the chat answers with its cheap model, the earmark at 0 or not"
    assert G.earmark_left_inr() == 0.0, "a spent earmark of 0 is 0 left, never a negative sum and never the whole cap"


def test_zero_is_zero_left_and_never_no_limit(setting):
    setting(CELL, "0")
    for spent in (0.0, 5.0, 500.0):
        if spent: _chat_spent(spent)
        left = G.earmark_left_inr(); room = G.month_room_inr(); prod = G.production_room_inr()
        assert left == 0.0 and all(math.isfinite(x) for x in (room, prod)), (spent, left, room, prod)
        assert room <= G.cap_inr(), "0 is no sum kept back, never a room above the month's cap"


def _sources():
    for top in ("whatifs", "tools"):
        for d, _subs, files in os.walk(os.path.join(ROOT, top)):
            for f in files:
                if f.endswith(".py"): yield os.path.join(d, f)


def test_no_reader_divides_by_it_or_reads_its_zero_as_no_limit():
    """Every place the cell's name stands in the code: a key of core.DEFAULTS, or the first word of an S(...) read whose value is only SUBTRACTED
    or subtracted from (through a plain `x if c else S(...)` at most) - never divided by, never tested for truth, never compared, so 0 can only mean "nothing kept back"."""
    readers = []
    for path in _sources():
        try: tree = ast.parse(open(path, encoding="utf-8").read())
        except SyntaxError: continue
        parent = {}
        for node in ast.walk(tree):
            for ch in ast.iter_child_nodes(node): parent[ch] = node
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Constant) and node.value == CELL): continue
            where = f"{os.path.relpath(path, ROOT)}:{node.lineno}"
            up = parent.get(node)
            if isinstance(up, ast.Dict) and node in up.keys and path.endswith(os.path.join("whatifs", "core.py")): continue
            assert isinstance(up, ast.Call) and getattr(up.func, "id", getattr(up.func, "attr", "")) == "S" and up.args and up.args[0] is node, f"{where}: the cell is read another way than S(...)"
            call, at = up, parent.get(up)
            while isinstance(at, ast.IfExp) and call is not at.test: call, at = at, parent.get(at)
            assert isinstance(at, ast.BinOp) and isinstance(at.op, ast.Sub), f"{where}: the cell is used otherwise than in a subtraction ({type(at).__name__})"
            readers.append(where)
    assert readers, "the cell is read somewhere (else this test looks at nothing)"
