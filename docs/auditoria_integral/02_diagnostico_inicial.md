# 2. Diagnóstico inicial

Estado del commit `ffeb9d8`, el 2026-12-27. Las líneas son de ese commit.

La suite estaba en verde (596 pruebas, 0 omitidas) y ruff, limpio. Aun así se encontraron **76 problemas**: ninguno crítico, 13 altos, 30 medios y 33 bajos. Además quedan 7 riesgos o decisiones que no se cuentan como errores.

Salvo que se diga otra cosa, la certeza es **comprobada**: se ejecutó una entrada mínima y se vio la salida. «Falso verde» es algo malo que salía aprobado. «Falso rojo» es algo correcto que salía bloqueado. La corrección de cada uno está en [04](04_correcciones_aplicadas.md); lo que falta, en [06](06_problemas_pendientes.md).

## G. Motor, workflows y documentos

| Id | Gravedad | Dónde | Problema y evidencia | Consecuencia | Solución |
|---|---|---|---|---|---|
| G1 | Alta | `.github/workflows/resumen.yml:80` | La cabecera promete «nunca rompe el build». El paso corre con `bash -e`, y si GitHub no entrega el token la asignación sale con 1 | El CI de una aplicación se pone rojo por un servicio ajeno | Dar una salida a cada orden que puede fallar |
| G2 | Media | `jueces/comun.py:481-497` | Las anotaciones no escapan `%`, saltos de línea ni comas. `uno\n::error::dos` emitía dos comandos | Un texto del repositorio examinado puede partir la anotación o emitir otra | Escapar como `@actions/core` |
| G3 | Media | `jueces/comun.py`, `correr.py` | Con la salida redirigida en Windows (cp1252), el `≤` de un aviso lanza `UnicodeEncodeError` y el proceso sale con 1 | Se lee como «hay bloqueantes» y no hay informe | Salida tolerante |
| G4 | Baja | `resumen/resumir_repo.py:196` | `git ls-files` sin `-z`: una ruta con tildes sale entre comillas y en octal | El resumen que recibe IGNUS cuenta carpetas que no existen | Usar `-z` |
| G5 | Baja | `resumen/resumir_repo.py:182` | Un juez sin hallazgos se resume como `j05 NO_APLICA: {}` | Se pierde el motivo | Tomarlo de `no_evaluado` o `no_aplica` |
| G6 | Baja | `resumen/resumir_repo.py:226` | El aviso `SALTA` va a la misma salida que el JSON | Se envía a IGNUS un texto que no es JSON | Enviarlo a stderr |
| G7 | Media | `docs/ERS.md` | Faltaban 8 reglas vigentes: `DK-6`, `MAQ-2`, `SEG-1` a `SEG-4`, `SEM-5` y `SQL-1`. Decía «once programas» (son doce) y «sin tag» de cosas publicadas en `v2.0.20` | Los requisitos no describen lo que se ejecuta | Actualizar y comparar con una prueba |
| G8 | Baja | `.github/workflows/autotest.yml:137` | actionlint revisa un reusable de los dos | Un `resumen.yml` inválido sólo se ve al publicarlo | Revisar los dos |
| G9 | Baja | `jueces/correr.py:118` | El resumen dice que `NO_APLICA` no lo declara «nunca el repositorio», y `adopta:` sí lo permite | El informe se contradice con `REGLAS.md` | Nombrar la excepción |
| G10 | Baja | `tests/test_j05_cors.py:5` | Nombra una prueba que no existe con ese nombre | No se encuentra al buscarla | Corregir el nombre |
| G11 | Alta | `jueces/comun.py`, `ignora_env()` | Falso rojo. Un `.dockerignore` con `*` y `!backend/` bloquea `DK-4`, aunque excluye el `.env`. Igual con `.gitignore` y `G8-8` | Un repositorio más estricto que lo pedido no puede desplegar | Reconocer la lista blanca |
| G12 | Media | `jueces/j11_salud.py:134` | Con un byte nulo en un `.py`, Python 3.10 lanza `ValueError` y sólo se captura `SyntaxError`. Los otros tres lectores sí lo contemplan | `j11` revienta y el gate sale con 1 en cualquier modo | Capturar los dos |

