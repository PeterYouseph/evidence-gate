import { useState } from "react";
import { QueryConsole } from "./components/QueryConsole";
import { GapTriage } from "./components/GapTriage";
import { EvalComparator } from "./components/EvalComparator";

type TabId = "console" | "gaps" | "evals";

export function App() {
  const [tab, setTab] = useState<TabId>("console");

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1>EvidenceGate</h1>
          <p className="subtitle">
            Medical Device &amp; AI Regulatory Compliance Copilot · Hybrid RAG · Citation Verifier ·
            MCP
          </p>
        </div>
        <nav className="tabs" aria-label="Workspace views">
          <button
            type="button"
            className={tab === "console" ? "tab active" : "tab"}
            onClick={() => setTab("console")}
          >
            Evidence Console
          </button>
          <button
            type="button"
            className={tab === "gaps" ? "tab active" : "tab"}
            onClick={() => setTab("gaps")}
          >
            HITL Gap Triage
          </button>
          <button
            type="button"
            className={tab === "evals" ? "tab active" : "tab"}
            onClick={() => setTab("evals")}
          >
            Eval Comparator
          </button>
        </nav>
      </header>

      <main className="main-content">
        {tab === "console" && <QueryConsole />}
        {tab === "gaps" && <GapTriage />}
        {tab === "evals" && <EvalComparator />}
      </main>
    </div>
  );
}

export default App;
