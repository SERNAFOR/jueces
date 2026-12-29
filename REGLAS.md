# Reglas: qué comprueba cada código y qué documento lo respalda

Este archivo es el **contrato de trazabilidad** de los jueces: cada código que
un juez emite tiene que aparecer aquí con el documento que lo sostiene, y cada
código listado aquí tiene que emitirlo algún juez. Lo verifica
`tests/test_reglas_citadas.py`, y falla en las dos direcciones.

**Por qué existe.** La versión anterior de estos jueces citaba códigos `D-NN` de
un `DECRETOS.md` que sólo existe en `borradores/` de la fábrica —cuarentena, no
vinculante—: el archivo estaba, su autoridad no. Una regla que bloquea un
despliegue citando un documento inexistente no se puede discutir, ni corregir,
ni derogar: solo se puede suprimir. Un código que no puede nombrar su fuente es
una regla que alguien se inventó, y este archivo es lo que lo hace visible.

## Documentos fuente

| Prefijo | Documento | Dónde vive |
|---|---|---|
| `G8-N` | Guía 8 — checklist pre-deploy, punto N | `referencia/guia-8-prompt-checklist-pre-deploy.md` |
| `DK-N` | `DOCKER.md` — arquitectura de contenedores | `referencia/DOCKER.md` |
| `SEM-N` | La semilla: qué es común a toda la flota y no se edita por aplicación, y el contrato que declaran sus piezas | `semilla/README.md`, `semilla.lock` y, para lo que no es una pieza, el contrato del esqueleto (`semilla/ESQUELETO/AGENTS.md`, que su `CLAUDE.md` importa; en lo sembrado antes del 2026-11-21, `CLAUDE.md`) |
| `UI-N` | El estándar de interfaz: color derivado de los banners medidos, escalas, estados y accesibilidad | `identidad/ESTANDAR_UI.md` |
| `COD-N` | El estándar de código: TypeScript, arquitectura hexagonal y tamaño de archivo (regla 9 de `AGENTS.md`, decisión de Luis Monsalve del 2026-10-24) | `docs/ESTANDAR_CODIGO.md` y `FILOSOFIA.md`, §4 y §6 |
| `FAB-N` | `AGENTS.md`, sección 3, regla N: las herramientas de la fábrica (n8n, Neo4j, el MCP de metodologías) construyen la aplicación y no son parte de ella; la regla 8 la decidió Luis Monsalve el 2026-10-19 y su mitad «construir con ellas», el 2026-10-20 | `AGENTS.md` y `prompts/05-consultar-la-fabrica.md` |
| `AUD-N` | La auditoría siempre: en toda aplicación de la fábrica queda registro de quién entró y cuándo fue su último ingreso (decidido el 2026-11-21) | `docs/decisiones/2026-11-auditoria-siempre.md` |
| `MAQ-N` | La maqueta que validó el cliente manda sobre el estándar visual y no se edita (enmienda del 2026-11-12) | `identidad/ESTANDAR_UI.md`, §1-bis, y `prompts/06-portar-una-maqueta.md` |
| `SQL-N` | El contrato del motor de migraciones de la semilla: un `db/*.sql` aplicado se identifica por su huella y no se edita; un cambio de esquema va en un archivo nuevo (incidente del 2026-12-02 al 2026-12-06, ocho apps caídas por un comentario) | `semilla/ESQUELETO/backend/app/adaptadores/salida/postgres/migraciones.py` (`EsquemaDivergente`) y las piezas `semilla/CONGELADO/db/0000_*.sql` |
| `SEG-N` | El estándar de seguridad del molde: cada regla atada al hallazgo de la auditoría de seguridad de la semilla del 2026-11-29 que la originó (decisión de Luis Monsalve de ese día: la regresión se impide «con estándar, pruebas y un juez nuevo») | `docs/ESTANDAR_SEGURIDAD.md`, §SEG-N |
| otros | **sin fuente escrita todavía** | ver la columna «fuente» |

Todos viven en `SERNAFOR/master_produccion`, que es privado; el `semilla.lock` viaja además
aquí. Este repositorio es público y por eso los **cita**, no los copia.

> **Corregido el 2026-11-25.** Esta tabla declaraba un prefijo `H-N` («Hallazgo N del
> estado real del servidor», `referencia/00-HALLAZGOS-Y-ESTADO-REAL.md`) que ninguna regla
> usa ni ha usado, y no declaraba `AUD-N` ni `MAQ-N`: sus reglas caían en la fila «otros:
> sin fuente escrita todavía» mientras `AUD-1` bloquea con una fuente escrita en su propia
> fila. Y decía «los dos primeros documentos son privados»: lo son todos. Ninguna prueba lo
> veía. Desde ese día `tests/test_coherencia_documentos.py` exige que los prefijos de esta
> tabla y los de «Reglas vigentes» sean los mismos.

## Reglas vigentes

