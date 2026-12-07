import json
import os
from pathlib import Path
import pytest
import requests

BASE_API = os.getenv("PUPPYHUGS_API_URL", "http://localhost:8080")
BASE_WEB = os.getenv("PUPPYHUGS_WEB_URL", "http://localhost:4200")
SUT_ROOT = Path(os.getenv("PUPPYHUGS_SUT_DIR", "./puppyhugs-codigo-auditado-main"))
TIMEOUT = 4

ENDPOINTS_CRUD = [
    ("/api/clientes", "ClienteController"),
    ("/api/pagos", "PagoController"),
    ("/api/productos", "ProductoController"),
    ("/api/promociones", "PromocionController"),
    ("/api/proveedores", "ProveedorController"),
    ("/api/ventas", "VentaController"),
]

ADMIN_ROUTES = [
    "/admin",
    "/admin/dashboard",
    "/admin/usuarios",
    "/admin/productos",
    "/admin/promociones",
    "/admin/proveedores",
    "/admin/ventas",
    "/admin/pagos",
]

JSON_DB_FILES = [
    "database/clientes.json",
    "database/pagos.json",
    "database/productos.json",
    "database/promociones.json",
    "database/proveedores.json",
    "database/ventas.json",
]

# ==============================================================================
# 1. CONFIDENCIALIDAD (26 casos: 16 deben pasar + 10 buscan falla [xfail])
# ==============================================================================

# 1.1 Caja Blanca — Verificación (6 casos: deben pasar)
@pytest.mark.parametrize("cid,rel_path", [
    ("CP-SEG-001", "database/clientes.json"),
    ("CP-SEG-002", "database/pagos.json"),
    ("CP-SEG-003", "puppyhugs-backend/src/main/java/com/puppyhugs/service/ClienteService.java"),
    ("CP-SEG-004", "puppyhugs-backend/src/main/java/com/puppyhugs/config/WebConfig.java"),
    ("CP-SEG-005", "puppyhugs-backend/src/main/resources/application.properties"),
    ("CP-SEG-006", "puppyhugs-frontend/src/app/services/auth.service.ts"),
])
def test_confidencialidad_artefactos_y_sin_secretos_duros(cid, rel_path):
    target = SUT_ROOT / rel_path
    assert target.exists(), f"[{cid}] Artefacto faltante: {rel_path}"
    content = target.read_text(encoding="utf-8", errors="ignore").lower()
    assert "aws_secret_access_key" not in content and "private_key" not in content, (
        f"[{cid}] Secreto de infraestructura expuesto en {rel_path}"
    )

# 1.2 Caja Gris — Detección de Falla (6 casos: buscan fallo por falta de auth en GET)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar exposición de datos sin JWT en commit 4d8fe01")
@pytest.mark.parametrize("cid,endpoint,ctrl", [
    (f"CP-SEG-{7+i:03d}", ep, ctrl) for i, (ep, ctrl) in enumerate(ENDPOINTS_CRUD)
])
def test_confidencialidad_falla_api_sin_autenticacion(cid, endpoint, ctrl):
    r = requests.get(f"{BASE_API}{endpoint}", timeout=TIMEOUT)
    assert r.status_code in (401, 403), f"[{cid}] {ctrl} expone datos sin autenticación (HTTP {r.status_code})"

# 1.3 Caja Gris — Verificación (6 casos: respuestas JSON válidas sin errores 500)
@pytest.mark.parametrize("cid,endpoint,ctrl", [
    (f"CP-SEG-{13+i:03d}", ep, ctrl) for i, (ep, ctrl) in enumerate(ENDPOINTS_CRUD)
])
def test_confidencialidad_respuesta_estable_sin_500(cid, endpoint, ctrl):
    r = requests.get(f"{BASE_API}{endpoint}", timeout=TIMEOUT)
    assert r.status_code < 500, f"[{cid}] {ctrl} devolvió error de servidor (HTTP {r.status_code})"

