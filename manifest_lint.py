"""manifest-lint: stdlib-only checks for Kubernetes workload manifests and Dockerfiles.

Usage: python3 manifest_lint.py FILE...   (exit 0 clean, 1 findings, 2 nothing to lint)
Rules: K8S001 no livenessProbe, K8S002 no readinessProbe, K8S003 missing cpu/memory limits,
K8S004 not provably non-root, K8S005 image :latest or untagged, K8S006 root filesystem writable,
DKR001 final stage runs as root, DKR002 FROM image :latest or untagged.
"""
import json
import os
import re
import sys

WORKLOADS = {"Deployment", "StatefulSet", "DaemonSet", "Job", "ReplicaSet"}


# ---- minimal YAML subset parser: block maps, block lists, scalars, [] {} , comments, --- ----
def _scalar(s):
    s = s.strip()
    if s == "":
        return None
    if s[0] in "\"'" and s[-1] == s[0] and len(s) >= 2:
        return s[1:-1]
    if s in ("[]", "{}"):
        return [] if s == "[]" else {}
    if s[0] == "[" and s[-1] == "]":
        return [_scalar(x) for x in s[1:-1].split(",") if x.strip()]
    if s in ("true", "True"):
        return True
    if s in ("false", "False"):
        return False
    if s in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def _strip_comment(line):
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i]
    return line


def _split_key(text):
    quote = None
    for i, ch in enumerate(text):
        if quote:
            quote = None if ch == quote else quote
        elif ch in "\"'":
            quote = ch
        elif ch == ":" and (i + 1 == len(text) or text[i + 1] == " "):
            return text[:i].strip().strip("\"'"), text[i + 1:].strip()
    return None


def _parse_block(lines, i, indent):
    if lines[i][1] == "-" or lines[i][1].startswith("- "):
        return _parse_seq(lines, i, indent)
    return _parse_map(lines, i, indent)


def _parse_map(lines, i, indent):
    out = {}
    while i < len(lines) and lines[i][0] == indent and not (lines[i][1] == "-" or lines[i][1].startswith("- ")):
        kv = _split_key(lines[i][1])
        if kv is None:
            raise ValueError(f"line not 'key: value': {lines[i][1]!r}")
        key, rest = kv
        i += 1
        if rest:
            out[key] = _scalar(rest)
        elif i < len(lines) and (lines[i][0] > indent or (lines[i][0] == indent and lines[i][1].startswith("- "))):
            out[key], i = _parse_block(lines, i, lines[i][0])
        else:
            out[key] = None
    return out, i


def _parse_seq(lines, i, indent):
    out = []
    while i < len(lines) and lines[i][0] == indent and (lines[i][1] == "-" or lines[i][1].startswith("- ")):
        rest = lines[i][1][1:].strip()
        if not rest:
            i += 1
            val, i = _parse_block(lines, i, lines[i][0])
            out.append(val)
        elif _split_key(rest) is not None and not rest.startswith(("[", "{", "\"", "'")):
            lines[i] = (indent + 2, rest)
            val, i = _parse_map(lines, i, indent + 2)
            out.append(val)
        else:
            out.append(_scalar(rest))
            i += 1
    return out, i


def parse_yaml(text):
    """Return a list of documents (one per '---' section)."""
    docs, cur = [], []
    for raw in text.splitlines() + ["---"]:
        if raw.strip() == "---":
            lines = cur
            cur = []
            if lines:
                docs.append(_parse_block(lines, 0, lines[0][0])[0])
            continue
        line = _strip_comment(raw).rstrip()
        if line.strip():
            cur.append((len(line) - len(line.lstrip(" ")), line.strip()))
    return docs


def load_docs(text):
    stripped = text.lstrip()
    if stripped.startswith("{"):
        return [json.loads(text)]
    return parse_yaml(text)


# ---- rules ----
def _tag_bad(image):
    if "@sha256:" in image:
        return False
    last = image.rsplit("/", 1)[-1]
    return ":" not in last or last.endswith(":latest")


def _k8s_findings(doc):
    out = []
    if not isinstance(doc, dict) or doc.get("kind") not in WORKLOADS:
        return out
    pod = (doc.get("spec") or {}).get("template", {}).get("spec") or {}
    pod_sc = pod.get("securityContext") or {}
    for c in pod.get("containers") or []:
        name = c.get("name", "?")
        sc = c.get("securityContext") or {}
        if "livenessProbe" not in c:
            out.append(("K8S001", f"container {name}: no livenessProbe"))
        if "readinessProbe" not in c:
            out.append(("K8S002", f"container {name}: no readinessProbe"))
        limits = (c.get("resources") or {}).get("limits") or {}
        if "cpu" not in limits or "memory" not in limits:
            out.append(("K8S003", f"container {name}: resources.limits needs cpu and memory"))
        nonroot = sc.get("runAsNonRoot", pod_sc.get("runAsNonRoot"))
        uid = sc.get("runAsUser", pod_sc.get("runAsUser"))
        if nonroot is not True or uid == 0:
            out.append(("K8S004", f"container {name}: must set runAsNonRoot true and not runAsUser 0"))
        if _tag_bad(str(c.get("image", ""))):
            out.append(("K8S005", f"container {name}: image {c.get('image')!r} is :latest or untagged"))
        if sc.get("readOnlyRootFilesystem") is not True:
            out.append(("K8S006", f"container {name}: readOnlyRootFilesystem must be true"))
    return out


def lint_manifest(text):
    """Return (workloads_seen, [(rule, message)])."""
    seen, found = 0, []
    for doc in load_docs(text):
        if isinstance(doc, dict) and doc.get("kind") in WORKLOADS:
            seen += 1
        found += _k8s_findings(doc)
    return seen, found


def lint_dockerfile(text):
    out, stages, user = [], 0, None
    for raw in text.splitlines():
        line = raw.strip()
        m = re.match(r"(?i)FROM\s+(?:--\S+\s+)?(\S+)(?:\s+AS\s+(\S+))?", line)
        if m:
            stages += 1
            user = None
            img = m.group(1)
            earlier = re.findall(r"(?im)^FROM\s+.*\s+AS\s+(\S+)", text)
            if img != "scratch" and img not in earlier and _tag_bad(img):
                out.append(("DKR002", f"FROM {img} is :latest or untagged"))
        u = re.match(r"(?i)USER\s+(\S+)", line)
        if u:
            user = u.group(1)
    if stages and (user is None or user.split(":")[0] in ("root", "0")):
        out.append(("DKR001", "final stage runs as root (no USER or USER root)"))
    return stages, out


def lint_file(path):
    """Return (units_seen, findings). units_seen is 0 when nothing lintable was found."""
    text = open(path, encoding="utf-8").read()
    if os.path.basename(path).startswith("Dockerfile"):
        return lint_dockerfile(text)
    return lint_manifest(text)


def main(argv):
    if not argv:
        print("usage: manifest_lint.py FILE...", file=sys.stderr)
        return 2
    bad = empty = 0
    for p in argv:
        seen, found = lint_file(p)
        if seen == 0:
            empty += 1
            print(f"{p}: NOTHING TO LINT (no workload or FROM found)")
        for rule, msg in found:
            bad += 1
            print(f"{p}: {rule} {msg}")
    if bad:
        return 1
    return 2 if empty else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
