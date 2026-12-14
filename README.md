# Skill to Job — Hybrid AI Virtual Internship & Zero-CV Talent Evaluation Platform

> **2027 Teens in AI Global Challenge Submission** (EdTech + HR-Tech)  
> **Live Demo (Zero-Setup):** https://samandarbaxodir.github.io/skill-to-job-ai/  
> **Cost-Optimized Hybrid AI Architecture:** **70%** Deterministic Static/Dynamic Analysis (Python AST + Restricted Subprocess Sandbox) + **30%** Targeted LLM/RAG Inference.  
> **Core Pillars:** Zero-CV Blind Evaluation • Explainable AI (XAI) • Anti-Cheat AST Mini-Defense • UN SDG 4 & SDG 8 Alignment.

---

## 1. System Architecture

Unlike shallow LLM wrappers that hallucinate code grades and incur unsustainable token costs, **Skill to Job** separates deterministic engineering verification from targeted semantic orchestration:

```mermaid
flowchart LR
    U[Candidate / Intern] --> UI[Dual-Mode Web UI<br/>Live FastAPI + Static Fallback]
    E[Employer / Tech Lead] --> UI

    UI --> API[FastAPI Orchestrator<br/>mvp/main.py]

    subgraph M1["Module 1: Adaptive Task & Chaos Engine (30% LLM/RAG)"]
        RAG[TF-IDF Vector RAG KB<br/>FinTech / AgroTech / PEP / OWASP]
        CHAOS[Mid-Session Chaos Mutator<br/>50% Elapsed or Judge Trigger]
        RAG --> CHAOS
    end

    subgraph M2["Module 2: 4D Deterministic Pipeline (70% AST & Sandbox)"]
        SB[Isolated Subprocess Sandbox<br/>Restricted Builtins, <=3s Timeout,<br/>2,600+ Events < 25ms]
        AST[Precision Python AST Analyzer<br/>PEP 484 / 257 / 8, OWASP Secrets,<br/>Loop Depth O_n vs O_n2]
        ELO[Smooth gamma_T + Bayesian ELO<br/>+ XAI Feature Attributions]
    end

    subgraph M3["Module 3: Anti-Cheat & Fairness"]
        DEF[90s AST-Grounded Mini-Defense<br/>Node-Specific Questions + Rubric]
        HITL[Human-in-the-Loop Appeal Queue]
    end

    subgraph M4["Module 4: Zero-CV Employer Matchmaking"]
        NL[NL Semantic Filter Parser]
        PII[Zero-CV Privacy Guardrail<br/>PII Stripped Until Offer Accepted]
        MAT[2D Speed vs. Quality Matrix]
    end

    API --> M1
    API --> M2
    M2 --> ELO
    ELO --> DEF
    DEF --> HITL
    ELO --> DB[(SQLite Relational Store)]
    DB --> M4
    M4 --> UI
```

---

## 2. Mathematical Formulations (Reproducible & Explainable)

All four evaluation dimensions are strictly bounded in $[0, 100]$ and logged with feature-level Explainable AI (XAI) attributions:

### 2.1 Four-Dimensional Scoring ($Q, S, M, \gamma(T)$)
1. **$Q$ (Quality — Execution & High-Load Benchmark, $[0, 100]$):**
   Candidate code runs inside an isolated `subprocess` (`python3 -I`, `timeout <= 3.0s`) with AST pre-flight blocking and restricted `__builtins__` (blocking `os`, `subprocess`, `eval`, `exec`, `open`, `__import__` abuse). Weighted pass rate across unit tests, dynamic Chaos Injection tests, and a **2,600-event latency benchmark ($< 25\text{ms}$)**:
   $$Q = \text{clip}\left(\frac{\sum_{i} \omega_i \cdot \mathbb{I}[\text{test}_i\text{ passed}]}{\sum_{i} \omega_i} \times 100,\; 0,\; 100\right)$$
   When **Chaos Injection** triggers at $\ge 50\%$ elapsed deadline, hidden test weights shift dynamically (`unit: 0.35`, `chaos: 0.40`, `high_load: 0.25`).

2. **$S$ (Standards Compliance & OWASP Security, $[0, 100]$):**
   Computed via Python's `ast` module:
   - **PEP 484 Type Annotations (25 pts):** Parameter annotations (`ast.arg.annotation`), return annotations, and typed local declarations (`ast.AnnAssign`).
   - **PEP 257 Docstrings (20 pts):** Coverage via `ast.get_docstring`.
   - **PEP 8 Naming & Line Length (20 pts):** `snake_case` functions and line length $\le 105$.
   - **OWASP Security Hygiene (35 pts):** Detects hardcoded secrets/API keys in string literals, bare `except:` handlers (`ast.ExceptHandler.type is None`), and unsafe calls/imports.

