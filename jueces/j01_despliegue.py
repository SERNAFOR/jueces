#!/usr/bin/env python3
"""j01 — el sobre de despliegue: compose, contexto de build y nginx interno.

Verifica el contrato que el pipeline de la flota da por supuesto y que hoy no
comprueba nadie. Las reglas con fuente escrita vienen de un fallo que ya ocurrió;
`NG-1` y `OPS-1` no la tienen, y por eso sólo avisan (`REGLAS.md`). (Hasta el
2026-11-25 esta línea decía «todas las reglas vienen de un fallo que ya ocurrió»,
contra lo que el catálogo dice de esas dos.)

CALIBRACIÓN INVERSA (medida el 2026-09-05: registro fechado, no el estado de hoy)
  `coipo_n8n` es la referencia y debe salir VERDE: es el único compose de la
  flota con `mem_limit` en los cuatro servicios, healthcheck en casi todos,
  guards `${VAR:?mensaje}` en cada secreto, volúmenes con nombre y `resolver`
  en el nginx interno. Si este juez pone rojo a n8n, el juez está mal.

  Los otros tres deben salir ROJO, y por defectos reales y distintos:
    COIPO_ENTREGA_PLANTA -> sin `.dockerignore` en la raíz con `context: .`
    el caso de j09       -> `.dockerignore` que no excluye `.env`
    coipo_prensa2        -> `proxy_pass` con nombre literal en el nginx interno

  Desde ese mismo día `NG-1` sólo avisa, así que un `proxy_pass` literal ya no pone
  rojo a nadie: en la medición del 2026-10-25 del README, `coipo_prensa2` sale sin
  ningún BLOQUEA.

PERFILES
  Un proyecto `encuadre_operativo` (software de terceros: el patrón coipo_n8n)
  puede saltarse los tests y el Dockerfile, pero NO el sobre de despliegue: un
  solo `ports:`, `/health` que responda, `.env` fuera del contexto de build.
  Por eso este juez corre en los dos perfiles.
"""

from __future__ import annotations

import posixpath
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comun import (  # noqa: E402
    Repo,
    Resultado,
    YamlNoSoportado,
    carga_yaml,
    ejecutar,
    ignora_env,
    numero_de_linea,
    sin_indice,
    suprimido,
)

PERFILES = ("aplicacion", "encuadre_operativo")

# Qué compose hay en la raíz lo dice `Repo.compose()` de comun.py: era una de cuatro copias.

# Motores de base de datos que NUNCA van en el compose de una app: el Postgres
# de esta flota es COMPARTIDO, vive fuera de Docker en otra máquina y lo
# administra otro equipo.
IMAGENES_DE_BASE = re.compile(r"^(postgres|mysql|mariadb|mongo|mssql|oracle)", re.IGNORECASE)
# Empiezan igual que un motor y no lo son: una API, una consola web, un sistema operativo,
# un enrutador, un exportador de métricas. Hasta el 2026-12-27 bloqueaban.
NO_ES_MOTOR = re.compile(
    r"^(?:postgrest|mongo-express|oraclelinux|mysql-router|.*[-_]exporter)$", re.IGNORECASE
)
# El mismo motor con registro u organización delante (`postgis/postgis`,
# `docker.io/library/postgres`), que `IMAGENES_DE_BASE` no casa. Se compara el nombre
# entero. Sólo AVISA (2026-12-27): la regla ya bloqueaba las formas de siempre, y ampliar
# lo que bloquea es una mayor nueva (`docs/VERSIONADO.md`).
MOTORES = frozenset(
    {
        "postgres",
        "postgresql",
        "postgis",
        "pgvector",
        "timescaledb",
        "timescaledb-ha",
        "mysql",
        "mysql-server",
        "mariadb",
        "mongo",
        "mongodb",
        "mongodb-community-server",
    }
)

# `proxy_pass http://backend:8000/` — nombre literal de servicio de Docker.
# Se excluyen las IP (el vhost del host proxea a 127.0.0.1:APP_PORT, que es
# correcto) y las variables (que son justamente el arreglo).
# También dentro de un `location` escrito en una sola línea (2026-12-27), no tras un `#`.
PROXY_LITERAL = re.compile(
    r"^(?:[^#\n]*[{;])?\s*proxy_pass\s+https?://(?P<destino>[a-zA-Z][a-zA-Z0-9_.-]*)(?::\d+)?",
    re.MULTILINE,
)
RESOLVER = re.compile(r"^\s*resolver\s+", re.MULTILINE)

