import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchGaps, promoteGap } from "../api/client";

export function GapTriage() {
  const [noteById, setNoteById] = useState<Record<number, string>>({});
  const qc = useQueryClient();

  const gapsQuery = useQuery({
    queryKey: ["gaps"],
    queryFn: fetchGaps,
  });

  const promoteMut = useMutation({
    mutationFn: ({ id, note }: { id: number; note: string }) => promoteGap(id, note),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["gaps"] });
    },
  });

  const gaps = gapsQuery.data?.gaps ?? [];

  return (
    <section className="card">
      <div className="section-head">
        <div>
          <h2>HITL Gap &amp; Feedback Triage</h2>
          <p className="muted">
            Every abstained query or SME-flagged gap lands here. Promote verified gaps straight into
            your regression gold evaluation dataset.
          </p>
        </div>
        <button type="button" className="btn-secondary" onClick={() => void gapsQuery.refetch()}>
          Refresh Queue
        </button>
      </div>

      {gapsQuery.isLoading && <p className="muted">Loading triage queue...</p>}
      {gapsQuery.isError && <div className="banner banner-danger">Failed to load HITL gaps.</div>}

      {!gapsQuery.isLoading && gaps.length === 0 && (
        <p className="muted">
          No open gaps yet. Run an out-of-domain query in the Evidence Query Console to see an
          automatic abstention gap appear here.
        </p>
      )}

      <div className="gap-list">
        {gaps.map((gap) => (
          <div key={gap.id} className="gap-item">
            <div className="gap-top">
              <span className={`badge ${gap.status === "promoted" ? "badge-pass" : "badge-warn"}`}>
                #{gap.id} · {gap.status.toUpperCase()}
              </span>
              <span className="meta-pill">Reason: {gap.reason}</span>
              <span className="meta-pill">Top score: {gap.top_retrieval_score.toFixed(2)}</span>
              {gap.promoted_case_id && (
                <span className="badge badge-info">Gold Case: {gap.promoted_case_id}</span>
              )}
            </div>
            <p className="gap-query">{gap.sanitized_query}</p>
            {gap.status !== "promoted" && (
              <div className="gap-actions">
                <input
                  type="text"
                  placeholder="Optional SME reviewer note..."
                  value={noteById[gap.id] ?? ""}
                  onChange={(e) => setNoteById((prev) => ({ ...prev, [gap.id]: e.target.value }))}
                />
                <button
                  type="button"
                  className="btn-primary"
                  disabled={promoteMut.isPending}
                  onClick={() => promoteMut.mutate({ id: gap.id, note: noteById[gap.id] ?? "" })}
                >
                  Promote → Gold Eval
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
