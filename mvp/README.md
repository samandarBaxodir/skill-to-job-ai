# 🚀 SKILL TO JOB — AI-Powered Virtual Internship & 4D Talent Evaluation Platform (MVP)

> **EdTech + HR-Tech Startup MVP (Python Backend Developer Track)**  
> An intelligent virtual internship ecosystem that tests junior specialists through real production scenarios, legacy code refactoring, mid-task requirement changes (**Chaos Injection**), and strict deadlines — while ranking candidates for employers on an objective **2D "Speed vs. Quality" Matrix**.

---

## ⚡ QUICK START FOR EVALUATORS & JURY (2 WAYS TO RUN)

Evaluators, startup judges, and technical reviewers can test this MVP in **2 effortless modes** with zero complex setup:

### 🟢 MODE 1: Instant Zero-Install Mode (0 Seconds — Just Click & Open!)
If you do not want to open a terminal or install Python packages:
1. Simply double-click **`skill_to_job_mvp.html`** in the root folder (opens in Chrome, Safari, Edge, or Firefox).
2. A **Client-Side Autonomous Fallback Engine** is embedded directly inside the file — even without a running backend server, all buttons, 4D grading ($Q, S, M, \gamma(T)$), timed AI Mini-Defense questions, and the Employer 2D Matrix work **100% interactively!**

---

### 🔵 MODE 2: Full Backend Server Mode (FastAPI + Real Python AST Sandbox + SQLite)
To inspect real `subprocess` sandbox execution, `ast` static code analysis, the `SQLite` relational database, and interactive Swagger API documentation:

#### **macOS / Linux:**
Run this single command in your terminal:
```bash
./mvp/run_mvp.sh
```
*(Or manually: `cd mvp && pip install -r requirements.txt && python3 -m uvicorn main:app --reload`)*

#### **Windows:**
Double-click **`run_mvp.bat`** inside the `mvp/` folder.

Once the server starts, open:
* 🖥️ **Main Web Platform (UI):** [http://127.0.0.1:8000](http://127.0.0.1:8000)
* ⚙️ **Interactive API Docs (Swagger UI):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* 🩺 **AI & Modules Health Check:** [http://127.0.0.1:8000/api/status](http://127.0.0.1:8000/api/status)

---

## 🎯 2-MINUTE JURY DEMO WALKTHROUGH (What to Test)

You can experience the platform from **both user roles** using the top navigation tabs:

### 👨‍💻 Step 1: Intern Workspace (`1. Intern Workspace` Tab)
1. **Dynamic Task & Chaos Injection:** View the Python Backend problem statement and countdown timer on the left. Click **`⚡ Toggle Chaos Injection`** to simulate a sudden mid-task client requirement change (`VIP merchant 2x burst rate limit`).
2. **Compare Code Quality in 1 Click (3 Preset Buttons above the Code Editor):**
   * Click **`✨ Load Optimal O(n) Solution`** and then **`🚀 Run Sandbox Tests & Submit Solution`** $\rightarrow$ The sandbox passes all unit & high-load tests ($Q=100\%$), verifies PEP8/Type Hints/Docstrings ($S=100\%$), confirms $O(n)$ hash-set methodology ($M=100\%$), and applies the early delivery bonus ($\gamma(T)=1.15$) for a total of **115.0 pts**.
   * Click **`⚠️ Load Slow O(n²) Solution`** and submit $\rightarrow$ The AST analyzer catches nested quadratic loops ($O(n^2)$) and missing type annotations, dropping the score to **52.0 pts**!
3. **🛡 Timed AI Mini-Defense (Anti-Cheat Verification):** Upon submission, a modal opens with a **90-second timer and 3 AST-specific technical questions** about the submitted code. Click **`✔ Confirm Defense & Update Global ELO`** to verify authorship and increase your ELO rating (`1350 -> 1410`).

### 🏢 Step 2: Employer Dashboard (`2. Employer Dashboard` Tab)
1. **2D "Speed vs. Quality" Matrix:** Explore the interactive coordinate plane on the left categorizing candidates into 4 Quadrants (`Quadrant I: Top Talent`, `Quadrant II: Careful Architects`, `Quadrant III: Rapid MVP Sprinters`, `Quadrant IV: Developing Learners`).
2. **Natural-Language AI Filter:** Type *"fast 85"* in the search box or filter by `At least 85% (Top Tier)` — the chart and leaderboard immediately isolate Top-10% Python engineers.
3. **💼 1-Click Job Offer:** Click **`💼 Offer`** next to any candidate to send a direct Job Offer.
4. **📂 Company "Real Backlog" Mode:** Click **`+ Post Company "Real Backlog" Task`** to publish a real internal engineering task — it immediately appears in the Intern Workspace task selector!

---

## 🇺🇿 O'ZBEK TILIDA QISQACHA YO'RIQNOMA

1. **O'rnatmasdan ishga tushirish (1-klikda):** Papka ichidagi **`skill_to_job_mvp.html`** faylini ikki marta bosing — butun ingliz tilidagi MVP brauzerda darhol ishlaydi.
2. **To'liq Backend Server bilan ishga tushirish:** macOS/Linux'da `./mvp/run_mvp.sh` yoki Windows'da `mvp/run_mvp.bat` faylini ishga tushiring va `http://127.0.0.1:8000` manzilini oching.
3. **Taqdimotlar (`.pptx`):**
   * Ingliz tilida (14 slayd): **`Skill_to_Job_Presentation_EN.pptx`**
   * O'zbek tilida (14 slayd): **`Skill_to_Job_Presentation_UZ.pptx`**

---

## 📂 PROJECT FILE STRUCTURE

```text
skills job/
├── README.md                           # Evaluator & Jury Quick-Start Guide (this file)
├── skill_to_job_mvp.html               # 1-Click Standalone Web MVP (English UI)
├── Skill_to_Job_Presentation_EN.pptx   # 14-Slide Competition Presentation (English)
├── Skill_to_Job_Presentation_UZ.pptx   # 14-Slide Competition Presentation (Uzbek)
├── skill_to_job_ml_va_tizim_prompti.md # System & ML Architecture Specification
└── mvp/                                # Full-Stack FastAPI Backend & ML Engine (English)
    ├── main.py                         # FastAPI REST API Server
    ├── ml_engine.py                    # 5 Core AI/ML Modules (Sandbox, AST Linter, ELO, Defense)
    ├── database.py                     # SQLite Relational Schema & Seed Dataset
    ├── requirements.txt                # Python Dependencies
    ├── run_mvp.sh                      # 1-Click Launcher for macOS / Linux
    ├── run_mvp.bat                     # 1-Click Launcher for Windows
    └── static/
        └── index.html                  # Web Frontend (Intern Workspace + Employer 2D Matrix)
```
