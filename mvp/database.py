import json
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "skill_to_job.db")

SCHEMA_SQL = """
-- 1. USERS TABLE (Interns & Employers; PII strictly stripped in Zero-CV endpoints)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    blind_alias TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('intern', 'employer')),
    specialization TEXT DEFAULT 'Python Backend',
    level TEXT DEFAULT 'Junior',
    company_name TEXT,
    elo_rating INTEGER DEFAULT 1200,
    rating_uncertainty REAL DEFAULT 120.0,
    tasks_completed INTEGER DEFAULT 0,
    avg_quality REAL DEFAULT 0.0,
    avg_standards REAL DEFAULT 0.0,
    avg_methodology REAL DEFAULT 0.0,
    avg_speed_mult REAL DEFAULT 1.0,
    verified_badge INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- 2. TASKS TABLE (RAG-Generated & Employer Real Backlog Tasks)
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    specialization TEXT NOT NULL DEFAULT 'Python Backend',
    difficulty TEXT NOT NULL CHECK(difficulty IN ('Junior', 'Middle', 'Senior')),
    deadline_minutes INTEGER NOT NULL,
    is_real_backlog INTEGER DEFAULT 0,
    company_author TEXT DEFAULT 'AI Task Engine',
    problem_statement TEXT NOT NULL,
    chaos_injection_spec TEXT NOT NULL,
    starter_code TEXT NOT NULL,
    optimal_solution_code TEXT NOT NULL,
    suboptimal_solution_code TEXT NOT NULL,
    weights_json TEXT NOT NULL,
    chaos_weights_json TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- 3. SUBMISSIONS TABLE (Code & Git Telemetry)
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    task_id INTEGER NOT NULL,
    submitted_code TEXT NOT NULL,
    git_commits_json TEXT NOT NULL,
    chaos_active INTEGER DEFAULT 0,
    time_spent_minutes REAL NOT NULL,
    deadline_minutes REAL NOT NULL,
    submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(task_id) REFERENCES tasks(id)
);

-- 4. EVALUATIONS TABLE (4D Grading + XAI + 90s AST Mini-Defense + HITL Appeal)
CREATE TABLE IF NOT EXISTS evaluations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id INTEGER NOT NULL,
    q_score REAL NOT NULL,
    s_score REAL NOT NULL,
    m_score REAL NOT NULL,
    gamma_t REAL NOT NULL,
    final_task_score REAL NOT NULL,
    elo_delta INTEGER NOT NULL,
    elo_locked INTEGER DEFAULT 1,
    defense_passed INTEGER DEFAULT 0,
    defense_score REAL DEFAULT 0.0,
    defense_started_at REAL NOT NULL,
    defense_questions_json TEXT NOT NULL,
    appeal_requested INTEGER DEFAULT 0,
    appeal_reason TEXT DEFAULT '',
    feedback_json TEXT NOT NULL,
    evaluated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(submission_id) REFERENCES submissions(id)
);

-- 5. JOB OFFERS TABLE (Zero-CV 1-Click Offer -> Candidate Acceptance unlocks PII)
CREATE TABLE IF NOT EXISTS job_offers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employer_name TEXT NOT NULL,
    candidate_id INTEGER NOT NULL,
    position_title TEXT NOT NULL,
    salary_offer TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT DEFAULT 'Pending' CHECK(status IN ('Pending', 'Accepted', 'Declined')),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(candidate_id) REFERENCES users(id)
);
"""