## A. Despliegue, identidad, CORS y configuración

| Id | Gravedad | Dónde | Problema y evidencia | Consecuencia | Solución |
|---|---|---|---|---|---|
| A1 | Alta | `j02_identidad.py:91-95` | Falso verde. La forma larga (`published: 8113`), los rangos y el contenedor en variable no se leen. `j17` sí lee la forma larga | Un puerto fijo pasa `G8-2` | Leer todas las formas |
| A2 | Alta | `j05_cors.py:88` | Falso verde. `Middleware(CORSMiddleware, allow_origins=["*"])` sale `NO_APLICA` con «no se registra `CORSMiddleware`» | CORS abierto a cualquiera, con una afirmación falsa | Reconocer `Middleware` |
| A3 | Alta | `j05_cors.py:121-132` | Un archivo con CORS que no se puede leer termina en `NO_APLICA` | Lo no mirado se informa como que no corresponde | Decir que no se pudo leer |
| A4 | Media | `j01_despliegue.py:278` | Falso rojo. Con `build: ./backend`, tener un `.dockerignore` sin `.env` bloquea y no tenerlo sólo avisa | Conviene borrar el archivo | Bloquear sólo con la raíz en el contexto |
| A5 | Media | `j01_despliegue.py:60` | `postgis/postgis` y `docker.io/library/postgres` pasan; `postgrest` y `mongo-express` bloquean | `DK-3` falla en los dos sentidos | Comparar el nombre de la imagen |
| A6 | Media | `j01_despliegue.py:548-555` | Con un compose ilegible y otra cosa que mirar, `j01` sale `OK` | Se aprueba lo que no se miró | Terminar en `SIN_EVALUAR` |
| A7 | Media | `j02_identidad.py:200` | La línea se busca por el número: una URL anterior con el mismo puerto la desvía | El hallazgo apunta mal y el marcador no suprime | Buscar la entrada |
| A8 | Media | `j05_cors.py:146-156` | Falso verde: `"*"` suelto, en una constante, en una lista mezclada, y `allow_origin_regex=".*"` | CORS abierto que pasa `G8-5` | Reconocer esas formas |
| A9 | Media | `j06_config.py:44,152` | `APP_PORT =8125`, con sangría o con comentario detrás, pasa. El `grep` del pipeline no lo lee bien | El despliegue no encuentra el puerto | Exigir la forma que lee el pipeline |
| A10 | Media | `j06_config.py:252,298` | Con `matrix`, lista o `.nvmrc` dice «ningún workflow fija la versión»; `22.11` y `node:22` se dan por distintas | Avisos falsos de `CI-1` | Anotar no evaluado y comparar lo que ambos escriben |
| A11 | Baja | `j06_config.py:275` | No ve `Dockerfile.prod` ni `FROM --platform=…`; `j01` y `j11` sí | «No hay Dockerfile», falso | Misma lectura |
| A12 | Baja | `j08_rsync.py:167-208` | Dice que `data/.env` «llega al servidor»; el rsync excluye `/data/` | Mensaje falso | Decir lo cierto |
| A13 | Baja | `j08_rsync.py:62` | No ve `.env.production.local` | Cobertura parcial de `G8-10` | Ampliar como aviso |
| A14 | Baja | `j08_rsync.py:56` | `EXCLUIDO_ANCLADO` no se usa | Código muerto | Borrarla |
| A15 | Baja | `j08_rsync.py:126` | `**/data/` ignora a cualquier profundidad y pasa | El caso que `G8-8` existe para evitar | Avisar |
| A16 | Baja | `j01_despliegue.py:199,208` | `build:` con `image:` exime del healthcheck; un `deploy:` sin límite exime de `OPS-1` | Avisos que faltan | Mirar el dato que importa |
| A17 | Baja | `j01_despliegue.py:409` | `DK-6` cruza el Dockerfile de una carpeta con el lock de otra y no lee un `pip install` partido en líneas | Avisos falsos y otros que faltan | Atar cada lock a su Dockerfile |
| A18 | Baja | `j01_despliegue.py:66` | `location … { proxy_pass …; }` en una línea no da `NG-1` | Aviso que falta | Leer esa forma |
| A19 | Baja | `j02_identidad.py:94` | El comentario dice que `"8000"` no publica en el host; `comun_seguridad.py:120` dice que publica en un puerto al azar | Dos módulos se contradicen | Corregir el comentario; la regla queda pendiente |
| A20 | Baja | `j02_identidad.py:156` | `ports: 8000` lanza `TypeError` | El juez revienta y el gate sale con 1 | Validar que es una lista |
| A21 | Baja | `comun_yaml.py`, `_escalar` | Una comilla sin cerrar se traga las líneas siguientes sin avisar | Contradice «se lanza en vez de adivinar» | Lanzar `YamlNoSoportado` |
| A22 | Baja | `comun.py`, `ignora_env()` | Acepta `.env` con sangría; `git check-ignore` dice que no lo ignora | Falso verde poco probable | No quitar la sangría |
| A23 | Media | `j05_cors.py:118` | Falso verde. `from … import CORSMiddleware as X` sale `NO_APLICA` con «no se registra `CORSMiddleware`» | El mismo de A2 | Seguir el nombre del `import` |