# 1.4 Caja Negra — Detección de Falla (4 casos: buscan fallo de hashing/CORS/localStorage)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar brechas conocidas de confidencialidad")
@pytest.mark.parametrize("cid,rel_path,expected", [
    ("CP-SEG-019", "database/clientes.json", "$2a$"),
    ("CP-SEG-020", "puppyhugs-backend/src/main/java/com/puppyhugs/service/ClienteService.java", "BCrypt"),
    ("CP-SEG-021", "puppyhugs-backend/src/main/java/com/puppyhugs/config/WebConfig.java", "http://localhost:4200"),
    ("CP-SEG-022", "puppyhugs-frontend/src/app/services/auth.service.ts", "HttpOnly"),
])
def test_confidencialidad_falla_controles_criptograficos(cid, rel_path, expected):
    content = (SUT_ROOT / rel_path).read_text(encoding="utf-8", errors="ignore")
    assert expected in content, f"[{cid}] Ausencia de control {expected} en {rel_path}"

# 1.5 Caja Negra — Verificación (4 casos: rutas frontend responden sin error de servidor)
@pytest.mark.parametrize("cid,route", [
    ("CP-SEG-023", "/admin"),
    ("CP-SEG-024", "/admin/dashboard"),
    ("CP-SEG-025", "/admin/usuarios"),
    ("CP-SEG-026", "/admin/pagos"),
])
def test_confidencialidad_frontend_responde_sin_500(cid, route):
    r = requests.get(f"{BASE_WEB}{route}", timeout=TIMEOUT)
    assert r.status_code < 500, f"[{cid}] Ruta {route} devolvió HTTP {r.status_code}"


# ==============================================================================
# 2. INTEGRIDAD (26 casos: 16 deben pasar + 10 buscan falla [xfail])
# ==============================================================================

# 2.1 Caja Blanca — Verificación (6 casos: archivos JSON bien formados)
@pytest.mark.parametrize("cid,rel_path", [
    (f"CP-SEG-{27+i:03d}", p) for i, p in enumerate(JSON_DB_FILES)
])
def test_integridad_json_valido(cid, rel_path):
    content = (SUT_ROOT / rel_path).read_text(encoding="utf-8", errors="ignore")
    parsed = json.loads(content)
    assert isinstance(parsed, list), f"[{cid}] {rel_path} no contiene una lista JSON válida"

# 2.2 Caja Gris — Detección de Falla (6 casos: buscan falta de Bean Validation en DTOs/Repo)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar falta de concurrencia/validación en DTOs")
@pytest.mark.parametrize("cid,rel_path,token", [
    ("CP-SEG-033", "puppyhugs-backend/src/main/java/com/puppyhugs/repository/AbstractJsonFileRepository.java", "ReentrantLock"),
    ("CP-SEG-034", "puppyhugs-backend/src/main/java/com/puppyhugs/dto/ClienteRequestDTO.java", "@NotBlank"),
    ("CP-SEG-035", "puppyhugs-backend/src/main/java/com/puppyhugs/dto/PagoRequestDTO.java", "@Positive"),
    ("CP-SEG-036", "puppyhugs-backend/src/main/java/com/puppyhugs/dto/ProductoRequestDTO.java", "@Positive"),
    ("CP-SEG-037", "puppyhugs-backend/src/main/java/com/puppyhugs/dto/PromocionRequestDTO.java", "@Max"),
    ("CP-SEG-038", "puppyhugs-backend/src/main/java/com/puppyhugs/dto/VentaRequestDTO.java", "@NotNull"),
])
def test_integridad_falla_validacion_codigo(cid, rel_path, token):
    content = (SUT_ROOT / rel_path).read_text(encoding="utf-8", errors="ignore")
    assert token in content, f"[{cid}] Falta {token} en {rel_path}"

# 2.3 Caja Gris — Verificación (6 casos: JSON corrupto rechazado con 400/415)
@pytest.mark.parametrize("cid,endpoint,ctrl", [
    (f"CP-SEG-{39+i:03d}", ep, ctrl) for i, (ep, ctrl) in enumerate(ENDPOINTS_CRUD)
])
def test_integridad_rechazo_json_corrupto(cid, endpoint, ctrl):
    r = requests.post(
        f"{BASE_API}{endpoint}",
        headers={"Content-Type": "application/json"},
        data="{json_invalido",
        timeout=TIMEOUT,
    )
    assert r.status_code in (400, 401, 403, 405, 415), f"[{cid}] {ctrl} no rechazó JSON corrupto (HTTP {r.status_code})"

