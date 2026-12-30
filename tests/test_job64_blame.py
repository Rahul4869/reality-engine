"""Job 64 part 5 (24 Dec 2026): a silent week names only what really stopped a film; an error caught on purpose (a seller's price that could not be read) is never the cause. Offline."""
import re
from whatifs import core, manage as MG, scout as SC, silence as SIL
from tests.test_years_24dec import H, T24, _at, _quiet_days, _z, live, record      # noqa: F401 - fixtures and helpers


def _named(f): return re.findall(r'File "([^"]*?/(?:whatifs|tools)/[^"]+\.py)"', f.read_text(encoding="utf-8").replace("\\", "/"))


def test_a_price_the_seller_did_not_list_is_no_cause_of_the_silent_week(live, setting, monkeypatch, record):
    """fal's list no longer holds a model we buy: scout counts it at the price of before, on purpose. The silent week names no file, so no repair is bought for scout.py."""
    setting("RESUMED_AT", _z(T24)); monkeypatch.setenv("FAL_KEY", "made-up"); monkeypatch.setattr(SC, "fal_prices", lambda ids: {})
    assert _quiet_days((0, 97), record) == [97]
    red = record.with_name("red97.txt"); assert "nothing went public" in red.read_text(encoding="utf-8") and _named(red) == [], red.read_text(encoding="utf-8")


def test_a_fault_in_a_step_that_makes_no_film_is_not_named_either(live, setting, monkeypatch, record):
    """A mistake of ours in the step that reads today's prices did not stop a film: the silent week's record names no file."""
    setting("RESUMED_AT", _z(T24)); monkeypatch.setattr(SC, "prices", lambda now=None: {}["a cell"])
    assert _quiet_days((0, 97), record) == [97]; assert _named(record.with_name("red97.txt")) == []


def test_only_the_steps_that_make_or_send_out_a_film_are_named(monkeypatch, tmp_path):
    f = tmp_path / "e.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(f)); monkeypatch.setattr(core, "crash_file", lambda: str(f)); monkeypatch.setattr(SIL, "crash_file", lambda: str(f))
    tb = lambda name: f'Traceback (most recent call last):\n  File "/r/whatifs/{name}.py", line 1, in x\nKeyError: \'a\''
    monkeypatch.setattr(core, "FAULTS", []); core.FAULTS.extend([("today's prices were not read: 'a'", tb("scout")), ("Shorts dispatch skipped: 'a'", tb("shorts2")), ("release settle skipped: 'a'", tb("release"))]); monkeypatch.setattr(SIL, "FAULTS", core.FAULTS)
    SIL.red("said"); text = f.read_text(encoding="utf-8"); assert "whatifs/scout.py" not in text and text.rstrip().endswith("KeyError: 'a'")
    assert text.index("whatifs/release.py") < text.index("whatifs/shorts2.py"), "the Shorts' own step last: the bot mends the file named last"
    core.FAULTS[:] = [core.FAULTS[0]]; SIL.red("said"); assert "/whatifs/" not in f.read_text(encoding="utf-8")
