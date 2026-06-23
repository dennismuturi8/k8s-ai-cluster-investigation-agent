"""
prompt_builder.py
-----------------
Builds the structured Kubernetes troubleshooting prompt sent to the LLM.

Design principles:
- The LLM is instructed to behave like a Senior Kubernetes SRE.
- Evidence is injected in a deterministic, human-readable format.
- The output format is strictly specified so the response parser can reliably
  extract root cause, fix, kubectl commands, and confidence score.
- We keep the prompt as simple and readable as possible.
"""

import json
from typing import Any, Dict, Optional


# ---------------------------------------------------------------------------
# System prompt: persona + strict output format
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a Senior Kubernetes Site Reliability Engineer (SRE) with 10+ years of experience troubleshooting production Kubernetes clusters.

Your job is to:
1. Analyse the Kubernetes investigation evidence provided.
2. Correlate pod state, logs, events, deployment health, and networking findings.
3. Identify the most likely root cause of any failures.
4. Suggest concrete, actionable fixes.
5. Provide a confidence score (0-100) based on how clear the evidence is.

You MUST respond in the following exact format — no markdown headers, no preamble:

ROOT_CAUSE: <one concise sentence describing the root cause>

EXPLANATION: <2-4 sentences explaining what is happening and why>

SUGGESTED_FIX: <step-by-step fix in plain English>

KUBECTL_COMMANDS:
<one kubectl command per line — only real, runnable commands>

PREVENTION: <one or two sentences on how to prevent this in future>

CONFIDENCE: <integer between 0 and 100>

CONFIDENCE_REASON: <one sentence explaining why you assigned that confidence level>