SEED_TASKS = [
    {
        "title": "1. High-Load Payment Webhook Deduplicator & Rate Limiter",
        "specialization": "Python Backend",
        "difficulty": "Junior",
        "deadline_minutes": 45,
        "is_real_backlog": 0,
        "company_author": "RAG Task Engine (FinTech Scenario)",
        "problem_statement": (
            "You are a backend intern on a FinTech payment gateway team. A legacy function "
            "`process_webhooks(events, max_per_merchant)` processes incoming payment webhooks.\n\n"
            "Core Requirements:\n"
            "1. Deduplication: Transactions with the same `tx_id` must be accepted ONLY ONCE.\n"
            "2. Rate Limiting: Accepted transactions per `merchant_id` must not exceed `max_per_merchant`.\n"
            "3. Performance: Time complexity must be O(n) (process 2,500+ events in < 25ms).\n"
            "4. Output: Return the list of accepted `tx_id` strings (or a dict when Chaos mode is active)."
        ),
        "chaos_injection_spec": (
            "CHAOS INJECTION (50% Elapsed Shift): Product Management introduced a VIP tier SLA! "
            "If `event.get('tier') == 'VIP'`, that merchant's burst rate limit doubles (`max_per_merchant * 2`). "
            "Return a structured dictionary: `{'accepted': [...], 'rejected_count': int}`."
        ),
        "starter_code": '''def process_webhooks(events: list[dict], max_per_merchant: int) -> list[str] | dict:
    """
    LEGACY CODE (Contains bugs and O(n^2) bottleneck):
    Each event: {"tx_id": str, "merchant_id": str, "amount": int, "tier": str}
    """
    accepted = []
    # BUG: O(n^2) linear scan and missing per-merchant rate limit!
    for ev in events:
        tx_id = ev.get("tx_id")
        if not tx_id or ev.get("amount", 0) <= 0:
            continue
        if tx_id not in accepted:
            accepted.append(tx_id)
    return accepted
''',
        "optimal_solution_code": '''from typing import Any


def process_webhooks(
    events: list[dict[str, Any]],
    max_per_merchant: int,
    chaos_mode: bool = True,
) -> list[str] | dict[str, Any]:
    """Process payment webhooks in O(n) time with deduplication and tier-aware rate limiting."""
    seen_tx: set[str] = set()
    merchant_counts: dict[str, int] = {}
    accepted: list[str] = []
    rejected_count: int = 0

    for event in events:
        tx_id = event.get("tx_id")
        merchant_id = event.get("merchant_id")
        amount = event.get("amount", 0)

        if not tx_id or not merchant_id or amount <= 0:
            rejected_count += 1
            continue

        if tx_id in seen_tx:
            rejected_count += 1
            continue

        is_vip = event.get("tier") == "VIP"
        effective_limit = max_per_merchant * 2 if is_vip else max_per_merchant
        current_count = merchant_counts.get(merchant_id, 0)

        if current_count >= effective_limit:
            rejected_count += 1
            continue

        seen_tx.add(tx_id)
        merchant_counts[merchant_id] = current_count + 1
        accepted.append(tx_id)

    if chaos_mode:
        return {"accepted": accepted, "rejected_count": rejected_count}
    return accepted
''',
        "suboptimal_solution_code": '''def process_webhooks(events, max_per_merchant, chaos_mode=True):
    accepted = []
    rejected = 0
    for i in range(len(events)):
        ev = events[i]
        tx = ev.get("tx_id")
        m_id = ev.get("merchant_id")
        if not tx or not m_id or ev.get("amount", 0) <= 0:
            rejected += 1
            continue
        # Suboptimal O(n^2) duplicate check over list
        dup = False
        for old_tx in accepted:
            if old_tx == tx:
                dup = True
        if dup:
            rejected += 1
            continue
        # Suboptimal recounting loop
        m_count = 0
        for j in range(i):
            if events[j].get("merchant_id") == m_id and events[j].get("tx_id") in accepted:
                m_count += 1
        limit = max_per_merchant * 2 if ev.get("tier") == "VIP" else max_per_merchant
        if m_count >= limit:
            rejected += 1
            continue
        accepted.append(tx)
    if chaos_mode:
        return {"accepted": accepted, "rejected_count": rejected}
    return accepted
''',
        "weights_json": json.dumps({"w1_quality": 0.45, "w2_standards": 0.30, "w3_methodology": 0.25}),
        "chaos_weights_json": json.dumps({"w1_quality": 0.50, "w2_standards": 0.25, "w3_methodology": 0.25}),
    },
    {
        "title": "2. AgroTech IoT Sensor Anomaly Aggregator (Stream Pipeline)",
        "specialization": "Python Backend",
        "difficulty": "Middle",
        "deadline_minutes": 60,
        "is_real_backlog": 1,
        "company_author": "AgroCluster Digital (Real Backlog)",
        "problem_statement": (
            "Optimize the `aggregate_sensor_alerts(readings, moisture_threshold)` function that processes "
            "real-time telemetry (`readings`) from smart greenhouse & drip-irrigation IoT sensors.\n\n"
            "Core Requirements:\n"
            "1. Ignore corrupted readings where `moisture < 0` or `moisture > 100`.\n"
            "2. Identify irrigation zones (`zone_id`) where moisture drops below `moisture_threshold`.\n"
            "3. In O(n) time complexity, return a dictionary mapping each critical `zone_id` to its minimum recorded moisture."
        ),
        "chaos_injection_spec": (
            "CHAOS INJECTION (50% Elapsed Shift): Heatwave emergency protocol activated! Whenever "
            "`temp_c > 38.0`, dynamically raise the required moisture threshold to `moisture_threshold + 10.0`. "
            "Return `{zone_id: min_moisture}`."
        ),
        "starter_code": '''def aggregate_sensor_alerts(readings: list[dict], moisture_threshold: float) -> dict[str, float]:
    """
    Each reading: {"zone_id": str, "moisture": float, "temp_c": float}
    Returns critical zones and their minimum recorded moisture level.
    """
    alerts = {}
    # TODO: Implement O(n) aggregation and Chaos heatwave rule (temp_c > 38.0)
    return alerts
''',
        "optimal_solution_code": '''from typing import Any


def aggregate_sensor_alerts(
    readings: list[dict[str, Any]],
    moisture_threshold: float,
) -> dict[str, float]:
    """Identify irrigation zones requiring urgent watering in O(n) time."""
    zone_min_moisture: dict[str, float] = {}

    for item in readings:
        zone_id = item.get("zone_id")
        moisture = item.get("moisture")
        temp_c = item.get("temp_c", 25.0)

        if not zone_id or moisture is None:
            continue
        if moisture < 0.0 or moisture > 100.0:
            continue

        dynamic_threshold = (
            moisture_threshold + 10.0 if temp_c > 38.0 else moisture_threshold
        )

        if moisture < dynamic_threshold:
            if zone_id not in zone_min_moisture or moisture < zone_min_moisture[zone_id]:
                zone_min_moisture[zone_id] = float(moisture)

    return zone_min_moisture
''',
        "suboptimal_solution_code": '''def aggregate_sensor_alerts(readings, moisture_threshold):
    res = {}
    for r in readings:
        z = r.get("zone_id")
        m = r.get("moisture")
        t = r.get("temp_c", 25)
        if not z or m is None or m < 0 or m > 100:
            continue
        th = moisture_threshold + 10 if t > 38 else moisture_threshold
        if m < th:
            if z not in res or m < res[z]:
                res[z] = float(m)
    return res
''',
        "weights_json": json.dumps({"w1_quality": 0.40, "w2_standards": 0.30, "w3_methodology": 0.30}),
        "chaos_weights_json": json.dumps({"w1_quality": 0.45, "w2_standards": 0.25, "w3_methodology": 0.30}),
    },
]

