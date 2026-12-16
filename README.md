# k8s-deploy-gate

Shows: Docker and Kubernetes deployment hygiene: probes, limits, non-root and pinned tags checked before deploy. Run it in 60s: `python3 evaluate.py`.

<!-- if-then:begin sha=1bcbaaeb -->
Blocks a manifest with no probes, no limits, root user, latest tags or writable root.

| if | then | expect |
|---|---|---|
| you want to see the planted bad manifests each rejected with a named rule and exit 1 | run `python3 manifest_lint.py fixtures/*.yaml` | exit 1, last lines below |

```text
fixtures/K8S004-non-root-unset.yaml: K8S004 container app: must set runAsNonRoot true and not runAsUser 0
fixtures/K8S004-run-as-user-zero.yaml: K8S004 container app: must set runAsNonRoot true and not runAsUser 0
fixtures/K8S005-latest-tag.yaml: K8S005 container app: image 'k8s-deploy-gate:latest' is :latest or untagged
fixtures/K8S005-untagged-image.yaml: K8S005 container app: image 'k8s-deploy-gate' is :latest or untagged
fixtures/K8S006-writable-rootfs.yaml: K8S006 container app: readOnlyRootFilesystem must be true
```

| caught | limit |
|---|---|
| K8S001 no livenessProbe; K8S002 no readinessProbe; K8S003 no resource limits; K8S004 non-root unset; K8S004 runAsUser 0; K8S005 latest tag; K8S005 untagged image; K8S006 writable rootfs | Checks static structure only. It does not run a cluster, validate the Kubernetes API schema or prove a probe path answers. |

Exit 1 here is the gate holding this repo's own planted cases. It does not grade any other result.
<!-- if-then:end -->

Where this fits: NIST SP 800-53 Rev. 5 families Configuration Management; System and Information Integrity (family names only, no control text claimed). Sources in SOURCES.md.

A static linter for Kubernetes manifests and Dockerfiles (probes, limits, non-root, pinned tags) names the planted rule on 10 of 10 planted fixtures. It passes 2 of 2 good files. Command: `python3 evaluate.py`.

Spec: `SPEC.md` lists each requirement with its command and printed line; `python3 tools/spec_trace.py --table` shows which test covers which.

The failure it checks for is a manifest or Dockerfile that reaches review. It has no probes, no resource limits, a root user or a :latest tag. On the 10 planted single-defect fixtures here the linter names the planted rule each time; it reads files offline and runs no cluster.

## Ticket

| Field | Value |
|---|---|
| Ticket | k8s-deploy-gate 2026-10-25 |
| Status | LIVE |
| Severity of a false pass | A manifest with a missing probe, missing limits, a root container or a :latest tag is deployed because the gate printed all-N/N, and the outage it was meant to prevent happens in the cluster. |
| Scope (in) | Static lint of Kubernetes workload manifests and the Dockerfile (rules K8S001 to K8S006, DKR001, DKR002), plus the standard-library service tests. |
| Out of scope | Cluster behaviour, Kubernetes API schema validation, probe reachability, NetworkPolicy, RBAC and image signatures (see Limitations). |
| Owner | Michael Puodziukas, michael@puodziukas.dev |
| Opened | 2026-10-10 |
| Oracle | `python3 evaluate.py`, last line `\| planted bad fixtures caught with the named rule \| 10/10 \|`; `python3 mutants.py`, last line `mutants killed 24/24` |
| Dependencies | Runtime: Python 3 standard library only. Test: pytest. Optional smoke test: docker, kind, kubectl, curl. |
| Supported platforms | macOS (both oracles measured here, rc=0); Linux through the ubuntu-latest runner in .github/workflows/ci.yml (not measured here). |

## Selftest

`make selftest` runs the planted-bug check: each planted bug must make the tests fail.

## Quick start

```bash
python3 evaluate.py
python3 mutants.py
```

## Run it in 60 seconds

No docker, no cluster, no cloud account. Python 3 standard library plus pytest for the test suite.

```bash
python3 evaluate.py
python3 -m pip install --require-hashes -r requirements-dev.txt && python3 -m pytest -q
```

## Results

Exact output of `python3 evaluate.py` (a test fails if this table drifts from the code):

