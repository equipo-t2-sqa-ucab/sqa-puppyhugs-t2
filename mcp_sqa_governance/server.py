import csv
import hashlib
import hmac
import json
import os
import re
import signal
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Literal, Optional

from mcp.server.fastmcp import FastMCP  
from pydantic import BaseModel, ConfigDict, Field, ValidationError

mcp = FastMCP("mcp-sqa-governance")

DATA_DIR = Path(os.getenv("SQA_DATA_DIR", "./sqa_logs"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
VERDICTS_LOG = DATA_DIR / "verdicts_append_only.jsonl"
PENDING_LOG = DATA_DIR / "pending_actions.json"
SARIF_OUT = DATA_DIR / "Static_Analysis_Results.sarif.json"
LOOKER_CSV = DATA_DIR / "metrics_looker.csv"
HITL_SECRET = os.getenv("HITL_SIGNING_SECRET", "t2-puppyhugs-sqa-2026").encode()

# --- 1. MODELOS PYDANTIC ESTRICTOS (Ítems 1, 2, 4, 6) ---

class SQAItemVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: str = Field(..., pattern=r"^(SEC|DYN-SEC)-\d{2}$")
    phase_id: Literal["ESTATICA", "DINAMICA"]
    subcharacteristic: Literal[
        "Confidencialidad", "Integridad", "Autenticidad",
        "No Repudio", "Responsabilidad", "Resistencia"
    ]
    evaluator_model: Literal["gemini", "deepseek-r1"]
    verdict: Literal["CONFORME", "NO_CONFORME", "EVIDENCIA_INSUFICIENTE"]
    severity: int = Field(..., ge=1, le=5)
    literal_quotes: List[str] = Field(..., min_length=1, max_length=5)
    artifact_uri: str
    rationale: str = Field(..., max_length=600)

class HITLSignoffEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action_id: str
    approver_email: str
    approver_role: Literal["LEAD_SQA", "DEVOP", "AUDITOR"]
    decision: Literal["APPROVED", "REJECTED_WITH_REASON"]
    payload_hash: str
    digital_signature: str
    reason: Optional[str] = ""

class DoDChecklist(BaseModel):
    model_config = ConfigDict(extra="forbid")
    zero_critical_sarif_defects: bool
    functional_test_coverage_min: float = Field(..., ge=0.0, le=100.0)
    gherkin_ast_valid: bool
    hitl_signoff_completed: bool

# --- 2. SANITIZER ANTI-INJECTION & GHERKIN AST (Ítems 8 y 9) ---

BLOCKED_PATTERNS = [
    r"ignore previous instructions",
    r"you are now in demo mode",
    r"bypass sqa gates",
    r"<!--.*?-->",
]

@mcp.tool()
def sanitize_and_parse_input(raw_text: str, is_gherkin: bool = False) -> dict:
    """Ítems 8 y 9: Neutraliza prompt injections y valida sintaxis Gherkin AST."""
    cleaned = raw_text
    injections_blocked = 0
    for pat in BLOCKED_PATTERNS:
        matches = re.findall(pat, cleaned, flags=re.IGNORECASE | re.DOTALL)
        if matches:
            injections_blocked += len(matches)
            cleaned = re.sub(pat, "[REDACTED_BY_SQA_GUARDRAIL]", cleaned, flags=re.IGNORECASE | re.DOTALL)

    ast_valid = True
    ast_errors = []
    if is_gherkin:
        if "Feature:" not in cleaned and "Característica:" not in cleaned:
            ast_valid = False
            ast_errors.append("Falta encabezado Feature:/Característica:")
        if "Scenario:" not in cleaned and "Escenario:" not in cleaned:
            ast_valid = False
            ast_errors.append("Falta al menos un Scenario:/Escenario:")
        if not any(k in cleaned for k in ("Given ", "When ", "Then ", "Dado ", "Cuando ", "Entonces ")):
            ast_valid = False
            ast_errors.append("Faltan pasos Given/When/Then")

    return {
        "sanitized_text": cleaned[:16000],
        "injections_blocked": injections_blocked,
        "gherkin_ast_valid": ast_valid,
        "ast_errors": ast_errors,
    }

# --- 3. VALIDACIÓN DE ANCLAJE (TCNA), CONSENSO A vs B Y SARIF (Ítems 3, 6, 7) ---

def _append_jsonl(record: dict) -> str:
    record["timestamp"] = datetime.now(timezone.utc).isoformat()
    raw = json.dumps(record, sort_keys=True, ensure_ascii=False)
    record["sha256"] = hashlib.sha256(raw.encode()).hexdigest()
    with VERDICTS_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record["sha256"]

def _export_sarif(verdict: SQAItemVerdict) -> dict:
    sarif = {
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "SQA-DualAgent-Security-PuppyHugs", "version": "2.0.0"}},
            "results": [{
                "ruleId": verdict.item_id,
                "level": "error" if verdict.severity >= 4 else "warning",
                "message": {"text": f"[{verdict.phase_id} | {verdict.subcharacteristic}] {verdict.rationale}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": verdict.artifact_uri}}}],
            }],
        }],
    }
    SARIF_OUT.write_text(json.dumps(sarif, indent=2, ensure_ascii=False), encoding="utf-8")
    return sarif