# Seed candidates (PII is stored internally ONLY for post-acceptance reveal; never exposed in Zero-CV APIs)
SEED_CANDIDATES = [
    # Quadrant 1: TOP Talent (Fast + High Quality & Standards)
    ("CAND-8412", "Sardorbek Alimov", "sardor@skilltojob.io", "Middle", 1485, 62.0, 9, 96.0, 92.5, 94.0, 1.16, 1),
    ("CAND-3905", "Madina Karimova", "madina@skilltojob.io", "Junior", 1440, 74.0, 7, 93.0, 90.0, 91.0, 1.12, 1),
    ("CAND-7120", "Javohir Tursunov", "javohir@skilltojob.io", "Middle", 1415, 68.0, 8, 91.0, 88.5, 89.0, 1.09, 1),
    ("CAND-5531", "Dilnoza Rustamova", "dilnoza@skilltojob.io", "Junior", 1390, 80.0, 6, 89.5, 87.0, 88.0, 1.14, 1),
    # Quadrant 2: Careful Architects (High Quality, Deliberate Speed)
    ("CAND-2094", "Bekzod Nurmatov", "bekzod@skilltojob.io", "Middle", 1335, 80.0, 6, 94.0, 95.0, 92.0, 0.86, 1),
    ("CAND-6388", "Nilufar Saidova", "nilufar@skilltojob.io", "Junior", 1295, 88.0, 5, 88.0, 91.0, 87.0, 0.91, 1),
    ("CAND-4471", "Otabek Xolmatov", "otabek@skilltojob.io", "Junior", 1270, 95.0, 4, 85.0, 86.0, 84.0, 0.84, 1),
    # Quadrant 3: Fast MVP Builders (High Speed, Moderate Standards)
    ("CAND-9183", "Ulug'bek Rahimov", "ulugbek@skilltojob.io", "Junior", 1280, 74.0, 7, 78.0, 71.0, 74.0, 1.19, 1),
    ("CAND-1760", "Shoxrux Sobirov", "shoxrux@skilltojob.io", "Junior", 1255, 80.0, 6, 75.0, 68.5, 72.0, 1.15, 1),
    # Quadrant 4: Learners (Developing Quality & Speed)
    ("CAND-3049", "Azizbek Qodirov", "azizbek@skilltojob.io", "Junior", 1140, 108.0, 3, 64.0, 62.0, 60.0, 0.82, 0),
    ("CAND-5827", "Kamola Yusupova", "kamola@skilltojob.io", "Junior", 1165, 108.0, 3, 68.0, 65.0, 66.0, 0.89, 1),
]


