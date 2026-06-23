/**
 * types/index.ts
 * --------------
 * Shared TypeScript types across the frontend.
 */

/** A single step in the investigation progress timeline */
export type ProgressStep = {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'done' | 'error';
};

/** The AI diagnosis returned by POST /investigate */
export type Diagnosis = {
  root_cause: string;
  explanation: string;
  fix: string;
  kubectl_commands: string[];
  prevention: string;
  confidence: number;
  confidence_reason: string;
  ai_duration_seconds: number;
  error: string | null;
};

/** Full API response from POST /investigate */
export type InvestigateResponse = {
  status: string;
  diagnosis: Diagnosis;
  investigation: Record<string, unknown>;
};

/** A row from the investigations history table */
export type InvestigationHistory = {
  id: string;
  user_id: string;
  namespace: string | null;
  root_cause: string | null;
  explanation: string | null;
  fix: string | null;
  confidence: number | null;
  status: string;
  created_at: string;
};

/** Auth user */
export type AuthUser = {
  id: string;
  email: string;
  profile?: { name?: string };
};