## B. Secretos, salud, interfaz y construcción

| Id | Gravedad | Dónde | Problema y evidencia | Consecuencia | Solución |
|---|---|---|---|---|---|
| B1 | Alta | `j13_interfaz.py:345` | Falso rojo. Redefinir un token en el tema oscuro con `var()`, `white` u `oklch()` bloquea `UI-3` | Un tema correcto no despliega | Aceptar cualquier valor |
| B2 | Alta | `j13_interfaz.py:514` | Falso rojo. `UI-15` cuenta declaraciones: `.a,.b{transition:none}` «apaga 1 de 2» | Una hoja correcta no despliega | Comparar selectores |
| B3 | Media | `j09_secretos.py:416` | Falso rojo. `user:password@host` en un README bloquea | Se aprende a suprimir | Tratar como ejemplo si los dos son genéricos |
| B4 | Media | `j09_secretos.py:218` | Falso rojo. Una URL y un correo en la misma lista se leen como credencial | Ídem | No cruzar comillas |
| B5 | Media | `j09_secretos.py:61-70` | Falso rojo. `.env.staging.example` bloquea; `j08` lo acepta | Dos jueces en desacuerdo | Usar un patrón |
| B6 | Media | `j11_salud.py:187` | Falso rojo. `location ^~ /health` y `~ ^/health$` no se reconocen | «No hay endpoint», falso | Reconocerlas |
| B7 | Baja | `j11_salud.py:421` | Falso rojo. Un `execute("SELECT…")` en un comentario bloquea | Ídem | Leer el árbol sintáctico |
| B8 | Baja | `j11_salud.py:673` | Falso rojo. La palabra `build:` en un comentario cambia el veredicto | Software de terceros bloqueado | Buscar la clave |
| B9 | Baja | `j13_interfaz.py:474`, `j11_salud.py:652` | El marcador no suprime «ninguna hoja tiene un bloque» ni `DK-5` | La vía documentada no funciona | Consultarlo |
| B10 | Alta | `j09_secretos.py:210,389` | Falso verde. No ve claves privadas cifradas ni PGP (la alternativa `PGP` no casaba nunca), ni en líneas de más de 2048 caracteres | Una clave publicada sale en verde | Reconocerlas |
| B11 | Alta | `j09_secretos.py:236` | Falso verde. El mismo valor que bloquea en `X = "…"` pasa en `X: str = "…"`, `{"x": "…"}` y `getenv("X", "…")` | Ídem | Reconocer esas formas |
| B12 | Alta | `j09_secretos.py:195,295` | Falso verde. Una contraseña con `#` o `!` en `.env.example` pasa | Ídem | Admitir símbolos en un `.env` |
| B13 | Media | `j09_secretos.py:218,230` | Falso verde. `redis://:clave@…` y una clave con `%40` pasan | Ídem | Reconocerlas |
| B14 | Media | `j09_secretos.py:315` | `src/rebuild/` no se escanea por contener `build/`; lo de más de 512 KB se salta sin decirlo | Archivos no mirados que cuentan como limpios | Comparar carpetas y anotar los grandes |
| B15 | Alta | `j13_interfaz.py:501` | Falso verde. Si una hoja tiene `reduce`, las demás no se juzgan | `UI-15` se cumple a medias | Juzgar cada hoja |
| B16 | Alta | `j13_interfaz.py:336` | Falso verde. `UI-3` no cruza un token definido en una hoja y usado en otra | Texto ilegible en tema oscuro | Cruzar hojas |
| B17 | Media | `j13_interfaz.py:133` | `outline: none` sin `;` final pasa | Foco invisible | Aceptar el final de línea |
| B18 | Media | `j11_salud.py:269-302` | Si un Python nombra `/health`, no se juzga el nginx, aunque lleve `auth_basic` | La sonda recibe 401 | Mirar los dos |
| B19 | Media | `j11_salud.py:332` | No ve la autenticación de `router: APIRouter = …` ni la ruta en `path=` | Ídem | Reconocerlas |
| B20 | Media | `j11_salud.py:449-505` | `G8-11` se da por cumplida con pruebas, `pip check` o un `JSONResponse` sin código | Avisos que faltan | Descartarlos |
| B21 | Media | `j14_construccion.py:267-310` | Los `[PENDIENTE]` se buscan sin bloques de código y los campos, en el texto crudo | Un documento sin completar pasa `FAB-8` | Una sola lectura, en paridad con la fábrica |
| B22 | Baja | `j11_salud.py:651` | Un healthcheck a `/` no avisa, aunque `REGLAS.md` dice «si lleva una URL» | Texto y código distintos | Precisar la regla |
| B23 | Baja | `j14_construccion.py:393` | Llama «anterior» a una regla posterior a la siembra | Mensaje falso | Usar `siembra.contexto()` |
| B24 | Baja | `j14_construccion.py:411` | A quien no adopta `semilla` le atribuye una fecha que no corresponde | Mensaje falso | Ídem |
| B25 | Baja | `j11_salud.py:659` | El mensaje nombra otra aplicación y un caso «desde hace días» | Dato ajeno y viejo en el CI de cualquiera | Quitarlo |

