"""Offline proof: service tests + manifest-lint on the good manifest + planted bad fixtures. Prints N/N."""
import io
import pathlib
import sys
import unittest

import manifest_lint

ROOT = pathlib.Path(__file__).resolve().parent
GOOD = ["k8s/deployment.yaml", "Dockerfile"]


def _service_tests():
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_service.py")
    res = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    return res.testsRun - len(res.failures) - len(res.errors), res.testsRun


def _lint_counts():
    good_ok = sum(1 for g in GOOD if (lambda r: r[0] > 0 and not r[1])(manifest_lint.lint_file(str(ROOT / g))))
    fixtures = sorted((ROOT / "fixtures").iterdir())
    caught = 0
    for f in fixtures:
        want = f.name.replace("Dockerfile.", "").split("-")[0]
        seen, found = manifest_lint.lint_file(str(f))
        if seen > 0 and {r for r, _ in found} == {want}:
            caught += 1
    return good_ok, len(GOOD), caught, len(fixtures)


def results():
    sp, st = _service_tests()
    gp, gt, bc, bt = _lint_counts()
    return (
        "| check | result |\n|---|---|\n"
        f"| service tests passed | {sp}/{st} |\n"
        f"| good manifests pass manifest-lint | {gp}/{gt} |\n"
        f"| planted bad fixtures caught with the named rule | {bc}/{bt} |"
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print("evaluate: unexpected argument: " + sys.argv[1], file=sys.stderr)
        sys.exit(2)
    out = results()
    print(out)
    import re
    sys.exit(0 if all(a == b for a, b in re.findall(r"\| (\d+)/(\d+) \|", out)) else 1)
