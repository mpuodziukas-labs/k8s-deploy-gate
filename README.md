# k8s-deploy-gate

A static linter for Kubernetes manifests and Dockerfiles (probes, limits, non-root, pinned tags) names the planted rule on 10 of 10 planted fixtures and passes 2 of 2 good files. Command: `python3 evaluate.py`.

The failure it checks for is a manifest or Dockerfile that reaches review with no probes, no resource limits, a root user or a :latest tag. On the 10 planted single-defect fixtures here the linter names the planted rule each time; it reads files offline and runs no cluster.

Spec: `SPEC.md` lists each requirement with its command and printed line; `python3 tools/spec_trace.py --table` shows which test covers which.

## Running the check

No docker, no cluster, no cloud account. Python 3 standard library plus pytest for the test suite.

```
python3 evaluate.py
python3 -m pip install pytest && python3 -m pytest -q
```

## Results

Exact output of `python3 evaluate.py` (a test fails if this table drifts from the code):

| check | result |
|---|---|
| service tests passed | 6/6 |
| good manifests pass manifest-lint | 2/2 |
| planted bad fixtures caught with the named rule | 10/10 |

## What is in the repo

- `app.py`: stdlib HTTP service with `/health`, `/ready` and `/api/sum?a=1&b=2`.
- `Dockerfile`: multi-stage, pinned base tag, non-root `USER 10001`.
- `k8s/`: Deployment (requests and limits, liveness and readiness probes, `runAsNonRoot`, `readOnlyRootFilesystem`), Service, kind cluster config.
- `manifest_lint.py`: stdlib linter with a minimal YAML-subset parser. Rules: K8S001 no liveness probe, K8S002 no readiness probe, K8S003 missing cpu or memory limits, K8S004 not provably non-root or uid 0, K8S005 image `:latest` or untagged, K8S006 writable root filesystem, DKR001 Dockerfile final stage runs as root, DKR002 Dockerfile `FROM` is `:latest` or untagged.
- `fixtures/`: 10 planted single-defect files. The file name starts with the rule it must trip; the check requires exactly that rule, no more and no fewer.
- `smoke-kind.sh`: optional real deploy to a kind cluster and a curl of `/health`.

Lint a manifest yourself: `python3 manifest_lint.py k8s/deployment.yaml` (exit 0 clean, 1 findings, 2 nothing lintable found).

## Optional: kind cluster smoke test

```
bash smoke-kind.sh
```

With docker, kind, kubectl and curl installed it builds the image, creates a throwaway kind cluster, applies `k8s/`, waits for rollout and curls `/health` through the Service. Without them it prints `SKIPPED: kind not installed` and exits 0. CI runs it in a separate job on a GitHub Actions runner.

## Limits

The Results table above comes from the offline command only. The kind deploy path was not run to produce this README: it was skipped on the machine that built this repo because docker and kind are not installed there. Its only proof here is that the skip path exits 0 and says so (tested). The real deploy is exercised by the `kind` job in CI, not by anything in this table. The service and manifests are a tiny synthetic example, not production code or client data.

- The linter checks static structure. It does not run the cluster, validate against the Kubernetes API schema, or prove a probe path actually answers.
- The YAML parser handles the subset used here (block maps and lists, scalars, comments, `---`). Anchors, multi-line strings and complex flow syntax are not supported; JSON manifests are accepted.
- Only workload kinds (Deployment, StatefulSet, DaemonSet, Job, ReplicaSet) are linted, and `securityContext` is read from the pod and container only. No NetworkPolicy, RBAC or image-signature checks.
- Six manifest rules and two Dockerfile rules. Passing means these rules hold, nothing broader.
