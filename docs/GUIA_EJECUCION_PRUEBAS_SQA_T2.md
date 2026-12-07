# Guía de ejecución de pruebas — SQA PuppyHugsApp (Equipo T2)

**Identificador:** GUIA-PRU-SQA-T2-01  
**Versión:** 1.0 · 07/12/2026  
**Plataformas:** Bash (Omarchy/Arch Linux y otras distribuciones) y PowerShell (Windows)  
**Repositorio auditor:** [`equipo-t2-sqa-ucab/sqa-puppyhugs-t2`](https://github.com/equipo-t2-sqa-ucab/sqa-puppyhugs-t2)  
**Repositorio del SUT:** [`equipo-t2-sqa-ucab/puppyhugs-codigo-auditado`](https://github.com/equipo-t2-sqa-ucab/puppyhugs-codigo-auditado)  
**Línea base inspeccionada:** `4d8fe01b3e5cd40d1fc1ecf11cf6529d0a8af459`

> **Propósito.** Ejecutar de forma reproducible las suites de Seguridad y gobernanza del Equipo T2, conservar resultados verificables y distinguir las **pruebas ejecutadas** de las **especificadas**, los **fallos de producto** de los **errores de entorno**, y los **controles estáticos automatizados** de las pruebas unitarias/de integración/de sistema. Es una guía operativa, no un dictamen de conformidad.
>
> **Restricción.** Utilizar únicamente la copia auditada autorizada, en un entorno aislado y con datos de prueba. La suite general incluye solicitudes HTTP, algunas con métodos de escritura o eliminación sobre identificadores de prueba. No ejecutarla sobre una instancia de producción ni sobre datos reales. Revisar la confidencialidad antes de subir reportes a repositorios públicos.

## 1. Inventario real de pruebas

| Archivo | Función | ¿Requiere PuppyHugs encendido? | Clasificación |
|---|---|---|---|
| `tests/test_security_static_t2.py` | 6 ejecuciones de controles `CS-01`, `CS-02`, `CS-03` (×2), `CS-04` y `CS-16` | No; requiere el código fuente | Análisis **estático automatizado**, no unitario |
| `tests/test_security_api_t2.py` | 3 ejecuciones HTTP de acceso anónimo y login negativo | Sí, backend `:8080` | **Integración HTTP** |
| `tests/test_governance.py` | 6 pruebas de contratos y *quality gates* del módulo MCP | No requiere LLM ni aplicación web; sí dependencias Python | Pruebas automatizadas de **gobernanza** |
| `tests/test_security_suite_156.py` | 156 ejecuciones parametrizadas de Seguridad, con casos `xfail` | Sí, backend `:8080`, frontend `:4200` y fuentes del SUT | Suite **mixta**, debe reclasificarse caso por caso |
| `puppyhugs-backend/src/test/` | Pruebas Java del backend auditado | Requiere JDK/Maven; algunas podrían cargar contexto | **JUnit/Spring Test** según cada clase |
| `puppyhugs-frontend/src/app/**/*.spec.ts` | Pruebas Angular/Jasmine | Requiere Node y navegador de pruebas | **Frontend**, según cada especificación |

**Nota sobre las 156 pruebas:** `xfail` representa un fallo esperado, **no equivale a `PASSED`** ni demuestra conformidad de Seguridad. Asimismo, que una ruta devuelva HTTP menor que 500 no demuestra que esté protegida. Los resultados deben interpretarse por criterio `CS`, hallazgo `HC`, nivel y evidencia, de acuerdo con el PACS y la matriz de especificación.

## 2. Requisitos y comprobación rápida

**Comunes:** Git, Python (preferentemente 3.12 para reproducir el workflow piloto), `pip`; para backend Java 21 y Maven; para frontend Node.js y npm. `gh` es opcional y sirve para consultar los resultados de GitHub Actions.

**Bash** — desde cualquier carpeta:

```bash
 git --version
 python3 --version
 java -version
 mvn -version
 node --version
 npm --version
 gh --version   # opcional
```

**PowerShell** — desde cualquier carpeta:

```powershell
 git --version
 py -3 --version
 java -version
 mvn -version
 node --version
 npm --version
 gh --version   # opcional
```

> La guía no obliga a actualizar todo el sistema. Si falta una dependencia, instálala mediante el gestor habitual y vuelve a comprobar su versión. En Windows verifica que Java 21 y Maven estén en `PATH`.

## 3. Obtener el repositorio auditor y aislar el SUT

Se recomienda **clonar** los repositorios: el ZIP recibido incluye una copia del código auditado, pero no debe confundirse su contenido con el historial del repositorio del producto. Si ya tienes el repo local clonado, entra en él y omite el `git clone`.

### Bash

```bash
mkdir -p ~/Proyectos/SQA
cd ~/Proyectos/SQA
git clone https://github.com/equipo-t2-sqa-ucab/sqa-puppyhugs-t2.git
cd sqa-puppyhugs-t2

git status --short
git rev-parse HEAD

# SUT separado y fijado a la línea base evaluada
git clone https://github.com/equipo-t2-sqa-ucab/puppyhugs-codigo-auditado.git ../puppyhugs-baseline
git -C ../puppyhugs-baseline checkout --detach 4d8fe01b3e5cd40d1fc1ecf11cf6529d0a8af459
git -C ../puppyhugs-baseline rev-parse HEAD
```

### PowerShell

```powershell
New-Item -ItemType Directory -Force "$HOME\Proyectos\SQA" | Out-Null
Set-Location "$HOME\Proyectos\SQA"
git clone https://github.com/equipo-t2-sqa-ucab/sqa-puppyhugs-t2.git
Set-Location .\sqa-puppyhugs-t2

git status --short
git rev-parse HEAD

# SUT separado y fijado a la línea base evaluada
git clone https://github.com/equipo-t2-sqa-ucab/puppyhugs-codigo-auditado.git ..\puppyhugs-baseline
git -C ..\puppyhugs-baseline checkout --detach 4d8fe01b3e5cd40d1fc1ecf11cf6529d0a8af459
git -C ..\puppyhugs-baseline rev-parse HEAD
```

> Si las carpetas ya existen, **no repitas el clonado**. En ambos entornos debes ejecutar los comandos siguientes desde la **raíz de `sqa-puppyhugs-t2`**. El SUT es de solo referencia; no modificar la línea base original para “hacer pasar” los tests.

## 4. Entorno Python y dependencias

Para evitar que los entornos virtuales terminen en Git, se crean **fuera** del repositorio. Las dependencias se agrupan en dos bloques: pytest y HTTP; y, adicionalmente, el módulo MCP/agentes.

### Bash

```bash
python3 -m venv ../.venv-sqa-t2
VENV="$(cd ../.venv-sqa-t2 && pwd)"
"$VENV/bin/python" -m pip install pytest requests

# Para las seis pruebas de gobernanza y las utilidades agénticas:
"$VENV/bin/python" -m pip install mcp pydantic python-dotenv google-genai openai

mkdir -p reports
"$VENV/bin/python" -m pytest --version
```

### PowerShell

```powershell
py -3 -m venv ..\.venv-sqa-t2
$VENV = (Resolve-Path ..\.venv-sqa-t2).Path
$PY = Join-Path $VENV 'Scripts\python.exe'
& $PY -m pip install pytest requests

# Para las seis pruebas de gobernanza y las utilidades agénticas:
& $PY -m pip install mcp pydantic python-dotenv google-genai openai

New-Item -ItemType Directory -Force reports | Out-Null
& $PY -m pytest --version
```

> No necesitas claves de Gemini ni OpenRouter para ejecutar las pruebas estáticas, HTTP o los seis tests de gobernanza. Las claves se reservan para `scripts/run_dual_audit.py`. El archivo ZIP **no incluye un `requirements.txt` raíz**, por lo que aquí se enumeran las dependencias importadas por las suites y scripts reales.

## 5. Pruebas estáticas: primera ejecución recomendada

No se necesita arrancar Java ni Angular. Se evalúa el código del SHA histórico. **Es normal que estas verificaciones terminen en rojo** si las no conformidades siguen presentes; no debes “arreglar” los tests para volverlos verdes.

### Bash

```bash
export PUPPYHUGS_SUT_DIR="$(cd ../puppyhugs-baseline && pwd)"
"$VENV/bin/python" -m pytest tests/test_security_static_t2.py \
  -v --assert=plain --tb=short \
  --junitxml=reports/static-t2.xml

# Aunque pytest termine con código distinto de cero, ejecuta la normalización:
"$VENV/bin/python" scripts/normalizar_pytest_t2.py \
  --xml reports/static-t2.xml \
  --output reports/static-t2.jsonl \
  --sha "$(git -C ../puppyhugs-baseline rev-parse HEAD)" \
  --run-id LOCAL-STATIC
```

### PowerShell

```powershell
$env:PUPPYHUGS_SUT_DIR = (Resolve-Path ..\puppyhugs-baseline).Path
& $PY -m pytest tests/test_security_static_t2.py `
  -v --assert=plain --tb=short `
  --junitxml=reports/static-t2.xml

# Aunque pytest termine con código distinto de cero, ejecuta la normalización:
$SutSha = git -C ..\puppyhugs-baseline rev-parse HEAD
& $PY scripts/normalizar_pytest_t2.py `
  --xml reports/static-t2.xml `
  --output reports/static-t2.jsonl `
  --sha $SutSha `
  --run-id LOCAL-STATIC
```

**Resultados:** `reports/static-t2.xml` (evidencia técnica) y `reports/static-t2.jsonl` (datos de ejecución estructurados). La ejecución del piloto previamente compartida registró seis fallos, pero **cada sesión debe conservar su propio resultado**. No publicar fragmentos de contraseñas ni datos sensibles en los logs.

## 6. Pruebas de gobernanza MCP (sin servicios externos)

Comprueban, entre otros aspectos, rechazo de citas inventadas, saneamiento, consenso, firma HITL y *kill switch*. Son pruebas del **módulo de auditoría**, no del producto PuppyHugs.

### Bash

```bash
mkdir -p reports/governance-state
export SQA_DATA_DIR="$(pwd)/reports/governance-state"
"$VENV/bin/python" -m pytest tests/test_governance.py \
  -v --tb=short --junitxml=reports/governance.xml
"$VENV/bin/python" scripts/normalizar_pytest_t2.py \
  --xml reports/governance.xml --output reports/governance.jsonl \
  --sha "$(git rev-parse HEAD)" --run-id LOCAL-MCP
```

### PowerShell

```powershell
New-Item -ItemType Directory -Force reports\governance-state | Out-Null
$env:SQA_DATA_DIR = (Join-Path (Get-Location).Path 'reports\governance-state')
& $PY -m pytest tests/test_governance.py `
  -v --tb=short --junitxml=reports/governance.xml
$RepoSha = git rev-parse HEAD
& $PY scripts/normalizar_pytest_t2.py `
  --xml reports/governance.xml --output reports/governance.jsonl `
  --sha $RepoSha --run-id LOCAL-MCP
```

> Estas pruebas invocan lógica interna y pueden escribir artefactos de evaluación en `SQA_DATA_DIR`. Los ejemplos del código fuente usan un secreto de firma de demostración si no hay variable `HITL_SIGNING_SECRET`; **no utilizarlo como credencial real de aprobación**. Una prueba satisfactoria de firma **no equivale a aprobación humana real**.

## 7. Levantar PuppyHugs para pruebas de integración

Se necesitan **dos terminales adicionales**, ambas con una copia local aislada. El backend usa **Spring Boot en `http://127.0.0.1:8080`** y la aplicación Angular usa **`http://127.0.0.1:4200`**. Evita compartir estos puertos públicamente. Respaldar o restaurar los JSON sintéticos del SUT si los tests modificaron datos.

### Terminal A: backend — Bash

```bash
cd ~/Proyectos/SQA/puppyhugs-baseline/puppyhugs-backend
mvn -B -ntp spring-boot:run
```

### Terminal A: backend — PowerShell

```powershell
Set-Location "$HOME\Proyectos\SQA\puppyhugs-baseline\puppyhugs-backend"
mvn -B -ntp spring-boot:run
```

Deja la terminal abierta. Si no arranca, **registra el error como problema del entorno y no como fallo de Seguridad**. Verifica la disponibilidad mediante una solicitud local; el código HTTP puede ser distinto de 200 y aun así demostrar que el servidor responde:

**Bash:**

```bash
curl -sS -o /dev/null -w 'HTTP %{http_code}\n' http://127.0.0.1:8080/api/clientes
```

**PowerShell:**

```powershell
try { (Invoke-WebRequest 'http://127.0.0.1:8080/api/clientes' -UseBasicParsing).StatusCode }
catch { $_.Exception.Message }
```

### Terminal B: frontend — Bash

```bash
cd ~/Proyectos/SQA/puppyhugs-baseline/puppyhugs-frontend
npm ci
npm start
```

### Terminal B: frontend — PowerShell

```powershell
Set-Location "$HOME\Proyectos\SQA\puppyhugs-baseline\puppyhugs-frontend"
npm ci
npm start
```

El frontend se requiere para la suite general de 156 pruebas, no para los tres casos HTTP del piloto. Si `npm ci` falla, revisa primero la versión de Node y el archivo `package-lock.json`. Detén ambas aplicaciones al terminar mediante **Ctrl+C**.

## 8. Pruebas de integración HTTP (3 casos piloto)

Abre una **tercera terminal** desde la raíz del repositorio auditor y establece la URL del backend. Estos casos incluyen solicitudes sin credenciales y un login negativo con usuario de prueba. No deben ejecutarse contra servidores ajenos.

### Bash

```bash
cd ~/Proyectos/SQA/sqa-puppyhugs-t2
VENV="$(cd ../.venv-sqa-t2 && pwd)"
export PUPPYHUGS_API_URL=http://127.0.0.1:8080
"$VENV/bin/python" -m pytest tests/test_security_api_t2.py \
  -v --assert=plain --tb=short --junitxml=reports/api-t2.xml
"$VENV/bin/python" scripts/normalizar_pytest_t2.py \
  --xml reports/api-t2.xml --output reports/api-t2.jsonl \
  --sha "$(git -C ../puppyhugs-baseline rev-parse HEAD)" --run-id LOCAL-HTTP
```

### PowerShell

```powershell
Set-Location "$HOME\Proyectos\SQA\sqa-puppyhugs-t2"
$VENV = (Resolve-Path ..\.venv-sqa-t2).Path
$PY = Join-Path $VENV 'Scripts\python.exe'
$env:PUPPYHUGS_API_URL = 'http://127.0.0.1:8080'
& $PY -m pytest tests/test_security_api_t2.py `
  -v --assert=plain --tb=short --junitxml=reports/api-t2.xml
$SutSha = git -C ..\puppyhugs-baseline rev-parse HEAD
& $PY scripts/normalizar_pytest_t2.py `
  --xml reports/api-t2.xml --output reports/api-t2.jsonl `
  --sha $SutSha --run-id LOCAL-HTTP
```

La ausencia de `401/403` en una ruta protegida puede ser **un fallo real de seguridad**. Un `ConnectionError` o un error de arranque es **un fallo de entorno**; no debe computarse como vulnerabilidad.

## 9. Suite histórica de 156 casos (pytest)

**Ejecutar solo con backend y frontend encendidos, datos aislados y la tabla de pertinencia revisada.** El archivo contiene solicitudes REST, verificaciones de archivos y casos `xfail`. La suite documenta hipótesis de Seguridad, pero no todos los casos son equivalentes a pruebas unitarias o a pruebas de controles reales.

### Bash

```bash
cd ~/Proyectos/SQA/sqa-puppyhugs-t2
VENV="$(cd ../.venv-sqa-t2 && pwd)"
export PUPPYHUGS_SUT_DIR="$(cd ../puppyhugs-baseline && pwd)"
export PUPPYHUGS_API_URL=http://127.0.0.1:8080
export PUPPYHUGS_WEB_URL=http://127.0.0.1:4200
"$VENV/bin/python" -m pytest tests/test_security_suite_156.py \
  -v -rxX --assert=plain --tb=short \
  --junitxml=reports/security-156.xml
"$VENV/bin/python" scripts/normalizar_pytest_t2.py \
  --xml reports/security-156.xml --output reports/security-156.jsonl \
  --sha "$(git -C ../puppyhugs-baseline rev-parse HEAD)" --run-id LOCAL-156
```

### PowerShell

```powershell
Set-Location "$HOME\Proyectos\SQA\sqa-puppyhugs-t2"
$VENV = (Resolve-Path ..\.venv-sqa-t2).Path
$PY = Join-Path $VENV 'Scripts\python.exe'
$env:PUPPYHUGS_SUT_DIR = (Resolve-Path ..\puppyhugs-baseline).Path
$env:PUPPYHUGS_API_URL = 'http://127.0.0.1:8080'
$env:PUPPYHUGS_WEB_URL = 'http://127.0.0.1:4200'
& $PY -m pytest tests/test_security_suite_156.py `
  -v -rxX --assert=plain --tb=short `
  --junitxml=reports/security-156.xml
$SutSha = git -C ..\puppyhugs-baseline rev-parse HEAD
& $PY scripts/normalizar_pytest_t2.py `
  --xml reports/security-156.xml --output reports/security-156.jsonl `
  --sha $SutSha --run-id LOCAL-156
```

El normalizador clasifica resultados `PASSED`, `FAILED`, `ERROR` y `SKIPPED_OR_XFAIL`. La interpretación del informe debe mantener estas categorías independientes, así como el número de **casos diseñados** frente al número de **ejecuciones parametrizadas**.

## 10. Pruebas Java y Angular del producto (opcionales, separadas)

Son las pruebas que ya contienen los proyectos originales. **No forman parte automáticamente del conjunto de 156 pruebas Python.**

### Maven / JUnit — Bash

```bash
cd ~/Proyectos/SQA/puppyhugs-baseline/puppyhugs-backend
mvn -B -ntp test
# Resultados: target/surefire-reports/
```

### Maven / JUnit — PowerShell

```powershell
Set-Location "$HOME\Proyectos\SQA\puppyhugs-baseline\puppyhugs-backend"
mvn -B -ntp test
# Resultados: target\surefire-reports\
```

### Angular / Jasmine — Bash

```bash
cd ~/Proyectos/SQA/puppyhugs-baseline/puppyhugs-frontend
npm ci
npm test -- --watch=false --browsers=ChromeHeadless
```

### Angular / Jasmine — PowerShell

```powershell
Set-Location "$HOME\Proyectos\SQA\puppyhugs-baseline\puppyhugs-frontend"
npm ci
npm test -- --watch=false --browsers=ChromeHeadless
```

> Angular necesita un navegador Chrome/Chromium accesible para el lanzador `ChromeHeadless`; si falta, el error es de configuración. Si el proceso escribe archivos JSON o datos temporales, volver a la copia limpia al terminar.

## 11. Auditoría agéntica dual (opcional; no necesaria para ejecutar pytest)

El repositorio incorpora `scripts/run_dual_audit.py`, `scripts/approve_hitl.py` y `mcp_sqa_governance/server.py`. El script dual utiliza **Gemini** y **OpenRouter/Ollama** y procesa un archivo de evidencia; no es una condición previa para las suites anteriores.

Para probarlo de manera controlada primero se necesitan credenciales válidas que **no** deben subirse a Git. El código actual configura `gemini-3.5-flash` y, mediante OpenRouter, admite el modelo indicado en `DEEPSEEK_MODEL`; **verificar la disponibilidad de esos modelos y las cuotas antes de intentar la llamada**. No ejecutar aprobaciones HITL de ejemplo como si fueran conformidad real.

**Bash — preparar variables solo en la sesión local**:

```bash
# Proveer valores mediante un gestor de secretos o entrada interactiva; NO escribirlos en documentación.
read -rsp 'GEMINI_API_KEY: ' GEMINI_API_KEY; echo
export GEMINI_API_KEY
read -rsp 'OPENROUTER_API_KEY: ' OPENROUTER_API_KEY; echo
export OPENROUTER_API_KEY
export DEEPSEEK_MODE=openrouter
# Ajusta DEEPSEEK_MODEL solo si el equipo validó uno disponible.
"$VENV/bin/python" scripts/run_dual_audit.py \
  --phase DINAMICA --file reports/security-156.xml --item DYN-SEC-01
```

**PowerShell — preparar variables en la sesión (sin grabarlas en el repositorio)**:

```powershell
# Configura las variables de entorno mediante tu gestor de secretos antes de ejecutar.
# $env:GEMINI_API_KEY = <valor privado>
# $env:OPENROUTER_API_KEY = <valor privado>
$env:DEEPSEEK_MODE = 'openrouter'
& $PY scripts/run_dual_audit.py --phase DINAMICA --file reports/security-156.xml --item DYN-SEC-01
```

> En esta versión, el modelo del agente y sus controles no garantizan que el registro enviado a Looker represente una evaluación humana concluida. Guardar la salida estructurada, el resultado de validación y la decisión humana por separado. **Nunca** subir tokens, claves, contraseñas o contenido sensible del código auditado.

## 12. GitHub Actions: verificar el pipeline sin confundir sus resultados

Hay **dos workflows diferentes** en `.github/workflows/`:

1. `sqa-security-review.yml`: piloto con `ubuntu-latest`, fija el SUT en `4d8fe01…`, ejecuta pruebas estáticas y HTTP y publica XML/JSONL como artefactos; puede quedar **rojo por fallos reproducibles**.
2. `sqa-pipeline.yml`: workflow de José con `runs-on: self-hosted`, seis pruebas de gobernanza, suite 156 y agentes. **Requiere un runner disponible, además de dependencias y servicios adecuados**. Que exista el YAML no implica que CI se haya ejecutado.

Los siguientes comandos son iguales en Bash y PowerShell, desde la raíz del repo auditor, con `gh` autenticado:

```bash
gh auth status
gh run list --repo equipo-t2-sqa-ucab/sqa-puppyhugs-t2 --limit 10
# Reemplazar RUN_ID por el identificador real:
gh run view RUN_ID --repo equipo-t2-sqa-ucab/sqa-puppyhugs-t2
gh run view RUN_ID --repo equipo-t2-sqa-ucab/sqa-puppyhugs-t2 --log-failed
gh run download RUN_ID --repo equipo-t2-sqa-ucab/sqa-puppyhugs-t2 --dir reports/ci
```

**Evidencia mínima por ejecución:** nombre del workflow, `run_id`, commit del **repositorio auditor** (`github.sha`), SHA realmente probado del **SUT**, fecha UTC, resultados JUnit, errores de entorno por separado y vínculos de artefactos. **No confundir ambos SHAs.** No declarar que un commit nuevo de PuppyHugs se probó si el workflow sigue fijado al SHA histórico.

## 13. Registro de evidencias para PACS, métricas y Jira

Para cada corrida registra como mínimo:

| Campo | Descripción |
|---|---|
| `run_id` | `LOCAL-...` o identificador real de GitHub Actions |
| `sha_sut` | Commit probado de `puppyhugs-codigo-auditado` |
| `sha_auditor` | Commit de la suite y su workflow |
| `criterio_cs` | `CS-01` … `CS-21` |
| `hallazgo_hc` | `HC-...`, solo si hay relación validada |
| `caso` | ID original de prueba y clasificación por nivel/técnica |
| `resultado` | `PASSED`, `FAILED`, `ERROR`, `SKIPPED_OR_XFAIL` |
| `clase_fallo` | `PRODUCTO`, `ENTORNO`, `DISEÑO_DE_PRUEBA`, `NO_APLICA` |
| `evidencia` | Ruta o URL de JUnit XML, JSONL, log, run |
| `incidencia` | Ticket Jira/GitHub vinculado cuando exista |

No sumar ejecuciones parametrizadas como defectos independientes. Los índices GQM deben calcularse desde hechos verificados, de forma determinista. **No elevar una tasa de `PASSED` a porcentaje de Seguridad**. Registrar `ND` cuando falte evidencia.

## 14. Cómo incorporar ESTA guía al repositorio

Descarga este Markdown y colócalo en la carpeta `docs/` del repositorio. **No cambies los archivos existentes ni los workflows solo por agregar la guía.**

### Bash

```bash
cd ~/Proyectos/SQA/sqa-puppyhugs-t2
mkdir -p docs
cp "$HOME/Downloads/GUIA_EJECUCION_PRUEBAS_SQA_T2.md" docs/GUIA_EJECUCION_PRUEBAS.md
git add docs/GUIA_EJECUCION_PRUEBAS.md
git diff --cached --check
```

### PowerShell

```powershell
Set-Location "$HOME\Proyectos\SQA\sqa-puppyhugs-t2"
New-Item -ItemType Directory -Force docs | Out-Null
Copy-Item "$HOME\Downloads\GUIA_EJECUCION_PRUEBAS_SQA_T2.md" .\docs\GUIA_EJECUCION_PRUEBAS.md
git add docs/GUIA_EJECUCION_PRUEBAS.md
git diff --cached --check
```

Si prefieres **crear manualmente** un Markdown vacío desde la terminal y pegarle el contenido de esta guía:

**Bash:** `mkdir -p docs && touch docs/GUIA_EJECUCION_PRUEBAS.md && nano docs/GUIA_EJECUCION_PRUEBAS.md`  
**PowerShell:** `New-Item -ItemType File -Force docs\GUIA_EJECUCION_PRUEBAS.md; notepad docs\GUIA_EJECUCION_PRUEBAS.md`

Después de revisar el contenido en tu rama de trabajo, puedes confirmarlo:

```bash
git commit -m "docs(sqa): documentar ejecucion de pruebas en Bash y PowerShell"
```

**Importante:** esta guía corresponde a la instantánea ZIP recibida. Si José modifica la suite, el pipeline o las rutas, actualizar comandos y número de casos conforme a esa versión; no declarar evidencias nuevas sin ejecutarlas.