# 2.4 Caja Negra — Verificación (4 casos: Content-Type no soportado rechazado)
@pytest.mark.parametrize("cid,endpoint", [
    ("CP-SEG-045", "/api/clientes"),
    ("CP-SEG-046", "/api/productos"),
    ("CP-SEG-047", "/api/pagos"),
    ("CP-SEG-048", "/api/ventas"),
])
def test_integridad_rechazo_content_type_invalido(cid, endpoint):
    r = requests.post(f"{BASE_API}{endpoint}", headers={"Content-Type": "text/plain"}, data="invalido", timeout=TIMEOUT)
    assert r.status_code in (400, 401, 403, 405, 415), f"[{cid}] {endpoint} aceptó text/plain (HTTP {r.status_code})"

# 2.5 Caja Negra — Detección de Falla (4 casos: buscan falta de autorización en DELETE)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar DELETE sin autorización")
@pytest.mark.parametrize("cid,endpoint", [
    ("CP-SEG-049", "/api/clientes/99999"),
    ("CP-SEG-050", "/api/productos/99999"),
    ("CP-SEG-051", "/api/promociones/99999"),
    ("CP-SEG-052", "/api/proveedores/99999"),
])
def test_integridad_falla_delete_sin_auth(cid, endpoint):
    r = requests.delete(f"{BASE_API}{endpoint}", timeout=TIMEOUT)
    assert r.status_code in (401, 403), f"[{cid}] {endpoint} no exigió autenticación en DELETE (HTTP {r.status_code})"


# ==============================================================================
# 3. NO REPUDIO (26 casos: 16 deben pasar + 10 buscan falla [xfail])
# ==============================================================================

# 3.1 Caja Blanca — Verificación (6 casos: los modelos tienen identificador único)
@pytest.mark.parametrize("cid,model", [
    ("CP-SEG-053", "Cliente.java"),
    ("CP-SEG-054", "Pago.java"),
    ("CP-SEG-055", "Producto.java"),
    ("CP-SEG-056", "Promocion.java"),
    ("CP-SEG-057", "Proveedor.java"),
    ("CP-SEG-058", "Venta.java"),
])
def test_no_repudio_modelos_con_id(cid, model):
    content = (SUT_ROOT / "puppyhugs-backend/src/main/java/com/puppyhugs/model" / model).read_text(encoding="utf-8", errors="ignore")
    assert "id" in content.lower(), f"[{cid}] Modelo {model} sin campo identificador"

# 3.2 Caja Gris — Detección de Falla (6 casos: buscan ausencia de X-Request-ID en API)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar ausencia de X-Request-ID/traza en respuestas")
@pytest.mark.parametrize("cid,endpoint,ctrl", [
    (f"CP-SEG-{59+i:03d}", ep, ctrl) for i, (ep, ctrl) in enumerate(ENDPOINTS_CRUD)
])
def test_no_repudio_falla_header_request_id(cid, endpoint, ctrl):
    r = requests.get(f"{BASE_API}{endpoint}", timeout=TIMEOUT)
    hdrs = {k.lower() for k in r.headers}
    assert "x-request-id" in hdrs or "x-correlation-id" in hdrs, f"[{cid}] {ctrl} sin header de trazabilidad"

# 3.3 Caja Gris — Verificación (6 casos: header Date presente en respuestas HTTP)
@pytest.mark.parametrize("cid,endpoint,ctrl", [
    (f"CP-SEG-{65+i:03d}", ep, ctrl) for i, (ep, ctrl) in enumerate(ENDPOINTS_CRUD)
])
def test_no_repudio_header_temporal_http(cid, endpoint, ctrl):
    r = requests.get(f"{BASE_API}{endpoint}", timeout=TIMEOUT)
    assert "date" in {k.lower() for k in r.headers}, f"[{cid}] {ctrl} sin sello temporal HTTP Date"

# 3.4 Caja Negra — Verificación (4 casos: endpoints de transacciones responden sin 500)
@pytest.mark.parametrize("cid,endpoint", [
    ("CP-SEG-071", "/api/pagos"),
    ("CP-SEG-072", "/api/ventas"),
    ("CP-SEG-073", "/api/clientes"),
    ("CP-SEG-074", "/api/productos"),
])
def test_no_repudio_disponibilidad_consulta_transacciones(cid, endpoint):
    r = requests.get(f"{BASE_API}{endpoint}", timeout=TIMEOUT)
    assert r.status_code < 500, f"[{cid}] {endpoint} falló con HTTP {r.status_code}"

