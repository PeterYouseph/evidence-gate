# NIST AI Risk Management Framework (AI RMF 1.0 & GenAI Profile AI 600-1)

## 1. NIST AI RMF Core Functions (GOVERN, MAP, MEASURE, MANAGE)

The National Institute of Standards and Technology (NIST) AI Risk Management Framework (NIST AI 100-1) structures enterprise AI governance around four iterative functions:
1. **GOVERN:** Cross-cutting organizational culture, policies, accountability structures, legal/regulatory mapping, workforce diversity, and third-party/supply-chain risk management applied continuously across all lifecycle stages.
2. **MAP:** Establishing context before building or deploying an AI system — defining intended purposes, business value, affected stakeholders, operational constraints, system categorization, and potential negative impacts.
3. **MEASURE:** Employing quantitative, qualitative, and mixed-method tools — including **TEVV (Test, Evaluation, Verification, and Validation)** — to benchmark trustworthiness, track performance metrics, conduct red-teaming, and quantify residual risks before and after deployment.
4. **MANAGE:** Allocating risk resources on a prioritized basis to respond to, recover from, and communicate mapped and measured risks, including incident response playbooks, system decommissioning criteria, and post-deployment monitoring.

## 2. Seven Characteristics of Trustworthy AI

NIST AI RMF 1.0 defines seven interdependent characteristics of trustworthy AI systems (with **Valid and Reliable** as the necessary foundation):
1. **Valid and Reliable:** Consistent, accurate performance on real-world inputs and across operational boundary conditions.
2. **Safe:** Avoiding outcomes that endanger human life, health, property, or the environment, with fail-safe abstention or fallback mechanisms when uncertainty is high.
3. **Secure and Resilient:** Maintaining confidentiality, integrity, and availability under adverse conditions or adversarial attacks, and recovering gracefully from failures.
4. **Accountable and Transparent:** Clear documentation of design decisions, provenance, limitations, and audit trails linking outputs to accountable human owners.
5. **Explainable and Interpretable:** Communicating how outputs were derived (e.g., inline source citations and retrieval evidence) so domain experts can verify meaning in context.
6. **Privacy-Enhanced:** Safeguarding human autonomy and personal data via data minimization, PII redaction, anonymization, and access controls.
7. **Fair — with Harmful Bias Managed:** Identifying and mitigating systemic, computational, and human-cognitive biases across demographic and clinical subgroups.

## 3. NIST Generative AI Profile (NIST AI 600-1) — Priority Risks & Mitigations

The NIST AI 600-1 companion profile addresses 12 unique or exacerbated risks of Generative AI systems. Four operational risks are critical for regulated enterprise RAG and compliance copilots:
- **Confabulation (Hallucination):** Generation of plausible but fabricated, unsupported, or misattributed claims. Recommended NIST mitigations include retrieval-augmented generation (RAG) over curated authoritative corpora, **deterministic citation verification**, explicit **abstention** when retrieved evidence is insufficient, and continuous evaluation against gold/unanswerable benchmarks.
- **Data Privacy & Sensitive Information Leakage:** Exposure of Personally Identifiable Information (PII) or Protected Health Information (PHI) in prompts, logs, or model responses. Mitigations include pre-retrieval PII redaction (emails, SSNs, phone numbers, medical record numbers), strict tenant access control, and sanitized audit logging.
- **Information Security & Prompt Injection:** Adversarial inputs attempting to override system instructions, exfiltrate hidden prompts, or bypass safety policies (direct or indirect prompt injection). Mitigations include input-layer injection classifiers, strict privilege separation between retrieved untrusted text and system instructions, and deterministic output policy gates.
- **Human-AI Configuration & Automation Bias:** Over-reliance by clinicians or compliance reviewers on fluent AI prose. Mitigations include surfacing verbatim inline source spans, displaying confidence and abstention banners prominently, and implementing Human-in-the-Loop (HITL) gap triage workflows that feed verified edge cases back into regression evaluation suites.

## 4. TEVV and Continuous Regression Gating in CI/CD

Under NIST AI RMF MEASURE 2.5–2.7 and MANAGE 2.4, organizations deploying high-impact AI should automate **Test, Evaluation, Verification, and Validation (TEVV)** directly inside CI/CD pipelines:
- Maintain versioned gold evaluation datasets spanning single-document recall, multi-hop synthesis, unanswerable abstention probes, PII redaction tests, and adversarial prompt-injection tests.
- Enforce quantitative release gates (for example, minimum citation faithfulness `>= 0.92` and unanswerable abstention accuracy `>= 0.95`) that block pull requests when retrieval or prompt changes introduce regressions.
- Log every production query with retrieval version, latency (`p50`/`p95`), token/cost telemetry, abstention flag, and HITL reviewer feedback so model and index changes remain auditable.