| check | result |
|---|---|
| service tests passed | 6/6 |
| good manifests pass manifest-lint | 2/2 |
| planted bad fixtures caught with the named rule | 10/10 |

## Normal procedure

1. From the repo root run `python3 evaluate.py`. It prints one table and exits with code zero when every count is N/N, code one when any count is short.
2. Read the three rows. "service tests passed" counts the standard-library tests in `tests/test_service.py` against `app.py`. "good manifests pass manifest-lint" counts `k8s/deployment.yaml` and `Dockerfile` linted clean. "planted bad fixtures caught with the named rule" counts files in `fixtures/` for which the linter reports exactly the rule named in the file name.
3. PASS means every row reads N/N, exactly as quoted here:

```text
| check | result |
|---|---|
| service tests passed | 6/6 |
| good manifests pass manifest-lint | 2/2 |
| planted bad fixtures caught with the named rule | 10/10 |
```

4. Run `python3 mutants.py` to prove the tests can fail. It copies the repo to a temporary directory, applies each planted edit to `app.py` or `manifest_lint.py`, and requires the matching tests to go red. PASS ends with `mutants killed 24/24`.

Lint a manifest yourself: `python3 manifest_lint.py k8s/deployment.yaml` (exit 0 clean, 1 findings, 2 nothing lintable found).

## Optional: kind cluster smoke test

```bash
bash smoke-kind.sh
```

With docker, kind, kubectl and curl installed it builds the image and creates a throwaway kind cluster. It applies `k8s/`, waits for rollout and curls `/health` through the Service. Without them it prints `SKIPPED: kind not installed` and exits 0. CI runs it in a separate job on a GitHub Actions runner.

## Abnormal procedure

| Symptom | Cause | Action | Oracle |
|---|---|---|---|
| `evaluate.py` exits with code one and a row is short | A fixture no longer trips exactly its named rule, or a lint rule changed | Run `python3 manifest_lint.py fixtures/K8S005-latest-tag.yaml` on the short fixture and compare the reported rule with the file name | `python3 evaluate.py` |
| `manifest_lint.py` exits with code two | No workload document found in the file (Deployment, StatefulSet, DaemonSet, Job, ReplicaSet) or the file is unreadable | Pass a workload manifest such as `k8s/deployment.yaml` | `python3 manifest_lint.py k8s/deployment.yaml` |
| "service tests passed" is short | `app.py` answers `/health`, `/ready` or `/api/sum` differently than `tests/test_service.py` expects | Read the failing assertion in `tests/test_service.py` and fix `app.py` or the test | `python3 evaluate.py` |
| `mutants.py` prints a LIVE line | A rule edit that the tests do not detect, which is a gap in `tests/test_proof.py` | Add or tighten a test until that line prints RED | `python3 mutants.py` |
| `mutants.py` prints `control FAIL` or `pattern matched` | The unmodified tests fail in the copy (for example pytest is missing), or the source line a mutant targets has moved | Run `python3 -m pip install --require-hashes -r requirements-dev.txt`, or update the pattern in `mutants.py` | `python3 mutants.py` |
| `smoke-kind.sh` prints SKIPPED | docker, kind, kubectl or curl is missing, or the docker daemon is not running | Install them, or read the result of the kind job in CI | CI log shows a line starting with PASS |

## Emergency procedure

The gate printed PASS but production disagrees: a manifest that passed ships with a defect.

1. Freeze: stop promoting manifests on the strength of this gate, and record the repo commit and the manifest that failed in production.
2. Replay: run `python3 manifest_lint.py` with the offending file as the argument. If it exits with code zero, copy the file into `fixtures/` as a single-defect file named after the rule it should trip. Add or fix the rule in `manifest_lint.py`, and add a mutant to `mutants.py`. Then run `python3 evaluate.py` and `python3 mutants.py` and expect every count N/N.
3. Tell: the owner (michael@puodziukas.dev) and every team that deploys through this gate. Name the missing rule and the Limitations item that covers it.

## Honesty Statement

The Results table above comes from the offline command only. The kind deploy path was not run to produce this README. It was skipped on the machine that built this repo because docker and kind are not installed there. Its only proof here is that the skip path exits 0 and says so (tested). The real deploy is exercised by the `kind` job in CI, not by anything in this table. The service and manifests are a tiny synthetic example, not production code or client data.

