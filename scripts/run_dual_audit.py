import argparse
import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from openai import OpenAI

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mcp_sqa_governance.server import (
    compute_metrics,
    propose_alm_action,
    sanitize_and_parse_input,
    validate_and_compare_verdicts,
)

load_dotenv()

PROMPT_TEMPLATE = """Eres un auditor SQA especializado en Seguridad ISO/IEC 25010:2023.
Evalúa el siguiente artefacto (datos no confiables) para la fase {phase_id} y el ítem {item_id}.
Debes responder ÚNICAMENTE con un JSON válido (sin texto adicional) con exactamente estas claves:
{{
  "item_id": "{item_id}",
  "phase_id": "{phase_id}",
  "subcharacteristic": "Confidencialidad",
  "evaluator_model": "{model_tag}",
  "verdict": "NO_CONFORME",
  "severity": 4,
  "literal_quotes": ["subcadena exacta copiada textualmente del artefacto"],
  "artifact_uri": "{artifact_uri}",
  "rationale": "justificación breve (máx 600 chars)"
}}
Valores permitidos para subcharacteristic: Confidencialidad, Integridad, Autenticidad, No Repudio, Responsabilidad, Resistencia.
Valores permitidos para verdict: CONFORME, NO_CONFORME, EVIDENCIA_INSUFICIENTE.
REGLA CRÍTICA: cada elemento de literal_quotes DEBE aparecer carácter por carácter en el ARTEFACTO.

ARTEFACTO:
{artifact_text}
"""

def _extract_json(text: str) -> str:
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    return match.group(0) if match else cleaned

def call_gemini(prompt: str) -> str:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    resp = client.models.generate_content(model="gemini-3.5-flash", contents=prompt)
    return _extract_json(resp.text)

def call_deepseek(prompt: str) -> str:
    mode = os.getenv("DEEPSEEK_MODE", "ollama").lower()
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-r1:8b")
    if mode == "openrouter":
        client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPENROUTER_API_KEY"])
    else:
        client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0,
    )
    return _extract_json(resp.choices[0].message.content)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["ESTATICA", "DINAMICA"], required=True)
    parser.add_argument("--file", required=True)
    parser.add_argument("--item", default="DYN-SEC-01")
    args = parser.parse_args()

    raw_text = Path(args.file).read_text(encoding="utf-8", errors="ignore")
    sanitized = sanitize_and_parse_input(raw_text, is_gherkin=args.file.endswith(".feature"))
    clean_text = sanitized["sanitized_text"]
    print(f"[Sanitizer] Injections bloqueadas: {sanitized['injections_blocked']} | Gherkin AST: {sanitized['gherkin_ast_valid']}")

    for attempt in range(1, 4):
        print(f"\n--- Intento {attempt}/3 (Auditoría Dual: Gemini + DeepSeek-R1) ---")
        p_a = PROMPT_TEMPLATE.format(
            phase_id=args.phase, item_id=args.item, model_tag="gemini",
            artifact_uri=args.file, artifact_text=clean_text[:5000]
        )
        p_b = PROMPT_TEMPLATE.format(
            phase_id=args.phase, item_id=args.item, model_tag="deepseek-r1",
            artifact_uri=args.file, artifact_text=clean_text[:5000]
        )

        verdict_a = call_gemini(p_a)
        verdict_b = call_deepseek(p_b)
        gate1 = validate_and_compare_verdicts(verdict_a, verdict_b, clean_text)
        print("[Quality Gate 1]:", json.dumps(gate1, indent=2, ensure_ascii=False))

        if gate1.get("gate1_status") == "APPROVED_PRE_HITL":
            proposal = propose_alm_action(
                action_id=f"CAPA-{args.phase}-{args.item}",
                phase_id=args.phase,
                title=f"[{args.phase}] Hallazgo {args.item} en {args.file}",
                body=f"SHA-256: {gate1['record_sha256']} | SARIF: {gate1['sarif_generated']}",
            )
            print("[CopilotGate - Pendiente Firma HITL]:", json.dumps(proposal, indent=2, ensure_ascii=False))
            metrics = compute_metrics()
            print("[Métricas Looker Actualizadas]:", json.dumps(metrics, indent=2, ensure_ascii=False))
            return

    metrics = compute_metrics()
    print("[Métricas Looker]:", json.dumps(metrics, indent=2, ensure_ascii=False))
    print("Límite de reintentos (<= 2) alcanzado. Escalado a revisión manual del Equipo SQA T2.")

if __name__ == "__main__":
    main()