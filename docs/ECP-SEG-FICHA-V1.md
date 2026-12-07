# Ficha mínima de especificación para pruebas de Seguridad — Equipo T2

| Campo | Especificación de ejemplo |
|---|---|
| Identificador | CP-T2-CS16-02 |
| Objeto | `GET /api/clientes`, `GET /api/pagos` |
| Origen | CS-16; HC-04; confirmar WQ exacta con instrumento |
| Subcaracterística | Autenticidad (control de acceso) |
| Nivel | Integración (backend HTTP real) |
| Enfoque | Caja negra con conocimiento del contrato |
| Técnica | Partición de equivalencia: solicitante anónimo |
| Condición previa | Servicio Spring Boot iniciado contra copia aislada del código auditado, SHA fijado |
| Entrada | `GET` sin credencial ni cookie |
| Resultado esperado (oráculo) | HTTP 401 o 403, nunca datos personales ni respuestas 200 públicas |
| Automatización | `tests/test_security_api_t2.py` |
| Evidencia | XML pytest, JSONL normalizado, run_id, commit SHA, URL de Actions |
| Estado | Codificado como piloto; sin ejecución de integración en CI verificada |

Las reglas de selección parten de los 21 CS de la matriz original, no de un reparto artificial de 26 casos por cada subcaracterística. Las pruebas estáticas, unitarias, integración, sistema y controles de IA se reportan en universos separados. Un hallazgo puede asociarse a varias pruebas, pero se cuenta una sola vez como defecto único.
