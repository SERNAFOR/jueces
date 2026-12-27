# 5. Validación y pruebas

Todo se ejecutó el 2026-12-27, en local. Después, `Autotest` pasó en GitHub Actions sobre el commit `245f4e8` (run 52138159401).

## Resultado

| Comprobación | Antes (`ffeb9d8`) | Después |
|---|---|---|
| Suite, Python 3.12, Windows | 596 pruebas, 0 rojas, 0 omitidas | 704 pruebas, 0 rojas, 0 omitidas |
| Suite, Python 3.10.22, Linux (Docker) | No se midió | 704 pruebas, 0 rojas, 0 omitidas |
| `ruff check` y `ruff format --check` | Limpio | Limpio |
| actionlint 1.7.12, los 4 workflows, con la exclusión que usa el CI | 0 avisos | 0 avisos |
| Este repositorio contra sus jueces, modo bloqueante | Sale 0 | Sale 0, con 1 supresión |

En la última fila, `j01` y `j06` quedan sin evaluar. Es lo normal: aquí no hay compose ni Dockerfile.

No hay pruebas de base de datos, migraciones, frontend ni extremo a extremo, porque el repositorio no tiene esas piezas. Tampoco hay compilación.

## Las pruebas nuevas fallan sin la corrección

Las 108 pruebas nuevas se corrieron contra los jueces originales:

| Resultado con el código original | Pruebas |
|---|---|
| Fallan | 87 |
| Falla sólo en Python 3.10 (`test_un_modulo_con_un_byte_nulo_se_anota_y_no_revienta`) | 1 |
| Pasan: comprueban que lo correcto sigue igual | 20 |

## Calibración inversa

La versión original y la corregida juzgaron los 192 repositorios con git del disco, en modo bloqueante y con un límite de 240 segundos cada uno. **Se compararon 186.** Los otros 6 no terminaron a tiempo; con la versión original tampoco.

| Medida | Antes | Después |
|---|---|---|
| Repositorios que salen 0 | 34 | 35 |
| Pasan de verde a rojo | | **0** |
| Pasan de rojo a verde | | 1 |
| Hallazgos `BLOQUEA` | 1206 | 1192 |
| Hallazgos `AVISA` | 4801 | 4815 |
| Excepciones | 0 | 0 |

- Desaparecen 14 `BLOQUEA` de `G8-4` y 1 `AVISA` de `G8-8`.
- Aparecen 13 `AVISA` de `G8-4` y 2 de `DK-3`. Los de `DK-3` son ciertos. Los de `G8-4` hay que mirarlos a mano.
- Ningún `BLOQUEA` es nuevo.

C16 y A23 se corrigieron después. Por eso `j05` y `j17` se volvieron a comparar solos, en los 192: ningún cambio y ninguna excepción.

Cada grupo de jueces se calibró además por separado durante la corrección, sobre 189 a 191 repositorios, sin ningún `BLOQUEA` nuevo.

La mayoría de los repositorios del disco no usa las formas que ahora se reconocen. La calibración demuestra que nadie se pone rojo; que los avisos nuevos funcionan lo demuestran las pruebas sintéticas.

## Comprobaciones fuera de la suite

| Qué | Resultado |
|---|---|
| `cap_add: [ALL]` con `cap_drop: ALL`, en Docker | `CapEff` pasa de `0000000000000000` a `000001ffffffffff` |
| `verificar_citas.py` | 1164 citas en 77 archivos. Ninguna de las marcadas es un error de este repositorio: 66 apuntan a archivos que no están aquí, casi todos de la fábrica, y 14 a nombres de terceros |

## Fallos durante el trabajo

- Una primera calibración conjunta se detuvo porque un repositorio enorme la bloqueaba. Se repitió con el límite de tiempo.
- actionlint sin la exclusión del CI marca `job_workflow_ref` en `verificar.yml`. Es un caso conocido, y ese archivo no se modificó.
- El ejecutable de actionlint desapareció de la carpeta temporal. No se supo por qué; se extrajo de nuevo y se comprobó su huella.

## Repetir

```bash
python3 -m unittest discover -s tests
python3 -m ruff check --target-version py310 . && python3 -m ruff format --check .
python3 jueces/correr.py --repo . --modo bloqueante --perfil encuadre_operativo
```

Los guiones de calibración no se guardaron en el repositorio: dependen de los clones de un equipo concreto.
