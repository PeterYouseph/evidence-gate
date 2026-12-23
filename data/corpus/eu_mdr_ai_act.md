# EU MDR (2017/745) & EU AI Act (2024/1689) High-Risk Medical AI Reference

## 1. EU MDR Rule 11 — Medical Device Software Classification

Under Annex VIII, Rule 11 of Regulation (EU) 2017/745 (EU MDR), software intended to provide information used to take decisions with diagnosis or therapeutic purposes is classified as **Class IIa**, except if such decisions have an impact that may cause:
- **Death or an irreversible deterioration of a person's state of health**, in which case it is classified as **Class III**; or
- **A serious deterioration of a person's state of health or a surgical intervention**, in which case it is classified as **Class IIb**.

Software intended to monitor physiological processes is classified as **Class IIa**, except if it monitors vital physiological parameters where the nature of variations could result in immediate danger to the patient, in which case it is **Class IIb**. All other medical device software defaults to **Class I**.

Unlike legacy MDD, Rule 11 up-classified the majority of clinical AI decision-support software from Class I to Class IIa, IIb, or III, requiring conformity assessment by a Notified Body.

## 2. EU MDR Annex II Technical Documentation & Post-Market Surveillance

Manufacturers placing Class IIa/IIb/III medical device software on the EU market must maintain Annex II Technical Documentation demonstrating compliance with General Safety and Performance Requirements (GSPRs, Annex I), including:
- Device description, intended clinical purpose, target patient population, and contraindications.
- Benefit-risk analysis and risk management documentation aligned with EN ISO 14971.
- Software lifecycle verification and validation aligned with IEC 62304 (software safety classes A, B, and C).
- Clinical Evaluation Report (CER) under Article 61 and Annex XIV confirming safety, clinical performance, and clinical benefit.
- Post-Market Surveillance (PMS) plan under Articles 83–86, Periodic Safety Update Report (PSUR) — updated annually for Class IIb/III and at least every two years for Class IIa — and serious incident vigilance reporting under Article 87 (within 15 days for serious incidents, 2 days for serious public health threats, and 10 days for death or unanticipated serious deterioration).

## 3. EU AI Act Article 6 — High-Risk Medical AI Classification

Under Article 6(1) and Annex I of Regulation (EU) 2024/1689 (EU AI Act), an AI system is automatically classified as **High-Risk** if BOTH conditions apply:
1. The AI system is intended to be used as a safety component of a product, or is itself a product, covered by Union harmonization legislation listed in Annex I (which explicitly includes **EU MDR 2017/745** and **EU IVDR 2017/746**); AND
2. The product is required to undergo a **third-party conformity assessment** by a Notified Body under that legislation (i.e., Class IIa, IIb, or III medical devices under MDR Rule 11).

High-risk medical AI systems must satisfy **both** EU MDR and EU AI Act obligations through an integrated conformity assessment, with enforcement for Annex I regulated medical devices taking full effect **36 months after entry into force (August 2, 2027)**.

## 4. EU AI Act Articles 9–15 — Core High-Risk Technical Requirements

Providers of high-risk medical AI systems must implement and document the following statutory controls:
- **Article 9 (Risk Management System):** Continuous, iterative lifecycle process identifying, estimating, and mitigating reasonably foreseeable health, safety, and fundamental-rights risks, including testing against pre-defined metrics and probabilistic thresholds.
- **Article 10 (Data and Data Governance):** Training, validation, and testing datasets must meet strict quality criteria — relevant, sufficiently representative, free of errors to the best extent possible, and complete — with documented bias examination and mitigation measures.
- **Article 11 & Annex IV (Technical Documentation):** Up-to-date technical documentation drawn up before placing on the market (may be integrated into EU MDR Annex II documentation to avoid duplication).
- **Article 12 (Record-Keeping / Automatic Logging):** Automatic event logging over the AI system's lifetime enabling traceability of operating periods, reference databases checked, input data leading to matches, and human verifiers involved. Logs must be retained for at least 6 months unless sector law specifies longer.
- **Article 13 (Transparency & Instructions for Use):** Clear Instructions for Use (IFU) detailing provider identity, intended purpose, accuracy/robustness/cybersecurity levels, known limitations, subgroup performance, and expected human oversight measures.
- **Article 14 (Human Oversight):** Systems must be designed so natural persons can effectively oversee operation, interpret outputs, remain aware of **automation bias**, override or disregard outputs, and interrupt/stop the system safely via a stop mechanism.
- **Article 15 (Accuracy, Robustness & Cybersecurity):** Appropriate levels of accuracy declared in the IFU, resilience against errors, faults, and inconsistencies (including technical redundancy and fail-safe plans), and protection against adversarial manipulation such as **data poisoning**, **model evasion**, and **prompt injection**.

## 5. Quality Management System (Article 17) & Fundamental Rights Governance

Under **Article 17** of the EU AI Act, providers of high-risk AI systems must operate a documented Quality Management System (QMS) covering regulatory compliance strategy, design control, data management, post-market monitoring, serious incident reporting, and accountability frameworks. For medical device manufacturers, Article 17 QMS obligations may be integrated directly into an existing **ISO 13485** / EU MDR Article 10(9) QMS.
