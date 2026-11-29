# Misión: Investigar el registro roto en producción (sonda QA 0/8)

- **ID:** 2026-11-29-registro-roto-qa (misión 30)
- **Estado:** en-curso
- **Rama:** `fix/sonda-qa-registro`, desde `origin/main` = `60c91bb`
- **Repo:** CoreX-SF

## Objetivo

Encontrar por qué la sonda QA da 0/8 desde la última verde (`24905ea`, 25 nov), arreglar la causa
y dejar una corrida QA completa en verde contra main, con `qa/ultima-verde.json` apuntándola.

## Criterios de aceptación ejecutables

| # | Criterio | Comando / artefacto | Resultado esperado |
|---|----------|---------------------|--------------------|
| 1 | Causa raíz con evidencia (qué falla, dónde, desde cuándo) | captura del fallo + `resultado.json` de cada corrida + `git log` | causa nombrada y primer commit rojo identificado |
| 2 | Descartar o confirmar la sonda | `cd qa && node run.mjs --regresion` contra main | el fallo se explica por la sonda o por la app |
| 3 | Arreglo en su rama, sin tocar nada fuera del registro o la sonda | `git diff --stat origin/main` | solo `qa/` y `misiones/` (o el camino del registro) |
| 4 | Corrida QA completa en verde | `qa/corridas/<fecha>/reporte.md` | 8/8 PASA, limpieza hecha |
| 5 | Puntero actualizado | `qa/ultima-verde.json` | apunta a la corrida del criterio 4 |
| 6 | Puerta compartida | `python scripts/verify.py` | `verify: OK` |
