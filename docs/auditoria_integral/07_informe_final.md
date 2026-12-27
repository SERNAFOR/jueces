# 7. Informe final

Auditoría integral de `jueces`, 2026-12-27, sobre el commit `ffeb9d8`.

## Conclusión

El repositorio partía sano por fuera, con todas sus pruebas en verde, pero algunos jueces no hacían lo que `REGLAS.md` promete. Se encontraron 76 problemas y se corrigieron 65. Ningún repositorio de los 186 comparados pasa de verde a rojo con los cambios.

**Los cambios se publicaron en `v2.0.43`** el mismo día. Los reciben los repositorios que siguen `v2`; los que fijan una versión exacta siguen con la suya.

## Balance

| Concepto | Cantidad |
|---|---|
| Problemas encontrados | 76 |
| Corregidos | 65, de los que 20 avisan sin bloquear |
| Corregidos en parte | 4 |
| Pendientes | 7 |
| Pruebas en la suite | 704 (108 nuevas) |
| Aprobadas, fallidas y omitidas | 704, 0 y 0, en Python 3.12 y en 3.10 |

| Gravedad | Encontrados | Corregidos | En parte | Pendientes |
|---|---|---|---|---|
| Crítica | 0 | 0 | 0 | 0 |
| Alta | 13 | 11 | 1 | 1 |
| Media | 30 | 25 | 2 | 3 |
| Baja | 33 | 29 | 1 | 3 |

## Qué se examinó

- Los 12 jueces, sus módulos comunes y el orquestador, línea por línea.
- El generador de resúmenes, los 4 workflows y la suite de pruebas.
- `README.md`, `CLAUDE.md`, `REGLAS.md`, `DEUDA.md`, `docs/ERS.md` y `docs/VERSIONADO.md`.
- `semilla.lock` y su historial, sólo por sus pruebas y sus citas. Los genera la fábrica y no se editan aquí.

No se examinó la fábrica ni el servidor de IGNUS, que son otros repositorios. GitHub Actions se ejecutó después de la auditoría, al integrar los cambios.

## Qué cambió

| Antes | Ahora |
|---|---|
| Un `.dockerignore` más estricto que lo pedido, un tema oscuro con `var()` o un DSN de ejemplo bloqueaban el despliegue | Pasan |
| Una clave privada cifrada, un CORS abierto con `Middleware(…)` o un `cap_add: [ALL]` salían en verde | Avisan |
| `resumen.yml` podía romper el build de una aplicación si GitHub no daba el token | Avisa y sale 0 |
| Cuatro entradas inesperadas hacían fallar a un juez | Se leen o se anotan |
| A `docs/ERS.md` le faltaban 8 reglas vigentes | Las nombra, y una prueba lo comprueba |

## Problemas nuevos durante la corrección

Dos riesgos se comprobaron y resultaron errores (C16 y A23); se corrigieron. Dos correcciones se probaron y se retiraron porque daban avisos falsos o discutibles (B16 y B22). Un efecto secundario de C8 se detectó y se evitó. El detalle está en [04](04_correcciones_aplicadas.md).

## Lo que permanece

- **B16, alta:** `UI-3` no cruza un token definido en una hoja y usado en otra.
- **B15, alta, en parte:** a `UI-15` le faltan dos formas.
- **20 casos sólo avisan.** Quien no lea los avisos no los verá hasta que exista `v3`.
- **6 repositorios no se compararon** en la calibración conjunta porque no terminaron a tiempo.

Los demás están en [06](06_problemas_pendientes.md), con las decisiones que hacen falta: abrir `v3` y revisar los avisos nuevos de `G8-4`.

## Documentos

1. [Metodología](01_metodologia.md)
2. [Diagnóstico inicial](02_diagnostico_inicial.md)
3. [Plan de correcciones](03_plan_correcciones.md)
4. [Correcciones aplicadas](04_correcciones_aplicadas.md)
5. [Validación y pruebas](05_validacion_y_pruebas.md)
6. [Problemas pendientes](06_problemas_pendientes.md)