# Rutas donde vive el nginx que corre DENTRO del contenedor `app`. El vhost del
# host (ops/nginx-host/, INSUMO_PRODUCCION/) es otra cosa y no se juzga aquí.
NGINX_INTERNO = (
    "frontend/nginx.conf",
    "ops/nginx/app.conf",
    "nginx/app.conf",
    "nginx.conf",
    "web/nginx.conf",
)

# Qué patrones de `.dockerignore` dejan fuera el `.env` lo decide `ignora_env()` de
# comun.py, el mismo que lee el `.gitignore` en j08. Aquí había una lista propia que
# aceptaba `.env.*`, que NO excluye `.env` (2026-11-21).


# --------------------------------------------------------------------------


def _servicios(compose: dict) -> dict:
    s = compose.get("services")
    return s if isinstance(s, dict) else {}


def _contexto_de_build(servicio: dict) -> str | None:
    """`build:` puede ser una cadena o un mapa. Devuelve el context, o None."""
    b = servicio.get("build")
    if isinstance(b, str):
        return b
    if isinstance(b, dict):
        c = b.get("context")
        return c if isinstance(c, str) else "."
    return None


def _es_subcarpeta(contexto: str) -> bool:
    """¿El contexto es una carpeta de dentro del repositorio, y no su raíz?

    Con `..`, una ruta absoluta o una variable no se sabe: False."""
    limpio = posixpath.normpath(contexto.strip())
    return limpio != "." and not limpio.startswith(("..", "/")) and "$" not in limpio


def comprobar_compose(repo: Repo, r: Resultado) -> None:
    ruta = repo.compose()
    if ruta is None:
        r.no_evaluado.append(
            "no hay docker-compose.yml en la raíz: este repositorio no despliega "
            "con el pipeline de la flota, o lo hace de una forma que este juez no conoce"
        )
        return

    texto = repo.texto(ruta) or ""
    try:
        compose = carga_yaml(texto)
    except YamlNoSoportado as e:
        # Ruidoso a propósito. Un compose que el parser no entiende NO se
        # declara correcto: se declara no evaluado, y alguien tiene que mirarlo.
        r.no_evaluado.append(f"{ruta}: {e}. El compose no se pudo verificar.")
        return

    r.comprobo(f"docker-compose ({ruta})")
    if "version" in compose:
        r.bloquea(
            "G8-7",
            ruta,
            "el compose declara `version:`",
            "Compose v2+ la ignora y emite un aviso en cada `up`; el aviso "
            "entrena a la gente a no leer la salida del despliegue",
            linea=numero_de_linea(texto, "version:"),
            arreglo="borrar la línea",
        )

    servicios = _servicios(compose)
    if not servicios:
        r.bloquea(
            "G8-7",
            ruta,
            "el compose no define ningún servicio",
            "`docker compose up` no levanta nada y el smoke test recibe connection-refused",
        )
        return

    _un_solo_puerto(r, ruta, texto, servicios)
    _sin_base_propia(r, ruta, texto, servicios)
    for nombre, s in servicios.items():
        if isinstance(s, dict):
            _robustez(r, ruta, nombre, s)


def _un_solo_puerto(r: Resultado, ruta: str, texto: str, servicios: dict) -> None:
    """Exactamente un servicio publica puerto."""
    con_puerto = [n for n, s in servicios.items() if isinstance(s, dict) and s.get("ports")]
    if len(con_puerto) == 0:
        r.bloquea(
            "G8-7",
            ruta,
            "ningún servicio publica un puerto al host",
            "nada es alcanzable desde el nginx del servidor: el smoke test "
            "`curl -sf http://127.0.0.1:$APP_PORT/health` no puede pasar",
            arreglo="publicar `${APP_PORT:-8080}:8000` en el servicio `app` y solo en ese",
        )
    elif len(con_puerto) > 1:
        r.bloquea(
            "G8-7",
            ruta,
            f"{len(con_puerto)} servicios publican puerto: {', '.join(con_puerto)}",
            "más superficie expuesta de la que el registro de puertos "
            "conoce, y un segundo puerto sin registrar puede colisionar con "
            "otra app de la VM sin que nada avise",
            linea=numero_de_linea(texto, "ports:"),
            arreglo="solo el servicio `app` publica puerto; el backend habla "
            "por la red interna de Docker",
        )


