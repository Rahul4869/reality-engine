"""T4 (job 26, ruling 1): his "Post it" never posts past the month's count. A KEPT Short (kept by the release rule or by its file's gate) goes out on
his word only while the month still owes a Short: when the Shorts made (and those being made) already fill the month's count, or the Short was made
in an earlier month, the release rule refuses it in plain words. The count is ONE helper (makeup.month_count): the push's rate and the first week's
carry ride on it. Fake mode, a fixed clock."""
import datetime as dt
import pytest
from whatifs import core, release as REL, shorts2 as SH, push as PU, makeup as MU, governor as G

NOW = dt.datetime(2026, 12, 12, 6, 0, tzinfo=dt.timezone.utc)
LOOK_FAIL = "below your look bar: 3 of 7 look points (70% needed) - weak on light, depth - after its free fix"


@pytest.fixture
def clock(monkeypatch, setting):
    for mod in (REL, SH, PU, MU, G): monkeypatch.setattr(mod, "now_utc", lambda: NOW)
    for k, v in (("SHORTS_PER_WEEK", "3"), ("SHORTS_PER_MONTH", "12"), ("PUSH_ON", "FALSE"), ("MAKEUP_CARRY", ""), ("SPLIT_ON", "FALSE")): setting(k, v)


def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def made(n, start=1, status="POSTED"):
    core.store().append("Specials", [{"ts": iso(NOW - dt.timedelta(hours=6 * (i + 1))), "id": f"SH20261212{start + i:04d}", "kind": "short", "status": status,
                                      "made": iso(NOW - dt.timedelta(hours=6 * (i + 1)) + dt.timedelta(minutes=20))} for i in range(n)])


def kept(sid="SH202612129999", at=NOW - dt.timedelta(hours=1)):
    st = core.store()
    st.append("Specials", [{"ts": iso(at), "id": sid, "kind": "short", "status": "FILE_HELD (short_look)", "made": iso(at), "file": "drive:fkept"}])
    st.append("Feature_Ledger", [{"ts": iso(at), "episode_id": sid, "stage": "short_file", "feature": "short_look", "status": "FAIL", "evidence": LOOK_FAIL}])
    return sid


def test_post_it_on_a_kept_short_is_refused_when_the_months_count_is_full(clock):
    made(12); sid = kept()
    why = REL.rule(sid, word=True)
    assert why.startswith("its place this month is taken"), why
    assert why == "its place this month is taken: 12 of 12 Shorts are made; posting it would make 13", why


def test_post_it_still_posts_while_the_month_owes_a_short(clock):
    made(11); sid = kept()
    assert REL.rule(sid, word=True) == ""


def test_a_make_up_being_made_counts_as_taken(clock):
    made(11)
    core.store().append("Specials", [{"ts": iso(NOW - dt.timedelta(minutes=10)), "id": "SH202612120050", "kind": "short", "status": SH.MAKING, "made": ""}])      # a make-up on its way
    sid = kept()
    assert REL.rule(sid, word=True).startswith("its place this month is taken"), REL.rule(sid, word=True)


def test_an_earlier_months_kept_short_is_refused(clock):
    sid = kept("SH202611289999", NOW - dt.timedelta(days=14))
    why = REL.rule(sid, word=True)
    assert why and "November" in why, why


def test_december_with_the_push_refuses_at_its_number(clock, setting):
    setting("PUSH_ON", "TRUE"); setting("PUSH_UNTIL", "2027-01-31"); setting("PUSH_SHORTS_PER_WEEK", "5")
    n = PU.terms(NOW, 3, 12)[1]; assert n == 18 and MU.month_count("2026-12", NOW) == n
    made(n - 1); sid = kept()
    assert REL.rule(sid, word=True) == ""
    made(1, start=80)
    assert REL.rule(sid, word=True) == f"its place this month is taken: {n} of {n} Shorts are made; posting it would make {n + 1}"
