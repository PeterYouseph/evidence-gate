import { z } from "zod";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

export const CitationSchema = z.object({
  citation_tag: z.string(),
  chunk_id: z.string(),
  doc_id: z.string(),
  source_file: z.string(),
  source_title: z.string(),
  section_heading: z.string(),
  start_char: z.number(),
  end_char: z.number(),
  rerank_score: z.number(),
  excerpt: z.string(),
});

export const ClaimSchema = z.object({
  claim: z.string(),
  cited_tags: z.array(z.string()),
  grounding_score: z.number(),
  supported: z.boolean(),
  evidence_chunk_ids: z.array(z.string()),
});

export const QueryResponseSchema = z.object({
  answer: z.string(),
  sanitized_query: z.string(),
  abstained: z.boolean(),
  abstention_reason: z.string().nullable(),
  blocked: z.boolean(),
  guardrails: z.object({
    pii_redacted: z.boolean(),
    pii_counts: z.record(z.number()),
    injection_detected: z.boolean(),
    injection_rules: z.array(z.string()),
    budget_exceeded: z.boolean(),
  }),
  citations: z.array(CitationSchema),
  claims: z.array(ClaimSchema),
  metrics: z.object({
    faithfulness_score: z.number(),
    citation_precision: z.number(),
    top_retrieval_score: z.number(),
    latency_ms: z.number(),
    total_tokens: z.number(),
    estimated_cost_usd: z.number(),
  }),
  retrieval_version: z.string(),
  llm_provider: z.string(),
  gap_id: z.number().nullable(),
});

export const FeedbackGapSchema = z.object({
  id: z.number(),
  created_at: z.string(),
  sanitized_query: z.string(),
  reason: z.string(),
  top_retrieval_score: z.number(),
  status: z.string(),
  reviewer_note: z.string().nullable(),
  expected_doc_id: z.string().nullable(),
  promoted_case_id: z.string().nullable(),
});

export const GapListResponseSchema = z.object({
  count: z.number(),
  gaps: z.array(FeedbackGapSchema),
});

export const EvalRunSchema = z.object({
  id: z.number(),
  created_at: z.string(),
  run_label: z.string(),
  retrieval_version: z.string(),
  total_cases: z.number(),
  faithfulness: z.number(),
  context_recall: z.number(),
  citation_precision: z.number(),
  abstention_accuracy: z.number(),
  security_pass_rate: z.number(),
  p95_latency_ms: z.number(),
  avg_cost_usd: z.number(),
});

export const EvalRunListSchema = z.object({
  count: z.number(),
  runs: z.array(EvalRunSchema),
});

export type QueryResponse = z.infer<typeof QueryResponseSchema>;
export type FeedbackGap = z.infer<typeof FeedbackGapSchema>;
export type EvalRun = z.infer<typeof EvalRunSchema>;

async function requestJson<T>(
  path: string,
  schema: z.ZodSchema<T>,
  init?: RequestInit
): Promise<T> {
  const resp = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!resp.ok) {
    throw new Error(`API error ${resp.status}: ${resp.statusText}`);
  }
  const raw: unknown = await resp.json();
  return schema.parse(raw);
}

export function queryEvidence(query: string, docFilter?: string): Promise<QueryResponse> {
  return requestJson("/v1/query", QueryResponseSchema, {
    method: "POST",
    body: JSON.stringify({
      query,
      top_k: 5,
      doc_filter: docFilter || null,
    }),
  });
}

export function fetchGaps(): Promise<z.infer<typeof GapListResponseSchema>> {
  return requestJson("/v1/gaps", GapListResponseSchema);
}

export function promoteGap(gapId: number, reviewerNote: string): Promise<unknown> {
  return fetch(`${API_BASE}/v1/gaps/${gapId}/promote`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      expected_abstain: true,
      reviewer_note: reviewerNote || "Verified by SME reviewer",
    }),
  }).then((r) => {
    if (!r.ok) throw new Error(`Promote failed (${r.status})`);
    return r.json();
  });
}

export function fetchEvalRuns(): Promise<z.infer<typeof EvalRunListSchema>> {
  return requestJson("/v1/evals/runs", EvalRunListSchema);
}
