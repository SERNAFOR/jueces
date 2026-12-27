# 6. Problemas pendientes

Quedan 7 problemas sin corregir y 4 corregidos en parte. En casi todos la razón es la misma: la corrección cambia veredictos, y eso exige una mayor nueva o una decisión que no corresponde a esta auditoría.

## Sin corregir

| Id | Gravedad | Qué impide resolverlo | Impacto | Acción propuesta |
|---|---|---|---|---|
| B16 | Alta | El cruce de hojas se probó: 19 avisos, y el revisado era falso. Falta saber qué hojas se cargan juntas | `UI-3` no ve texto ilegible si el token se define en otra hoja | Seguir los `@import` y las hojas que enlaza el HTML, y repetir la calibración |
| A6 | Media | Pasar de `OK` a `SIN_EVALUAR` puede poner rojo un repositorio verde | `j01` aprueba con un compose que no pudo leer; el motivo sólo queda en «no evaluado» | Cambiarlo en `v3` |
| B18 | Media | Juzgar el nginx además del Python puede crear bloqueos nuevos | Un `/health` con `auth_basic` en el nginx no se ve | Añadirlo como aviso, calibrado; bloquear en `v3` |
| B21 | Media | `j14` tiene que leer igual que el `documentos.py` de la fábrica, que es otro repositorio | Un `[PENDIENTE]` dentro de un bloque de código no se cuenta | Corregirlo en los dos a la vez |
| A21 | Baja | Lanzar un error deja en `SIN_EVALUAR` un compose que hoy se lee | Una comilla sin cerrar esconde los servicios siguientes | Cambiarlo en `v3`, con calibración |
| A22 | Baja | Una prueba vigente fija el comportamiento contrario al de git; corregirlo crea bloqueos | Un `.env` con sangría en `.gitignore` se da por ignorado | Cambiar la prueba y el código en `v3` |
| B22 | Baja | Exigir una ruta de salud dio 29 avisos. No está escrito si `/` vale | `REGLAS.md` y el código dicen cosas distintas | Decidir si un healthcheck a `/` es aceptable |

## Corregidos en parte

| Id | Gravedad | Qué falta | Acción propuesta |
|---|---|---|---|
| B15 | Alta | Una hoja que sólo tiene `no-preference`, y un selector universal que no apaga nada | Ampliar la lectura de `UI-15` como aviso |
| B20 | Media | Un `except` que guarda el error y responde 200 más adelante | Requiere seguir el flujo del código; evaluar si compensa |
| C6 | Media | `j12` debería quedar en `SIN_EVALUAR` si el índice de git no se lee | Cambiarlo en `v3` |
| A19 | Baja | Decidir si publicar `"8000"`, que toma un puerto al azar, infringe `G8-2` | Decisión de la fábrica |

## Decisiones que hacen falta

1. **Publicar.** Los cambios no tienen commit, número ni tag. Las aplicaciones siguen usando `v2.0.42`.
2. **Abrir `v3`.** Es la vía para que bloqueen los 20 casos que hoy sólo avisan y para resolver A6, A21, A22 y C6. Antes hay que medir cuántos repositorios quedarían rojos.
3. **Revisar avisos de `G8-4` en otros repositorios.** Lo que `j09` ve ahora por primera vez hay que mirarlo a mano en cada uno. El detalle se entregó a quien encargó la auditoría; este repositorio es público y no lo incluye.

## Riesgos que siguen

Son R2 a R8 de [02](02_diagnostico_inicial.md). El que más conviene resolver es R3: confirmar con la fábrica si `obtener_sesion` es un nombre de autenticación o de base de datos.

Hay además dos límites menores:

- `ignora_env()` no cuenta un `!*` escrito después de un `.env` explícito.
- `j11_salud.py` está cerca de las 800 líneas a partir de las que avisa el estándar de la fábrica.