- The linter checks static structure. It does not run the cluster, validate against the Kubernetes API schema, or prove a probe path actually answers.
- The YAML parser handles the subset used here (block maps and lists, scalars, comments, `---`). Anchors, multi-line strings and complex flow syntax are not supported; JSON manifests are accepted.
- Only workload kinds (Deployment, StatefulSet, DaemonSet, Job, ReplicaSet) are linted, and `securityContext` is read from the pod and container only. No NetworkPolicy, RBAC or image-signature checks.
- Six manifest rules and two Dockerfile rules. Passing means these rules hold, nothing broader.
- `evaluate.py` lints only `k8s/deployment.yaml` and `Dockerfile` as its good examples; a manifest outside those files is checked only if you run `manifest_lint.py` on it.
- The pytest suite and the kind smoke test are not part of the evidence below and were not run for this restructuring.

## Architecture

| Path | Role | Lines |
|---|---|---|
| `app.py` | Standard-library HTTP service under test | 45 |
| `Dockerfile` | Multi-stage image, pinned base tag, non-root user | 13 |
| `evaluate.py` | The oracle: service tests, good manifests, planted fixtures, prints the table | 46 |
| `manifest_lint.py` | Linter with a small YAML-subset parser | 219 |
| `mutants.py` | Mutation check: edits copies of the source and requires red tests | 78 |
| `smoke-kind.sh` | Optional real deploy to a kind cluster | 29 |
| `k8s/deployment.yaml` | Good Deployment manifest | 50 |
| `k8s/service.yaml` | Service manifest | 10 |
| `k8s/kind-config.yaml` | kind cluster configuration | 4 |
| `tests/test_proof.py` | Proof tests: README matches output, counts, lint rules | 58 |
| `tests/test_service.py` | Service tests | 49 |
| `fixtures/` | Planted single-defect files | none: directory |

Data flow:

1. `evaluate.py` runs `tests/test_service.py` against `app.py`.
2. `evaluate.py` lints `k8s/deployment.yaml` and `Dockerfile` with `manifest_lint.py` and expects clean.
3. `evaluate.py` lints every file in `fixtures/` and requires exactly the rule named in the file name.
4. It prints the table and exits with code zero only when every count is N/N.
5. `mutants.py` edits copies of `app.py` and `manifest_lint.py` and requires `tests/` to go red.

## What is in the repo

- `app.py`: stdlib HTTP service with `/health`, `/ready` and `/api/sum?a=1&b=2`.
- `Dockerfile`: multi-stage, pinned base tag, non-root `USER 10001`.
- `k8s/`: Deployment (requests and limits, liveness and readiness probes, `runAsNonRoot`, `readOnlyRootFilesystem`), Service, kind cluster config.
- `manifest_lint.py`: stdlib linter with a minimal YAML-subset parser. Rules: K8S001 no liveness probe, K8S002 no readiness probe, K8S003 missing cpu or memory limits, K8S004 not provably non-root or uid 0. Also: K8S005 image `:latest` or untagged, K8S006 writable root filesystem, DKR001 Dockerfile final stage runs as root, DKR002 Dockerfile `FROM` is `:latest` or untagged.
- `fixtures/`: 10 planted single-defect files. The file name starts with the rule it must trip; the check requires exactly that rule, no more and no fewer.
- `smoke-kind.sh`: optional real deploy to a kind cluster and a curl of `/health`.

## Test and mutation evidence

Measured on 2026-10-25 on macOS by running both oracles from the repo root. Each exited with code zero (rc=0). Last line of `python3 evaluate.py`:

```text
| planted bad fixtures caught with the named rule | 10/10 |
```

Last line of `python3 mutants.py`:

```text
mutants killed 24/24
```

## Change log

| Date | Change | Oracle after |
|---|---|---|
| 2026-10-25 | Additive restructuring to the README standard: sections added, no old line altered | `python3 evaluate.py` last line `\| planted bad fixtures caught with the named rule \| 10/10 \|`; `python3 mutants.py` last line `mutants killed 24/24` |
| 2026-10-10 | First commits: service, manifest-lint, planted fixtures, kind smoke (date from the repo git log) | none: no oracle output was recorded for those commits |

## License

MIT, see [LICENSE](LICENSE).

Requirements: Python 3, pytest
