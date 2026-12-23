# FDA Medical Device Software (SaMD), 510(k) & AI/ML Guidance Reference

## 1. Premarket Notification 510(k) and Substantial Equivalence (21 CFR 807)

Under Section 510(k) of the Federal Food, Drug, and Cosmetic Act and 21 CFR Part 807 Subpart E, manufacturers of Class II (and certain Class I) medical devices must submit a Premarket Notification at least 90 days before commercial distribution unless exempt. The core regulatory standard for 510(k) clearance is **Substantial Equivalence (SE)** to a legally marketed predicate device.

A new device is substantially equivalent to a predicate device if it has:
1. The same intended use as the predicate device; and
2. The same technological characteristics as the predicate device, OR different technological characteristics that do not raise different questions of safety and effectiveness and are demonstrated via valid scientific evidence (bench testing, software verification, or clinical data) to be as safe and effective as the predicate.

FDA classifies Software as a Medical Device (SaMD) according to the IMDRF risk framework based on two dimensions: the significance of the information provided by the SaMD to the healthcare decision (**Inform clinical management**, **Drive clinical management**, or **Treat or diagnose**) and the state of the healthcare situation or condition (**Non-serious**, **Serious**, or **Critical**).

## 2. Software Documentation Level (Basic vs. Enhanced)

FDA's Content of Premarket Submissions for Device Software Functions guidance replaces the legacy Major/Moderate/Minor Levels of Concern with two documentation tiers:
- **Basic Documentation Level:** Required for device software functions where a failure or latent flaw would not present a probable risk of death or serious injury.
- **Enhanced Documentation Level:** Required when a failure or flaw in the device software function could present a probable risk of death or serious injury to a patient, user, or others, or when the device is part of a combination product or Class III system.

Enhanced Documentation requires a complete Software Architecture Chart, Software Design Specification (SDS), comprehensive Risk Management File aligned with ISO 14971, Software Requirement Specifications (SRS), full Verification and Validation (V&V) trace matrix, unresolved anomaly list with risk impact assessment, and revision level history.

## 3. Predetermined Change Control Plan (PCCP) for AI/ML Device Software

For Artificial Intelligence and Machine Learning-Enabled Device Software Functions (AI/ML-DSFs), FDA's Predetermined Change Control Plan (PCCP) guidance enables manufacturers to pre-specify planned post-market model modifications without submitting a new 510(k) for each approved update.

Every PCCP submission must include three mandatory sections:
1. **Description of Modifications:** Specific, bounded changes planned for the AI/ML model (such as retraining on new demographic cohorts, updating threshold parameters, or supporting additional sensor hardware) and whether modifications are implemented manually or automatically.
2. **Modification Protocol:** Detailed verification and validation methods for Data Management Practices, Re-training Practices, Performance Evaluation (including independent holdout test datasets and pre-specified acceptance criteria), and Update Procedures (communication, labeling updates, and rollback plans).
3. **Impact Assessment:** Benefit-risk analysis evaluating how individual and cumulative modifications affect device safety, effectiveness, and subgroup bias compared to the originally cleared version.

Any modification outside the authorized PCCP boundaries requires a new premarket submission (such as a Special or Traditional 510(k)).

## 4. Good Machine Learning Practice (GMLP) Guiding Principles

Developed jointly by FDA, Health Canada, and the UK MHRA, the 10 Good Machine Learning Practice (GMLP) principles for medical device development require:
- Multi-disciplinary expertise leveraged throughout the total product life cycle (TPLC).
- Good software engineering and security practices, including data integrity, cybersecurity, and traceability.
- Clinical study participants and data sets that are representative of the intended patient population (age, sex, race, ethnicity, and clinical comorbidities).
- Strict independence between training data sets and test data sets at the patient and site level to prevent data leakage.
- Reference datasets based on best available clinical reference standards.
- Model design tailored to available data and reflecting the intended clinical use.
- Focus on performance of the Human-AI team rather than model accuracy in isolation.
- Testing demonstrating device performance during clinically relevant conditions.
- Clear, essential information provided to users (intended use, performance by subgroup, known limitations, and inputs).
- Deployed models monitored for performance degradation, data drift, and re-training risks in real-world clinical settings.

## 5. Medical Device Cybersecurity and Section 524B (FD&C Act)

Under Section 524B of the FD&C Act (enacted via the Consolidated Appropriations Act), manufacturers submitting premarket applications for **cyber devices** (devices that include software, can connect to the internet, and could be vulnerable to cybersecurity threats) must provide:
- A plan to monitor, identify, and address postmarket cybersecurity vulnerabilities and exploits in a reasonable time, including coordinated vulnerability disclosure (CVD).
- Design, development, and maintenance processes providing reasonable assurance of cybersecurity, including a **Secure Product Development Framework (SPDF)**, threat modeling, and security architecture views.
- A machine-readable **Software Bill of Materials (SBOM)** covering commercial, open-source, and off-the-shelf (OTS) software components (in SPDX or CycloneDX format).
- Commitment to make postmarket software updates and patches available on a justified regular cycle and out-of-cycle for critical uncontrolled vulnerabilities.
