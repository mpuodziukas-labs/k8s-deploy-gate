# SPEC: k8s-deploy-gate

A stdlib static linter for Kubernetes manifests and Dockerfiles, a tiny synthetic service to lint, and an offline check that the linter names the planted rule on 10 planted fixtures.

## Problem
Manifests can ship with no probes, no resource limits, a root user or a `:latest` image. A linter that reads files with no cluster can flag those patterns in files before anyone applies them. This repo measures that on a small synthetic set and states what it does not show.

## Non-goals
- Not a claim that deploys are safe or that outages are prevented. It reads files; it does not run a cluster.
- No Kubernetes API schema validation, no NetworkPolicy, RBAC or image-signature checks.
- The service in `app.py` and the manifests are a synthetic example, not production code or client data.

## Requirements
Each requirement names the command whose output decides it. A test covers a requirement with the tag `covers: R<n>` in a comment. Test counts are for the full suite of 35 tests.

- **R1** `evaluate.py` prints a three-row table and exits 0 only when every row is complete. Oracle: `python3 evaluate.py` prints `| service tests passed | 6/6 |`, `| good manifests pass manifest-lint | 2/2 |` and `| planted bad fixtures caught with the named rule | 10/10 |`; `python3 -m pytest -q -k "nonvacuous or evaluate_prints_three_rows"` ends with `2 passed, 33 deselected`.
- **R2** The service answers `/health` 200, `/ready` 200 or 503, `/api/sum` 200 with the sum or 400 on bad input, and 404 elsewhere. Oracle: `python3 -m unittest discover -s tests -p test_service.py` ends with `Ran 6 tests` and `OK`.
- **R3** The good files (`k8s/deployment.yaml`, `Dockerfile`) produce no findings, the parser reads the real structure of the deployment, and the Dockerfile has more than one stage. Oracle: `python3 manifest_lint.py k8s/deployment.yaml Dockerfile` prints nothing and exits 0; `python3 -m pytest -q -k "good_file or parser_reads or multistage"` ends with `4 passed, 31 deselected`.
- **R4** Each of the 10 fixtures trips exactly the rule in its file name, no more and no fewer. Oracle: `python3 manifest_lint.py fixtures/K8S001-no-liveness.yaml` prints `fixtures/K8S001-no-liveness.yaml: K8S001 container app: no livenessProbe` and exits 1; `python3 -m pytest -q -k fixture_trips_exactly` ends with `10 passed, 25 deselected`.
- **R5** Exit codes: 0 clean, 1 findings, 2 when nothing lintable was found, so an empty file is not a pass. Oracle: `python3 -m pytest -q -k "cli_exit_codes or empty_input"` ends with `2 passed, 33 deselected`.
- **R6** Disabling any one of the six Kubernetes rules changes the evaluate result, so the table is not insensitive to a removed rule. Oracle: `python3 -m pytest -q -k mutant_disabled_rule` ends with `6 passed, 29 deselected`. The two Dockerfile rules are covered by R4 fixtures, not by a mutant.
- **R7** `smoke-kind.sh` prints `SKIPPED: kind not installed` and exits 0 when the tools are missing. Oracle: `python3 -m pytest -q -k smoke_script_skips` ends with `1 passed, 34 deselected`. The kind deploy path itself has no test here (see Limits).
- **R8** The results table in README.md equals the current `evaluate.py` output, and the README scopes its claim to a static linter on the planted fixtures and points to this file. Oracle: `python3 -m pytest -q -k "readme"` ends with `2 passed, 33 deselected`.
- **R9** Every requirement in this file is covered by a tagged test and every tag names a requirement; the test command fails otherwise. Oracle: `python3 tools/spec_trace.py SPEC.md tests` prints `spec-trace: GREEN requirements covered 9/9`.

## Edge cases
| case | expected | requirement |
|---|---|---|
| file with only a comment | exit 2, `NOTHING TO LINT` | R5 |
| `runAsUser: 0` | K8S004 | R4 |
| non-root not set | K8S004 | R4 |
| untagged image | K8S005 | R4 |
| Dockerfile with no `USER` | DKR001 | R4 |
| Dockerfile `FROM` with `:latest` | DKR002 | R4 |
| `/ready` while not ready | 503 | R2 |

## Failure modes (pre-mortem)
| cause | check |
|---|---|
| a rule is disabled and the table does not change | R6 mutants |
| the linter reads nothing and reports clean | R5 exit 2 on empty input; R1 requires nonzero counts |
| README number drifts | R8 compares the table to the run output |
| a fixture trips two rules or a different one | R4 requires the exact rule set |
| the kind job in CI is the only proof of a real deploy | stated under Limits; no requirement claims it |

## Latency budget
`python3 evaluate.py`: under 2 seconds. `python3 -m pytest -q`: the service tests start local servers; the suite is a few seconds on a quiet machine.

## Traceability
`python3 tools/spec_trace.py --table` prints the requirement-to-test map. `python3 -m pytest -q` runs `tests/test_spec_trace.py`, which fails on any uncovered requirement or unknown tag.

## Limits
- Static structure only: no cluster run, no API schema validation, no proof a probe path answers.
- The evidence is 10 planted single-defect fixtures and 2 good files, all written by the repo author. It shows the linter names those planted rules, not that it catches defects in other people's manifests.
- The kind smoke path (`bash smoke-kind.sh` with docker, kind, kubectl and curl) was not run to produce this spec: kind is not installed on the machine that built it. Its only local proof is the skip path (R7). The CI workflow has a separate `kind` job; nothing in this file claims its result.
- The YAML parser handles a subset (block maps and lists, scalars, comments, `---`); anchors and multi-line strings are not supported.
- Only workload kinds (Deployment, StatefulSet, DaemonSet, Job, ReplicaSet) are linted. Six manifest rules and two Dockerfile rules; passing means those rules hold.