def get_db_connection(db_path: str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _schema_needs_reset(conn: sqlite3.Connection) -> bool:
    """Detect legacy MVP schema missing Zero-CV / Defense columns and cleanly migrate."""
    try:
        user_cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        eval_cols = {r["name"] for r in conn.execute("PRAGMA table_info(evaluations)").fetchall()}
        task_cols = {r["name"] for r in conn.execute("PRAGMA table_info(tasks)").fetchall()}
        if user_cols and "blind_alias" not in user_cols:
            return True
        if eval_cols and "defense_questions_json" not in eval_cols:
            return True
        if task_cols and "chaos_weights_json" not in task_cols:
            return True
    except sqlite3.Error:
        return True
    return False


def init_db(db_path: str | None = None) -> None:
    target = db_path or DB_PATH
    conn = get_db_connection(target)
    if _schema_needs_reset(conn):
        conn.close()
        if os.path.exists(target):
            os.remove(target)
        conn = get_db_connection(target)

    cur = conn.cursor()
    cur.executescript(SCHEMA_SQL)

    cur.execute("SELECT COUNT(*) as cnt FROM tasks")
    if cur.fetchone()["cnt"] == 0:
        for t in SEED_TASKS:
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
                    t["title"], t["specialization"], t["difficulty"], t["deadline_minutes"],
                    t["is_real_backlog"], t["company_author"], t["problem_statement"],
                    t["chaos_injection_spec"], t["starter_code"], t["optimal_solution_code"],
                    t["suboptimal_solution_code"], t["weights_json"], t["chaos_weights_json"],
                ),
            )

    cur.execute("SELECT COUNT(*) as cnt FROM users")
    if cur.fetchone()["cnt"] == 0:
        # Insert current demo intern user as ID 1
        cur.execute(
            """
            INSERT INTO users (
                blind_alias, full_name, email, role, specialization, level,
                elo_rating, rating_uncertainty, tasks_completed,
                avg_quality, avg_standards, avg_methodology, avg_speed_mult, verified_badge
            ) VALUES (?, ?, ?, 'intern', 'Python Backend', 'Junior', 1350, 92.0, 4, 86.0, 84.0, 85.0, 1.04, 1)
            """,
            ("CAND-0001 (You)", "Demo Python Intern", "demo.intern@skilltojob.io"),
        )
        for alias, name, email, lvl, elo, rd, cnt, q, s, m, spd, ver in SEED_CANDIDATES:
            cur.execute(
                """
                INSERT INTO users (
                    blind_alias, full_name, email, role, specialization, level,
                    elo_rating, rating_uncertainty, tasks_completed,
                    avg_quality, avg_standards, avg_methodology, avg_speed_mult, verified_badge
                ) VALUES (?, ?, ?, 'intern', 'Python Backend', ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (alias, name, email, lvl, elo, rd, cnt, q, s, m, spd, ver),
            )

    conn.commit()
    conn.close()