| Código | Juez | Qué comprueba | Fuente | Severidad |
|---|---|---|---|---|
| `G8-1` | `j02` | el nombre del repositorio está en minúsculas y dentro de `[a-z0-9_-]`. **El nombre es el del remoto `origin`** —el que usa el despliegue, `github.event.repository.name`—; sin remoto, el de la carpeta. Hasta el 2026-11-22 era siempre la carpeta, y un clon local con otro nombre salía bloqueado sin nada que arreglar | Guía 8, punto 1 | BLOQUEA |
| `G8-2` | `j02` | el compose publica por `${APP_PORT}` y no cablea un número. **La unicidad en la VM no se puede comprobar desde un repositorio: se reporta como no evaluada**. Desde el 2026-12-27 lee también la sintaxis larga (`published:`), los rangos y el contenedor en una variable, y ahí sólo AVISA. Se suprime en la línea de la entrada, también si publica por otra variable | Guía 8, punto 2 | BLOQUEA / AVISA |
| `G8-3` | `j06` | `.env.example` existe y declara las seis variables base; `APP_PORT` sin comillas; `DATABASE_URL` única prohibida. `APP_PORT` con sangría, con un espacio antes del `=` o con un comentario detrás del valor AVISA (2026-12-27): el `grep '^APP_PORT='` del pipeline no lo lee bien | Guía 8, punto 3 | BLOQUEA / AVISA |
| `G8-4` | `j09` | secretos reales en el árbol versionado: `.env` commiteado (los `.env.<modo>` de Vite bajo `frontend/`, `web/` o `client/` se permiten, y desde el 2026-11-21 sólo con el sufijo de modo: `frontend/.env` a secas bloquea), claves privadas, credenciales en un DSN, valores con pinta de generados. `*_ACCESS_KEY` es un **identificador** (el usuario de S3/MinIO; la contraseña es `*_SECRET_KEY`): sólo bloquea si su valor parece generado (2026-10-25). Las líneas comentadas se escanean igual: un secreto comentado está igual de publicado. **El `.gitignore` no lo mira este código desde el 2026-11-21**: `j09` avisaba con `G8-4` de lo mismo que `G8-8` ya cuenta. Los modos de Vite son `development`, `production` y `test`. Desde el 2026-12-27 **avisa** (no bloquea, `docs/VERSIONADO.md`) de lo que antes no veía: claves privadas cifradas o PGP, y en líneas de más de 2048 caracteres; `X: str = "…"`, claves entre comillas y `getenv("X", "…")` con valor generado; contraseñas con símbolos en un `.env*`; DSN sin usuario o con `%XX`; y carpetas que sólo terminan en `build` o `dist`. Los `.env.<algo>.example` (`sample`, `template`, `dist`) se permiten y se escanean. Lo de más de 512 KB se anota no evaluado | Guía 8, punto 4 | BLOQUEA / AVISA |
| `G8-5` | `j05` | CORS por dominio: ni `*` ni una IP; y `CORS_ORIGINS` no puede ser una variable inerte que el middleware ignora. Desde el 2026-12-27 AVISA, sin bloquear, cuando el `*` o la IP están en `Middleware(CORSMiddleware, …)`, un `CORSMiddleware` importado con otro nombre, una cadena suelta, un conjunto, una lista mezclada o una constante del módulo; cuando `allow_origin_regex` acepta cualquier origen; y cuando el único archivo que nombra `CORSMiddleware` no se puede leer | Guía 8, punto 5 | BLOQUEA / AVISA |
| `G8-6` | `j06` | `SESSION_` y `SESION_` conviviendo: con una sola S la cookie viaja sin `Secure` y la app arranca igual | **Derivada** de la Guía 8, punto 6. El punto 6 habla de `APP_ENV` y de no poner `SESSION_HTTPS_ONLY=true` sobre HTTP plano; **no menciona la grafía**. Lo que se extrapola es su mecanismo: una bandera de seguridad que se descarta en silencio | BLOQUEA |
| `G8-7` | `j01` | estructura del compose: sin `version:`, al menos un servicio, **un solo** `ports:`, healthcheck y `restart:` | Guía 8, punto 7 | BLOQUEA / AVISA |
| `G8-8` | `j08` | `.gitignore` existe, ignora `.env`, y sus rutas van **ancladas**: `data/` sin barra inicial ignora cualquier `data` a cualquier profundidad. Además, un `.env` ya versionado no lo salva el `.gitignore`. Qué línea ignora `.env` lo decide `ignora_env()` de `comun.py`, el mismo que lee el `.dockerignore` de `DK-4`: `.env`, `/.env`, `**/.env` y sus variantes con `*` (no `.env.*`), con la última negación `!` mandando. Sin `.gitignore` en un repositorio sin compose, sólo AVISA. `**/data/` hace lo mismo y AVISA (2026-12-27). Un `.env` versionado bajo el `data/` de la raíz también es de este código: el rsync no lo lleva, pero está en git. La lista blanca (`*` y debajo `!backend/`) también deja fuera el `.env` (2026-12-27) | Guía 8, punto 8 | BLOQUEA / AVISA |
| `G8-9` | `j11` | `GET /health` existe —en el backend Python o, desde el 2026-10-25, en un `location /health` del nginx **interno** (no el vhost del host)—, sin autenticación, sin redirección, y con `text()` si usa SQLAlchemy 2.x. Sin compose en la raíz no se exige: se anota no evaluado, como en `j01` y `j06`. El «no se encontró» es del repositorio y se suprime con el marcador en el compose. También `location ^~ /health` y `location ~ ^/health$`. Un router anotado (`router: APIRouter = …`) con autenticación, o lo hallado en `@router.get(path="/health")`, **avisa** (2026-12-27) | Guía 8, punto 9 | BLOQUEA / AVISA |
| `G8-10` | `j08` | qué llega al servidor con el `rsync` anclado: un `.env` en un subdirectorio **sí** viaja; lo versionado bajo el `data/` de la raíz **nunca** llega. Desde el 2026-12-27, un `.env` bajo el `data/` de la raíz es de `G8-8` y no de aquí, y las variantes con varios sufijos (`.env.production.local`) AVISAN | Guía 8, punto 10 | BLOQUEA / AVISA |
| `G8-11` | `j11` | un fallo de datos no se disfraza de aplicación sana. Un `JSONResponse` sin `status_code` cuenta como 200; `pip` en el Dockerfile y las pruebas no son válvula (2026-12-27) | Guía 8, punto 11 | AVISA (ver nota) |
| `SEM-1` | `j12` | un archivo declarado congelado por `semilla.lock` está editado en una aplicación que **declara** haberse sembrado (`.semilla` en la raíz, con `adopta:` incluyendo `semilla` o sin esa clave). **Atrasada no es editada:** si el archivo coincide con una huella de `semilla.lock.historial` (cualquier lock publicado antes del vigente), está *atrasado*: AVISA siempre, sin plazo, con `sembrar.py --actualizar` de arreglo | `semilla/README.md`: `CONGELADO/` es lo que la aplicación **no** edita. Lo atrasado: `FILOSOFIA.md`, §3, de `coipo_master_produccion` («una pieza congelada de una versión anterior no es una pieza editada») y la decisión de Luis Monsalve del 2026-10-24, que reemplaza la ventana de D2 | BLOQUEA / AVISA (ver nota) |
| `SEM-2` | `j12` | en `backend/paquetes-sistema.txt` —la lista apt que el `backend/Dockerfile` sellado instala desde el 2026-11-20— una línea con paquete no lleva motivo (`# …` de 12 caracteres o más), o el paquete es para compilar (`gcc`, `g++`, `make`, `build-essential`, `*-dev`) | `docs/APRENDIZAJES-DE-ALINEACION.md` §13 de `coipo_master_produccion` (el caso `coipo_informe_sapif`, rasterio → libexpat1) y el comentario del propio archivo en `semilla/ESQUELETO/backend/`. **Por qué AVISA**: es una regla nueva y `FILOSOFIA.md` §4 de `coipo_master_produccion` dice que las reglas miran hacia adelante; todavía no tiene fecha desde la que bloquee | AVISA |
| `AUD-1` | `j12` | la auditoría está siempre, con el último ingreso de cada persona: en lo que adopta `semilla` y tiene `backend/app/`, están las cuatro piezas selladas de la auditoría (`middleware_acceso.py`, `rutas/autenticacion.py`, `postgres/auditor.py`, `postgres/registro_de_accesos.py`), `composicion/acceso.py`, `main.py` llama a `montar_acceso(`, la ruta de actividad sirve `ultimos-ingresos` y, con frontend, están `vistas/Actividad.tsx` y `vistas/UltimosIngresos.tsx`. **Mira la forma**; que se escriban filas lo prueban los contratos sellados de la aplicación. BLOQUEA en lo sembrado desde el 2026-11-22; AVISA en lo anterior (lo mira `comun_auditoria.py`, lo emite `j12`). Si `montar_acceso(` o `ultimos-ingresos` sólo aparecen en un comentario o un docstring, AVISA con cualquier fecha (desde el 2026-12-27) | `docs/decisiones/2026-11-auditoria-siempre.md` de coipo_master_produccion (pedido de los superiores de Luis Monsalve, decidido el 2026-11-21); la vigencia, `FILOSOFIA.md` §4 | BLOQUEA / AVISA (según la fecha de siembra) |
| `SEM-3` | `j12` | en una aplicación que adopta `semilla` y tiene backend (`backend/app/`), falta una pieza sellada de `backend/tests/` —las pruebas de contrato y de arquitectura y su arnés—: borrarla no rompe nada, la calla, y el gate seguía en verde. Una por pieza ausente; o se borró, o la semilla la trajo después de la siembra (`sembrar.py --actualizar` la trae). Se suprime en `.semilla` con el marcador y la ruta de la pieza en la misma línea. Desde el 2026-11-21 | `semilla/README.md` de `coipo_master_produccion`: `CONGELADO/` —«los tests de contrato»— es lo que la aplicación **no** edita, y `tests/contrato/test_todo_importa.py` «es una pieza sellada y por tanto corre en cada aplicación» | AVISA |
| `SEM-4` | `j11` | el cuerpo de `/health` lleva la clave `app`: en el módulo del handler hay un `"app"` en un dict, un `app=` en una llamada, un `x["app"] =` o un campo `app` de un modelo; en el nginx interno, el `return` de `location /health` lo lleva. Se mira el módulo entero porque la semilla arma el cuerpo con `**_identidad()`. Corre en toda aplicación, sembrada o no. Desde el 2026-11-21 | `semilla/ESQUELETO/AGENTS.md` §4 de `coipo_master_produccion` («`APP_NOMBRE` es un literal versionado y sale en `/health`. Es lo único que delata una colisión de `APP_PORT`») y la regla 4 de `backend/app/adaptadores/entrada/http/rutas/salud.py` de la semilla (hasta el 2026-11-25 esta celda la llamaba «pieza sellada»: no figura en `semilla.lock` ni en su historial). El riesgo que cierra es el de la Guía 8, punto 2 | AVISA |
| `SEM-5` | `j12` | no hay `.semilla` en la raíz, pero al menos 5 piezas de `semilla.lock` están en el repositorio byte a byte (su huella vigente o una de `semilla.lock.historial`): se sembró y perdió el marcador, y sin él `j12`, `j13`, `j14`, `j16` y `j17` salen N/A en silencio. Un archivo que solo se llama igual no cuenta: se compara el contenido. Umbral medido el 2026-12-06 sobre 120 repositorios del disco: los 85 sin marcador, 0 coincidencias; los 34 con marcador, de 15 a 90. Desde el 2026-12-06 | `semilla/README.md` de `coipo_master_produccion` (`sembrar.py` escribe `.semilla`; las piezas de `CONGELADO/` son las del lock) y la lección «un fallo silencioso vale por diez ruidosos» de COIPO_ERRORES. **Por qué AVISA**: es una regla nueva y no debe poner rojo a nadie que hoy esté verde (`docs/VERSIONADO.md`) | AVISA |
| `DK-6` | `j01` | todo paquete que pide un `requirements.txt` (siguiendo sus `-r` relativos; nombres comparados según PEP 503) está fijado con `==` en el `requirements.lock` de la misma carpeta. Sólo se juzga si algún Dockerfile versionado instala ese lock (`pip install … requirements.lock`): `coipo_boton_rojo` lo copia pero instala otro archivo. No se atan al lock las líneas con marcador de entorno (`; sys_platform == …`), las URL ni los `-e`, y lo omitido queda escrito en lo comprobado. Desde el 2026-12-06. Un lock cuya carpeta tiene su propio Dockerfile sólo se juzga si lo instala ese Dockerfile u otro que nombre su ruta; las líneas partidas con `\` se unen y las comentadas no cuentan (2026-12-27) | El `backend/Dockerfile` de la semilla (`pip install --require-hashes -r requirements.lock` y después `--no-index -r requirements.txt`) y el incidente del 2026-12-03 al 2026-12-06: `coipo_app`, `coipo_silvicultura` y `coipo_curso_gobernanza` no construían la imagen porque a su lock le faltaban `boto3`, `numpy`, `google-auth`… (bitácora `migracion_sernafor/bitacora_neo4j_n8n.md`). Calibrada ese día sobre 110 repositorios del disco: 0 avisos en su estado actual, y avisa en los dos estados rotos reales (`coipo_app@4109168`, `coipo_silvicultura@c5903df`). **Por qué AVISA**: regla nueva (`docs/VERSIONADO.md`) | AVISA |
| `SQL-1` | `j01` | un `db/*.sql` (sólo la raíz de `db/`, la que aplica el motor de migraciones) que ya existía en el commit anterior (`HEAD~1`) o en `HEAD` no cambia, ni en un comentario; el fin de línea no cuenta, igual que en la huella del motor. **Juzga el cambio, no lo heredado**: un archivo editado hace meses no se reabre. Sin commit anterior —primer commit o clon de profundidad 1— no compara lo ya confirmado y lo escribe en lo comprobado; por eso `verificar.yml` baja el repositorio con `fetch-depth: 2` desde el 2026-12-06. **Límite**: con un commit de historia no distingue una edición de la reversión que la arregla, y la reversión también avisa. Desde el 2026-12-06 | El motor de migraciones de la semilla (`migraciones.py`: un `.sql` aplicado con otra huella aborta con `EsquemaDivergente` y `/health` da 503 `esquema_no_aplicado`) y el incidente del 2026-12-02: un reemplazo de IP en toda la flota editó comentarios de `db/0000_*.sql` y ocho apps quedaron caídas hasta el 2026-12-06. Medido ese día sobre 110 repositorios: avisa en los 8 arreglados (la reversión) y en 10 más cuyo último commit es ese reemplazo y que se caerán en su próximo despliegue. **Por qué AVISA**: regla nueva, y la reversión legítima también avisa | AVISA |
| `MAQ-1` | `j12` | en una aplicación sembrada desde una maqueta (`maqueta:` en `.semilla`), un archivo de `frontend/src/maqueta/` no coincide con su sha256 de `maqueta/PROCEDENCIA.md`, o falta, o falta la procedencia: alguien editó la cara que validó el cliente. Con `maqueta:`, además, `j13` sale `NO_APLICA` **sin** contar supresión y `j16` no mide `maqueta/` ni `frontend/src/maqueta/` | `identidad/ESTANDAR_UI.md` §1-bis de `coipo_master_produccion` (enmienda del 2026-11-12, decisión de Luis Monsalve: una maqueta validada por el cliente manda sobre el estándar visual) y `prompts/06-portar-una-maqueta.md` («el CSS de la maqueta no se edita»). **Por qué AVISA**: regla nueva, `FILOSOFIA.md` §4 de la fábrica (las reglas miran hacia adelante), y sin calibrar todavía sobre una aplicación real | AVISA |
| `MAQ-2` | `j12` | en una aplicación sembrada desde una maqueta (`maqueta:` en `.semilla`), ningún `db/*.sql` propio (fuera de los `0000_*` de la semilla y de los `NNNN_movil*.sql` del patrón `movil`) trae un `CREATE TABLE`, sin contar comentarios: la aplicación tiene la cara y los roles y nada del negocio que la maqueta muestra. Con el índice de git ilegible no se emite: va a «no evaluado» (2026-12-27) | incidente del 2026-12-14 (una aplicación sembrada con `--maqueta` nació sin negocio y los doce jueces salieron en verde o NO_APLICA) y `prompts/06-portar-una-maqueta.md` de la fábrica. **Por qué AVISA**: recién sembrada, una aplicación está así y es lo correcto; decisión de Luis Monsalve del 2026-12-14 («aviso primero») | AVISA |
| `UI-3` | `j13` | un token de color que se usa como texto, borde o anillo de foco está redefinido en el tema oscuro, **en los repositorios que declaran seguir el estándar** (`.semilla` en la raíz, con `adopta:` incluyendo `interfaz` o sin esa clave). **Sin ningún bloque de tema oscuro** (`[data-theme=oscuro]`, `[data-theme=dark]` ni `prefers-color-scheme: dark`) también es UI-3, con los tokens que se quedan claros: hasta el 2026-11-21 se anotaba «no evaluado» y el juez salía OK. Ese caso **bloquea sólo en lo sembrado desde el 2026-11-22** (`fabrica:` en esa fecha o después, y `adopta:` con `interfaz`) y **avisa** en lo anterior o sin `fabrica:`: con BLOQUEA para todos, un repositorio verde pasaba a rojo, y eso es mayor nueva (`docs/VERSIONADO.md`). **`[data-theme=dark]` cuenta desde el 2026-11-25**: hasta entonces sólo `oscuro`, y un tema oscuro correcto escrito con `dark` salía como «sin tema» (falso positivo, el visor de `coipo_gestionypresupuesto`). Una hoja cuyo tema oscuro sólo se ve gracias a `dark` y deja tokens sin redefinir **avisa**, y bloquea sólo en lo sembrado desde el 2026-11-26 (`VIGENCIA_DARK`): antes avisaba como «sin tema», y bloquearla ahora cambiaría el veredicto de algo que ya existe. En el tema oscuro vale cualquier valor (`var()`, un nombre, `oklch()`; 2026-12-27). Se juzga por hoja: un token usado sólo en otra hoja no se ve | `identidad/ESTANDAR_UI.md`, UI-3 («se redefine en los dos temas»); la vigencia, `FILOSOFIA.md` §4 de coipo_master_produccion | BLOQUEA (sin tema oscuro: BLOQUEA / AVISA según la fecha de siembra) |
| `UI-9` | `j13` | un `outline:0` va acompañado de un `:focus-visible` que lo sustituya (sin leer comentarios CSS), **en los repositorios que declaran seguir el estándar** (`.semilla` en la raíz, con `adopta:` incluyendo `interfaz` o sin esa clave). **Se llamó `UI-10` hasta el 2026-10-25** (ver la nota de abajo). `outline: none` sin `;` final **avisa** (2026-12-27) | `identidad/ESTANDAR_UI.md`, UI-9: «un componente sin `:focus-visible` no es navegable con teclado». La severidad la fija la tabla §6 del estándar, corregida por su enmienda del 2026-10-25 (Luis Monsalve): UI-9 «AVISA; **BLOQUEA** un `outline:0` sin `:focus-visible` que lo sustituya (lo que comprueba `j13`)», porque un contorno quitado sin sustituto deja el anillo de foco en 0:1, por debajo del 3:1 de UI-10. (Hasta el 2026-11-21 esta celda decía que la tabla §6 estaba pendiente de corregir: ya lo estaba) | BLOQUEA / AVISA |
| `UI-15` | `j13` | el bloque `prefers-reduced-motion` apaga todo el movimiento, no una parte. Cuentan **todos** los bloques `reduce` del archivo, no el primero, y un `no-preference` —que enciende movimiento, no lo apaga— no cuenta como bloque (desde el 2026-11-22: antes uno anidado tapaba al universal), **en los repositorios que declaran seguir el estándar** (`.semilla` en la raíz, con `adopta:` incluyendo `interfaz` o sin esa clave). Se compara por selector y familia, no por número de declaraciones; una hoja con movimiento y sin bloque `reduce`, si ninguna otra la cubre, **avisa** (2026-12-27) | `identidad/ESTANDAR_UI.md`, UI-15 | BLOQUEA / AVISA |
| `COD-1` | `j16` | ningún archivo de código versionado pasa de 1000 líneas (sobre 800, aviso). Severidad **por fecha de siembra**: BLOQUEA si `fabrica:` de `.semilla` es del 2026-10-24 o posterior **y adopta `semilla`**, AVISA si es anterior, si falta o si sólo adopta otro estándar; sin `.semilla`, NO_APLICA. **No se mide** (ni COD-2, ni COD-4, ni el COD-3 de los servicios hermanos): lo que `.semilla` declara `ajeno: <carpeta>/, …` —cada carpeta, una supresión publicada— ni, con `maqueta:`, `maqueta/` y `frontend/src/maqueta/` —sin supresión: es la maqueta validada (2026-11-12)— | `docs/ESTANDAR_CODIGO.md`, COD-1 | BLOQUEA / AVISA |
| `COD-2` | `j16` | el frontend es TypeScript estricto: nada de `.js`/`.jsx` en `frontend/src/` y un `frontend/tsconfig*.json` con `"strict": true`. Misma severidad por fecha. Un `"strict": true` que sólo está en un comentario AVISA con cualquier fecha (desde el 2026-12-27) | `docs/ESTANDAR_CODIGO.md`, COD-2 | BLOQUEA / AVISA |
| `COD-3` | `j16` | el dominio (`frontend/src/dominio/`, `backend/app/dominio/` y, desde el 2026-10-25, la carpeta `dominio/` de cualquier servicio hermano, como `collector/`) no importa interfaz, adaptadores, red, base de datos ni el sistema (`os` en Python; `fs`, `http`, `pg`, `process.env`... en Node), y en lo nuevo `frontend/src/dominio/` existe. Misma severidad por fecha. Reexportar una capa de afuera (`export … from`), llegar a la red por `globalThis` y los `.mjs`/`.cjs` de `frontend/src/dominio/` AVISAN con cualquier fecha (desde el 2026-12-27) | `docs/ESTANDAR_CODIGO.md`, COD-3; `os` y los imports relativos, de la lista del dominio de `backend/tests/arquitectura/test_capas.py`, pieza CONGELADA de la semilla | BLOQUEA / AVISA |
| `COD-4` | `j16` | cada caso de uso (`app/aplicacion/casos/*.py` del backend, `frontend/src/aplicacion/*.ts` fuera de `puertos/`) es nombrado, con límites de palabra, por al menos una prueba versionada (`tests/**.py`, `*.test.ts(x)`, `*.spec.ts(x)`). **Sólo que exista**: si la prueba es buena no lo ve un juez. Mismo alcance que COD-1..3 (sin `.semilla`, NO_APLICA). Desde el 2026-11-14 | `docs/ESTANDAR_CODIGO.md`, COD-4 («un caso de uso se prueba con dobles de sus puertos») | AVISA |
| `COD-5` | `j16` | el Zen de Python con chequeos: con backend en Python, hay `backend/ruff.toml` y un workflow corre `ruff check` y `ruff format --check`; con `frontend/package.json`, `frontend/.oxlintrc.json` tiene en `error` `no-empty`, `eqeqeq`, `no-nested-ternary`, `prefer-const` y `no-var`, y `max-depth` ≤ 4, `max-params` ≤ 5 y `complexity` ≤ 10 (con o sin prefijo `eslint/`), y un workflow corre `npm run lint`. **No ejecuta ruff ni oxlint**: mira que la aplicación los tenga y los corra; lo que encuentran lo dice su propio CI. Mismo alcance que COD-1..4. Desde el 2026-11-21 (lo mira `comun_zen.py`; lo emite `j16`). Un paso comentado no cuenta (2026-12-27) | `docs/ESTANDAR_CODIGO.md`, COD-5 de coipo_master_produccion (decisión de Luis Monsalve del 2026-11-21: «principios con chequeos») | AVISA |
| `FAB-8` | `j14` | `docs/CONSTRUCCION.md` existe (versionado, si hay git), sin ningún `[PENDIENTE]`/`[VERIFICAR]`, con `metodologia:`, `instancia:`, `objetivos:` y `consultas:`, una metodología de IGNUS (`smb-metodologia-…`) y al menos un `correlation_id` con forma válida; sin `registrado:`, aviso. **Sin MCP vale la copia local** (desde el 2026-11-24, `v2.0.24`): si no hay ningún `correlation_id` pero sí la línea `copia-local metodologia_coipo.json <fecha> sha256:<64 hex>` de quien consultó la copia versionada de la fábrica, `FAB-8` AVISA en vez de bloquear, también en lo sembrado con la regla vigente; sin ninguno de los dos rastros sigue bloqueando. **Sólo la forma**: el juez no llama a IGNUS (sin red ni clave en el CI); que existan de verdad lo comprueba `flota/herramientas_de_fabrica.py --construccion` en la fábrica. Severidad **por fecha de siembra**: BLOQUEA si `fabrica:` de `.semilla` es del 2026-10-20 o posterior y adopta `semilla`, AVISA si no; sin `.semilla`, NO_APLICA | `AGENTS.md`, sección 3, regla 8 («bloquea en lo sembrado desde el 2026-10-20 [...] y avisa en lo anterior»), y `prompts/05-consultar-la-fabrica.md` | BLOQUEA / AVISA |
| `FAB-9` | `j14` | en una aplicación con `frontend/package.json`, `docs/CONSTRUCCION.md` lleva `mirado:` con qué se miró de la interfaz (`npm run capturas`, `npm run comparar:maqueta`) y qué se vio: al menos 12 caracteres, sin `[PENDIENTE]` y sin **empezar declarando que no se miró** («no lo comprobé», «no se miró», «sin capturas», «pendiente»…, tras una fecha si la hay; una negación al final de un mirado real no cuenta). Esa lectura rige desde el 2026-12-08: BLOQUEA lo sembrado desde entonces y AVISA en lo anterior (medido el 2026-12-06: un `mirado: no lo comprobé` pasaba igual que una revisión). **Sólo la forma**: las capturas no se versionan. Severidad **por fecha de siembra**: BLOQUEA si `fabrica:` es del 2026-11-13 o posterior —el día siguiente a su publicación: con el 12, dos aplicaciones sembradas ese mismo día pasaban a bloquear— y adopta `semilla`, AVISA si no | `AGENTS.md` de la fábrica, sección 4 («no por revisión, sino por ejecución») y la decisión de Luis Monsalve del 2026-11-12, tras `coipo_catastro_equipo`, cuyo frontend llegó al CI sin que nadie lo construyera ni lo mirara | BLOQUEA / AVISA |
| `SEG-1` | `j17` | en el compose de la raíz, **cada** servicio declara `read_only: true`, `cap_drop` con `ALL` y `security_opt` con `no-new-privileges` (`:true`, `=true` o a secas), y ninguno lleva `privileged: true` ni `network_mode: host`, que lo anulan (`cap_add` con `ALL` también lo anula, y AVISA con cualquier fecha: 2026-12-27); y ningún `ports:` publica fuera de `127.0.0.1` (sin IP, Docker escucha en todas las interfaces; en la sintaxis larga manda `host_ip`). **Salvo el `APP_PORT`** de una aplicación cuyo workflow llama a `SERNAFOR/infra-docker-base/.github/workflows/deploy.yml` (una línea `uses:` de verdad, no comentada): se publica en fuego, tierra o aire, donde no hay nginx del host y entra el de vm2 (SERNAFOR/frente) por la IP de la VM, así que ese puerto en todas las interfaces sólo **AVISA**, con cualquier fecha: lo cierra el cortafuegos de la VM (sólo vm2, en `DOCKER-USER`), que el juez no ve. Otro puerto publicado y el endurecimiento siguen igual (desde `v2.0.32`, 2026-12-10). `pids_limit`, `cpus` y el `tmpfs` no se exigen: sus números son propuesta sin decidir. Se suprime en la línea del servicio. Lo que **sí** miran `j01` (cuántos `ports:`) y `j02` (que publiquen `APP_PORT`) no se repite | `docs/ESTANDAR_SEGURIDAD.md` §SEG-1 de coipo_master_produccion (V-21 de la auditoría del 2026-11-29; R11 del compose de la semilla); la vigencia, `FILOSOFIA.md` §4 | BLOQUEA / AVISA (según la fecha de siembra) |
| `SEG-2` | `j17` | en `.env.example` —la plantilla del **servidor**; `.env.dev.example` no se mira—, con `backend/`: `APP_ENV` es exactamente `production`; `SESSION_HTTPS_ONLY` es `true` (el backend del molde lee `true` y nada más: ausente, `false` o `0` dejan la cookie sin `Secure`); y `SESSION_SECRET` está vacío o es un marcador que empieza por `<`. Los alias `SESION_*` se leen como los lee el backend. **El valor de un secreto no sale nunca en el mensaje.** Se suprime en la línea, con motivo (la aplicación que sólo se sirve por http://) | `docs/ESTANDAR_SEGURIDAD.md` §SEG-2 de coipo_master_produccion (V-01 y V-07); la vigencia, `FILOSOFIA.md` §4 | BLOQUEA / AVISA (según la fecha de siembra) |
| `SEG-3` | `j17` | con `backend/requirements.txt` o, si falta, `requirements-base.txt`: `backend/requirements.lock` existe, cada paquete va fijado con `==` y lleva `--hash=sha256:`, y trae todo lo que piden `requirements.txt` y sus `-r` (nombres normalizados como pip). La misma lectura que `tests/contrato/test_dependencias_fijadas.py`, sellado en la semilla, que la aplicación puede borrar o no correr. Se suprime en la línea del requisito en el lock; si falta el lock o un paquete, en la primera línea de los requirements (2026-12-27) | `docs/ESTANDAR_SEGURIDAD.md` §SEG-3 de coipo_master_produccion (V-04); la vigencia, `FILOSOFIA.md` §4 | BLOQUEA / AVISA (según la fecha de siembra) |
| `SEG-4` | `j17` | `frontend/nginx-origenes.conf`, los orígenes que la aplicación añade a la CSP del `nginx.conf` sellado: cada directiva es `set $csp_<script\|style\|img\|font\|connect\|worker>_extra "<fuentes>";`, `set $permiso_terreno ""` o `"self"`, o `client_max_body_size` de 1k a 25m (desde el 2026-12-13) (un `location` o un `add_header` ahí, dentro del `server`, sirve una ruta sin la política) y cada fuente es `https://host[:puerto]`, `data:` o `blob:` —ni `'unsafe-*'`, ni comodines, ni `http:`, ni `https:` a secas—, y en `script` ni `data:` ni `blob:`. La forma de `src/guardias/politica-de-contenido.test.ts` del esqueleto, más estricta en `script`. Sin el archivo, `NO_APLICA` | `docs/ESTANDAR_SEGURIDAD.md` §SEG-4 de coipo_master_produccion (V-08); la vigencia, `FILOSOFIA.md` §4 | BLOQUEA / AVISA (según la fecha de siembra) |
| `DK-3` | `j01` | ningún servicio del compose levanta un motor de base de datos. BLOQUEA `postgres`, `mysql`, `mariadb`, `mongo`, `mssql` y `oracle` al inicio del nombre de la imagen; AVISA si el motor lleva registro u organización delante (`postgis/postgis`, `docker.io/library/postgres`). `postgrest`, `mongo-express`, `oraclelinux`, `mysql-router` y los `*-exporter` no son motores (2026-12-27) | `DOCKER.md`, «La base de datos no está en el `docker-compose.yml`» | BLOQUEA / AVISA |
| `DK-4` | `j01` | hay `.dockerignore` en la raíz cuando se construye con `context: .`, y excluye `.env` (con `ignora_env()` de `comun.py`, como `G8-8`). Sin `.dockerignore` y sin ningún `context: .`, sólo AVISA. Con un `.dockerignore` que no excluye `.env` y todos los contextos acotados a una subcarpeta, sólo AVISA (2026-12-27) | `DOCKER.md`, «conviene un `.dockerignore` en la raíz» (línea 120). **Derivada en su mitad `.env`**: ese párrafo pide excluir «lo que ninguna imagen usa (`mobile/`, `node_modules`, `.git`)» y **no menciona `.env`**; lo que se extrapola es la Guía 8, punto 4: un `.env` en el contexto de build puede acabar en una capa de la imagen | BLOQUEA / AVISA |
| `DK-5` | `j11` | el `test:` del healthcheck de cada servicio del compose, si lleva una URL, apunta a `/health`. **Se emitía como `DOCKER-hc` hasta el 2026-11-21**: sin forma de código ni fila aquí, y `tests/test_reglas_citadas.py` no lo veía. Una URL a la raíz (`/`) no se juzga. Se suprime con el marcador en la línea del `test:` (2026-12-27) | `DOCKER.md`, «El `healthcheck` y el `/health` tienen que apuntar al mismo sitio» | AVISA |

## Reglas sin fuente escrita

Estas comprueban algo real, pero **ningún documento de la flota las dice**. O se
escriben en la guía que corresponda, o se derogan. Mientras tanto **no bloquean**,
y `tests/test_reglas_citadas.py` lo verifica: si una regla de esta tabla llama a
`bloquea()`, la prueba falla. La promesa dejó de ser una frase.

> `NG-1` y `CI-1` bloqueaban pese a estar aquí. Se corrigió el 2026-09-05, al
> correr el gate sobre `coipo_prensa2`: 5 de sus 6 bloqueantes salían de esta
> tabla. `SEM-1` también estaba, pero sí tiene fuente escrita —`semilla/README.md`—
> y pasó a la tabla de arriba.

> **Las `UI-N` estuvieron aquí y ya no están.** Mientras
> `identidad/ESTANDAR_UI.md` estuvo sin firmar (antes del 2026-09-07) no era una
> fuente escrita en el sentido que esa palabra tiene aquí —darlo por tal habría
> repetido el error de `DECRETOS.md`—, así que vivían en esta tabla y
> `PruebaSeveridad` impedía que bloquearan. **La prueba es lo que hizo cumplir la
> firma.** El documento se firmó el **2026-09-07** (Luis Monsalve, Profesional
> UIA; §1-7) y el **2026-09-08** (§8 móvil, por delegación) y las tres filas
> `UI-3`, `UI-10` (hoy `UI-9`) y `UI-15` subieron a «Reglas vigentes». Para
> revocar, se devuelven aquí y se cambian las llamadas a `r.avisa(`:
> `PruebaSeveridad` vuelve a impedirlo sola.
>
> **Corregido el 2026-10-25.** Esta nota decía que `UI-16` a `UI-20` del §8
> «subieron a Reglas vigentes» con las otras tres. No están en esa tabla y ningún
> juez las emite: el propio estándar lo dice (§7, hueco 9: «`UI-16` a `UI-20` no
> tienen juez»). Lo que se firmó el 2026-09-08 fue el §8; lo que este catálogo
> comprueba sigue siendo `UI-3`, `UI-9` y `UI-15`.
>
> **Y `UI-10` pasó a llamarse `UI-9` el mismo día.** Lo que `j13` comprueba —un
> `outline:0` sin `:focus-visible` que lo sustituya— es el texto de UI-9 («un
> componente sin `:focus-visible` no es navegable con teclado»). UI-10 es «el
> anillo de foco es un token y cumple 3:1 en los dos temas», y eso no se mide
> leyendo el CSS sin pintarlo. El código cambia; la comprobación, no.
>
> Este párrafo describía hasta el 2026-09-07 una tabla que ya no las contenía, y
> ninguna prueba lo detectó: `PruebaSeveridad` lee **filas de tabla**, no
> blockquotes. El catálogo se contradecía a sí mismo en veinte líneas y el gate
> salía verde.

| Código | Juez | Qué comprueba | Qué respalda hoy la regla |
|---|---|---|---|
| `NG-1` | `j01` | `proxy_pass` a un nombre literal en el nginx **interno**. Sólo se exime el upstream en `$variable` (que es el arreglo, con su `resolver`) y `localhost`: hasta el 2026-11-21 un `resolver` en el archivo eximía también al nombre literal, que nginx resuelve igual una sola vez | Ningún documento. Lo implementan por su cuenta `COIPO_USUARIOS`, `coipo_n8n` y `coipo_seguimiento_madera`; siete repos más no. El comportamiento de nginx (resolución única al arrancar) sí es verificable. **La versión anterior de este juez justificaba la regla con un «despliegue a uat roto con exit 22» que no consta en ningún sitio.** |
| `OPS-1` | `j01` | los servicios declaran `mem_limit`. Vale también `deploy.resources.limits.memory`; un `deploy:` sin límite no exime (2026-12-27) | Ningún documento. Solo `coipo_n8n` lo hace, en sus cuatro servicios. El arreglo exige medir la RAM de la VM antes, así que la regla no puede bloquear. |
| `CI-1` | `j06` | la versión de python/node del CI coincide con la que construyen los Dockerfile. Si el CI fija la versión con una lista, una matriz o un archivo, se anota no evaluado. Se comparan sólo los componentes que escriben los dos: `22.11` y `node:22` coinciden (2026-12-27) | Ningún documento. Divergencia real medida en `coipo_prensa2` (CI 3.11, imágenes 3.13/3.14) y `COIPO_ENTREGA_PLANTA` (CI node 20, Dockerfile node 22): el CI prueba sobre un runtime que no es el que se despliega. |

### Nota sobre el alcance: la clave `adopta:`

`SEM-1` y las `UI-N` se encienden con el mismo archivo, `.semilla`, y eso las
tenía cableadas al mismo interruptor: declarar una encendía la otra.

Se rompió al intentar declararlo en un repositorio real. `SERNAFOR/prensa2` puede y
debe cumplir el estándar de interfaz, pero **nunca se sembró**: ocho de sus
archivos coinciden en ruta con `semilla.lock` sin venir de ahí —su propio
`backend/Dockerfile`, su propio `frontend/nginx.conf`, su `requirements.txt`—.
Poner el marcador para adoptar la interfaz le habría encendido **ocho `SEM-1`
bloqueantes sobre archivos legítimamente suyos**: exactamente el desastre que
`j12` documenta haber causado ya una vez.

La clave `adopta:` separa las dos declaraciones. `j12` exige que incluya
`semilla`; `j13`, que incluya `interfaz`. **La clave ausente adopta todo**, así
que ningún `.semilla` escrito antes de esto cambia de veredicto.

**Una sola semántica en `j12`, `j13`, `j14`, `j16` y `j17`** (desde el 2026-10-25; la
lee `leer_adopcion` de `jueces/comun_semilla.py`, y su comentario es la versión
larga). Hasta ese día cada juez la interpretaba distinto —`j16` no la leía, `j14`
trataba la vacía como «todo», `j12`/`j13` como SIN_EVALUAR— y la lista YAML en
bloque se leía vacía (el caso real de `SERNAFOR/prevension_ministerial`):

| `.semilla` dice | Resultado |
|---|---|
| no existe | `NO_APLICA` en los cinco |
| sin clave `adopta:` | adopta todo: `semilla` e `interfaz` |
| `adopta: semilla, interfaz`, `adopta: [semilla, interfaz]`, `adopta: "semilla, interfaz"` o la lista en bloque (`adopta:` y debajo `- semilla`, `- interfaz`) | exactamente esas capas, las tres formas iguales |
| una lista sin `semilla` | `j12` `NO_APLICA`; `j14`, `j16` y `j17` **AVISAN** aunque `fabrica:` sea vigente («AVISA … en lo que sólo adopta un estándar», `docs/ESTANDAR_CODIGO.md` de la fábrica) |
| una lista sin `interfaz` | `j13` `NO_APLICA` |
| `adopta:`, `adopta: []`, `adopta: ""` o `adopta: ,` (vacía) | error de declaración: los cinco lo anotan en «no evaluado» con la línea y **no dictaminan** (`SIN_EVALUAR`). No es una supresión |

Cuando una lista apaga algo que regiría —`j12`/`j13` a `NO_APLICA`, o `j14`/`j16`/`j17`
de BLOQUEA a AVISA con `fabrica:` vigente— se cuenta como **supresión**. Una capa
que no existe (`adopta: semila`) cuenta como escrita, y la cita la nombra.

**Roza la puerta que `comun.py` cierra a propósito** —un repositorio no puede
declararse `no_aplica` a sí mismo— y por eso se paga: el `no_aplica` **cita la
línea literal y su número**, y **se cuenta como supresión**, con `::warning::` y
su fila en `DEUDA.md`. Reclamar menos de lo que corresponde no sale gratis.

### Nota sobre `SEM-1`: atrasada no es editada

`j12` compara la aplicación contra el **lock**, no contra la semilla, y el lock
viaja con el tag móvil `v2`. Cada vez que se resella, `v2` salta de golpe y toda
aplicación sembrada con una semilla anterior quedaría en `SEM-1` «editada» por un
archivo que no tocó. `FILOSOFIA.md`, §3, de la fábrica lo prohíbe: «una pieza
congelada de una versión anterior no es una pieza editada. Es la fábrica de su
fecha». Por eso `semilla/sellar.py --escribir` mantiene junto al lock un
`semilla.lock.historial` con las huellas de **cada** lock publicado antes del
vigente, en bloques fechados (`# vigente_hasta: AAAA-MM-DD`), que sólo crece, y
`j12` distingue:

| La pieza... | Resultado |
|---|---|
| coincide con el lock vigente | nada |
| lleva `coipo-jueces:ignorar(SEM-1)` | supresión contada |
| coincide con una huella del historial | **AVISA**, siempre: «atrasada: es la versión de la semilla publicada hasta el AAAA-MM-DD», con `sembrar.py --actualizar` |
| la semilla la selló por primera vez en un lock que empezó a regir el 2026-11-22 o después —o es nueva en el lock vigente y ningún bloque del historial la nombra—, y la aplicación se sembró antes de que esa pieza rigiera (`fabrica:` anterior a su vigencia, o sin `fabrica:`) | **AVISA**: la ruta era de la aplicación antes de que la semilla la sellara; `--actualizar --reponer RUTA` la trae cuando la aplicación mueva la suya |
| no coincide con ninguna | **BLOQUEA** como «editada», como siempre |

Una pieza que el lock vigente ya no nombra pero sí el historial (la semilla la
partió o dejó de congelarla) AVISA como atrasada si la aplicación la tiene tal
cual, y no se juzga si no: ya no es una pieza congelada.

**La ruta recién sellada (2026-11-21).** El resellado de ese día añadió piezas en
rutas nuevas (`rutas/autenticacion.py`, `middleware_acceso.py`, `postgres/auditor.py`,
`backend/ruff.toml`), y cuatro aplicaciones sembradas antes ya tenían ahí un archivo
PROPIO —su login con el IAM, su auditor—, medido con `consumidores.py`. No editaron
nada de la semilla: la semilla ocupó una ruta que era suya. Por `FILOSOFIA.md` §4
(lo nuevo bloquea sólo en lo sembrado desde su vigencia), una pieza nueva en el lock
vigente AVISA en esas aplicaciones y BLOQUEA en las sembradas después. Sin historial
no se sabe qué pieza es nueva, y se bloquea como siempre: ante la duda, no es más
indulgente.

**La vigencia es por pieza (2026-11-22).** Con sólo «nueva en el lock vigente», al
resellar el lock anterior entraba al historial y sus piezas recién selladas dejaban de
contar como nuevas: cinco piezas en cinco aplicaciones habrían pasado de AVISA a BLOQUEA
sin que nadie tocara nada. Desde ese día cada pieza rige desde el día siguiente al último
bloque del historial que todavía NO la nombraba (`vigencia()` de
`jueces/historial_semilla.py`), y la gracia vale para las piezas cuya vigencia es del
2026-11-22 (`GRACIA_DESDE`) o posterior; una pieza sellada antes se juzga como siempre.
**Hasta el 2026-11-25 la fila de arriba seguía diciendo «ningún bloque del historial la
nombra»**, que con el lock de ese día no cubría ninguna pieza, mientras el código daba la
gracia a 31 de las 69 (medido con el lock y el historial reales). La gracia no tiene fecha
de fin: en una aplicación sembrada antes de la vigencia de una pieza, esa pieza avisa y no
bloquea, también si la aplicación la trajo después y la editó. Está anotado como abierto:
cerrarlo exige que la siembra deje dicho qué rutas no pisó, y eso se decide en la fábrica.

El historial no lo elige la aplicación y no relaja nada sobre una pieza editada.
Si no existe, `j12` se comporta como antes de D2 (atrasada = editada) y lo anota
como no evaluado; si existe y no se entiende, se ignora entero y se anota: nunca
un resultado más indulgente.

**Esto reemplaza la ventana de D2 (2026-10-12)**, que guardaba sólo el lock
inmediatamente anterior en `semilla.lock.anterior`, avisaba 30 días y después
bloqueaba como «desfasada». El plazo de 30 días no tenía fuente: fue un valor por
omisión que eligió una IA al registrar D2, nadie lo midió ni lo fijó Luis, y la
decisión del 2026-10-24 lo elimina. `j12` ya no lee `semilla.lock.anterior`.

### Nota sobre `SEG-N`: qué mira, desde cuándo y con qué fuente

`j17` sólo mira lo que la aplicación **edita** de lo que la tanda de seguridad del
2026-11-29 cerró en el molde: el compose, la plantilla del `.env`, el lock de Python y
los orígenes de la CSP. El `docker-compose.fragmento.yml`, el `nginx.conf`, los
`Dockerfile` y `requirements-base.txt` están sellados y los vigila `j12` (`SEM-1`).

**La vigencia es el 2026-11-30**, el día siguiente a la tanda, y no el de la tanda:
`sembrar.py` escribe en `fabrica:` la fecha real del día, así que una aplicación sembrada
el 2026-11-29 desde el `main` de entonces —sin nada de esto— dice `fabrica: 2026-11-29` y
sólo avisa. Es la lección de `FAB-9`. Si la fábrica se fusiona a `main` más tarde, la
vigencia se corre al día siguiente de esa fusión, antes de publicar el juez.

**La fuente se escribió en paralelo al juez.** `docs/ESTANDAR_SEGURIDAD.md` lo redactó
otra rama de la misma tanda; mientras no esté en `main` de la fábrica con sus secciones
`SEG-1` a `SEG-4`, mover `v2` con `j17` repetiría el error de `DECRETOS.md`: un juez que
bloquea citando un documento que no está donde dice.

### Nota sobre `G8-11`

La Guía 8 pide 503 cuando `/health` no puede hablar con la base. `DOCKER.md`
pide que `app` dependa del backend con `condition: service_healthy`. **Juntas,
cualquier fallo del backend tumba el sitio entero en vez de degradarlo**, así que
tres implementaciones independientes —`SERNAFOR/prensa2`, `COIPO_ENTREGA_PLANTA` y
`SERNAFOR/dendroenergia`— eligieron 200 con el estado en el cuerpo, y las tres lo
dejaron escrito. El estándar va perdiendo 3 a 0 contra el código de producción.

Por eso `G8-11` **avisa y no bloquea**: el hueco real es que el smoke test
(`curl -sf .../health`) solo mira el código HTTP, y ese smoke test vive en
`infra-docker-base`, que por contrato no se edita por app. Ninguna aplicación
puede cerrarlo sola, y bloquear el despliegue de alguien por algo que no está en
su mano es la forma más rápida de que aprenda a suprimir al juez.

## Reglas de la Guía 8 todavía sin juez

Los once puntos de la Guía 8 tienen juez. Lo que queda fuera del alcance de un
verificador por repositorio está declarado como tal: la unicidad de `APP_PORT`
(punto 2) es una propiedad de la VM, y el punto 3 solo comprueba las variables
base, no las que cada backend exige sin default.

## Los cuatro veredictos

Un juez no responde sí o no. La Guía 8 pide su checklist en `[OK] / [FALTA] /
[N/A]`, y aquí eso son cuatro estados porque «no pude mirarlo» tiene que verse
distinto de «no corresponde»:

| Veredicto | Significa | ¿Detiene el despliegue? |
|---|---|---|
| `OK` | comprobó y no encontró nada | no |
| `HALLAZGOS` | comprobó y encontró | sí, si alguno es BLOQUEA |
| `NO_APLICA` | lo miró y aquí no corresponde (el `[N/A]` de la guía) | no |
| `SIN_EVALUAR` | **no pudo** comprobar nada | sí, en perfil `aplicacion` |

`NO_APLICA` lo declara el **juez**, desde evidencia que encontró en el código.
Un repositorio no puede declararse N/A a sí mismo: si pudiera, esa sería la
puerta por la que todo se pone verde sin arreglar nada.