def _nombre_de_imagen(imagen: str) -> str:
    """`docker.io/library/postgres:17@sha256:…` -> `postgres`."""
    return imagen.split("@", 1)[0].rsplit("/", 1)[-1].split(":", 1)[0].lower()


def _es_motor_con_registro(imagen: str) -> bool:
    # La imagen oficial de SQL Server se llama `server`: el motor va en la carpeta.
    return _nombre_de_imagen(imagen) in MOTORES or "/mssql/server" in imagen.lower()


def _sin_base_propia(r: Resultado, ruta: str, texto: str, servicios: dict) -> None:
    """La base de datos no vive aquí."""
    for nombre, s in servicios.items():
        if not isinstance(s, dict):
            continue
        imagen = s.get("image")
        if not isinstance(imagen, str) or NO_ES_MOTOR.match(_nombre_de_imagen(imagen)):
            continue
        manifestacion = (
            "el Postgres de esta flota es compartido, vive fuera de "
            "Docker y lo administra otro equipo; una base propia en el "
            "compose queda fuera de los respaldos y de la retención legal"
        )
        linea = numero_de_linea(texto, f"image: {imagen}")
        arreglo = (
            "conectar al Postgres compartido con las cinco variables DATABASE_* (Guía 8, punto 3)"
        )
        if IMAGENES_DE_BASE.match(imagen):
            r.bloquea(
                "DK-3",
                ruta,
                f"el servicio `{nombre}` levanta un motor de base de datos",
                manifestacion,
                linea=linea,
                arreglo=arreglo,
            )
        elif _es_motor_con_registro(imagen):
            r.avisa(
                "DK-3",
                ruta,
                f"el servicio `{nombre}` levanta un motor de base de datos (`{imagen}`)",
                manifestacion,
                linea=linea,
                arreglo=arreglo,
            )


def _limita_memoria(s: dict) -> bool:
    """`mem_limit`, o su forma en `deploy.resources.limits.memory`.

    Hasta el 2026-12-27 bastaba con cualquier `deploy:`, también `{replicas: 1}`."""
    nodo: object = s
    for clave in ("deploy", "resources", "limits", "memory"):
        nodo = nodo.get(clave) if isinstance(nodo, dict) else None
    return "mem_limit" in s or nodo is not None


def _robustez(r: Resultado, ruta: str, nombre: str, s: dict) -> None:
    """Avisos de robustez de UN servicio: healthcheck, `mem_limit` y `restart:`."""
    # Se exime la imagen de terceros, no la propia que además le pone nombre con `image:`.
    if "healthcheck" not in s and ("build" in s or "image" not in s):
        r.avisa(
            "G8-7",
            ruta,
            f"el servicio `{nombre}` no tiene healthcheck",
            "`docker compose ps` lo da por sano pase lo que pase; "
            "coipo_cabania lleva días `unhealthy` sin que nadie se entere",
            arreglo="añadir un healthcheck, aunque sea de proceso vivo",
        )
    if not _limita_memoria(s):
        r.avisa(
            "OPS-1",
            ruta,
            f"el servicio `{nombre}` no declara `mem_limit`",
            "un servicio que se desboca se lleva por delante a las demás apps de la misma VM",
            arreglo="MEDIR la RAM de la VM antes de fijar el valor: un "
            "límite mal puesto es un OOM kill silencioso, que es "
            "peor que no tenerlo",
        )
    if "restart" not in s:
        r.avisa(
            "G8-7",
            ruta,
            f"el servicio `{nombre}` no declara `restart:`",
            "tras un reinicio del servidor el servicio no vuelve solo",
            arreglo="`restart: unless-stopped`, salvo en tareas de un "
            'solo tiro, donde `restart: "no"` es lo correcto',
        )


