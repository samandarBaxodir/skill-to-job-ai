# Skill to Job — 2027 Teens in AI Global Challenge Submission Package

> Copy-paste ready content for the **2027 Teens in AI Global Challenge / Devpost** submission form.

---

## Project Title
**Skill to Job — Hybrid AI Virtual Internship & Zero-CV Talent Evaluation Platform**

## Live Demo & Repository Links
- **Live Zero-Setup Demo (GitHub Pages):** https://samandarbaxodir.github.io/skill-to-job-ai/
- **Public GitHub Repository:** https://github.com/samandarBaxodir/skill-to-job-ai

## Short Tagline (<= 120 chars)
Cost-optimized 70/30 Hybrid AI virtual internship platform replacing biased CVs with verified, explainable skill proof.

## Built With (Tags)
`Python`, `FastAPI`, `Python AST`, `Subprocess Sandbox`, `SQLite`, `TF-IDF RAG`, `Bayesian ELO`, `Explainable AI (XAI)`, `HTML5`, `Vanilla JS`, `SVG`, `Zero-CV Privacy`

---

## Inspiration
Every year, millions of self-taught students and recent graduates face the *"experience paradox"*: employers demand proven production skills, yet filter candidates using subjective CVs, university prestige, and manual interviews that suffer from unconscious bias. Meanwhile, existing coding platforms test isolated algorithm puzzles that are trivially bypassed by copy-pasting from LLMs and fail to reflect real-world engineering under shifting client requirements.

We built **Skill to Job** to align directly with **UN SDG 4 (Quality Education)** and **UN SDG 8 (Decent Work and Economic Growth)** — turning real production engineering scenarios into free, accessible virtual internships whose outputs serve as verifiable, bias-free hiring proof.

---

## What It Does
**Skill to Job** is a dual-sided EdTech + HR-Tech platform featuring 5 integrated engineering & AI modules:
1. **RAG Knowledge Base & Mid-Session Chaos Injection:** Delivers realistic backend scenarios (FinTech Webhook Rate Limiter, AgroTech IoT Sensor Aggregator, CyberSec JWT Cache). At **50% elapsed deadline** (or via a 1-click Judge Trigger), the system injects a realistic client requirement shift (e.g., VIP 2x burst rate limit or heatwave threshold escalation) and dynamically re-weights hidden tests.
2. **4-Dimensional Deterministic Evaluation ($Q, S, M, \gamma(T)$):**
   - **$Q$ (Quality):** Runs candidate code in a hardened `subprocess` sandbox (`python3 -I`, restricted `__builtins__`, `timeout <= 3s`) against hidden unit tests, chaos tests, and a **2,600-event latency benchmark ($< 25\text{ms}$)**.
   - **$S$ (Standards & OWASP Security):** Parses Python AST to grade PEP 484 type hints (`AnnAssign`, args, returns), PEP 257 docstrings, PEP 8 style, hardcoded secrets, bare `except:`, and unsafe primitives (`eval`/`os.system`).
   - **$M$ (Methodology):** Measures recursive AST loop nesting depth ($O(n)$ vs $O(n^2)$ penalties), `set`/`dict` hash usage, defensive `.get()` guards, and Git commit hygiene.
   - **$\gamma(T)$ & Bayesian ELO:** Applies a smooth time efficiency curve $\gamma(T) = \text{clip}(1.0 + 0.5 \cdot \frac{T_{\text{deadline}} - T_{\text{submitted}}}{T_{\text{deadline}}}, 0.75, 1.25)$, bounds final task score in $[0, 100]$, updates Bayesian-adjusted ELO, and logs **Explainable AI (XAI)** feature attributions.
3. **Anti-Cheat 90-Second AST-Grounded Mini-Defense + HITL Appeal:** Extracts real AST nodes (functions, variable names, guard clauses, line numbers) from the candidate's own submission to generate 3 targeted verification questions under a strict 90-second timer. ELO remains locked until defense passes, and a **Human-in-the-Loop (HITL) Appeal** workflow ensures AI fairness compliance.
4. **Zero-CV Employer 2D "Speed vs. Quality" Matrix:** Maps candidates into 4 quadrants (*TOP Talent*, *Careful Architects*, *Fast MVP Builders*, *Learners*) with a Natural Language Semantic Filter (e.g., *"Fast Python backend dev with Standards >= 85%"*). All PII (`full_name`, `email`, `age`, `gender`, `university`, `photo`) is strictly stripped from employer APIs until a candidate explicitly accepts a 1-click Job Offer.
5. **Dual-Mode Zero-Setup Deployment:** Connects automatically to the live FastAPI AST sandbox locally, and includes a full **Client-Side Simulation Engine** fallback when hosted statically on GitHub Pages / Vercel.

---

