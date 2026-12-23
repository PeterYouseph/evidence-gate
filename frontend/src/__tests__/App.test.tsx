import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "../App";

function renderApp() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <App />
    </QueryClientProvider>
  );
}

describe("EvidenceGate App", () => {
  it("renders Evidence Query Console and switches tabs cleanly", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          count: 1,
          runs: [
            {
              id: 1,
              created_at: "2026-12-23T00:00:00Z",
              run_label: "current-hybrid-rrf-v1",
              retrieval_version: "hybrid-rrf-v1",
              total_cases: 64,
              faithfulness: 1.0,
              context_recall: 0.98,
              citation_precision: 1.0,
              abstention_accuracy: 1.0,
              security_pass_rate: 1.0,
              p95_latency_ms: 1.35,
              avg_cost_usd: 0.0,
            },
          ],
          gaps: [],
        }),
      })
    );

    renderApp();
    expect(screen.getByText("EvidenceGate")).toBeInTheDocument();
    expect(screen.getByText("Evidence Query Console")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Eval Comparator" }));
    expect(await screen.findByText("current-hybrid-rrf-v1")).toBeInTheDocument();
  });
});
