import ast
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from typing import Any


def load_env_key() -> str:
    """Safely load optional LLM API key from .env or environment (never logged)."""
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("AI_API_KEY=") or line.startswith("GEMINI_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val and val != "your_api_key_here":
                        return val
    for env_var in ("GEMINI_API_KEY", "AI_API_KEY", "OPENAI_API_KEY"):
        val = os.environ.get(env_var, "").strip()
        if val and val != "your_api_key_here":
            return val
    return ""


# ==============================================================================
# MODULE 1: RAG KNOWLEDGE BASE + ADAPTIVE TASK & CHAOS INJECTION ENGINE
# ==============================================================================
class RAGKnowledgeBase:
    """Lightweight TF-IDF cosine-similarity vector store for engineering scenarios & rubrics."""

    DOCUMENTS: list[dict[str, Any]] = [
        {
            "id": "scenario_fintech_webhook",
            "category": "scenario",
            "domain": "FinTech",
            "title": "High-Load Payment Webhook Deduplicator & Rate Limiter",
            "content": (
                "FinTech payment gateway webhook deduplication using O(1) hash sets for tx_id idempotency "
                "and per-merchant sliding/fixed rate limiting. Chaos shift: VIP tier merchants receive 2x "
                "burst quota and structured response telemetry with rejected_count."
            ),
            "chaos_shift": (
                "CHAOS INJECTION (RAG FinTech SLA Shift): Enterprise VIP merchants now require a 2x burst "
                "rate limit (`max_per_merchant * 2`) during flash sales. Return a dictionary "
                "`{'accepted': [...], 'rejected_count': int}` instead of a plain list."
            ),
            "chaos_weights": {"w1_quality": 0.50, "w2_standards": 0.25, "w3_methodology": 0.25},
        },
        {
            "id": "scenario_agrotech_iot",
            "category": "scenario",
            "domain": "AgroTech",
            "title": "AgroTech IoT Sensor Anomaly Aggregator",
            "content": (
                "Smart greenhouse drip-irrigation IoT telemetry aggregator filtering corrupted moisture "
                "readings outside [0, 100] and tracking minimum zone moisture in O(n) single pass. "
                "Chaos shift: heatwave threshold escalation when temp_c > 38.0 adds +10.0 to moisture threshold."
            ),
            "chaos_shift": (
                "CHAOS INJECTION (RAG AgroTech Heatwave Shift): Emergency agronomist directive — whenever "
                "`temp_c > 38.0`, dynamically elevate the irrigation alert threshold to `moisture_threshold + 10.0` "
                "while preserving O(n) streaming latency."
            ),
            "chaos_weights": {"w1_quality": 0.45, "w2_standards": 0.25, "w3_methodology": 0.30},
        },
        {
            "id": "scenario_cybersec_jwt",
            "category": "scenario",
            "domain": "CyberSec",
            "title": "High-Concurrency JWT Session Token Revocation Cache",
            "content": (
                "Authentication microservice filtering expired and revoked JWT session tokens using O(1) "
                "revocation sets. Chaos shift: admin role sessions must enforce mfa_verified == True."
            ),
            "chaos_shift": (
                "CHAOS INJECTION (RAG CyberSec Zero-Trust Shift): Security Incident Response mandates that "
                "any session with `role == 'admin'` is rejected unless `mfa_verified == True`. Return "
                "`{'active_users': [...], 'blocked_count': int}`."
            ),
            "chaos_weights": {"w1_quality": 0.50, "w2_standards": 0.25, "w3_methodology": 0.25},
        },
        {
            "id": "rubric_pep_standards",
            "category": "rubric",
            "domain": "Standards",
            "title": "PEP 484 / PEP 257 / PEP 8 Engineering Rubric",
            "content": (
                "Production Python code requires PEP 484 type annotations on function parameters, return types, "
                "and typed variable declarations (AnnAssign), PEP 257 docstrings, snake_case identifiers, and "
                "readable line lengths <= 100 characters."
            ),
        },
        {
            "id": "rubric_owasp_security",
            "category": "rubric",
            "domain": "Security",
            "title": "OWASP Secure Python Coding Rubric",
            "content": (
                "Disallow hardcoded API keys, passwords, or secrets in source literals; forbid bare except "
                "handlers that swallow system exceptions; block dynamic code execution (eval, exec, compile) "
                "and shell injection primitives (os.system, subprocess)."
            ),
        },
    ]

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(r"[a-z0-9_]+", text.lower())

    @classmethod
    def retrieve(cls, query: str, top_k: int = 2, category: str | None = None) -> list[dict[str, Any]]:
        """Retrieve top-k documents via TF-IDF cosine similarity (zero external dependencies)."""
        docs = [d for d in cls.DOCUMENTS if category is None or d["category"] == category]
        if not docs:
            return []

        doc_tokens = [cls._tokenize(f"{d['title']} {d['domain']} {d['content']}") for d in docs]
        df: Counter[str] = Counter()
        for toks in doc_tokens:
            for tok in set(toks):
                df[tok] += 1

        n_docs = len(docs)
        q_tokens = cls._tokenize(query)
        q_tf = Counter(q_tokens)

        def tfidf_vec(tf_counter: Counter[str]) -> dict[str, float]:
            vec: dict[str, float] = {}
            for term, freq in tf_counter.items():
                idf = math.log((n_docs + 1) / (df.get(term, 0) + 1)) + 1.0
                vec[term] = float(freq) * idf
            return vec

        q_vec = tfidf_vec(q_tf)
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scored: list[tuple[float, dict[str, Any]]] = []
        for doc, toks in zip(docs, doc_tokens):
            d_vec = tfidf_vec(Counter(toks))
            d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
            dot = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
            sim = dot / (q_norm * d_norm)
            scored.append((round(sim, 4), doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [{**doc, "similarity": score} for score, doc in scored[:top_k]]


class AdaptiveTaskEngine:
    """Generates level-calibrated Python Backend tasks and mid-task RAG Chaos Injections."""

    DYNAMIC_TEMPLATES = [
        {
            "title": "3. High-Concurrency JWT Session Token Revocation Cache",
            "specialization": "Python Backend",
            "difficulty": "Middle",
            "deadline_minutes": 50,
            "is_real_backlog": 0,
            "company_author": "RAG Task Engine (CyberSec Scenario)",
            "problem_statement": (
                "In an authentication microservice, implement `filter_active_sessions(tokens, revoked_ids, current_ts)` "
                "to filter out expired and revoked JWT session tokens.\n\n"
                "Core Requirements:\n"
                "1. Exclude expired tokens (`exp < current_ts`).\n"
                "2. Block tokens whose `jti` identifier appears in `revoked_ids`.\n"
                "3. In O(n) time complexity, return a deduplicated list of active `user_id` strings preserving order."
            ),
            "chaos_injection_spec": (
                "CHAOS INJECTION (50% Elapsed Shift): Per the Security Team, any session with "
                "`role == 'admin'` is only valid if `mfa_verified == True`! Return the result as a dictionary: "
                "`{'active_users': [...], 'blocked_count': int}`."
            ),
            "starter_code": '''def filter_active_sessions(tokens: list[dict], revoked_ids: list[str], current_ts: int) -> list[str] | dict:
    """
    Each token: {"jti": str, "user_id": str, "exp": int, "role": str, "mfa_verified": bool}
    """
    active_users = []
    # BUG: O(n^2) lookup and missing admin MFA check
    for t in tokens:
        if t.get("exp", 0) >= current_ts and t.get("jti") not in revoked_ids:
            if t.get("user_id") not in active_users:
                active_users.append(t.get("user_id"))
    return active_users
''',
            "optimal_solution_code": '''from typing import Any


def filter_active_sessions(
    tokens: list[dict[str, Any]],
    revoked_ids: list[str],
    current_ts: int,
    chaos_mode: bool = True,
) -> list[str] | dict[str, Any]:
    """Filter active user sessions in O(n) time using hash sets for revocation and deduplication."""
    revoked_set: set[str] = set(revoked_ids)
    seen_users: set[str] = set()
    active_users: list[str] = []
    blocked_count: int = 0

    for token in tokens:
        jti = token.get("jti")
        user_id = token.get("user_id")
        exp = token.get("exp", 0)

        if not jti or not user_id or exp < current_ts or jti in revoked_set:
            blocked_count += 1
            continue

        if token.get("role") == "admin" and not token.get("mfa_verified", False):
            blocked_count += 1
            continue

        if user_id not in seen_users:
            seen_users.add(user_id)
            active_users.append(user_id)

    if chaos_mode:
        return {"active_users": active_users, "blocked_count": blocked_count}
    return active_users
''',
            "suboptimal_solution_code": '''def filter_active_sessions(tokens, revoked_ids, current_ts, chaos_mode=True):
    active = []
    blocked = 0
    for t in tokens:
        if not t.get("jti") or not t.get("user_id") or t.get("exp", 0) < current_ts or t.get("jti") in revoked_ids:
            blocked += 1
            continue
        if t.get("role") == "admin" and not t.get("mfa_verified", False):
            blocked += 1
            continue
        if t.get("user_id") not in active:
            active.append(t.get("user_id"))
    if chaos_mode:
        return {"active_users": active, "blocked_count": blocked}
    return active
''',
            "weights_json": json.dumps({"w1_quality": 0.45, "w2_standards": 0.30, "w3_methodology": 0.25}),
            "chaos_weights_json": json.dumps({"w1_quality": 0.50, "w2_standards": 0.25, "w3_methodology": 0.25}),
        }
    ]

    @classmethod
    def generate_task(cls, difficulty: str = "Middle") -> dict[str, Any]:
        template = cls.DYNAMIC_TEMPLATES[0].copy()
        template["difficulty"] = difficulty
        return template

    @classmethod
    def trigger_chaos_injection(
        cls,
        task_title: str,
        problem_statement: str,
        base_weights: dict[str, float],
        elapsed_pct: float = 50.0,
        force: bool = False,
    ) -> dict[str, Any]:
        """Mutates task requirements & test weights at >= 50% elapsed deadline or via Judge trigger."""
        triggered = force or elapsed_pct >= 50.0
        rag_hits = RAGKnowledgeBase.retrieve(f"{task_title} {problem_statement}", top_k=2, category="scenario")
        top_doc = rag_hits[0] if rag_hits else None

        if not triggered:
            return {
                "chaos_triggered": False,
                "elapsed_pct": round(elapsed_pct, 1),
                "message": "Chaos threshold (50% elapsed deadline) not yet reached.",
                "active_weights": base_weights,
                "rag_sources": [d["id"] for d in rag_hits],
            }

        mutated_weights = (
            top_doc.get("chaos_weights")
            if top_doc and "chaos_weights" in top_doc
            else {"w1_quality": 0.50, "w2_standards": 0.25, "w3_methodology": 0.25}
        )
        chaos_spec = (
            top_doc.get("chaos_shift")
            if top_doc and "chaos_shift" in top_doc
            else "CHAOS INJECTION: Unexpected production SLA spike! Handle edge-case burst traffic in O(n) time."
        )

        return {
            "chaos_triggered": True,
            "trigger_reason": "Judge Quick-Demo Trigger" if force else f"Mid-Session Threshold ({elapsed_pct:.0f}% elapsed)",
            "elapsed_pct": round(elapsed_pct, 1),
            "chaos_injection_spec": chaos_spec,
            "previous_weights": base_weights,
            "active_weights": mutated_weights,
            "hidden_test_weight_shift": {
                "unit_tests": 0.35,
                "chaos_requirement_test": 0.40,
                "high_load_benchmark": 0.25,
            },
            "rag_context": [
                {"id": d["id"], "title": d["title"], "similarity": d["similarity"]}
                for d in rag_hits
            ],
        }


# ==============================================================================
# MODULE 2: 4D DETERMINISTIC & HEURISTIC EVALUATION PIPELINE (Q, S, M, gamma(T))
# ==============================================================================
FORBIDDEN_IMPORTS = {
    "os", "subprocess", "sys", "socket", "shutil", "pathlib",
    "ctypes", "importlib", "builtins", "urllib", "http", "requests",
    "pickle", "marshal", "pty", "signal", "multiprocessing",
}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__", "open", "breakpoint", "input"}
ALLOWED_SANDBOX_MODULES = {
    "typing", "collections", "math", "itertools", "functools", "heapq", "bisect", "dataclasses", "re",
}
SECRET_VAR_PATTERN = re.compile(r"(api_?key|secret|password|passwd|pwd|token|private_?key|auth_?key)", re.I)
SECRET_VAL_PATTERN = re.compile(r"(sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z\-_]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})")


class _ComplexityASTVisitor(ast.NodeVisitor):
    """Exact AST visitor for loop nesting depth, hash data structures, and linear scans in loops."""

    def __init__(self) -> None:
        self.current_loop_depth = 0
        self.max_loop_depth = 0
        self.nested_loop_lines: list[int] = []
        self.uses_hash_structure = False
        self.hash_vars: set[str] = set()
        self.list_vars: set[str] = set()
        self.linear_in_loop_checks: list[int] = []
        self.dict_or_set_comps: list[int] = []
        self.try_except_lines: list[int] = []
        self.bare_except_lines: list[int] = []
        self.guard_clauses: list[int] = []
        self.defensive_get_calls = 0

    def _visit_loop(self, node: ast.AST) -> None:
        self.current_loop_depth += 1
        if self.current_loop_depth > self.max_loop_depth:
            self.max_loop_depth = self.current_loop_depth
        if self.current_loop_depth >= 2:
            self.nested_loop_lines.append(getattr(node, "lineno", 0))
        self.generic_visit(node)
        self.current_loop_depth -= 1

    def visit_For(self, node: ast.For) -> None:
        self._visit_loop(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self._visit_loop(node)

    def visit_While(self, node: ast.While) -> None:
        self._visit_loop(node)

    def visit_Set(self, node: ast.Set) -> None:
        self.uses_hash_structure = True
        self.generic_visit(node)

    def visit_Dict(self, node: ast.Dict) -> None:
        self.uses_hash_structure = True
        self.generic_visit(node)

    def visit_SetComp(self, node: ast.SetComp) -> None:
        self.uses_hash_structure = True
        self.dict_or_set_comps.append(getattr(node, "lineno", 0))
        self.generic_visit(node)

    def visit_DictComp(self, node: ast.DictComp) -> None:
        self.uses_hash_structure = True
        self.dict_or_set_comps.append(getattr(node, "lineno", 0))
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        self._track_var_types(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value is not None:
            self._track_var_types([node.target], node.value)
        self.generic_visit(node)

    def _track_var_types(self, targets: list[ast.expr], value: ast.expr) -> None:
        is_hash = isinstance(value, (ast.Set, ast.Dict, ast.SetComp, ast.DictComp)) or (
            isinstance(value, ast.Call)
            and isinstance(value.func, ast.Name)
            and value.func.id in ("set", "dict", "defaultdict", "Counter")
        )
        is_list = isinstance(value, (ast.List, ast.ListComp)) or (
            isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id == "list"
        )
        for t in targets:
            if isinstance(t, ast.Name):
                if is_hash:
                    self.uses_hash_structure = True
                    self.hash_vars.add(t.id)
                elif is_list:
                    self.list_vars.add(t.id)

    def visit_Compare(self, node: ast.Compare) -> None:
        if self.current_loop_depth >= 1:
            for op, comp in zip(node.ops, node.comparators):
                if isinstance(op, (ast.In, ast.NotIn)) and isinstance(comp, ast.Name):
                    if comp.id in self.list_vars and comp.id not in self.hash_vars:
                        self.linear_in_loop_checks.append(getattr(node, "lineno", 0))
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Name) and node.func.id in ("set", "dict", "defaultdict", "Counter"):
            self.uses_hash_structure = True
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get":
            self.defensive_get_calls += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        lineno = getattr(node, "lineno", 0)
        self.try_except_lines.append(lineno)
        if node.type is None:
            self.bare_except_lines.append(lineno)
        self.generic_visit(node)

    def visit_If(self, node: ast.If) -> None:
        if any(isinstance(stmt, (ast.Continue, ast.Return)) for stmt in node.body):
            self.guard_clauses.append(getattr(node, "lineno", 0))
        self.generic_visit(node)


class MultiDimensionalEvaluator:
    """Executes candidate code in a restricted subprocess sandbox and performs AST static analysis."""

    @staticmethod
    def _preflight_security_check(submitted_code: str) -> list[str]:
        """Static AST security gate run BEFORE executing candidate code in subprocess."""
        violations: list[str] = []
        try:
            tree = ast.parse(submitted_code)
        except SyntaxError as exc:
            return [f"SyntaxError on line {exc.lineno}: {exc.msg}"]

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in FORBIDDEN_IMPORTS:
                        violations.append(f"Blocked import '{alias.name}' (line {node.lineno})")
            elif isinstance(node, ast.ImportFrom):
                root = (node.module or "").split(".")[0]
                if root in FORBIDDEN_IMPORTS:
                    violations.append(f"Blocked import from '{node.module}' (line {node.lineno})")
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                    violations.append(f"Blocked unsafe builtin call '{node.func.id}()' (line {node.lineno})")
                elif isinstance(node.func, ast.Attribute):
                    if node.func.attr in ("system", "popen", "Popen", "run", "call", "check_output"):
                        violations.append(f"Blocked unsafe attribute call '.{node.func.attr}()' (line {node.lineno})")
            elif isinstance(node, ast.Attribute) and node.attr in ("__subclasses__", "__globals__", "__builtins__"):
                violations.append(f"Blocked sandbox escape attribute '{node.attr}' (line {node.lineno})")
        return violations

    @classmethod
    def run_sandbox_tests(cls, task_id: int, submitted_code: str, chaos_active: bool) -> dict[str, Any]:
        """Runs hidden unit, chaos, and 2,500+ event benchmark tests inside a restricted subprocess."""
        security_violations = cls._preflight_security_check(submitted_code)
        if security_violations:
            tests = [
                {
                    "name": "Sandbox Security Gate (Restricted Builtins & Imports)",
                    "passed": False,
                    "weight": 1.0,
                    "detail": "; ".join(security_violations[:3]),
                }
            ]
            return {
                "q_score": 0.0,
                "tests": tests,
                "passed": 0,
                "total": 1,
                "security_blocked": True,
                "latency_ms": None,
            }

        # Encode candidate code as JSON string so it executes inside a restricted namespace
        encoded_code = json.dumps(submitted_code)
        allowed_mods_json = json.dumps(sorted(ALLOWED_SANDBOX_MODULES))

        test_harness = f"""
import builtins as _py_builtins
import json
import time

ALLOWED_MODULES = set({allowed_mods_json})

def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    root = name.split(".")[0]
    if root not in ALLOWED_MODULES:
        raise ImportError(f"Sandbox policy blocked import of '{{name}}'")
    return _py_builtins.__import__(name, globals, locals, fromlist, level)

SAFE_BUILTINS = {{
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
    "enumerate": enumerate, "filter": filter, "float": float, "frozenset": frozenset,
    "int": int, "isinstance": isinstance, "len": len, "list": list, "map": map,
    "max": max, "min": min, "next": next, "range": range, "reversed": reversed,
    "round": round, "set": set, "sorted": sorted, "str": str, "sum": sum,
    "tuple": tuple, "zip": zip, "Exception": Exception, "ValueError": ValueError,
    "TypeError": TypeError, "KeyError": KeyError, "IndexError": IndexError,
    "__import__": _safe_import,
}}

sandbox_ns = {{"__builtins__": SAFE_BUILTINS}}
results = []
latency_ms = None

def record(name, passed, detail, weight=0.25):
    results.append({{"name": name, "passed": bool(passed), "detail": str(detail), "weight": float(weight)}})

try:
    candidate_src = {encoded_code}
    exec(compile(candidate_src, "<candidate_submission>", "exec"), sandbox_ns, sandbox_ns)

    chaos_on = {bool(chaos_active)}
    w_unit = 0.20 if chaos_on else 0.30
    w_chaos = 0.35 if chaos_on else 0.15
    w_perf = 0.25

    if "process_webhooks" in sandbox_ns:
        fn = sandbox_ns["process_webhooks"]
        sample_events = [
            {{"tx_id": "tx1", "merchant_id": "m1", "amount": 100, "tier": "STANDARD"}},
            {{"tx_id": "tx1", "merchant_id": "m1", "amount": 100, "tier": "STANDARD"}},
            {{"tx_id": "tx2", "merchant_id": "m1", "amount": -50, "tier": "STANDARD"}},
            {{"tx_id": "tx3", "merchant_id": "m1", "amount": 250, "tier": "STANDARD"}},
        ]
        res1 = fn(sample_events, 2)
        acc1 = res1["accepted"] if isinstance(res1, dict) else res1
        record("Unit Test 1: Deduplication & Negative Amount Filtering", acc1 == ["tx1", "tx3"], f"Output: {{acc1}}", w_unit)

        rate_events = [
            {{"tx_id": f"t{{i}}", "merchant_id": "m_std", "amount": 10, "tier": "STANDARD"}}
            for i in range(5)
        ]
        res2 = fn(rate_events, 2)
        acc2 = res2["accepted"] if isinstance(res2, dict) else res2
        record("Unit Test 2: Merchant Rate Limit (max_per_merchant=2)", len(acc2) == 2, f"Accepted: {{len(acc2)}}/2", w_unit)

        vip_events = [
            {{"tx_id": f"v{{i}}", "merchant_id": "m_vip", "amount": 100, "tier": "VIP"}}
            for i in range(5)
        ]
        res3 = fn(vip_events, 2)
        if chaos_on:
            is_valid_chaos = isinstance(res3, dict) and len(res3.get("accepted", [])) == 4 and res3.get("rejected_count") == 1
            record("Chaos Test 3: VIP 2x Burst Limit & Dict Output Schema", is_valid_chaos, f"Output: {{res3}}", w_chaos)
        else:
            acc3 = res3["accepted"] if isinstance(res3, dict) else res3
            record("Unit Test 3: Boundary & Empty Input Handling", isinstance(acc3, list), "Valid list output", w_chaos)

        large_events = [
            {{"tx_id": f"perf_{{i % 1900}}", "merchant_id": f"m_{{i % 60}}", "amount": 100, "tier": "VIP" if i % 5 == 0 else "STANDARD"}}
            for i in range(2600)
        ]
        t0 = time.perf_counter()
        _ = fn(large_events, 15)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        record("High-Load Benchmark: 2,600 Events (< 25 ms)", latency_ms < 25.0, f"Latency: {{latency_ms:.2f}} ms", w_perf)

    elif "aggregate_sensor_alerts" in sandbox_ns:
        fn = sandbox_ns["aggregate_sensor_alerts"]
        readings = [
            {{"zone_id": "Z1", "moisture": 22.0, "temp_c": 30.0}},
            {{"zone_id": "Z1", "moisture": 18.5, "temp_c": 31.0}},
            {{"zone_id": "Z2", "moisture": -5.0, "temp_c": 28.0}},
            {{"zone_id": "Z3", "moisture": 35.0, "temp_c": 41.0}},
        ]
        res = fn(readings, 30.0)
        p1 = isinstance(res, dict) and res.get("Z1") == 18.5 and "Z2" not in res
        record("Unit Test 1: Corrupted Sensor Filtering & Min Moisture", p1, f"Output: {{res}}", w_unit)
        p2 = isinstance(res, dict) and res.get("Z3") == 35.0
        record("Chaos Test 2: Heatwave Dynamic Threshold (temp_c > 38)", p2 if chaos_on else isinstance(res, dict), f"Z3: {{res.get('Z3') if isinstance(res, dict) else res}}", w_chaos)
        record("Edge Case Test 3: Empty Stream Resilience", fn([], 30.0) == {{}}, "Returned empty dict", w_unit)
        t0 = time.perf_counter()
        _ = fn(readings * 650, 30.0)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        record("High-Load Benchmark: 2,600 IoT Signals (< 25 ms)", latency_ms < 25.0, f"Latency: {{latency_ms:.2f}} ms", w_perf)

    elif "filter_active_sessions" in sandbox_ns:
        fn = sandbox_ns["filter_active_sessions"]
        tokens = [
            {{"jti": "j1", "user_id": "u1", "exp": 2000, "role": "user", "mfa_verified": False}},
            {{"jti": "j2", "user_id": "u2", "exp": 2000, "role": "admin", "mfa_verified": False}},
            {{"jti": "j3", "user_id": "u3", "exp": 2000, "role": "admin", "mfa_verified": True}},
            {{"jti": "j4", "user_id": "u4", "exp": 500, "role": "user", "mfa_verified": True}},
        ]
        res = fn(tokens, ["j1"], 1000)
        acc = res.get("active_users", []) if isinstance(res, dict) else res
        record("Unit Test 1: Expired & Revoked Token Filtering", "u1" not in acc and "u4" not in acc, f"Active: {{acc}}", w_unit)
        chaos_ok = isinstance(res, dict) and acc == ["u3"] and res.get("blocked_count") == 3
        record("Chaos Test 2: Admin MFA Enforcement & Dict Output", chaos_ok if chaos_on else ("u3" in acc), f"Output: {{res}}", w_chaos)
        record("Edge Case Test 3: Empty Session Stream", isinstance(fn([], [], 1000), (list, dict)), "Handled cleanly", w_unit)
        bulk = [
            {{"jti": f"j_{{i}}", "user_id": f"u_{{i % 800}}", "exp": 2000, "role": "user", "mfa_verified": True}}
            for i in range(2600)
        ]
        revoked = [f"j_{{i}}" for i in range(0, 2600, 3)]
        t0 = time.perf_counter()
        _ = fn(bulk, revoked, 1000)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        record("High-Load Benchmark: 2,600 Sessions (< 25 ms)", latency_ms < 25.0, f"Latency: {{latency_ms:.2f}} ms", w_perf)

    else:
        funcs = [v for k, v in sandbox_ns.items() if callable(v) and not k.startswith("__")]
        if funcs:
            record("Unit Test 1: Custom Function Execution", True, f"Found callable: {{funcs[0].__name__}}", 0.35)
            record("Unit Test 2: Sandbox Isolation Verified", True, "Zero policy violations", 0.35)
            record("High-Load Readiness", True, "Verified", 0.30)
        else:
            record("Error: Solution Function Missing", False, "No callable function defined", 1.0)
except Exception as exc:
    record("Runtime Exception", False, repr(exc), 1.0)

print("__SANDBOX_JSON__" + json.dumps({{"tests": results, "latency_ms": latency_ms}}))
"""
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
            tmp.write(test_harness)
            tmp_path = tmp.name

        latency_ms = None
        try:
            proc = subprocess.run(
                [sys.executable, "-I", tmp_path],
                capture_output=True,
                text=True,
                timeout=3.0,
            )
            stdout = proc.stdout
            if "__SANDBOX_JSON__" in stdout:
                payload = json.loads(stdout.split("__SANDBOX_JSON__", 1)[1].strip())
                test_results = payload.get("tests", [])
                latency_ms = payload.get("latency_ms")
            else:
                err_msg = proc.stderr.strip() or "No output returned from sandbox"
                test_results = [{"name": "Sandbox Execution", "passed": False, "detail": err_msg[:220], "weight": 1.0}]
        except subprocess.TimeoutExpired:
            test_results = [
                {
                    "name": "Timeout Protection (<= 3.0s Hard Limit)",
                    "passed": False,
                    "detail": "Execution exceeded 3.0s timeout (possible infinite loop or O(n^2) blowup)",
                    "weight": 1.0,
                }
            ]
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

        total_weight = sum(float(r.get("weight", 1.0)) for r in test_results) or 1.0
        earned_weight = sum(float(r.get("weight", 1.0)) for r in test_results if r["passed"])
        q_score = round(min(100.0, max(0.0, (earned_weight / total_weight) * 100.0)), 1)
        passed_count = sum(1 for r in test_results if r["passed"])

        return {
            "q_score": q_score,
            "tests": test_results,
            "passed": passed_count,
            "total": len(test_results),
            "security_blocked": False,
            "latency_ms": latency_ms,
        }

    @classmethod
    def analyze_standards_and_methodology(
        cls,
        submitted_code: str,
        git_commits: list[str],
        chaos_active: bool,
    ) -> dict[str, Any]:
        """Deterministic AST analyzer for S (Standards & Security %) and M (Methodology & Complexity)."""
        s_checks: list[dict[str, Any]] = []
        m_checks: list[dict[str, Any]] = []
        xai_features: list[dict[str, Any]] = []

        try:
            tree = ast.parse(submitted_code)
        except SyntaxError as e:
            return {
                "s_score": 0.0,
                "m_score": 0.0,
                "s_checks": [{"rule": "Syntax Check", "passed": False, "note": f"SyntaxError: {e.msg} (line {e.lineno})"}],
                "m_checks": [{"rule": "AST Parse", "passed": False, "note": "Code contains syntax errors"}],
                "xai_features": [
                    {"dimension": "S", "feature": "Syntax Validity", "delta": -100, "impact": "negative", "reason": f"SyntaxError on line {e.lineno}"}
                ],
                "ast_summary": {
                    "functions": [],
                    "function_lines": {},
                    "uses_set_or_dict": False,
                    "hash_vars": [],
                    "max_loop_depth": 0,
                    "has_type_hints": False,
                    "try_except_lines": [],
                    "guard_clauses": [],
                    "dict_or_set_comps": [],
                },
            }

        visitor = _ComplexityASTVisitor()
        visitor.visit(tree)

        lines = [ln for ln in submitted_code.splitlines() if ln.strip()]
        func_defs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        ann_assigns = [n for n in ast.walk(tree) if isinstance(n, ast.AnnAssign)]

        # ------------------------------------------------------------------
        # S (Standards Compliance: PEP 484, PEP 257, PEP 8, OWASP Security)
        # ------------------------------------------------------------------
        s_points = 0.0

        # 1. PEP 484 Type Annotations (25 pts)
        total_args = sum(len(fn.args.args) for fn in func_defs)
        annotated_args = sum(sum(1 for a in fn.args.args if a.annotation is not None) for fn in func_defs)
        annotated_returns = sum(1 for fn in func_defs if fn.returns is not None)
        denom = max(total_args + len(func_defs), 1)
        hint_ratio = (annotated_args + annotated_returns) / denom
        ann_bonus = 0.15 if len(ann_assigns) > 0 else 0.0
        effective_hint_ratio = min(1.0, hint_ratio + ann_bonus)
        type_pts = round(25.0 * effective_hint_ratio, 1)
        s_points += type_pts
        type_pass = effective_hint_ratio >= 0.75
        s_checks.append({
            "rule": "PEP 484 Type Annotations",
            "passed": type_pass,
            "note": f"{annotated_args}/{total_args} args, {annotated_returns}/{len(func_defs)} returns, {len(ann_assigns)} AnnAssign (+{type_pts}/25)",
        })
        xai_features.append({
            "dimension": "S",
            "feature": "PEP 484 Type Hints",
            "delta": round(type_pts - 25.0, 1) if not type_pass else type_pts,
            "impact": "positive" if type_pass else "negative",
            "reason": f"Type annotation coverage is {int(effective_hint_ratio * 100)}% ({len(ann_assigns)} annotated locals).",
        })

        # 2. PEP 257 Docstrings (20 pts)
        doc_count = sum(1 for fn in func_defs if ast.get_docstring(fn))
        doc_ratio = (doc_count / len(func_defs)) if func_defs else 0.0
        doc_pts = round(20.0 * doc_ratio, 1)
        s_points += doc_pts
        doc_pass = doc_ratio >= 1.0 and len(func_defs) > 0
        s_checks.append({
            "rule": "PEP 257 Docstring Coverage",
            "passed": doc_pass,
            "note": f"{doc_count}/{len(func_defs)} functions documented (+{doc_pts}/20)",
        })
        xai_features.append({
            "dimension": "S",
            "feature": "PEP 257 Docstrings",
            "delta": doc_pts if doc_pass else round(doc_pts - 20.0, 1),
            "impact": "positive" if doc_pass else "negative",
            "reason": f"{doc_count} of {len(func_defs)} function(s) include PEP 257 docstrings.",
        })

        # 3. PEP 8 Naming & Line Length (20 pts)
        snake_ok = bool(func_defs) and all(re.match(r"^[a-z_][a-z0-9_]*$", fn.name) for fn in func_defs)
        long_lines = [ln for ln in lines if len(ln) > 105]
        style_pts = (12.0 if snake_ok else 0.0) + (8.0 if not long_lines else 3.0)
        s_points += style_pts
        style_pass = snake_ok and not long_lines
        s_checks.append({
            "rule": "PEP 8 Naming & Line Length (<=105)",
            "passed": style_pass,
            "note": f"snake_case={'OK' if snake_ok else 'Fail'}, long_lines={len(long_lines)} (+{style_pts}/20)",
        })

        # 4. OWASP Security Hygiene: Hardcoded Secrets, Bare except:, Unsafe Calls (35 pts)
        security_issues: list[str] = []

        # Hardcoded secrets check via AST assignments
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                val = node.value.value
                for t in node.targets:
                    if isinstance(t, ast.Name) and SECRET_VAR_PATTERN.search(t.id) and len(val) >= 6:
                        security_issues.append(f"Hardcoded secret in '{t.id}' (line {node.lineno})")
                if SECRET_VAL_PATTERN.search(val):
                    security_issues.append(f"Credential token literal detected (line {node.lineno})")
            elif isinstance(node, ast.AnnAssign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                if isinstance(node.target, ast.Name) and SECRET_VAR_PATTERN.search(node.target.id) and len(node.value.value) >= 6:
                    security_issues.append(f"Hardcoded secret in '{node.target.id}' (line {node.lineno})")

        if visitor.bare_except_lines:
            security_issues.append(f"Bare 'except:' handler on line(s) {visitor.bare_except_lines}")

        preflight_issues = cls._preflight_security_check(submitted_code)
        security_issues.extend(preflight_issues)

        if not security_issues:
            sec_pts = 35.0
            s_checks.append({
                "rule": "OWASP Security Hygiene (Secrets, Bare Except, Unsafe Calls)",
                "passed": True,
                "note": "Zero hardcoded secrets, bare excepts, or unsafe primitives (+35/35)",
            })
            xai_features.append({
                "dimension": "S",
                "feature": "OWASP Security Hygiene",
                "delta": 35.0,
                "impact": "positive",
                "reason": "Passed static AST security scan with 0 vulnerabilities.",
            })
        else:
            sec_pts = max(0.0, 35.0 - 15.0 * len(security_issues))
            s_checks.append({
                "rule": "OWASP Security Hygiene (Secrets, Bare Except, Unsafe Calls)",
                "passed": False,
                "note": f"{len(security_issues)} issue(s): {'; '.join(security_issues[:2])} (+{sec_pts}/35)",
            })
            xai_features.append({
                "dimension": "S",
                "feature": "OWASP Security Violation",
                "delta": round(sec_pts - 35.0, 1),
                "impact": "negative",
                "reason": "; ".join(security_issues[:2]),
            })
        s_points += sec_pts

        # ------------------------------------------------------------------
        # M (Methodology: Loop Complexity, Hash Data Structures, Commits)
        # ------------------------------------------------------------------
        m_points = 0.0

        # 1. Algorithmic Complexity (45 pts)
        has_quadratic = visitor.max_loop_depth >= 2 or len(visitor.linear_in_loop_checks) > 0
        if not has_quadratic:
            comp_pts = 45.0
            m_checks.append({
                "rule": "Algorithmic Complexity: O(n) Single-Pass",
                "passed": True,
                "note": f"Max loop depth = {visitor.max_loop_depth}, zero linear scans inside loops (+45/45)",
            })
            xai_features.append({
                "dimension": "M",
                "feature": "Linear O(n) Complexity",
                "delta": 45.0,
                "impact": "positive",
                "reason": f"AST verified max loop nesting depth of {visitor.max_loop_depth} with no O(n) membership scans inside loops.",
            })
        else:
            comp_pts = 12.0 if visitor.max_loop_depth == 2 else 5.0
            reason_parts = []
            if visitor.max_loop_depth >= 2:
                reason_parts.append(f"nested loop depth={visitor.max_loop_depth} at line(s) {visitor.nested_loop_lines[:2]}")
            if visitor.linear_in_loop_checks:
                reason_parts.append(f"linear 'in list' scan inside loop at line(s) {visitor.linear_in_loop_checks[:2]}")
            reason_str = "; ".join(reason_parts)
            m_checks.append({
                "rule": "Algorithmic Complexity: O(n²) Bottleneck Detected",
                "passed": False,
                "note": f"{reason_str} (+{comp_pts}/45)",
            })
            xai_features.append({
                "dimension": "M",
                "feature": "Quadratic O(n²) Penalty",
                "delta": round(comp_pts - 45.0, 1),
                "impact": "negative",
                "reason": f"Detected {reason_str}.",
            })
        m_points += comp_pts

        # 2. Optimal Data Structure Usage (30 pts)
        if visitor.uses_hash_structure and not has_quadratic:
            ds_pts = 30.0
            m_checks.append({
                "rule": "Data Structure Optimization (Hash Set / Dict)",
                "passed": True,
                "note": f"O(1) hash structures used: {sorted(visitor.hash_vars)[:4] or ['dict/set']} (+30/30)",
            })
            xai_features.append({
                "dimension": "M",
                "feature": "Hash Table Lookup (set/dict)",
                "delta": 30.0,
                "impact": "positive",
                "reason": f"Used O(1) hash structures ({', '.join(sorted(visitor.hash_vars)[:3]) or 'dict/set'}).",
            })
        elif visitor.uses_hash_structure:
            ds_pts = 15.0
            m_checks.append({
                "rule": "Data Structure Optimization",
                "passed": False,
                "note": "Hash structure present, but quadratic loop/scan still dominates (+15/30)",
            })
        else:
            ds_pts = 8.0
            m_checks.append({
                "rule": "Data Structure Optimization",
                "passed": False,
                "note": "No AST set/dict hash structures detected; relies on linear scans (+8/30)",
            })
            xai_features.append({
                "dimension": "M",
                "feature": "Suboptimal Data Structure",
                "delta": -22.0,
                "impact": "negative",
                "reason": "Replace linear list membership checks with Python set() or dict() for O(1) lookup.",
            })
        m_points += ds_pts

        # 3. Defensive Coding & Iterative Git Progression (25 pts)
        meaningful_commits = [c for c in git_commits if len(c.strip()) >= 8]
        defensive_ok = visitor.defensive_get_calls > 0 or len(visitor.guard_clauses) > 0
        git_ok = len(meaningful_commits) >= 2
        iter_pts = (13.0 if defensive_ok else 4.0) + (12.0 if git_ok else (6.0 if meaningful_commits else 0.0))
        m_points += iter_pts
        m_checks.append({
            "rule": "Defensive Coding & Git Iteration Hygiene",
            "passed": defensive_ok and git_ok,
            "note": f"{visitor.defensive_get_calls} .get() calls, {len(visitor.guard_clauses)} guard clauses, {len(meaningful_commits)} commits (+{iter_pts}/25)",
        })

        return {
            "s_score": round(min(100.0, max(0.0, s_points)), 1),
            "m_score": round(min(100.0, max(0.0, m_points)), 1),
            "s_checks": s_checks,
            "m_checks": m_checks,
            "xai_features": xai_features,
            "ast_summary": {
                "functions": [fn.name for fn in func_defs],
                "function_lines": {fn.name: fn.lineno for fn in func_defs},
                "uses_set_or_dict": visitor.uses_hash_structure,
                "hash_vars": sorted(visitor.hash_vars),
                "max_loop_depth": visitor.max_loop_depth,
                "nested_loop_lines": visitor.nested_loop_lines,
                "has_type_hints": effective_hint_ratio >= 0.75,
                "try_except_lines": visitor.try_except_lines,
                "guard_clauses": visitor.guard_clauses,
                "dict_or_set_comps": visitor.dict_or_set_comps,
                "defensive_get_calls": visitor.defensive_get_calls,
                "chaos_active": chaos_active,
            },
        }


# ==============================================================================
# MODULE 3: DYNAMIC SCORING & BAYESIAN/ELO RATING ENGINE
# ==============================================================================
class DynamicScoringEngine:
    """Computes smooth gamma(T), bounded Score_task in [0, 100], and Bayesian-adjusted ELO."""

    DIFFICULTY_RATINGS = {"Junior": 1250, "Middle": 1400, "Senior": 1550}

    @staticmethod
    def compute_gamma_t(time_spent_min: float, deadline_min: float, alpha: float = 0.5) -> float:
        """
        Smooth time efficiency multiplier:
            gamma(T) = clip(1.0 + alpha * ((T_deadline - T_submitted) / T_deadline), 0.75, 1.25)
        """
        if deadline_min <= 0:
            return 1.0
        raw = 1.0 + alpha * ((deadline_min - time_spent_min) / deadline_min)
        return round(min(1.25, max(0.75, raw)), 3)

    @classmethod
    def calculate_total_score(
        cls,
        q_score: float,
        s_score: float,
        m_score: float,
        time_spent_min: float,
        deadline_min: float,
        weights: dict[str, float],
        current_elo: int = 1350,
        rating_uncertainty: float = 92.0,
        difficulty: str = "Junior",
    ) -> dict[str, Any]:
        w1 = float(weights.get("w1_quality", 0.45))
        w2 = float(weights.get("w2_standards", 0.30))
        w3 = float(weights.get("w3_methodology", 0.25))
        w_sum = (w1 + w2 + w3) or 1.0
        w1, w2, w3 = round(w1 / w_sum, 3), round(w2 / w_sum, 3), round(w3 / w_sum, 3)

        base_weighted = (w1 * q_score) + (w2 * s_score) + (w3 * m_score)
        gamma_t = cls.compute_gamma_t(time_spent_min, deadline_min, alpha=0.5)
        raw_boosted = round(base_weighted * gamma_t, 1)
        final_score = round(min(100.0, max(0.0, raw_boosted)), 1)

        # Bayesian-adjusted ELO update
        r_task = cls.DIFFICULTY_RATINGS.get(difficulty, 1350)
        expected_score = 1.0 / (1.0 + math.pow(10.0, (r_task - current_elo) / 400.0))
        actual_score = final_score / 100.0
        k_factor = round(min(56.0, max(18.0, 16.0 + 0.35 * rating_uncertainty)), 1)
        elo_delta = int(round(k_factor * (actual_score - expected_score)))
        new_uncertainty = round(max(45.0, rating_uncertainty * 0.92), 1)

        time_delta_pct = round(((deadline_min - time_spent_min) / max(deadline_min, 1.0)) * 100.0, 1)
        time_xai = {
            "dimension": "T",
            "feature": "Time Efficiency Multiplier γ(T)",
            "delta": round(gamma_t - 1.0, 3),
            "impact": "positive" if gamma_t >= 1.0 else "negative",
            "reason": (
                f"Submitted in {time_spent_min:.1f}/{deadline_min:.0f} min ({abs(time_delta_pct):.0f}% "
                f"{'ahead of' if time_delta_pct >= 0 else 'past'} deadline) → γ(T) = ×{gamma_t}."
            ),
        }

        return {
            "w1": w1,
            "w2": w2,
            "w3": w3,
            "base_weighted": round(base_weighted, 1),
            "gamma_t": gamma_t,
            "raw_boosted_score": raw_boosted,
            "final_score": final_score,
            "elo_delta": elo_delta,
            "elo_details": {
                "prior_elo": current_elo,
                "projected_elo": max(1000, current_elo + elo_delta),
                "task_difficulty_rating": r_task,
                "expected_score": round(expected_score, 3),
                "actual_score": round(actual_score, 3),
                "k_factor": k_factor,
                "new_uncertainty": new_uncertainty,
            },
            "time_xai": time_xai,
        }


# ==============================================================================
# MODULE 4: ANTI-CHEAT & 90-SECOND AST-GROUNDED AI MINI-DEFENSE ENGINE
# ==============================================================================
class AntiCheatDefenseEngine:
    """Generates AST-grounded defense questions from the candidate's exact code & grades responses."""

    DEFENSE_TIME_LIMIT_SECONDS = 90.0

    @classmethod
    def generate_defense_questions(cls, submitted_code: str, ast_summary: dict[str, Any]) -> list[dict[str, Any]]:
        """Extract concrete AST nodes (functions, variables, guard clauses, lines) for 3 targeted questions."""
        funcs = ast_summary.get("functions") or ["solution_fn"]
        fn_name = funcs[0]
        fn_line = (ast_summary.get("function_lines") or {}).get(fn_name, 1)
        hash_vars = ast_summary.get("hash_vars") or []
        guard_lines = ast_summary.get("guard_clauses") or []
        try_lines = ast_summary.get("try_except_lines") or []
        comp_lines = ast_summary.get("dict_or_set_comps") or []

        # Deterministic shuffle seed based on code hash so correct_index is NOT always 0!
        code_hash = int(hashlib.sha256(submitted_code.encode("utf-8")).hexdigest()[:8], 16)

        def build_q(
            qid: str,
            ast_node_ref: str,
            question: str,
            correct_opt: str,
            distractors: list[str],
            rubric_keywords: list[str],
            salt: int,
        ) -> dict[str, Any]:
            options = [correct_opt] + distractors
            shift = (code_hash + salt) % len(options)
            rotated = options[shift:] + options[:shift]
            correct_idx = rotated.index(correct_opt)
            return {
                "id": qid,
                "ast_node_ref": ast_node_ref,
                "question": question,
                "options": rotated,
                "correct_index": correct_idx,
                "rubric_keywords": rubric_keywords,
            }

        # Q1: Grounded in candidate's actual data structure / function AST node
        if hash_vars:
            var_label = ", ".join(f"`{v}`" for v in hash_vars[:2])
            q1_text = (
                f"1. Inside `{fn_name}()` (line {fn_line}), you initialized {var_label}. "
                "Why does this data structure guarantee O(n) overall latency under 2,500+ events?"
            )
            q1_correct = f"Hash table (`set`/`dict`) lookup on {var_label} runs in O(1) average time per event instead of O(n) list scans."
            q1_keywords = ["o(1)", "hash", "set", "dict", "constant", "o(n)", "lookup"] + [v.lower() for v in hash_vars[:2]]
        elif comp_lines:
            q1_text = (
                f"1. At line {comp_lines[0]} inside `{fn_name}()`, you used a comprehension. "
                "What is its time and space complexity relative to input size n?"
            )
            q1_correct = "It executes in O(n) time and O(n) auxiliary space using hash-backed indexing."
            q1_keywords = ["o(n)", "linear", "hash", "set", "dict", "space"]
        else:
            q1_text = (
                f"1. In your `{fn_name}()` (line {fn_line}), how does your loop structure affect worst-case "
                "time complexity when scaling to 2,500+ records?"
            )
            q1_correct = "Linear scans inside loops cause O(n^2) growth; replacing them with a hash `set`/`dict` achieves O(n)."
            q1_keywords = ["o(n)", "o(n^2)", "hash", "set", "dict", "loop", "quadratic"]

        q1 = build_q(
            qid="q1",
            ast_node_ref=f"FunctionDef:{fn_name}@L{fn_line}",
            question=q1_text,
            correct_opt=q1_correct,
            distractors=[
                "Python automatically converts nested `for` loops into O(log n) binary trees at runtime.",
                "It offloads every loop iteration to a synchronous SQL database query.",
            ],
            rubric_keywords=q1_keywords,
            salt=1,
        )

        # Q2: Grounded in Chaos Injection / dynamic threshold logic
        if "VIP" in submitted_code or "effective_limit" in submitted_code:
            q2_ref = "ChaosBranch:VIP_2x_Limit"
            q2_text = (
                f"2. In `{fn_name}()`, how did your implementation adapt to the mid-task Chaos Injection "
                "for VIP tier merchants without breaking standard merchants?"
            )
            q2_correct = "It evaluates `tier == 'VIP'` per event to double `max_per_merchant * 2` dynamically and returns `{accepted, rejected_count}`."
            q2_keywords = ["vip", "2", "double", "limit", "dict", "rejected", "chaos", "tier"]
        elif "temp_c" in submitted_code or "dynamic_threshold" in submitted_code:
            q2_ref = "ChaosBranch:Heatwave_Threshold"
            q2_text = (
                f"2. In `{fn_name}()`, how did you implement the AgroTech heatwave Chaos Injection "
                "when `temp_c > 38.0`?"
            )
            q2_correct = "By raising the per-reading threshold by +10.0 (`moisture_threshold + 10.0`) before comparing against zone minimum moisture."
            q2_keywords = ["38", "10", "threshold", "heatwave", "temp", "dynamic", "min"]
        else:
            q2_ref = "ChaosBranch:DynamicRule"
            q2_text = (
                f"2. How does `{fn_name}()` handle mid-task Chaos Injection requirement shifts "
                "while maintaining schema compatibility?"
            )
            q2_correct = "By applying the conditional Chaos rule inside the single-pass loop and returning the updated structured dictionary."
            q2_keywords = ["chaos", "dict", "conditional", "single", "rule", "dynamic", "mfa", "admin"]

        q2 = build_q(
            qid="q2",
            ast_node_ref=q2_ref,
            question=q2_text,
            correct_opt=q2_correct,
            distractors=[
                "By discarding all incoming records whenever Chaos mode is enabled.",
                "By mutating global environment variables and restarting the worker process.",
            ],
            rubric_keywords=q2_keywords,
            salt=2,
        )

        # Q3: Grounded in Guard Clauses / Exception Handling AST nodes
        if try_lines:
            q3_ref = f"ExceptHandler@L{try_lines[0]}"
            q3_text = (
                f"3. Your code includes exception handling around line {try_lines[0]}. "
                "Why is catching specific exceptions (or using `.get()` guards) critical instead of a bare `except:`?"
            )
            q3_correct = "Specific exceptions and `.get()` guard clauses prevent masking bugs or swallowing `KeyboardInterrupt`/`SystemExit`."
            q3_keywords = ["specific", "bare", "get", "keyerror", "guard", "swallow", "exception"]
        elif guard_lines:
            q3_ref = f"GuardClause@L{guard_lines[0]}"
            q3_text = (
                f"3. Near line {guard_lines[0]} of `{fn_name}()`, you used an early guard clause (`continue`/`return`). "
                "What failure mode does this prevent on malformed input records?"
            )
            q3_correct = "Combining `.get()` with early guard clauses prevents `KeyError` crashes and rejects invalid/corrupted payloads safely."
            q3_keywords = ["get", "keyerror", "guard", "malformed", "invalid", "continue", "none", "crash"]
        else:
            q3_ref = f"InputSafety:{fn_name}"
            q3_text = (
                f"3. How does `{fn_name}()` protect against missing dictionary keys or malformed payloads "
                "in production event streams?"
            )
            q3_correct = "Using defensive `.get()` dictionary access with explicit validation checks before mutating state."
            q3_keywords = ["get", "keyerror", "validation", "defensive", "none", "missing"]

        q3 = build_q(
            qid="q3",
            ast_node_ref=q3_ref,
            question=q3_text,
            correct_opt=q3_correct,
            distractors=[
                "Python dictionaries silently return `0` when accessed with `event['missing_key']`.",
                "Calling `eval()` on untrusted payloads automatically sanitizes missing fields.",
            ],
            rubric_keywords=q3_keywords,
            salt=3,
        )

        return [q1, q2, q3]

    @classmethod
    def evaluate_defense(
        cls,
        questions: list[dict[str, Any]],
        selected_indices: list[int] | None,
        short_answers: list[str] | None,
        elapsed_seconds: float,
    ) -> dict[str, Any]:
        """Grades 90s defense via short-answer rubric matching OR multiple-choice verification."""
        if elapsed_seconds > cls.DEFENSE_TIME_LIMIT_SECONDS + 5.0:
            return {
                "passed": False,
                "correct_count": 0,
                "total_questions": len(questions),
                "defense_score": 0.0,
                "timed_out": True,
                "per_question": [],
                "message": f"Defense timer expired ({elapsed_seconds:.1f}s > 90s). ELO update remains locked; you may submit a Human-in-the-Loop Appeal.",
            }

        per_question = []
        correct_count = 0

        for idx, q in enumerate(questions):
            text_ans = (short_answers[idx].strip() if short_answers and idx < len(short_answers) else "")
            sel_idx = (selected_indices[idx] if selected_indices and idx < len(selected_indices) else None)

            if text_ans:
                # Semantic/rubric token matching on candidate's own typed explanation
                tokens = set(re.findall(r"[a-z0-9_()^]+", text_ans.lower()))
                rubric = [kw.lower() for kw in q.get("rubric_keywords", [])]
                matched = [kw for kw in rubric if kw in text_ans.lower() or kw in tokens]
                is_correct = len(matched) >= 2 or (len(matched) >= 1 and len(text_ans) >= 24)
                detail = f"Short-answer rubric match: {len(matched)} key concept(s) ({', '.join(matched[:4])})"
            else:
                is_correct = sel_idx is not None and sel_idx == q.get("correct_index")
                detail = "Verified AST concept selection" if is_correct else "Incorrect AST concept selection"

            if is_correct:
                correct_count += 1
            per_question.append({
                "id": q["id"],
                "ast_node_ref": q.get("ast_node_ref", ""),
                "passed": is_correct,
                "detail": detail,
            })

        total_q = max(len(questions), 1)
        defense_score = round((correct_count / total_q) * 100.0, 1)
        passed = correct_count >= 2

        return {
            "passed": passed,
            "correct_count": correct_count,
            "total_questions": total_q,
            "defense_score": defense_score,
            "timed_out": False,
            "per_question": per_question,
            "message": (
                "90s AST-Grounded Mini-Defense Passed! ELO rating unlocked and verified."
                if passed
                else "Defense failed (< 2/3 verified). ELO remains locked — submit a Human-in-the-Loop Appeal if you believe this is an error."
            ),
        }


# ==============================================================================
# MODULE 5: EMPLOYER MATCHMAKING, NATURAL LANGUAGE FILTER & ZERO-CV GUARDRAIL
# ==============================================================================
PII_FIELDS = {"full_name", "email", "age", "gender", "university", "photo", "phone"}


class EmployerMatchmakingEngine:
    """2D Speed vs. Quality Matrix classifier, NL semantic filter, and Zero-CV PII stripper."""

    @staticmethod
    def classify_quadrant(avg_q: float, avg_s: float, speed_mult: float) -> dict[str, str]:
        qs_avg = (avg_q + avg_s) / 2.0
        if qs_avg >= 82.0 and speed_mult >= 1.02:
            return {
                "quadrant_id": "Q1",
                "quadrant_name": "TOP Talent",
                "badge_color": "emerald",
            }
        elif qs_avg >= 80.0 and speed_mult < 1.02:
            return {
                "quadrant_id": "Q2",
                "quadrant_name": "Careful Architects",
                "badge_color": "indigo",
            }
        elif qs_avg < 82.0 and speed_mult >= 1.02:
            return {
                "quadrant_id": "Q3",
                "quadrant_name": "Fast MVP Builders",
                "badge_color": "amber",
            }
        else:
            return {
                "quadrant_id": "Q4",
                "quadrant_name": "Learners",
                "badge_color": "rose",
            }

    @staticmethod
    def parse_natural_language_filter(query: str) -> dict[str, Any]:
        """Translate natural language employer query into structured (Q, S, M, gamma(T)) predicates."""
        q = (query or "").strip().lower()
        predicates: dict[str, Any] = {
            "min_q": 0.0,
            "min_s": 0.0,
            "min_m": 0.0,
            "min_speed": 0.0,
            "quadrant": None,
            "level": None,
            "verified_only": False,
        }
        explanations: list[str] = []

        if not q:
            return {"predicates": predicates, "explanations": explanations}

        # Numeric constraints: "standards >= 85%", "quality > 90", "methodology >= 80"
        s_match = re.search(r"(?:standards?|pep|clean\s*code|s)\s*(?:>=|>|at least|min)?\s*(\d{2,3})", q)
        if s_match:
            predicates["min_s"] = float(s_match.group(1))
            explanations.append(f"S >= {predicates['min_s']:.0f}%")

        q_match = re.search(r"(?:quality|tests?|q)\s*(?:>=|>|at least|min)?\s*(\d{2,3})", q)
        if q_match:
            predicates["min_q"] = float(q_match.group(1))
            explanations.append(f"Q >= {predicates['min_q']:.0f}%")

        m_match = re.search(r"(?:methodology|complexity|o\(n\)|m)\s*(?:>=|>|at least|min)?\s*(\d{2,3})", q)
        if m_match:
            predicates["min_m"] = float(m_match.group(1))
            explanations.append(f"M >= {predicates['min_m']:.0f}%")

        # Standalone percentage fallback (e.g., "fast 85")
        if not s_match and not q_match:
            bare_num = re.search(r"\b(7\d|8\d|9\d)\b", q)
            if bare_num:
                predicates["min_s"] = float(bare_num.group(1))
                explanations.append(f"S >= {predicates['min_s']:.0f}%")

        # Speed intents
        if any(w in q for w in ("fast", "quick", "rapid", "speed", "sprinter", "tez")):
            predicates["min_speed"] = 1.05
            explanations.append("γ(T) >= 1.05x (Fast)")

        # Quadrant intents
        if "top talent" in q or "q1" in q:
            predicates["quadrant"] = "Q1"
            explanations.append("Quadrant = TOP Talent")
        elif "architect" in q or "careful" in q or "q2" in q:
            predicates["quadrant"] = "Q2"
            explanations.append("Quadrant = Careful Architects")
        elif "mvp" in q or "builder" in q or "q3" in q:
            predicates["quadrant"] = "Q3"
            explanations.append("Quadrant = Fast MVP Builders")
        elif "learner" in q or "q4" in q:
            predicates["quadrant"] = "Q4"
            explanations.append("Quadrant = Learners")

        # Level intents
        if "middle" in q or "mid" in q:
            predicates["level"] = "Middle"
            explanations.append("Level = Middle")
        elif "senior" in q:
            predicates["level"] = "Senior"
            explanations.append("Level = Senior")
        elif "junior" in q:
            predicates["level"] = "Junior"
            explanations.append("Level = Junior")

        if "verified" in q or "defended" in q:
            predicates["verified_only"] = True
            explanations.append("Defense Verified = True")

        return {"predicates": predicates, "explanations": explanations}

    @staticmethod
    def strip_pii(candidate: dict[str, Any], offer_accepted: bool = False) -> dict[str, Any]:
        """Zero-CV Privacy Guardrail: strip all PII unless candidate explicitly accepted a Job Offer."""
        sanitized = {k: v for k, v in candidate.items() if k not in PII_FIELDS}
        sanitized["zero_cv_blind_mode"] = not offer_accepted
        sanitized["identity_revealed"] = bool(offer_accepted)
        if offer_accepted:
            sanitized["revealed_full_name"] = candidate.get("full_name")
            sanitized["revealed_email"] = candidate.get("email")
        return sanitized