## C. Semilla, código y seguridad

| Id | Gravedad | Dónde | Problema y evidencia | Consecuencia | Solución |
|---|---|---|---|---|---|
| C1 | Media | `j17_seguridad.py:230` | Falso rojo. Ancla el servicio en la primera clave con ese nombre, por ejemplo la de `depends_on` | El marcador no suprime | Buscar bajo `services:` |
| C2 | Media | `j16_codigo.py:635` | Falso rojo. `COD-3` juzga lo declarado en `maqueta:` y `ajeno:` | Bloquea lo que `REGLAS.md` exime | Pasar las exclusiones |
| C3 | Media | `j16_codigo.py:138` | Falso verde. No ve `export … from`, `globalThis.fetch` ni los `.mjs` | El dominio depende de la red y pasa | Reconocerlos |
| C4 | Media | `comun_auditoria.py`, `comun_zen.py:61` | Falso verde. `montar_acceso(` o `ruff check` en un comentario cuentan como presentes | Auditoría apagada que pasa `AUD-1` | Quitar comentarios |
| C5 | Media | `comun_zen.py:131-159` | `{"rules": null}` lanza una excepción | Una regla que sólo avisa detiene el gate | Validar el tipo |
| C6 | Media | `j12_semilla.py:795` | Con el índice de git ilegible, avisa «no tiene ninguna tabla propia» | Afirmación falsa | No emitir sin índice |
| C7 | Media | `comun_semilla.py:307` | `fabrica: 30/11/2026` se informa como «sin `fabrica:`» y baja la severidad | Un error de tecleo relaja reglas sin decirlo | Decirlo |
| C8 | Baja | `comun_semilla.py:344` | `ajeno: ./libs/visor` publica una exclusión que no ocurre | Se dice eximido y se bloquea | Normalizar |
| C9 | Baja | `j12_semilla.py:749` | Sin procedencia no se evalúa `MAQ-2`; la tabla del patrón `movil` cuenta como propia | Avisos que faltan | Evaluarla siempre |
| C10 | Baja | `j12_semilla.py:767` | Una ruta que es carpeta lanza `PermissionError` | El juez revienta | Lectura protegida |
| C11 | Baja | `j16_codigo.py:553` | `rechazar-tramite.ts` no se ve como caso de uso | Aviso que falta | Admitir guiones |
| C12 | Baja | `j16_codigo.py:341` | Falso verde. `// "strict": true` cuenta | TypeScript no estricto que pasa | Quitar comentarios |
| C13 | Baja | `j17_seguridad.py`, `_lock` | `SEG-3` ignora el marcador; `SEG-1`, `SEG-2` y `SEG-4` lo aceptan | Vía de supresión desigual | Aceptarlo |
| C14 | Baja | `REGLAS.md`, `comun_semilla.py:57` | `SEG-4` no menciona dos directivas admitidas, `SEG-3` omite `requirements-base.txt` y la nota de `adopta:` omite `j17` | El catálogo no dice lo que hace el código | Completar |
| C15 | Baja | `comun_zen.py`, `comun_seguridad.py` | `ruff format . --check` no se reconoce; `20M` se rechaza con un mensaje que no lo explica; ante `git+https://` dice que falta `git` | Avisos y mensajes erróneos | Corregirlos |
| C16 | Alta | `comun_seguridad.py:89-113` | Falso verde. `cap_add: [ALL]` junto a `cap_drop: [ALL]` pasa `SEG-1`. Medido en Docker: `CapEff` va de `0` a `1ffffffffff` | Un contenedor con todas las capacidades sale como endurecido | Detectar `ALL` en `cap_add` |

