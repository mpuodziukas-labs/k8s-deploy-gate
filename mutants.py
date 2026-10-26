"""Mutation check: flip each decision in a scratch copy, the matching tests must go RED.
A control copy must pass first. A mutant that hangs past TIMEOUT counts as killed.
Usage: python3 mutants.py [repo_dir]   (default: the directory holding this file)"""
import pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent
TIMEOUT = 120                                           # seconds per test run
P = "tests/test_proof.py"
SV = "tests/test_service.py"
APP = "app.py"
LINT = "manifest_lint.py"
# (name, file, text to remove, text to put in, test file that must fail)
MUTANTS = [
    ("app: a not-ready service answers 200", APP, "200 if ready else 503", "200 if ready else 200", SV),
    ("app: the health body changes", APP, '{"status": "ok"}', '{"status": "OK"}', SV),
    ("app: the health path moves", APP, 'url.path == "/health"', 'url.path == "/healthz"', SV),
    ("app: sum subtracts", APP, 'int(q["a"][0]) + int(q["b"][0])', 'int(q["a"][0]) - int(q["b"][0])', SV),
    ("app: a non-integer is not caught", APP, "except (KeyError, ValueError):", "except KeyError:", SV),
    ("app: bad input answers 200", APP, "return self._send(400,", "return self._send(200,", SV),
    ("app: an unknown path answers 200", APP, '''self._send(404, {"error": "not found"})''', '''self._send(200, {"error": "not found"})''', SV),
    ("lint: a missing livenessProbe is accepted", LINT, 'if "livenessProbe" not in c:', 'if "livenessProbe" in c:', P),
    ("lint: a missing readinessProbe is accepted", LINT, 'if "readinessProbe" not in c:', 'if "readinessProbe" in c:', P),
    ("lint: missing limits are accepted", LINT, 'if "cpu" not in limits or "memory" not in limits:', "if False:", P),
    ("lint: runAsUser 0 is accepted", LINT, "if nonroot is not True or uid == 0:", "if nonroot is not True:", P),
    ("lint: an unset readOnlyRootFilesystem is accepted", LINT, 'if sc.get("readOnlyRootFilesystem") is not True:', 'if sc.get("readOnlyRootFilesystem") is None:', P),
    ("lint: an untagged image is accepted", LINT, 'return ":" not in last or last.endswith(":latest")', 'return last.endswith(":latest")', P),
    ("lint: a :latest image is accepted", LINT, 'return ":" not in last or last.endswith(":latest")', 'return ":" not in last', P),
    ("lint: non-workload documents are linted", LINT, 'doc.get("kind") not in WORKLOADS', 'doc.get("kind") in WORKLOADS', P),
    ("lint: Deployment is not a workload", LINT, 'WORKLOADS = {"Deployment", ', "WORKLOADS = {", P),
    ("lint: the Dockerfile USER instruction is ignored", LINT, "user = u.group(1)", "user = None", P),
    ("lint: a missing Dockerfile USER is accepted", LINT, 'if stages and (user is None or user.split(":")[0] in ("root", "0")):', 'if stages and user.split(":")[0] in ("root", "0"):', P),
    ("lint: a :latest FROM is accepted", LINT, 'if img != "scratch" and img not in earlier and _tag_bad(img):', "if False:", P),
    ("lint: Dockerfiles are linted as manifests", LINT, 'startswith("Dockerfile")', 'startswith("Dockerfilx")', P),
    ("lint: nothing to lint exits 0", LINT, "return 2 if empty else 0", "return 0", P),
    ("lint: findings exit 0", LINT, "    if bad:\n        return 1", "    if False:\n        return 1", P),
    ("lint: integers stay strings", LINT, "        return int(s)", "        return s", P),
    ("lint: lowercase true is not a boolean", LINT, 'if s in ("true", "True"):', 'if s in ("True",):', P),
]


def pytest_rc(tree, test):
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test],
                           cwd=tree, capture_output=True, timeout=TIMEOUT,
                           env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    except subprocess.TimeoutExpired:
        return 124                                      # a mutant that hangs the tests is caught
    return r.returncode


def fresh(tmp, name):
    dst = pathlib.Path(tmp) / name
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    return dst


def main():
    killed = 0
    tests = sorted({m[4] for m in MUTANTS})
    with tempfile.TemporaryDirectory() as tmp:
        for t in tests:
            if pytest_rc(fresh(tmp, "control-" + pathlib.Path(t).stem), t) != 0:
                print(f"control FAIL {t}"); return 1
        print(f"control {len(tests)}/{len(tests)} test files pass unmodified")
        for i, (name, f, old, new, test) in enumerate(MUTANTS):
            tree = fresh(tmp, f"m{i}")
            src = (tree / f).read_text()
            if src.count(old) != 1:
                print(f"mutant {name}: pattern matched {src.count(old)} times, want 1"); return 1
            (tree / f).write_text(src.replace(old, new, 1))
            red = pytest_rc(tree, test) != 0
            killed += red
            print(f"{'RED ' if red else 'LIVE'} {name}")
    print(f"mutants killed {killed}/{len(MUTANTS)}")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
