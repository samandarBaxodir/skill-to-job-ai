import os
import sys
import unittest

# Ensure mvp/ is on sys.path
sys.path.insert(0, os.path.dirname(__file__))

from fastapi.testclient import TestClient  # noqa: E402
import database  # noqa: E402
from main import app  # noqa: E402
from ml_engine import DynamicScoringEngine, EmployerMatchmakingEngine, RAGKnowledgeBase  # noqa: E402


OPTIMAL_WEBHOOK_CODE = '''from typing import Any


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
'''

SUBOPTIMAL_WEBHOOK_CODE = '''def process_webhooks(events, max_per_merchant, chaos_mode=True):
    accepted = []
    rejected = 0
    for i in range(len(events)):
        ev = events[i]
        tx = ev.get("tx_id")
        m_id = ev.get("merchant_id")
        if not tx or not m_id or ev.get("amount", 0) <= 0:
            rejected += 1
            continue
        dup = False
        for old_tx in accepted:
            if old_tx == tx:
                dup = True
        if dup:
            rejected += 1
            continue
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
'''

INSECURE_CODE = '''import os

API_SECRET = "sk-live-9876543210abcdef123456"

def process_webhooks(events, max_per_merchant):
    try:
        os.system("echo pwned")
        return eval("[]")
    except:
        return []
'''


class TestSkillToJobPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Use fresh DB for deterministic test assertions
        if os.path.exists(database.DB_PATH):
            os.remove(database.DB_PATH)
        database.init_db()
        cls.client = TestClient(app)

    def test_01_status_and_rag_search(self) -> None:
        res = self.client.get("/api/status")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["zero_cv_privacy_guardrail"])
        self.assertIn("70% Deterministic", body["architecture"])

        rag_res = self.client.get("/api/rag/search?q=FinTech+VIP+webhook+rate+limiter")
        self.assertEqual(rag_res.status_code, 200)
        hits = rag_res.json()["results"]
        self.assertGreaterEqual(len(hits), 1)
        self.assertEqual(hits[0]["id"], "scenario_fintech_webhook")

    def test_02_dynamic_chaos_injection_weights(self) -> None:
        # Below 50% without force -> should not trigger
        r_wait = self.client.post("/api/tasks/1/chaos", json={"elapsed_pct": 30.0, "force": False})
        self.assertEqual(r_wait.status_code, 200)
        self.assertFalse(r_wait.json()["chaos_triggered"])

        # At 50% -> triggers and mutates weights
        r_trig = self.client.post("/api/tasks/1/chaos", json={"elapsed_pct": 50.0, "force": False})
        self.assertEqual(r_trig.status_code, 200)
        data = r_trig.json()
        self.assertTrue(data["chaos_triggered"])
        self.assertEqual(data["active_weights"]["w1_quality"], 0.50)
        self.assertIn("chaos_requirement_test", data["hidden_test_weight_shift"])

    def test_03_smooth_gamma_t_curve(self) -> None:
        self.assertEqual(DynamicScoringEngine.compute_gamma_t(0.0, 45.0), 1.25)
        self.assertEqual(DynamicScoringEngine.compute_gamma_t(45.0, 45.0), 1.0)
        self.assertEqual(DynamicScoringEngine.compute_gamma_t(90.0, 45.0), 0.75)
        mid = DynamicScoringEngine.compute_gamma_t(22.5, 45.0)
        self.assertAlmostEqual(mid, 1.25, places=3)

    def test_04_optimal_vs_suboptimal_vs_insecure_evaluation(self) -> None:
        # Optimal O(n) code
        r_opt = self.client.post(
            "/api/submissions/evaluate",
            json={"user_id": 1, "task_id": 1, "submitted_code": OPTIMAL_WEBHOOK_CODE, "chaos_active": True, "time_spent_minutes": 25.0},
        )
        self.assertEqual(r_opt.status_code, 200)
        opt = r_opt.json()
        self.assertEqual(opt["q_score"], 100.0)
        self.assertEqual(opt["s_score"], 100.0)
        self.assertEqual(opt["m_score"], 100.0)
        self.assertLessEqual(opt["final_score"], 100.0)
        self.assertGreaterEqual(opt["final_score"], 95.0)
        self.assertTrue(opt["elo_locked"])
        self.assertGreaterEqual(len(opt["xai_explanations"]), 4)
        # Ensure correct_index is NOT leaked to the client!
        for q in opt["defense_questions"]:
            self.assertNotIn("correct_index", q)
            self.assertIn("ast_node_ref", q)

        # Suboptimal O(n^2) code
        r_sub = self.client.post(
            "/api/submissions/evaluate",
            json={"user_id": 1, "task_id": 1, "submitted_code": SUBOPTIMAL_WEBHOOK_CODE, "chaos_active": True, "time_spent_minutes": 30.0},
        )
        self.assertEqual(r_sub.status_code, 200)
        sub = r_sub.json()
        self.assertLess(sub["m_score"], 60.0)
        self.assertLess(sub["s_score"], 75.0)

        # Insecure code (os.system, eval, hardcoded secret, bare except)
        r_sec = self.client.post(
            "/api/submissions/evaluate",
            json={"user_id": 1, "task_id": 1, "submitted_code": INSECURE_CODE, "chaos_active": True, "time_spent_minutes": 20.0},
        )
        self.assertEqual(r_sec.status_code, 200)
        sec = r_sec.json()
        self.assertTrue(sec["security_blocked"])
        self.assertEqual(sec["q_score"], 0.0)
        self.assertLess(sec["s_score"], 50.0)

    def test_05_defense_short_answer_timeout_and_hitl_appeal(self) -> None:
        r_eval = self.client.post(
            "/api/submissions/evaluate",
            json={"user_id": 1, "task_id": 1, "submitted_code": OPTIMAL_WEBHOOK_CODE, "chaos_active": True, "time_spent_minutes": 25.0},
        )
        eval_id = r_eval.json()["evaluation_id"]

        # Timeout test (> 95s) must fail and keep ELO locked
        r_to = self.client.post(
            "/api/submissions/defend",
            json={"evaluation_id": eval_id, "user_id": 1, "answers": [0, 0, 0], "client_elapsed_seconds": 105.0},
        )
        self.assertEqual(r_to.status_code, 200)
        self.assertFalse(r_to.json()["defense_passed"])
        self.assertTrue(r_to.json()["timed_out"])
        self.assertTrue(r_to.json()["elo_locked"])

        # Human-in-the-Loop Appeal
        r_app = self.client.post(
            "/api/submissions/appeal",
            json={"evaluation_id": eval_id, "user_id": 1, "reason": "Network lag caused 90s timer expiration."},
        )
        self.assertEqual(r_app.status_code, 200)
        self.assertEqual(r_app.json()["status"], "appeal_logged")

        # Short-answer semantic rubric matching within 90s -> passes & unlocks ELO
        r_pass = self.client.post(
            "/api/submissions/defend",
            json={
                "evaluation_id": eval_id,
                "user_id": 1,
                "short_answers": [
                    "seen_tx is a hash set providing O(1) lookup for O(n) total latency.",
                    "For VIP tier merchants we double the rate limit by 2x and return a dict with rejected_count.",
                    "Using .get() with early guard clauses prevents KeyError on malformed events.",
                ],
                "client_elapsed_seconds": 18.0,
            },
        )
        self.assertEqual(r_pass.status_code, 200)
        res_pass = r_pass.json()
        self.assertTrue(res_pass["defense_passed"])
        self.assertFalse(res_pass["elo_locked"])
        self.assertEqual(res_pass["correct_count"], 3)

    def test_06_zero_cv_privacy_nl_filter_and_offer_reveal(self) -> None:
        # NL semantic filter
        r_lb = self.client.get("/api/employer/leaderboard?search=Fast+Python+backend+dev+with+Standards+>=+85%")
        self.assertEqual(r_lb.status_code, 200)
        lb = r_lb.json()
        self.assertTrue(lb["zero_cv_enforced"])
        self.assertEqual(lb["active_predicates"]["min_s"], 85.0)
        self.assertEqual(lb["active_predicates"]["min_speed"], 1.05)
        self.assertGreater(len(lb["candidates"]), 0)

        # Verify ZERO PII leaked in blind mode
        for c in lb["candidates"]:
            self.assertNotIn("full_name", c)
            self.assertNotIn("email", c)
            self.assertNotIn("revealed_full_name", c)
            self.assertTrue(c["zero_cv_blind_mode"])
            self.assertTrue(c["blind_alias"].startswith("CAND-"))

        target_id = lb["candidates"][0]["id"]

        # Send Job Offer -> still Pending, PII still hidden
        r_offer = self.client.post(
            "/api/employer/offer",
            json={
                "employer_name": "FinTech Lab",
                "candidate_id": target_id,
                "position_title": "Python Backend Engineer",
                "salary_offer": "$1,500/mo",
                "message": "Impressed by your verified metrics!",
            },
        )
        self.assertEqual(r_offer.status_code, 200)
        offer_id = r_offer.json()["offer_id"]

        # Candidate explicitly accepts offer -> PII unlocks ONLY for target_id
        r_acc = self.client.post(f"/api/candidate/offers/{offer_id}/accept")
        self.assertEqual(r_acc.status_code, 200)
        self.assertIsNotNone(r_acc.json()["revealed_full_name"])

        r_lb2 = self.client.get("/api/employer/leaderboard")
        cands2 = {c["id"]: c for c in r_lb2.json()["candidates"]}
        self.assertTrue(cands2[target_id]["identity_revealed"])
        self.assertIn("revealed_full_name", cands2[target_id])
        # Other candidates must remain strictly blind!
        other_ids = [cid for cid in cands2 if cid != target_id]
        self.assertFalse(cands2[other_ids[0]]["identity_revealed"])
        self.assertNotIn("revealed_full_name", cands2[other_ids[0]])


if __name__ == "__main__":
    unittest.main()
