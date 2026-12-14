import json
import os
import time
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from database import get_db_connection, init_db
from ml_engine import (
    AdaptiveTaskEngine,
    AntiCheatDefenseEngine,
    DynamicScoringEngine,
    EmployerMatchmakingEngine,
    MultiDimensionalEvaluator,
    RAGKnowledgeBase,
    load_env_key,
)

# Initialize SQLite database & seed data on startup
init_db()

app = FastAPI(
    title="Skill to Job — Hybrid AI Virtual Internship & Zero-CV Talent API",
    description=(
        "Cost-Optimized Hybrid AI Platform (70% Deterministic AST/Sandbox + 30% Targeted LLM/RAG) "
        "for 2027 Teens in AI Global Challenge."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChaosTriggerRequest(BaseModel):
    elapsed_pct: float = Field(default=50.0, ge=0.0, le=100.0)
    force: bool = False


class EvaluateRequest(BaseModel):
    user_id: int = 1
    task_id: int
    submitted_code: str
    git_commits: list[str] = Field(
        default_factory=lambda: [
            "8f21a0c - Initial legacy code analysis",
            "4b92e1d - Refactored to O(n) hash lookup & added PEP 484 annotations",
        ]
    )
    chaos_active: bool = True
    time_spent_minutes: float = 26.0


class DefenseRequest(BaseModel):
    evaluation_id: int
    user_id: int = 1
    answers: list[int] | None = None
    short_answers: list[str] | None = None
    client_elapsed_seconds: float | None = None


class AppealRequest(BaseModel):
    evaluation_id: int
    user_id: int = 1
    reason: str = Field(..., min_length=5, max_length=500)


class RealBacklogRequest(BaseModel):
    company_author: str
    title: str
    difficulty: str = "Middle"
    deadline_minutes: int = 45
    problem_statement: str
    chaos_injection_spec: str
    starter_code: str


class JobOfferRequest(BaseModel):
    employer_name: str
    candidate_id: int
    position_title: str
    salary_offer: str
    message: str


@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    html_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    if os.path.exists(html_path):
        return FileResponse(html_path)
    return HTMLResponse("<h1>Skill to Job API is running. Static UI not found.</h1>")


@app.get("/api/status")
def api_status():
    key = load_env_key()
    return {
        "status": "online",
        "version": "2.0.0",
        "architecture": "Cost-Optimized Hybrid AI (70% Deterministic AST/Sandbox + 30% Targeted LLM/RAG)",
        "zero_cv_privacy_guardrail": True,
        "ai_key_configured": bool(key),
        "llm_mode": "hybrid_live" if key else "deterministic_rag_fallback",
        "modules_active": [
            "1. RAG Knowledge Base & Mid-Session Chaos Injection Engine",
            "2. 4D Automated Sandbox & AST Evaluator (Q, S, M, gamma(T)) + XAI",
            "3. Bayesian-Adjusted ELO Skill Rating Engine",
            "4. 90-Second AST-Grounded AI Mini-Defense + HITL Appeal",
            "5. Zero-CV Employer 2D Speed vs. Quality Matrix & NL Semantic Filter",
        ],
    }


@app.get("/api/rag/search")
def rag_search(q: str = Query(..., min_length=2), top_k: int = Query(3, ge=1, le=5)):
    """Retrieve engineering scenarios and PEP/OWASP rubrics from the RAG vector layer."""
    hits = RAGKnowledgeBase.retrieve(query=q, top_k=top_k)
    return {"query": q, "results": hits}


@app.get("/api/tasks")
def list_tasks():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM tasks ORDER BY id ASC").fetchall()
    conn.close()
    tasks = []
    for r in rows:
        d = dict(r)
        d["weights"] = json.loads(d["weights_json"])
        d["chaos_weights"] = json.loads(d["chaos_weights_json"])
        tasks.append(d)
    return {"tasks": tasks}


@app.post("/api/tasks/generate")
def generate_ai_task(difficulty: str = "Middle"):
    new_t = AdaptiveTaskEngine.generate_task(difficulty=difficulty)
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) as cnt FROM tasks WHERE title = ?", (new_t["title"],))
    if cur.fetchone()["cnt"] == 0:
        cur.execute(
            """
            INSERT INTO tasks (
                title, specialization, difficulty, deadline_minutes, is_real_backlog,
                company_author, problem_statement, chaos_injection_spec,
                starter_code, optimal_solution_code, suboptimal_solution_code,
                weights_json, chaos_weights_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_t["title"], new_t["specialization"], new_t["difficulty"], new_t["deadline_minutes"],
                new_t["is_real_backlog"], new_t["company_author"], new_t["problem_statement"],
                new_t["chaos_injection_spec"], new_t["starter_code"], new_t["optimal_solution_code"],
                new_t["suboptimal_solution_code"], new_t["weights_json"], new_t["chaos_weights_json"],
            ),
        )
        conn.commit()
    conn.close()
    return list_tasks()


@app.post("/api/tasks/{task_id}/chaos")
def trigger_task_chaos(task_id: int, req: ChaosTriggerRequest):
    """Trigger mid-session Chaos Injection at >= 50% elapsed deadline or via Judge button."""
    conn = get_db_connection()
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    base_weights = json.loads(task["weights_json"])
    result = AdaptiveTaskEngine.trigger_chaos_injection(
        task_title=task["title"],
        problem_statement=task["problem_statement"],
        base_weights=base_weights,
        elapsed_pct=req.elapsed_pct,
        force=req.force,
    )
    return result


@app.post("/api/submissions/evaluate")
def evaluate_submission(req: EvaluateRequest):
    conn = get_db_connection()
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (req.task_id,)).fetchone()
    if not task:
        conn.close()
        raise HTTPException(status_code=404, detail="Task not found")

    user = conn.execute("SELECT * FROM users WHERE id = ?", (req.user_id,)).fetchone()
    prior_elo = int(user["elo_rating"]) if user else 1350
    prior_rd = float(user["rating_uncertainty"]) if user else 92.0

    weights = json.loads(task["chaos_weights_json"] if req.chaos_active else task["weights_json"])
    deadline_min = float(task["deadline_minutes"])

    # 1. Run Hardened Subprocess Sandbox (Q Score)
    sandbox_res = MultiDimensionalEvaluator.run_sandbox_tests(
        task_id=req.task_id,
        submitted_code=req.submitted_code,
        chaos_active=req.chaos_active,
    )
    q_score = sandbox_res["q_score"]

    # 2. Run Precision AST Static & Security Analysis (S% & M)
    ast_res = MultiDimensionalEvaluator.analyze_standards_and_methodology(
        submitted_code=req.submitted_code,
        git_commits=req.git_commits,
        chaos_active=req.chaos_active,
    )
    s_score = ast_res["s_score"]
    m_score = ast_res["m_score"]

    # 3. Compute Smooth gamma(T), Bounded Score_task [0, 100], and Bayesian/ELO Projection
    score_res = DynamicScoringEngine.calculate_total_score(
        q_score=q_score,
        s_score=s_score,
        m_score=m_score,
        time_spent_min=req.time_spent_minutes,
        deadline_min=deadline_min,
        weights=weights,
        current_elo=prior_elo,
        rating_uncertainty=prior_rd,
        difficulty=task["difficulty"],
    )

    # Build unified XAI explanation log
    q_xai = {
        "dimension": "Q",
        "feature": "Sandbox Execution & Load Benchmark",
        "delta": round(q_score - 100.0, 1) if q_score < 100.0 else 100.0,
        "impact": "positive" if q_score >= 75.0 else "negative",
        "reason": (
            f"Passed {sandbox_res['passed']}/{sandbox_res['total']} tests"
            + (f" (2,600 events in {sandbox_res['latency_ms']} ms)." if sandbox_res.get("latency_ms") is not None else ".")
        ),
    }
    xai_explanations = [q_xai] + ast_res["xai_features"] + [score_res["time_xai"]]

    # 4. Generate 3 AST-Grounded Mini-Defense Questions (store answers server-side)
    defense_questions_full = AntiCheatDefenseEngine.generate_defense_questions(
        submitted_code=req.submitted_code,
        ast_summary=ast_res["ast_summary"],
    )
    defense_started_at = time.time()

    # 5. Persist Submission & Preliminary Locked Evaluation
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO submissions (
            user_id, task_id, submitted_code, git_commits_json,
            chaos_active, time_spent_minutes, deadline_minutes
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            req.user_id,
            req.task_id,
            req.submitted_code,
            json.dumps(req.git_commits),
            1 if req.chaos_active else 0,
            req.time_spent_minutes,
            deadline_min,
        ),
    )
    sub_id = cur.lastrowid

    feedback_payload = {
        "tests": sandbox_res["tests"],
        "s_checks": ast_res["s_checks"],
        "m_checks": ast_res["m_checks"],
        "xai_explanations": xai_explanations,
        "weights": weights,
        "base_weighted": score_res["base_weighted"],
        "elo_details": score_res["elo_details"],
    }

    cur.execute(
        """
        INSERT INTO evaluations (
            submission_id, q_score, s_score, m_score, gamma_t,
            final_task_score, elo_delta, elo_locked, defense_passed,
            defense_score, defense_started_at, defense_questions_json, feedback_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, 0, 0.0, ?, ?, ?)
        """,
        (
            sub_id,
            q_score,
            s_score,
            m_score,
            score_res["gamma_t"],
            score_res["final_score"],
            score_res["elo_delta"],
            defense_started_at,
            json.dumps(defense_questions_full),
            json.dumps(feedback_payload),
        ),
    )
    eval_id = cur.lastrowid
    conn.commit()
    conn.close()

    # Strip correct_index & rubric_keywords from public response to prevent DevTools cheating
    public_questions = [
        {
            "id": q["id"],
            "ast_node_ref": q["ast_node_ref"],
            "question": q["question"],
            "options": q["options"],
        }
        for q in defense_questions_full
    ]

    return {
        "evaluation_id": eval_id,
        "submission_id": sub_id,
        "q_score": q_score,
        "s_score": s_score,
        "m_score": m_score,
        "gamma_t": score_res["gamma_t"],
        "base_weighted": score_res["base_weighted"],
        "raw_boosted_score": score_res["raw_boosted_score"],
        "final_score": score_res["final_score"],
        "elo_delta": score_res["elo_delta"],
        "elo_locked": True,
        "elo_details": score_res["elo_details"],
        "weights": weights,
        "chaos_active": req.chaos_active,
        "latency_ms": sandbox_res.get("latency_ms"),
        "security_blocked": sandbox_res.get("security_blocked", False),
        "tests": sandbox_res["tests"],
        "s_checks": ast_res["s_checks"],
        "m_checks": ast_res["m_checks"],
        "xai_explanations": xai_explanations,
        "defense_time_limit_seconds": int(AntiCheatDefenseEngine.DEFENSE_TIME_LIMIT_SECONDS),
        "defense_questions": public_questions,
    }


@app.post("/api/submissions/defend")
def verify_mini_defense(req: DefenseRequest):
    conn = get_db_connection()
    ev = conn.execute("SELECT * FROM evaluations WHERE id = ?", (req.evaluation_id,)).fetchone()
    if not ev:
        conn.close()
        raise HTTPException(status_code=404, detail="Evaluation record not found")

    questions = json.loads(ev["defense_questions_json"])
    server_elapsed = max(0.0, time.time() - float(ev["defense_started_at"]))
    effective_elapsed = max(server_elapsed, float(req.client_elapsed_seconds or 0.0))

    grade = AntiCheatDefenseEngine.evaluate_defense(
        questions=questions,
        selected_indices=req.answers,
        short_answers=req.short_answers,
        elapsed_seconds=effective_elapsed,
    )
    passed = grade["passed"]

    cur = conn.cursor()
    cur.execute(
        "UPDATE evaluations SET defense_passed = ?, defense_score = ?, elo_locked = ? WHERE id = ?",
        (1 if passed else 0, grade["defense_score"], 0 if passed else 1, req.evaluation_id),
    )

    user = conn.execute("SELECT * FROM users WHERE id = ?", (req.user_id,)).fetchone()
    new_elo = int(user["elo_rating"]) if user else 1350
    if passed and user and int(ev["elo_locked"]) == 1:
        cnt = int(user["tasks_completed"])
        new_cnt = cnt + 1
        new_q = round(((user["avg_quality"] * cnt) + ev["q_score"]) / new_cnt, 1)
        new_s = round(((user["avg_standards"] * cnt) + ev["s_score"]) / new_cnt, 1)
        new_m = round(((user["avg_methodology"] * cnt) + ev["m_score"]) / new_cnt, 1)
        new_spd = round(((user["avg_speed_mult"] * cnt) + ev["gamma_t"]) / new_cnt, 2)
        new_elo = max(1000, int(user["elo_rating"]) + int(ev["elo_delta"]))
        new_rd = round(max(45.0, float(user["rating_uncertainty"]) * 0.92), 1)

        cur.execute(
            """
            UPDATE users
            SET elo_rating = ?, rating_uncertainty = ?, tasks_completed = ?,
                avg_quality = ?, avg_standards = ?, avg_methodology = ?,
                avg_speed_mult = ?, verified_badge = 1
            WHERE id = ?
            """,
            (new_elo, new_rd, new_cnt, new_q, new_s, new_m, new_spd, req.user_id),
        )

    conn.commit()
    conn.close()

    return {
        "defense_passed": passed,
        "elo_locked": not passed,
        "defense_score": grade["defense_score"],
        "correct_count": grade["correct_count"],
        "total_questions": grade["total_questions"],
        "elapsed_seconds": round(effective_elapsed, 1),
        "timed_out": grade["timed_out"],
        "per_question": grade["per_question"],
        "new_elo_rating": new_elo,
        "appeal_available": not passed,
        "message": grade["message"],
    }


@app.post("/api/submissions/appeal")
def submit_hitl_appeal(req: AppealRequest):
    """Human-in-the-Loop (HITL) Fairness Appeal for contested automated/defense evaluations."""
    conn = get_db_connection()
    ev = conn.execute("SELECT * FROM evaluations WHERE id = ?", (req.evaluation_id,)).fetchone()
    if not ev:
        conn.close()
        raise HTTPException(status_code=404, detail="Evaluation record not found")

    conn.execute(
        "UPDATE evaluations SET appeal_requested = 1, appeal_reason = ? WHERE id = ?",
        (req.reason.strip(), req.evaluation_id),
    )
    conn.commit()
    conn.close()

    return {
        "status": "appeal_logged",
        "evaluation_id": req.evaluation_id,
        "human_review_sla": "24 hours",
        "message": "Human-in-the-Loop Appeal recorded. An engineering mentor will audit your AST trace and defense transcript.",
    }


@app.get("/api/employer/leaderboard")
def get_employer_leaderboard(
    min_standards: float = Query(0.0),
    min_speed: float = Query(0.0),
    quadrant: str = Query("ALL"),
    search: str = Query(""),
):
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM users WHERE role = 'intern' ORDER BY elo_rating DESC"
    ).fetchall()
    offers = conn.execute("SELECT * FROM job_offers ORDER BY id DESC").fetchall()
    conn.close()

    accepted_candidate_ids = {int(o["candidate_id"]) for o in offers if o["status"] == "Accepted"}

    nl_parsed = EmployerMatchmakingEngine.parse_natural_language_filter(search)
    pred = nl_parsed["predicates"]

    effective_min_q = float(pred["min_q"])
    effective_min_s = max(float(min_standards), float(pred["min_s"]))
    effective_min_m = float(pred["min_m"])
    effective_min_spd = max(float(min_speed), float(pred["min_speed"]))
    effective_quadrant = quadrant if quadrant != "ALL" else (pred["quadrant"] or "ALL")
    effective_level = pred["level"]
    verified_only = bool(pred["verified_only"])

    candidates = []
    quadrant_counts = {"Q1": 0, "Q2": 0, "Q3": 0, "Q4": 0}

    for rank_idx, r in enumerate(rows, start=1):
        raw_d = dict(r)
        q_info = EmployerMatchmakingEngine.classify_quadrant(
            avg_q=raw_d["avg_quality"],
            avg_s=raw_d["avg_standards"],
            speed_mult=raw_d["avg_speed_mult"],
        )
        raw_d.update(q_info)
        raw_d["rank"] = rank_idx
        raw_d["qs_combined"] = round((raw_d["avg_quality"] + raw_d["avg_standards"]) / 2.0, 1)
        quadrant_counts[q_info["quadrant_id"]] += 1

        if raw_d["avg_quality"] < effective_min_q:
            continue
        if raw_d["avg_standards"] < effective_min_s:
            continue
        if raw_d["avg_methodology"] < effective_min_m:
            continue
        if raw_d["avg_speed_mult"] < effective_min_spd:
            continue
        if effective_quadrant != "ALL" and raw_d["quadrant_id"] != effective_quadrant:
            continue
        if effective_level and raw_d["level"].lower() != effective_level.lower():
            continue
        if verified_only and not raw_d["verified_badge"]:
            continue

        # Zero-CV Privacy Guardrail: strip all PII unless candidate explicitly accepted an offer
        offer_accepted = int(raw_d["id"]) in accepted_candidate_ids
        sanitized = EmployerMatchmakingEngine.strip_pii(raw_d, offer_accepted=offer_accepted)
        candidates.append(sanitized)

    return {
        "zero_cv_enforced": True,
        "active_predicates": {
            "min_q": effective_min_q,
            "min_s": effective_min_s,
            "min_m": effective_min_m,
            "min_speed": effective_min_spd,
            "quadrant": effective_quadrant,
            "level": effective_level,
            "verified_only": verified_only,
            "nl_explanations": nl_parsed["explanations"],
        },
        "candidates": candidates,
        "quadrant_counts": quadrant_counts,
        "recent_offers": [dict(o) for o in offers],
    }


@app.post("/api/employer/backlog")
def create_employer_backlog_task(req: RealBacklogRequest):
    conn = get_db_connection()
    cur = conn.cursor()
    weights = json.dumps({"w1_quality": 0.45, "w2_standards": 0.30, "w3_methodology": 0.25})
    chaos_weights = json.dumps({"w1_quality": 0.50, "w2_standards": 0.25, "w3_methodology": 0.25})
    cur.execute(
        """
        INSERT INTO tasks (
            title, specialization, difficulty, deadline_minutes, is_real_backlog,
            company_author, problem_statement, chaos_injection_spec,
            starter_code, optimal_solution_code, suboptimal_solution_code,
            weights_json, chaos_weights_json
        ) VALUES (?, 'Python Backend', ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            req.title,
            req.difficulty,
            req.deadline_minutes,
            req.company_author,
            req.problem_statement,
            req.chaos_injection_spec,
            req.starter_code,
            req.starter_code,
            req.starter_code,
            weights,
            chaos_weights,
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {"status": "created", "task_id": new_id}


@app.post("/api/employer/offer")
def send_job_offer(req: JobOfferRequest):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO job_offers (employer_name, candidate_id, position_title, salary_offer, message, status)
        VALUES (?, ?, ?, ?, ?, 'Pending')
        """,
        (req.employer_name, req.candidate_id, req.position_title, req.salary_offer, req.message),
    )
    offer_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {
        "status": "Pending",
        "offer_id": offer_id,
        "zero_cv_notice": "Candidate identity remains strictly anonymized until they click Accept.",
        "message": "Blind Job Offer dispatched! PII will unlock only after candidate acceptance.",
    }


@app.post("/api/candidate/offers/{offer_id}/accept")
def accept_job_offer(offer_id: int):
    """Candidate explicitly accepts a 1-click Job Offer, lifting Zero-CV anonymity for that employer."""
    conn = get_db_connection()
    offer = conn.execute("SELECT * FROM job_offers WHERE id = ?", (offer_id,)).fetchone()
    if not offer:
        conn.close()
        raise HTTPException(status_code=404, detail="Offer not found")

    conn.execute("UPDATE job_offers SET status = 'Accepted' WHERE id = ?", (offer_id,))
    user = conn.execute("SELECT blind_alias, full_name, email FROM users WHERE id = ?", (offer["candidate_id"],)).fetchone()
    conn.commit()
    conn.close()

    return {
        "status": "Accepted",
        "offer_id": offer_id,
        "candidate_id": offer["candidate_id"],
        "blind_alias": user["blind_alias"] if user else None,
        "revealed_full_name": user["full_name"] if user else None,
        "revealed_email": user["email"] if user else None,
        "message": "Offer accepted! Zero-CV privacy lock lifted for this matched employer.",
    }
