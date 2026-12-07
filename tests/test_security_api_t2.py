"""Pruebas de integracion HTTP no destructivas sobre SUT en sandbox.

Exigen backend real en PUPPYHUGS_API_URL. Resultados deterministas por SHA.
"""
import os
import requests
import pytest

BASE = os.getenv('PUPPYHUGS_API_URL', 'http://127.0.0.1:8080').rstrip('/')

@pytest.mark.integration_security
@pytest.mark.parametrize('endpoint', ['/api/clientes', '/api/pagos'])
def test_cs16_endpoint_restringido_rechaza_anonimo(endpoint):
    """CS-16/HC-04. Rechazo HTTP 401/403; no basta HTTP<500."""
    response = requests.get(f'{BASE}{endpoint}', timeout=12)
    assert response.status_code in (401, 403), (
        f'CP-T2-CS16-02 {endpoint}: acceso anonimo no restringido (HTTP {response.status_code})'
    )

@pytest.mark.integration_security
def test_cs19_login_fallido_no_devuelve_credencial_en_respuesta():
    """CS-19, caso negativo sin crear ni alterar usuarios."""
    secret = 'VALOR_PRUEBA_NO_REAL_9Q6K'
    response = requests.post(
        f'{BASE}/api/auth/login',
        json={'correo':'usuario-inexistente@sqa.invalid', 'password':secret},
        timeout=12,
    )
    assert response.status_code in (400, 401, 403), (
        f'CP-T2-CS19-01: login fallido no fue rechazado (HTTP {response.status_code})'
    )
    assert secret not in response.text, 'CP-T2-CS19-01: error refleja contrasena de prueba'