3. **$M$ (Methodology — Complexity & Data Structures, $[0, 100]$):**
   - **Algorithmic Complexity (45 pts):** Recursive AST loop-depth visitor penalizing nested loops ($O(n^2)$) and linear `x in list` scans inside loops.
   - **Data Structure Optimization (30 pts):** Verifies `set` / `dict` / `defaultdict` / `Counter` hash-table usage ($O(1)$ lookups).
   - **Defensive Coding & Git Telemetry (25 pts):** Safe `.get()` access, guard clauses, and iterative commit progression.

4. **$\gamma(T)$ (Smooth Time Efficiency Multiplier, $[0.75, 1.25]$):**
   $$\gamma(T) = \text{clip}\left(1.0 + \alpha \cdot \frac{T_{\text{deadline}} - T_{\text{submitted}}}{T_{\text{deadline}}}, \; 0.75, \; 1.25\right), \quad \alpha = 0.5$$

### 2.2 Final Task Score & Bayesian-Adjusted ELO Update
$$\text{Score}_{\text{task}} = \text{clip}\left((w_1 \cdot Q + w_2 \cdot S + w_3 \cdot M) \cdot \gamma(T),\; 0,\; 100\right), \quad \sum_{i=1}^{3} w_i = 1$$

To update a candidate's global skill rating (locked until the **90-second AST Mini-Defense** passes):
$$E = \frac{1}{1 + 10^{(R_{\text{task}} - R_{\text{user}}) / 400}}, \qquad A = \frac{\text{Score}_{\text{task}}}{100}$$
$$K = \text{clip}(16 + 0.35 \cdot \text{RD},\; 18,\; 56), \qquad \Delta \text{ELO} = \text{round}\big(K \cdot (A - E)\big)$$
$$R_{\text{new}} = \max(1000,\; R_{\text{user}} + \Delta \text{ELO}), \qquad \text{RD}_{\text{new}} = \max(45.0,\; 0.92 \cdot \text{RD})$$
where $R_{\text{task}} \in \{1250\text{ (Junior)},\; 1400\text{ (Middle)},\; 1550\text{ (Senior)}\}$ and $\text{RD}$ is the candidate's Bayesian rating uncertainty.

---

## 3. UN SDG Alignment & AI Ethics / Bias Mitigation

| Dimension | Implementation in Skill to Job |
| :--- | :--- |
| **UN SDG 4 (Quality Education)** | Free, real-world virtual internships (FinTech, AgroTech, CyberSec) with instant XAI feedback that teaches PEP standards, OWASP security, and $O(n)$ algorithmic thinking. |
| **UN SDG 8 (Decent Work & Economic Growth)** | Eliminates pedigree/CV gatekeeping so self-taught youth and emerging-market developers compete purely on verified engineering output. |
| **Zero-CV Blind Evaluation** | All PII (`full_name`, `email`, `age`, `gender`, `university`, `photo`) is stripped at the API layer (`EmployerMatchmakingEngine.strip_pii`). Employers see only anonymized IDs (`CAND-8412`) until the candidate explicitly clicks **Accept** on a Job Offer. |
| **Explainable AI (XAI)** | Every evaluation returns feature-level attributions (`[Q]`, `[S]`, `[M]`, `[T]`) and exact Bayesian ELO math so candidates see *why* points were gained or deducted. |
| **Human-in-the-Loop (HITL) Fairness** | If a candidate fails or contests the 90-second AST Mini-Defense, `POST /api/submissions/appeal` logs a 24-hour mentor audit request rather than permanently penalizing them. |

---

## 4. Multi-Domain Scalability: 10 Digital & Knowledge-Work Verticals (50+ Roles)

We intentionally engineered our MVP as a **deep Vertical Slice** on **Python Backend Engineering** to prove real deterministic sandbox & AST verification rather than a shallow multi-domain LLM wrapper. Because our core engine — the 4D formula $(Q, S, M, \gamma(T))$, mid-task **Chaos Injection**, **90-second Mini-Defense**, **Bayesian ELO**, and **Zero-CV 2D Matrix** — is **100% domain-agnostic**, Skill to Job scales cleanly across **10 digital and knowledge-work verticals** simply by plugging in domain-specific $Q/S$ evaluators:

