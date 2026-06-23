"""
AI reasoning layer.

Modules:
  prompt_builder       — Build structured SRE prompts from investigation payloads.
  llm_client           — HTTPX client for OpenRouter Chat Completions API.
  response_parser      — Parse structured LLM output into a diagnosis dict.
  root_cause_analyzer  — Orchestrator: prompt → LLM → parse → diagnosis.
"""
