import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import manifest_lint

FIXTURES = sorted((ROOT / "fixtures").iterdir())


# covers: R1
def test_evaluate_prints_three_rows_and_exits_zero():
    p = subprocess.run([sys.executable, str(ROOT / "evaluate.py")], capture_output=True, text=True, cwd=ROOT)
    assert p.returncode == 0, p.stdout
    assert "| planted bad fixtures caught with the named rule | 10/10 |" in p.stdout
    assert "| good manifests pass manifest-lint | 2/2 |" in p.stdout


# covers: R3
@pytest.mark.parametrize("good", ["k8s/deployment.yaml", "Dockerfile"])
def test_good_file_has_no_findings(good):
    seen, found = manifest_lint.lint_file(str(ROOT / good))
    assert seen > 0 and found == []


# covers: R4
@pytest.mark.parametrize("fixture", FIXTURES, ids=[f.name for f in FIXTURES])
def test_fixture_trips_exactly_its_named_rule(fixture):
    want = fixture.name.replace("Dockerfile.", "").split("-")[0]
    seen, found = manifest_lint.lint_file(str(fixture))
    assert seen > 0
    assert {r for r, _ in found} == {want}


# covers: R8
def test_readme_scopes_the_claim_to_a_static_linter_on_the_fixtures():
    text = (ROOT / "README.md").read_text()
    assert "catches them offline before deploy" not in text
    assert "static linter" in text and "10 planted" in text
    assert "SPEC.md" in text
