#!/usr/bin/env python3
"""j17 — seguridad: lo que la tanda del 2026-11-29 cerró en el molde, en lo que la app SÍ edita.

Implementa `docs/ESTANDAR_SEGURIDAD.md` de `coipo_master_produccion`, que ata cada regla
al hallazgo de la auditoría de seguridad de la semilla del 2026-11-29 que la originó (Luis
Monsalve decidió ese día que la regresión se impide «con estándar, pruebas y un juez
nuevo»):

  SEG-1  `docker-compose.yml`: cada servicio con `read_only: true`, `cap_drop` con `ALL`
         y `security_opt` con `no-new-privileges:true`, sin `privileged: true` ni
         `network_mode: host`, que lo anulan; y ningún `ports:` fuera de 127.0.0.1. (V-21)
         Salvo `APP_PORT` en una app que despliega `SERNAFOR/infra-docker-base` (fuego,
         tierra o aire, sin nginx en la VM): ahí sólo AVISA, porque lo cierra el
         cortafuegos de la VM y no el repositorio (2026-12-10).
  SEG-2  `.env.example`, la plantilla del servidor: `APP_ENV=production`,
         `SESSION_HTTPS_ONLY=true` y `SESSION_SECRET` vacío o un marcador `<…>`.
         `.env.dev.example` no se mira: es la de desarrollo. (V-01, V-07)
  SEG-3  `backend/requirements.lock`: existe, cada paquete va fijado con `==` y con
         `--hash=sha256:`, y trae todo lo que piden `requirements.txt` y sus `-r`. (V-04)
  SEG-4  `frontend/nginx-origenes.conf`, los orígenes que la aplicación añade a su CSP:
         sólo `set $csp_<directiva>_extra`, cada fuente `https://host`, `data:` o `blob:`,
         y en `script-src` ni `data:` ni `blob:`. (V-08) Desde el 2026-12-13, también
         `set $permiso_terreno ""|"self"` (ubicación y micrófono) y
         `client_max_body_size` de 1k a 25m (`sembrar.py --terreno --subida-maxima`).

SÓLO LO QUE LA APLICACIÓN EDITA. El `docker-compose.fragmento.yml`, el `nginx.conf`, el
`Dockerfile` y `requirements-base.txt` son piezas selladas: si se editan, las ve `j12`
(`SEM-1`). Estos cuatro archivos no están en `semilla.lock` —la aplicación los adapta— y
por eso una regresión en ellos no la veía nadie.

LO QUE NO SE SOLAPA. `j01` cuenta los `ports:` (`G8-7`) y `j02` mira que publiquen
`APP_PORT` (`G8-2`): ninguno mira en qué interfaz. `j09` bloquea en `.env.example` un valor
con pinta de generado (`G8-4`) pero deja pasar el que se declara falso en español, como la
constante de desarrollo: `SEG-2` la ve, porque firma cookies igual (V-01). `j06` (`G8-6`)
mira la grafía `SESION_`; aquí el alias se lee como lo lee el backend.

MIRA HACIA ADELANTE (`FILOSOFIA.md` de la fábrica, §4), con la severidad de `j16`:

    fabrica >= VIGENCIA y adopta `semilla`  -> BLOQUEA: la semilla ya lo trae así.
    fabrica <  VIGENCIA, o sin `fabrica:`   -> AVISA: la deuda se ve, se despliega igual.
    no adopta `semilla`                     -> AVISA; con fecha vigente, además SUPRESIÓN.
    `adopta:` vacía                         -> SIN_EVALUAR, con la línea.
    sin `.semilla`                          -> NO_APLICA.

  VIGENCIA es el 2026-11-30, el día siguiente a la tanda. `sembrar.py` escribe en
  `fabrica:` la fecha REAL del día (`date.today()`, `semilla/siembra/aplicacion.py`), así
  que una aplicación sembrada el 2026-11-29 desde el `main` de entonces —sin nada de esto—
  dice `fabrica: 2026-11-29` y sólo avisa. Es la regla de `FAB-9`, que nació bloqueando el
  día de su publicación y puso en rojo a dos aplicaciones sembradas esa mañana. SI LA
  FÁBRICA SE FUSIONA A `main` DESPUÉS DEL 2026-11-29, la vigencia pasa al día siguiente a
  esa fusión: antes, `sembrar.py` todavía siembra el molde viejo.

CALIBRACIÓN INVERSA (medida el 2026-11-29 sobre los 92 clones `coipo*`/`COIPO*` con git de
D:\\GitHub, en sólo lectura y tal como estaba cada clon)
  74 NO_APLICA     sin `.semilla`: coipo_n8n —la piedra de toque—, coipo_jueces,
                   coipo_master_produccion, coipo_mcp, coipo_neo4j... CERO hallazgos.
  18 HALLAZGOS     CERO BLOQUEA; 101 avisos: SEG-1 54, SEG-2 31, SEG-3 16, SEG-4 0. Ninguno
                   se sembró en la vigencia o después (el `fabrica:` más reciente del disco
                   es el de coipo_catastro_equipo, 2026-11-12; doce no llevan `fabrica:`).
                   Lo que avisan es el molde de su fecha, no un defecto de la regla:
                   compose sin R11, `APP_ENV=development` y `SESSION_HTTPS_ONLY=false` en la
                   plantilla, sin lock, y en las sembradas antes del 2026-10-25 el `ports:`
                   en todas las interfaces. coipo_prensa2 y COIPO_USUARIOS (`adopta:
                   interfaz`) sólo avisan. Ningún clon tiene todavía `nginx-origenes.conf`.
  Lo que TIENE que salir verde: una aplicación sembrada desde `tanda/seguridad-semilla`
  (289c184) con `fabrica:` movida a la vigencia y los patrones `cron` y `mapa` aplicados:
  OK, cuatro comprobaciones, sin hallazgos.
  Lo que TIENE que salir rojo: una sembrada el 2026-11-29 desde el `main` de ese día
  (af60ce4): con su `fabrica: 2026-11-29`, 5 AVISA y exit 0 en modo bloqueante; con la
  misma app y `fabrica: 2026-11-30`, BLOQUEA y exit 1.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# `leer_siembra`, `carga_yaml` y `YamlNoSoportado`, de sus módulos y no de la reexportación
# de `comun`: así los ve `mypy --strict`.
from comun import Repo, Resultado, alcance_semilla, ejecutar, suprimido  # noqa: E402
from comun_seguridad import (  # noqa: E402
    Aviso,
    Falta,
    Juicio,
    Servicio,
    despliegue_por_el_frente,
    faltas_de_origenes,
    faltas_de_plantilla,
    leer_lock,
    mirar_servicio,
    pedidos,
    variables,
)
from comun_semilla import leer_siembra  # noqa: E402
from comun_yaml import YamlNoSoportado, carga_yaml  # noqa: E402

PERFILES = ("aplicacion",)

SEG_1 = "SEG-1"
SEG_2 = "SEG-2"
SEG_3 = "SEG-3"
SEG_4 = "SEG-4"

# El día siguiente a la tanda de seguridad (ver la cabecera).
VIGENCIA = "2026-11-30"
MARCADOR = ".semilla"
CAPA = "semilla"

ENV = ".env.example"
LOCK = "backend/requirements.lock"
FUENTES_DEL_LOCK = ("backend/requirements.txt", "backend/requirements-base.txt")
ORIGENES = "frontend/nginx-origenes.conf"
MUESTRA = 5

# `Aviso` y `Juicio` viven en `comun_seguridad.py` y no aquí A PROPÓSITO: `correr.py` carga
# cada juez con `exec_module` sin registrarlo en `sys.modules`, y un `@dataclass` declarado
# en el archivo de un juez revienta al cargarlo (`dataclasses` busca su módulo ahí). Las
# pruebas importan el juez de la forma normal y no lo veían: se vio el 2026-11-29 corriendo
# `correr.py` sobre una aplicación sembrada.


# Una función por código: `tests/test_reglas_citadas.py` exige el código LITERAL (o una
# constante) en cada `bloquea(`/`avisa(`, y un auxiliar con el código en una variable se lo
# escondería.
def _seg1(r: Resultado, j: Juicio, a: Aviso) -> None:
    if j.nuevo:
        r.bloquea(SEG_1, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)
    else:
        r.avisa(SEG_1, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)


def _seg1_por_el_frente(r: Resultado, a: Aviso) -> None:
    """El puerto de la app en una VM de fuego, tierra o aire: AVISA siempre, sin fecha.

    No es deuda del molde que se arregle en el repositorio: ahí `127.0.0.1` deja la app
    inalcanzable para el nginx de vm2. Lo que la protege es el cortafuegos de la VM, que un
    juez no ve; por eso avisa y no calla."""
    r.avisa(SEG_1, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)


def _seg2(r: Resultado, j: Juicio, a: Aviso) -> None:
    if j.nuevo:
        r.bloquea(SEG_2, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)
    else:
        r.avisa(SEG_2, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)


def _seg3(r: Resultado, j: Juicio, a: Aviso) -> None:
    if j.nuevo:
        r.bloquea(SEG_3, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)
    else:
        r.avisa(SEG_3, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)


def _seg4(r: Resultado, j: Juicio, a: Aviso) -> None:
    if j.nuevo:
        r.bloquea(SEG_4, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)
    else:
        r.avisa(SEG_4, a.archivo, a.mensaje, a.manifestacion, a.linea, a.arreglo)


def _suprimida(repo: Repo, r: Resultado, archivo: str, linea: int | None, regla: str) -> bool:
    """`coipo-jueces:ignorar(SEG-n) <motivo>` en la línea o en la anterior: se cuenta."""
    if linea is None:
        return False
    motivo = suprimido(repo.lineas(archivo), linea - 1, regla)
    if motivo:
        r.supresiones.append(f"{archivo}:{linea} {regla} — {motivo}")
    return motivo is not None


def _muestra(cosas: list[str]) -> str:
    resto = len(cosas) - MUESTRA
    return ", ".join(f"`{c}`" for c in cosas[:MUESTRA]) + (f" y {resto} más" if resto > 0 else "")


# ── SEG-1 ─────────────────────────────────────────────────────────────────────────

MANIFESTACION_ENDURECER = (
    "un proceso comprometido en el contenedor reescribe la imagen que está sirviendo, gana "
    "privilegios con un binario setuid y conserva las capacidades que Docker da por omisión "
    "(CHOWN, SETUID, DAC_OVERRIDE…): lo que tendría que morir con un contenedor desechable "
    "se queda escrito y escala. Es V-21 de la auditoría del 2026-11-29: hasta ese día ningún "
    "contenedor de la flota tenía nada de esto"
)
ARREGLO_ENDURECER = (
    "las tres claves de R11 del compose de la semilla: `read_only: true` (con `tmpfs: "
    "[/tmp:size=…]`), `cap_drop: [ALL]` y `security_opt: [no-new-privileges:true]`, y sin "
    "`privileged` ni `network_mode: host`. Lo que el servicio escriba va a /tmp o a un volumen "
    "con nombre: nunca se quita `read_only` para que funcione. Si es de terceros y de verdad "
    "no puede, `# coipo-jueces:ignorar(SEG-1) <motivo>` en la línea del servicio"
)
MANIFESTACION_PUERTO = (
    "la aplicación queda alcanzable por la IP de la VM saltándose el nginx del host, que es "
    "lo único que tiene que entrar desde fuera: sin sus cabeceras, sin su límite de tasa y "
    "sin su registro (V-21; el esqueleto publica en 127.0.0.1 desde el 2026-10-25)"
)
ARREGLO_PUERTO = (
    '`"127.0.0.1:${APP_PORT:?falta APP_PORT}:8000"`; con la sintaxis larga, '
    "`host_ip: 127.0.0.1`. El nginx del host y el smoke test del despliegue ya consultan "
    "127.0.0.1"
)

# EN FUEGO, TIERRA Y AIRE (2026-12-10, pedido de Luis Monsalve: «los jueces están mal y se
# deben corregir»). La regla de arriba supone un nginx del host en la MISMA VM, que era la
# forma de vm2 y vm3. En SERNAFOR el que entra es el nginx de vm2 (SERNAFOR/frente, decisión
# del 2026-12-06), directo a <vm>:APP_PORT: con 127.0.0.1 la aplicación queda inalcanzable,
# y BLOQUEAR obligaba a suprimir la regla en cada aplicación nueva. Lo que la regla protegía
# —que nada se salte el frente— pasa al cortafuegos de la VM, que este juez no puede ver: por
# eso AVISA, y sólo el puerto de la aplicación. Medido ese día: vm3 y vm4 llegaban directo a
# aplicaciones de vm5 a vm7, con la cadena DOCKER-USER vacía en las tres.
MANIFESTACION_PUERTO_FRENTE = (
    "mientras el cortafuegos de la VM no deje entrar sólo a vm2, cualquier máquina de la red "
    "de servidores llega a la aplicación sin pasar por el frente: sin sus cabeceras ni su "
    "registro, y con un `X-Forwarded-For` que el backend cuenta desde la derecha y puede leer "
    "forjado (medido el 2026-12-10: vm3 y vm4 llegaban directo a aplicaciones de vm5 a vm7)"
)
ARREGLO_PUERTO_FRENTE = (
    "nada en este repositorio. Se cierra en la VM: que a ese puerto sólo entre vm2 "
    "(172.31.2.41), con la lista que genera SERNAFOR/frente en `salida/cortafuegos/"
    "<servidor>.txt`, en la cadena `DOCKER-USER` (según la documentación de Docker, un puerto "
    "publicado por un contenedor no pasa por las reglas de entrada de ufw)"
)


def _primera_mencion(texto: str, nombre: str) -> int | None:
    m = re.search(rf"^[ \t]+{re.escape(nombre)}[ \t]*:", texto, re.MULTILINE)
    return texto[: m.start()].count("\n") + 1 if m else None


def _linea_del_servicio(texto: str, nombre: str) -> int | None:
    """La línea de `nombre:` como hijo directo de `services:`.

    Hasta el 2026-12-27 se devolvía la primera clave con ese nombre en todo el archivo: con
    `depends_on: {backend: {condition: …}}` escrito antes, el hallazgo salía en esa línea y
    el marcador puesto sobre el servicio no suprimía nada."""
    clave = re.compile(rf"[\"']?{re.escape(nombre)}[\"']?[ \t]*:")
    base = hijos = None  # la sangría de `services:` y la de sus hijos
    for n, linea in enumerate(texto.splitlines(), start=1):
        cuerpo = linea.lstrip(" \t")
        if not cuerpo or cuerpo.startswith("#"):
            continue
        sangria = len(linea) - len(cuerpo)
        if base is None:
            base = sangria if re.match(r"[\"']?services[\"']?[ \t]*:", cuerpo) else None
            continue
        if sangria <= base:
            break
        hijos = sangria if hijos is None else hijos
        if sangria == hijos and clave.match(cuerpo):
            return n
    return _primera_mencion(texto, nombre)


def _servicio(
    repo: Repo, r: Resultado, j: Juicio, ruta: str, s: Servicio, frente: str | None
) -> None:
    texto = repo.texto(ruta) or ""
    linea = _linea_del_servicio(texto, s.nombre)
    if s.limpio or _suprimida(repo, r, ruta, linea, SEG_1):
        return
    # El marcador puesto donde el juez señalaba antes del 2026-12-27 sigue valiendo: quitarlo
    # pondría rojo a quien hoy está verde (docs/VERSIONADO.md).
    primera = _primera_mencion(texto, s.nombre)
    if primera != linea and _suprimida(repo, r, ruta, primera, SEG_1):
        return
    if s.faltan or s.deshace:
        partes = [f"le falta {', '.join(s.faltan)}"] if s.faltan else []
        partes += [f"{', '.join(s.deshace)} lo anula"] if s.deshace else []
        mensaje = f"el servicio `{s.nombre}` no está endurecido: {'; '.join(partes)}"
        aviso = Aviso(
            ruta, f"{mensaje} ({j.contexto})", MANIFESTACION_ENDURECER, linea, ARREGLO_ENDURECER
        )
        _seg1(r, j, aviso)
    if s.recupera_todo:
        # Con cualquier fecha sólo AVISA: hasta el 2026-12-27 salía verde, y ampliar lo que
        # bloquea es una mayor nueva (docs/VERSIONADO.md).
        r.avisa(
            SEG_1,
            ruta,
            f"el servicio `{s.nombre}` lleva `cap_add: [ALL]`, que anula `cap_drop: [ALL]`",
            "el contenedor arranca con todas las capacidades, como si no se hubiera quitado "
            "ninguna (medido con `CapEff` en Docker, 2026-12-27)",
            linea,
            "quitar `ALL` de `cap_add` y dejar sólo la capacidad que el servicio necesite",
        )
    al_frente = [e for e in s.expuestos if e in s.de_la_app] if frente else []
    resto = [e for e in s.expuestos if e not in al_frente]
    if resto:
        mensaje = f"el servicio `{s.nombre}` publica fuera de 127.0.0.1: {_muestra(resto)}"
        _seg1(
            r,
            j,
            Aviso(ruta, f"{mensaje} ({j.contexto})", MANIFESTACION_PUERTO, linea, ARREGLO_PUERTO),
        )
    if al_frente:
        mensaje = (
            f"el servicio `{s.nombre}` publica `APP_PORT` en todas las interfaces "
            f"({_muestra(al_frente)}), como hace falta en fuego, tierra o aire (lo despliega "
            f"`{frente}`): ahí entra el nginx de vm2 por la IP de la VM y 127.0.0.1 no le llega"
        )
        aviso = Aviso(ruta, mensaje, MANIFESTACION_PUERTO_FRENTE, linea, ARREGLO_PUERTO_FRENTE)
        _seg1_por_el_frente(r, aviso)


def _workflows(repo: Repo) -> dict[str, str]:
    """Los workflows de la raíz, del disco: en el CI el checkout es lo versionado."""
    carpeta = repo.ruta(".github/workflows")
    if not carpeta.is_dir():
        return {}
    textos: dict[str, str] = {}
    for p in sorted(carpeta.iterdir()):
        if p.suffix in (".yml", ".yaml") and p.is_file():
            ruta = f".github/workflows/{p.name}"
            textos[ruta] = repo.texto(ruta) or ""
    return textos


def _compose(repo: Repo, r: Resultado, j: Juicio) -> None:
    ruta = repo.compose()
    if ruta is None:
        r.no_corresponde("SEG-1: no hay compose en la raíz: no hay contenedores que juzgar")
        return
    try:
        servicios = carga_yaml(repo.texto(ruta) or "").get("services")
    except YamlNoSoportado as e:
        r.no_evaluado.append(f"SEG-1: {ruta}: {e}. El endurecimiento no se pudo verificar.")
        return
    if not isinstance(servicios, dict) or not servicios:
        r.no_corresponde(f"SEG-1: {ruta} no define servicios (eso lo bloquea j01, G8-7)")
        return
    frente = despliegue_por_el_frente(_workflows(repo))
    for nombre, s in servicios.items():
        if isinstance(s, dict):
            _servicio(repo, r, j, ruta, mirar_servicio(str(nombre), s), frente)
    entra = f"; entra el frente de vm2 (lo despliega {frente})" if frente else ""
    r.comprobo(f"SEG-1: endurecimiento y puertos de {len(servicios)} servicio(s) de {ruta}{entra}")


# ── SEG-2 ─────────────────────────────────────────────────────────────────────────

PLANTILLA: dict[str, tuple[str, str]] = {
    "APP_ENV": (
        "quien copia la plantilla al servidor tal cual deja la aplicación en desarrollo: "
        "`/docs` y `/openapi.json` publican el mapa entero de la API a cualquiera que llegue "
        "al puerto (V-07; hasta el 2026-11-29 la plantilla traía `development`)",
        "`APP_ENV=production` en `.env.example`; `development` va sólo en `.env.dev.example`",
    ),
    "SESSION_HTTPS_ONLY": (
        "la cookie de sesión sale sin `Secure` ni el prefijo `__Host-`: viaja en claro si "
        "alguien entra por http:// en una red hostil, y otra aplicación de `*.conaf.cl` puede "
        "plantarla o pisarla. El backend del molde lee `true` y nada más: ausente o `false` "
        "es lo mismo (V-07)",
        "`SESSION_HTTPS_ONLY=true`. Va en `false` SÓLO si las personas entran por http:// sin "
        "TLS en ninguna capa, y entonces con `# coipo-jueces:ignorar(SEG-2) <motivo>` encima",
    ),
    "SESSION_SECRET": (
        "si el servidor se configuró copiando la plantilla, quien la lea —el repositorio, un "
        "clon, un log— firma su propia cookie de sesión y entra con el rol que quiera sin "
        "pasar por el IAM: el rol viaja dentro de la cookie firmada (V-01, la más alta de la "
        "auditoría del 2026-11-29)",
        "`SESSION_SECRET=<openssl-rand-hex-32>` (o vacío) en la plantilla; el valor real se "
        "genera en el servidor con `openssl rand -hex 32` y no pasa por el repositorio. Si ese "
        "valor ya se usó en un servidor, rótalo: expulsa a todas las sesiones",
    ),
}


def _plantilla(repo: Repo, r: Resultado, j: Juicio) -> None:
    if not repo.existe("backend"):
        r.no_corresponde("SEG-2: no hay `backend/`: nadie lee `APP_ENV` ni la sesión")
        return
    texto = repo.texto(ENV)
    if texto is None:
        r.no_corresponde(f"SEG-2: no hay `{ENV}` (con compose, lo bloquea j06, G8-3)")
        return
    for falta in faltas_de_plantilla(variables(texto)):
        if _suprimida(repo, r, ENV, falta.linea, SEG_2):
            continue
        manifestacion, arreglo = PLANTILLA[falta.clave.replace("SESION_", "SESSION_", 1)]
        _seg2(r, j, Aviso(ENV, f"{falta.que} ({j.contexto})", manifestacion, falta.linea, arreglo))
    r.comprobo(f"SEG-2: `APP_ENV`, `SESSION_HTTPS_ONLY` y `SESSION_SECRET` de `{ENV}`")


# ── SEG-3 ─────────────────────────────────────────────────────────────────────────

MANIFESTACION_LOCK = (
    "la imagen y el CI instalan RANGOS y PyPI se resuelve en cada build de producción: una "
    "versión envenenada de cualquier dependencia, directa o transitiva, entra sola al "
    "siguiente despliegue sin que cambie una letra del repositorio (V-04)"
)
ARREGLO_LOCK = (
    "`sh backend/renovar-lock.sh` (pieza sellada de la semilla desde el 2026-11-29; necesita "
    "Docker; en una aplicación sembrada antes la trae `sembrar.py --actualizar`) y versionar "
    "los `.lock` junto al cambio de `requirements*.txt`. A mano no: el hash sale de PyPI. Si de "
    "verdad no se puede, `# coipo-jueces:ignorar(SEG-3) <motivo>` en la línea del requisito del "
    "lock o, si falta el lock o un paquete, en la primera línea de los requirements: se cuenta"
)
MANIFESTACION_SUELTOS = (
    "`pip install --require-hashes` rechaza el lock entero y la imagen no se construye; y si "
    "alguien quita `--require-hashes` para que construya, ese paquete se baja sin comprobar "
    "qué es (V-04)"
)
MANIFESTACION_FALTAN = (
    "el lock es de antes de ese cambio: el build de producción no encuentra el paquete al "
    "instalar `requirements.txt` sin red, o lo baja de PyPI sin hash si alguien lo relaja (V-04)"
)


def _lock(repo: Repo, r: Resultado, j: Juicio) -> None:
    fuente = next((f for f in FUENTES_DEL_LOCK if repo.existe(f)), None)
    if fuente is None:
        r.no_corresponde(
            "SEG-3: no hay `backend/requirements.txt` ni `backend/requirements-base.txt`: nada "
            "de Python que fijar"
        )
        return
    texto = repo.texto(LOCK)
    if texto is None:
        # Un archivo que no está no admite marcador: va en la primera línea de la fuente.
        if _suprimida(repo, r, fuente, 1, SEG_3):
            return
        mensaje = f"no hay `{LOCK}`: se instalan los rangos de `{fuente}`"
        _seg3(
            r, j, Aviso(LOCK, f"{mensaje} ({j.contexto})", MANIFESTACION_LOCK, None, ARREGLO_LOCK)
        )
        r.comprobo(f"SEG-3: buscado `{LOCK}`")
        return
    lock = leer_lock(texto)
    # Hasta el 2026-12-27 SEG-3 era la única de las cuatro que no leía su marcador.
    faltas = [f for f in lock.sueltos if not _suprimida(repo, r, LOCK, f.linea, SEG_3)]
    if faltas:
        sueltos = [f"{f.clave} ({f.que})" for f in faltas]
        mensaje = f"{len(sueltos)} requisito(s) sin fijar o sin hash: {_muestra(sueltos)}"
        _seg3(
            r,
            j,
            Aviso(
                LOCK,
                f"{mensaje} ({j.contexto})",
                MANIFESTACION_SUELTOS,
                faltas[0].linea,
                ARREGLO_LOCK,
            ),
        )
    pedido = pedidos(repo.texto, fuente)
    r.no_evaluado += [
        f"SEG-3: `{p}` lo incluye un `-r` y no se pudo leer" for p in pedido.ilegibles
    ]
    faltan = sorted(pedido.nombres - lock.paquetes)
    if faltan and not _suprimida(repo, r, fuente, 1, SEG_3):
        mensaje = f"`{fuente}` pide {_muestra(faltan)} y `{LOCK}` no lo trae"
        _seg3(
            r, j, Aviso(LOCK, f"{mensaje} ({j.contexto})", MANIFESTACION_FALTAN, None, ARREGLO_LOCK)
        )
    r.comprobo(f"SEG-3: {len(lock.paquetes)} paquete(s) de `{LOCK}` frente a `{fuente}`")


# ── SEG-4 ─────────────────────────────────────────────────────────────────────────

MANIFESTACION_CSP = (
    "la Content-Security-Policy del nginx sellado deja de proteger: un XSS o un script de "
    "terceros comprometido corre con la sesión de cada persona que abre la página (V-08). "
    "`'unsafe-inline'` o un comodín la vuelven decorativa, y un `location` en este archivo, "
    "que se incluye dentro del `server`, sirve una ruta sin ella"
)
ARREGLO_CSP = (
    'cada línea, `set $csp_<script|style|img|font|connect|worker>_extra "https://host …";` '
    "con orígenes https concretos; `data:` y `blob:` sólo fuera de `script`; `$permiso_terreno` "
    "vacío o `self` y `client_max_body_size` de 1k a 25m. Lo mismo exige "
    "`src/guardias/politica-de-contenido.test.ts` de la aplicación. Si hace falta otra cosa, "
    "va a la fábrica, no aquí"
)


def _origenes(repo: Repo, r: Resultado, j: Juicio) -> None:
    texto = repo.texto(ORIGENES)
    if texto is None:
        r.no_corresponde(
            f"SEG-4: no hay `{ORIGENES}`: la aplicación no amplía la CSP (el `nginx.conf` "
            "sellado lo vigila j12)"
        )
        return
    faltas: list[Falta] = faltas_de_origenes(texto)
    for falta in faltas:
        if _suprimida(repo, r, ORIGENES, falta.linea, SEG_4):
            continue
        _seg4(
            r,
            j,
            Aviso(
                ORIGENES, f"{falta.que} ({j.contexto})", MANIFESTACION_CSP, falta.linea, ARREGLO_CSP
            ),
        )
    r.comprobo(f"SEG-4: las fuentes que `{ORIGENES}` añade a la CSP")


# ── Entrada ───────────────────────────────────────────────────────────────────────


def comprobar(repo: Repo, r: Resultado) -> None:
    alcance = alcance_semilla(
        repo,
        r,
        f"no hay `{MARCADOR}`: el repositorio no declara seguir el molde de la flota. Lo que "
        "existía antes de la fábrica no se juzga con sus reglas nuevas (FILOSOFIA.md, §3).",
    )
    if alcance is None:
        return
    marcador, adopcion = alcance
    siembra = leer_siembra(marcador, VIGENCIA, CAPA)
    r.no_evaluado += siembra.nota_ilegible(MARCADOR)
    if siembra.vigente and not siembra.adopta:
        r.supresiones.append(
            f"{MARCADOR} declara no adoptar `{CAPA}` — {adopcion.cita(MARCADOR)}: SEG-1..4 "
            f"bajan de BLOQUEA a AVISA en un repositorio sembrado el {siembra.fecha}. Es "
            "legítimo sólo si el repositorio NO se sembró con la semilla."
        )
    j = Juicio(siembra.nuevo, siembra.contexto(CAPA, MARCADOR))
    _compose(repo, r, j)
    _plantilla(repo, r, j)
    _lock(repo, r, j)
    _origenes(repo, r, j)


if __name__ == "__main__":
    ejecutar("j17", "seguridad: contenedores, plantilla del .env, lock y CSP", comprobar)
