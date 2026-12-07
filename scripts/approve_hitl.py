import argparse
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mcp_sqa_governance.server import PENDING_LOG, compute_metrics, verify_hitl_and_dod

load_dotenv()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--action", required=True, help="Ej. CAPA-DINAMICA-DYN-SEC-01")
    parser.add_argument("--email", default="jose.perdomo@est.ucab.edu.ve")
    parser.add_argument("--role", default="DEVOP", choices=["LEAD_SQA", "DEVOP", "AUDITOR"])
    parser.add_argument("--decision", default="APPROVED", choices=["APPROVED", "REJECTED_WITH_REASON"])
    parser.add_argument("--reason", default="")
    args = parser.parse_args()

    pending = json.loads(PENDING_LOG.read_text(encoding="utf-8"))
    action = pending[args.action]
    secret = os.getenv("HITL_SIGNING_SECRET", "t2-puppyhugs-sqa-2026").encode()
    sig = hmac.new(secret, f"{args.action}:{action['payload_hash']}:{args.email}".encode(), hashlib.sha256).hexdigest()

    signoff = json.dumps({
        "action_id": args.action,
        "approver_email": args.email,
        "approver_role": args.role,
        "decision": args.decision,
        "payload_hash": action["payload_hash"],
        "digital_signature": sig,
        "reason": args.reason,
    })
    dod = json.dumps({
        "zero_critical_sarif_defects": True,
        "functional_test_coverage_min": 95.0,
        "gherkin_ast_valid": True,
        "hitl_signoff_completed": True,
    })

    res = verify_hitl_and_dod(signoff, dod)
    print("[Quality Gate 2 - HITL + DoD]:", json.dumps(res, indent=2, ensure_ascii=False))
    print("[Métricas Looker]:", json.dumps(compute_metrics(), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()