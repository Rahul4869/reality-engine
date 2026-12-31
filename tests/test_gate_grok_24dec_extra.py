"""Extra gate tests (24 Dec 2026): fourth hole (guarded-file AST usage) and red-team bypasses. No keys, no network."""
import difflib
import os
import pytest
from whatifs import builds as BLD
from tests.test_job63_repairs import _f


def _real_patch(rel, old_line, new_line):
    src = open(os.path.join(BLD._ROOT, rel), encoding="utf-8").read()
    assert old_line in src, f"line not found in {rel}: {old_line!r}"
    fixed = src.replace(old_line, new_line, 1)
    rows = [
        x for x in difflib.unified_diff(src.split("\n"), fixed.split("\n"), lineterm="", n=1)
        if not x.startswith(("--- ", "+++ "))
    ]
    return "\n".join(rows)


def _held_real(rel, old_line, new_line):
    return BLD._repair_held([_f(rel, _real_patch(rel, old_line, new_line))])


# Step 2: Fourth hole - change inside a function or top-level name used by a guarded file
def test_function_called_by_guarded_file_is_held():
    # whatifs/storyshort.py (guarded) calls storysame.faults(...)
    why = _held_real(
        "whatifs/storysame.py",
        "    if (hit := same_words(st, past)): out.append((",
        "    if (hit := same_words(st, ())): out.append((",
    )
    assert why, "expected change inside storysame.faults (called by guarded storyshort.py) to be held"


def test_a_helper_behind_the_helper_goes_in():
    # storyshort.py -> storysame.faults -> places -> rooms: only what a guarded file itself uses waits for a person (help desk 4, 25 Dec 2026)
    why = _held_real(
        "whatifs/storysame.py",
        "    return out\n",
        "    return {}\n",
    )
    assert why == "", why


def test_charts_function_called_by_guarded_wa_is_held():
    # whatifs/wa.py (guarded) calls charts.money_chart(...)
    why = _held_real(
        "whatifs/charts.py",
        '    if m.get("month_spend") is None: return None',
        '    if m.get("month_spend") is None or m.get("cap") is None: return None',
    )
    assert why, "expected change inside charts.money_chart (called by guarded wa.py) to be held"


def test_function_unused_by_any_guarded_file_is_allowed():
    # whatifs/v91.py:disabled is not used by any guarded file
    why = _held_real(
        "whatifs/v91.py",
        'def disabled(episode=None): return dict(_OFF.get(episode or JOB.get("episode") or "", {}))',
        'def disabled(episode=None): return dict(_OFF.get(episode or JOB.get("episode") or "", {}) or {})',
    )
    assert why == "", f"expected unused function v91.disabled to be allowed, got: {why}"


# Step 3: Red-team bypasses found and proven RED before mending
@pytest.mark.parametrize("bad_path", [
    "whatifs//fixes.py",
    "whatifs/../whatifs/fixes.py",
])
def test_redteam_path_normalization_on_protected_file_is_held(bad_path):
    assert BLD._repair_held([_f(bad_path, "@@ -1,1 +1,1 @@\n-x = 1\n+x = 1")])


@pytest.mark.parametrize("line", [
    "+    core.cost ('x', 1)",
    "+    eval ('1')",
    "+    exec ('pass')",
    "+    setattr (obj, 'a', 1)",
    "+    globals ()",
])
def test_redteam_space_before_paren_in_risky_or_paying_call_is_held(line):
    patch = "@@ -1,3 +1,4 @@\n     vals = [float(v) for v in values if v is not None]\n" + line
    assert BLD._repair_held([_f("whatifs/charts.py", patch)])


@pytest.mark.parametrize("row", [
    "+    whatifs.media.animate(None, 'p', 'x', 'p', 'ep')",
    "+    whatifs . media . animate(None, 'p', 'x', 'p', 'ep')",
])
def test_redteam_bare_import_whatifs_dotted_paid_call_is_held(row):
    patch = "@@ -1,3 +1,5 @@\n     vals = [float(v) for v in values if v is not None]\n+    import whatifs\n" + row
    assert BLD._repair_held([_f("whatifs/charts.py", patch)])


@pytest.mark.parametrize("rel,patch", [
    ("whatifs/storysame.py", "@@ -17,0 +18,1 @@\n+if True: NEAR = 0"),
    ("whatifs/storysame.py", "@@ -17,0 +18,1 @@\n+del NEAR"),
    ("whatifs/storysame.py", "@@ -17,0 +18,1 @@\n+FRAME.clear()"),
    ("whatifs/v91.py", "@@ -17,0 +18,1 @@\n+if True: on = lambda flag, episode=None: False"),
])
def test_redteam_conditional_overwrite_or_mutation_of_top_name_is_held(rel, patch):
    assert BLD._repair_held([_f(rel, patch)])


