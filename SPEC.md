# Spec

Goal: a gate that checks Docker and Kubernetes manifests for probes, resource limits, non-root and pinned image tags before deploy.

## Commands

| step | command | what it proves |
|---|---|---|
| oracle | `python3 evaluate.py` | the gate verdicts on the bundled fixtures match the expected ones, and the README table equals the evaluator output |
| tests | `make test` | the steps in the Makefile test target pass; it prints `need: pip install pytest` and exits 1 when pytest is missing |
| mutants | `make mutants` | exit 1 if any mutant survives or if fewer than 3 are defined |
| regen | `make regen` | nothing is generated, a cold clone stays clean |
| check | `make check` | every tracked python file compiles and SPEC.md exists |

Limits: see the README.
