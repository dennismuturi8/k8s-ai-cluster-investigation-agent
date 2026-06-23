"""
kubernetes package — Kubernetes investigation layer.

Public exports:
    run_kubectl            — safe kubectl executor
    inspect_pods           — pod health inspection
    collect_logs           — log fetching for problematic pods
    analyze_events         — cluster event analysis
    inspect_deployments    — deployment rollout health
    inspect_network        — service / endpoint health
"""

from kubernetes.kubectl_executor import run_kubectl, KubectlResult
from kubernetes.pod_inspector import inspect_pods
from kubernetes.logs_collector import collect_logs
from kubernetes.events_analyzer import analyze_events
from kubernetes.deployment_inspector import inspect_deployments
from kubernetes.network_inspector import inspect_network

__all__ = [
    "run_kubectl",
    "KubectlResult",
    "inspect_pods",
    "collect_logs",
    "analyze_events",
    "inspect_deployments",
    "inspect_network",
]
