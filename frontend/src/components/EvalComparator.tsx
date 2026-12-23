import { useQuery } from "@tanstack/react-query";
import { fetchEvalRuns } from "../api/client";

export function EvalComparator() {
  const runsQuery = useQuery({
    queryKey: ["eval-runs"],
    queryFn: fetchEvalRuns,
  });

  const runs = runsQuery.data?.runs ?? [];

  return (
    <section className="card">
      <h2>Eval Run &amp; Retrieval Version Comparator</h2>
      <p className="muted">
        Side-by-side CI regression gate comparison across retrieval versions (minimum PR gates:
        Faithfulness &gt;= 92%, Abstention &gt;= 95%).
      </p>

      {runsQuery.isLoading && <p className="muted">Loading evaluation snapshots...</p>}
      {runsQuery.isError && <div className="banner banner-danger">Failed to load eval runs.</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Run Label</th>
              <th>Retrieval</th>
              <th>Cases</th>
              <th>Faithfulness</th>
              <th>Context Recall</th>
              <th>Citation Prec.</th>
              <th>Abstention</th>
              <th>Security</th>
              <th>p95 Latency</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.id}>
                <td>
                  <strong>{run.run_label}</strong>
                </td>
                <td>
                  <code>{run.retrieval_version}</code>
                </td>
                <td>{run.total_cases}</td>
                <td>{(run.faithfulness * 100).toFixed(1)}%</td>
                <td>{(run.context_recall * 100).toFixed(1)}%</td>
                <td>{(run.citation_precision * 100).toFixed(1)}%</td>
                <td>{(run.abstention_accuracy * 100).toFixed(1)}%</td>
                <td>{(run.security_pass_rate * 100).toFixed(1)}%</td>
                <td>{run.p95_latency_ms.toFixed(1)} ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