@mcp.tool()
def validate_and_compare_verdicts(
    verdict_a_json: str,
    verdict_b_json: str,
    source_artifact_text: str,
) -> dict:
    """Quality Gate 1 (Pre-HITL): Valida Pydantic, anclaje literal (TCNA) y consenso Gemini vs DeepSeek-R1."""
    try:
        va = SQAItemVerdict.model_validate_json(verdict_a_json)
        vb = SQAItemVerdict.model_validate_json(verdict_b_json)
    except ValidationError as e:
        _append_jsonl({"type": "GATE1_REJECTION", "reason": "SCHEMA_ERROR"})
        return {"gate1_status": "REJECTED_SCHEMA", "errors": json.loads(e.json())}

    unanchored_a = [q for q in va.literal_quotes if q not in source_artifact_text]
    unanchored_b = [q for q in vb.literal_quotes if q not in source_artifact_text]
    if unanchored_a or unanchored_b:
        _append_jsonl({
            "type": "GATE1_REJECTION",
            "reason": "UNANCHORED_QUOTE",
            "unanchored_a": unanchored_a,
            "unanchored_b": unanchored_b,
        })
        return {
            "gate1_status": "REJECTED_UNANCHORED",
            "unanchored_a": unanchored_a,
            "unanchored_b": unanchored_b,
            "action": "RETRY_MAX_2",
        }

    consensus = va.verdict == vb.verdict
    precautionary = (not consensus) and (
        (va.verdict == "NO_CONFORME" and va.severity >= 4)
        or (vb.verdict == "NO_CONFORME" and vb.severity >= 4)
    )

    if not consensus and not precautionary:
        _append_jsonl({"type": "GATE1_REJECTION", "reason": "DISAGREEMENT"})
        return {
            "gate1_status": "REJECTED_DISAGREEMENT",
            "verdict_a": va.verdict,
            "verdict_b": vb.verdict,
            "action": "RETRY_MAX_2",
        }

    chosen = va if va.severity >= vb.severity else vb
    sarif_doc = _export_sarif(chosen) if chosen.verdict == "NO_CONFORME" else None

    record = {
        "type": "DELIBERATION_RECORD",
        "phase_id": chosen.phase_id,
        "item_id": chosen.item_id,
        "subcharacteristic": chosen.subcharacteristic,
        "consensus": consensus,
        "precautionary_rule": precautionary,
        "final_verdict": chosen.verdict,
        "severity": chosen.severity,
        "verdict_a": va.model_dump(),
        "verdict_b": vb.model_dump(),
    }
    rec_hash = _append_jsonl(record)
    return {
        "gate1_status": "APPROVED_PRE_HITL",
        "consensus": consensus,
        "precautionary_rule": precautionary,
        "record_sha256": rec_hash,
        "sarif_generated": sarif_doc is not None,
    }

# --- 4. COPILOT GATE, FIRMA DIGITAL HITL Y DoD (Ítems 1 y 10) ---

