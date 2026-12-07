# Piloto de integracion SQA T2 - propuesta para PR

Este paquete **no** reemplaza las 156 pruebas de José ni los seis tests MCP. Los mantiene como suites históricas y agrega 7 controles focalizados, clasificados por naturaleza.

- `test_security_static_t2.py`: 6 ejecuciones de análisis estático de código (CS-01/02/03/04/16). **No** se cuentan como unitarias ni como demostración de autorización HTTP.
- `test_security_api_t2.py`: 3 ejecuciones de **integración** sobre Spring Boot real (CS-16 y CS-19). No envían operaciones destructivas ni modifican el código del equipo autor.
- `sqa-security-review.yml`: runner GitHub-hosted, línea base de SUT fijada en `4d8fe01b3e5c`, controles con fallas esperadas visibles en rojo, XML/JSONL archivados por SHA.
- `normalizar_pytest_t2.py`: convierte reportes JUnit en hechos JSONL; casos skipped/xfail **nunca** se transforman en PASS.

**Para el profesor:** la suite responde al ciclo inspección CS/HC → caso → ejecución por SHA → resultados JUnit → hechos estructurados → métricas. La ejecución contra el commit histórico podrá mostrar NC, no un falso verde. Sin CI real no declarar los resultados.

**No fusionar todavía con el SUT**. El workflow clona el repositorio auditado en un directorio efímero. Los archivos de pruebas se versionan en el repositorio del equipo auditor. Si GitHub exige un PAT para el checkout de repo privado, utilizar secreto de mínimo privilegio y no exponerlo en YAML.

**Pasos GitHub web:** abrir `sqa-puppyhugs-t2` → nueva rama `javier/test/trazabilidad-ci` → Add file / Upload files preservando las rutas de este paquete → Commit → Pull Request a main → review de José y Javier. El pipeline de José `sqa-pipeline.yml` no se toca para no interferir con sus cambios. El runner self-hosted de ese pipeline permanece en cola hasta conectarlo o modificar su estrategia.

**Antes de declarar completada la segunda entrega:** comprobar en Actions un run real, XML+JSONL descargables, estado rojo por vulnerabilidad reproducida, y una repetición después de corregir código bajo un SHA nuevo, con pruebas de regresión.

## Evidencia local de la revisión de este paquete (07/12/2026)

Se ejecutó `PUPPYHUGS_SUT_DIR=<copia local de 4d8fe01> python -m pytest tests/test_security_static_t2.py --assert=plain ...` sobre el código entregado por el equipo auditor. Resultado reproducido: **6 checks estáticos ejecutados, 6 FAILED, 0 ERROR, 0 SKIPPED**. Los archivos `reports/local/static_sut_4d8fe01_20261207.xml` y `.jsonl` se incluyen como ejemplo de salida LOCAL, no se deben presentar como resultado de GitHub Actions. No ejecutamos HTTP contra un servidor vivo en este entorno ni las pruebas MCP de José (el runtime MCP no estaba instalado).

La selección anterior de 24 casos del banco pytest original pasó localmente porque comprobaba sobre todo existencia/JSON/nombres de artefactos; ese resultado **no demuestra** los controles de acceso de Seguridad. No convertirlo en un índice de conformidad.

**Privacidad:** la salida de pytest utiliza `--assert=plain` para evitar que se imprima el contenido íntegro del código original (incluyendo ejemplos de secretos) en los registros públicos de GitHub. Revisar visibilidad contractual de repositorios antes de publicar más artefactos.