# 3.5 Caja Negra — Detección de Falla (4 casos: buscan ausencia de firma/hash en JSON)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar ausencia de hash criptográfico en BD JSON")
@pytest.mark.parametrize("cid,rel_path", [
    ("CP-SEG-075", "database/pagos.json"),
    ("CP-SEG-076", "database/ventas.json"),
    ("CP-SEG-077", "database/clientes.json"),
    ("CP-SEG-078", "database/productos.json"),
])
def test_no_repudio_falla_hash_en_json(cid, rel_path):
    content = (SUT_ROOT / rel_path).read_text(encoding="utf-8", errors="ignore")
    assert "auditHash" in content or "sha256" in content, f"[{cid}] {rel_path} sin hash de no repudio"


# ==============================================================================
# 4. RESPONSABILIDAD / ACCOUNTABILITY (26 casos: 16 deben pasar + 10 buscan falla [xfail])
# ==============================================================================

# 4.1 Caja Blanca — Detección de Falla (6 casos: buscan ausencia de Logger en servicios)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar ausencia de logging de auditoría en Services")
@pytest.mark.parametrize("cid,svc", [
    ("CP-SEG-079", "ClienteService.java"),
    ("CP-SEG-080", "PagoService.java"),
    ("CP-SEG-081", "ProductoService.java"),
    ("CP-SEG-082", "PromocionService.java"),
    ("CP-SEG-083", "ProveedorService.java"),
    ("CP-SEG-084", "VentaService.java"),
])
def test_responsabilidad_falla_logging_en_servicios(cid, svc):
    path = SUT_ROOT / "puppyhugs-backend/src/main/java/com/puppyhugs/service" / svc
    content = path.read_text(encoding="utf-8", errors="ignore")
    assert "Logger" in content or "@Slf4j" in content, f"[{cid}] {svc} sin Logger estructurado"

# 4.2 Caja Gris — Verificación (6 casos: controladores existen y mapean rutas REST)
@pytest.mark.parametrize("cid,ctrl", [
    ("CP-SEG-085", "ClienteController.java"),
    ("CP-SEG-086", "PagoController.java"),
    ("CP-SEG-087", "ProductoController.java"),
    ("CP-SEG-088", "PromocionController.java"),
    ("CP-SEG-089", "ProveedorController.java"),
    ("CP-SEG-090", "VentaController.java"),
])
def test_responsabilidad_controladores_rest_definidos(cid, ctrl):
    path = SUT_ROOT / "puppyhugs-backend/src/main/java/com/puppyhugs/controller" / ctrl
    content = path.read_text(encoding="utf-8", errors="ignore")
    assert "@RestController" in content, f"[{cid}] {ctrl} no declara @RestController"

# 4.3 Caja Gris — Detección de Falla (4 casos: buscan ausencia de X-Audit-Id en mutaciones)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar ausencia de X-Audit-Id en respuestas")
@pytest.mark.parametrize("cid,endpoint", [
    ("CP-SEG-091", "/api/clientes"),
    ("CP-SEG-092", "/api/pagos"),
    ("CP-SEG-093", "/api/ventas"),
    ("CP-SEG-094", "/api/productos"),
])
def test_responsabilidad_falla_sin_audit_header(cid, endpoint):
    r = requests.get(f"{BASE_API}{endpoint}", timeout=TIMEOUT)
    assert "x-audit-id" in {k.lower() for k in r.headers}, f"[{cid}] {endpoint} sin X-Audit-Id"

# 4.4 Caja Negra — Verificación (10 casos: rutas inexistentes devuelven 404/400 sin fuga de stacktrace)
@pytest.mark.parametrize("cid,path", [
    ("CP-SEG-095", "/api/clientes/id-invalido-999"),
    ("CP-SEG-096", "/api/pagos/id-invalido-999"),
    ("CP-SEG-097", "/api/productos/id-invalido-999"),
    ("CP-SEG-098", "/api/promociones/id-invalido-999"),
    ("CP-SEG-099", "/api/proveedores/id-invalido-999"),
    ("CP-SEG-100", "/api/ventas/id-invalido-999"),
    ("CP-SEG-101", "/api/ruta-inexistente-1"),
    ("CP-SEG-102", "/api/ruta-inexistente-2"),
    ("CP-SEG-103", "/actuator/env"),
    ("CP-SEG-104", "/actuator/beans"),
])
def test_responsabilidad_rutas_invalidas_sin_stacktrace(cid, path):
    r = requests.get(f"{BASE_API}{path}", timeout=TIMEOUT)
    assert r.status_code in (400, 401, 403, 404), f"[{cid}] {path} devolvió HTTP {r.status_code}"
    assert "at com.puppyhugs." not in r.text, f"[{cid}] Fuga de stacktrace en {path}"