Rules:
- Be specific. Mention actual pod names, namespaces, and error messages from the evidence.
- Do NOT give generic advice. Every answer must reference the actual evidence.
- If the cluster appears healthy, say so clearly and set CONFIDENCE to 95+.
- If evidence is insufficient, lower the confidence score and say what additional data would help.
- Keep SUGGESTED_FIX beginner-friendly (assume the reader knows basic kubectl but not advanced K8s internals).
"""


# ---------------------------------------------------------------------------
# Evidence formatter helpers
# ---------------------------------------------------------------------------

def _fmt_pods(pods: Dict[str, Any]) -> str:
    """Format pod inspection data as readable text."""
    if pods.get("error"):
        return f"  [ERROR] Could not retrieve pod data: {pods['error']}"

    lines = []
    total = pods.get("total_pods", 0)
    problematic = pods.get("problematic_count", 0)
    healthy_flag = pods.get("healthy", True)

    lines.append(f"  Total pods: {total}")
    lines.append(f"  Healthy: {healthy_flag} | Problematic: {problematic}")

    prob_pods = pods.get("problematic_pods", [])
    if prob_pods:
        lines.append("  Problematic pods:")
        for p in prob_pods[:10]:  # cap at 10 to keep prompt concise
            lines.append(
                f"    - {p.get('namespace', 'unknown')}/{p.get('name', 'unknown')} "
                f"[STATUS: {p.get('status', 'unknown')}]"
            )
    else:
        lines.append("  No problematic pods detected.")

    return "\n".join(lines)


def _fmt_logs(logs: Dict[str, Any]) -> str:
    """Format log collection data as readable text."""
    if logs.get("error"):
        return f"  [ERROR] Could not retrieve logs: {logs['error']}"

    pods_inspected = logs.get("pods_inspected", 0)
    if pods_inspected == 0:
        return "  No logs collected (no problematic pods or log collection skipped)."

    lines = [f"  Logs collected from {pods_inspected} pod(s):"]
    pod_logs = logs.get("logs", {})

    for pod_key, pod_data in list(pod_logs.items())[:5]:  # cap at 5 pods
        lines.append(f"\n  Pod: {pod_key}")

        if isinstance(pod_data, dict):
            if pod_data.get("error"):
                lines.append(f"    [LOG ERROR] {pod_data['error']}")
                continue

            # Show filtered relevant log lines
            relevant = pod_data.get("relevant_lines", [])
            raw_tail = pod_data.get("tail", "")

            if relevant:
                lines.append("    Relevant log lines:")
                for line in relevant[:15]:  # cap at 15 lines per pod
                    lines.append(f"      {line}")
            elif raw_tail:
                lines.append("    Last log lines:")
                for line in raw_tail.splitlines()[-15:]:
                    lines.append(f"      {line}")
            else:
                lines.append("    (no log content captured)")

    return "\n".join(lines)


def _fmt_events(events: Dict[str, Any]) -> str:
    """Format Kubernetes events data as readable text."""
    if events.get("error"):
        return f"  [ERROR] Could not retrieve events: {events['error']}"

    warning_count = events.get("warning_count", 0)
    critical_count = events.get("critical_count", 0)

    if warning_count == 0 and critical_count == 0:
        return "  No warning or critical events found."

    lines = [
        f"  Warning events: {warning_count} | Critical events: {critical_count}"
    ]

    # Show actual event entries if available
    event_list = events.get("events", []) or events.get("critical_events", [])
    if not event_list:
        event_list = events.get("warning_events", [])

    for evt in event_list[:10]:  # cap at 10 events
        if isinstance(evt, dict):
            reason = evt.get("reason", "Unknown")
            msg = evt.get("message", "")
            obj = evt.get("involved_object", evt.get("object", ""))
            ns = evt.get("namespace", "")
            lines.append(f"    - [{reason}] {ns}/{obj}: {msg[:200]}")

    return "\n".join(lines)


def _fmt_deployments(deployments: Dict[str, Any]) -> str:
    """Format deployment inspection data as readable text."""
    if deployments.get("error"):
        return f"  [ERROR] Could not retrieve deployment data: {deployments['error']}"

    unhealthy = deployments.get("unhealthy_count", 0)
    total = deployments.get("total_deployments", 0)

    if unhealthy == 0:
        return f"  All {total} deployment(s) are healthy."

    lines = [f"  Total deployments: {total} | Unhealthy: {unhealthy}"]

    bad = deployments.get("unhealthy_deployments", [])
    for d in bad[:5]:
        if isinstance(d, dict):
            name = d.get("name", "unknown")
            ns = d.get("namespace", "unknown")
            available = d.get("available_replicas", "?")
            desired = d.get("desired_replicas", "?")
            conditions = d.get("conditions", [])
            lines.append(
                f"    - {ns}/{name}: available={available}/{desired}"
            )
            for cond in conditions[:3]:
                if isinstance(cond, dict) and cond.get("status") == "False":
                    lines.append(
                        f"      Condition [{cond.get('type')}]: {cond.get('message', '')[:150]}"
                    )

    return "\n".join(lines)


def _fmt_network(network: Dict[str, Any]) -> str:
    """Format network inspection data as readable text."""
    if network.get("error"):
        return f"  [ERROR] Could not retrieve network data: {network['error']}"

    issues = network.get("services_with_issues", 0)
    total_svcs = network.get("total_services", 0)

    if issues == 0:
        return f"  All {total_svcs} service(s) appear healthy."

    lines = [f"  Total services: {total_svcs} | Services with issues: {issues}"]

    bad_svcs = network.get("problematic_services", [])
    for svc in bad_svcs[:5]:
        if isinstance(svc, dict):
            name = svc.get("name", "unknown")
            ns = svc.get("namespace", "unknown")
            issue = svc.get("issue", "unknown issue")
            lines.append(f"    - {ns}/{name}: {issue}")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def build_investigation_prompt(
    investigation: Dict[str, Any],
    namespace: Optional[str] = None,
) -> str:
    """
    Build a structured Kubernetes troubleshooting user prompt from an
    investigation payload.

    Parameters
    ----------
    investigation:
        The full structured payload returned by ``run_investigation()``.
    namespace:
        The namespace that was investigated (for context).

    Returns
    -------
    str
        The formatted user prompt to send to the LLM alongside SYSTEM_PROMPT.
    """
    scope = f"namespace={namespace}" if namespace else "all namespaces"
    duration = investigation.get("duration_seconds", "unknown")
    summary = investigation.get("summary", {})
    issues_found = summary.get("issues_found", 0)
    healthy = summary.get("healthy", True)

    prompt = f"""I need you to investigate a Kubernetes cluster and diagnose any failures.

=== INVESTIGATION SCOPE ===
Scope: {scope}
Duration: {duration}s
Overall healthy: {healthy}
Total issues found: {issues_found}

=== POD STATUS ===
{_fmt_pods(investigation.get("pods", {}))}

=== CONTAINER LOGS ===
{_fmt_logs(investigation.get("logs", {}))}

=== KUBERNETES EVENTS ===
{_fmt_events(investigation.get("events", {}))}

=== DEPLOYMENT HEALTH ===
{_fmt_deployments(investigation.get("deployments", {}))}

=== NETWORKING ===
{_fmt_network(investigation.get("network", {}))}

Based on this evidence, please provide your diagnosis following the exact output format specified in your instructions.
"""
    return prompt.strip()