## How We Built It
We intentionally avoided building a fragile, expensive "LLM wrapper." Instead, we engineered a **Cost-Optimized Hybrid AI Architecture**:
- **70% Deterministic Analysis:** Python `ast` static visitors, pre-flight AST security gates, isolated `subprocess` execution with restricted `__builtins__`, and reproducible mathematical formulas for $Q, S, M, \gamma(T)$, and Bayesian ELO.
- **30% Targeted RAG / LLM Inference:** Lightweight TF-IDF cosine-similarity vector retrieval over curated engineering scenarios and PEP/OWASP rubrics, with optional Gemini/OpenAI API augmentation and 100% deterministic offline fallback.
- **End-to-End Automated Testing:** Verified with a 6-case `unittest` + FastAPI `TestClient` suite covering RAG retrieval, dynamic Chaos weight shifts, sandbox security blocking, 90s defense timeouts, HITL appeals, and Zero-CV PII stripping/reveal.

---

## AI Ethics, Explainability (XAI) & Bias Mitigation
- **Zero-CV Privacy Guardrail:** Employers evaluate anonymized handles (`CAND-8412`) purely on verified engineering telemetry. Identity is unlocked only via explicit candidate consent (`POST /api/candidate/offers/{id}/accept`).
- **Full Score Transparency (XAI):** Every evaluation surfaces exact feature-level `[Q, S, M, T]` deltas and Bayesian ELO math (`R_prior`, `R_task`, `Expected E`, `Actual A`, `K-factor`).
- **Human-in-the-Loop Accountability:** Candidates can contest any automated defense decision via `POST /api/submissions/appeal` for a 24-hour human mentor review.
- **Sandboxed Execution Safety:** Blocks `os`, `subprocess`, `socket`, `open`, `eval`, `exec`, and `__subclasses__` escapes before execution.

---

## Challenges We Ran Into
1. **Preventing Sandbox Escapes Without Heavy Containers:** Ensuring untrusted Python code cannot access the filesystem or host OS during local demos required combining an AST pre-flight import/call blocker with runtime restricted `__builtins__` and `python3 -I` isolation.
2. **Preventing Client-Side Anti-Cheat Leaks:** Making sure `correct_index` and rubric keywords are never exposed in API responses while supporting both short-answer rubric matching and timed verification.
3. **Zero-Setup Judge Experience:** Keeping mathematical parity between the live FastAPI backend and the standalone static HTML fallback so judges can test every feature on GitHub Pages in 0 seconds.

---

## Accomplishments That We're Proud Of
- Built a complete, verifiable **70/30 Hybrid AI** engineering pipeline with zero mandatory paid API dependencies.
- Enforced genuine **Zero-CV PII stripping** at the backend API layer with consent-based unlock.
- Achieved **6/6 automated end-to-end tests passing in < 0.7 seconds**, including 2,600-event latency benchmarks and OWASP security blocking.

---

## What's Next for Skill to Job (Multi-Domain Scalability: 10 Verticals / 50+ Roles)
We intentionally built our MVP as a **deep Vertical Slice** on **Python Backend Engineering** to prove real deterministic sandbox & AST verification rather than a shallow LLM wrapper. Because our 4D scoring engine ($Q, S, M, \gamma(T)$), Chaos Injection, 90-second Mini-Defense, Bayesian ELO, and Zero-CV 2D Matrix are **domain-agnostic**, Skill to Job scales cleanly across **10 digital and knowledge-work verticals (50+ roles)** by plugging in domain-specific evaluators:
1. **Software Engineering** *(Live MVP)* — Backend, Frontend, Mobile, DevOps, QA
2. **Data Science & Analytics** — SQL, Python/Pandas, ML, BI Dashboards
3. **Cybersecurity** — AppSec, SOC Log Analysis, OWASP Audits
4. **UI/UX & Graphic Design** — Design Systems, WCAG Contrast & Grid Standards
5. **Digital Marketing & SEO** — Campaign ROI Simulation, Copywriting, A/B Strategy
6. **Product & Project Management** — PRD Authoring, Sprint/Backlog Chaos Shifts
7. **Finance & Business Analysis** — Financial Modeling, P&L, IFRS Formula Accuracy
8. **LegalTech & HR Compliance** — Contract Risk-Clause Detection & Policy Audits
9. **Engineering & CAD/BIM** — Digital Schematics & Parametric Tolerance Verification
10. **Education & Technical Content** — Instructional Design & Localization Rubrics

*(Honest scope boundary: Physical clinical or manual trades are intentionally excluded from virtual sandbox claims beyond diagnostic theory.)*

We will also add Docker/gVisor multi-language sandboxes for large-scale cloud concurrency and partner with universities and regional tech hubs to onboard real company backlog challenges for underserved youth.

---

## Judge Quick-Demo Instructions (0-Second Static or 1-Command Local)
1. **Instant Static Demo:** Open `index.html` (or GitHub Pages link) → Click **`🎯 Judge Quick-Demo Mode`** in the top bar → Test Chaos Injection, Optimal $O(n)$, Slow $O(n^2)$, OWASP Security Block, 90s AST Mini-Defense, and Zero-CV Offer Reveal.
2. **Local FastAPI Server:**
   ```bash
   pip install -r requirements.txt
   python3 -m uvicorn main:app --app-dir mvp --host 127.0.0.1 --port 8000
   ```
   Open `http://127.0.0.1:8000` and `http://127.0.0.1:8000/docs`.
