<div align="center">

<!-- Title -->
<h1 align="center">
    SQA PuppyHugsApp – Equipo T2
</h1>

<!-- Subtitle -->
_Auditoría de calidad de software (SQA) sobre **PuppyHugsApp**_

<!-- Badges -->
[![Curso](https://img.shields.io/badge/UCAB-SQA%202--2026-89b4fa?labelColor=181825&style=for-the-badge)](#sistema-auditado)
[![Enfoque](https://img.shields.io/badge/Enfoque-Seguridad-f38ba8?labelColor=181825&style=for-the-badge)](#instrumentos-de-evaluaci%C3%B3n)
[![Norma](https://img.shields.io/badge/ISO%2FIEC-25010%3A2023-cba6f7?labelColor=181825&style=for-the-badge)](https://www.iso.org/standard/78176.html)
[![Norma](https://img.shields.io/badge/ISO%2FIEC%2FIEEE-29148%3A2018-6c71c4?labelColor=181825&style=for-the-badge)](https://www.iso.org/standard/72089.html)
[![Método](https://img.shields.io/badge/M%C3%A9todo-INVEST%20%7C%203C-a6e3a1?labelColor=181825&style=for-the-badge)](#instrumentos-de-evaluaci%C3%B3n)
[![Fase](https://img.shields.io/badge/Fase%201-Revisi%C3%B3n%20documental-f9e2af?labelColor=181825&style=for-the-badge)](#resultados-de-la-revisi%C3%B3n)

</div>

## Sobre el proyecto

Repositorio del equipo de **Aseguramiento de la Calidad del Software (SQA) – Equipo T2**, encargado de auditar el sistema **PuppyHugsApp**.

La auditoría aplica una revisión documental sistemática sobre el **Brief v1.1**, la **ERS v1.0** y el **DAS v1.1** del equipo autor, con la **Seguridad** (ISO/IEC 25010:2023) como característica foco. La evaluación se operacionaliza mediante cinco listas de chequeo (L1 a L5), un registro de hallazgos y un conjunto de métricas de proceso y producto.

> **Curso:** Aseguramiento de la Calidad del Software — UCAB, semestre 2-2026.
> **Profesor:** Ernesto Suárez.

> **Confidencialidad:** el código del equipo autor **no se copia** en este repositorio salvo autorización escrita, conforme al Contrato de Confidencialidad y Uso Ético de Artefactos Técnicos.

## Sistema auditado

| Elemento | Detalle |
|---|---|
| Repositorio del equipo autor | [valen0311/Proyecto-PuppyHugs](https://github.com/valen0311/Proyecto-PuppyHugs) |
| Copia auditada | [puppyhugs-codigo-auditado](https://github.com/equipo-t2-sqa-ucab/puppyhugs-codigo-auditado) |
| Rama auditada | `main` |
| Commit auditado | `4d8fe01` |
| Equipo autor | Jhoselin Bello, Nadibeth Buiz, Naykarid Villegas, Paola Zambrano, Valentina Izquierdo |

## Instrumentos de evaluación

Cada instrumento es una lista de chequeo independiente. El índice de calidad se calcula como *ítems que cumplen / ítems evaluados × 100*; el dictamen es **Aprobado** cuando el índice es ≥ 80 %.

| ID | Instrumento | Objeto evaluado | Base normativa |
|----|-------------|-----------------|----------------|
| **L1** | Historia de usuario (individual) | Las 5 HU del Sprint 1 (ERS v1.0) | 29148:2018, INVEST, 3 C |
| **L2** | Conjunto de historias de usuario | Backlog del Brief y HU del Sprint 1 | 29148:2018 (conjunto) |
| **L3** | ERS funcional y complementaria | ERS v1.0 completo | 29148:2018, 25010:2023 |
| **L4** | RNF: Seguridad | Especificaciones de Seguridad (Brief, ERS, DAS) | 25010:2023 |
| **L5** | Documento de Arquitectura (DAS) | DAS v1.1 y diagramas C4 | 42010:2011, UML 2.5, C4 |

## Resultados de la revisión

Resultados de la **Fase 1 (revisión documental)**. Umbral de aprobación: índice ≥ 80 %.

| Instrumento | Índice | Dictamen |
|-------------|:------:|----------|
| L1 — HU individual (promedio de las 5 HU) | 70,0 % | ❌ No aprobado |
| L2 — Conjunto de HU | 33,3 % | ❌ No aprobado |
| L3 — ERS (funcional y complementaria) | 54,5 % | ❌ No aprobado |
| L4 — RNF Seguridad | 21,4 % | ❌ No aprobado |
| L5 — DAS | 29,4 % | ❌ No aprobado |

> **57 hallazgos** registrados en total, **10 de severidad mayor (4–5)**. El detalle completo, las métricas y el dashboard viven en la matriz SQA y en Looker Studio (ver [Ecosistema](#ecosistema)).

## Equipo T2 y roles

| Rol | Integrante |
|---|---|
| Líder General | Onassis Torrealba |
| Líder Funcional | Javier Otero |
| Líder Tecnológico | Jose Perdomo |
| Líder de Métricas | Azhed Chacour |
| Escriba | Marco Di Mare |

## Ecosistema

| Herramienta | Uso | Enlace |
|---|---|---|
| Google Drive | Artefactos, PAC, contrato e historial de versiones | [entorno-equipo-2-sqa](https://drive.google.com/drive/folders/1_bW5zp-6M-L9gPih5g6_ex_IjLLnKU_C?usp=sharing) |
| Google Sheets | Matriz SQA: listas L1 a L5, hallazgos, cronograma y métricas | [matriz SQA](https://docs.google.com/spreadsheets/d/12cm0lEeZfQ5LBFzquvrwreoLcutK586qWJJLWmyTM2s/edit?usp=sharing) |
| Looker Studio | Dashboard de métricas | [dashboard](https://datastudio.google.com/reporting/761ff3e2-727a-49ab-a4a5-e18ede86e809) |
| Trello | Gestión de tareas por rol | [tablero](https://trello.com/invite/b/6ade6fbb216b2aa568b901f9/ATTI32d2d428b231368c60ec8bdc1565161163898C96/sqa-puppyhugs-equipo-t2) |
| SonarQube Cloud | Análisis estático del código (segundo avance) | [SonarQube](https://sonarcloud.io/project/overview?id=equipo-t2-sqa-ucab_puppyhugs-codigo-auditado) |

## Estructura del repositorio

```
sqa-puppyhugs-t2/
├── docs/          # Documentos de apoyo (enlaces a Drive, plan de pruebas del 2.º avance)
├── inspeccion/    # Instrumento e informe de inspección de código (02/11/2026)
├── pruebas/       # Casos y scripts de prueba de Seguridad (2.º avance)
└── README.md
```

## Registro de hallazgos de código

Los hallazgos de la inspección de código se registran como **Issues** con la plantilla *Hallazgo SQA*, usando las etiquetas de **artefacto**, **severidad** y **rol**.

La severidad sigue la escala del PAC (1 a 5):

| Severidad | Nivel | Rango |
|:---:|---|---|
| 1 – 2 | Menor | Sintáctico / estilo o estándar |
| 3 | Menor | Semántico |
| 4 – 5 | **Mayor** | Semántico de impacto / riesgo |

## Aviso ético

Este repositorio se desarrolla con fines exclusivamente **académicos**. La revisión de los artefactos del equipo autor se realiza bajo autorización y conforme al Contrato de Confidencialidad y Uso Ético de Artefactos Técnicos de la cátedra.