def comprobar_contexto_de_build(repo: Repo, r: Resultado) -> None:
    """`.dockerignore` cuando el contexto de build es la raíz del repositorio.

    `COIPO_ENTREGA_PLANTA` construye sus tres imágenes con `context: .` y NO
    tiene `.dockerignore` en la raíz: el repositorio entero —`.git`, `docs/`,
    `node_modules/`, `dist/`, `INSUMO_*` y un MP4 de 21 MB— viaja al daemon en
    cada build de cada imagen. Y con él, cualquier `.env` presente en el disco
    del servidor.
    """
    ruta = repo.compose()
    if ruta is None:
        return
    try:
        compose = carga_yaml(repo.texto(ruta) or "")
    except YamlNoSoportado:
        return

    contextos = {
        _contexto_de_build(s)
        for s in _servicios(compose).values()
        if isinstance(s, dict) and _contexto_de_build(s) is not None
    }
    if not contextos:
        return  # no se construye nada: un encuadre operativo con `image:` a secas

    r.comprobo(".dockerignore frente al contexto de build")
    raiz_en_contexto = any(c in (".", "./") for c in contextos)
    if not repo.existe(".dockerignore"):
        if raiz_en_contexto:
            r.bloquea(
                "DK-4",
                "",
                "falta `.dockerignore` en la raíz y hay builds con `context: .`",
                "el repositorio entero viaja al daemon en cada build —incluido "
                "el `.git` y cualquier `.env` del servidor— y lo que entra al "
                "contexto puede acabar en una capa de la imagen",
                arreglo="crear .dockerignore con al menos .git, .env, "
                "node_modules, dist e INSUMO_*",
            )
        else:
            r.avisa(
                "DK-4",
                "",
                "no hay `.dockerignore` en la raíz",
                "los builds con contexto acotado no sufren hoy, pero el primer "
                "`context: .` que alguien añada lo hará sin avisar",
            )
        return

    if ignora_env(repo.lineas(".dockerignore")):
        return
    # Docker lee el `.dockerignore` de la raíz sólo cuando el contexto ES la raíz. Hasta el
    # 2026-12-27 bloqueaba también con todos los contextos acotados, y borrar el archivo lo
    # dejaba en AVISA.
    if all(_es_subcarpeta(c) for c in contextos):
        r.avisa(
            "DK-4",
            ".dockerignore",
            "el `.dockerignore` de la raíz no excluye `.env`, aunque hoy ningún build la usa "
            "de contexto",
            "los builds con contexto acotado no sufren hoy, pero el primer "
            "`context: .` que alguien añada llevará el `.env` al daemon",
            arreglo="añadir una línea `.env`",
        )
    else:
        r.bloquea(
            "DK-4",
            ".dockerignore",
            "el `.dockerignore` no excluye `.env`",
            "el archivo con las credenciales de producción entra en el "
            "contexto de build; un `COPY . .` lo deja dentro de la imagen, "
            "donde sobrevive a cualquier borrado posterior",
            arreglo="añadir una línea `.env`",
        )


def comprobar_nginx_interno(repo: Repo, r: Resultado) -> None:
    """`proxy_pass` con nombre literal resuelve UNA sola vez, al cargar nginx.

    Si el contenedor del backend cambia de IP —cualquier `up -d` que lo
    recree—, nginx sigue apuntando a la anterior: 502 con el backend
    perfectamente sano al lado y `docker compose ps` todo en verde. La corrección
    —`resolver 127.0.0.11` más el upstream en una variable— existe hoy solo en
    COIPO_USUARIOS y en coipo_n8n; prensa2 y ENTREGA_PLANTA siguen expuestos.
    """
    for ruta in NGINX_INTERNO:
        texto = repo.texto(ruta)
        if texto is None:
            continue
        lineas = texto.splitlines()
        tiene_resolver = bool(RESOLVER.search(texto))
        for m in PROXY_LITERAL.finditer(texto):
            # Sólo se exime `localhost`. Hasta el 2026-11-21 un `resolver` en el archivo
            # eximía TAMBIÉN al nombre literal, y `resolver` sólo actúa sobre un upstream
            # en `$variable`: con un nombre literal nginx lo resuelve una vez al arrancar,
            # haya o no `resolver`. Un upstream en variable no casa `PROXY_LITERAL`.
            destino = m.group("destino")
            if destino == "localhost":
                continue
            n = texto[: m.start("destino")].count("\n")
            if motivo := suprimido(lineas, n, "NG-1"):
                r.supresiones.append(f"{ruta}:{n + 1} proxy_pass literal — {motivo}")
                continue
            r.avisa(
                "NG-1",
                ruta,
                f"`proxy_pass` al nombre literal `{destino}` "
                + (
                    "con `resolver`, que sólo actúa sobre un upstream en variable"
                    if tiene_resolver
                    else "sin `resolver`"
                ),
                "nginx resuelve el nombre una sola vez al arrancar; cuando el "
                "contenedor de destino se recrea con otra IP, responde 502 con "
                "el backend sano al lado y el compose en verde",
                linea=n + 1,
                arreglo="añadir `resolver 127.0.0.11 valid=10s ipv6=off;` y "
                f"pasar el upstream por variable: "
                f"`set $destino {destino}; proxy_pass http://$destino:8000$request_uri;`",
            )
        r.comprobo(f"nginx interno ({ruta})")