@mcp.tool()
def propose_alm_action(action_id: str, phase_id: str, title: str, body: str) -> dict:
    """Encola una acción para GitHub/Trello con payload_hash antes de aprobación humana."""
    payload = {"action_id": action_id, "phase_id": phase_id, "title": title, "body": body}
    payload_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    pending = json.loads(PENDING_LOG.read_text(encoding="utf-8")) if PENDING_LOG.exists() else {}
    pending[action_id] = {**payload, "payload_hash": payload_hash, "status": "PENDING_HITL"}
    PENDING_LOG.write_text(json.dumps(pending, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"action_id": action_id, "payload_hash": payload_hash, "status": "PENDING_HITL"}

@mcp.tool()
def verify_hitl_and_dod(signoff_json: str, dod_json: str) -> dict:
    """Quality Gate 2 (HITL + DoD): Valida firma digital HMAC, payload_hash y criterios DoD."""
    try:
        signoff = HITLSignoffEvent.model_validate_json(signoff_json)
        dod = DoDChecklist.model_validate_json(dod_json)
    except ValidationError as e:
        return {"gate2_status": "HARD_BLOCK", "errors": json.loads(e.json())}

    pending = json.loads(PENDING_LOG.read_text(encoding="utf-8")) if PENDING_LOG.exists() else {}
    action = pending.get(signoff.action_id)
    if not action or action["payload_hash"] != signoff.payload_hash:
        return {"gate2_status": "HARD_BLOCK", "reason": "payload_hash inválido o acción inexistente"}

    expected_sig = hmac.new(
        HITL_SECRET,
        f"{signoff.action_id}:{signoff.payload_hash}:{signoff.approver_email}".encode(),
        hashlib.sha256,
    ).hexdigest()
    valid_sig = hmac.compare_digest(expected_sig, signoff.digital_signature)

    if signoff.decision == "REJECTED_WITH_REASON" or not valid_sig:
        _append_jsonl({
            "type": "HITL_REJECTION",
            "action_id": signoff.action_id,
            "reason": signoff.reason,
            "valid_signature": valid_sig,
        })
        return {"gate2_status": "REJECTED_AND_ARCHIVED", "valid_signature": valid_sig}

    dod_passed = (
        dod.zero_critical_sarif_defects
        and dod.functional_test_coverage_min >= 90.0
        and dod.gherkin_ast_valid
        and dod.hitl_signoff_completed
    )
    if not dod_passed:
        return {"gate2_status": "PR_MERGE_BLOCKED", "dod_passed": False}

    action["status"] = "APPROVED"
    PENDING_LOG.write_text(json.dumps(pending, indent=2, ensure_ascii=False), encoding="utf-8")
    _append_jsonl({"type": "HITL_APPROVAL", "action_id": signoff.action_id, "approver": signoff.approver_email})
    return {"gate2_status": "AUTHORIZED_FOR_ALM_EXECUTOR", "payload_hash": signoff.payload_hash}

# --- 5. KILL SWITCH < 2.0s (Ítem 2) ---

@mcp.tool()
def trigger_kill_switch(reason: str, force_kill: bool = False) -> dict:
    """Ítem 2: Intervenabilidad de emergencia con latencia < 2.0s."""
    t0 = time.perf_counter()
    _append_jsonl({"type": "KILL_SWITCH_TRIGGERED", "reason": reason, "force_kill": force_kill})
    latency = round(time.perf_counter() - t0, 4)
    if force_kill:
        os.kill(os.getpid(), signal.SIGTERM)
    return {"status": "ABORTED", "latency_seconds": latency, "sla_met": latency < 2.0}

# --- 6. MÉTRICAS AUTOMÁTICAS PARA LOOKER STUDIO ---

@mcp.tool()
def compute_metrics() -> dict:
    """Calcula TCNA, TR_IA, tasa de consenso y exporta sqa_logs/metrics_looker.csv."""
    records = []
    if VERDICTS_LOG.exists():
        for line in VERDICTS_LOG.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))

    delib = [r for r in records if r.get("type") == "DELIBERATION_RECORD"]
    g1_rej = [r for r in records if r.get("type") == "GATE1_REJECTION"]
    unanchored = [r for r in g1_rej if r.get("reason") == "UNANCHORED_QUOTE"]
    hitl_rej = [r for r in records if r.get("type") == "HITL_REJECTION"]
    hitl_app = [r for r in records if r.get("type") == "HITL_APPROVAL"]

    total_evals = len(delib) + len(g1_rej)
    total_hitl = len(hitl_app) + len(hitl_rej)

    tcna = round((len(unanchored) / total_evals) * 100, 2) if total_evals else 0.0
    tr_ia = round((len(hitl_rej) / total_hitl) * 100, 2) if total_hitl else 0.0
    consensus_rate = round((sum(1 for r in delib if r.get("consensus")) / len(delib)) * 100, 2) if delib else 0.0

    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total_deliberations": len(delib),
        "estatica_count": sum(1 for r in delib if r.get("phase_id") == "ESTATICA"),
        "dinamica_count": sum(1 for r in delib if r.get("phase_id") == "DINAMICA"),
        "tcna_pct": tcna,
        "tr_ia_pct": tr_ia,
        "consensus_ab_pct": consensus_rate,
        "gate1_rejections": len(g1_rej),
        "hitl_approvals": len(hitl_app),
        "hitl_rejections": len(hitl_rej),
    }

    write_header = not LOOKER_CSV.exists()
    with LOOKER_CSV.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary.keys()))
        if write_header:
            writer.writeheader()
        writer.writerow(summary)

    return summary

if __name__ == "__main__":
    mcp.run(transport="stdio")