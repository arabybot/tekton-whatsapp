#!/usr/bin/env bash
# The task on a real Tekton in a kind cluster, with a stand-in for ArabyBot's API on this machine.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
task=$here/task/whatsapp-notify/1.0.0
got=$(mktemp)

kind create cluster --wait 120s
kubectl apply -f https://github.com/tektoncd/pipeline/releases/latest/download/release.yaml > /dev/null
kubectl -n tekton-pipelines rollout status deployment/tekton-pipelines-controller deployment/tekton-pipelines-webhook --timeout=240s

host=$(docker network inspect kind -f '{{range .IPAM.Config}}{{println .Gateway}}{{end}}' | grep -m1 -F .)
python3 "$here/tests/standin.py" 8080 "$got" &
standin=$!
trap 'kill "$standin"' EXIT

# a namespace that refuses any pod with more rights than it needs
kubectl create namespace ci
kubectl label namespace ci pod-security.kubernetes.io/enforce=baseline
kubectl config set-context --current --namespace ci
kubectl create secret generic arabybot --from-literal=key=abk_test
kubectl create secret generic wrong --from-literal=key=abk_wrong
sed "s|https://app.arabybot.com/api/v1|http://$host:8080/api/v1|" "$task/whatsapp-notify.yaml" | kubectl apply -f -

start() { # <name> <the build's command> <secret> [the first lines of the finally task]
  sed -e "s|echo \"your build\"|$2|" -e "s|value: build_result|value: build_result\n        - {name: secret, value: $3}|" -e "s|^    - name: whatsapp\$|${4:-    - name: whatsapp}|" "$task/samples/notify-at-the-end.yaml" | kubectl apply -f -
  kubectl create -f - <<YAML
apiVersion: tekton.dev/v1
kind: PipelineRun
metadata: {name: $1}
spec: {pipelineRef: {name: shop}, params: [{name: revision, value: 'main "4f1c"'}]}
YAML
}
ended() { # <name> <True or False>
  kubectl wait pipelinerun "$1" --for="condition=Succeeded=$2" --timeout=240s || { kubectl get pods; kubectl logs -l "tekton.dev/pipelineRun=$1" --all-containers --tail=30; exit 1; }
}

start passes "exit 0" arabybot; ended passes True
start fails "exit 1" arabybot; ended fails False
start refused "exit 0" wrong; ended refused False
start lenient "exit 0" wrong "    - name: whatsapp\n      onError: continue"; ended lenient True
cat "$got"

python3 - "$got" <<'PY'
import json, sys
got = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8")]
assert [(m["to"], m["variables"]) for m in got] == [
    (to, ["[%s] shop" % status, 'main "4f1c", run ' + run]) for status, run in (("PASSED", "passes"), ("FAILED", "fails")) for to in ("201001234567", "966501234567")
], got
assert len({m["reference"] for m in got}) == 4
print("Both runs reached WhatsApp, and the wrong key failed the pipeline only where it should.")
PY
