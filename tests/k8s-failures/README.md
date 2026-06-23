# Kubernetes Failure Test Scenarios

This directory contains intentional Kubernetes failure manifests used to validate that the AI Kubernetes Agent correctly diagnoses real cluster problems.

All manifests deploy to the `k8s-tests` namespace to keep your cluster clean.

---

## Prerequisites

```bash
# Verify kubectl is configured
kubectl cluster-info

# Create the test namespace (manifests include it, but just in case)
kubectl create namespace k8s-tests --dry-run=client -o yaml | kubectl apply -f -
```

---

## Scenario 1 — CrashLoopBackOff (Missing Env Var)

**File:** `01-crash-loop.yaml`

**What it does:** Deploys a pod that references a Secret that doesn't exist. The container fails to start because `DATABASE_URL` is missing.

**Expected AI diagnosis:**
```
Root Cause: Missing required environment variable (DATABASE_URL)
Fix: Create the Secret 'app-secrets' with the 'database-url' key
```

```bash
# Apply
kubectl apply -f 01-crash-loop.yaml

# Watch the pod status (should become CrashLoopBackOff within ~30s)
kubectl get pods -n k8s-tests -w

# Trigger investigation (select k8s-tests namespace or all)
# Click "Investigate Cluster" in the dashboard

# Cleanup
kubectl delete -f 01-crash-loop.yaml
```

---

## Scenario 2 — ImagePullBackOff (Invalid Image Tag)

**File:** `02-image-pull-backoff.yaml`

**What it does:** Deploys a pod with a non-existent image tag. Kubernetes can't pull the image.

**Expected AI diagnosis:**
```
Root Cause: Container image tag does not exist / cannot be pulled
Fix: Update the deployment image to a valid tag (e.g. nginx:1.25-alpine)
```

```bash
# Apply
kubectl apply -f 02-image-pull-backoff.yaml

# Watch — pod should show ErrImagePull then ImagePullBackOff
kubectl get pods -n k8s-tests -w

# Trigger investigation in the dashboard

# Cleanup
kubectl delete -f 02-image-pull-backoff.yaml
```

---

## Scenario 3 — OOMKilled (Memory Limit Exceeded)

**File:** `03-oomkilled.yaml`

**What it does:** Deploys a container with a 6Mi memory limit that immediately tries to allocate ~64MB. The Linux OOM killer terminates it repeatedly.

**Expected AI diagnosis:**
```
Root Cause: Container terminated because it exceeded its memory limit (OOMKilled)
Fix: Increase memory limits in the Deployment spec
```

```bash
# Apply
kubectl apply -f 03-oomkilled.yaml

# Watch — pod should show OOMKilled exit reason
kubectl get pods -n k8s-tests -w
kubectl describe pod -l app=oom-killed-demo -n k8s-tests

# Trigger investigation in the dashboard

# Cleanup
kubectl delete -f 03-oomkilled.yaml
```

---

## Scenario 4 — Service Selector Mismatch (No Endpoints)

**File:** `04-service-selector-mismatch.yaml`

**What it does:** Deploys pods with label `app: backend`, but the Service selector targets `app: frontend`. The Service has zero endpoints — traffic never reaches the pods.

**Expected AI diagnosis:**
```
Root Cause: Service selector does not match pod labels (no endpoints)
Fix: Update service selector from 'app: frontend' to 'app: backend'
```

```bash
# Apply
kubectl apply -f 04-service-selector-mismatch.yaml

# Verify pods are Running but service has no endpoints
kubectl get pods -n k8s-tests -l scenario=selector-mismatch
kubectl get endpoints selector-mismatch-svc -n k8s-tests
# → Should show "<none>" or empty addresses

# Trigger investigation in the dashboard

# Cleanup
kubectl delete -f 04-service-selector-mismatch.yaml
```

---

## Run All Scenarios

```bash
# Apply all at once
kubectl apply -f tests/k8s-failures/

# Wait ~60 seconds for failures to manifest, then investigate in the dashboard

# Clean up everything
kubectl delete -f tests/k8s-failures/
kubectl delete namespace k8s-tests
```

---

## Tips

- The `k8s-tests` namespace keeps failures isolated from your real workloads.
- The AI agent inspects **all namespaces** by default — select a specific cluster from the dashboard to target.
- For the selector mismatch scenario (04), the pods will be `Running` — the AI needs to correlate service endpoints with pod labels to detect the issue.