| # | Career Vertical | Target Roles | Plug-in $Q$ & $S$ Evaluator Mechanism |
| :-: | :--- | :--- | :--- |
| 1 | **Software Engineering** *(Live MVP)* | Backend, Frontend, Mobile, DevOps, QA | Isolated Sandbox + AST / Linter / Load Benchmark |
| 2 | **Data Science & Analytics** | Data Analyst, ML Engineer, BI Developer | Dataset Metrics (F1, RMSE, SQL Latency) + Notebook Checks |
| 3 | **Cybersecurity** | AppSec, SOC Analyst, Pentester | CTF / Log Analysis Sandbox + OWASP Compliance |
| 4 | **UI/UX & Graphic Design** | Product Designer, UI/UX, Brand Designer | WCAG Contrast, Grid/Spacing Rules + Design Rubrics |
| 5 | **Digital Marketing & SEO** | Growth Marketer, SEO, Copywriter | Campaign ROI Simulation + Brand & SEO Compliance |
| 6 | **Product & Project Management** | Product Manager, Scrum Master, PM | PRD Completeness, Sprint/Backlog Prioritization + Chaos Shifts |
| 7 | **Finance & Business Analysis** | Financial Analyst, Accountant, BizOps | Spreadsheet Formula Accuracy + IFRS / Audit Standards |
| 8 | **LegalTech & HR Compliance** | Paralegal, Contract Analyst, HR Ops | Risk-Clause Detection + Regulatory Compliance Rubrics |
| 9 | **Engineering & CAD/BIM** | Mechanical, Civil, Electrical CAD | Parametric Spec, Tolerance & Safety Code Checks |
| 10 | **Education & Technical Content** | Instructional Designer, Tech Writer | Pedagogical Rubric, Accuracy & Localization Checks |

*(Honest scope boundary: Physical clinical or manual trades — such as surgery, construction, or auto repair — cannot be fully evaluated in a virtual software sandbox beyond theoretical/diagnostic modules.)*

---

## 5. Quick Start (Dual-Mode Deployment for Judges)

### Mode A: Instant Static Demo (0 Seconds — GitHub Pages / Vercel / Local File)
1. Double-click **`skill_to_job_mvp.html`** in the repository root (or deploy it directly to GitHub Pages / Vercel).
2. If no local backend is detected, the UI automatically switches to **`🟡 Standalone Client-Side Engine`** with identical mathematical formulas, Chaos Injection, 90-second Mini-Defense, and Zero-CV Offer Reveal.
3. Click **`🎯 Judge Quick-Demo Mode`** in the top bar to test Chaos Injection, Optimal $O(n)$ code, Slow $O(n^2)$ penalties, and OWASP Security Blocks in 1 click.

### Mode B: Full-Stack Local Server (1-Command Setup)
```bash
# 1. Install lightweight dependencies
pip install -r requirements.txt

# 2. (Optional) Copy environment template for live LLM augmentation
cp .env.example mvp/.env

# 3. Start FastAPI + AST Sandbox server
python3 -m uvicorn main:app --app-dir mvp --host 127.0.0.1 --port 8000 --reload
```
Then open:
- **Web Dashboard:** http://127.0.0.1:8000
- **Swagger / OpenAPI Docs:** http://127.0.0.1:8000/docs
- **Health & Architecture Status:** http://127.0.0.1:8000/api/status

### Run Automated Verification Tests
```bash
python3 -m unittest discover -s mvp -p "test_*.py" -v
```

---

## 5. Project Structure

```text
skills job/
├── README.md                 # Architecture, Math, SDG & Judge Guide
├── requirements.txt          # Minimal Python dependencies
├── .env.example              # Optional LLM API key template
├── skill_to_job_mvp.html     # Dual-Mode Frontend (Live FastAPI + Static Fallback)
└── mvp/
    ├── main.py               # FastAPI REST API (Chaos, 4D Eval, 90s Defense, Appeal, Zero-CV)
    ├── ml_engine.py          # 5 Core Modules (RAG, Sandbox, AST, Bayesian ELO, NL Filter)
    ├── database.py           # SQLite Schema & Anonymized Seed Dataset
    ├── test_pipeline.py      # End-to-End Automated Test Suite
    ├── requirements.txt      # Backend dependencies
    ├── run_mvp.sh / .bat     # 1-Click OS Launchers
    └── static/
        └── index.html        # Synced Frontend served by FastAPI
```
