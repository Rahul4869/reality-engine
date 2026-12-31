"""U1 fix 177 (b) (open issue 197): THE HEAD OF CRAFT IS TOLD THE TRUTH. A technique is taken in for the whole channel: the intake prompt says the
channel makes drawn what-if stories told by one narrator, long films and upright Shorts (30 Dec 2026: the trial format is retired) - and names no cast member.
Points 1-6 and the JSON it asks for are unchanged."""
from whatifs import craft as CR, show as SH

JSON_BEFORE = (' {"applies_when": "comma keywords from topics | formats", "status": "active|trial|parked|rejected", "value_case": "<= 60 words, honest", "hook_device": "",\n'
               '"first_3s_visual": "", "cut_rhythm": "", "sound_moment": "", "payoff_structure": ""}')


def test_the_intake_prompt_names_today_s_films_and_no_cast_member():
    p = CR.INTAKE_PROMPT
    assert p.startswith('You are the head of craft for <<CHANNEL>>, a channel of drawn what-if stories told by one narrator.\nIt makes long films and upright Shorts. ')
    assert not [w for w in ("courtroom", "recurring cast", "science") if w in p.split("Return JSON:", 1)[0].lower()]
    names = [c["name"] for c in SH.characters()]                                          # read from the bible the canon mirrors, never typed
    assert len(names) >= 3 and not [n for n in names if n.lower() in p.lower()], names


def test_the_six_points_and_the_json_are_unchanged():
    p = CR.INTAKE_PROMPT
    assert p.split("Return JSON:", 1)[1] == JSON_BEFORE
    assert all(f"\n{i}. " in p for i in range(1, 7)) and "Do NOT take it at face value. Reason it through:\n1. mechanism:" in p