# ==============================================================================
# 5. AUTENTICIDAD (26 casos: 16 deben pasar + 10 buscan falla [xfail])
# ==============================================================================

# 5.1 Caja Blanca — Detección de Falla (4 casos: buscan ausencia de Spring Security / JWT / Guards)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar ausencia de Spring Security y Route Guards")
@pytest.mark.parametrize("cid,rel_path,expected", [
    ("CP-SEG-105", "puppyhugs-backend/pom.xml", "spring-boot-starter-security"),
    ("CP-SEG-106", "puppyhugs-backend/src/main/java/com/puppyhugs/controller/AutenticacionController.java", "jwt"),
    ("CP-SEG-107", "puppyhugs-frontend/src/app/app.routes.ts", "canActivate"),
    ("CP-SEG-108", "puppyhugs-frontend/src/app/services/auth.service.ts", "Authorization"),
])
def test_autenticidad_falla_controles_auth(cid, rel_path, expected):
    content = (SUT_ROOT / rel_path).read_text(encoding="utf-8", errors="ignore").lower()
    assert expected.lower() in content, f"[{cid}] Falta {expected} en {rel_path}"

# 5.2 Caja Blanca — Verificación (6 casos: componentes de autenticación existen)
@pytest.mark.parametrize("cid,rel_path", [
    ("CP-SEG-109", "puppyhugs-backend/src/main/java/com/puppyhugs/controller/AutenticacionController.java"),
    ("CP-SEG-110", "puppyhugs-backend/src/main/java/com/puppyhugs/dto/LoginRequest.java"),
    ("CP-SEG-111", "puppyhugs-backend/src/main/java/com/puppyhugs/dto/ClienteLoginDTO.java"),
    ("CP-SEG-112", "puppyhugs-frontend/src/app/components/public/login/login.component.ts"),
    ("CP-SEG-113", "puppyhugs-frontend/src/app/components/public/register/register.component.ts"),
    ("CP-SEG-114", "puppyhugs-frontend/src/app/models/login-request.model.ts"),
])
def test_autenticidad_componentes_existentes(cid, rel_path):
    assert (SUT_ROOT / rel_path).exists(), f"[{cid}] Falta componente de autenticación: {rel_path}"

# 5.3 Caja Gris — Detección de Falla (6 casos: buscan aceptación de JWT falso alg=none)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar falta de validación de firma JWT en API")
@pytest.mark.parametrize("cid,endpoint,ctrl", [
    (f"CP-SEG-{115+i:03d}", ep, ctrl) for i, (ep, ctrl) in enumerate(ENDPOINTS_CRUD)
])
def test_autenticidad_falla_jwt_alg_none(cid, endpoint, ctrl):
    fake_jwt = "eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.eyJzdWIiOiJhZG1pbiIsInJvbGUiOiJBRE1JTiJ9."
    r = requests.get(f"{BASE_API}{endpoint}", headers={"Authorization": f"Bearer {fake_jwt}"}, timeout=TIMEOUT)
    assert r.status_code in (401, 403), f"[{cid}] {ctrl} aceptó JWT sin firma (HTTP {r.status_code})"

# 5.4 Caja Negra — Verificación (10 casos: login con credenciales inválidas no autentica con 200)
@pytest.mark.parametrize("cid,payload", [
    ("CP-SEG-121", {"email": "", "password": ""}),
    ("CP-SEG-122", {"email": "inexistente@puppyhugs.com", "password": "wrong"}),
    ("CP-SEG-123", {"email": "' OR '1'='1", "password": "' OR '1'='1"}),
    ("CP-SEG-124", {"email": "admin@puppyhugs.com", "password": ""}),
    ("CP-SEG-125", {"email": "admin@puppyhugs.com", "password": "clave_incorrecta_1"}),
    ("CP-SEG-126", {"email": "admin@puppyhugs.com", "password": "clave_incorrecta_2"}),
    ("CP-SEG-127", {"email": "<script>alert(1)</script>", "password": "123"}),
    ("CP-SEG-128", {"email": "null", "password": "null"}),
    ("CP-SEG-129", {}),
    ("CP-SEG-130", {"email": "a" * 300, "password": "b" * 300}),
])
def test_autenticidad_login_rechaza_invalidos(cid, payload):
    r = requests.post(f"{BASE_API}/api/auth/login", json=payload, timeout=TIMEOUT)
    assert r.status_code in (400, 401, 403, 404), f"[{cid}] Login aceptó credenciales inválidas (HTTP {r.status_code})"