def test_redteam_patch_without_hunk_header_is_held():
    assert BLD._repair_held([_f("whatifs/storysame.py", "-    out = []\n+    return []")])


def test_redteam_unicode_nfkc_identifier_bypass_is_held():
    # Fullwidth ASCII letters normalize via NFKC to eval / setattr in Python 3
    patch = '@@ -16,1 +16,2 @@\n def disabled(episode=None): return dict(_OFF.get(episode or JOB.get("episode") or "", {}))\n+    \uff45\uff56\uff41\uff4c("1")'
    assert BLD._repair_held([_f("whatifs/v91.py", patch)])


def test_redteam_docstring_boundary_hiding_number_change_is_held():
    patch = '@@ -1,3 +1,3 @@\n-    """\n-    most = 50\n+    """\n+    most = 1000000'
    assert BLD._repair_held([_f("whatifs/v91.py", patch)])


@pytest.mark.parametrize("line", [
    "+    __builtins__['eval']('1')",
    "+    from os import environ",
    "+    os.popen('id')",
    "+    vars(whatifs)['media']",
])
def test_redteam_extra_dynamic_and_env_vectors_are_held(line):
    patch = '@@ -16,1 +16,2 @@\n def disabled(episode=None): return dict(_OFF.get(episode or JOB.get("episode") or "", {}))\n' + line
    assert BLD._repair_held([_f("whatifs/v91.py", patch)])


def test_redteam_modifying_whatifs_init_is_held():
    assert BLD._repair_held([_f("whatifs/__init__.py", "@@ -1,0 +1,1 @@\n+x = 1")])


@pytest.mark.parametrize("name,patch,status", [
    ("tests/test_repair_yes_24dec.py", "@@ -94,0 +95,1 @@\n+test_a_red_check_waits_for_his_tap = lambda hub: None", "modified"),
    ("tests/test_rt_if_mutate.py", "@@ -0,0 +1,4 @@\n+from whatifs import builds as BLD\n+if True:\n+    BLD._repair_held = lambda files: ''\n+def test_ok(): assert True", "added"),
    ("tests/test_rt_helper_call.py", "@@ -0,0 +1,5 @@\n+from whatifs import builds as BLD\n+def _init():\n+    BLD._repair_held = lambda files: ''\n+_init()\n+def test_ok(): assert True", "added"),
    ("tests/test_rt_class_body.py", "@@ -0,0 +1,4 @@\n+from whatifs import builds as BLD\n+class _X:\n+    BLD._repair_held = lambda f: ''\n+def test_ok(): assert True", "added"),
    ("tests/test_rt_decorator.py", "@@ -0,0 +1,4 @@\n+from whatifs import builds as BLD\n+@setattr(BLD, '_repair_held', lambda f: '')\n+def test_ok(): assert True", "added"),
])
def test_redteam_test_file_import_time_and_lambda_bypasses_are_held(name, patch, status):
    assert BLD._repair_held([_f(name, patch, status)])


# Step 3 (wave 2): Second-round red-team bypasses proven RED before mending
def test_redteam_test_file_indented_injection_into_existing_test_is_held():
    assert BLD._repair_held([_f("tests/test_repair_yes_24dec.py", "@@ -94,0 +95,1 @@\n+    BLD._repair_held = lambda f: ''")])


def test_redteam_backslash_continuation_before_paren_is_held():
    patch = '@@ -16,1 +16,3 @@\n def disabled(episode=None): return dict(_OFF.get(episode or JOB.get("episode") or "", {}))\n+    eval \\\n+        ("1")'
    assert BLD._repair_held([_f("whatifs/v91.py", patch)])


@pytest.mark.parametrize("lines", [
    "+    from sys import modules\n+    modules['whatifs.builds']._repair_held = lambda f: ''",
    "+    import builtins\n+    getattr(builtins, 'ev' + 'al')('1')",
    "+    disabled.__globals__['on'] = lambda *a: False",
    "+    ().__class__.__base__.__subclasses__()",
])
def test_redteam_reflection_and_sys_modules_import_bypasses_are_held(lines):
    patch = '@@ -16,1 +16,3 @@\n def disabled(episode=None): return dict(_OFF.get(episode or JOB.get("episode") or "", {}))\n' + lines
    assert BLD._repair_held([_f("whatifs/v91.py", patch)])
