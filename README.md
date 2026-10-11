# k8s-deploy-gate

Kubernetes manifests ship with missing probes, missing resource limits, root containers or :latest tags, and nobody notices until an outage; this gate catches them offline before deploy.

## Run it in 60 seconds

```
python3 -m pip install pytest
python3 evaluate.py
python3 -m pytest -q
```

## Results

| bad caught | good passed |
|---|---|
| 1/1 | 1/1 |

## Honesty Statement

Synthetic data. Not production, not client data.

## Limitations

Small synthetic corpus. Replace before drawing conclusions.