## Riesgos y decisiones, no contados como errores

| Id | Qué pasa | Certeza |
|---|---|---|
| R2 | Un método llamado `fetch(` o un parámetro `document` en el dominio bloquea `COD-3` | Comprobada. El estándar de la fábrica lo dice así, literal |
| R3 | `Depends(obtener_sesion)` se lee como autenticación aunque sea la sesión de base de datos | Comprobada. No se sabe si la flota usa ese nombre |
| R4 | `APIRouter(prefix="/api")` con `/health` se acepta como `/health` | Comprobada. Es correcto si el nginx reescribe la ruta |
| R5 | Sólo `.scss` sale `NO_APLICA` con «no tiene interfaz propia» | Comprobada |
| R6 | `light-dark()` se lee como «sin tema oscuro» | Comprobada |
| R7 | `prod.env` no se trata como `.env` | Comprobada. `REGLAS.md` no lo promete |
| R8 | `-rbase.txt`, sin espacio, no se sigue en `SEG-3` | Comprobada. La pieza sellada de la fábrica hace lo mismo |

R1 y R9 empezaron en esta tabla. Al comprobarlos resultaron ser errores: son C16 y A23.

## Descartado

- **66 citas a archivos que no están aquí**: casi todas apuntan a documentos de la fábrica, y el texto lo dice. Las demás son nombres de pruebas de otros repositorios, ejemplos o historia. Sólo G10 era un error.
- **«Cero comprobaciones» con un hallazgo a la vez**: se sospechó de `correr.py`. `j08` sí registra su comprobación.
- **`SQL-1` avisa en una reversión, `j14` no consulta IGNUS y la gracia de una pieza recién sellada no caduca**: límites documentados.
- **`j08` avisa y `j09` permite `web/.env.production`**: diferencia intencional, comentada en el código.
- **`SESSION_SECRET=   # comentario` bloquea**: es correcto, porque Compose toma el comentario como valor.
