"""Controles estaticos focalizados para evidencia de Seguridad ISO/IEC 25010.

NO son pruebas unitarias ni sustituyen pruebas HTTP. Se ejecutan sin mutar el SUT.
Cada fallo debe quedar rojo y enlazado al SHA; no se usa xfail.
"""
import os
import re
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

ROOT = Path(os.getenv('PUPPYHUGS_SUT_DIR', 'puppyhugs-codigo-auditado-main'))
JAVA = ROOT / 'puppyhugs-backend/src/main/java/com/puppyhugs'


def code(rel: str) -> str:
    target = JAVA / rel
    assert target.is_file(), f'Falta artefacto de SUT: {rel}'
    return target.read_text(encoding='utf-8')


@pytest.mark.static_security
@pytest.mark.parametrize('case_id', ['CP-T2-CS01-01'])
def test_cs01_servicio_no_compara_clave_en_texto_plano(case_id):
    """CS-01 / HC-01: verificar uso de comparacion segura, sin exponer secretos."""
    content = code('service/ClienteService.java')
    assert not re.search(r'getPassword\s*\(\s*\)\s*\.equals\s*\(\s*password\s*\)', content), (
        f'{case_id}: comparacion de contrasena en claro en ClienteService'
    )
    assert re.search(r'PasswordEncoder|BCryptPasswordEncoder|Argon2PasswordEncoder', content), (
        f'{case_id}: no se evidencia algoritmo de hashing en servicio de clientes'
    )


@pytest.mark.static_security
def test_cs02_no_hay_clave_admin_literal():
    """CS-02 / HC-02: ausencia de credencial predeterminada incrustada."""
    content = code('service/ClienteService.java')
    assert not re.search(r'setPassword\s*\(\s*"[^"\n]+"\s*\)', content), (
        'CP-T2-CS02-01: credencial literal usada para inicializar administrador'
    )


@pytest.mark.static_security
@pytest.mark.parametrize('rel', ['service/ClienteService.java', 'controller/AutenticacionController.java'])
def test_cs03_registros_no_exponen_password(rel):
    """CS-03 / HC-05: no registrar material secreto de autenticacion."""
    content = code(rel)
    pattern = r'(?:System\.out|System\.err)\.println\s*\(\s*"[^"]*(?:[Pp]assword|[Cc]ontrase.n)a?[^\"]*"\s*\+'
    assert re.search(pattern, content) is None, f'CP-T2-CS03-01: log de contrasena en {rel}'


@pytest.mark.static_security
def test_cs04_login_no_retorna_entidad_con_password():
    """CS-04 / HC-03: no serializar modelo Cliente en respuesta de login."""
    controller = code('controller/AutenticacionController.java')
    client_model = code('model/Cliente.java')
    direct_return = 'ResponseEntity.ok(clienteAutenticado)' in controller
    ignored = bool(re.search(r'@JsonIgnore\s+(?:private|public|protected)\s+String\s+password', client_model))
    assert not direct_return or ignored, (
        'CP-T2-CS04-01: login retorna entidad Cliente con propiedad password serializable'
    )


@pytest.mark.static_security
def test_cs16_spring_security_esta_declarado_como_dependencia_activa():
    """CS-16 / HC-04: evidencia de dependencia activa (no prueba autorizacion por rol)."""
    pom = ROOT / 'puppyhugs-backend/pom.xml'
    assert pom.is_file(), 'Falta pom.xml'
    tree = ET.parse(pom)
    ns = {'m':'http://maven.apache.org/POM/4.0.0'}
    active_ids = [e.text for e in tree.findall('.//m:dependency/m:artifactId', ns)]
    assert 'spring-boot-starter-security' in active_ids, (
        'CP-T2-CS16-01: Spring Security no figura como dependencia activa de Maven'
    )