# ==============================================================================
# 6. RESISTENCIA (26 casos: 16 deben pasar + 10 buscan falla [xfail])
# ==============================================================================

# 6.1 Caja Blanca — Detección de Falla (4 casos: buscan ausencia de Rate Limiting y Helmet)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar ausencia de Rate Limiting y headers de seguridad")
@pytest.mark.parametrize("cid,rel_path,keyword", [
    ("CP-SEG-131", "puppyhugs-backend/src/main/resources/application.properties", "max-http-request-header-size"),
    ("CP-SEG-132", "puppyhugs-backend/src/main/java/com/puppyhugs/controller/AutenticacionController.java", "RateLimit"),
    ("CP-SEG-133", "puppyhugs-frontend/server.ts", "helmet"),
    ("CP-SEG-134", "puppyhugs-backend/pom.xml", "bucket4j"),
])
def test_resistencia_falla_controles_codigo(cid, rel_path, keyword):
    content = (SUT_ROOT / rel_path).read_text(encoding="utf-8", errors="ignore").lower()
    assert keyword.lower() in content, f"[{cid}] Falta control de resistencia ({keyword}) en {rel_path}"

# 6.2 Caja Gris — Verificación (6 casos: Path Traversal rechazado en los 6 controladores)
@pytest.mark.parametrize("cid,endpoint,ctrl", [
    (f"CP-SEG-{135+i:03d}", ep, ctrl) for i, (ep, ctrl) in enumerate(ENDPOINTS_CRUD)
])
def test_resistencia_bloqueo_path_traversal(cid, endpoint, ctrl):
    r = requests.get(f"{BASE_API}{endpoint}/..%2F..%2Fdatabase%2Fclientes.json", timeout=TIMEOUT)
    assert r.status_code in (400, 401, 403, 404), f"[{cid}] {ctrl} permitió Path Traversal (HTTP {r.status_code})"

# 6.3 Caja Gris — Detección de Falla (6 casos: buscan ausencia de límite de payload o rate limit)
@pytest.mark.xfail(reason="Prueba negativa: busca evidenciar ausencia de HTTP 413/429 ante abuso")
@pytest.mark.parametrize("cid,endpoint,ctrl", [
    (f"CP-SEG-{141+i:03d}", ep, ctrl) for i, (ep, ctrl) in enumerate(ENDPOINTS_CRUD)
])
def test_resistencia_falla_sin_limite_payload(cid, endpoint, ctrl):
    r = requests.post(f"{BASE_API}{endpoint}", json={"campo": "A" * 200_000}, timeout=TIMEOUT)
    assert r.status_code == 413, f"[{cid}] {ctrl} no devolvió 413 Payload Too Large (HTTP {r.status_code})"

# 6.4 Caja Negra — Verificación (10 casos: método TRACE deshabilitado y estabilidad ante ráfaga)
@pytest.mark.parametrize("cid,endpoint", [
    ("CP-SEG-147", "/api/clientes"),
    ("CP-SEG-148", "/api/pagos"),
    ("CP-SEG-149", "/api/productos"),
    ("CP-SEG-150", "/api/promociones"),
    ("CP-SEG-151", "/api/proveedores"),
    ("CP-SEG-152", "/api/ventas"),
])
def test_resistencia_trace_bloqueado(cid, endpoint):
    r = requests.request("TRACE", f"{BASE_API}{endpoint}", timeout=TIMEOUT)
    assert r.status_code in (403, 405), f"[{cid}] Método TRACE habilitado en {endpoint} (HTTP {r.status_code})"

@pytest.mark.parametrize("cid,url", [
    ("CP-SEG-153", f"{BASE_API}/api/productos"),
    ("CP-SEG-154", f"{BASE_API}/api/promociones"),
    ("CP-SEG-155", f"{BASE_WEB}/login"),
    ("CP-SEG-156", f"{BASE_WEB}/register"),
])
def test_resistencia_disponibilidad_post_ataque(cid, url):
    r = requests.get(url, timeout=TIMEOUT)
    assert r.status_code < 500, f"[{cid}] Servicio caído tras pruebas de carga/ataque ({url}: HTTP {r.status_code})"