# --------------------------------------------------------------------------
# DK-6 — el lock cubre los requirements
# --------------------------------------------------------------------------

# `nombre`, `nombre[extra]>=1.0`, `nombre==1.0 ; marcador`. El nombre según PEP 508.
_REQ_NOMBRE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
# `nombre==1.0` o, como lo escribe pip-compile, `nombre[extra]==1.0`.
_LOCK_FIJADO = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?==", re.MULTILINE)
# `RUN pip install … -r requirements.lock`, sin pasar a la orden siguiente (`&&`, `;`).
_PIP_DEL_LOCK = re.compile(r"pip3?\s+install\b[^\n&;|]*requirements\.lock")


def _instala_el_lock(dockerfile: str) -> bool:
    """¿Este Dockerfile instala un `requirements.lock`? Sin contar los comentarios y con
    las líneas partidas con `\\` unidas, como las lee Docker (2026-12-27)."""
    ordenes = "\n".join(x for x in dockerfile.splitlines() if not x.lstrip().startswith("#"))
    return bool(_PIP_DEL_LOCK.search(re.sub(r"\\[ \t]*\n", " ", ordenes)))


def _lock_ajeno_a_su_dockerfile(lock: str, dockerfiles: dict[str, str]) -> bool:
    """¿La carpeta del lock tiene su Dockerfile, y ninguno de los que instalan es suyo?

    Con dos componentes, que uno instale SU lock no dice nada del otro (2026-12-27)."""
    carpeta = lock[: -len("requirements.lock")]
    propios = [p for p in dockerfiles if p.rpartition("/")[0] == carpeta.rstrip("/")]
    return bool(propios) and not any(
        _instala_el_lock(texto) and (p in propios or lock in texto)
        for p, texto in dockerfiles.items()
    )


def _normaliza_paquete(nombre: str) -> str:
    """PEP 503: minúsculas y `-`, `_`, `.` seguidos valen como un solo `-`."""
    return re.sub(r"[-_.]+", "-", nombre).lower()


def _paquetes_pedidos(repo: Repo, ruta: str, vistos: set[str]) -> tuple[set[str], list[str]]:
    """Los paquetes que pide un requirements, siguiendo sus `-r` relativos.

    Devuelve (paquetes, omitidos). Se omite —y se dice— lo que no se puede atar al
    lock sin adivinar: una línea con marcador de entorno (`; sys_platform == ...`)
    puede faltar en el lock de Linux con toda razón, y una URL o un `-e` no tienen
    nombre fijo."""
    if ruta in vistos:
        return set(), []
    vistos.add(ruta)
    pedidos: set[str] = set()
    omitidos: list[str] = []
    base = ruta.rsplit("/", 1)[0] + "/" if "/" in ruta else ""
    for crudo in repo.lineas(ruta):
        linea = crudo.split(" #", 1)[0].strip()
        if not linea or linea.startswith("#"):
            continue
        m = re.match(r"^(?:-r|--requirement)\s*=?\s*(\S+)$", linea)
        if m:
            otros, omit = _paquetes_pedidos(repo, base + m.group(1), vistos)
            pedidos |= otros
            omitidos += omit
            continue
        if linea.startswith("-") or "://" in linea:
            if not re.match(
                r"^--?(c|constraint|i|index-url|extra-index-url|f|find-links|only-binary|no-binary|pre|prefer-binary|require-hashes|no-deps|trusted-host)\b",
                linea,
            ):
                omitidos.append(f"{ruta}: `{linea[:60]}`")
            continue
        if ";" in linea:
            omitidos.append(f"{ruta}: `{linea[:60]}` (marcador de entorno)")
            continue
        n = _REQ_NOMBRE.match(linea)
        if n:
            pedidos.add(_normaliza_paquete(n.group(1)))
    return pedidos, omitidos


