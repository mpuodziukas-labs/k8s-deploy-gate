import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import evaluate
import manifest_lint


# covers: R8
def test_readme_matches_output():
    assert evaluate.results() in (ROOT / "README.md").read_text(), "README results table drifted from evaluate.py"


# covers: R1, R4
def test_counts_are_nonvacuous_and_full():
    nums = [(int(a), int(b)) for a, b in re.findall(r"\| (\d+)/(\d+) \|", evaluate.results())]
    assert len(nums) == 3 and all(a == b and b >= 2 for a, b in nums)
    assert len(list((ROOT / "fixtures").iterdir())) >= 5


# covers: R3
def test_parser_reads_the_real_structure():
    doc = manifest_lint.parse_yaml((ROOT / "k8s/deployment.yaml").read_text())[0]
    c = doc["spec"]["template"]["spec"]["containers"][0]
    assert doc["spec"]["replicas"] == 2 and c["image"] == "k8s-deploy-gate:1.0.0"
    assert c["livenessProbe"]["httpGet"]["path"] == "/health"
    assert c["securityContext"]["capabilities"]["drop"] == ["ALL"]


# covers: R3
def test_dockerfile_is_multistage():
    assert (ROOT / "Dockerfile").read_text().count("\nFROM ") + 1 >= 2


# covers: R5
def test_empty_input_is_not_a_pass(tmp_path):
    p = tmp_path / "empty.yaml"
    p.write_text("# nothing here\n")
    assert subprocess.run([sys.executable, str(ROOT / "manifest_lint.py"), str(p)], capture_output=True).returncode == 2


# covers: R5
def test_cli_exit_codes():
    run = lambda f: subprocess.run([sys.executable, str(ROOT / "manifest_lint.py"), str(ROOT / f)], capture_output=True).returncode
    assert run("k8s/deployment.yaml") == 0
    assert run("fixtures/K8S001-no-liveness.yaml") == 1


# covers: R6
@pytest.mark.parametrize("rule", ["K8S001", "K8S002", "K8S003", "K8S004", "K8S005", "K8S006"])
def test_mutant_disabled_rule_is_noticed(monkeypatch, rule):
    real = evaluate.results()
    orig = manifest_lint._k8s_findings
    monkeypatch.setattr(manifest_lint, "_k8s_findings", lambda doc: [f for f in orig(doc) if f[0] != rule])
    assert evaluate.results() != real, f"disabling {rule} did not change the result"


# covers: R7
def test_smoke_script_skips_cleanly_without_tools(tmp_path):
    r = subprocess.run(["/bin/bash", str(ROOT / "smoke-kind.sh")], env={"PATH": str(tmp_path)}, capture_output=True, text=True)
    assert r.returncode == 0 and "SKIPPED: kind not installed" in r.stdout
