# 1. Metodología

Auditoría del 2026-12-27 sobre el commit `ffeb9d8`. La referencia es el repositorio `analisis_leyes` (`b41586a`), que se leyó y no se modificó.

## Qué hace la referencia

`analisis_leyes` busca citas rotas entre normas chilenas. Funciona en cuatro pasos:

1. Python separa cada norma en artículos (el corpus) y registra cada cita con su posición exacta.
2. Un motor en Lean 4 clasifica el destino de cada cita en ocho estados: indexado, autorreferencia, fuera del catálogo, ambiguo, sin texto, coordenada ausente, coordenada ambigua o derogado.
3. Python asigna una prioridad de lectura y explica el motivo. No decide si hay un problema.
4. Una persona o Claude lee las citas marcadas. Un hallazgo se publica sólo si trae una cita literal que aparece en el texto.

## Qué se adaptó

| Referencia | Aquí |
|---|---|
| Artículo de una ley | Archivo versionado, función, clase, prueba o código de regla |
| Remisión entre normas | Cita entre documentos, comentarios y código |
| Motor en Lean | [`verificar_citas.py`](verificar_citas.py), en Python de biblioteca estándar. Lean no aporta aquí: el destino es una ruta o un nombre que existe o no existe |
| Destino derogado | Cita en una frase que habla del pasado («hasta el…», «se retiró») |
| Evidencia literal obligatoria | Reproducción obligatoria: una entrada mínima ejecutada, con la salida obtenida y la esperada |
| Comparar de menor a mayor jerarquía | Comentario, código, `REGLAS.md`, `docs/ERS.md`, `README.md` y `docs/VERSIONADO.md` |
| Citas descartadas con su razón | Sospechas descartadas con su razón ([02](02_diagnostico_inicial.md)) |

Las citas no bastan para auditar código: no dicen si una regla detecta lo que promete. Por eso se añadieron tres comprobaciones.

1. **Lectura completa con reproducción.** Los 12 jueces y sus módulos se leyeron línea por línea, en tres grupos independientes. Un defecto cuenta como comprobado sólo si se ejecutó.
2. **Ver fallar.** Cada prueba nueva se corrió contra el código original y contra el corregido.
3. **Calibración inversa.** La versión original y la corregida juzgaron los repositorios con git del disco. Es el control que pide el `README.md` antes de cambiar un juez.

## Regla que ordenó las correcciones

`docs/VERSIONADO.md` dice que nada que ponga rojo a un repositorio hoy verde puede salir en `v2.x`. De ahí:

- Un falso rojo, una excepción o un mensaje falso se corrige del todo.
- Un falso verde se corrige como `AVISA`: deja de ser silencioso y no detiene a nadie.
- Lo que sólo se arregla cambiando el veredicto queda pendiente para la próxima mayor ([06](06_problemas_pendientes.md)).

## Gravedad y certeza

| Gravedad | Criterio |
|---|---|
| Crítica | Fuga de datos o caída de la flota ya en curso |
| Alta | El gate aprueba lo que dice bloquear, bloquea algo correcto o rompe un build ajeno |
| Media | Lo mismo en una forma menos frecuente, o un informe que induce a error |
| Baja | Cobertura parcial, mensaje o documento impreciso, código muerto |

Certeza **comprobada** es «se ejecutó y se vio». **Riesgo** es «se deduce del código». Lo que no se comprobó se dice así.

## Qué partes del encargo no aplican

El repositorio no tiene base de datos, ORM, migraciones, frontend, API HTTP propia, contenedores ni variables de entorno propias. Los contratos equivalentes sí se revisaron: las entradas y salidas de `verificar.yml` y `resumen.yml`, el JSON de `correr.py`, el formato de `semilla.lock` y su historial, y la lectura de `.semilla`.

## Repetir la revisión de citas

```bash
python docs/auditoria_integral/verificar_citas.py --csv citas.csv
```

No es un juez y no corre en ningún CI.