def comprobar_lock(repo: Repo, r: Resultado) -> None:
    """DK-6: todo paquete de `requirements.txt` está fijado en el `requirements.lock` de al lado.

    El Dockerfile de la semilla instala SÓLO el lock (`--require-hashes`) y después
    comprueba sin red (`--no-index`) que lo instalado cumple `requirements.txt`. Un
    paquete que se añade a `requirements.txt` sin renovar el lock no falla en las
    pruebas: falla al construir la imagen, en el despliegue. Pasó en `coipo_app`,
    `coipo_silvicultura` y `coipo_curso_gobernanza` (2026-12-03 al 2026-12-06): sin
    `boto3`, `numpy`, `shapely`, `google-auth`…, ningún despliegue construía la imagen.
    """
    locks = sorted(p for p in repo.versionados() if p.endswith("requirements.lock"))
    if not locks:
        return
    # Sólo un lock que algún Dockerfile INSTALA. `coipo_boton_rojo` copia un
    # `requirements.lock` a la imagen pero instala `requirements.runtime.txt`: su lock
    # no rompe ningún build, y juzgarlo era un falso positivo (medido el 2026-12-06).
    dockerfiles = {
        p: repo.texto(p) or ""
        for p in repo.versionados()
        if p.rsplit("/", 1)[-1].lower().startswith("dockerfile")
    }
    if not any(_instala_el_lock(t) for t in dockerfiles.values()):
        r.comprobo(
            f"DK-6: {', '.join(locks)} no lo instala ningún Dockerfile (`pip install … requirements.lock`): no se juzga"
        )
        return
    for lock in locks:
        carpeta = lock[: -len("requirements.lock")]
        req = carpeta + "requirements.txt"
        if not repo.existe(req):
            continue
        if _lock_ajeno_a_su_dockerfile(lock, dockerfiles):
            r.comprobo(f"DK-6: el Dockerfile de `{carpeta}` no instala {lock}: no se juzga")
            continue
        fijados = {_normaliza_paquete(n) for n in _LOCK_FIJADO.findall(repo.texto(lock) or "")}
        pedidos, omitidos = _paquetes_pedidos(repo, req, set())
        faltan = sorted(pedidos - fijados)
        r.comprobo(
            f"DK-6: {len(pedidos)} paquete(s) de {req} contra {len(fijados)} fijado(s) en {lock}"
            + (f"; sin atar al lock: {', '.join(omitidos)}" if omitidos else "")
        )
        if faltan:
            r.avisa(
                "DK-6",
                lock,
                f"{len(faltan)} paquete(s) de `{req}` no están en `{lock}`: {', '.join(faltan)}",
                "las pruebas pasan, pero la imagen no se construye: pip con `--require-hashes` "
                "se niega a instalar lo que no está en el lock (`No matching distribution "
                "found`). El despliegue falla y la app se queda en la versión anterior, o "
                "caída si la anterior no arranca",
                arreglo=f"renovar con `sh {carpeta}renovar-lock.sh` (necesita Docker; si falta, "
                "`sembrar.py --actualizar --reponer backend/renovar-lock.sh` desde la fábrica) y "
                "confirmar los dos `.lock` juntos",
            )


# --------------------------------------------------------------------------
# SQL-1 — un .sql ya aplicado no cambia
# --------------------------------------------------------------------------

_SQL_APLICABLE = re.compile(r"^db/[^/]+\.sql$")


def _git_show(repo: Repo, revision: str, ruta: str) -> bytes | None:
    """El contenido de `ruta` en `revision`, o None si allí no existe."""
    try:
        salida = subprocess.run(
            ["git", "-C", str(repo.raiz), "show", f"{revision}:{ruta}"],
            capture_output=True,
            check=False,
        )
    except (FileNotFoundError, OSError):
        return None
    return salida.stdout if salida.returncode == 0 else None


def _hay_revision(repo: Repo, revision: str) -> bool:
    try:
        salida = subprocess.run(
            ["git", "-C", str(repo.raiz), "rev-parse", "--verify", "-q", f"{revision}^{{commit}}"],
            capture_output=True,
            check=False,
        )
    except (FileNotFoundError, OSError):
        return False
    return salida.returncode == 0


