# 3. Plan de correcciones

Los identificadores son los de [02](02_diagnostico_inicial.md).

## Causas comunes

Los hallazgos no son independientes. Casi todos salen de cinco causas.

| Causa | Hallazgos | Qué se hizo con la causa |
|---|---|---|
| Se busca con una expresión regular en texto que incluye comentarios | B7, B8, C4, C12, A17 | Quitar comentarios antes de buscar, o leer el árbol sintáctico |
| Se reconoce una sola forma de escribir algo que tiene varias equivalentes | A1, A2, A5, A8, A23, C16, B1, B6, B10 a B13, C3, C11 | Reconocer las formas equivalentes; las nuevas avisan |
| La línea de un hallazgo se busca por texto y no por estructura, y el marcador de supresión no la encuentra | A7, B9, C1, C13 | Buscar dentro del bloque que corresponde |
| Un valor inesperado del repositorio examinado llega sin validar | G2, G3, G12, A20, C5, C10 | Validar el tipo o escapar el valor |
| Un documento repite un dato y ninguna prueba los compara | G7, C14 | Actualizar y añadir la prueba que los compara |

## Orden

1. **Lo que daña a terceros sin que hayan hecho nada:** el build que se rompe (G1) y los falsos rojos (G11, A4, A5, B1 a B9, C1, C2).
2. **Lo que tumba el gate:** excepciones y consola (G3, G12, A20, C5, C10).
3. **Los falsos verdes, como aviso:** A1 a A3, A5, A8, A9, A13, A15, A23, B10 a B14, B17, B19, C3, C4, C12, C16.
4. **Mensajes, supresiones y cobertura.**
5. **Catálogo, requisitos y pruebas de coherencia,** al final, cuando el código ya no cambia.

## Dependencias entre problemas

- G11 (`ignora_env`) lo usan `j01` y `j08`: se corrige en `comun.py` una sola vez.
- C8 normaliza `ajeno:`, y eso podía esconder el `tsconfig` del frontend y crear un `BLOQUEA` nuevo. Por eso `strict` se busca en el índice entero.
- C2 y C8 cambian qué archivos mide `j16`: se corrigen juntos.
- `REGLAS.md` depende de todos los jueces y `docs/ERS.md` depende de `REGLAS.md`.

## Efectos secundarios vigilados

| Riesgo | Control |
|---|---|
| Un repositorio hoy verde pasa a rojo | Calibración inversa de la versión original contra la corregida |
| Avisos nuevos que resulten falsos | Mirar los avisos que aparecen en esa calibración |
| Un marcador de supresión puesto donde el juez señalaba antes deja de valer | A7 y C1 aceptan también la línea anterior |
| Un falso rojo corregido abre un falso verde | Pruebas de guarda: lo que bloqueaba con razón sigue bloqueando |

## Cómo se valida cada corrección

1. Prueba nueva, roja con el código original y verde con el corregido.
2. Archivo de pruebas del juez completo.
3. Suite completa en Python 3.12 (Windows) y 3.10 (Linux), ruff y actionlint.
4. Calibración inversa del conjunto y de este repositorio contra sí mismo.
