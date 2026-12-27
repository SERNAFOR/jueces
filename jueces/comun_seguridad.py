"""Lo que leen las reglas `SEG-n` de `j17`: el compose, la plantilla del `.env`, el lock de
Python y los orígenes propios de la Content-Security-Policy (2026-11-29).

Sólo DEVUELVE datos: el que emite es el juez (`tests/test_reglas_citadas.py` lo exige). Vive
aparte de `j17_seguridad.py` por el tamaño (`COD-1`) y porque cada lectura es pura —entra un
texto o un mapa, sale la lista de lo que falta—, así que se prueba sin repositorio.

Lo que cada lectura acepta es la FORMA que el molde trae desde la tanda de seguridad del
2026-11-29 (ramas `tanda/seg-contenedores`, `tanda/seg-sesion` y `tanda/seg-nginx` de
`coipo_master_produccion`, fusionadas en `tanda/seguridad-semilla`). Donde el molde ya tiene
su propia guardia —`tests/contrato/test_dependencias_fijadas.py`, sellado, para el lock;
`src/guardias/politica-de-contenido.test.ts`, del esqueleto, para los orígenes— se lee igual
que ella: un archivo que pasa su guardia no puede salir rojo aquí por una lectura distinta.

Sólo biblioteca estándar, como todo el motor.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from comun_yaml import partir_puerto

# ── Lo que el juez emite, ya armado ──────────────────────────────────────────────
#
# Aquí y no en `j17_seguridad.py`: `correr.py` carga los jueces con `exec_module` sin
# registrarlos en `sys.modules`, y un `@dataclass` declarado en el archivo de un juez
# revienta al cargarlo (2026-11-29). Este módulo se importa de la forma normal.


@dataclass(frozen=True)
class Aviso:
    """Un hallazgo sin código ni severidad: los pone el juez, con el código literal."""

    archivo: str
    mensaje: str
    manifestacion: str
    linea: int | None = None
    arreglo: str = ""


@dataclass(frozen=True)
class Juicio:
    nuevo: bool  # BLOQUEA: sembrado con la regla vigente y adopta `semilla`
    contexto: str  # el paréntesis del mensaje: por qué bloquea o sólo avisa


# ── SEG-1: cada servicio del compose, endurecido y publicado sólo en 127.0.0.1 ──
#
# R11 del compose de la semilla (V-21): `read_only`, `cap_drop: [ALL]` y
# `no-new-privileges`. `pids_limit`, `cpus` y el tamaño del `tmpfs` también son R11, pero
# sus números son PROPUESTA pendiente de decisión de Luis Monsalve (el compose lo dice): un
# juez no exige un número que nadie fijó.

LOCAL = "127.0.0.1"
# Docker acepta las tres escrituras; `no-new-privileges:false` NO cuenta.
SIN_NUEVOS_PRIVILEGIOS = re.compile(r"^no-new-privileges(?:[:=]true)?$", re.IGNORECASE)
PROTOCOLO = re.compile(r"/(?:tcp|udp|sctp)$", re.IGNORECASE)


@dataclass(frozen=True)
class Servicio:
    """Lo que un servicio del compose no cumple de SEG-1."""

    nombre: str
    faltan: tuple[str, ...]  # lo del endurecimiento que no declara
    deshace: tuple[str, ...]  # lo que lo anula aunque esté escrito
    expuestos: tuple[str, ...]  # entradas de `ports:` que no van a 127.0.0.1
    # Las de `expuestos` que publican `APP_PORT`: el puerto al que entra el frente.
    de_la_app: tuple[str, ...] = ()
    # `cap_add` con `ALL`: devuelve lo que `cap_drop: [ALL]` quitó.
    recupera_todo: bool = False

    @property
    def limpio(self) -> bool:
        return not (self.faltan or self.deshace or self.expuestos or self.recupera_todo)


def _lista(valor: Any) -> list[Any]:
    if valor is None:
        return []
    return valor if isinstance(valor, list) else [valor]


def _verdadero(valor: Any) -> bool:
    return valor is True or (isinstance(valor, str) and valor.strip().lower() == "true")


def _con_all(valor: Any) -> bool:
    return any(str(c).strip().upper() == "ALL" for c in _lista(valor))


def _faltan(s: dict[str, Any]) -> tuple[str, ...]:
    faltan: list[str] = []
    if not _verdadero(s.get("read_only")):
        faltan.append("`read_only: true`")
    if not _con_all(s.get("cap_drop")):
        faltan.append("`cap_drop: [ALL]`")
    opciones = _lista(s.get("security_opt"))
    if not any(SIN_NUEVOS_PRIVILEGIOS.match(str(o).strip()) for o in opciones):
        faltan.append("`security_opt: [no-new-privileges:true]`")
    return tuple(faltan)


def _deshace(s: dict[str, Any]) -> tuple[str, ...]:
    """Lo que anula el endurecimiento aunque las tres claves estén escritas.

    Sin esto, `cap_drop: [ALL]` junto a `privileged: true` pasaba: el contenedor tiene todas
    las capacidades y los dispositivos del host. Y `network_mode: host` no necesita `ports:`
    para escuchar en todas las interfaces de la VM."""
    deshace: list[str] = []
    if _verdadero(s.get("privileged")):
        deshace.append("`privileged: true`")
    if str(s.get("network_mode") or "").strip().lower() == "host":
        deshace.append("`network_mode: host`")
    return tuple(deshace)


def _expuesto(entrada: Any) -> bool:
    """¿Esta entrada de `ports:` publica fuera de 127.0.0.1?

    Corta: `[IP:]HOST:CONTENEDOR`. Sin IP —`"8080:8000"`, o `"8000"`, que publica en un
    puerto al azar— Docker escucha en TODAS las interfaces. Larga: manda `host_ip`, y sin
    él también son todas. Una IP en una variable no se puede leer desde aquí: cuenta como
    expuesta (lo que se sabe es que no dice 127.0.0.1)."""
    if isinstance(entrada, dict):
        return str(entrada.get("host_ip") or "").strip() != LOCAL
    spec = PROTOCOLO.sub("", str(entrada).strip().strip('"').strip("'"))
    trozos = partir_puerto(spec)
    return len(trozos) < 3 or trozos[0].strip() != LOCAL


def _describir(entrada: Any) -> str:
    if isinstance(entrada, dict):
        return f"host_ip: {entrada.get('host_ip', '(sin declarar)')}"
    return str(entrada).strip()


APP_PORT = re.compile(r"\$\{?APP_PORT\b")


def _publica_app_port(entrada: Any) -> bool:
    """¿Esta entrada de `ports:` publica en la VM el `APP_PORT` del `.env`?"""
    valor = entrada.get("published") if isinstance(entrada, dict) else entrada
    return bool(APP_PORT.search(str(valor or "")))


def mirar_servicio(nombre: str, s: dict[str, Any]) -> Servicio:
    puertos = [p for p in _lista(s.get("ports")) if _expuesto(p)]
    expuestos = tuple(_describir(p) for p in puertos)
    de_la_app = tuple(_describir(p) for p in puertos if _publica_app_port(p))
    return Servicio(
        nombre, _faltan(s), _deshace(s), expuestos, de_la_app, _con_all(s.get("cap_add"))
    )


# Las aplicaciones de SERNAFOR que se publican en fuego (vm5), tierra (vm6) o aire (vm7) las
# instala `SERNAFOR/infra-docker-base/.github/workflows/deploy.yml`, que se niega a desplegar
# desde cualquier otra rama. En esas tres VM no hay nginx del host: el nginx de vm2 (repositorio
# SERNAFOR/frente, decisión de Luis Monsalve del 2026-12-06) entra directo a <vm>:APP_PORT por
# la IP de la VM. Sólo la línea `uses:` de verdad cuenta: comentada no despliega nada. GitHub
# no distingue mayúsculas en el nombre de la organización ni del repositorio.
DESPLIEGUE_POR_EL_FRENTE = re.compile(
    r"^[ \t]*(?:-[ \t]+)?uses:[ \t]*[\"']?SERNAFOR/infra-docker-base/"
    r"\.github/workflows/deploy\.ya?ml@",
    re.IGNORECASE | re.MULTILINE,
)


def despliegue_por_el_frente(workflows: dict[str, str]) -> str | None:
    """El primer workflow (ruta) que publica con el despliegue de fuego, tierra y aire."""
    return next(
        (
            ruta
            for ruta, texto in sorted(workflows.items())
            if DESPLIEGUE_POR_EL_FRENTE.search(texto)
        ),
        None,
    )


# ── SEG-2: la plantilla del `.env` del servidor ──────────────────────────────────
#
# Cómo las lee el backend del molde (`backend/app/composicion/ajustes.py` del esqueleto,
# rama `tanda/seguridad-semilla`): `SESSION_HTTPS_ONLY` es verdadero SÓLO si dice `true`
# (`.strip().lower() == "true"`); ausente, `false`, `0` o cualquier otra cosa es falso y la
# cookie sale sin `Secure`. Por eso aquí se exige `true` y no «que no diga false». Los alias
# con una sola S (`SESION_*`) se leen como el backend: sólo si falta el nombre bueno.

ASIGNACION = re.compile(r"^\s*(?:export\s+)?(?P<clave>[A-Za-z_][A-Za-z0-9_]*)\s*=(?P<valor>.*)$")
COMENTARIO_EN_LINEA = re.compile(r"\s+#")


@dataclass(frozen=True)
class Variable:
    linea: int  # desde 1
    valor: str  # sin comillas ni comentario


@dataclass(frozen=True)
class Falta:
    """Una cosa mal escrita en una línea (o ausente: `linea` None)."""

    linea: int | None
    que: str  # qué está mal, para el mensaje
    clave: str  # de qué se trata: la variable, el paquete, la fuente


def _valor(crudo: str) -> str:
    v = crudo.strip()
    if v[:1] in ("'", '"'):
        cierre = v.find(v[0], 1)
        return v[1:cierre] if cierre > 0 else v[1:]
    return COMENTARIO_EN_LINEA.split(v, maxsplit=1)[0].strip()


def variables(texto: str) -> dict[str, Variable]:
    """La ÚLTIMA asignación de cada clave: en un `env_file` manda la última."""
    salida: dict[str, Variable] = {}
    for n, cruda in enumerate(texto.splitlines(), start=1):
        m = ASIGNACION.match(cruda)
        if m:
            salida[m.group("clave")] = Variable(n, _valor(m.group("valor")))
    return salida


def _con_alias(v: dict[str, Variable], nombre: str) -> tuple[str, Variable | None]:
    if nombre in v:
        return nombre, v[nombre]
    alias = nombre.replace("SESSION_", "SESION_", 1)
    return (alias, v[alias]) if alias in v else (nombre, None)


def faltas_de_plantilla(v: dict[str, Variable]) -> list[Falta]:
    faltas: list[Falta] = []
    app_env = v.get("APP_ENV")
    if app_env is None:
        faltas.append(Falta(None, "no declara `APP_ENV`", "APP_ENV"))
    elif app_env.valor != "production":
        faltas.append(Falta(app_env.linea, "`APP_ENV` no es `production`", "APP_ENV"))
    clave, https = _con_alias(v, "SESSION_HTTPS_ONLY")
    if https is None:
        faltas.append(Falta(None, "no declara `SESSION_HTTPS_ONLY`", clave))
    elif https.valor.lower() != "true":
        faltas.append(Falta(https.linea, f"`{clave}` no es `true`", clave))
    for clave in ("SESSION_SECRET", "SESION_SECRET"):
        secreto = v.get(clave)
        if secreto is not None and secreto.valor and not secreto.valor.startswith("<"):
            # El VALOR no sale nunca en el mensaje: puede ser un secreto de verdad.
            faltas.append(
                Falta(secreto.linea, f"`{clave}` trae un valor que no es un marcador `<…>`", clave)
            )
    return faltas


# ── SEG-3: el lock de Python, con hashes y completo ──────────────────────────────
#
# La misma lectura que `tests/contrato/test_dependencias_fijadas.py`, sellado en la semilla
# desde el 2026-11-29: continuaciones `\` unidas, comentarios fuera, `-r` seguido, nombres
# normalizados como pip (PEP 503). Esa prueba viaja con la aplicación, que puede borrarla
# (`SEM-3` sólo avisa) o no correrla; el lock, además, lo edita la aplicación.

NOMBRE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
FIJADO = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?\s*===?\s*[^\s;\\]+")
HASH = re.compile(r"--hash=sha256:[0-9a-fA-F]{64}\b")
INCLUIR = re.compile(r"^\s*(?:-r|--requirement)(?:\s+|=)(\S+)")
# `git+https://…` no es un paquete llamado `git` (2026-12-27): su nombre va en `#egg=`.
POR_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")
EGG = re.compile(r"#(?:.*&)?egg=([A-Za-z0-9][A-Za-z0-9._-]*)")


def normalizado(nombre: str) -> str:
    """El nombre de un paquete como lo compara pip (PEP 503): `Foo_Bar` es `foo-bar`."""
    return re.sub(r"[-_.]+", "-", nombre).lower()


def _nombre_pedido(requisito: str) -> str | None:
    """El paquete que nombra un requisito. La URL no se cita: puede llevar una credencial."""
    if POR_URL.match(requisito):
        egg = EGG.search(requisito)
        return normalizado(egg.group(1)) if egg else "(un requisito por URL, sin nombre)"
    nombre = NOMBRE.match(requisito)
    return normalizado(nombre.group(1)) if nombre and not requisito.startswith("-") else None


def requisitos(texto: str) -> list[tuple[int, str]]:
    """(línea donde empieza, requisito) con las continuaciones unidas y sin comentarios."""
    salida: list[tuple[int, str]] = []
    actual, inicio = "", 0
    for n, cruda in enumerate(texto.splitlines(), start=1):
        linea = "" if cruda.lstrip().startswith("#") else cruda.split(" #", 1)[0].rstrip()
        if not actual:
            inicio = n
        actual += linea[:-1] + " " if linea.endswith("\\") else linea
        if linea.endswith("\\"):
            continue
        if actual.strip():
            salida.append((inicio, actual.strip()))
        actual = ""
    if actual.strip():
        salida.append((inicio, actual.strip()))
    return salida


@dataclass(frozen=True)
class Lock:
    paquetes: frozenset[str]  # normalizados
    sueltos: tuple[Falta, ...]  # requisitos sin `==` o sin hash


def leer_lock(texto: str) -> Lock:
    paquetes: set[str] = set()
    sueltos: list[Falta] = []
    for n, requisito in requisitos(texto):
        if requisito.startswith("-"):
            continue  # una opción de pip (`--index-url`...), no un paquete
        fijado = FIJADO.match(requisito)
        con_nombre = fijado or NOMBRE.match(requisito)
        clave = con_nombre.group(1) if con_nombre else requisito[:40]
        if fijado is None:
            sueltos.append(Falta(n, "no va fijado con `==`", clave))
        elif not HASH.search(requisito):
            sueltos.append(Falta(n, "no lleva `--hash=sha256:`", clave))
        if fijado is not None:
            paquetes.add(normalizado(fijado.group(1)))
    return Lock(frozenset(paquetes), tuple(sueltos))


@dataclass(frozen=True)
class Pedidos:
    nombres: frozenset[str]  # normalizados
    ilegibles: tuple[str, ...]  # un `-r` a un archivo que no se pudo leer


def pedidos(leer: Callable[[str], str | None], ruta: str) -> Pedidos:
    """Los paquetes que nombra un `requirements*.txt`, siguiendo sus `-r`."""
    nombres: set[str] = set()
    ilegibles: list[str] = []
    pendientes: list[str] = [ruta]
    vistos: set[str] = set()
    while pendientes:
        actual = pendientes.pop()
        if actual in vistos:
            continue
        vistos.add(actual)
        texto = leer(actual)
        if texto is None:
            ilegibles.append(actual)
            continue
        for _, requisito in requisitos(texto):
            incluido = INCLUIR.match(requisito)
            if incluido:
                destino = posixpath.join(posixpath.dirname(actual), incluido.group(1))
                pendientes.append(posixpath.normpath(destino))
                continue
            if nombre := _nombre_pedido(requisito):
                nombres.add(nombre)
    return Pedidos(frozenset(nombres), tuple(ilegibles))


# ── SEG-4: los orígenes que la aplicación añade a su Content-Security-Policy ──────
#
# `frontend/nginx-origenes.conf` (esqueleto, NO sellado) se incluye DENTRO del `server` del
# `nginx.conf` sellado. La forma es la que acepta su guardia del esqueleto: cada directiva,
# `set $csp_<directiva>_extra "<fuentes>";` de una de las seis variables que el sellado deja
# vacías, y cada fuente, `https://host[:puerto]`, `data:` o `blob:`. Una directiva distinta
# —un `location`, un `add_header`— dentro de ese `server` sirve una ruta sin la política, y
# por eso tampoco se admite. Más estricto que la guardia en un punto, y a propósito: `data:`
# y `blob:` NO valen en `script-src` (un script armado en el navegador es lo que la CSP
# existe para no ejecutar). En imágenes y workers sí: las teselas de un mapa las usan.

AMPLIABLES = frozenset(
    f"$csp_{d}_extra" for d in ("script", "style", "img", "font", "connect", "worker")
)
SCRIPT = "$csp_script_extra"
ORIGEN = re.compile(
    r"^(?:https://[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*(:\d{1,5})?"
    r"|data:|blob:)$"
)
# Un literal entre comillas, un comentario, un separador, un salto de línea o una palabra.
# `#` empieza comentario sólo al principio de una palabra, como en nginx.
TOKEN = re.compile(
    r""""(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|#[^\n]*|[;{}]|\n|[^\s;{}"'#][^\s;{}"']*"""
)


@dataclass(frozen=True)
class Directiva:
    linea: int
    palabras: tuple[str, ...]
    cierre: str  # `;`, `{`, `}` o `` (el archivo acabó sin `;`)


def directivas(texto: str) -> list[Directiva]:
    salida: list[Directiva] = []
    palabras: list[str] = []
    linea, inicio = 1, 1
    for m in TOKEN.finditer(texto):
        t = m.group(0)
        if t == "\n":
            linea += 1
            continue
        if t.startswith("#"):
            continue
        if t in (";", "{", "}"):
            salida.append(Directiva(inicio if palabras else linea, tuple(palabras), t))
            palabras = []
            continue
        if not palabras:
            inicio = linea
        palabras.append(t[1:-1] if t[:1] in ("'", '"') else t)
        linea += t.count("\n")
    if palabras:
        salida.append(Directiva(inicio, tuple(palabras), ""))
    return salida


def _por_que(fuente: str) -> str:
    f = fuente.lower()
    if f.startswith("'unsafe-"):
        return "devuelve a la política lo que la CSP quita"
    if "*" in f:
        return "un comodín admite orígenes que nadie nombró"
    if f.startswith("http:"):
        return "por http:// el recurso viaja sin cifrar y cualquiera en el camino lo cambia"
    if f == "https:":
        return "`https:` a secas admite cualquier sitio con TLS"
    return "no es un origen `https://host`, `data:` ni `blob:`"


def _faltas_de_set(d: Directiva) -> list[Falta]:
    variable, valor = d.palabras[1], d.palabras[2]
    if variable not in AMPLIABLES:
        return [
            Falta(d.linea, f"`{variable}` no es una de las seis variables ampliables", variable)
        ]
    faltas: list[Falta] = []
    for fuente in valor.split():
        if variable == SCRIPT and fuente.lower() in ("data:", "blob:"):
            faltas.append(
                Falta(
                    d.linea,
                    f"«{fuente}» en `{variable}`: deja correr un script armado en el navegador",
                    fuente,
                )
            )
        elif not ORIGEN.match(fuente):
            faltas.append(Falta(d.linea, f"«{fuente}» en `{variable}`: {_por_que(fuente)}", fuente))
    return faltas


# Desde el 2026-12-13 (decisión de Luis Monsalve; `sembrar.py --terreno --subida-maxima` de la
# fábrica) el archivo admite además `set $permiso_terreno ""|"self";` —con "self" el `map` del
# nginx sellado enciende ubicación y micrófono para el propio origen, nada más; otro valor cae
# en la política cerrada, pero se rechaza igual para que nadie crea que abrió algo—, y el
# límite de subida, de 1k a 25m:
# nginx guarda el cuerpo en /tmp, que el compose deja en 32 MB, y `0` lo dejaría sin límite.
PERMISO = "$permiso_terreno"
VALOR_DE_PERMISO = frozenset(("", "self"))
# nginx lee la unidad en mayúscula o minúscula: `20M` es `20m` (2026-12-27).
SUBIDA = re.compile(r"^(\d+)([km])$", re.IGNORECASE)
SUBIDA_MAXIMA_KB = 25 * 1024


def _falta_de_permiso(d: Directiva) -> list[Falta]:
    if d.palabras[2] in VALOR_DE_PERMISO:
        return []
    return [
        Falta(
            d.linea,
            f"«{d.palabras[2]}» en `{d.palabras[1]}`: sólo vacío o `self`",
            d.palabras[2],
        )
    ]


def _falta_de_subida(d: Directiva) -> list[Falta]:
    m = SUBIDA.match(d.palabras[1]) if len(d.palabras) == 2 else None
    kb = int(m.group(1)) * (1024 if m.group(2).lower() == "m" else 1) if m else 0
    if 1 <= kb <= SUBIDA_MAXIMA_KB:
        return []
    valor = " ".join(d.palabras[1:])
    return [
        Falta(
            d.linea,
            f"`client_max_body_size {valor}`: va de 1k a 25m (el /tmp de nginx es de 32 MB)",
            valor,
        )
    ]


def faltas_de_origenes(texto: str) -> list[Falta]:
    faltas: list[Falta] = []
    for d in directivas(texto):
        if d.cierre == ";" and d.palabras[:1] == ("client_max_body_size",):
            faltas += _falta_de_subida(d)
            continue
        if d.cierre == ";" and len(d.palabras) == 3 and d.palabras[0] == "set":
            if d.palabras[1] == PERMISO:
                faltas += _falta_de_permiso(d)
                continue
            faltas += _faltas_de_set(d)
            continue
        if d.cierre == "}" and not d.palabras:
            continue  # el cierre de un bloque ya contado en su apertura
        hallado = " ".join(d.palabras[:2]) or d.cierre
        faltas.append(
            Falta(
                d.linea,
                f"`{hallado}`: sólo se admite `set $csp_<directiva>_extra`, "
                f"`set {PERMISO}` y `client_max_body_size`",
                hallado,
            )
        )
    return faltas