def _sin_cr(contenido: bytes) -> bytes:
    """Como la huella del motor de migraciones: el fin de línea no cuenta."""
    return contenido.replace(b"\r\n", b"\n")


def comprobar_sql_aplicado(repo: Repo, r: Resultado) -> None:
    """SQL-1: un `db/*.sql` que ya existía no cambia, ni en un comentario.

    El motor de migraciones de la semilla guarda la huella de cada `.sql` aplicado
    en `esquema_migracion` y, si un archivo ya aplicado cambió, aborta con
    `EsquemaDivergente`: `/health` responde 503 `esquema_no_aplicado`. El
    2026-12-02 un reemplazo de la IP de la base en toda la flota editó comentarios
    de `db/0000_*.sql`, y ocho apps quedaron así hasta el 2026-12-06.

    Juzga el CAMBIO y no el estado heredado: compara con el commit anterior
    (`HEAD~1`) y con `HEAD` (lo que aún no se confirmó). Un archivo editado hace
    meses, antes de aplicarse, no se reabre. Sin commit anterior —primer commit o
    clon de profundidad 1— lo dice en lo comprobado y no adivina.
    """
    sqls = [p for p in repo.versionados() if _SQL_APLICABLE.match(p)]
    if not sqls:
        return
    anterior = "HEAD~1" if _hay_revision(repo, "HEAD~1") else None
    actual = "HEAD" if _hay_revision(repo, "HEAD") else None
    cambiados: list[tuple[str, str]] = []
    for ruta in sqls:
        try:
            disco = _sin_cr(repo.ruta(ruta).read_bytes())
        except OSError:
            continue
        for rev, como in ((anterior, "en el último commit"), (actual, "sin confirmar todavía")):
            if rev is None:
                continue
            antes = _git_show(repo, rev, ruta)
            if antes is not None and _sin_cr(antes) != disco:
                cambiados.append((ruta, como))
                break
    r.comprobo(
        f"SQL-1: {len(sqls)} archivo(s) db/*.sql comparados con "
        + (" y ".join(x for x in (anterior, actual) if x) or "nada")
        + (
            ""
            if anterior
            else " (sin commit anterior en este clon: los cambios ya confirmados no se compararon)"
        )
    )
    for ruta, como in cambiados:
        r.avisa(
            "SQL-1",
            ruta,
            f"`{ruta}` ya existía y cambió {como}",
            "si ese archivo ya se aplicó en la base, el backend aborta al arrancar con "
            "`EsquemaDivergente` y `/health` responde 503 `esquema_no_aplicado`: basta un "
            "comentario distinto. Le pasó a ocho apps el 2026-12-02",
            arreglo="devolver el archivo a su contenido anterior, byte a byte, y poner el "
            "cambio en un `.sql` nuevo con el número siguiente. El aviso se puede ignorar "
            "en dos casos: el archivo NUNCA se aplicó en ninguna base, o este commit es "
            "justo el que lo devuelve al contenido aplicado (con un solo commit de historia "
            "el juez no distingue una reversión de una edición)",
        )


def comprobar(repo: Repo, r: Resultado) -> None:
    # Desde el 2026-12-06 (DK-6 y SQL-1) este juez decide sobre `git ls-files`, y la
    # regla de comun.py es llamar a `sin_indice` ANTES de dictaminar nada: con el
    # índice ilegible sale SIN_EVALUAR, no un veredicto a medias.
    if sin_indice(repo, r):
        return
    comprobar_compose(repo, r)
    comprobar_contexto_de_build(repo, r)
    comprobar_nginx_interno(repo, r)
    # Sin compose en la raíz el repositorio no despliega con el pipeline y j01 lo
    # declara no evaluado. DK-6 y SQL-1 no corren entonces: su `comprobo` pondría el
    # veredicto en OK y taparía ese «no pude mirarlo» (medido el 2026-12-06: cuatro
    # repositorios pasaban de SIN_EVALUAR a OK).
    if repo.compose() is not None:
        comprobar_lock(repo, r)
        comprobar_sql_aplicado(repo, r)


if __name__ == "__main__":
    ejecutar(
        "j01",
        "sobre de despliegue: compose, contexto de build y nginx (Guía 8 punto 7; DOCKER.md; nginx)",
        comprobar,
    )
