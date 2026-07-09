#!/bin/sh
# Kind's kubeconfig points the API server at 127.0.0.1:<host-port>, which is
# only reachable from the host itself, not from a sibling container. This
# container is attached to kind's own Docker network (see docker-compose.yml),
# so rewrite the server address to the control-plane container's internal
# hostname before starting the app. Non-kind contexts (remote clusters, etc.)
# are left untouched since their server address is already reachable normally.
set -e

SRC_KUBECONFIG="/root/.kube/config"
RUNTIME_KUBECONFIG="/root/.kube-container/config"

if [ -f "$SRC_KUBECONFIG" ]; then
  mkdir -p /root/.kube-container
  cp "$SRC_KUBECONFIG" "$RUNTIME_KUBECONFIG"

  CURRENT_CONTEXT=$(grep 'current-context:' "$SRC_KUBECONFIG" | awk '{print $2}')
  case "$CURRENT_CONTEXT" in
    kind-*)
      CLUSTER_NAME=$(echo "$CURRENT_CONTEXT" | sed 's/^kind-//')
      sed -i -E "s#server: https://127\.0\.0\.1:[0-9]+#server: https://${CLUSTER_NAME}-control-plane:6443#" "$RUNTIME_KUBECONFIG"
      ;;
  esac

  export KUBECONFIG="$RUNTIME_KUBECONFIG"
fi

exec "$@"
